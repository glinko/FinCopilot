"""Nonempty lifecycle DTOs over actual producers and restricted synthetic ledgers."""

from datetime import date, timedelta, timezone
from uuid import uuid4

import pytest
from fincopilot_api import analytics_lifecycle_routes
from fincopilot_api.balance_analytics import ReportingCalendar
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_economic_contributions import contribution_ledger as contribution_ledger
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import ledger as ledger
from test_insight_rules import POLICY, PRICE_SOURCE
from test_insight_rules import insight_ledger as insight_ledger
from test_privacy import clear_financial_consent
from test_privacy import privacy_http as privacy_http
from test_recurring_series import EVALUATED, SOURCE_PROFILE, acquire_recurring_source, seed
from test_recurring_series import recurring_ledger as recurring_ledger
from test_transfer_matching import bank_digest, manual_type, write

pytestmark = pytest.mark.integration
BASE = "/api/v1/analytics/owner"


def query(ledger, *, account=None):
    return {
        "view": "personal",
        "workspace_ids": [str(ledger[3].id)],
        "account_ids": [str((account or ledger[8]).id)],
        "start": "2026-08-01",
        "end_exclusive": "2026-11-01",
        "basis": "account_activity",
    }


async def send(client, headers, kind, action, q, **values):
    response = await client.post(
        BASE + "/" + kind + "/" + action, headers=headers, json={"query": q, **values}
    )
    return response


def decision(value, **changes):
    return {
        "expected_revision": value["revision"],
        "evidence_revision": value["current_evidence_revision"],
        "request_id": str(uuid4()),
        "confirmed": True,
        **changes,
    }


async def test_real_recurring_candidate_confirmation_capture_cas_and_incompatible_delivery(
    privacy_http, recurring_ledger
):
    ledger = recurring_ledger
    rows = await seed(ledger)
    before = await bank_digest(ledger)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    q = query(ledger)
    refresh = await send(client, headers, "recurring", "refresh", q, confirmed=True)
    assert refresh.status_code == 200, refresh.text
    items = refresh.json()["items"]
    assert len(items) == 1
    initial = items[0]
    assert initial["candidate"]["typical_amount"]["amount_minor"] == "1599"
    assert initial["candidate"]["cadence"] == "monthly"
    assert set(initial["candidate"]["transaction_ids"]) == {str(row.id) for row in rows}
    captured = await send(client, headers, "recurring", "read", q, id=initial["id"])
    assert captured.status_code == 200, captured.text
    assert captured.json()["candidate"]["delivery"] == "captured_requires_refresh"
    choice = decision(initial, state="confirmed", amount_minor="9007199254740993")
    body = {"id": initial["id"], "decision": choice, "confirmed": True}
    confirmed = await send(client, headers, "recurring", "review", q, **body)
    assert confirmed.status_code == 200, confirmed.text
    assert confirmed.json()["state"] == "confirmed"
    assert confirmed.json()["override"]["amount_minor"] == "9007199254740993"
    replay = await send(client, headers, "recurring", "review", q, **body)
    assert replay.status_code == 200 and replay.json() == confirmed.json()
    stale = await send(
        client,
        headers,
        "recurring",
        "review",
        q,
        id=initial["id"],
        confirmed=True,
        decision={**choice, "request_id": str(uuid4()), "state": "paused"},
    )
    assert stale.status_code == 409
    history = await send(client, headers, "recurring", "history", q, id=initial["id"], limit=1)
    assert history.status_code == 200, history.text
    assert history.json()["items"] and history.json()["next_revision"] is not None
    assert '"candidate"' not in history.text and '"amount_minor"' not in history.text
    await write(
        ledger,
        "recurring-source-8",
        -1599,
        expected=rows[0].source_revision,
        status="removed",
        transaction_date=date(2026, 8, 12),
        merchant_name="Independent synthetic subscription",
    )
    after_change = await bank_digest(ledger)
    incompatible = await send(client, headers, "recurring", "read", q, id=initial["id"])
    assert incompatible.status_code == 200, incompatible.text
    assert incompatible.json()["candidate"] == {
        "evidence_status": "incompatible",
        "requires_refresh": True,
    }
    assert incompatible.json()["effective_state"] == "needs_review"
    assert incompatible.json()["override"]["amount_minor"] == "9007199254740993"
    history = await send(client, headers, "recurring", "history", q, id=initial["id"])
    assert history.status_code == 200, history.text
    assert history.json()["coverage"] == "source_incompatible" and history.json()["items"] == []
    assert before != after_change and await bank_digest(ledger) == after_change
    await clear_financial_consent(ledger[0], actor, ledger[3].id)
    assert (
        await send(client, headers, "recurring", "read", q, id=initial["id"])
    ).status_code == 404
    assert (
        await send(client, headers, "recurring", "history", q, id=initial["id"])
    ).status_code == 404


async def test_real_quality_insight_dismiss_feedback_replay_and_history_preserve_source_facts(
    privacy_http, insight_ledger
):
    ledger = insight_ledger
    row = await write(ledger, "http-quality-source", -1200, transaction_date=date(2026, 10, 12))
    await manual_type(ledger, row, "expense")
    before = await bank_digest(ledger)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    q = query(ledger)
    refreshed = await send(client, headers, "insights", "refresh", q, confirmed=True)
    assert refreshed.status_code == 200, refreshed.text
    value = next(
        item for item in refreshed.json()["items"] if item["rule_id"] == "data_quality_issue"
    )
    assert value["content"]["rule_id"] == "data_quality_issue"
    assert all(isinstance(fact, str) for fact in value["content"]["facts"].values())
    current = await send(client, headers, "insights", "read", q, id=value["id"])
    assert current.status_code == 200, current.text
    assert current.json()["content"] is not None
    dismiss = decision(current.json())
    hidden = await send(
        client, headers, "insights", "dismiss", q, id=value["id"], confirmed=True, decision=dismiss
    )
    assert hidden.status_code == 200 and hidden.json()["state"] == "dismissed", hidden.text
    replay = await send(
        client, headers, "insights", "dismiss", q, id=value["id"], confirmed=True, decision=dismiss
    )
    assert replay.status_code == 200 and replay.json() == hidden.json()
    stale = await send(
        client,
        headers,
        "insights",
        "dismiss",
        q,
        id=value["id"],
        confirmed=True,
        decision={**dismiss, "request_id": str(uuid4())},
    )
    assert stale.status_code == 409
    feedback = decision(hidden.json(), action="helpful")
    helpful = await send(
        client,
        headers,
        "insights",
        "feedback",
        q,
        id=value["id"],
        confirmed=True,
        decision=feedback,
    )
    assert helpful.status_code == 200, helpful.text
    assert helpful.json()["state"] == "dismissed" and helpful.json()["feedback"] == "helpful"
    replay = await send(
        client,
        headers,
        "insights",
        "feedback",
        q,
        id=value["id"],
        confirmed=True,
        decision=feedback,
    )
    assert replay.status_code == 200 and replay.json() == helpful.json()
    reviewed = await send(
        client,
        headers,
        "insights",
        "feedback",
        q,
        id=value["id"],
        confirmed=True,
        decision=decision(helpful.json(), action="reviewed"),
    )
    assert reviewed.status_code == 200 and reviewed.json()["reviewed"] is True, reviewed.text
    assert reviewed.json()["state"] == "dismissed"
    history = await send(client, headers, "insights", "history", q, id=value["id"], limit=1)
    assert history.status_code == 200, history.text
    assert history.json()["items"] and history.json()["next_revision"] is not None
    assert (
        '"content"' not in history.text
        and '"facts"' not in history.text
        and '"amount_minor"' not in history.text
    )
    assert await bank_digest(ledger) == before
    await clear_financial_consent(ledger[0], actor, ledger[3].id)
    assert (await send(client, headers, "insights", "read", q, id=value["id"])).status_code == 404
    assert (
        await send(client, headers, "insights", "history", q, id=value["id"])
    ).status_code == 404


@pytest.mark.parametrize("trusted_history_source", [PRICE_SOURCE], indirect=True)
async def test_real_price_insight_exact_content_and_captured_incompatible_states(
    privacy_http, insight_ledger, trusted_history_source, monkeypatch
):
    ledger = insight_ledger
    _, rows = await acquire_recurring_source(ledger, trusted_history_source)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    account = trusted_history_source[2]["cash"]
    q = query(ledger, account=account)

    class Clock:
        @staticmethod
        def now(zone):
            return EVALUATED + timedelta(seconds=30)

    monkeypatch.setattr(analytics_lifecycle_routes, "datetime", Clock)
    app = client._transport.app
    app.state.analytics_profile = SOURCE_PROFILE
    app.state.analytics_insight_policy = POLICY
    app.state.analytics_calendar = ReportingCalendar(
        "http-explicit-test-utc", timezone.utc, (ledger[3].id,)
    )
    before = await bank_digest(ledger)
    refreshed = await send(client, headers, "insights", "refresh", q, confirmed=True)
    assert refreshed.status_code == 200, refreshed.text
    value = next(
        item for item in refreshed.json()["items"] if item["rule_id"] == "recurring_price_increase"
    )
    facts = value["content"]["facts"]
    assert facts["old_amount_minor"] == "6000" and facts["new_amount_minor"] == "7500"
    assert facts["change_minor"] == "1500" and facts["currency"] == "USD"
    assert set(value["content"]["evidence_refs"]) == {str(row.id) for row in rows}
    captured = await send(client, headers, "insights", "read", q, id=value["id"])
    assert captured.status_code == 200, captured.text
    assert (
        captured.json()["effective_state"] == "invalidated" and captured.json()["content"] is None
    )
    history = await send(client, headers, "insights", "history", q, id=value["id"])
    assert (
        history.status_code == 200 and history.json()["coverage"] == "captured_requires_refresh"
    ), history.text
    assert history.json()["items"] == []
    assert await bank_digest(ledger) == before
    latest = max(rows, key=lambda row: row.facts.transaction_date)
    await write(
        ledger,
        "independent-price-10",
        -9000,
        target=account,
        expected=latest.source_revision,
        transaction_date=date(2026, 10, 12),
        merchant_name="Independent price utility",
    )
    incompatible = await send(client, headers, "insights", "read", q, id=value["id"])
    assert incompatible.status_code == 200, incompatible.text
    assert (
        incompatible.json()["content"] is None
        and incompatible.json()["effective_state"] == "invalidated"
    )
    history = await send(client, headers, "insights", "history", q, id=value["id"])
    assert history.status_code == 200 and history.json()["coverage"] == "source_incompatible", (
        history.text
    )
    assert history.json()["items"] == []
