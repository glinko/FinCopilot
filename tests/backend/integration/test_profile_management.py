"""Real non-bypass SQL plus a deterministic synthetic metadata-only provider."""

import asyncio
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import privacy
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.gateway import ProviderGateway, ProviderRegistry
from fincopilot_api.providers.profile_client import UpstreamSession
from fincopilot_api.providers.quiltt import ProfileReceipt
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant

pytestmark = pytest.mark.integration


class SyntheticPort:
    def configuration(self):
        return "mock", "synthetic", "profile_fixture"

    def __init__(self):
        self.created = {}
        self.creations = 0
        self.issues = 0
        self.checks = 0
        self.revocations = 0
        self.ambiguous = False
        self.absent = False
        self.wrong_uuid = False
        self.fail_check = False
        self.fail_revoke = False
        self.entered = asyncio.Event()
        self.release = asyncio.Event()
        self.release.set()

    async def create(self, remote_uuid):
        self.creations += 1
        receipt = ProfileReceipt(id="p_Synthetic" + remote_uuid.hex, uuid=remote_uuid)
        if not self.absent:
            self.created[remote_uuid] = receipt
        if self.ambiguous or self.absent:
            raise ProviderError(ErrorCode.UNAVAILABLE)
        return ProfileReceipt(id=receipt.id, uuid=uuid4()) if self.wrong_uuid else receipt

    async def get(self, remote_uuid):
        if remote_uuid not in self.created:
            raise ProviderError(ErrorCode.DISCONNECTED)
        return self.created[remote_uuid]

    async def issue(self, receipt):
        self.issues += 1
        expires = (datetime.now(timezone.utc) + timedelta(hours=1)).replace(microsecond=0)
        return UpstreamSession(
            token=SecretStr("synthetic-profile-session-canary"),
            userId=receipt.id,
            userUuid=receipt.uuid,
            environmentId="env_Synthetic",
            expiration=int(expires.timestamp()),
            expiresAt=expires,
        )

    async def check(self, session):
        self.checks += 1
        self.entered.set()
        await self.release.wait()
        if self.fail_check:
            raise ProviderError(ErrorCode.DENIED)

    async def revoke(self, session):
        self.revocations += 1
        if self.fail_revoke:
            raise ProviderError(ErrorCode.UNAVAILABLE)


@pytest.fixture
async def profiles(ledger, migration_engine):
    factory, actor, _, workspace, *_ = ledger
    configuration = uuid4()
    port = SyntheticPort()
    registry = ProviderRegistry()
    registry.profiles.register(
        workspace.tenant_id, configuration, "mock", "synthetic", "profile_fixture", port
    )
    with migration_engine.begin() as db:
        db.execute(
            text("""INSERT INTO app.provider_configurations
            (id,tenant_id,adapter,environment,configuration_ref,status)
            VALUES (:id,:tenant,'mock','synthetic','profile_fixture','active')"""),
            {"id": configuration, "tenant": workspace.tenant_id},
        )
    manager = ProviderGateway(registry).profile_manager(factory)
    try:
        yield manager, port, configuration
    finally:
        with migration_engine.begin() as db:
            for table in (
                "provider_profile_leases",
                "provider_profile_scopes",
                "provider_profile_contexts",
                "provider_profiles",
            ):
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": workspace.tenant_id},
                )
            db.execute(
                text("DELETE FROM app.provider_configurations WHERE id=:id"), {"id": configuration}
            )


async def active(ledger, profiles, request_id=None):
    _, actor, _, workspace, *_ = ledger
    manager, _, configuration = profiles
    return await manager.create(
        actor, workspace.tenant_id, workspace.id, configuration, request_id or uuid4()
    )


async def test_profile_context_is_explicit_and_idempotent(ledger, profiles, migration_engine):
    _, actor, _, workspace, *_ = ledger
    manager, port, configuration = profiles
    key = uuid4()
    first = await active(ledger, profiles, key)
    retry = await active(ledger, profiles, key)
    other = await active(ledger, profiles)
    assert first == retry and other.id != first.id and port.creations == 2
    assert set(first.model_dump()) == {"id", "state"}
    with migration_engine.connect() as db:
        rows = db.execute(
            text(
                "SELECT remote_uuid,configuration_id,actor_user_id,profile_id FROM app.provider_profile_contexts WHERE tenant_id=:tenant"
            ),
            {"tenant": workspace.tenant_id},
        ).all()
        assert len(rows) == 2
        assert all(
            row.remote_uuid not in {actor.id, workspace.id, first.id, other.id} for row in rows
        )
        assert all(
            row.configuration_id == configuration
            and row.actor_user_id == actor.id
            and row.profile_id is not None
            for row in rows
        )
        assert (
            db.execute(
                text("SELECT count(*) FROM app.accounts WHERE tenant_id=:tenant"),
                {"tenant": workspace.tenant_id},
            ).scalar_one()
            == 2
        )


async def test_additional_workspace_requires_explicit_owner_and_consent(ledger, profiles):
    factory, actor, _, workspace, business, *_ = ledger
    manager, port, _ = profiles
    created = await active(ledger, profiles)
    with pytest.raises(ProviderError):
        await manager.authorize_workspace(actor, workspace.tenant_id, created.id, business.id)
    async with tenant_transaction(factory, actor) as context:
        await privacy.grant(context, business.id, "financial_data", privacy.POLICY_VERSION)
    with pytest.raises(ProviderError):
        await manager.issue(actor, workspace.tenant_id, business.id, created.id)
    await manager.authorize_workspace(actor, workspace.tenant_id, created.id, business.id)
    await manager.issue(actor, workspace.tenant_id, business.id, created.id)
    assert port.creations == 1 and port.issues == 0


async def test_foreign_actor_admin_and_configuration_do_not_grant_profile(
    ledger, profiles, migration_engine
):
    factory, actor, other, workspace, *_ = ledger
    manager, port, configuration = profiles
    created = await active(ledger, profiles)
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.tenant_memberships SET role='tenant_admin' WHERE tenant_id=:tenant AND user_id=:actor"
            ),
            {"tenant": workspace.tenant_id, "actor": other.id},
        )
    for operation in (
        manager.issue(other, workspace.tenant_id, workspace.id, created.id),
        manager.create(other, workspace.tenant_id, workspace.id, configuration, uuid4()),
        manager.reserve(actor, workspace.tenant_id, workspace.id, uuid4(), uuid4()),
        manager.revoke(other, workspace.tenant_id, created.id),
    ):
        with pytest.raises(ProviderError):
            await operation
    async with tenant_transaction(factory, other) as context:
        for table in (
            "provider_profile_contexts",
            "provider_profile_scopes",
            "provider_profile_leases",
        ):
            assert (
                await context.session.execute(text(f"SELECT count(*) FROM app.{table}"))
            ).scalar_one() == 0
    assert port.creations == 1 and port.issues == 0


async def test_same_actor_cannot_reuse_context_in_another_tenant(ledger, profiles, second_tenant):
    _, actor, _, workspace, *_ = ledger
    manager, port, _ = profiles
    created = await active(ledger, profiles)
    _, other_workspace, *_ = second_tenant
    with pytest.raises(ProviderError):
        await manager.issue(actor, other_workspace.tenant_id, workspace.id, created.id)
    assert port.issues == 0


@pytest.mark.parametrize("absent", [False, True])
async def test_ambiguous_creation_never_posts_twice(ledger, profiles, migration_engine, absent):
    _, actor, _, workspace, *_ = ledger
    manager, port, configuration = profiles
    port.ambiguous, port.absent = True, absent
    key = uuid4()
    with pytest.raises(ProviderError):
        await active(ledger, profiles, key)
    with migration_engine.connect() as db:
        identity, state = db.execute(
            text("SELECT id,state FROM app.provider_profile_contexts WHERE request_id=:key"),
            {"key": key},
        ).one()
    assert state == "uncertain"
    with pytest.raises(ProviderError):
        await active(ledger, profiles, key)
    assert port.creations == 1
    if absent:
        with pytest.raises(ProviderError):
            await manager.reconcile(actor, workspace.tenant_id, workspace.id, identity)
    else:
        assert (
            await manager.reconcile(actor, workspace.tenant_id, workspace.id, identity)
        ).state == "active"
        assert (await active(ledger, profiles, key)).id == identity
    assert port.creations == 1


async def test_concurrent_creation_has_one_durable_attempt(ledger, profiles):
    key = uuid4()
    results = await asyncio.gather(
        *(active(ledger, profiles, key) for _ in range(3)), return_exceptions=True
    )
    assert any(getattr(result, "state", None) == "active" for result in results)
    assert profiles[1].creations == 1
    assert all(isinstance(result, ProviderError) or result.state == "active" for result in results)


async def test_mismatched_provider_uuid_never_becomes_a_mapping(ledger, profiles, migration_engine):
    profiles[1].wrong_uuid = True
    with pytest.raises(ProviderError):
        await active(ledger, profiles)
    with migration_engine.connect() as db:
        assert db.execute(
            text("SELECT state,profile_id FROM app.provider_profile_contexts")
        ).one() == ("uncertain", None)


async def test_short_lease_is_one_use_and_never_returns_upstream_token(
    ledger, profiles, migration_engine
):
    _, actor, _, workspace, *_ = ledger
    manager, port, _ = profiles
    created = await active(ledger, profiles)
    lease = await manager.issue(actor, workspace.tenant_id, workspace.id, created.id)
    assert set(lease.model_dump()) == {"id", "expires_at"}
    assert 0 < (lease.expires_at - datetime.now(timezone.utc)).total_seconds() <= 120
    assert port.issues == 0
    assert (await manager.consume(actor, workspace.tenant_id, lease.id)).id == created.id
    with pytest.raises(ProviderError):
        await manager.consume(actor, workspace.tenant_id, lease.id)
    assert (port.issues, port.checks, port.revocations) == (1, 1, 1)
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT state FROM app.provider_profile_leases WHERE id=:id"), {"id": lease.id}
            ).scalar_one()
            == "consumed"
        )


@pytest.mark.parametrize("failure", ["fail_check", "fail_revoke"])
async def test_failure_still_consumes_lease_and_attempts_revoke(
    ledger, profiles, migration_engine, failure
):
    _, actor, _, workspace, *_ = ledger
    manager, port, _ = profiles
    created = await active(ledger, profiles)
    lease = await manager.issue(actor, workspace.tenant_id, workspace.id, created.id)
    setattr(port, failure, True)
    with pytest.raises(ProviderError):
        await manager.consume(actor, workspace.tenant_id, lease.id)
    with pytest.raises(ProviderError):
        await manager.consume(actor, workspace.tenant_id, lease.id)
    assert port.issues == 1 and port.revocations == 1
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT state FROM app.provider_profile_leases WHERE id=:id"), {"id": lease.id}
            ).scalar_one()
            == "consumed"
        )


async def test_context_revocation_is_local_terminal_and_invalidates_sessions(
    ledger, profiles, migration_engine
):
    _, actor, _, workspace, *_ = ledger
    manager, port, _ = profiles
    created = await active(ledger, profiles)
    lease = await manager.issue(actor, workspace.tenant_id, workspace.id, created.id)
    await manager.revoke(actor, workspace.tenant_id, created.id)
    await manager.revoke(actor, workspace.tenant_id, created.id)
    with pytest.raises(ProviderError):
        await manager.consume(actor, workspace.tenant_id, lease.id)
    with migration_engine.begin() as db:
        assert (
            db.execute(
                text("SELECT state FROM app.provider_profile_leases WHERE id=:id"), {"id": lease.id}
            ).scalar_one()
            == "revoked"
        )
        with pytest.raises(DBAPIError), db.begin_nested():
            db.execute(
                text(
                    "UPDATE app.provider_profile_contexts SET state='reserved',generation=generation+1 WHERE id=:id"
                ),
                {"id": created.id},
            )
    assert port.issues == 0


async def revoke_consent(ledger):
    factory, actor, _, workspace, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        item = next(
            x
            for x in await privacy.list_consents(context)
            if x.workspace_id == workspace.id
            and x.purpose == "financial_data"
            and x.revoked_at is None
        )
        await privacy.revoke(context, item.id)


async def test_consent_regrant_does_not_resurrect_old_context_or_lease(ledger, profiles):
    factory, actor, _, workspace, *_ = ledger
    manager, port, _ = profiles
    created = await active(ledger, profiles)
    lease = await manager.issue(actor, workspace.tenant_id, workspace.id, created.id)
    await revoke_consent(ledger)
    async with tenant_transaction(factory, actor) as context:
        assert (
            await context.session.execute(
                text("SELECT count(*) FROM app.provider_profile_contexts")
            )
        ).scalar_one() == 0
        await privacy.grant(context, workspace.id, "financial_data", privacy.POLICY_VERSION)
    for operation in (
        manager.consume(actor, workspace.tenant_id, lease.id),
        manager.authorize_workspace(actor, workspace.tenant_id, created.id, workspace.id),
        manager.issue(actor, workspace.tenant_id, workspace.id, created.id),
    ):
        with pytest.raises(ProviderError):
            await operation
    await manager.revoke(actor, workspace.tenant_id, created.id)
    assert port.issues == 0


@pytest.mark.parametrize("target", ["profile", "configuration", "expiry"])
async def test_stale_or_expired_lease_never_issues_upstream_session(
    ledger, profiles, migration_engine, target
):
    _, actor, _, workspace, *_ = ledger
    manager, port, configuration = profiles
    created = await active(ledger, profiles)
    lease = await manager.issue(actor, workspace.tenant_id, workspace.id, created.id)
    with migration_engine.begin() as db:
        if target == "profile":
            db.execute(
                text(
                    "UPDATE app.provider_profiles SET generation=generation+1 WHERE configuration_id=:cfg"
                ),
                {"cfg": configuration},
            )
        elif target == "configuration":
            db.execute(
                text(
                    "UPDATE app.provider_configurations SET status='disabled',generation=2 WHERE id=:id"
                ),
                {"id": configuration},
            )
            db.execute(
                text(
                    "UPDATE app.provider_configurations SET status='active',generation=3 WHERE id=:id"
                ),
                {"id": configuration},
            )
        else:
            lease_id = db.execute(
                text("""INSERT INTO app.provider_profile_leases
            (tenant_id,context_id,actor_user_id,workspace_id,context_generation,configuration_generation,
             profile_generation,consent_id,consent_revision,issued_at,expires_at)
            SELECT tenant_id,context_id,actor_user_id,workspace_id,context_generation,configuration_generation,
             profile_generation,consent_id,consent_revision,clock_timestamp()-interval '5 minutes',clock_timestamp()-interval '4 minutes'
            FROM app.provider_profile_leases WHERE id=:id RETURNING id"""),
                {"id": lease.id},
            ).scalar_one()
            lease = lease.model_copy(update={"id": lease_id})
    with pytest.raises(ProviderError):
        await manager.consume(actor, workspace.tenant_id, lease.id)
    assert port.issues == 0


async def test_consent_revocation_waits_for_closed_session_operation(ledger, profiles):
    _, actor, _, workspace, *_ = ledger
    manager, port, _ = profiles
    created = await active(ledger, profiles)
    lease = await manager.issue(actor, workspace.tenant_id, workspace.id, created.id)
    port.release.clear()
    consuming = asyncio.create_task(manager.consume(actor, workspace.tenant_id, lease.id))
    await asyncio.wait_for(port.entered.wait(), 5)
    revoking = asyncio.create_task(revoke_consent(ledger))
    try:
        with pytest.raises(TimeoutError):
            await asyncio.wait_for(asyncio.shield(revoking), 0.15)
    finally:
        port.release.set()
        await asyncio.gather(consuming, revoking)
    assert port.revocations == 1
    with pytest.raises(ProviderError):
        await manager.issue(actor, workspace.tenant_id, workspace.id, created.id)


async def test_runtime_dml_and_identity_rewrites_are_denied(ledger, profiles, migration_engine):
    factory, actor, _, workspace, *_ = ledger
    created = await active(ledger, profiles)
    async with tenant_transaction(factory, actor) as context:
        assert not (
            await context.session.execute(
                text("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname=current_user")
            )
        ).scalar_one()
        for table in (
            "provider_profile_contexts",
            "provider_profile_scopes",
            "provider_profile_leases",
        ):
            with pytest.raises(DBAPIError):
                async with context.session.begin_nested():
                    await context.session.execute(text(f"DELETE FROM app.{table}"))
    with migration_engine.begin() as db:
        with pytest.raises(DBAPIError), db.begin_nested():
            db.execute(
                text(
                    "UPDATE app.provider_profile_contexts SET remote_uuid=gen_random_uuid(),generation=generation+1 WHERE id=:id"
                ),
                {"id": created.id},
            )
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.security_audit_events WHERE tenant_id=:tenant AND action IN ('provider_context_changed','provider_scope_changed')"
                ),
                {"tenant": workspace.tenant_id},
            ).scalar_one()
            >= 3
        )
