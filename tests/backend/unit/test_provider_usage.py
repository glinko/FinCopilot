import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal, localcontext
from uuid import UUID, uuid4

import httpx2 as httpx
import pytest
from fincopilot_api import provider_usage as usage
from fincopilot_api.providers import quiltt as q
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.profile_client import QuilttProfileClient
from fincopilot_api.telemetry.events import span
from fincopilot_api.telemetry.metrics import Telemetry
from pydantic import SecretStr

NOW = datetime(2026, 12, 7, tzinfo=timezone.utc)


class Capture:
    def __init__(self, denied=False, finish_error=False):
        self.rows, self.denied, self.finish_error = [], denied, finish_error

    async def reserve(self, operation, key):
        if self.denied:
            raise usage.UsageUnavailable(limited=True)
        self.rows.append([operation, key, None])
        return key

    async def finish(self, identity, outcome, duration_ms):
        assert type(duration_ms) is int and duration_ms >= 0
        if self.finish_error:
            raise OSError("private-outcome-sentinel")
        next(row for row in self.rows if row[1] == identity)[2] = outcome


def test_exact_estimates_unknown_quotes_and_zero_are_distinct():
    assert usage.estimate(10**9, usage.Rate("bank_page", 10**12)) == Decimal("1000000000000000")
    assert usage.estimate(3, usage.Rate("bank_page", 1)) == Decimal("0.000003")
    assert usage.estimate(3, usage.Rate("bank_page", 0)) == Decimal(0)
    assert usage.estimate(0, None) is None


@pytest.mark.parametrize(
    "change",
    [
        {"max_attempts": True},
        {"max_attempts": 1.1},
        {"max_attempts": 0},
        {"max_estimated_atoms": 1},
        {"currency": "USD"},
        {"start": NOW.replace(tzinfo=None)},
        {"end": NOW},
        {
            "rates": (usage.Rate("bank_page", 1), usage.Rate("bank_page", 2)),
            "currency": "USD",
            "rate_card_version": "synthetic",
            "provenance": "fixture",
        },
    ],
)
def test_policy_requires_explicit_bounded_evidence(change):
    with pytest.raises(ValueError):
        usage.Policy(**{"start": NOW, "end": NOW + timedelta(days=1), **change})


@pytest.mark.parametrize(
    "operation,atoms",
    [("private-account", 1), ("bank_page", 1.1), ("bank_page", True), ("bank_page", -1)],
)
def test_rate_rejects_unbounded_labels_or_inexact_cost(operation, atoms):
    with pytest.raises(ValueError):
        usage.Rate(operation, atoms)


async def test_each_real_retry_reserves_once_before_dispatch_and_closes_outcome():
    capture, calls = Capture(), []

    async def send(request):
        calls.append(len(capture.rows))
        return httpx.Response(
            429 if len(calls) < 3 else 200,
            headers={"Quiltt-Version": q.VERSION, "Retry-After": "0"},
            json={"data": {}},
        )

    async def sleep(seconds):
        assert seconds == 0

    client = q.QuilttClient(
        q.QuilttConfig(reference="fixture", api_key=SecretStr("synthetic-usage-key")),
        httpx.MockTransport(send),
        sleep,
    )
    t = Telemetry("api")
    try:
        with span(t, uuid4()), usage.metered(capture):
            assert await client._request(
                "POST", "/v1/graphql", client.config.api_key, {"query": q.SCHEMA}
            ) == {"data": {}}
    finally:
        await client.aclose()
    assert calls == [1, 2, 3]
    assert [r[0] for r in capture.rows] == ["schema"] * 3
    assert [r[2] for r in capture.rows] == ["transient", "transient", "success"]
    assert len({r[1] for r in capture.rows}) == 3
    rendered = t.render().decode()
    assert (
        'operation="schema",outcome="transient",provider="quiltt",scope="scoped"} 2.0' in rendered
    )
    assert "synthetic-usage-key" not in rendered


async def test_budget_denial_prevents_network_and_never_becomes_a_zero_price():
    calls = []
    client = q.QuilttClient(
        q.QuilttConfig(reference="fixture", api_key=SecretStr("synthetic-usage-key")),
        httpx.MockTransport(lambda request: calls.append(request)),
    )
    try:
        with usage.metered(Capture(denied=True)), pytest.raises(usage.UsageUnavailable):
            await client._request("POST", "/v1/graphql", client.config.api_key, {"query": q.SCHEMA})
    finally:
        await client.aclose()
    assert calls == []


async def test_required_session_revoke_does_not_depend_on_financial_meter():
    calls = []

    def send(request):
        calls.append(request.method)
        return httpx.Response(204)

    client = QuilttProfileClient(
        q.QuilttConfig(reference="fixture", api_key=SecretStr("synthetic-usage-key")),
        "env_synthetic",
        httpx.MockTransport(send),
    )
    try:
        with usage.metered(Capture(denied=True)):
            assert (
                await client._send(
                    "auth.quiltt.io",
                    "DELETE",
                    "/v1/users/session",
                    client.config.api_key,
                    None,
                    204,
                )
                == {}
            )
    finally:
        await client.aclose()
    assert calls == ["DELETE"]


async def test_unknown_finish_never_replays_network_or_claims_successful_accounting():
    capture = Capture(finish_error=True)
    calls = 0
    with usage.metered(capture):
        async with usage.attempt("bank_page"):
            calls += 1
    assert calls == 1 and capture.rows[0][2] is None


async def test_context_does_not_leak_between_concurrent_sources_or_after_exception():
    async def source():
        c = Capture()
        with usage.metered(c):
            async with usage.attempt("bank_page"):
                await asyncio.sleep(0)
        return c.rows

    left, right = await asyncio.gather(source(), source())
    assert len(left) == len(right) == 1 and left[0][1] != right[0][1]
    assert usage.METER.get() is None
    with pytest.raises(ProviderError), usage.metered(Capture()):
        async with usage.attempt("bank_page"):
            raise ProviderError(ErrorCode.DENIED)
    assert usage.METER.get() is None


def test_metrics_have_closed_labels_and_unknown_workload_is_not_zero():
    t = Telemetry("api")
    t.provider("bank_page", "success", 0.1, scoped=True)
    t.workload("privacy_delete", -1, None)
    with pytest.raises(ValueError):
        t.provider(str(uuid4()), "success", 1, scoped=True)
    with pytest.raises(ValueError):
        t.workload("private-user", 1, None)
    assert 'kind="privacy_delete"} -1.0' in t.render().decode()
    assert all(
        set(s.labels)
        <= {"provider", "operation", "outcome", "scope", "kind", "service", "dependency", "le"}
        for family in t.registry.collect()
        for s in family.samples
    )


async def test_worker_meter_uses_only_fixed_claim_and_never_accepts_result_without_identity(
    monkeypatch,
):
    meter = usage.WorkerMeter(object(), uuid4(), uuid4(), uuid4())
    seen = []

    def call(query, params):
        seen.append((query, params))
        return None

    monkeypatch.setattr(meter, "_call", call)
    with pytest.raises(usage.UsageUnavailable):
        await meter.reserve("bank_page", uuid4())
    assert "worker.provider_usage_reserve" in seen[0][0] and seen[0][1]["lease"] == meter.lease
    assert all(isinstance(v, UUID) or v == "bank_page" for v in seen[0][1].values())


def test_cost_estimate_never_rounds_in_a_callers_low_precision_context():
    with localcontext() as context:
        context.prec = 3
        assert usage.estimate(123456789, usage.Rate("bank_page", 987654321)) == Decimal(
            "121932631112.635269"
        )


async def test_balance_and_inventory_queries_have_distinct_actual_attempt_units():
    capture = Capture()
    client = q.QuilttClient(
        q.QuilttConfig(reference="fixture", api_key=SecretStr("synthetic-usage-key")),
        httpx.MockTransport(
            lambda request: httpx.Response(
                200, headers={"Quiltt-Version": q.VERSION}, json={"data": {}}
            )
        ),
    )
    try:
        with usage.metered(capture):
            for query in (q.CONNECTOR, q.ACCOUNTS):
                await client._request(
                    "POST", "/v1/graphql", client.config.api_key, {"query": query}
                )
    finally:
        await client.aclose()
    assert [row[0] for row in capture.rows] == ["inventory", "balance"]


def test_all_permitted_provider_labels_stay_within_private_collection_bound():
    from fincopilot_api.telemetry.events import OPERATIONS, OUTCOMES
    from fincopilot_api.telemetry.metrics import DEPENDENCIES, QUEUES

    t = Telemetry("api")
    for provider in ("quiltt", "mock"):
        for operation in usage.OPERATIONS:
            for outcome in usage.OUTCOMES:
                for scoped in (True, False):
                    t.provider(operation, outcome, 0.01, scoped=scoped, provider=provider)
    for operation in OPERATIONS:
        for outcome in OUTCOMES:
            t.observe(operation, outcome, 0.01)
    for dependency in DEPENDENCIES:
        t.health(dependency, -1)
    for queue in QUEUES:
        t.queue(queue, -1)
    for operation in usage.OPERATIONS:
        t.budget_denied(operation)
    for kind in ("webhook", "sync", "enrichment", "quality", "privacy_export", "privacy_delete"):
        t.workload(kind, -1, None)
    assert len(t.render()) <= 1048576
    t.health("privacy", 0)
    assert 'dependency="privacy",service="api"} 0.0' in t.render().decode()


async def test_failed_provider_collector_never_changes_committed_attempt_result(
    monkeypatch, caplog
):
    from fincopilot_api.telemetry.events import SafeJsonFormatter

    t, capture = Telemetry("api"), Capture()

    def fail(*args, **kwargs):
        raise RuntimeError("private-provider-payload-sentinel")

    monkeypatch.setattr(t.provider_requests, "labels", fail)
    with span(t, uuid4()), usage.metered(capture):
        async with usage.attempt("bank_page"):
            result = "successful-private-result"
    assert result == "successful-private-result" and capture.rows[0][2] == "success"
    assert all(
        "private-provider-payload-sentinel" not in SafeJsonFormatter("api").format(r)
        for r in caplog.records
    )


async def test_technical_pipeline_has_no_private_error_text_and_keeps_context(caplog):
    from fincopilot_api.telemetry.events import CURRENT, measured

    @measured("quality")
    async def bad():
        raise RuntimeError("private-quality-sentinel")

    t = Telemetry("api")
    with span(t, uuid4()) as parent, pytest.raises(RuntimeError):
        await bad()
    assert CURRENT.get() is None
    assert 'operation="quality",outcome="server_error",service="api"} 1.0' in t.render().decode()
    assert "private-quality-sentinel" not in t.render().decode()
    assert parent.telemetry is t
