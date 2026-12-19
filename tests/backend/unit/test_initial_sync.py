import base64
import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

import httpx2 as httpx
import pytest
from fincopilot_api.initial_sync import BankPage, CursorVault, SyncClaim, normalized_page
from fincopilot_api.providers import quiltt as q
from fincopilot_api.providers.sync_pages import QuilttBankReader
from fincopilot_api.providers.sync_runtime import SyncRuntime, load_sync_runtime
from fincopilot_api.worker.store import TerminalFailure
from pydantic import SecretStr, ValidationError


def claim():
    return SyncClaim(
        id=uuid4(),
        tenant=uuid4(),
        binding=uuid4(),
        workspace=uuid4(),
        connection=uuid4(),
        namespace=uuid4(),
        adapter="quiltt",
        environment="sandbox",
        configuration_ref="fixture",
        profile_id="p_syntheticA",
        profile_uuid=uuid4(),
        inventory=({"connection": "conn_synthetic", "account": "acct_synthetic"},),
        accounts=(
            {"id": uuid4(), "external_id": "acct_synthetic", "currency": "USD", "exponent": 2},
        ),
        kind="initial",
        lease=uuid4(),
        revision=0,
        cursor=None,
    )


def test_initial_checkpoint_cannot_be_reused_as_incremental_position():
    original = claim()
    vault = CursorVault(bytes(range(32)))
    encoded = base64.b64encode(vault.seal(original, "synthetic_page")).decode()
    continuation = original.model_copy(update={"revision": 1, "cursor": encoded})
    assert vault.open(continuation) == "synthetic_page"
    with pytest.raises(TerminalFailure):
        vault.open(continuation.model_copy(update={"kind": "incremental"}))


def bank(identity="synthetic_transaction", **changes):
    return {
        "id": identity,
        "account": {"id": "acct_synthetic"},
        "amount": Decimal("-9007199254740993.01"),
        "currencyCode": "USD",
        "date": "2026-12-01",
        "description": "Synthetic original description",
        "entryType": "DEBIT",
        "status": "POSTED",
        "provider": "MOCK",
        **changes,
    }


def normalize(rows):
    return normalized_page(claim(), BankPage(tuple(rows), None), datetime.now(timezone.utc))


def test_quiltt_removed_status_cannot_fabricate_removal_evidence():
    page = normalize([bank(status="REMOVED")])
    assert page["accepted"] == []
    assert page["issues"] == [{"position": 0, "reason": "invalid_status"}]


def test_mock_explicit_removed_fact_is_retained_for_scoped_reconciliation():
    from datetime import date

    from fincopilot_api.providers.contracts import ProviderTransaction
    from fincopilot_financial_domain.models import SourceFacts
    from fincopilot_financial_domain.money import Money

    source = claim().model_copy(update={"adapter": "mock", "environment": "synthetic"})
    fact = SourceFacts(Money(-1000, "USD", 2), "debit_negative", date(2026, 12, 1), "removed")
    page = normalized_page(
        source,
        BankPage((ProviderTransaction("acct_synthetic", "explicit_tombstone", fact),), None),
        datetime.now(timezone.utc),
    )
    assert page["issues"] == []
    assert page["accepted"][0]["facts"]["status"] == "removed"


def runtime_descriptor():
    return {
        "cursor_key": bytes(range(32)).hex(),
        "sources": [
            {
                "tenant_id": str(uuid4()),
                "binding_id": str(uuid4()),
                "environment_id": "env_synthetic",
                "provider": {
                    "reference": "fixture",
                    "api_key": "synthetic-server-secret",
                    "environment": "sandbox",
                    "api_version": q.VERSION,
                },
            }
        ],
    }


def test_runtime_registry_is_explicit_sandbox_only_and_has_no_duplicate_sources():
    descriptor = runtime_descriptor()
    runtime = SyncRuntime.model_validate(descriptor)
    assert "synthetic-server-secret" not in repr(runtime)
    descriptor["sources"].append(descriptor["sources"][0])
    with pytest.raises(ValidationError):
        SyncRuntime.model_validate(descriptor)
    descriptor = runtime_descriptor()
    descriptor["sources"][0]["provider"]["environment"] = "production"
    with pytest.raises(ValidationError):
        SyncRuntime.model_validate(descriptor)


def test_runtime_file_requires_actual_platform_protection_and_rejects_duplicate_json(tmp_path):
    descriptor = runtime_descriptor()
    path = tmp_path / "sync.private.json"
    path.write_text(json.dumps(descriptor))
    path.chmod(0o600)
    if not hasattr(os, "O_NOFOLLOW"):
        with pytest.raises(TerminalFailure):
            load_sync_runtime(path)
        return
    assert load_sync_runtime(path).sources[0].tenant_id == UUID(
        descriptor["sources"][0]["tenant_id"]
    )
    path.chmod(0o644)
    with pytest.raises(TerminalFailure):
        load_sync_runtime(path)
    path.chmod(0o600)
    link = tmp_path / "linked.private.json"
    link.symlink_to(path)
    with pytest.raises(TerminalFailure):
        load_sync_runtime(link)
    path.write_text('{"cursor_key":"a","cursor_key":"b","sources":[]}')
    with pytest.raises(TerminalFailure):
        load_sync_runtime(path)


def test_exact_bank_fields_and_separate_null_temporal_provenance():
    item = normalize([bank(remoteData={"fingoal": "malformed enrichment"})])["accepted"][0]
    assert item["facts"]["amount_minor"] == "-900719925474099301"
    assert item["description"] == "Synthetic original description"
    assert item["authorized_date"] is item["posted_at"] is item["provider_updated_at"] is None
    assert item["schema"] == "quiltt/2026-04-01" and item["rule"] == "source-normalization-v1"
    assert "remoteData" not in item and "category" not in item


def test_partial_unknown_account_and_invalid_money_are_minimal_issues():
    result = normalize(
        [
            bank(),
            bank("invalid", amount=Decimal("-1.001")),
            bank("unmapped", account={"id": "foreign"}),
        ]
    )
    assert len(result["accepted"]) == 1
    assert result["issues"] == [
        {"position": 2, "reason": "unmapped_account"},
        {"position": 1, "reason": "invalid_amount"},
    ]
    assert "foreign" not in repr(result["issues"]) and "-1.001" not in repr(result["issues"])


def test_duplicate_external_references_have_no_first_or_last_winner():
    result = normalize([bank(), bank(amount=Decimal("-1.00"))])
    assert result["accepted"] == [] and len(result["issues"]) == 2
    assert {item["reason"] for item in result["issues"]} == {"duplicate_reference"}


@pytest.mark.parametrize("cursor", ["", 3, True])
def test_page_bounds_and_invalid_pagination(cursor):
    with pytest.raises(TerminalFailure):
        BankPage((), cursor)
    with pytest.raises(TerminalFailure):
        BankPage(tuple(range(101)), None)


def test_cursor_ciphertext_cannot_cross_runs_bindings_or_revisions():
    selected = claim()
    vault = CursorVault(bytes(range(32)))
    cursor = "synthetic_opaque_page"
    cipher = vault.seal(selected, cursor)
    assert cursor.encode() not in cipher
    advanced = selected.model_copy(
        update={"revision": 1, "cursor": base64.b64encode(cipher).decode()}
    )
    assert vault.open(advanced) == cursor
    for changed in [{"id": uuid4()}, {"binding": uuid4()}, {"revision": 2}, {"tenant": uuid4()}]:
        with pytest.raises(TerminalFailure):
            vault.open(advanced.model_copy(update=changed))
    assert cursor not in repr(advanced)


@pytest.mark.parametrize("server_auth", [False, True])
@pytest.mark.parametrize("changed_inventory", [False, True])
async def test_real_bank_only_http_projection_ignores_enrichment_and_checks_inventory(
    changed_inventory,
    server_auth,
):
    selected = claim()
    queries = []

    def respond(request):
        if server_auth:
            assert request.headers["Authorization"].startswith("Basic ")
            assert (
                base64.b64decode(request.headers["Authorization"][6:]).decode()
                == selected.profile_id + ":synthetic-server-secret"
            )
        else:
            assert request.headers["Authorization"].startswith("Bearer ")
        query = json.loads(request.content)["query"]
        queries.append(query)
        if query == q.CONNECTOR:
            data = {
                "profile": {"id": selected.profile_id},
                "connections": [{"id": "conn_synthetic", "provider": "MOCK", "status": "SYNCED"}],
                "accounts": [
                    {
                        "id": "acct_other" if changed_inventory else "acct_synthetic",
                        "kind": "DEPOSITORY",
                        "currencyCode": "USD",
                        "provider": "MOCK",
                        "connection": {"id": "conn_synthetic"},
                    }
                ],
            }
        else:
            assert (
                query == q.BANK_TRANSACTIONS
                and "remoteData" not in query
                and "fingoal" not in query
            )
            row = bank(remoteData={"fingoal": "malformed"})
            row["amount"] = -1
            data = {
                "profile": {"id": selected.profile_id},
                "transactions": {
                    "edges": [{"node": row}],
                    "pageInfo": {"hasNextPage": False, "endCursor": None},
                },
            }
        return httpx.Response(200, headers={"Quiltt-Version": q.VERSION}, json={"data": data})

    client = q.QuilttClient(
        q.QuilttConfig(reference="fixture", api_key=SecretStr("synthetic-server-secret")),
        httpx.MockTransport(respond),
    )
    reader = QuilttBankReader(
        client,
        q.ServerProfile(configuration_ref="fixture", profile_id=selected.profile_id)
        if server_auth
        else q.ProfileSession(
            configuration_ref="fixture",
            profile_id=selected.profile_id,
            token=SecretStr("synthetic-session-secret"),
        ),
    )
    try:
        if changed_inventory:
            with pytest.raises(TerminalFailure):
                await reader.fetch(selected, None)
            assert queries == [q.CONNECTOR]
        else:
            page = await reader.fetch(selected, None)
            assert len(page.rows) == 1 and page.next_cursor is None
            assert len(normalized_page(selected, page, datetime.now(timezone.utc))["accepted"]) == 1
    finally:
        await client.aclose()


def test_temporary_failure_only_exposes_closed_diagnostics():
    from fincopilot_api.initial_sync import SyncTemporaryFailure
    from sqlalchemy.exc import DBAPIError

    class Cancelled(Exception):
        sqlstate = "57014"

    for error, expected in [
        (DBAPIError("private", {}, Cancelled("private")), "db_cancelled"),
        (DBAPIError("private", {}, Exception("private")), "db_transient"),
        (TimeoutError("private"), "page_timeout"),
        (q.QuilttFailure(q.ErrorCode.UNAVAILABLE), "provider_unavailable"),
        (
            q.QuilttFailure(
                q.ErrorCode.UNAVAILABLE, transient_reason=q.QuilttTransientReason.RATE_LIMITED
            ),
            "rate_limited",
        ),
        (Exception("private"), "temporary"),
    ]:
        failure = SyncTemporaryFailure(7, cause=error)
        assert failure.reason == expected and failure.delay == 7
        assert "private" not in repr(vars(failure)) + str(failure)
