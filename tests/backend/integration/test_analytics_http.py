"""P2-15 actual cookie-BFF analytics over restricted PostgreSQL and synthetic facts."""

from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import finance
from fincopilot_api.workspace_authorization import resolve_scope
from test_analytics_scope import scoped_sources as scoped_sources
from test_finance import facts, imported
from test_finance import ledger as ledger
from test_privacy import clear_financial_consent
from test_privacy import privacy_http as privacy_http

pytestmark = pytest.mark.integration
BASE = "/api/v1/analytics/owner"


def query(ledger, *, index=3, view="personal", **changes):
    return {
        "view": view,
        "workspace_ids": [str(ledger[index].id)],
        "start": "2026-11-01",
        "end_exclusive": "2026-12-01",
        **changes,
    }


async def test_owner_analytics_bff_auth_csrf_tenant_and_generation_are_current(
    privacy_http, ledger
):
    client, login, actor, _, _, _ = privacy_http
    body = {"query": query(ledger)}
    path = BASE + "/evidence/page"
    assert (await client.post(path, json=body)).status_code == 401
    headers = await login(actor)
    for omitted in ("Origin", "X-CSRF-Token"):
        denied = await client.post(
            path, json=body, headers={k: v for k, v in headers.items() if k != omitted}
        )
        assert denied.status_code == 403
    assert (
        await client.post(
            path,
            json=body,
            headers={
                **headers,
                "X-Session-Generation": "f" * 64,
            },
        )
    ).status_code == 409
    assert (
        await client.post(path, json=body, headers={**headers, "X-Tenant-Id": str(uuid4())})
    ).status_code == 404
    assert (
        await client.post(path, json=body, headers={**headers, "Authorization": "Bearer denied"})
    ).status_code == 401
    allowed = await client.post(path, json=body, headers=headers)
    assert allowed.status_code == 200, allowed.text
    assert allowed.headers["cache-control"] == "no-store"


async def test_actual_owner_evidence_preserves_large_money_date_and_revision(privacy_http, ledger):
    tx = await imported(ledger, amount=-9007199254740993)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    page = await client.post(BASE + "/evidence/page", headers=headers, json={"query": selected})
    assert page.status_code == 200, page.text
    value = page.json()
    assert len(value["items"]) == len(value["evidence"]) == 1
    record = value["items"][0]["transaction"]
    assert record["id"] == str(tx.id)
    assert record["amount"]["amount_minor"] == "-9007199254740993"
    assert record["transaction_date"] == "2026-11-25"
    assert value["evidence"][0]["scope_key"] == value["scope_key"]
    assert len(value["revision"]) == 64 and len(value["cache_key"]) == 64
    resolved = await client.post(
        BASE + "/evidence/resolve",
        headers=headers,
        json={
            "query": selected,
            "reference": value["evidence"][0],
        },
    )
    assert resolved.status_code == 200, resolved.text
    assert resolved.json() == value["items"][0]


async def test_actual_personal_business_a_business_b_scopes_do_not_share_evidence(
    privacy_http, ledger, scoped_sources
):
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    pages = {}
    for name, index, view in (
        ("personal", 3, "personal"),
        ("business_a", 4, "business"),
        ("business_b", 5, "business"),
    ):
        selected = query(ledger, index=index, view=view)
        response = await client.post(
            BASE + "/evidence/page", headers=headers, json={"query": selected}
        )
        assert response.status_code == 200, response.text
        pages[name] = response.json()
        assert [row["transaction"]["id"] for row in pages[name]["items"]] == [
            str(scoped_sources[name][1].id)
        ]
    assert len({page["scope_key"] for page in pages.values()}) == 3
    assert len({page["cache_key"] for page in pages.values()}) == 3
    denied = await client.post(
        BASE + "/evidence/resolve",
        headers=headers,
        json={
            "query": query(ledger, index=4, view="business"),
            "reference": pages["personal"]["evidence"][0],
        },
    )
    assert denied.status_code == 404
    wrong_context = await client.post(
        BASE + "/evidence/page",
        headers=headers,
        json={
            "query": query(ledger, index=4, view="personal"),
        },
    )
    assert wrong_context.status_code == 404


async def test_actual_other_owner_and_forged_account_cannot_select_analytics(privacy_http, ledger):
    await imported(ledger)
    client, login, actor, stranger, *_ = privacy_http
    headers = await login(stranger)
    denied = await client.post(
        BASE + "/evidence/page", headers=headers, json={"query": query(ledger)}
    )
    assert denied.status_code == 404
    assert "items" not in denied.json()
    headers = await login(actor)
    denied = await client.post(
        BASE + "/evidence/page",
        headers=headers,
        json={
            "query": query(ledger, account_ids=[str(uuid4())]),
        },
    )
    assert denied.status_code == 404


async def test_actual_owner_evidence_revision_fails_after_bank_correction(privacy_http, ledger):
    tx = await imported(ledger)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    previous = await client.post(BASE + "/evidence/page", headers=headers, json={"query": selected})
    assert previous.status_code == 200, previous.text
    reference = previous.json()["evidence"][0]
    async with tenant_transaction(ledger[0], actor) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.import_transaction(
            context, scope, ledger[8].id, "transaction", facts(-130000), 1
        )
    stale = await client.post(
        BASE + "/evidence/resolve",
        headers=headers,
        json={
            "query": selected,
            "reference": reference,
        },
    )
    assert stale.status_code == 409
    assert "amount_minor" not in stale.text
    fresh = await client.post(BASE + "/evidence/page", headers=headers, json={"query": selected})
    assert fresh.status_code == 200, fresh.text
    assert fresh.json()["items"][0]["transaction"]["id"] == str(tx.id)
    assert fresh.json()["items"][0]["transaction"]["amount"]["amount_minor"] == "-130000"
    assert fresh.json()["evidence"][0]["revision"] != reference["revision"]


async def test_actual_owner_evidence_is_denied_after_processing_consent_revocation(
    privacy_http, ledger
):
    await imported(ledger)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    previous = await client.post(BASE + "/evidence/page", headers=headers, json={"query": selected})
    assert previous.status_code == 200, previous.text
    reference = previous.json()["evidence"][0]
    await clear_financial_consent(ledger[0], actor, ledger[3].id)
    stale = await client.post(
        BASE + "/evidence/resolve",
        headers=headers,
        json={
            "query": selected,
            "reference": reference,
        },
    )
    assert stale.status_code == 404
    assert "amount_minor" not in stale.text
    for endpoint in ("spending", "cashflow", "balances", "evidence/page"):
        denied = await client.post(BASE + "/" + endpoint, headers=headers, json={"query": selected})
        assert denied.status_code == 404


@pytest.mark.parametrize("endpoint", ["spending", "cashflow", "balances", "trends", "readiness"])
async def test_actual_analytics_producer_http_schema_never_invents_readiness(
    privacy_http, ledger, endpoint
):
    await imported(ledger)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    body = {"query": query(ledger)}
    if endpoint == "trends":
        body.update(previous_start="2026-10-01", previous_end_exclusive="2026-11-01")
    elif endpoint == "readiness":
        body["metric_id"] = "gross_spending"
    response = await client.post(BASE + "/" + endpoint, headers=headers, json=body)
    assert response.status_code == 200, response.text
    value = response.json()
    assert (
        len(value["scope_key"]) == len(value["authority_revision"]) == len(value["revision"]) == 64
    )
    assert value["evaluated_at"].endswith("Z")
    if endpoint == "spending":
        assert value["report"]["groups"][0]["complete"] is None
        assert "metric_policy_unconfigured" in value["report"]["groups"][0]["missing_requirements"]
    elif endpoint == "readiness":
        assert value["status"] in {"unknown", "not_ready"}
        assert value["value"] is None
        assert "metric_policy_unconfigured" in value["groups"][0]["missing_requirements"]
    elif endpoint == "balances":
        assert value["report"]["groups"][0]["cash_current"]["complete"] is None
        assert value["report"]["groups"][0]["cash_current"]["observed"] is None
        assert "metric_windows" not in value
