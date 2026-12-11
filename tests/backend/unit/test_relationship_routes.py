"""Review transport over mocked ports; actual database authority is tested separately."""

from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from fincopilot_api import economic_relationships as economic
from fincopilot_api import relationship_routes as routes
from fincopilot_api.workspace_authorization import WorkspaceScope
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialConflict
from test_analytics_routes import (
    NOW,
    QUERY,
    SCOPE,
    TENANT,
    WORKSPACE,
    application,
    install_ports,
    post,
)

SOURCE, TARGET, ID, REQUEST = (UUID(int=n) for n in (4, 5, 6, 7))


def app(authenticated=True):
    value = application(authenticated)
    value.include_router(routes.router)
    return value


def source(identity=SOURCE, amount="-9007199254740993", **updates):
    return {
        "id": str(identity),
        "account_id": str(UUID(int=101)),
        "workspace_id": str(WORKSPACE),
        "amount_minor": amount,
        "currency": "USD",
        "currency_exponent": 2,
        "date": "2026-11-25",
        "account_type": "checking",
        "status": "posted",
        "source_revision": 1,
        "input_token": "private-input-token",
        "merchant_name": "Private source body",
        **updates,
    }


def row(**updates):
    return economic.RelationshipView(
        id=ID,
        tenant_id=TENANT,
        kind="refund",
        state="candidate",
        revision=1,
        source_id=SOURCE,
        target_id=TARGET,
        workspace_id=WORKSPACE,
        target_workspace_id=WORKSPACE,
        source_revision=1,
        target_revision=1,
        matched_amount_minor="9007199254740993",
        currency="USD",
        currency_exponent=2,
        evidence_revision="c" * 64,
        current_evidence_revision="c" * 64,
        evidence_codes=["owner_proposed"],
        method_version="economic_relationships_v1",
        confirmed_by=None,
        confirmed_at=None,
        created_at=NOW,
        updated_at=NOW,
    ).model_copy(update=updates)


def payload(endpoint, **updates):
    extra = {
        "prepare": {"source_id": str(SOURCE), "target_id": str(TARGET)},
        "read": {"id": str(ID)},
        "propose": {
            "confirmed": True,
            "request_id": str(REQUEST),
            "data": {
                "kind": "refund",
                "source_id": str(SOURCE),
                "target_id": str(TARGET),
                "matched_amount_minor": "9007199254740993",
                "currency": "USD",
                "currency_exponent": 2,
                "evidence_revision": "c" * 64,
            },
        },
        "review": {
            "confirmed": True,
            "id": str(ID),
            "decision": {
                "expected_revision": 1,
                "evidence_revision": "c" * 64,
                "state": "rejected",
                "request_id": str(REQUEST),
                "confirmed": True,
            },
        },
    }.get(endpoint, {})
    return {"query": QUERY, **extra, **updates}


def arrange(monkeypatch, *, snapshot=None):
    context, calls = install_ports(monkeypatch)
    scope = WorkspaceScope(SCOPE, "unified", (WORKSPACE,))
    monkeypatch.setattr(routes, "resolve_scope", AsyncMock(return_value=scope))
    evidence = economic.RelationshipEvidence(
        source=source(),
        target=source(TARGET, "9007199254740993"),
        evidence_revision="c" * 64,
    )
    monkeypatch.setattr(economic, "snapshot", snapshot or AsyncMock(return_value=evidence))
    monkeypatch.setattr(economic, "get", AsyncMock(return_value=row()))
    monkeypatch.setattr(
        economic,
        "list_relationships",
        AsyncMock(return_value=economic.RelationshipPage(items=[row()], next_cursor=UUID(int=9))),
    )
    monkeypatch.setattr(
        economic, "review", AsyncMock(return_value=row(state="rejected", revision=2))
    )
    monkeypatch.setattr(economic, "propose", AsyncMock(return_value=row()))
    return context, calls, evidence


@pytest.mark.parametrize("endpoint", ["page", "read", "prepare", "propose", "review"])
async def test_relationship_transport_requires_cookie_identity_before_source_ports(endpoint):
    response = await post(app(False), "relationships/" + endpoint, payload(endpoint))
    assert response.status_code == 401
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "endpoint,updates",
    [
        ("page", {"limit": 26}),
        ("page", {"limit": True}),
        ("page", {"cursor": "not-a-uuid"}),
        ("read", {"authority_revision": "a" * 64}),
        ("prepare", {"target_id": str(SOURCE)}),
        ("propose", {"confirmed": False}),
        ("propose", {"confirmed": "true"}),
        ("review", {"confirmed": False}),
        ("review", {"auto_confirm_eligible": True}),
    ],
)
async def test_closed_review_transport_rejects_caller_authority_and_nonexplicit_actions(
    monkeypatch, endpoint, updates
):
    _, calls, _ = arrange(monkeypatch)
    response = await post(app(), "relationships/" + endpoint, payload(endpoint, **updates))
    assert response.status_code == 422
    assert not calls
    economic.snapshot.assert_not_awaited()
    economic.review.assert_not_awaited()
    economic.propose.assert_not_awaited()


async def test_preparation_returns_only_current_opaque_proof_not_private_raw_snapshot(monkeypatch):
    context, _, _ = arrange(monkeypatch)
    response = await post(app(), "relationships/prepare", payload("prepare"))
    assert response.status_code == 200, response.text
    assert response.json() == {
        "source_id": str(SOURCE),
        "target_id": str(TARGET),
        "evidence_revision": "c" * 64,
        "scope_key": "a" * 64,
        "authority_revision": "b" * 64,
    }
    assert "private-input-token" not in response.text and "Private source body" not in response.text
    assert "amount_minor" not in response.text
    assert economic.snapshot.await_args.args[0] is context


@pytest.mark.parametrize(
    "field,value",
    [
        ("account_id", str(UUID(int=999))),
        ("workspace_id", str(UUID(int=999))),
        ("date", "2026-12-01"),
        ("status", "pending"),
    ],
)
async def test_target_is_current_but_outside_selected_query_cannot_be_read_or_reviewed(
    monkeypatch, field, value
):
    _, _, evidence = arrange(monkeypatch)
    economic.snapshot.return_value = evidence.model_copy(
        update={"target": {**evidence.target, field: value}}
    )
    for endpoint in ("read", "prepare", "propose", "review"):
        response = await post(app(), "relationships/" + endpoint, payload(endpoint))
        assert response.status_code == 404
        assert "matched_amount_minor" not in response.text
    economic.propose.assert_not_awaited()
    economic.review.assert_not_awaited()


async def test_page_filters_selected_account_window_without_claiming_complete_empty(monkeypatch):
    _, _, evidence = arrange(monkeypatch)
    economic.snapshot.return_value = evidence.model_copy(
        update={"target": {**evidence.target, "account_id": str(UUID(int=999))}}
    )
    response = await post(app(), "relationships/page", payload("page"))
    assert response.status_code == 200, response.text
    assert response.json() == {
        "items": [],
        "next_cursor": str(UUID(int=9)),
        "coverage": "bounded_local_window",
        "scope_key": "a" * 64,
        "authority_revision": "b" * 64,
    }


async def test_source_authority_denial_is_not_swallowed_as_an_empty_filtered_page(monkeypatch):
    arrange(monkeypatch, snapshot=AsyncMock(side_effect=FinancialAccessDenied("private-consent")))
    response = await post(app(), "relationships/page", payload("page"))
    assert response.status_code == 404
    assert "items" not in response.json() and "private-consent" not in response.text


async def test_old_relationship_currency_cannot_leak_into_a_changed_source_currency_query(
    monkeypatch,
):
    _, _, evidence = arrange(monkeypatch)
    economic.snapshot.return_value = evidence.model_copy(
        update={
            "source": {**evidence.source, "currency": "EUR"},
            "target": {**evidence.target, "currency": "EUR"},
        }
    )
    selected = {**QUERY, "currency": "EUR"}
    # A corrected current source can now be EUR while the invalidated manual
    # relationship retains its original USD intent. Neither is rewritten.
    economic.get.return_value = row(state="invalidated")
    response = await post(app(), "relationships/read", payload("read", query=selected))
    assert response.status_code == 404 and "amount_minor" not in response.text
    page = await post(app(), "relationships/page", payload("page", query=selected))
    assert page.status_code == 200 and page.json()["items"] == []
    assert page.json()["coverage"] == "bounded_local_window"


async def test_review_preserves_exact_adjustment_cas_and_request_identity(monkeypatch):
    context, _, _ = arrange(monkeypatch)
    body = payload("review")
    body["decision"]["matched_amount_minor"] = "9007199254740993"
    response = await post(app(), "relationships/review", body)
    assert response.status_code == 200, response.text
    value = response.json()
    assert value["relationship"]["state"] == "rejected"
    assert value["relationship"]["matched_amount_minor"] == "9007199254740993"
    assert value["relationship"]["auto_confirm_eligible"] is False
    decision = economic.review.await_args.args[3]
    assert economic.review.await_args.args[0] is context
    assert decision.expected_revision == 1 and decision.request_id == REQUEST
    assert decision.evidence_revision == "c" * 64
    assert decision.matched_amount_minor == "9007199254740993"
    assert decision.confirmed is True


async def test_proposal_uses_current_scoped_sources_and_original_expected_proof(monkeypatch):
    context, _, _ = arrange(monkeypatch)
    response = await post(app(), "relationships/propose", payload("propose"))
    assert response.status_code == 200, response.text
    actual_context, _, draft, request_id = economic.propose.await_args.args
    assert actual_context is context and request_id == REQUEST
    assert draft.source_id == SOURCE and draft.target_id == TARGET
    assert draft.evidence_revision == "c" * 64
    assert draft.matched_amount_minor == "9007199254740993"
    assert economic.snapshot.await_count == 1


async def test_stale_review_conflict_is_sanitized_and_does_not_restore_old_financial_body(
    monkeypatch,
):
    arrange(monkeypatch)
    economic.review.side_effect = FinancialConflict("private-stale-proof")
    response = await post(app(), "relationships/review", payload("review"))
    assert response.status_code == 409
    assert set(response.json()) == {"error"}
    assert "private-stale-proof" not in response.text and "amount_minor" not in response.text
