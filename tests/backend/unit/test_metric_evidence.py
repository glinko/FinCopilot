"""Metric-source replay delivery; mocked ports are not database isolation proof."""

from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from fincopilot_api import analytics_routes as routes
from fincopilot_api.analytics_scope import digest
from fincopilot_financial_domain.errors import FinancialAccessDenied
from test_analytics_routes import QUERY, TENANT, WORKSPACE, application, body, install_ports, post
from test_financial_history import record


def arrange(monkeypatch):
    context, _ = install_ports(monkeypatch)
    rows = []
    for identity in (UUID(int=4), UUID(int=5)):
        value = record()
        rows.append(
            value.model_copy(
                update={
                    "transaction": value.transaction.model_copy(
                        update={
                            "tenant_id": TENANT,
                            "source_workspace_id": WORKSPACE,
                            "account_id": UUID(int=101),
                            "id": identity,
                            "transaction_date": date(2026, 11, 25),
                        }
                    )
                }
            )
        )
    window = SimpleNamespace(
        revision="d" * 64,
        truncated=True,
        items=tuple(
            SimpleNamespace(record=SimpleNamespace(posting=row.transaction)) for row in rows
        ),
    )
    replay = AsyncMock(return_value=window)
    hydrate = AsyncMock(
        side_effect=lambda _context, _scope, identity: next(
            row for row in rows if row.transaction.id == identity
        )
    )

    async def current(actual, selection):
        assert actual is context
        return selection

    monkeypatch.setattr(routes.economic_contributions, "contributions", replay)
    monkeypatch.setattr(routes.financial_history, "record", hydrate)
    monkeypatch.setattr(routes.analytics_scope, "current_owner", current)
    return rows, replay, hydrate


@pytest.mark.parametrize(
    "change",
    [
        {"transaction_ids": []},
        {"transaction_ids": [str(UUID(int=n)) for n in range(26)]},
        {"transaction_ids": [str(UUID(int=4)), str(UUID(int=4))]},
        {"transaction_ids": ["not-a-uuid"]},
        {"source_revision": "not-a-source-revision"},
        {"source_revision": 0},
        {"profile": {"status": "ready"}},
        {"authority_revision": "a" * 64},
    ],
    ids=[
        "empty",
        "over25",
        "duplicate",
        "invalid-id",
        "invalid-revision",
        "numeric-revision",
        "caller-policy",
        "caller-authority",
    ],
)
async def test_metric_evidence_rejects_invalid_selection_before_collecting_sources(
    monkeypatch, change
):
    _, replay, hydrate = arrange(monkeypatch)
    response = await post(application(), "evidence/metric", body("evidence/metric", **change))
    assert response.status_code == 422
    assert set(response.json()) == {"error"}
    replay.assert_not_awaited()
    hydrate.assert_not_awaited()


async def test_metric_evidence_does_not_accept_a_history_or_old_metric_revision(monkeypatch):
    _, replay, hydrate = arrange(monkeypatch)
    response = await post(
        application(), "evidence/metric", body("evidence/metric", source_revision="e" * 64)
    )
    assert response.status_code == 409
    assert "amount_minor" not in response.text
    assert replay.await_count == 1
    hydrate.assert_not_awaited()


async def test_metric_evidence_does_not_expand_to_noncontributing_or_foreign_ids(monkeypatch):
    _, _, hydrate = arrange(monkeypatch)
    response = await post(
        application(),
        "evidence/metric",
        body("evidence/metric", transaction_ids=[str(UUID(int=6))]),
    )
    assert response.status_code == 404
    assert "amount_minor" not in response.text
    hydrate.assert_not_awaited()


async def test_metric_evidence_preserves_exact_source_facts_and_per_record_references(monkeypatch):
    rows, replay, hydrate = arrange(monkeypatch)
    ids = [str(row.transaction.id) for row in reversed(rows)]
    response = await post(
        application(), "evidence/metric", body("evidence/metric", transaction_ids=ids)
    )
    assert response.status_code == 200, response.text
    assert response.headers["cache-control"] == "no-store"
    result = response.json()
    assert set(result) == {
        "items",
        "evidence",
        "scope_key",
        "authority_revision",
        "source_revision",
        "truncated",
        "coverage",
    }
    assert result["source_revision"] == "d" * 64
    assert result["scope_key"] == "a" * 64 and result["authority_revision"] == "b" * 64
    assert result["coverage"] == "bounded_local_window" and result["truncated"] is True
    assert [row["transaction"]["id"] for row in result["items"]] == ids
    for row, reference in zip(result["items"], result["evidence"], strict=True):
        assert row["transaction"]["amount"]["amount_minor"] == "-9007199254740993"
        assert row["purpose"]["confirmed"] is False
        assert reference == {
            "kind": "owner",
            "object_id": row["transaction"]["id"],
            "scope_key": "a" * 64,
            "revision": digest("owner-evidence-v1", "a" * 64, row),
        }
    # Never narrow the canonical collector to caller IDs; that would manufacture
    # a different source revision and a different relationship basis.
    assert len(replay.await_args.args) == 2
    assert not replay.await_args.kwargs
    assert hydrate.await_count == 2


async def test_metric_evidence_withholds_ineligible_current_projection(monkeypatch):
    rows, _, hydrate = arrange(monkeypatch)
    hydrate.side_effect = None
    hydrate.return_value = rows[0].model_copy(
        update={"transaction": rows[0].transaction.model_copy(update={"status": "removed"})}
    )
    response = await post(application(), "evidence/metric", body("evidence/metric"))
    assert response.status_code == 404
    assert "amount_minor" not in response.text


async def test_metric_evidence_rechecks_current_authority_before_returning_facts(monkeypatch):
    arrange(monkeypatch)
    monkeypatch.setattr(
        routes.analytics_scope,
        "current_owner",
        AsyncMock(side_effect=FinancialAccessDenied("private")),
    )
    response = await post(application(), "evidence/metric", body("evidence/metric", query=QUERY))
    assert response.status_code == 404
    assert "private" not in response.text and "amount_minor" not in response.text
