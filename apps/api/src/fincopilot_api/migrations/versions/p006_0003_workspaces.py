"""Workspace ownership, atomic membership and runtime RLS."""
from alembic import op

revision = "p006_0003"
down_revision = "p005_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TYPE app.workspace_type AS ENUM ('personal','household','business');
    CREATE TYPE app.workspace_role AS ENUM ('Owner','Admin','Member','Accountant','Viewer');
    CREATE TABLE app.workspaces (
        id uuid PRIMARY KEY,
        owner_user_id uuid NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
        owner_role app.workspace_role NOT NULL DEFAULT 'Owner' CHECK (owner_role='Owner'),
        type app.workspace_type NOT NULL,
        name varchar(100) NOT NULL CHECK (length(btrim(name)) BETWEEN 1 AND 100),
        version integer NOT NULL DEFAULT 1 CHECK (version > 0),
        created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(id,type)
    );
    CREATE INDEX workspaces_owner_order ON app.workspaces(owner_user_id,created_at,id);
    CREATE TABLE app.memberships (
        id uuid PRIMARY KEY,
        workspace_id uuid NOT NULL REFERENCES app.workspaces(id) ON DELETE RESTRICT,
        user_id uuid NOT NULL REFERENCES app.users(id) ON DELETE RESTRICT,
        role app.workspace_role NOT NULL,
        created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(workspace_id,user_id),
        UNIQUE(workspace_id,user_id,role)
    );
    CREATE UNIQUE INDEX one_workspace_owner ON app.memberships(workspace_id) WHERE role='Owner';
    CREATE INDEX memberships_user_role ON app.memberships(user_id,role,workspace_id);
    ALTER TABLE app.workspaces ADD CONSTRAINT workspace_requires_owner
      FOREIGN KEY(id,owner_user_id,owner_role)
      REFERENCES app.memberships(workspace_id,user_id,role) DEFERRABLE INITIALLY DEFERRED;
    CREATE TABLE app.business_entities (
        id uuid PRIMARY KEY,
        workspace_id uuid NOT NULL UNIQUE,
        workspace_type app.workspace_type NOT NULL DEFAULT 'business' CHECK (workspace_type='business'),
        legal_name varchar(100) CHECK (legal_name IS NULL OR length(btrim(legal_name)) BETWEEN 1 AND 100),
        entity_type varchar(32) NOT NULL DEFAULT 'unknown'
          CHECK (entity_type IN ('unknown','sole_proprietorship','llc','corporation','partnership','other')),
        verification_status varchar(16) NOT NULL DEFAULT 'unverified' CHECK (verification_status='unverified'),
        FOREIGN KEY(workspace_id,workspace_type) REFERENCES app.workspaces(id,type) ON DELETE RESTRICT
    );
    CREATE FUNCTION app.authenticated_user_id() RETURNS uuid LANGUAGE sql STABLE
      SECURITY INVOKER SET search_path=pg_catalog
      AS $$ SELECT nullif(current_setting('fincopilot.user_id',true),'')::uuid $$;
    REVOKE ALL ON FUNCTION app.authenticated_user_id() FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION app.authenticated_user_id() TO fincopilot_app,fincopilot_migrator;
    """
    )
    for table in ("workspaces", "memberships", "business_entities"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING (true) WITH CHECK (true)")
        op.execute(f"REVOKE ALL ON app.{table} FROM fincopilot_app")
        op.execute(f"GRANT SELECT ON app.{table} TO fincopilot_app")
    owner = "owner_user_id=app.authenticated_user_id()"
    member = "user_id=app.authenticated_user_id() AND role='Owner' AND EXISTS (SELECT 1 FROM app.workspaces w WHERE w.id=workspace_id AND w.owner_user_id=app.authenticated_user_id())"
    business = "EXISTS (SELECT 1 FROM app.workspaces w WHERE w.id=workspace_id AND w.owner_user_id=app.authenticated_user_id() AND w.type='business')"
    for table, predicate in [("workspaces", owner), ("memberships", member), ("business_entities", business)]:
        op.execute(f"CREATE POLICY owner_read ON app.{table} FOR SELECT TO fincopilot_app USING ({predicate})")
        op.execute(f"CREATE POLICY owner_insert ON app.{table} FOR INSERT TO fincopilot_app WITH CHECK ({predicate})")
        if table != "memberships":
            op.execute(f"CREATE POLICY owner_update ON app.{table} FOR UPDATE TO fincopilot_app USING ({predicate}) WITH CHECK ({predicate})")
    op.execute("GRANT INSERT(id,owner_user_id,type,name) ON app.workspaces TO fincopilot_app")
    op.execute("GRANT UPDATE(name,version,updated_at) ON app.workspaces TO fincopilot_app")
    op.execute("GRANT INSERT(id,workspace_id,user_id,role) ON app.memberships TO fincopilot_app")
    op.execute("GRANT INSERT(id,workspace_id,legal_name,entity_type) ON app.business_entities TO fincopilot_app")
    op.execute("GRANT UPDATE(legal_name,entity_type) ON app.business_entities TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Workspace ownership removal requires a reviewed recovery plan.")
