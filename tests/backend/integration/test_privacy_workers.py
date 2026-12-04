"""Consent must remain independent of durable synthetic worker authorization."""
import asyncio
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import privacy
from fincopilot_api.worker.app import FAILED, publish
from fincopilot_api.worker.store import TerminalFailure, database, execute
from sqlalchemy import text
from test_finance import ledger as ledger
from test_privacy import POLICY
from test_workers import service as service
from test_workers import until

pytestmark = pytest.mark.integration


def bound_consent(migration_engine, envelope):
    with migration_engine.connect() as db:
        row = db.execute(text(
            "SELECT consent_id,consent_revision,source_workspace_id,owner_user_id "
            "FROM worker.scopes WHERE tenant_id=:tenant AND id=:id"),
            {"tenant": envelope.tenant_id, "id": envelope.scope_ref}).one()
    assert row.consent_id is not None and row.consent_revision >= 1
    return row


async def test_revoked_consent_denies_real_broker_delivery_and_regrant_does_not_resurrect_scope(
    service, ledger, migration_engine,
):
    _, actor, *_ = ledger
    config, envelope, app, start, _, count, queue_count = service
    binding = bound_consent(migration_engine, envelope)
    factory = ledger[0]
    async with tenant_transaction(factory, actor) as context:
        await privacy.revoke(context, binding.consent_id)
    publish(app, envelope)
    start()
    await asyncio.to_thread(until, lambda: queue_count(FAILED) == 1)
    assert count() == count("executions") == 0
    async with tenant_transaction(factory, actor) as context:
        replacement = await privacy.grant(context, binding.source_workspace_id, "synthetic_demo", POLICY)
    assert replacement.id != binding.consent_id
    with pytest.raises(TerminalFailure):
        await asyncio.to_thread(execute, config, envelope.model_copy(update={"operation_id": uuid4()}))
    assert count() == count("executions") == 0


async def test_inflight_worker_commits_before_successful_consent_revocation(service, ledger, migration_engine):
    factory, actor, *_ = ledger
    config, envelope, _, _, _, count, _ = service
    binding = bound_consent(migration_engine, envelope)
    engine = database(config)

    async def revoke():
        async with tenant_transaction(factory, actor) as context:
            await privacy.revoke(context, binding.consent_id)

    try:
        with engine.begin() as worker:
            assert worker.execute(text(
                "SELECT worker.run_demo(:principal,:tenant,:scope,:operation,:version,:correlation)"),
                {"principal": config.principal_id, "tenant": envelope.tenant_id,
                    "scope": envelope.scope_ref, "operation": envelope.operation_id,
                    "version": envelope.scope_version, "correlation": envelope.correlation_id}).scalar_one() == "completed"
            revoking = asyncio.create_task(revoke())
            await asyncio.sleep(0.1)
            assert not revoking.done()
            # The worker transaction commits at the context boundary before
            # the blocked revocation may report success to its caller.
        await asyncio.wait_for(revoking, 5)
        assert count() == count("executions") == 1
        with pytest.raises(TerminalFailure):
            await asyncio.to_thread(execute, config, envelope.model_copy(update={"operation_id": uuid4()}))
        assert count() == count("executions") == 1
    finally:
        engine.dispose()


async def test_missing_or_wrong_purpose_consent_binding_fails_closed(service, ledger, migration_engine):
    factory, actor, *_ = ledger
    config, envelope, _, _, _, count, _ = service
    binding = bound_consent(migration_engine, envelope)
    # A financial-data permission must not authorize even the synthetic worker
    # marker purpose. Binding attempts happen only through the test operator;
    # the runtime has no general worker.scopes UPDATE grant.
    async with tenant_transaction(factory, actor) as context:
        other = await privacy.grant(context, binding.source_workspace_id, "financial_data", POLICY)
    for consent_id, revision in ((None, None), (other.id, other.revision)):
        wrong_scope = uuid4()
        with migration_engine.begin() as db:
            db.execute(text("INSERT INTO worker.scopes(id,tenant_id,principal_id,source_workspace_id,owner_user_id,"
                "purpose,expires_at,consent_id,consent_revision) VALUES(:id,:tenant,:principal,:workspace,:actor,"
                "'synthetic_demo',clock_timestamp()+interval '1 hour',:consent,:revision)"),
                {"consent": consent_id, "revision": revision, "tenant": envelope.tenant_id, "id": wrong_scope,
                    "principal": config.principal_id, "workspace": binding.source_workspace_id, "actor": actor.id})
        try:
            with pytest.raises(TerminalFailure):
                await asyncio.to_thread(execute, config, envelope.model_copy(update={
                    "scope_ref": wrong_scope, "operation_id": uuid4()}))
            assert count() == count("executions") == 0
            with migration_engine.connect() as db:
                assert db.execute(text("SELECT count(*) FROM worker.effects WHERE tenant_id=:tenant AND scope_ref=:scope"),
                    {"tenant": envelope.tenant_id, "scope": wrong_scope}).scalar_one() == 0
        finally:
            with migration_engine.begin() as db:
                db.execute(text("DELETE FROM worker.scopes WHERE tenant_id=:tenant AND id=:id"),
                    {"tenant": envelope.tenant_id, "id": wrong_scope})
