"""Strict transport, versioned descriptor and isolated queue contract."""

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fincopilot_api.domain_events import DomainEnvelope, EventHint
from fincopilot_api.worker.contracts import WorkerConfig
from fincopilot_api.worker.events import QUEUE, TASK, create_event_worker
from pydantic import ValidationError


@pytest.mark.parametrize("field", ["amount_minor", "merchant", "payload", "token", "workspace_id"])
def test_broker_hint_rejects_financial_or_authorization_payload(field):
    payload = {key: uuid4() for key in ("tenant_id", "subscription_id", "event_id", "claim_id")}
    assert len(EventHint.model_validate(payload).model_dump()) == 4
    with pytest.raises(ValidationError):
        EventHint.model_validate({**payload, field: "synthetic"})


def test_database_descriptor_has_explicit_version_revision_and_purpose():
    payload = {
        key: uuid4()
        for key in ("event_id", "tenant_id", "workspace_id", "aggregate_id", "correlation_id")
    }
    payload.update(
        event_type="transaction.updated",
        event_version=1,
        connection_id=None,
        aggregate_type="transaction",
        aggregate_revision=2,
        purpose="financial_data",
        authorization_proof=None,
        occurred_at=datetime.now(timezone.utc),
    )
    assert DomainEnvelope.model_validate(payload).aggregate_revision == 2
    for changes in (
        {"event_version": 2},
        {"purpose": "analytics"},
        {"aggregate_revision": 0},
        {"event_type": "unknown"},
        {"payload": {}},
    ):
        with pytest.raises(ValidationError):
            DomainEnvelope.model_validate({**payload, **changes})


def test_event_worker_registers_only_own_confirmed_durable_json_task():
    config = WorkerConfig(
        "amqp://fincopilot:" + "a" * 64 + "@rabbitmq/fincopilot_demo",
        "postgresql+psycopg://fincopilot_worker:" + "b" * 64 + "@postgres/fincopilot_demo",
        uuid4(),
        "c" * 32,
    )
    app = create_event_worker(config)
    try:
        assert set(app.tasks) == {TASK}
        assert app.conf.task_default_queue == QUEUE
        assert app.conf.accept_content == ["json"]
        assert app.conf.task_acks_late and app.conf.task_reject_on_worker_lost
        assert app.conf.broker_transport_options["confirm_publish"]
        assert not app.conf.worker_enable_remote_control
        assert app.conf.task_queues[0].queue_arguments["x-queue-type"] == "quorum"
    finally:
        app.close()
