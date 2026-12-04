"""Independent P0-10 determinism, ledger and provider-boundary assertions."""
import hashlib
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from dataclasses import replace
from datetime import date, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from fincopilot_api.provider_namespace import NamespaceIdentity
from fincopilot_api.providers.contracts import (
    ErrorCode,
    PageRequest,
    ProviderContext,
    ProviderError,
    SyncRequest,
)
from fincopilot_api.synthetic.contracts import DatasetConfig
from fincopilot_api.synthetic.generator import generate
from fincopilot_api.synthetic.personas import PERSONAS
from fincopilot_api.synthetic.provider import DatasetProvider

REFERENCE = date(2026, 12, 4)
EXPECTED_PERSONAS = {
    "salaried", "family", "freelancer", "small_business", "financial_stress", "multiple_businesses",
}


def config(persona="salaried", months=1, **overrides):
    return DatasetConfig(persona=persona, months=months, seed=314159,
        reference_date=REFERENCE, **overrides)


def evaluation_truth(value):
    # Evaluation code is deliberately outside the application package/runtime image.
    path = Path(__file__).resolve().parents[2] / "evaluation" / "synthetic_truth.py"
    spec = importlib.util.spec_from_file_location("p010_evaluation_truth", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.evaluation_truth(value)


def rows(dataset):
    return {(connection.key, row.account_id, row.external_id): row
        for connection in dataset.connections for row in connection.transactions}


def context():
    return ProviderContext(NamespaceIdentity(uuid4(), uuid4(), "mock", "synthetic", "synthetic_test"), uuid4())


def test_exact_six_personas_and_reproducibility_without_wall_clock(monkeypatch):
    assert set(PERSONAS) == EXPECTED_PERSONAS
    first = generate(config())
    first_bytes = first.canonical_bytes()
    assert isinstance(first_bytes, bytes)
    assert json.loads(first_bytes) == first.public_json()
    # A different host timezone must not change explicit-date generation.
    monkeypatch.setenv("TZ", "Pacific/Honolulu")
    second = generate(config())
    assert second.canonical_bytes() == first_bytes
    assert second.dataset_id == first.dataset_id
    assert second.observed_at.tzinfo == timezone.utc
    assert generate(DatasetConfig(persona="salaried", months=1, seed=314160,
        reference_date=REFERENCE)).dataset_id != first.dataset_id


def test_reviewed_synthetic_v1_golden_bytes():
    path = Path(__file__).resolve().parents[2] / "evaluation" / "golden_synthetic_v1.json"
    golden = json.loads(path.read_text(encoding="utf-8"))
    assert set(golden["personas"]) == EXPECTED_PERSONAS
    assert golden["version"] == "synthetic-v1"
    for persona, expected in golden["personas"].items():
        dataset = generate(config(persona))
        assert hashlib.sha256(dataset.canonical_bytes()).hexdigest() == expected["sha256"]
        assert str(dataset.dataset_id) == expected["dataset_id"]
        assert sum(len(c.accounts) for c in dataset.connections) == expected["accounts"]
        assert sum(len(c.transactions) for c in dataset.connections) == expected["transactions"]


@pytest.mark.parametrize("reference", [date(2024, 2, 29), date(2026, 1, 1), date(2026, 12, 1)])
def test_month_boundary_and_leap_day_are_explicit_not_wall_clock_dependent(reference):
    settings = DatasetConfig("freelancer", 24, 7, reference)
    dataset = generate(settings)
    assert dataset.history_end == reference
    assert all(dataset.history_start <= row.facts.transaction_date <= reference
        for connection in dataset.connections for row in connection.transactions)
    assert generate(settings).canonical_bytes() == dataset.canonical_bytes()


def test_namespace_fixtures_keep_tenant_membership_distinct_from_source_identity():
    dataset = generate(config("multiple_businesses"))
    namespaces = dataset.namespace_fixtures
    assert {item.tenant_key for item in namespaces} >= {"first_party", "independent"}
    assert any(set(item.membership_keys) >= {"first_party", "independent"} for item in namespaces)
    assert len({(item.tenant_key, item.configuration_key) for item in namespaces}) > 1


@pytest.mark.parametrize("months", [1, 24])
def test_financial_stress_has_low_liquid_reserve_and_negative_debt_per_currency(months):
    settings = config("financial_stress", months)
    dataset = generate(settings)
    positive_liquid = defaultdict(int)
    liabilities = []
    for connection in dataset.connections:
        accounts = {account.external_id: account for account in connection.accounts}
        for balance in connection.balances:
            account = accounts[balance.account_id]
            current = balance.value.current
            assert current is not None
            if account.account_type in {"checking", "savings"}:
                positive_liquid[current.currency] += max(0, current.amount_minor)
            elif account.account_type in {"credit_card", "loan"}:
                liabilities.append(current)
    assert set(positive_liquid) == {"USD", "EUR"}
    assert positive_liquid["USD"] < settings.expense_minor
    assert positive_liquid["EUR"] < 1000  # Explicit EUR recurring fee; never convert or add to USD.
    assert liabilities and all(value.amount_minor < 0 for value in liabilities)


@pytest.mark.parametrize("months", [1, 24])
def test_family_has_two_external_incomes_matched_private_funding_and_vehicle_costs(months):
    settings = config("family", months)
    dataset = generate(settings)
    visible = rows(dataset)
    workspace_types = {workspace.key: workspace.type for workspace in dataset.workspaces}
    source_types = {connection.key: workspace_types[connection.workspace_key]
        for connection in dataset.connections}
    income_count, income_total, vehicle_count = Counter(), Counter(), Counter()
    transfers = Counter()
    private_funding = defaultdict(set)
    months_seen = set()
    for expected in evaluation_truth(settings):
        row = visible[(expected.connection_key, expected.account_id, expected.external_id)]
        month = row.facts.transaction_date.strftime("%Y-%m")
        months_seen.add(month)
        amount = row.facts.normalized()
        if expected.economic_type == "income":
            assert source_types[expected.connection_key] == "household"
            assert row.facts.status == "posted" and amount.currency == "USD"
            income_count[month] += 1
            income_total[month] += amount.amount_minor
        if expected.economic_type == "transfer":
            assert expected.purpose == "transfer"
            transfers[(row.facts.transaction_date, amount.currency, abs(amount.amount_minor))] += (
                1 if amount.amount_minor > 0 else -1)
            if source_types[expected.connection_key] == "personal" and amount.amount_minor > 0:
                private_funding[expected.connection_key].add(month)
        if row.facts.merchant_name == "Sample Vehicle Service":
            assert source_types[expected.connection_key] == "household"
            assert expected.economic_type == "expense" and expected.purpose == "personal"
            assert amount.amount_minor < 0
            vehicle_count[month] += 1
    assert len(months_seen) == months
    assert all(income_count[month] == 2 for month in months_seen)
    assert all(income_total[month] == settings.income_minor + settings.income_minor * 3 // 4
        for month in months_seen)
    assert transfers and all(value == 0 for value in transfers.values())
    private_sources = {key for key, kind in source_types.items() if kind == "personal"}
    assert private_sources and set(private_funding) == private_sources
    assert all(covered_months == months_seen for covered_months in private_funding.values())
    assert all(vehicle_count[month] == 1 for month in months_seen)


@pytest.mark.parametrize("persona", sorted(EXPECTED_PERSONAS))
@pytest.mark.parametrize("months", [1, 24])
def test_all_histories_are_bounded_and_ledger_balances_reconcile(persona, months):
    dataset = generate(config(persona, months))
    assert dataset.history_end == REFERENCE
    month = REFERENCE.year * 12 + REFERENCE.month - months
    assert dataset.history_start == date(month // 12, month % 12 + 1, 1)
    all_ids, known_balances = set(), 0
    for connection in dataset.connections:
        assert 0 < len(connection.accounts) <= 100
        assert 0 < len(connection.transactions) <= 1000  # accepted gateway bound
        accounts = {account.external_id: account for account in connection.accounts}
        opening = dict(connection.opening_balances)
        net = defaultdict(int)
        for row in connection.transactions:
            identity = (connection.key, row.account_id, row.external_id)
            assert identity not in all_ids
            all_ids.add(identity)
            assert row.account_id in accounts
            assert dataset.history_start <= row.facts.transaction_date <= dataset.history_end
            assert row.facts.provider_category is None and row.enrichment is None
            value = row.facts.normalized()
            assert type(value.amount_minor) is int
            assert (value.currency, value.currency_exponent) == (
                accounts[row.account_id].currency, accounts[row.account_id].currency_exponent)
            if row.facts.status == "posted":
                net[row.account_id] += value.amount_minor
        for balance in connection.balances:
            account = accounts[balance.account_id]
            value = balance.value
            if value.current is not None:
                known_balances += 1
                assert value.current.amount_minor == opening[balance.account_id].amount_minor + net[balance.account_id]
            if account.account_type in {"credit_card", "loan"}:
                assert value.available is None
                assert value.credit_limit is None or value.credit_limit.amount_minor >= 0
    assert known_balances > 0 and all_ids


@pytest.mark.parametrize("changes", [
    {"months": 0}, {"months": 25}, {"months": True}, {"seed": True},
    {"persona": "not-a-persona"}, {"version": "unknown-version"},
    {"income_minor": 1.5}, {"expense_minor": True},
])
def test_generation_rejects_ambiguous_or_out_of_contract_configuration(changes):
    values = {"persona": "salaried", "months": 1, "seed": 7, "reference_date": REFERENCE, **changes}
    with pytest.raises(ValueError):
        generate(DatasetConfig(**values))


def test_ground_truth_is_offline_and_allocations_conserve_without_source_rewriting():
    wrong_account = mixed = False
    for persona in EXPECTED_PERSONAS:
        settings = config(persona)
        dataset = generate(settings)
        public = dataset.public_json()
        def inspect(value):
            if isinstance(value, dict):
                assert not {"ground_truth", "expected_labels", "expected_purpose", "economic_type", "allocations"} & value.keys()
                for child in value.values():
                    inspect(child)
            elif isinstance(value, list):
                for child in value:
                    inspect(child)
        inspect(public)
        assert not hasattr(dataset, "ground_truth")
        visible = rows(dataset)
        account_map = {(c.key, a.external_id): a for c in dataset.connections for a in c.accounts}
        for expected in evaluation_truth(settings):
            key = (expected.connection_key, expected.account_id, expected.external_id)
            source = visible[key]
            amount = source.facts.normalized()
            if expected.allocations:
                assert sum(part.amount.amount_minor for part in expected.allocations) == amount.amount_minor
                assert all((part.amount.currency, part.amount.currency_exponent) ==
                    (amount.currency, amount.currency_exponent) for part in expected.allocations)
                mixed |= len({part.purpose for part in expected.allocations}) > 1
            account = account_map[(expected.connection_key, expected.account_id)]
            wrong_account |= ((expected.purpose == "business" and account.usage == "personal")
                or (expected.purpose == "personal" and account.usage == "business"))
            assert source.facts.provider_category is None and source.enrichment is None
    assert wrong_account, "corpus must include an economic purpose opposite to source account usage"
    assert mixed, "corpus must include a real split, not label a whole purchase as an allocation"


def test_revision_examples_and_uncertain_duplicates_have_distinct_source_identities():
    dataset = generate(config("freelancer", 2))
    sequences = [delivery.facts for c in dataset.connections for delivery in c.deliveries]
    assert any([row.status for row in sequence][:2] == ["pending", "posted"] for sequence in sequences)
    assert any(sequence[-1].status == "removed" for sequence in sequences)
    assert any(any(a == b for a, b in zip(sequence, sequence[1:])) for sequence in sequences)
    signatures = defaultdict(set)
    for c in dataset.connections:
        for row in c.transactions:
            facts = row.facts
            signatures[(c.key, row.account_id, facts.transaction_date, facts.source_amount,
                facts.merchant_name)].add(row.external_id)
    assert any(len(identifiers) > 1 for identifiers in signatures.values())


async def test_dataset_provider_serves_bounded_exact_pages_and_isolates_contexts():
    dataset = generate(config("multiple_businesses", 24))
    adapter = DatasetProvider(dataset)
    pc = context()
    await adapter.create_profile(pc)
    raw_account_ids = []
    for connection in dataset.connections:
        session = await adapter.create_connection_session(pc, connection.key)
        identifier = session.connection.external_id
        accounts = await adapter.get_accounts(pc, identifier)
        assert accounts == connection.accounts
        raw_account_ids.extend(account.external_id for account in accounts)
        page, actual, seen_tokens = None, [], set()
        for _ in range(10):
            batch = await adapter.sync_transactions(pc, SyncRequest(identifier, PageRequest(100, page)))
            assert batch.mode == "bounded_snapshot" and batch.next_checkpoint is None
            assert len(batch.transactions) <= 100
            actual.extend(batch.transactions)
            page = batch.next_page
            if page is None:
                break
            assert page not in seen_tokens
            seen_tokens.add(page)
        assert page is None
        assert tuple(actual) == connection.transactions
        assert all(row.facts.provider_category is None and row.enrichment is None for row in actual)
        other = replace(pc, actor_id=uuid4())
        await adapter.create_profile(other)
        with pytest.raises(ProviderError):
            await adapter.get_accounts(other, identifier)
    assert len(raw_account_ids) > len(set(raw_account_ids)), "namespace collision fixture must use coincident upstream account IDs"


@pytest.mark.parametrize("scenario", ["delayed", "error"])
async def test_delayed_or_failed_provider_never_returns_empty_success(scenario):
    dataset = generate(config())
    adapter = DatasetProvider(dataset, scenario=scenario)
    pc = context()
    await adapter.create_profile(pc)
    session = await adapter.create_connection_session(pc, dataset.connections[0].key)
    with pytest.raises(ProviderError) as error:
        await adapter.sync_transactions(pc, SyncRequest(session.connection.external_id))
    assert error.value.code == ErrorCode.UNAVAILABLE
