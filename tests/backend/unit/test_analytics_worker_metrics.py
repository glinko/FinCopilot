"""Bounded worker attempts and evaluation lag without broker or database calls."""

from contextlib import asynccontextmanager, nullcontext
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from celery.exceptions import Ignore, Reject, Retry
from fincopilot_api.telemetry.events import CURRENT, span
from fincopilot_api.telemetry.metrics import Telemetry
from fincopilot_api.worker import analytics as worker


def delivery():
    config = worker.AnalyticsWorkerConfig(
        "amqp://fincopilot:" + "a" * 64 + "@localhost/fincopilot_demo",
        "postgresql+psycopg://fincopilot_analytics:" + "b" * 64 + "@localhost/fincopilot_demo",
        uuid4(),
        "c" * 32,
    )
    return config, worker.AnalyticsJobHint(
        principal_id=config.principal_id, grant_id=uuid4(), job_id=uuid4(), claim_id=uuid4()
    )


@pytest.mark.parametrize(
    ("case", "retries", "expected", "exception"),
    [
        ("completed", 0, "success", None),
        ("duplicate", 0, "duplicate", None),
        ("suppressed", 0, "terminal", None),
        ("superseded", 0, "terminal", None),
        ("malformed", 0, "invalid", Ignore),
        ("completed", 4, "invalid", Ignore),
        ("retry", 1, "retry", Retry),
        ("retry", 3, "terminal", Reject),
        ("denied", 0, "terminal", Reject),
        ("private-opaque-result", 0, "unknown", None),
    ],
)
def test_one_observation_per_delivery_without_private_labels(
    monkeypatch, case, retries, expected, exception
):
    config, hint = delivery()
    app = worker.create_analytics_worker(config, {})
    task = app.tasks[worker.TASK]
    envelope = hint.model_dump(mode="json")
    if case == "malformed":
        envelope["private"] = "private-malformed-hint"

    def execute(*_args):
        assert CURRENT.get().telemetry is app._telemetry
        if case == "retry":
            raise worker.TransientFailure("private-transient")
        if case == "denied":
            raise worker.TerminalFailure("private-terminal")
        return case

    retired = Mock()
    monkeypatch.setattr(worker, "_retire_exhausted", retired)
    monkeypatch.setattr(worker, "execute_hint", execute)
    monkeypatch.setattr(task, "retry", Mock(side_effect=Retry()))
    task.push_request(retries=retries)
    previous = CURRENT.get()
    try:
        with pytest.raises(exception) if exception else nullcontext():
            task.run(envelope)
        assert CURRENT.get() is previous
        assert retired.call_count == int(case == "retry" and retries == 3)
        labels = {"service": "worker", "operation": "task", "outcome": expected}
        registry = app._telemetry.registry
        assert registry.get_sample_value("fincopilot_operations_total", labels) == 1
        assert registry.get_sample_value("fincopilot_operation_duration_seconds_count", labels) == 1
        rendered = app._telemetry.render().decode()
        assert "private-" not in rendered
        assert all(str(value) not in rendered for value in envelope.values())
    finally:
        task.pop_request()
        app.close()


@pytest.mark.parametrize(
    "case", ["committed", "duplicate", "rollback", "negative", "unavailable", "inactive"]
)
async def test_only_observe_committed_nonnegative_rebuild_lag(monkeypatch, case):
    config, hint = delivery()
    policy = worker.AnalyticsJobPolicy()
    clock = datetime(2026, 12, 1, tzinfo=timezone.utc)
    claimed = SimpleNamespace(
        **hint.model_dump(), status="claimed", policy_key=policy.key, evaluated_at=clock
    )
    receipt = SimpleNamespace(
        status="duplicate" if case == "duplicate" else "completed",
        completed_at=clock + timedelta(seconds=-1 if case == "negative" else 4),
    )
    telemetry = Telemetry("worker")
    lag = Mock(side_effect=RuntimeError("private-collector") if case == "unavailable" else None)
    monkeypatch.setattr(telemetry.projections.lag, "observe", lag)

    @asynccontextmanager
    async def transaction(*_args):
        yield object()
        lag.assert_not_called()
        if case == "rollback":
            raise RuntimeError("synthetic rollback")

    monkeypatch.setattr(worker, "_engine", Mock(return_value=SimpleNamespace(dispose=AsyncMock())))
    monkeypatch.setattr(worker, "async_sessionmaker", Mock())
    monkeypatch.setattr(worker, "_guard", AsyncMock())
    monkeypatch.setattr(worker.authority, "claim", AsyncMock(return_value=claimed))
    monkeypatch.setattr(worker.authority, "analytics_job_transaction", transaction)
    monkeypatch.setattr(worker, "run_job", AsyncMock(return_value=receipt))
    with nullcontext() if case == "inactive" else span(telemetry, uuid4()):
        with (
            pytest.raises(RuntimeError, match="synthetic rollback")
            if case == "rollback"
            else nullcontext()
        ):
            result = await worker.execute_hint_async(config, hint, {policy.key: policy})
            assert result == receipt.status
    if case in {"committed", "unavailable"}:
        lag.assert_called_once_with(4)
    else:
        lag.assert_not_called()
