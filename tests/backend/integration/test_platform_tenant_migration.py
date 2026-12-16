"""P2-48 at both real clean and legacy-upgrade heads from the isolated session fixture."""

from uuid import UUID

import pytest
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext
from fincopilot_api.migrate import migrate, migration_head
from fincopilot_api.migrations.versions import p248_0060_platform_tenants as lifecycle
from fincopilot_api.settings import load_migration_settings
from sqlalchemy import text
from test_platform_tenants import call, draft, invitation
from test_platform_tenants import management_db as management_db
from test_platform_tenants import portal as portal
from test_platform_tenants import registry as registry
from test_platform_tenants import tenant_db as tenant_db

pytestmark = pytest.mark.integration


def snapshot(engine, tenant_id):
    with engine.connect() as db:
        assert db.scalar(text("SELECT version_num FROM app.alembic_version")) == migration_head()
        acl = db.execute(
            text("""
                SELECT p.prosecdef,pg_get_userbyid(p.proowner),
                       has_function_privilege('fincopilot_app',p.oid,'EXECUTE'),
                       EXISTS(SELECT FROM pg_roles r
                              WHERE r.rolname IN('fincopilot_worker','fincopilot_analytics')
                                AND has_function_privilege(r.oid,p.oid,'EXECUTE')),
                       EXISTS(SELECT FROM aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) a
                              WHERE a.grantee NOT IN(p.proowner,'fincopilot_app'::regrole::oid)
                                AND a.privilege_type='EXECUTE')
                FROM pg_proc p WHERE p.oid='app.platform_tenants(jsonb)'::regprocedure
            """)
        ).one()
        assert tuple(acl) == (True, "fincopilot_migrator", True, False, False)
        records = db.execute(
            text("""
                SELECT t.id,t.status,t.version,c.actor_id,c.request_id,c.action,c.result_revision,
                       c.grant_id,c.grant_revision,b.id,b.recipient_id,b.state,b.expires_at
                FROM app.tenants t JOIN app.platform_tenant_commands c ON t.id=c.tenant_id
                JOIN app.platform_admin_bootstraps b ON b.tenant_id=t.id
                WHERE t.id=:tenant ORDER BY c.result_revision
            """),
            {"tenant": tenant_id},
        ).all()
        assert [row.action for row in records] == ["create", "issue"]
        assert all(row.status == "closed" and row.state == "pending" for row in records)
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.tenant_memberships WHERE tenant_id=:tenant"),
                {"tenant": tenant_id},
            )
            == 0
        )
        return records


async def test_lifecycle_forward_only_head_preserves_pending_bootstrap_and_audit(registry):
    # conftest.migration_engine starts with zero app tables. Its current profile
    # upgrades nonempty legacy records and checks them before yielding the engine.
    db = registry
    row = await draft(db)
    request = invitation(db, row)
    issued = await call(db, "issue", db.issuer, **request)
    tenant_id = UUID(row["tenant_id"])
    before = snapshot(db.migration_engine, tenant_id)
    # Exercise this migration's own refusal without walking down later revisions.
    # This transaction is always rolled back, including on an unexpected return.
    with db.migration_engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Operations.context(MigrationContext.configure(connection)):
                with pytest.raises(RuntimeError, match="Preserve administrative history"):
                    lifecycle.downgrade()
        finally:
            transaction.rollback()
    assert snapshot(db.migration_engine, tenant_id) == before
    migrate(load_migration_settings())
    assert snapshot(db.migration_engine, tenant_id) == before
    assert await call(db, "issue", db.issuer, **request) == issued
    inbox = await call(db, "inbox", actor=db.invitee)
    assert [item["invitation_id"] for item in inbox["items"]] == [issued["bootstrap_id"]]
