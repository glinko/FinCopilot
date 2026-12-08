"""ADR-022 real BFF recipient, independent fixed SQL grants and source negatives."""

from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import attribution, finance
from fincopilot_api.workspace_authorization import resolve_scope
from sqlalchemy import text
from test_attribution import expense, share
from test_attribution import reviewed as reviewed
from test_finance import facts
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_privacy import clear_financial_consent
from test_privacy import privacy_http as privacy_http

pytestmark = pytest.mark.integration
BASE = "/api/v1/business-projections"
FIELDS = {
    "id",
    "business_id",
    "amount_minor",
    "currency",
    "currency_exponent",
    "date",
    "merchant",
    "purpose",
}


@pytest.fixture
async def shared_http(privacy_http, reviewed, ledger):
    await expense(ledger, reviewed)
    identity = await share(ledger, reviewed)
    client, login, _, recipient, *_ = privacy_http
    headers = await login(recipient)
    yield client, login, headers, identity, reviewed


async def test_recipient_read_is_eight_fields_only_and_never_source_access(
    shared_http, ledger, monkeypatch
):
    client, _, headers, identity, tx = shared_http
    from fincopilot_api.providers.quiltt import QuilttClient

    def denied(*args, **kwargs):
        raise AssertionError("Recipient reads must stay local")

    monkeypatch.setattr(QuilttClient, "__init__", denied)
    response = await client.get(
        f"{BASE}/{identity}?fields=account_id,source_amount", headers=headers
    )
    assert response.status_code == 200, response.text
    value = response.json()
    assert set(value) == FIELDS
    assert value["id"] == str(identity) and value["business_id"] == str(ledger[4].id)
    assert (
        value["amount_minor"] == "-84000"
        and value["currency"] == "USD"
        and value["purpose"] == "business"
    )
    assert "no-store" in response.headers["cache-control"]
    for path in (
        f"/api/v1/accounts/{ledger[8].id}",
        f"/api/v1/transactions/{tx.id}",
        f"/api/v1/financial/transactions/{tx.id}",
        f"/api/v1/financial/transactions/{tx.id}/history",
    ):
        assert (
            await client.get(path, headers=headers, params={"mode": "unified"})
        ).status_code == 404
    source = await client.get(
        "/api/v1/financial/transactions", headers=headers, params={"mode": "unified"}
    )
    assert source.status_code == 200 and source.json()["items"] == []


async def test_list_is_only_visible_rows_bounded_and_no_total(shared_http, ledger):
    client, _, headers, identity, tx = shared_http
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        second = await attribution.grant(
            context,
            tx.id,
            (await attribution.snapshot(context, tx.id))["input_token"],
            ledger[4].id,
            ledger[2].id,
            uuid4(),
        )
    page = await client.get(
        BASE, headers=headers, params={"business_id": str(ledger[4].id), "limit": 1}
    )
    assert page.status_code == 200, page.text
    assert set(page.json()) == {"items", "next_offset"} and page.json()["next_offset"] == 1
    assert set(page.json()["items"][0]) == FIELDS
    other = await client.get(
        BASE, headers=headers, params={"business_id": str(ledger[4].id), "limit": 1, "offset": 1}
    )
    assert other.status_code == 200 and other.json()["next_offset"] is None
    assert {page.json()["items"][0]["id"], other.json()["items"][0]["id"]} == {
        str(identity),
        str(second),
    }
    for query in ({"limit": 26}, {"offset": 10001}):
        assert (
            await client.get(
                BASE, headers=headers, params={"business_id": str(ledger[4].id), **query}
            )
        ).status_code == 422
    assert (
        await client.get(BASE, headers=headers, params={"business_id": str(ledger[5].id)})
    ).status_code == 404


async def test_membership_without_grant_and_owner_are_not_recipient_bypass(
    privacy_http, reviewed, ledger
):
    client, login, owner, recipient, *_ = privacy_http
    headers = await login(recipient)
    page = await client.get(BASE, headers=headers, params={"business_id": str(ledger[4].id)})
    assert page.status_code == 200 and page.json() == {"items": [], "next_offset": None}
    assert (await client.get(f"{BASE}/{uuid4()}", headers=headers)).status_code == 404
    await expense(ledger, reviewed)
    identity = await share(ledger, reviewed)
    headers = await login(owner)
    assert (await client.get(f"{BASE}/{identity}", headers=headers)).status_code == 404


async def test_foreign_tenant_admin_and_stale_session_are_denied(
    shared_http, ledger, second_tenant
):
    client, _, headers, identity, _ = shared_http
    assert (
        await client.get(
            f"{BASE}/{identity}", headers={**headers, "X-Session-Generation": "0" * 64}
        )
    ).status_code == 409
    selected = await client.post(
        "/api/auth/tenant",
        headers={key: value for key, value in headers.items() if key != "X-Tenant-Id"},
        json={
            "tenant_id": str(second_tenant[1].tenant_id),
            "session_generation": headers["X-Session-Generation"],
        },
    )
    assert selected.status_code == 200, selected.text
    foreign = {
        **headers,
        "X-Tenant-Id": str(second_tenant[1].tenant_id),
        "X-Session-Generation": selected.json()["session_generation"],
    }
    assert (await client.get(f"{BASE}/{identity}", headers=foreign)).status_code == 404
    assert (
        await client.get(BASE, headers=foreign, params={"business_id": str(ledger[4].id)})
    ).status_code == 404
    client.cookies.clear()
    assert (await client.get(f"{BASE}/{identity}", headers=foreign)).status_code == 401


@pytest.mark.parametrize("change", ["revoke", "consent", "source", "membership"])
async def test_projection_authority_changes_invalidate_http_reads(
    shared_http, ledger, migration_engine, change
):
    client, _, headers, identity, tx = shared_http
    if change == "membership":
        with migration_engine.begin() as db:
            params = {
                "tenant": ledger[3].tenant_id,
                "business": ledger[4].id,
                "recipient": ledger[2].id,
            }
            for role in ("Viewer", "Accountant"):
                # Use an existing valid role; changing away and back advances the
                # existing disclosure generation, never revives the captured grant.
                db.execute(
                    text(
                        "UPDATE app.memberships SET role=CAST(:role AS app.workspace_role) WHERE tenant_id=:tenant AND workspace_id=:business AND user_id=:recipient"
                    ),
                    {**params, "role": role},
                )
    else:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            if change == "revoke":
                await attribution.revoke(context, identity)
            elif change == "source":
                await finance.import_transaction(
                    context,
                    await resolve_scope(context, "unified", None),
                    ledger[8].id,
                    "transaction",
                    facts(-120100),
                    1,
                )
        if change == "consent":
            await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    unknown = await client.get(f"{BASE}/{uuid4()}", headers=headers)
    denied = await client.get(f"{BASE}/{identity}", headers=headers)
    assert denied.status_code == unknown.status_code == 404
    assert set(denied.json()) == set(unknown.json()) == {"error"}
    page = await client.get(BASE, headers=headers, params={"business_id": str(ledger[4].id)})
    assert page.status_code == 200 and page.json() == {"items": [], "next_offset": None}
