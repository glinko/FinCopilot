"""Real Celery routing and Kombu protocol over its isolated in-memory transport."""

from uuid import uuid4

import pytest
from celery.exceptions import QueueNotFound
from fincopilot_api.worker.privacy import FAILED, QUEUES, TASKS, PrivacyHint, PrivacyPublisher


@pytest.mark.parametrize("kind", ["delete", "export"])
def test_privacy_publisher_expands_known_routes_and_sends_only_persistent_opaque_hint(kind):
    publisher = PrivacyPublisher("memory://")
    hint = PrivacyHint(version=1, tenant_id=uuid4(), job_id=uuid4(), claim_id=uuid4(), kind=kind)
    try:
        assert publisher.app.conf.task_create_missing_queues is False
        assert set(publisher.app.amqp.queues) == {*QUEUES.values(), *FAILED.values()}
        # Exercise actual send_task routing/serialization, not a patched send_task.
        # Only the broker transport is in-memory; this is not RabbitMQ evidence.
        publisher._send(hint)
        with publisher.app.connection_for_read() as connection:
            with connection.SimpleQueue(QUEUES[kind]) as queue:
                message = queue.get(block=False)
                assert message.headers["task"] == TASKS[kind]
                assert message.headers["argsrepr"] == "()"
                assert message.headers["kwargsrepr"] == "[privacy hint]"
                assert message.properties["delivery_mode"] == 2
                assert message.delivery_info["exchange"] == "fincopilot.privacy"
                assert message.delivery_info["routing_key"] == QUEUES[kind]
                args, kwargs, _ = message.payload
                assert args == []
                assert kwargs == {"envelope": hint.model_dump(mode="json")}
                assert set(kwargs["envelope"]) == {
                    "version",
                    "tenant_id",
                    "job_id",
                    "claim_id",
                    "kind",
                }
                message.ack()
                assert queue.qsize() == 0
        with pytest.raises(QueueNotFound):
            publisher.app.amqp.router.route(
                {"queue": "fincopilot.unregistered.v1"}, TASKS[kind], args=(), kwargs={}
            )
    finally:
        publisher.app.close()
