"""Real restricted runtime transactions and synthetic verified source mappings."""

import asyncio
import base64
import hmac
import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx2 as httpx
import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import privacy
from fincopilot_api.app import create_app
from fincopilot_api.providers.webhooks import (
    Notice,
    WebhookConfig,
    WebhookEndpoint,
    WebhookFailure,
    WebhookGateway,
)
from fincopilot_api.settings import load_settings
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_connection_lifecycle import source as source
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_sandbox_connector import sandbox as sandbox

pytestmark = pytest.mark.integration


@pytest.fixture
async def inbox(ledger, sandbox, source, migration_engine):
    factory = ledger[0]
    cfg = sandbox[0].config
    selected = WebhookEndpoint.model_validate(
        {
            "id": uuid4(),
            "tenant_id": cfg.tenant_id,
            "configuration_id": cfg.configuration_id,
            "generation": 1,
            "environment_id": cfg.environment_id,
            "keys": [
                {
                    "secret": "synthetic_subscription_key_not_for_network",
                    "not_before": datetime.now(timezone.utc) - timedelta(days=1),
                    "not_after": datetime.now(timezone.utc) + timedelta(days=1),
                }
            ],
        }
    )
    with migration_engine.begin() as db:
        row = db.execute(
            text(
                "SELECT b.id,p.external_id,b.external_connection_id FROM app.provider_source_bindings b JOIN app.provider_profiles p ON p.id=b.profile_id WHERE b.tenant_id=:tenant AND b.connection_id=:connection"
            ),
            {"tenant": cfg.tenant_id, "connection": source[0]},
        ).one()
        db.execute(
            text(
                "INSERT INTO app.webhook_subscriptions(id,tenant_id,configuration_id,configuration_generation,environment_id,enabled) VALUES(:id,:tenant,:cfg,1,:env,true)"
            ),
            {
                "id": selected.id,
                "tenant": cfg.tenant_id,
                "cfg": cfg.configuration_id,
                "env": cfg.environment_id,
            },
        )
    notice = Notice(
        external_id="evt_synthetic",
        event_type="connection.synced.successful",
        occurred_at=datetime.now(timezone.utc),
        profile_id=row[1],
        record_id=row[2],
        record_kind="connection",
    )
    gateway = WebhookGateway(factory, WebhookConfig(endpoints=(selected,)))
    try:
        yield gateway, selected, notice, row[0]
    finally:
        with migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.webhook_events WHERE tenant_id=:tenant"),
                {"tenant": cfg.tenant_id},
            )
            db.execute(
                text("DELETE FROM app.webhook_subscriptions WHERE id=:id"), {"id": selected.id}
            )


def state(engine, endpoint):
    with engine.connect() as db:
        return db.execute(
            text(
                "SELECT state,attempts,claim_id FROM app.webhook_deliveries WHERE subscription_id=:id ORDER BY event_id"
            ),
            {"id": endpoint.id},
        ).all()


def expire(engine, endpoint):
    with engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.webhook_deliveries SET lease_until=clock_timestamp()-interval '1 second' WHERE subscription_id=:id AND state IN ('claimed','published')"
            ),
            {"id": endpoint.id},
        )


class Capture:
    def __init__(self, fail=False):
        self.hints = []
        self.fail = fail

    async def publish(self, hint):
        self.hints.append(hint)
        if self.fail:
            raise TimeoutError("synthetic_lost_publish_receipt")


async def test_raw_http_ack_commits_minimized_inbox_and_no_financial_payload(
    inbox, migration_engine
):
    gateway, endpoint, notice, _ = inbox
    await post_signed_notice(gateway, endpoint, notice, migration_engine)


async def post_signed_notice(gateway, endpoint, notice, migration_engine):
    app = create_app(load_settings())
    app.state.webhook_gateway = gateway
    timestamp = str(int(datetime.now(timezone.utc).timestamp()))
    raw = json.dumps(
        {
            "environment": {"id": endpoint.environment_id, "mode": "SANDBOX"},
            "eventTypes": [notice.event_type],
            "events": [
                {
                    "id": notice.external_id,
                    "at": notice.occurred_at.isoformat(),
                    "type": notice.event_type,
                    "profile": {"id": notice.profile_id, "metadata": {"tenant_id": str(uuid4())}},
                    "record": {
                        "id": notice.record_id,
                        "amount": "private_payload_should_not_persist",
                    },
                }
            ],
        }
    ).encode()
    signature = base64.b64encode(
        hmac.digest(
            endpoint.keys[0].secret.get_secret_value().encode(),
            b"1" + timestamp.encode() + raw,
            "sha256",
        )
    ).decode()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/webhooks/v1/quiltt/" + str(endpoint.id),
            content=raw,
            headers={
                "content-type": "application/json",
                "quiltt-timestamp": timestamp,
                "quiltt-signature": signature,
            },
        )
    assert response.status_code == 204 and not response.content
    assert state(migration_engine, endpoint)[0][0] == "pending"
    with migration_engine.connect() as db:
        data = (
            db.execute(
                text("SELECT to_jsonb(e)::text FROM app.webhook_events e WHERE tenant_id=:tenant"),
                {"tenant": endpoint.tenant_id},
            )
            .scalars()
            .all()
        )
        assert len(data) == 1 and "private_payload" not in data[0] and "secret" not in data[0]


async def test_atomic_durable_receipt_duplicates_and_out_of_order_are_only_hints(
    inbox, ledger, migration_engine
):
    gateway, endpoint, notice, binding = inbox
    await asyncio.gather(gateway.receive(endpoint, (notice,)), gateway.receive(endpoint, (notice,)))
    earlier = notice.model_copy(
        update={"external_id": "evt_earlier", "occurred_at": notice.occurred_at - timedelta(days=3)}
    )
    await gateway.receive(endpoint, (earlier,))
    assert [r[0] for r in state(migration_engine, endpoint)] == ["pending", "pending"]
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.webhook_events WHERE tenant_id=:tenant AND binding_id=:binding"
                ),
                {"tenant": endpoint.tenant_id, "binding": binding},
            ).scalar_one()
            == 2
        )
        assert (
            db.execute(
                text("SELECT connectivity FROM app.connection_lifecycle WHERE connection_id=:id"),
                {"id": ledger[7].id},
            ).scalar_one_or_none()
            is None
        )
        assert (
            db.execute(
                text("SELECT count(*) FROM app.transactions WHERE account_id=:id"),
                {"id": ledger[8].id},
            ).scalar_one()
            == 0
        )
    changed = notice.model_copy(update={"event_type": "connection.disconnected"})
    with pytest.raises(WebhookFailure):
        await gateway.receive(endpoint, (changed,))
    assert len(state(migration_engine, endpoint)) == 2


async def test_commit_before_enqueue_and_lost_publish_receipt_recover_with_fenced_claim(
    inbox, migration_engine
):
    gateway, endpoint, notice, _ = inbox
    await gateway.receive(endpoint, (notice,))
    restarted = WebhookGateway(gateway.factory, WebhookConfig(endpoints=(endpoint,)))
    lost = Capture(fail=True)
    assert await restarted.dispatch_once(endpoint, lost) == 0
    assert state(migration_engine, endpoint)[0][:2] == ("claimed", 1)
    assert await restarted.dispatch_once(endpoint, Capture()) == 0
    expire(migration_engine, endpoint)
    delivered = Capture()
    assert await restarted.dispatch_once(endpoint, delivered) == 1
    assert lost.hints[0].event_id == delivered.hints[0].event_id
    assert lost.hints[0].claim_id != delivered.hints[0].claim_id
    async with gateway.factory.begin() as session:
        old = lost.hints[0]
        await session.execute(
            text("SELECT app.webhook_published(:id,:tenant,:event,:claim)"),
            {
                "id": endpoint.id,
                "tenant": endpoint.tenant_id,
                "event": old.event_id,
                "claim": old.claim_id,
            },
        )
    assert state(migration_engine, endpoint)[0] == ("published", 2, delivered.hints[0].claim_id)
    # Published-but-unconsumed messages are also recoverable after bounded lease.
    expire(migration_engine, endpoint)
    again = Capture()
    assert await restarted.dispatch_once(endpoint, again) == 1
    assert again.hints[0].claim_id != delivered.hints[0].claim_id


async def test_unmapped_event_rolls_back_entire_batch_no_default_scope(inbox, migration_engine):
    gateway, endpoint, notice, _ = inbox
    unscoped = notice.model_copy(update={"external_id": "evt_other", "profile_id": "p_unmapped"})
    with pytest.raises(WebhookFailure):
        await gateway.receive(endpoint, (notice, unscoped))
    assert state(migration_engine, endpoint) == []
    with pytest.raises(WebhookFailure):
        await gateway.receive(endpoint.model_copy(update={"tenant_id": uuid4()}), (notice,))
    assert state(migration_engine, endpoint) == []


@pytest.mark.parametrize(
    "change",
    [
        "consent",
        "membership",
        "tenant",
        "namespace",
        "binding",
        "profile",
        "configuration",
        "disconnect",
        "subscription",
    ],
)
async def test_revocation_or_stale_scope_cannot_schedule_or_resurrect(
    inbox, ledger, migration_engine, change
):
    gateway, endpoint, notice, binding = inbox
    await gateway.receive(endpoint, (notice,))
    with migration_engine.begin() as db:
        params = {
            "tenant": endpoint.tenant_id,
            "id": binding,
            "cfg": endpoint.configuration_id,
            "actor": ledger[1].id,
            "subscription": endpoint.id,
        }
        queries = {
            "consent": "UPDATE app.consents SET revoked_at=clock_timestamp(),revision=revision+1 WHERE tenant_id=:tenant AND purpose='financial_data' AND revoked_at IS NULL",
            "membership": "UPDATE app.tenant_memberships SET version=version+1 WHERE tenant_id=:tenant AND user_id=:actor",
            "tenant": "UPDATE app.tenants SET version=version+1 WHERE id=:tenant",
            "namespace": "UPDATE app.provider_namespaces SET status='revoked' WHERE tenant_id=:tenant AND provider='quiltt'",
            "binding": "UPDATE app.provider_source_bindings SET generation=generation+1 WHERE id=:id",
            "profile": "UPDATE app.provider_profiles SET generation=generation+1 WHERE tenant_id=:tenant AND configuration_id=:cfg",
            "configuration": "UPDATE app.provider_configurations SET generation=generation+1 WHERE id=:cfg",
            "disconnect": "INSERT INTO app.connection_lifecycle(tenant_id,workspace_id,connection_id,control) SELECT tenant_id,workspace_id,connection_id,'disconnected' FROM app.provider_source_bindings WHERE id=:id",
            "subscription": "UPDATE app.webhook_subscriptions SET generation=generation+1 WHERE id=:subscription",
        }
        db.execute(text(queries[change]), params)
    if change == "subscription":
        with pytest.raises(WebhookFailure):
            await gateway.dispatch_once(endpoint, Capture())
    else:
        captured = Capture()
        assert await gateway.dispatch_once(endpoint, captured) == 0 and not captured.hints
        assert state(migration_engine, endpoint)[0][0] == "suppressed"
    # Generation changes can still permit NEW notices in current scope; the old
    # already-suppressed receipt is never promoted back to pending by redelivery.
    if change in {"membership", "tenant", "binding", "profile"}:
        await gateway.receive(endpoint, (notice,))
        assert state(migration_engine, endpoint)[0][0] == "suppressed"
    else:
        with pytest.raises(WebhookFailure):
            await gateway.receive(endpoint, (notice,))


async def test_no_runtime_dml_or_private_helper_and_no_tenant_admin_financial_bypass(
    inbox, ledger, second_tenant
):
    gateway, endpoint, notice, _ = inbox
    await gateway.receive(endpoint, (notice,))
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.webhook_events"))
        ).scalar_one() == 0
        for table in ("webhook_subscriptions", "webhook_deliveries"):
            with pytest.raises(DBAPIError):
                async with context.session.begin_nested():
                    await context.session.execute(text("SELECT * FROM app." + table))
        with pytest.raises(DBAPIError):
            async with context.session.begin_nested():
                await context.session.execute(
                    text("SELECT app.webhook_source_lock(:tenant,:binding)"),
                    {"tenant": endpoint.tenant_id, "binding": inbox[3]},
                )
        assert not (
            await context.session.execute(
                text("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user")
            )
        ).scalar_one()


async def test_receipt_authorization_locks_serialize_with_revocation(
    inbox, ledger, migration_engine
):
    gateway, endpoint, notice, _ = inbox
    session = gateway.factory()
    await session.begin()
    await session.execute(
        text(
            "SELECT app.webhook_receive(:endpoint,:tenant,:cfg,1,:env,CAST(:notice AS jsonb),:digest)"
        ),
        {
            "endpoint": endpoint.id,
            "tenant": endpoint.tenant_id,
            "cfg": endpoint.configuration_id,
            "env": endpoint.environment_id,
            "notice": notice.model_dump_json(),
            "digest": notice.digest(),
        },
    )

    async def revoke():
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            consents = await privacy.list_consents(context)
            selected = next(
                c
                for c in consents
                if c.workspace_id == ledger[3].id
                and c.purpose == "financial_data"
                and c.revoked_at is None
            )
            await privacy.revoke(context, selected.id)

    task = asyncio.create_task(revoke())
    try:
        await asyncio.sleep(0.1)
        assert not task.done()
        await session.commit()
        await task
    finally:
        await session.close()
        if not task.done():
            task.cancel()
    assert await gateway.dispatch_once(endpoint, Capture()) == 0
    assert state(migration_engine, endpoint)[0][0] == "suppressed"


async def test_retry_budget_and_captured_proof_are_durable(inbox, migration_engine):
    gateway, endpoint, notice, _ = inbox
    await gateway.receive(endpoint, (notice,))
    with migration_engine.begin() as db:
        with pytest.raises(DBAPIError):
            with db.begin_nested():
                db.execute(
                    text(
                        "UPDATE app.webhook_deliveries SET source_proof='{}'::jsonb WHERE subscription_id=:id"
                    ),
                    {"id": endpoint.id},
                )
    for attempt in range(10):
        assert await gateway.dispatch_once(endpoint, Capture(fail=True)) == 0
        assert state(migration_engine, endpoint)[0][1] == attempt + 1
        expire(migration_engine, endpoint)
    assert await gateway.dispatch_once(endpoint, Capture()) == 0
    assert state(migration_engine, endpoint)[0][:2] == ("dead_letter", 10)
    await gateway.receive(endpoint, (notice,))
    assert state(migration_engine, endpoint)[0][0] == "dead_letter"


async def test_regrant_does_not_rebind_suppressed_event_but_new_notice_can_progress(inbox, ledger):
    gateway, endpoint, notice, _ = inbox
    await gateway.receive(endpoint, (notice,))
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consents = await privacy.list_consents(context)
        selected = next(
            c
            for c in consents
            if c.workspace_id == ledger[3].id
            and c.purpose == "financial_data"
            and c.revoked_at is None
        )
        await privacy.revoke(context, selected.id)
    assert await gateway.dispatch_once(endpoint, Capture()) == 0
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.grant(context, ledger[3].id, "financial_data", privacy.POLICY_VERSION)
    await gateway.receive(endpoint, (notice,))
    assert await gateway.dispatch_once(endpoint, Capture()) == 0
    later = notice.model_copy(update={"external_id": "evt_new_grant"})
    await gateway.receive(endpoint, (later,))
    captured = Capture()
    assert await gateway.dispatch_once(endpoint, captured) == 1 and len(captured.hints) == 1
