"""Verified legacy mapping and tenant-consistent workspace isolation."""
from uuid import UUID

from alembic import op
from sqlalchemy import text

revision = "p0cr_0006"
down_revision = "p0cr_0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    db = op.get_bind()
    db.execute(text("LOCK TABLE app.workspaces,app.memberships,app.business_entities,app.tenant_memberships,app.connections,app.accounts,app.transactions,app.transaction_versions,app.allocation_sets,app.transaction_allocations,app.classifications,app.balance_snapshots IN ACCESS EXCLUSIVE MODE"))
    rows = db.execute(text("SELECT id,owner_user_id FROM app.workspaces")).all()
    config = op.get_context().config
    assert config is not None
    supplied = config.attributes.get("workspace_tenant_mapping", [])
    if not isinstance(supplied, list):
        raise RuntimeError("Reviewed workspace mapping required")
    mapping = {}
    for entry in supplied:
        if not isinstance(entry, dict) or set(entry) != {"workspace_id", "tenant_id", "owner_user_id"}:
            raise RuntimeError("Invalid workspace mapping")
        try:
            workspace, tenant, owner = (UUID(str(entry[key])) for key in ("workspace_id", "tenant_id", "owner_user_id"))
        except (TypeError, ValueError):
            raise RuntimeError("Invalid workspace mapping") from None
        if workspace in mapping:
            raise RuntimeError("Duplicate workspace mapping")
        mapping[workspace] = (tenant, owner)
    if set(mapping) != {row.id for row in rows} or any(mapping[row.id][1] != row.owner_user_id for row in rows):
        raise RuntimeError("Complete verified workspace mapping required; no data changed")
    for row in rows:
        tenant, owner = mapping[row.id]
        valid = db.execute(text(
            "SELECT EXISTS(SELECT 1 FROM app.tenants WHERE id=:tenant) AND "
            "NOT EXISTS(SELECT 1 FROM app.memberships m WHERE m.workspace_id=:workspace AND "
            "NOT EXISTS(SELECT 1 FROM app.tenant_memberships tm WHERE tm.tenant_id=:tenant AND tm.user_id=m.user_id))"
        ), {"tenant": tenant, "workspace": row.id}).scalar_one()
        if not valid:
            raise RuntimeError("Verified tenant membership evidence required; no data changed")
    # An existing financial relationship cannot be split across tenants even while
    # financial routes/writers are unavailable pending07.
    for query in (
        "SELECT a.source_workspace_id,c.workspace_id FROM app.accounts a JOIN app.connections c ON c.id=a.connection_id",
        "SELECT a.source_workspace_id,a.workspace_id FROM app.transaction_allocations a",
    ):
        if any(mapping[source][0] != mapping[target][0] for source, target in db.execute(text(query))):
            raise RuntimeError("Legacy financial links conflict with reviewed tenant mapping")
    for table in ("workspaces", "memberships", "business_entities"):
        op.execute(f"ALTER TABLE app.{table} ADD COLUMN tenant_id uuid")
    for workspace, (tenant, _) in mapping.items():
        for table in ("workspaces", "memberships", "business_entities"):
            column = "id" if table == "workspaces" else "workspace_id"
            db.execute(text(f"UPDATE app.{table} SET tenant_id=:tenant WHERE {column}=:workspace"),
                       {"tenant": tenant, "workspace": workspace})
    op.execute("""
    ALTER TABLE app.workspaces ALTER COLUMN tenant_id SET NOT NULL;
    ALTER TABLE app.memberships ALTER COLUMN tenant_id SET NOT NULL;
    ALTER TABLE app.business_entities ALTER COLUMN tenant_id SET NOT NULL;
    ALTER TABLE app.workspaces ADD CONSTRAINT workspace_tenant_root FOREIGN KEY(tenant_id) REFERENCES app.tenants(id) ON DELETE RESTRICT;
    ALTER TABLE app.workspaces ADD CONSTRAINT workspace_tenant_id UNIQUE(tenant_id,id);
    ALTER TABLE app.workspaces ADD CONSTRAINT workspace_tenant_type UNIQUE(tenant_id,id,type);
    ALTER TABLE app.memberships ADD CONSTRAINT membership_tenant_workspace FOREIGN KEY(tenant_id,workspace_id) REFERENCES app.workspaces(tenant_id,id) ON DELETE RESTRICT;
    ALTER TABLE app.memberships ADD CONSTRAINT membership_tenant_user FOREIGN KEY(tenant_id,user_id) REFERENCES app.tenant_memberships(tenant_id,user_id) ON DELETE RESTRICT;
    ALTER TABLE app.memberships ADD CONSTRAINT membership_tenant_owner UNIQUE(tenant_id,workspace_id,user_id,role);
    ALTER TABLE app.workspaces ADD CONSTRAINT workspace_tenant_owner FOREIGN KEY(tenant_id,id,owner_user_id,owner_role) REFERENCES app.memberships(tenant_id,workspace_id,user_id,role) DEFERRABLE INITIALLY DEFERRED;
    ALTER TABLE app.business_entities ADD CONSTRAINT entity_tenant_workspace FOREIGN KEY(tenant_id,workspace_id,workspace_type) REFERENCES app.workspaces(tenant_id,id,type) ON DELETE RESTRICT;
    CREATE INDEX workspace_tenant_owner_order ON app.workspaces(tenant_id,owner_user_id,created_at,id);
    CREATE INDEX membership_tenant_actor ON app.memberships(tenant_id,user_id,role,workspace_id);
    CREATE FUNCTION app.workspace_root_immutable() RETURNS trigger LANGUAGE plpgsql
      SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
      IF NEW.tenant_id IS DISTINCT FROM OLD.tenant_id THEN
        RAISE EXCEPTION 'Workspace tenant is immutable' USING ERRCODE='23514';
      END IF; RETURN NEW; END $$;
    REVOKE ALL ON FUNCTION app.workspace_root_immutable() FROM PUBLIC,fincopilot_app;
    """)
    for table in ("workspaces", "memberships", "business_entities"):
        op.execute(f"CREATE TRIGGER immutable_tenant BEFORE UPDATE ON app.{table} FOR EACH ROW EXECUTE FUNCTION app.workspace_root_immutable()")
        for policy in ("owner_read", "owner_insert", "owner_update"):
            op.execute(f"DROP POLICY IF EXISTS {policy} ON app.{table}")
    selected = "tenant_id=app.current_tenant_id() AND app.tenant_is_member(tenant_id)"
    owner_predicate = selected + " AND owner_user_id=app.authenticated_user_id()"
    member = selected + " AND user_id=app.authenticated_user_id() AND role='Owner' AND EXISTS(SELECT 1 FROM app.workspaces w WHERE (w.tenant_id,w.id)=(memberships.tenant_id,memberships.workspace_id) AND w.owner_user_id=app.authenticated_user_id())"
    business = selected + " AND EXISTS(SELECT 1 FROM app.workspaces w WHERE (w.tenant_id,w.id)=(business_entities.tenant_id,business_entities.workspace_id) AND w.owner_user_id=app.authenticated_user_id() AND w.type='business')"
    for table, predicate in (("workspaces", owner_predicate), ("memberships", member), ("business_entities", business)):
        op.execute(f"CREATE POLICY tenant_owner_read ON app.{table} FOR SELECT TO fincopilot_app USING({predicate})")
        op.execute(f"CREATE POLICY tenant_owner_insert ON app.{table} FOR INSERT TO fincopilot_app WITH CHECK({predicate})")
        if table != "memberships":
            op.execute(f"CREATE POLICY tenant_owner_update ON app.{table} FOR UPDATE TO fincopilot_app USING({predicate}) WITH CHECK({predicate})")
        op.execute(f"GRANT INSERT(tenant_id) ON app.{table} TO fincopilot_app")
    for name, args in (("finance_connection", "uuid,text"), ("finance_account", "uuid,uuid,jsonb"),
                       ("finance_import", "uuid,uuid,text,integer,jsonb"), ("finance_finalize", "uuid,uuid,integer,integer,jsonb"),
                       ("finance_classify", "uuid,uuid,jsonb"), ("finance_balance", "uuid,uuid,text,jsonb")):
        op.execute(f"REVOKE EXECUTE ON FUNCTION app.{name}({args}) FROM fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Tenant roots/history require reviewed forward repair or protected restore")
