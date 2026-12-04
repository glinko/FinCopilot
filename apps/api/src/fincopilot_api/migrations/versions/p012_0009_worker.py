"""Synthetic service execution; no end-user or financial privileges."""
from alembic import op

revision = "p012_0009"
down_revision = "review_0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE SCHEMA worker AUTHORIZATION fincopilot_migrator;
    REVOKE ALL ON SCHEMA worker FROM PUBLIC,fincopilot_app;
    CREATE TABLE worker.principals (
      id uuid PRIMARY KEY, tenant_id uuid NOT NULL REFERENCES app.tenants(id),
      db_role name NOT NULL CHECK(db_role='fincopilot_worker'),
      status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','revoked')),
      UNIQUE(tenant_id,id)
    );
    CREATE TABLE worker.scopes (
      id uuid PRIMARY KEY, tenant_id uuid NOT NULL,
      principal_id uuid NOT NULL, source_workspace_id uuid NOT NULL, owner_user_id uuid NOT NULL,
      purpose text NOT NULL CHECK(purpose='synthetic_demo'),
      version integer NOT NULL DEFAULT 1 CHECK(version>0),
      status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','revoked')),
      expires_at timestamptz NOT NULL,
      UNIQUE(tenant_id,id),
      FOREIGN KEY(tenant_id,principal_id) REFERENCES worker.principals(tenant_id,id),
      FOREIGN KEY(tenant_id,source_workspace_id) REFERENCES app.workspaces(tenant_id,id)
    );
    CREATE TABLE worker.executions (
      tenant_id uuid NOT NULL, scope_ref uuid NOT NULL, operation_id uuid NOT NULL,
      scope_version integer NOT NULL, correlation_id uuid NOT NULL,
      state text NOT NULL CHECK(state IN ('running','completed','failed')),
      error_code text CHECK(error_code IN ('terminal','retry_exhausted')),
      completed_at timestamptz,
      PRIMARY KEY(tenant_id,scope_ref,operation_id),
      FOREIGN KEY(tenant_id,scope_ref) REFERENCES worker.scopes(tenant_id,id)
    );
    CREATE TABLE worker.effects (
      tenant_id uuid NOT NULL, scope_ref uuid NOT NULL, operation_id uuid NOT NULL,
      value text NOT NULL CHECK(value='synthetic-demo-completed'),
      PRIMARY KEY(tenant_id,scope_ref,operation_id),
      FOREIGN KEY(tenant_id,scope_ref,operation_id)
        REFERENCES worker.executions(tenant_id,scope_ref,operation_id)
    );
    REVOKE ALL ON ALL TABLES IN SCHEMA worker FROM PUBLIC,fincopilot_app;
    CREATE FUNCTION worker.immutable_scope() RETURNS trigger LANGUAGE plpgsql
      SET search_path=pg_catalog AS $$ BEGIN
      IF ROW(NEW.id,NEW.tenant_id,NEW.principal_id,NEW.source_workspace_id,NEW.owner_user_id,NEW.purpose)
        IS DISTINCT FROM ROW(OLD.id,OLD.tenant_id,OLD.principal_id,OLD.source_workspace_id,OLD.owner_user_id,OLD.purpose)
        OR NEW.version<OLD.version THEN
        RAISE EXCEPTION 'Immutable service scope' USING ERRCODE='23514'; END IF;
      IF ROW(NEW.status,NEW.expires_at) IS DISTINCT FROM ROW(OLD.status,OLD.expires_at)
        AND NEW.version<=OLD.version THEN
        RAISE EXCEPTION 'Scope generation must advance' USING ERRCODE='23514'; END IF;
      RETURN NEW; END $$;
    REVOKE ALL ON FUNCTION worker.immutable_scope() FROM PUBLIC,fincopilot_app;
    CREATE TRIGGER immutable_scope BEFORE UPDATE ON worker.scopes
      FOR EACH ROW EXECUTE FUNCTION worker.immutable_scope();
    """)
    for table in ("principals", "scopes", "executions", "effects"):
        op.execute(f"ALTER TABLE worker.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE worker.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY maintenance ON worker.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)")
    op.execute("""
    CREATE FUNCTION worker.require_scope(p_principal uuid,p_tenant uuid,p_scope uuid,p_version integer)
      RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    BEGIN
      IF session_user<>'fincopilot_worker' OR NOT EXISTS(
        SELECT 1 FROM pg_roles WHERE rolname=session_user AND NOT rolsuper
          AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication AND NOT rolbypassrls)
        THEN RAISE EXCEPTION 'Worker scope denied' USING ERRCODE='42501'; END IF;
      PERFORM 1 FROM worker.principals p JOIN worker.scopes s
        ON (s.tenant_id,s.principal_id)=(p.tenant_id,p.id)
        JOIN app.tenants t ON t.id=s.tenant_id
        JOIN app.workspaces w ON (w.tenant_id,w.id)=(s.tenant_id,s.source_workspace_id)
        JOIN app.tenant_memberships m ON (m.tenant_id,m.user_id)=(w.tenant_id,w.owner_user_id)
        JOIN app.memberships wm ON (wm.tenant_id,wm.workspace_id,wm.user_id)=(w.tenant_id,w.id,w.owner_user_id)
        WHERE p.id=p_principal AND p.tenant_id=p_tenant AND p.db_role=session_user
          AND p.status='active' AND s.id=p_scope AND s.version=p_version
          AND s.status='active' AND s.purpose='synthetic_demo' AND s.expires_at>clock_timestamp()
          AND t.status='active' AND m.status='active' AND wm.role='Owner'
          AND w.owner_user_id=s.owner_user_id
        FOR SHARE OF p,s,t,w,m,wm;
      IF NOT FOUND THEN RAISE EXCEPTION 'Worker scope denied' USING ERRCODE='42501'; END IF;
    END $$;
    CREATE FUNCTION worker.run_demo(p_principal uuid,p_tenant uuid,p_scope uuid,
      p_operation uuid,p_version integer,p_correlation uuid) RETURNS text
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE existing worker.executions;
    BEGIN
      PERFORM worker.require_scope(p_principal,p_tenant,p_scope,p_version);
      IF p_operation IS NULL OR p_correlation IS NULL THEN
        RAISE EXCEPTION 'Invalid worker identity' USING ERRCODE='23514'; END IF;
      INSERT INTO worker.executions(tenant_id,scope_ref,operation_id,scope_version,correlation_id,state)
        VALUES(p_tenant,p_scope,p_operation,p_version,p_correlation,'running')
        ON CONFLICT DO NOTHING;
      SELECT * INTO STRICT existing FROM worker.executions
        WHERE tenant_id=p_tenant AND scope_ref=p_scope AND operation_id=p_operation FOR UPDATE;
      IF existing.scope_version<>p_version OR existing.state='failed' THEN
        RAISE EXCEPTION 'Worker operation conflict' USING ERRCODE='23514'; END IF;
      IF existing.state='completed' THEN RETURN 'duplicate'; END IF;
      INSERT INTO worker.effects VALUES(p_tenant,p_scope,p_operation,'synthetic-demo-completed');
      -- Authorization locks stay held through the effect AND completion commit.
      PERFORM worker.require_scope(p_principal,p_tenant,p_scope,p_version);
      UPDATE worker.executions SET state='completed',completed_at=clock_timestamp()
        WHERE tenant_id=p_tenant AND scope_ref=p_scope AND operation_id=p_operation;
      RETURN 'completed';
    END $$;
    CREATE FUNCTION worker.record_failure(p_principal uuid,p_tenant uuid,p_scope uuid,
      p_operation uuid,p_version integer,p_correlation uuid,p_code text) RETURNS void
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
      PERFORM worker.require_scope(p_principal,p_tenant,p_scope,p_version);
      IF p_code NOT IN ('terminal','retry_exhausted') THEN
        RAISE EXCEPTION 'Invalid worker failure' USING ERRCODE='23514'; END IF;
      INSERT INTO worker.executions(tenant_id,scope_ref,operation_id,scope_version,correlation_id,state,error_code,completed_at)
        VALUES(p_tenant,p_scope,p_operation,p_version,p_correlation,'failed',p_code,clock_timestamp())
        ON CONFLICT DO NOTHING;
    END $$;
    REVOKE ALL ON ALL FUNCTIONS IN SCHEMA worker FROM PUBLIC,fincopilot_app;
    DO $$ BEGIN
      IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN
        GRANT USAGE ON SCHEMA worker TO fincopilot_worker;
        GRANT EXECUTE ON FUNCTION worker.run_demo(uuid,uuid,uuid,uuid,integer,uuid) TO fincopilot_worker;
        GRANT EXECUTE ON FUNCTION worker.record_failure(uuid,uuid,uuid,uuid,integer,uuid,text) TO fincopilot_worker;
      END IF;
    END $$;
    """)


def downgrade() -> None:
    raise RuntimeError("Worker execution history requires reviewed forward repair")
