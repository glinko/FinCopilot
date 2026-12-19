"""P2-23 technical analytics signals never name a person, metric, or bank record."""

import json
import logging
from contextlib import asynccontextmanager
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from fincopilot_api import analytics_routes
from fincopilot_api.analytics_readiness import OwnerReadiness
from fincopilot_api.app import create_app
from fincopilot_api.errors import RequestContextMiddleware
from fincopilot_api.sessions import require_principal
from fincopilot_api.telemetry.events import SafeJsonFormatter
from fincopilot_api.telemetry.metrics import Telemetry, freshness_signal
from fincopilot_api.workspace_routes import selected_tenant
from fincopilot_financial_domain.metric_readiness import MetricReadiness

MARKER = "private-synthetic-merchant-9254740993"
DURATION = "fincopilot_analytics_duration_seconds"
READINESS = "fincopilot_analytics_readiness_total"
EVENTS = "fincopilot_analytics_events_total"
PREFIX = "/api/v1/analytics/owner/"


def samples(t):
    return {
        (row.name, tuple(sorted(row.labels.items())))
        for family in t.registry.collect()
        for row in family.samples
        if row.name.startswith("fincopilot_analytics_")
    }


def assert_private(t, caplog, *values):
    output = t.render().decode() + json.dumps(
        [SafeJsonFormatter("api").format(r) for r in caplog.records]
    )
    for value in (MARKER, *values):
        assert value not in output


def test_invalid_analytics_dimensions_cannot_register_any_series():
    t = Telemetry("api")
    initial = samples(t)
    for args in [
        (MARKER, "success", 1.0),
        ("balances", MARKER, 1.0),
        *(("balances", "success", value) for value in (-1.0, float("inf"), float("nan"), True)),
    ]:
        with pytest.raises(ValueError):
            t.analytics(*args)
    for status, freshness in [(MARKER, "unknown"), ("ready", MARKER)]:
        with pytest.raises(ValueError):
            t.analytics_readiness(status, freshness)
    with pytest.raises(ValueError):
        t.analytics_event(MARKER)
    assert samples(t) == initial


@pytest.mark.parametrize(
    "reason",
    [
        "trusted_history_clock",
        "trusted_balance_clock",
        "balance_age_unconfigured",
        "history_age_unconfigured",
        "metric_policy_unconfigured",
        "authorized_accounts",
    ],
)
def test_unknown_freshness_and_stale_evidence_take_precedence_over_unflagged_groups(reason):
    def group(*items):
        return SimpleNamespace(missing_requirements=items)

    assert freshness_signal(()) == "unknown"
    assert freshness_signal((group(),)) == "not_flagged"
    assert freshness_signal((group(), group(reason))) == "unknown"
    for signal in ["fresh_history_required", "fresh_balance_required"]:
        assert freshness_signal((group(signal), group(reason))) == "stale"
        assert freshness_signal((group(reason), group(signal))) == "stale"


def test_real_denied_routes_record_one_attempt_per_request_but_no_readiness(settings, caplog):
    app = create_app(settings)
    t = app.state.telemetry
    caplog.set_level(logging.INFO)
    routes = {
        "spending": "spending",
        "cashflow": "cashflow",
        "balances": "balances",
        "trends": "trends",
        "readiness": "readiness",
        "evidence/page": "evidence",
        "liquidity": "liquidity",
        "plans/read": "planning",
        "recurring/review": "recurring",
        "insights/read": "insights",
        "relationships/review": "relationships",
        "/api/v1/staff-analysis/accounts/query": "staff",
        "/api/v1/analytics/recipient/summary": "recipient",
    }
    with TestClient(app) as client:
        for path, family in routes.items():
            response = client.post(
                path if path.startswith("/") else PREFIX + path, json={"metric_id": MARKER}
            )
            assert response.status_code == 401
            assert (
                t.registry.get_sample_value(
                    DURATION + "_count", {"family": family, "outcome": "client_error"}
                )
                == 1
            )
        assert t.registry.get_sample_value(EVENTS, {"event": "denied"}) == len(routes)
        initial = samples(t)
        for path in [MARKER, "readiness/" + MARKER]:
            assert client.post(PREFIX + path).status_code == 404
        assert samples(t) == initial
        assert not any(name == READINESS for name, _ in initial)
        assert_private(t, caplog)


def test_success_and_exceptions_do_not_emit_identifiers_or_duplicate_group_counts(
    settings, monkeypatch, caplog
):
    app = create_app(settings)
    t = app.state.telemetry
    caplog.set_level(logging.INFO)
    app.dependency_overrides[require_principal] = lambda: object()
    app.dependency_overrides[selected_tenant] = lambda: uuid4()

    @asynccontextmanager
    async def owner(*args):
        yield object(), object()

    async def evaluate(context, selection, metric_id, at, *, profile):
        if metric_id == MARKER:
            raise RuntimeError(MARKER)
        group = MetricReadiness(
            metric_id,
            "v1",
            "account_activity",
            "USD",
            2,
            "not_ready",
            ("fresh_history_required",),
            (MARKER,),
            None,
            False,
            False,
            MARKER,
            "v1",
            "a" * 64,
        )
        return OwnerReadiness(
            metric_id, "not_ready", (group, group), "b" * 64, "c" * 64, "d" * 64, at
        )

    monkeypatch.setattr(analytics_routes, "owner_operation", owner)
    monkeypatch.setattr(analytics_routes.analytics_readiness, "evaluate_owner", evaluate)
    ids = []
    with TestClient(app) as client:

        def call(metric_id):
            workspace = str(uuid4())
            ids.append(workspace)
            return client.post(
                PREFIX + "readiness?merchant=" + MARKER,
                headers={"X-Request-ID": MARKER},
                json={
                    "metric_id": metric_id,
                    "query": {
                        "workspace_ids": [workspace],
                        "view": "personal",
                        "start": "2026-01-01",
                        "end_exclusive": "2026-02-01",
                    },
                },
            )

        for i in range(3):
            response = call(MARKER + str(i))
            assert response.status_code == 200 and response.json()["status"] == "not_ready"
            if not i:
                initial = samples(t)
            assert samples(t) == initial
        response = call(MARKER)
        assert response.status_code == 500 and MARKER not in response.text
        assert (
            t.registry.get_sample_value(READINESS, {"status": "not_ready", "freshness": "stale"})
            == 3
        )
        assert (
            t.registry.get_sample_value(
                DURATION + "_count", {"family": "readiness", "outcome": "server_error"}
            )
            == 1
        )
        assert (
            t.registry.get_sample_value(
                DURATION + "_count", {"family": "readiness", "outcome": "success"}
            )
            == 3
        )
        assert_private(t, caplog, *ids)

        def fail(*args, **kwargs):
            raise RuntimeError(MARKER)

        monkeypatch.setattr(t.analytics_duration, "labels", fail)
        monkeypatch.setattr(t.analytics_readiness_count, "labels", fail)
        monkeypatch.setattr(t.analytics_events, "labels", fail)
        assert call(MARKER + "collector").status_code == 200
        app.dependency_overrides.clear()
        assert call(MARKER + "unauthorized").status_code == 401
        assert_private(t, caplog, *ids)


def test_fixed_event_labels_only_and_no_worker_http_signals():
    api = Telemetry("api")
    worker = Telemetry("worker")
    initial = samples(worker)
    for event in [
        "denied",
        "relationship_confirmed",
        "relationship_rejected",
        "recurring_confirmed",
        "recurring_dismissed",
        "recurring_paused",
        "recurring_ended",
        "insight_invalidated",
    ]:
        api.analytics_event(event)
        assert api.registry.get_sample_value(EVENTS, {"event": event}) == 1
    for bad in [None, {}, [], True]:
        with pytest.raises(ValueError):
            api.analytics(bad, "success", 1.0)
        with pytest.raises(ValueError):
            api.analytics_event(bad)
        with pytest.raises(ValueError):
            api.analytics_readiness("ready", bad)
    with pytest.raises(ValueError):
        worker.analytics_event("denied")
    with pytest.raises(ValueError):
        worker.analytics("balances", "success", 1.0)
    with pytest.raises(ValueError):
        worker.analytics_readiness("ready", "not_flagged")
    assert samples(worker) == initial


async def test_event_requires_known_route_and_successful_completion(caplog):
    t = Telemetry("api")
    caplog.set_level(logging.INFO)

    async def send(message):
        pass

    async def receive():
        raise AssertionError("measurement must not read the body")

    async def call(operation, status, event, *, failed=False):
        async def endpoint(scope, receive, send):
            scope["route"] = SimpleNamespace(operation_id=operation)
            scope["state"]["analytics_event"] = event
            scope["state"]["telemetry_failed"] = failed
            await send({"type": "http.response.start", "status": status})
            await send({"type": "http.response.body", "body": MARKER.encode()})

        await RequestContextMiddleware(endpoint, t)({"type": "http", "path": MARKER}, receive, send)

    for operation, event in [
        ("review_owner_recurring", "recurring_confirmed"),
        ("review_owner_relationship", "relationship_rejected"),
        ("read_owner_insight", "insight_invalidated"),
    ]:
        await call(operation, 200, event)
        await call(operation, 200, event, failed=True)
        await call(operation, 409, event)
        await call(operation, 307, event)
        await call(MARKER, 200, event)
        assert t.registry.get_sample_value(EVENTS, {"event": event}) == 1
    await call("read_owner_insight", 200, MARKER)
    assert_private(t, caplog)
