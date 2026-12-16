"""P2-35 real PostgreSQL authority, restore and revocation boundaries."""

import json

import pytest
from fincopilot_api.database import session_scope
from fincopilot_api.operations import operations_context
from fincopilot_api.platform_management import ManagementDenied
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_races import run_fenced_read
from test_platform_management import bind, enroll, query
from test_platform_management import management_db as management_db
from test_platform_management import portal as portal
from test_platform_management import tenant_db as tenant_db

pytestmark = pytest.mark.integration


@pytest.fixture
async def ops_db(management_db):
    db = management_db
    db.actor = db.users[2]
    db.target = db.tenants[0]
    try:
        yield db
    finally:
        with db.migration_engine.begin() as owner:
            owner.execute(
                text("DELETE FROM app.operations_grants WHERE user_id=:actor"),
                {"actor": db.actor.id},
            )


def authorize(db, capability="statistics_read", expected=0):
    payload = {
        "user_id": str(db.actor.id),
        **query(capability, tenant=db.target if capability == "statistics_read" else None),
        "expected_revision": expected,
    }
    with db.migration_engine.begin() as owner:
        return owner.scalar(
            text("SELECT app.operations_enroll(CAST(:p AS jsonb))"), {"p": json.dumps(payload)}
        )


async def read(db, target):
    async with session_scope(db.factory) as session, session.begin():
        async with operations_context(session, db.actor, "statistics_read", target) as proof:
            return proof


async def test_no_runtime_acl_or_scope_confusion(ops_db):
    db = ops_db
    enroll(db, db.actor)
    with pytest.raises(ManagementDenied):
        await read(db, db.target)
    async with session_scope(db.factory) as session, session.begin():
        await bind(session, db.actor)
        assert await session.scalar(
            text("""SELECT relrowsecurity AND relforcerowsecurity
          AND NOT has_table_privilege(current_user,oid,'SELECT,INSERT,UPDATE,DELETE')
          AND NOT has_function_privilege(current_user,'app.operations_enroll(jsonb)','EXECUTE')
          AND NOT has_function_privilege(current_user,'app.operations_revoke(jsonb)','EXECUTE')
          AND NOT has_function_privilege(current_user,'app.platform_management_restore_quarantine()','EXECUTE')
          FROM pg_class WHERE oid='app.operations_grants'::regclass""")
        )
    receipt = authorize(db)
    assert str((await read(db, db.target)).grant_id) == receipt["grant_id"]
    with pytest.raises(ManagementDenied):
        await read(db, db.tenants[1])
    for invalid in [
        query("statistics_read"),
        query("registry_read", tenant=db.target),
        {**query("statistics_read", tenant=db.target), "environment": "review"},
    ]:
        with pytest.raises(DBAPIError) as error:
            async with session_scope(db.factory) as session, session.begin():
                await bind(session, db.actor)
                await session.scalar(
                    text("SELECT app.operations_context(CAST(:p AS jsonb))"),
                    {"p": json.dumps(invalid)},
                )
        assert error.value.orig.sqlstate == "23514"


async def test_restore_quarantine_and_tenant_lifecycle_invalidate_authority(ops_db):
    db = ops_db
    authorize(db)
    with db.migration_engine.begin() as owner:
        owner.execute(text("SELECT app.platform_management_restore_quarantine()"))
    with pytest.raises(ManagementDenied):
        await read(db, db.target)
    with pytest.raises(DBAPIError) as error:
        authorize(db, expected=1)
    assert error.value.orig.sqlstate == "40001"
    assert authorize(db, expected=2)["revision"] == 3
    with db.migration_engine.begin() as owner:
        for state in ("suspended", "active"):
            owner.execute(
                text("UPDATE app.tenants SET status=:state WHERE id=:target"),
                {"state": state, "target": db.target},
            )
    with pytest.raises(ManagementDenied):
        await read(db, db.target)


async def test_operations_grant_serializes_inflight_read_with_revocation(ops_db):
    db = ops_db
    receipt = authorize(db)

    async def reader(captured, entered, release):
        async with session_scope(db.factory) as session, session.begin():
            captured["reader_pid"] = await session.scalar(text("SELECT pg_backend_pid()"))
            async with operations_context(session, db.actor, "statistics_read", db.target) as proof:
                assert str(proof.grant_id) == receipt["grant_id"]
                entered.set()
                await release.wait()

    async def revoker(captured, attempting):
        async with db.operator() as session, session.begin():
            captured["waiting_pid"] = await session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            captured["revoked"] = await session.scalar(
                text("SELECT app.operations_revoke(CAST(:p AS jsonb))"),
                {"p": json.dumps({"grant_id": receipt["grant_id"], "expected_revision": 1})},
            )

    result = await run_fenced_read(reader, revoker, db.migration_engine)
    assert result["revoked"]["status"] == "revoked"
    with pytest.raises(ManagementDenied):
        await read(db, db.target)


async def test_wrong_instance_and_identity_cannot_be_used_or_rebound(ops_db):
    db = ops_db
    with db.migration_engine.begin() as owner:
        owner.execute(
            text("""
          INSERT INTO app.operations_grants(user_id,oidc_issuer,oidc_subject,environment,instance_id,
            capability,scope_kind,tenant_id,revision,status)
          SELECT u.id,u.oidc_issuer,u.oidc_subject,'development',
            CASE WHEN left(g.instance_id,1)='a' THEN repeat('b',32) ELSE repeat('a',32) END,
            'statistics_read','tenant',:target,1,'active'
          FROM app.users u CROSS JOIN infra.environment_guard g WHERE u.id=:actor AND g.singleton
        """),
            {"target": db.target, "actor": db.actor.id},
        )
    with pytest.raises(ManagementDenied):
        await read(db, db.target)
    receipt = authorize(db)
    with pytest.raises(DBAPIError) as attempt:
        with db.migration_engine.begin() as owner:
            owner.execute(
                text(
                    "UPDATE app.operations_grants SET oidc_subject='changed',revision=revision+1 WHERE id=CAST(:id AS uuid)"
                ),
                {"id": receipt["grant_id"]},
            )
    assert attempt.value.orig.sqlstate == "23514"
    for operation in ("app.operations_enroll", "app.operations_revoke"):
        with pytest.raises(DBAPIError) as failure:
            async with session_scope(db.factory) as session, session.begin():
                await bind(session, db.actor)
                await session.execute(text(f"SELECT {operation}('{{}}'::jsonb)"))
        assert failure.value.orig.sqlstate == "42501"
