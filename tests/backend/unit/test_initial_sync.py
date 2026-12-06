import base64
import json
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import httpx2 as httpx
import pytest
from fincopilot_api.initial_sync import BankPage, CursorVault, SyncClaim, normalized_page
from fincopilot_api.providers import quiltt as q
from fincopilot_api.providers.sync_pages import QuilttBankReader
from fincopilot_api.worker.store import TerminalFailure
from pydantic import SecretStr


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
