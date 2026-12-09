"""Independent finite-source proof tests; no production freshness age is assumed."""

from dataclasses import replace
from datetime import date, timedelta
from uuid import uuid4

import pytest
from fincopilot_api.initial_sync import BankPage, SyncClaim, normalized_page
from fincopilot_api.provider_namespace import NamespaceIdentity
from fincopilot_api.providers.contracts import PageRequest, ProviderContext, SyncRequest
from fincopilot_api.providers.mock import DAY, OBSERVED, MockProvider
from fincopilot_api.providers.mock_history import MockHistoryReader
from fincopilot_api.worker.store import TerminalFailure
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.history_coverage import HistoryAccountCount, HistoryAttestation


@pytest.fixture
async def finite_source():
    namespace = NamespaceIdentity(uuid4(), uuid4(), "mock", "synthetic", "independent_history")
    context = ProviderContext(namespace, uuid4())
    provider = MockProvider()
    profile = await provider.create_profile(context)
    connection = (
        await provider.create_connection_session(context, "independent-history")
    ).connection
    accounts = await provider.get_accounts(context, connection.external_id)
    claim = SyncClaim(
        id=uuid4(),
        tenant=namespace.tenant_id,
        binding=uuid4(),
        workspace=uuid4(),
        connection=uuid4(),
        namespace=namespace.namespace_id,
        adapter="mock",
        environment="synthetic",
        configuration_ref=namespace.configuration_ref,
        profile_id=profile.external_id,
        profile_uuid=uuid4(),
        inventory=tuple(
            {"connection": connection.external_id, "account": row.external_id} for row in accounts
        ),
        accounts=tuple(
            {
                "id": uuid4(),
                "external_id": row.external_id,
                "currency": row.currency,
                "exponent": row.currency_exponent,
            }
            for row in accounts
        ),
        kind="historical",
        lease=uuid4(),
        revision=0,
        cursor=None,
    )
    return provider, context, profile, connection, accounts, claim


async def test_actual_mock_all_pages_share_one_declared_manifest(finite_source):
    provider, context, profile, connection, _, claim = finite_source
    reader = MockHistoryReader(
        provider, context, connection.external_id, profile.external_id, page_limit=1
    )
    pages, cursor = [], None
    for _ in range(3):
        page = await reader.fetch(claim, cursor)
        pages.append(page)
        cursor = page.next_cursor
    assert cursor is None and all(len(page.rows) == 1 for page in pages)
    proofs = [page.history_attestation for page in pages]
    assert all(proof is not None and proof == proofs[0] for proof in proofs)
    proof = proofs[0]
    assert proof.origin == "mock-bounded-snapshot-v1"
    assert proof.start == DAY and proof.end_exclusive == DAY + timedelta(days=1)
    assert proof.observed_at == OBSERVED
    assert {row.external_id: row.records for row in proof.account_counts} == {"cash": 2, "euro": 1}
    identities = [(row.account_id, row.external_id) for page in pages for row in page.rows]
    assert len(set(identities)) == len(identities) == 3
    normal = normalized_page(claim, pages[0], OBSERVED)
    assert normal["history_attestation"] == proof.to_json()


async def test_bare_or_empty_page_cannot_manufacture_history_coverage(finite_source):
    *_, claim = finite_source
    assert BankPage((), None).history_attestation is None
    assert "history_attestation" not in normalized_page(claim, BankPage((), None), OBSERVED)


@pytest.mark.parametrize("field", ["tenant", "namespace", "profile_id", "configuration_ref"])
async def test_mock_history_rechecks_exact_claim_scope(finite_source, field):
    provider, context, profile, connection, _, claim = finite_source
    value = uuid4() if field in {"tenant", "namespace"} else "different-source"
    foreign = claim.model_copy(update={field: value})
    reader = MockHistoryReader(provider, context, connection.external_id, profile.external_id)
    with pytest.raises(TerminalFailure, match="^reader_scope_denied$"):
        await reader.fetch(foreign, None)


async def test_profile_growth_invalidates_old_inventory_without_partial_profile_bypass(
    finite_source,
):
    provider, context, profile, connection, _, claim = finite_source
    await provider.create_connection_session(context, "another-connection")
    reader = MockHistoryReader(provider, context, connection.external_id, profile.external_id)
    with pytest.raises(TerminalFailure, match="^profile_inventory_changed$"):
        await reader.fetch(claim, None)


async def test_changed_account_proof_currency_or_subset_is_not_attested(finite_source):
    provider, context, profile, connection, _, claim = finite_source
    reader = MockHistoryReader(provider, context, connection.external_id, profile.external_id)
    for accounts in (
        claim.accounts[:1],
        (claim.accounts[0].model_copy(update={"currency": "EUR"}), claim.accounts[1]),
    ):
        with pytest.raises(TerminalFailure, match="^profile_inventory_changed$"):
            await reader.fetch(claim.model_copy(update={"accounts": accounts}), None)


async def test_declared_interval_is_not_inferred_from_transaction_minmax(finite_source):
    provider, context, _, connection, accounts, _ = finite_source
    original = await provider.sync_transactions(
        context, SyncRequest(connection.external_id, PageRequest(100))
    )
    declared = replace(original, history_start=date(2026, 11, 1))
    proof = MockHistoryReader.attest(declared, declared, accounts)
    assert proof is not None and proof.start == date(2026, 11, 1)
    assert {row.facts.transaction_date for row in declared.transactions} == {DAY}
    assert proof.start != min(row.facts.transaction_date for row in declared.transactions)


@pytest.mark.parametrize(
    "change",
    [
        pytest.param("missing-bounds", id="no-declared-interval"),
        pytest.param("nonfinal-full-probe", id="incomplete-probe"),
        pytest.param("changed-snapshot", id="page-snapshot-changed"),
        pytest.param("changed-source-clock", id="page-clock-changed"),
        pytest.param("duplicate-source-identity", id="duplicate-source-identity"),
        pytest.param("changed-content", id="page-outside-manifest"),
    ],
)
async def test_inconsistent_or_incomplete_source_never_attests(finite_source, change):
    provider, context, _, connection, accounts, _ = finite_source
    full = await provider.sync_transactions(
        context, SyncRequest(connection.external_id, PageRequest(100))
    )
    page = full
    if change == "missing-bounds":
        full = replace(full, history_start=None, history_end=None)
    elif change == "nonfinal-full-probe":
        full = replace(full, next_page="unfinished-source")
    elif change == "changed-snapshot":
        page = replace(page, snapshot_ref="another-source-snapshot")
    elif change == "changed-source-clock":
        page = replace(page, observed_at=OBSERVED + timedelta(seconds=1))
    elif change == "duplicate-source-identity":
        full = replace(full, transactions=(full.transactions[0], full.transactions[0]))
        page = full
    else:
        changed = replace(
            page.transactions[0],
            facts=replace(page.transactions[0].facts, merchant_name="Changed source"),
        )
        page = replace(page, transactions=(changed,))
    assert MockHistoryReader.attest(full, page, accounts) is None


def test_custom_reader_cannot_inherit_mock_attestation_capability():
    class CustomProvider(MockProvider):
        pass

    context = ProviderContext(
        NamespaceIdentity(uuid4(), uuid4(), "mock", "synthetic", "custom"), uuid4()
    )
    with pytest.raises(TerminalFailure, match="^reader_configuration_denied$"):
        MockHistoryReader(CustomProvider(), context, "connection", "profile")


@pytest.mark.parametrize(
    "count", [True, -1, 101, 1.0], ids=["boolean", "negative", "too-many", "float"]
)
def test_attestation_manifest_counts_are_bounded_exact_integers(count):
    with pytest.raises(FinancialValidation):
        HistoryAccountCount("cash", count)


def test_attestation_rejects_duplicate_accounts_future_bounds_and_missing_source_clock():
    args = ("a" * 64, "b" * 64, DAY, DAY + timedelta(days=1), OBSERVED)
    with pytest.raises(FinancialValidation):
        HistoryAttestation(*args, (HistoryAccountCount("cash", 1), HistoryAccountCount("cash", 1)))
    with pytest.raises(FinancialValidation):
        HistoryAttestation(
            *args[:3], DAY + timedelta(days=2), OBSERVED, (HistoryAccountCount("cash", 1),)
        )
    with pytest.raises(FinancialValidation):
        HistoryAttestation(
            *args[:4], OBSERVED.replace(tzinfo=None), (HistoryAccountCount("cash", 1),)
        )
