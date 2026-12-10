"""Actual BFF lifecycle decisions, typed producers and recipient evidence."""

from datetime import timedelta, timezone
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import attribution, privacy
from fincopilot_api.balance_analytics import ReportingCalendar
from sqlalchemy import text
from test_analytics_scope import PROJECTION_FIELDS
from test_analytics_scope import granted_parts as granted_parts
from test_attribution import reviewed as reviewed
from test_finance import ledger as ledger
from test_liquidity import NOW, PROFILE, setup
from test_planning_inputs import occurrence_data, plan_data
from test_planning_inputs import planning_ledger as planning_ledger
from test_privacy import clear_financial_consent
from test_privacy import privacy_http as privacy_http

pytestmark = pytest.mark.integration
BASE = "/api/v1/analytics/owner"


async def test_today_plan_picker_reads_current_owner_only_and_does_not_write(
    privacy_http, planning_ledger
):
    ledger = planning_ledger
    _, plan = await setup(ledger)
    client, login, actor, stranger, *_ = privacy_http
    headers = await login(actor)
    body = {"query": query(ledger)}
    first = await client.post(BASE + "/plans/list", headers=headers, json=body)
    assert first.status_code == 200, first.text
    assert [row["id"] for row in first.json()] == [str(plan.id)]
    assert first.json()[0]["owner_id"] == str(actor.id)
    assert first.json()[0]["revision"] == plan.revision
    again = await client.post(BASE + "/plans/list", headers=headers, json=body)
    assert again.status_code == 200 and again.json() == first.json()
    wrong = await client.post(
        BASE + "/plans/list", headers={**headers, "X-Tenant-Id": str(uuid4())}, json=body
    )
    assert wrong.status_code == 404 and "items" not in wrong.json()
    headers = await login(stranger)
    denied = await client.post(BASE + "/plans/list", headers=headers, json=body)
    assert denied.status_code == 404 and str(plan.id) not in denied.text


async def test_today_plan_picker_rechecks_source_consent_and_has_no_worker_or_raw_table_grant(
    privacy_http, planning_ledger
):
    ledger = planning_ledger
    await setup(ledger)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        assert not (
            await context.session.execute(
                text(
                    "SELECT has_function_privilege('fincopilot_worker','app.planning_plan_list(uuid)','EXECUTE')"
                )
            )
        ).scalar_one()
        assert not (
            await context.session.execute(
                text("SELECT has_table_privilege('fincopilot_app','app.planning_plans','SELECT')")
            )
        ).scalar_one()
        consent = next(
            value
            for value in await privacy.list_consents(context, limit=100)
            if value.workspace_id == ledger[3].id and value.purpose == "financial_data"
        )
        await privacy.revoke(context, consent.id)
    try:
        denied = await client.post(
            BASE + "/plans/list", headers=headers, json={"query": query(ledger)}
        )
        assert denied.status_code == 404
    finally:
        await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)


def query(ledger):
    return {
        "view": "personal",
        "workspace_ids": [str(ledger[3].id)],
        "account_ids": [str(ledger[8].id)],
        "start": "2026-11-01",
        "end_exclusive": "2027-01-01",
        "basis": "cash_movement",
    }


async def test_planning_http_prepare_write_retry_cas_calendar_and_occurrence(
    privacy_http, planning_ledger
):
    ledger = planning_ledger
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    q = query(ledger)
    data = plan_data(ledger).model_dump(mode="json")
    proof = await client.post(
        BASE + "/plans/prepare", headers=headers, json={"query": q, "data": data}
    )
    assert proof.status_code == 200, proof.text
    decision = {
        "id": str(uuid4()),
        "expected_revision": 0,
        "request_id": str(uuid4()),
        "evidence_revision": proof.json()["evidence_revision"],
        "confirmed": True,
    }
    body = {"query": q, "data": data, "decision": decision, "confirmed": True}
    first = await client.post(BASE + "/plans/write", headers=headers, json=body)
    assert first.status_code == 200, first.text
    saved = first.json()
    assert saved["revision"] == 1
    replay = await client.post(BASE + "/plans/write", headers=headers, json=body)
    assert replay.status_code == 200 and replay.json() == saved
    stale = await client.post(
        BASE + "/plans/write",
        headers=headers,
        json={**body, "decision": {**decision, "request_id": str(uuid4())}},
    )
    assert stale.status_code == 409
    read = await client.post(
        BASE + "/plans/read", headers=headers, json={"query": q, "id": saved["id"]}
    )
    assert read.status_code == 200 and read.json() == saved
    event = occurrence_data(ledger, minor=9007199254740993).model_dump(mode="json")
    event_body = {
        "query": q,
        "plan_id": saved["id"],
        "data": event,
        "decision": {
            "expected_revision": 0,
            "request_id": str(uuid4()),
            "evidence_revision": saved["current_evidence_revision"],
            "confirmed": True,
        },
        "confirmed": True,
    }
    occurrence = await client.post(BASE + "/occurrences/write", headers=headers, json=event_body)
    assert occurrence.status_code == 200, occurrence.text
    assert occurrence.json()["amount"]["minimum"]["amount_minor"] == "9007199254740993"
    replay = await client.post(BASE + "/occurrences/write", headers=headers, json=event_body)
    assert replay.status_code == 200 and replay.json() == occurrence.json()
    read = await client.post(
        BASE + "/occurrences/read", headers=headers, json={"query": q, "id": event["id"]}
    )
    assert read.status_code == 200 and read.json() == occurrence.json()
    missing_clock = await client.post(
        BASE + "/plans/calendar", headers=headers, json={"query": q, "id": saved["id"]}
    )
    assert missing_clock.status_code == 503
    client._transport.app.state.analytics_calendar = ReportingCalendar(
        "p215-explicit-test-utc", timezone.utc, (ledger[3].id,)
    )
    calendar = await client.post(
        BASE + "/plans/calendar", headers=headers, json={"query": q, "id": saved["id"]}
    )
    assert calendar.status_code == 200, calendar.text
    assert calendar.json()["prepared"]["estimate"] is None
    assert calendar.json()["items"][0]["amount"]["minimum"]["amount_minor"] == "9007199254740993"


async def test_liquidity_http_uses_actual_server_policy_and_reports_unavailable(
    privacy_http, planning_ledger, monkeypatch
):
    from fincopilot_api import analytics_lifecycle_routes

    _, plan = await setup(planning_ledger)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    body = {"query": query(planning_ledger), "id": str(plan.id)}
    unavailable = await client.post(BASE + "/liquidity", headers=headers, json=body)
    assert unavailable.status_code == 200, unavailable.text
    assert unavailable.json()["report"]["primary"] is None
    assert unavailable.json()["report"]["readiness"] == "not_ready"

    class Clock:
        @staticmethod
        def now(zone):
            return NOW + timedelta(minutes=1)

    monkeypatch.setattr(analytics_lifecycle_routes, "datetime", Clock)
    app = client._transport.app
    app.state.analytics_profile = PROFILE
    app.state.analytics_calendar = ReportingCalendar(
        "p215-explicit-test-utc", timezone.utc, (planning_ledger[3].id,)
    )
    ready = await client.post(BASE + "/liquidity", headers=headers, json=body)
    assert ready.status_code == 200, ready.text
    assert ready.json()["report"]["primary"]["estimate"]["amount_minor"] == "74200"
    assert ready.json()["report"]["conditional"] is None


async def test_recurring_and_insight_refresh_are_explicit_and_reads_do_not_refresh(
    privacy_http, planning_ledger
):
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    q = {**query(planning_ledger), "basis": "account_activity"}
    for kind in ("recurring", "insights"):
        page = await client.post(BASE + f"/{kind}/page", headers=headers, json={"query": q})
        assert page.status_code == 200 and page.json()["items"] == []
        for changes in ({}, {"confirmed": False}, {"confirmed": 1}):
            denied = await client.post(
                BASE + f"/{kind}/refresh", headers=headers, json={"query": q, **changes}
            )
            assert denied.status_code == 422
        refreshed = await client.post(
            BASE + f"/{kind}/refresh", headers=headers, json={"query": q, "confirmed": True}
        )
        assert refreshed.status_code == 200, refreshed.text
        assert isinstance(refreshed.json()["items"], list)
        page = await client.post(BASE + f"/{kind}/page", headers=headers, json={"query": q})
        assert page.status_code == 200, page.text


async def test_recipient_http_exact_minimized_paging_and_immediate_revoke(
    privacy_http, ledger, granted_parts
):
    client, login, _, recipient, *_ = privacy_http
    headers = await login(recipient)
    first, second, duplicate, *_ = granted_parts
    q = {
        "business_id": str(ledger[4].id),
        "projection_ids": [str(first), str(second), str(duplicate)],
    }
    path = "/api/v1/analytics/recipient"
    summary = await client.post(path + "/summary", headers=headers, json=q)
    assert summary.status_code == 200, summary.text
    assert summary.json()["data"]["totals"][0]["amount_minor"] == "15000"
    assert len(summary.json()["data"]["items"]) == 2
    for item in summary.json()["data"]["items"]:
        assert set(item) == PROJECTION_FIELDS
    page = await client.post(
        path + "/evidence/page", headers=headers, json={"selection": q, "limit": 1}
    )
    assert page.status_code == 200, page.text
    assert len(page.json()["items"]) == 1 and page.json()["next_offset"] == 1
    ref = page.json()["evidence"][0]
    resolved = await client.post(
        path + "/evidence/resolve", headers=headers, json={"selection": q, "reference": ref}
    )
    assert resolved.status_code == 200 and set(resolved.json()) == PROJECTION_FIELDS
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await attribution.revoke(context, first)
    revoked = await client.post(path + "/summary", headers=headers, json=q)
    assert revoked.status_code in {404, 409}
    old_ref = await client.post(
        path + "/evidence/resolve", headers=headers, json={"selection": q, "reference": ref}
    )
    assert old_ref.status_code in {404, 409}
