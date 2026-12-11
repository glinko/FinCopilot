"""P2-18 metric drill-down replay through real cookie-BFF and restricted SQL."""

from dataclasses import replace
from datetime import date
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import finance
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.models import ClassificationInput
from test_analytics_http import query
from test_analytics_scope import scoped_sources as scoped_sources
from test_finance import facts, imported
from test_finance import ledger as ledger
from test_privacy import clear_financial_consent
from test_privacy import privacy_http as privacy_http

pytestmark = pytest.mark.integration
BASE = "/api/v1/analytics/owner"


async def test_comparison_evidence_replays_both_exact_producer_queries_and_rejects_stale_previous(
    privacy_http, ledger
):
    current = await imported(ledger, amount=-10000)
    client, login, actor, *_ = privacy_http
    async with tenant_transaction(ledger[0], actor) as context:
        scope = await resolve_scope(context, "unified", None)
        previous = await finance.import_transaction(
            context,
            scope,
            ledger[8].id,
            "metric-prior",
            replace(facts(-6000), transaction_date=date(2026, 10, 25)),
        )
        for row in (current, previous):
            await finance.classify(
                context,
                scope,
                row.id,
                1,
                0,
                ClassificationInput(purpose="personal", economic_type="expense"),
            )
    headers = await login(actor)
    selected = query(ledger)
    comparison = await client.post(
        BASE + "/trends",
        headers=headers,
        json={
            "query": selected,
            "previous_start": "2026-10-01",
            "previous_end_exclusive": "2026-11-01",
        },
    )
    assert comparison.status_code == 200, comparison.text
    value = comparison.json()
    prior_query = value["previous_query"]
    assert prior_query["start"] == "2026-10-01" and prior_query["end_exclusive"] == "2026-11-01"
    assert set(prior_query["account_ids"]) == {str(ledger[8].id), str(ledger[9].id)}
    assert value["scope_key"] != value["previous_scope_key"]
    metric = next(
        item
        for item in value["report"]["groups"][0]["metrics"]
        if item["metric_id"] == "net_spending"
    )
    assert metric["current_ids"] == [str(current.id)]
    assert metric["previous_ids"] == [str(previous.id)]
    assert metric["current_observed"]["amount_minor"] == "10000"
    assert metric["previous_observed"]["amount_minor"] == "6000"
    for selector, revision, scope_key, identity, amount in (
        (selected, value["current_source_revision"], value["scope_key"], current.id, "-10000"),
        (
            prior_query,
            value["previous_source_revision"],
            value["previous_scope_key"],
            previous.id,
            "-6000",
        ),
    ):
        replayed = await client.post(
            BASE + "/evidence/metric",
            headers=headers,
            json=body(selector, {"source_revision": revision}, identity),
        )
        assert replayed.status_code == 200, replayed.text
        replay = replayed.json()
        assert replay["scope_key"] == scope_key
        assert replay["authority_revision"] == value["authority_revision"]
        assert replay["source_revision"] == revision
        assert replay["items"][0]["transaction"]["id"] == str(identity)
        assert replay["items"][0]["transaction"]["amount"]["amount_minor"] == amount
    # The producer pins the actual account inventory. Merely changing dates in
    # the original null-account query must not manufacture the same proof.
    naive = {
        **selected,
        "start": prior_query["start"],
        "end_exclusive": prior_query["end_exclusive"],
    }
    mismatched = await client.post(
        BASE + "/evidence/metric",
        headers=headers,
        json=body(naive, {"source_revision": value["previous_source_revision"]}, previous.id),
    )
    assert mismatched.status_code == 409 and "items" not in mismatched.json()
    async with tenant_transaction(ledger[0], actor) as context:
        await finance.import_transaction(
            context,
            await resolve_scope(context, "unified", None),
            ledger[8].id,
            "metric-prior",
            replace(facts(-6500), transaction_date=date(2026, 10, 25)),
            1,
        )
    stale = await client.post(
        BASE + "/evidence/metric",
        headers=headers,
        json=body(prior_query, {"source_revision": value["previous_source_revision"]}, previous.id),
    )
    assert stale.status_code == 409 and "amount_minor" not in stale.text


async def source(client, headers, selected):
    response = await client.post(BASE + "/cashflow", headers=headers, json={"query": selected})
    assert response.status_code == 200, response.text
    return response.json()


def body(selected, report, *identities):
    return {
        "query": selected,
        "source_revision": report["source_revision"],
        "transaction_ids": [str(identity) for identity in identities],
    }


async def test_metric_evidence_replays_exact_cashflow_source_and_preserves_bank_provenance(
    privacy_http, ledger
):
    row = await imported(ledger, amount=-9007199254740993)
    client, login, actor, *_ = privacy_http
    async with tenant_transaction(ledger[0], actor) as context:
        await finance.classify(
            context,
            await resolve_scope(context, "unified", None),
            row.id,
            1,
            0,
            ClassificationInput(purpose="personal", economic_type="expense"),
        )
    headers = await login(actor)
    selected = query(ledger)
    report = await source(client, headers, selected)
    spending = report["income"]["groups"][0]["spending"]
    assert spending["observed"]["net"]["amount_minor"] == "9007199254740993"
    assert spending["observed"]["transaction_ids"] == [str(row.id)]
    assert any(
        bucket["dimension"] == "category" and str(row.id) in bucket["amounts"]["transaction_ids"]
        for bucket in spending["buckets"]
    )
    response = await client.post(
        BASE + "/evidence/metric", headers=headers, json=body(selected, report, row.id)
    )
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    value = response.json()
    assert value["scope_key"] == report["scope_key"]
    assert value["authority_revision"] == report["authority_revision"]
    assert value["source_revision"] == report["source_revision"]
    assert value["coverage"] == "bounded_local_window" and not value["truncated"]
    assert len(value["items"]) == len(value["evidence"]) == 1
    record = value["items"][0]
    assert record["transaction"]["id"] == str(row.id)
    assert record["transaction"]["amount"]["amount_minor"] == "-9007199254740993"
    assert record["transaction"]["source_amount"]["amount_minor"] == "-9007199254740993"
    assert record["transaction"]["source_revision"] == 1
    assert record["transaction"]["classification_revision"] == 1
    assert record["transaction"]["classification"]["economic_type"] == "expense"
    assert record["transaction"]["classification"]["provenance"] == "user_confirmed"
    assert not record["category"]["confirmed"]
    resolved = await client.post(
        BASE + "/evidence/resolve",
        headers=headers,
        json={"query": selected, "reference": value["evidence"][0]},
    )
    assert resolved.status_code == 200 and resolved.json() == record


async def test_metric_evidence_rejects_changed_amount_without_reusing_a_stale_chart(
    privacy_http, ledger
):
    row = await imported(ledger)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    report = await source(client, headers, selected)
    async with tenant_transaction(ledger[0], actor) as context:
        await finance.import_transaction(
            context,
            await resolve_scope(context, "unified", None),
            ledger[8].id,
            "transaction",
            facts(-130000),
            1,
        )
    denied = await client.post(
        BASE + "/evidence/metric", headers=headers, json=body(selected, report, row.id)
    )
    assert denied.status_code == 409 and "amount_minor" not in denied.text
    current = await source(client, headers, selected)
    assert current["source_revision"] != report["source_revision"]
    fresh = await client.post(
        BASE + "/evidence/metric", headers=headers, json=body(selected, current, row.id)
    )
    assert fresh.status_code == 200, fresh.text
    assert fresh.json()["items"][0]["transaction"]["amount"]["amount_minor"] == "-130000"


async def test_metric_evidence_rejects_changed_interpretation_even_when_bank_amount_is_unchanged(
    privacy_http, ledger
):
    row = await imported(ledger)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    report = await source(client, headers, selected)
    async with tenant_transaction(ledger[0], actor) as context:
        await finance.classify(
            context,
            await resolve_scope(context, "unified", None),
            row.id,
            1,
            0,
            ClassificationInput(purpose="personal", economic_type="expense"),
        )
    denied = await client.post(
        BASE + "/evidence/metric", headers=headers, json=body(selected, report, row.id)
    )
    assert denied.status_code == 409 and "amount_minor" not in denied.text
    current = await source(client, headers, selected)
    assert current["source_revision"] != report["source_revision"]
    fresh = await client.post(
        BASE + "/evidence/metric", headers=headers, json=body(selected, current, row.id)
    )
    assert fresh.status_code == 200, fresh.text
    record = fresh.json()["items"][0]["transaction"]
    assert record["amount"]["amount_minor"] == "-120000" and record["source_revision"] == 1
    assert record["classification_revision"] == 1
    assert record["classification"]["economic_type"] == "expense"


async def test_metric_evidence_denies_processing_consent_revocation(privacy_http, ledger):
    row = await imported(ledger)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    report = await source(client, headers, selected)
    await clear_financial_consent(ledger[0], actor, ledger[3].id)
    denied = await client.post(
        BASE + "/evidence/metric", headers=headers, json=body(selected, report, row.id)
    )
    assert denied.status_code == 404
    assert "amount_minor" not in denied.text and "items" not in denied.json()


async def test_metric_evidence_does_not_expand_to_another_business_or_unknown_record(
    privacy_http, ledger, scoped_sources
):
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    report = await source(client, headers, selected)
    for identity in (scoped_sources["business_a"][1].id, uuid4()):
        denied = await client.post(
            BASE + "/evidence/metric", headers=headers, json=body(selected, report, identity)
        )
        assert denied.status_code == 404 and "amount_minor" not in denied.text
    # Another actor cannot replay the owner's source token either.
    stranger_headers = await login(ledger[2])
    denied = await client.post(
        BASE + "/evidence/metric",
        headers=stranger_headers,
        json=body(selected, report, scoped_sources["personal"][1].id),
    )
    assert denied.status_code == 404 and "items" not in denied.json()


async def test_metric_evidence_keeps_real_bff_origin_csrf_and_session_generation_checks(
    privacy_http, ledger
):
    row = await imported(ledger)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    report = await source(client, headers, selected)
    request = body(selected, report, row.id)
    for omitted in ("Origin", "X-CSRF-Token"):
        denied = await client.post(
            BASE + "/evidence/metric",
            json=request,
            headers={key: value for key, value in headers.items() if key != omitted},
        )
        assert denied.status_code == 403 and "items" not in denied.json()
    denied = await client.post(
        BASE + "/evidence/metric",
        json=request,
        headers={**headers, "X-Session-Generation": "f" * 64},
    )
    assert denied.status_code == 409 and "amount_minor" not in denied.text
