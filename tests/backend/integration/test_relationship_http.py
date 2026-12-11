"""P2-19 actual cookie BFF, restricted PostgreSQL and economic decision fences."""

import asyncio
from uuid import uuid4

import pytest
from test_analytics_http import query
from test_economic_relationship_invariants import bank_digest
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import imported
from test_finance import ledger as ledger
from test_privacy import clear_financial_consent
from test_privacy import privacy_http as privacy_http

pytestmark = pytest.mark.integration
BASE = "/api/v1/analytics/owner/relationships/"


async def prepare(client, headers, selected, purchase, refund):
    response = await client.post(
        BASE + "prepare",
        headers=headers,
        json={"query": selected, "source_id": str(purchase.id), "target_id": str(refund.id)},
    )
    assert response.status_code == 200, response.text
    assert set(response.json()) == {
        "source_id",
        "target_id",
        "evidence_revision",
        "scope_key",
        "authority_revision",
    }
    return response.json()


async def proposed(client, headers, selected, purchase, refund, amount, *, request_id=None):
    proof = await prepare(client, headers, selected, purchase, refund)
    body = {
        "query": selected,
        "confirmed": True,
        "request_id": str(request_id or uuid4()),
        "data": {
            "kind": "refund",
            "source_id": str(purchase.id),
            "target_id": str(refund.id),
            "matched_amount_minor": str(amount),
            "currency": "USD",
            "currency_exponent": 2,
            "evidence_revision": proof["evidence_revision"],
        },
    }
    response = await client.post(BASE + "propose", headers=headers, json=body)
    assert response.status_code == 200, response.text
    return response.json()["relationship"], body


def review_body(selected, row, state="confirmed", *, request_id=None):
    return {
        "query": selected,
        "confirmed": True,
        "id": row["id"],
        "decision": {
            "expected_revision": row["revision"],
            "evidence_revision": row["current_evidence_revision"],
            "state": state,
            "request_id": str(request_id or uuid4()),
            "confirmed": True,
        },
    }


async def test_actual_relationship_bff_authentication_csrf_generation_and_tenant(
    economic_ledger, privacy_http
):
    ledger = economic_ledger
    purchase = await imported(ledger, "relationship-http-purchase", -10000)
    refund = await imported(ledger, "relationship-http-refund", 3000)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    row, proposal = await proposed(client, headers, selected, purchase, refund, 3000)
    bodies = {
        "page": {"query": selected},
        "read": {"query": selected, "id": row["id"]},
        "prepare": {"query": selected, "source_id": str(purchase.id), "target_id": str(refund.id)},
        "propose": proposal,
        "review": review_body(selected, row),
    }
    for endpoint, body in bodies.items():
        for missing in ("Origin", "X-CSRF-Token"):
            denied = await client.post(
                BASE + endpoint,
                json=body,
                headers={key: value for key, value in headers.items() if key != missing},
            )
            assert denied.status_code == 403
        stale = await client.post(
            BASE + endpoint,
            json=body,
            headers={**headers, "X-Session-Generation": "f" * 64},
        )
        assert stale.status_code == 409
        foreign = await client.post(
            BASE + endpoint, json=body, headers={**headers, "X-Tenant-ID": str(uuid4())}
        )
        assert foreign.status_code == 404
        bearer = await client.post(
            BASE + endpoint, json=body, headers={**headers, "Authorization": "Bearer denied"}
        )
        assert bearer.status_code == 401


async def test_actual_refund_review_replay_rejection_and_exact_bank_fact_preservation(
    economic_ledger, privacy_http
):
    ledger = economic_ledger
    purchase = await imported(ledger, "relationship-http-large-purchase", -9007199254740993)
    refund = await imported(ledger, "relationship-http-large-refund", 9007199254740993)
    before = await bank_digest(ledger)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    row, proposal = await proposed(client, headers, selected, purchase, refund, 9007199254740993)
    assert row["state"] == "candidate" and row["auto_confirm_eligible"] is False
    body = review_body(selected, row)
    response = await client.post(BASE + "review", headers=headers, json=body)
    assert response.status_code == 200, response.text
    confirmed = response.json()["relationship"]
    assert confirmed["state"] == "confirmed"
    assert confirmed["matched_amount_minor"] == "9007199254740993"
    replay = await client.post(BASE + "review", headers=headers, json=body)
    assert replay.status_code == 200 and replay.json()["relationship"] == confirmed
    denied = await client.post(BASE + "review", headers=headers, json=review_body(selected, row))
    assert denied.status_code == 409
    rejected = await client.post(
        BASE + "review", headers=headers, json=review_body(selected, confirmed, "rejected")
    )
    assert rejected.status_code == 200, rejected.text
    candidate = rejected.json()["relationship"]
    assert candidate["state"] == "rejected"
    repeated = await client.post(
        BASE + "propose", headers=headers, json={**proposal, "request_id": str(uuid4())}
    )
    assert repeated.status_code == 200, repeated.text
    assert repeated.json()["relationship"]["state"] == "rejected"
    assert repeated.json()["relationship"]["revision"] == candidate["revision"]
    assert await bank_digest(ledger) == before
    page = await client.post(BASE + "page", headers=headers, json={"query": selected})
    assert page.status_code == 200 and page.headers["cache-control"] == "no-store"
    assert page.json()["items"] == [candidate]
    assert page.json()["coverage"] == "bounded_local_window"


async def test_actual_relationship_selected_account_and_period_do_not_expand_to_workspace(
    economic_ledger, privacy_http
):
    ledger = economic_ledger
    purchase = await imported(ledger, "relationship-http-window-purchase", -10000)
    refund = await imported(ledger, "relationship-http-window-refund", 3000)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    row, proposal = await proposed(client, headers, selected, purchase, refund, 3000)
    for narrower in (
        query(ledger, account_ids=[str(ledger[9].id)]),
        query(ledger, start="2026-12-01", end_exclusive="2027-01-01"),
    ):
        page = await client.post(BASE + "page", headers=headers, json={"query": narrower})
        assert page.status_code == 200, page.text
        assert page.json()["items"] == []
        assert page.json()["coverage"] == "bounded_local_window"
        bodies = {
            "read": {"id": row["id"]},
            "prepare": {"source_id": str(purchase.id), "target_id": str(refund.id)},
            "propose": {key: value for key, value in proposal.items() if key != "query"},
            "review": {
                key: value for key, value in review_body(selected, row).items() if key != "query"
            },
        }
        for endpoint, extra in bodies.items():
            response = await client.post(
                BASE + endpoint, headers=headers, json={"query": narrower, **extra}
            )
            assert response.status_code == 404
            assert "amount_minor" not in response.text


async def test_actual_source_correction_invalidates_confirmation_and_stale_review_is_atomic(
    economic_ledger, privacy_http
):
    ledger = economic_ledger
    purchase = await imported(ledger, "relationship-http-corrected-purchase", -10000)
    refund = await imported(ledger, "relationship-http-corrected-refund", 3000)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    row, _ = await proposed(client, headers, selected, purchase, refund, 3000)
    confirmed_response = await client.post(
        BASE + "review", headers=headers, json=review_body(selected, row)
    )
    assert confirmed_response.status_code == 200, confirmed_response.text
    confirmed = confirmed_response.json()["relationship"]
    await imported(ledger, "relationship-http-corrected-purchase", -12000, expected=1)
    read = await client.post(
        BASE + "read", headers=headers, json={"query": selected, "id": row["id"]}
    )
    assert read.status_code == 200, read.text
    invalidated = read.json()["relationship"]
    assert invalidated["state"] == "invalidated"
    assert invalidated["current_evidence_revision"] != confirmed["current_evidence_revision"]
    stale = await client.post(
        BASE + "review", headers=headers, json=review_body(selected, confirmed)
    )
    assert stale.status_code == 409
    current = await client.post(
        BASE + "read", headers=headers, json={"query": selected, "id": row["id"]}
    )
    assert current.json()["relationship"] == invalidated


async def test_actual_parallel_partial_refunds_cannot_overmatch_purchase_via_http(
    economic_ledger, privacy_http
):
    ledger = economic_ledger
    purchase = await imported(ledger, "relationship-http-race-purchase", -10000)
    refunds = [
        await imported(ledger, "relationship-http-race-refund-" + str(i), 6000) for i in range(2)
    ]
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    candidates = [
        (await proposed(client, headers, selected, purchase, refund, 6000))[0] for refund in refunds
    ]
    responses = await asyncio.gather(
        *(
            client.post(BASE + "review", headers=headers, json=review_body(selected, row))
            for row in candidates
        )
    )
    assert sorted(response.status_code for response in responses) == [200, 422]
    page = await client.post(BASE + "page", headers=headers, json={"query": selected})
    assert page.status_code == 200, page.text
    confirmed = [row for row in page.json()["items"] if row["state"] == "confirmed"]
    assert len(confirmed) == 1 and confirmed[0]["matched_amount_minor"] == "6000"


async def test_actual_processing_consent_revocation_denies_prior_relationship_requests(
    economic_ledger, privacy_http
):
    ledger = economic_ledger
    purchase = await imported(ledger, "relationship-http-revoke-purchase", -10000)
    refund = await imported(ledger, "relationship-http-revoke-refund", 3000)
    client, login, actor, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    row, proposal = await proposed(client, headers, selected, purchase, refund, 3000)
    await clear_financial_consent(ledger[0], actor, ledger[3].id)
    bodies = {
        "page": {"query": selected},
        "read": {"query": selected, "id": row["id"]},
        "prepare": {"query": selected, "source_id": str(purchase.id), "target_id": str(refund.id)},
        "propose": proposal,
        "review": review_body(selected, row),
    }
    for endpoint, body in bodies.items():
        response = await client.post(BASE + endpoint, headers=headers, json=body)
        assert response.status_code == 404
        assert "amount_minor" not in response.text and "relationship" not in response.json()


async def test_actual_other_owner_cannot_read_or_review_saved_relationship(
    economic_ledger, privacy_http
):
    ledger = economic_ledger
    purchase = await imported(ledger, "relationship-http-owner-purchase", -10000)
    refund = await imported(ledger, "relationship-http-owner-refund", 3000)
    client, login, actor, stranger, *_ = privacy_http
    headers = await login(actor)
    selected = query(ledger)
    row, proposal = await proposed(client, headers, selected, purchase, refund, 3000)
    foreign = await login(stranger)
    for endpoint, body in (
        ("page", {"query": selected}),
        ("read", {"query": selected, "id": row["id"]}),
        ("propose", proposal),
        ("review", review_body(selected, row)),
    ):
        response = await client.post(BASE + endpoint, headers=foreign, json=body)
        assert response.status_code == 404
        assert "amount_minor" not in response.text
