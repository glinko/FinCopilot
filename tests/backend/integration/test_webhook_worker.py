"""Actual persistent RabbitMQ handoff and restricted notification-worker role."""

import os
import subprocess
import sys
from dataclasses import replace
from uuid import uuid4

import pytest
from fincopilot_api.providers.webhooks import WebhookConfig, WebhookGateway
from fincopilot_api.worker.store import TerminalFailure
from fincopilot_api.worker.webhooks import (
    NotificationPublisher,
    create_notification_worker,
    execute_hint,
)
from sqlalchemy import text
from test_connection_lifecycle import source as source
from test_finance import ledger as ledger
from test_sandbox_connector import sandbox as sandbox
from test_webhook_inbox import Capture, post_signed_notice, state
from test_webhook_inbox import inbox as inbox
from test_workers import service as service
from test_workers import until

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("sandbox", ["MOCK", "MX", "FINICITY"], indirect=True)
async def test_persistent_notification_queue_duplicates_revocation_and_worker_scope(
    service, inbox, migration_engine, tmp_path
):
    config = service[0]
    old_gateway, old_endpoint, notice, _ = inbox
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.webhook_subscriptions SET worker_principal_id=:principal,generation=generation+1 WHERE id=:id"
            ),
            {"principal": config.principal_id, "id": old_endpoint.id},
        )
    endpoint = old_endpoint.model_copy(update={"generation": 2})
    gateway = WebhookGateway(old_gateway.factory, WebhookConfig(endpoints=(endpoint,)))
    await post_signed_notice(gateway, endpoint, notice, migration_engine)
    app = create_notification_worker(config)
    publisher = NotificationPublisher(app)
    queued = Capture()
    await gateway.dispatch_once(endpoint, queued)
    hint = queued.hints[0]
    # Persistent task is published before the new consumer is started.
    await publisher.publish(hint)
    log = tmp_path / "notification-worker.log"
    descriptor = os.open(log, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "wb") as output:
        process = subprocess.Popen(
            [sys.executable, "-m", "fincopilot_api.worker.webhooks"],
            env={
                **os.environ,
                "FINCOPILOT_WORKER_PRINCIPAL_ID": str(config.principal_id),
                "FINCOPILOT_WORKER_INSTANCE_ID": config.instance_id,
            },
            stdout=output,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    try:
        until(
            lambda: (
                bool(state(migration_engine, endpoint))
                and state(migration_engine, endpoint)[0][0] == "ready"
            )
        )
        assert execute_hint(config, hint) == "duplicate"
        await publisher.publish(hint)
        assert state(migration_engine, endpoint)[0][0] == "ready"
        with pytest.raises(TerminalFailure):
            execute_hint(replace(config, principal_id=uuid4()), hint)
        with pytest.raises(TerminalFailure):
            execute_hint(config, hint.model_copy(update={"tenant_id": uuid4()}))
        with pytest.raises(TerminalFailure):
            execute_hint(config, hint.model_copy(update={"claim_id": uuid4()}))
        later = notice.model_copy(update={"external_id": "evt_revoked"})
        await gateway.receive(endpoint, (later,))
        collected = Capture()
        await gateway.dispatch_once(endpoint, collected)
        assert len(collected.hints) == 1
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "UPDATE app.consents SET revoked_at=clock_timestamp(),revision=revision+1 WHERE tenant_id=:tenant AND purpose='financial_data' AND revoked_at IS NULL"
                ),
                {"tenant": endpoint.tenant_id},
            )
        await publisher.publish(collected.hints[0])

        def revoked_notice_suppressed():
            with migration_engine.connect() as db:
                return (
                    db.execute(
                        text(
                            "SELECT state FROM app.webhook_deliveries WHERE subscription_id=:subscription AND event_id=:event"
                        ),
                        {"subscription": endpoint.id, "event": collected.hints[0].event_id},
                    ).scalar_one()
                    == "suppressed"
                )

        # A duplicate of the earlier ready notification may also be suppressed
        # after revocation. Assert this exact queued event, not a global count.
        until(revoked_notice_suppressed)
        with migration_engine.connect() as db:
            assert (
                db.execute(
                    text(
                        "SELECT count(*) FROM app.transactions t JOIN app.accounts a ON a.id=t.account_id WHERE a.connection_id IN (SELECT connection_id FROM app.provider_source_bindings WHERE tenant_id=:tenant AND configuration_id=:cfg)"
                    ),
                    {"tenant": endpoint.tenant_id, "cfg": endpoint.configuration_id},
                ).scalar_one()
                == 0
            )
    finally:
        process.terminate()
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
        with app.connection_for_write() as connection:
            for queue in app.conf.task_queues:
                queue.bind(connection.channel()).purge()
        app.close()
        diagnostics = log.read_text(encoding="utf-8", errors="replace")
        for marker in (
            config.broker_url,
            config.database_url,
            endpoint.keys[0].secret.get_secret_value(),
            notice.profile_id,
            notice.record_id,
        ):
            if marker in diagnostics:
                pytest.fail("Private marker found in notification diagnostics", pytrace=False)
