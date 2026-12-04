import io
import logging
from dataclasses import replace
from uuid import uuid4

import pytest
from celery.exceptions import Ignore, Reject, Retry, SoftTimeLimitExceeded
from fincopilot_api.worker import app as transport
from fincopilot_api.worker.contracts import Envelope, InvalidEnvelope, WorkerConfig
from fincopilot_api.worker.store import TerminalFailure, TransientFailure


@pytest.fixture
def envelope():
    return Envelope(version=1, tenant_id=uuid4(), scope_ref=uuid4(), scope_version=1,
                    operation_id=uuid4(), correlation_id=uuid4())


@pytest.fixture
def config():
    return WorkerConfig("amqp://fincopilot:" + "a" * 64 + "@rabbitmq:5672/fincopilot_demo",
        "postgresql+psycopg://fincopilot_worker:" + "b" * 64 + "@postgres:5432/fincopilot_demo",
        uuid4(), "c" * 32)


@pytest.mark.parametrize("changes", [
    {"version": True}, {"version": 2}, {"scope_version": True}, {"scope_version": 0},
    {"scope_ref": "unknown"}, {"raw_transactions": "private-payload"},
    {"credentials": "private-token"}, {"tenant_id": None},
])
def test_invalid_envelope_has_no_payload_in_error(envelope, changes):
    with pytest.raises(InvalidEnvelope) as error:
        Envelope.parse({**envelope.model_dump(mode="json"), **changes})
    assert str(error.value) == "invalid_envelope"
    assert error.value.__cause__ is None


def test_json_roundtrip_and_config_secret_repr(envelope, config):
    assert Envelope.parse(envelope.model_dump(mode="json")) == envelope
    assert "a" * 64 not in repr(config) and "b" * 64 not in repr(config)
    for changes in [{"database_url": config.database_url.replace("worker", "app")},
                    {"broker_url": "redis://localhost:6379/0"},
                    {"database_url": config.database_url + "\n"},
                    {"broker_url": config.broker_url.replace(":5672/", ":99999/")},
                    {"instance_id": "unknown"}]:
        with pytest.raises(ValueError) as error:
            replace(config, **changes)
        assert str(error.value) == "Worker configuration invalid; values suppressed"


def test_transport_is_json_bounded_private_and_late_ack(config):
    app = transport.create_worker(config)
    assert set(app.tasks) == {transport.TASK}
    assert app.conf.accept_content == ["json"]
    assert app.conf.task_acks_late and app.conf.task_reject_on_worker_lost
    assert not app.conf.task_retry_on_worker_lost  # Broker delivery cap owns crash retries.
    assert app.conf.result_backend is None
    assert not app.conf.worker_enable_remote_control
    assert app.conf.broker_transport_options["confirm_publish"]
    assert not app.conf.task_create_missing_queues
    queue = next(q for q in app.conf.task_queues if q.name == transport.QUEUE)
    assert queue.queue_arguments["x-delivery-limit"] == 5
    assert app.tasks[transport.TASK].max_retries == 3
    for attempt in range(100):
        assert 0 <= transport.retry_delay(attempt) <= min(2**min(attempt, 5), 30)


def test_malformed_payload_is_discarded_not_recorded_or_dead_lettered(config, monkeypatch):
    def unexpected(*args):
        pytest.fail("Malformed envelope reached storage")
    monkeypatch.setattr(transport, "execute", unexpected)
    task = transport.create_worker(config).tasks[transport.TASK]
    with pytest.raises(Ignore):
        task.run({"private": "payload"})


@pytest.mark.parametrize("failure_type", [TransientFailure, SoftTimeLimitExceeded])
def test_retry_classification_and_limit(config, envelope, monkeypatch, failure_type):
    calls = []
    def transient(config, value, failure=None):
        calls.append(failure)
        if failure is None:
            raise failure_type("temporarily_unavailable")
    monkeypatch.setattr(transport, "execute", transient)
    task = transport.create_worker(config).tasks[transport.TASK]
    task.push_request(retries=0, called_directly=False, is_eager=True)
    try:
        with pytest.raises(Retry):
            task.run(envelope.model_dump(mode="json"))
    finally:
        task.pop_request()
    task.push_request(retries=3, called_directly=False)
    try:
        with pytest.raises(Reject) as error:
            task.run(envelope.model_dump(mode="json"))
        assert not error.value.requeue
        assert calls[-1] == "retry_exhausted"
    finally:
        task.pop_request()


def test_terminal_error_never_retries(config, envelope, monkeypatch):
    def terminal(config, value, failure=None):
        raise TerminalFailure("scope_or_operation_denied")
    monkeypatch.setattr(transport, "execute", terminal)
    with pytest.raises(Reject) as error:
        transport.create_worker(config).tasks[transport.TASK].run(envelope.model_dump(mode="json"))
    assert not error.value.requeue


@pytest.mark.parametrize("retries", [-1, True, 4, "1"])
def test_untrusted_retry_header_cannot_extend_attempt_limit(config, envelope, monkeypatch, retries):
    def unexpected(*args):
        pytest.fail('Malformed retry metadata reached storage')
    monkeypatch.setattr(transport, 'execute', unexpected)
    task = transport.create_worker(config).tasks[transport.TASK]
    task.push_request(retries=retries)
    try:
        with pytest.raises(Ignore):
            task.run(envelope.model_dump(mode='json'))
    finally:
        task.pop_request()


def test_logging_omits_untrusted_payload_and_exception():
    previous = logging.getLogger().handlers[:]
    previous_level = logging.getLogger().level
    try:
        transport.safe_logging()
        output = io.StringIO()
        logging.getLogger().handlers[0].setStream(output)
        try:
            raise ValueError("private-payload")
        except ValueError:
            logging.warning("private-token %r", {"raw": "private-finance"}, exc_info=True)
        # Formatter omits messages, but standard Formatter appends exc_info;
        # this test deliberately exercises that separate leakage channel.
        assert "private" not in output.getvalue()
    finally:
        logging.getLogger().handlers = previous
        logging.getLogger().setLevel(previous_level)
