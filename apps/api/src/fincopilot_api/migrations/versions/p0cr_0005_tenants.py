"""CR-0001 additive tenant foundation; no legacy financial backfill/cutover."""
from alembic import op

revision = "p0cr_0005"
down_revision = "p007_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE app.tenants (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      slug varchar(63) NOT NULL UNIQUE CHECK(slug ~ '^[a-z][a-z0-9-]{0,62}$'),
      display_name varchar(100) NOT NULL CHECK(length(btrim(display_name))>0 AND display_name !~ '[<>[:cntrl:]]'),
      status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','suspended','closed')),
      version integer NOT NULL DEFAULT 1 CHECK(version>0),
      created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
      updated_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE app.tenant_memberships (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id uuid NOT NULL REFERENCES app.tenants(id), user_id uuid NOT NULL REFERENCES app.users(id),
      role text NOT NULL CHECK(role IN ('tenant_user','tenant_admin')),
      status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','revoked')),
      version integer NOT NULL DEFAULT 1 CHECK(version>0),
      created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
      updated_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
      UNIQUE(tenant_id,user_id)
    );
    CREATE INDEX tenant_membership_user ON app.tenant_memberships(user_id,tenant_id);
    CREATE TABLE app.tenant_settings (
      tenant_id uuid PRIMARY KEY REFERENCES app.tenants(id),
      display_name varchar(100) NOT NULL CHECK(length(btrim(display_name))>0 AND display_name !~ '[<>[:cntrl:]]'),
      logo_asset text CHECK(logo_asset='orbit'),
      accent_color varchar(7) NOT NULL DEFAULT '#245cbd' CHECK(accent_color ~ '^#[0-9a-fA-F]{6}$'),
      canvas_color varchar(7) NOT NULL DEFAULT '#f6f8fb' CHECK(canvas_color ~ '^#[0-9a-fA-F]{6}$'),
      text_color varchar(7) NOT NULL DEFAULT '#16283f' CHECK(text_color ~ '^#[0-9a-fA-F]{6}$'),
      features jsonb NOT NULL DEFAULT '{}'::jsonb CHECK(
        jsonb_typeof(features)='object' AND features-'workspace_management'='{}'::jsonb
        AND (NOT (features ? 'workspace_management') OR jsonb_typeof(features->'workspace_management')='boolean')),
      version integer NOT NULL DEFAULT 1 CHECK(version>0),
      created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
      updated_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE FUNCTION app.tenant_actor_id() RETURNS uuid LANGUAGE sql STABLE
      SECURITY INVOKER SET search_path=pg_catalog AS $$
      SELECT CASE WHEN current_setting('fincopilot.user_id',true) ~*
        '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        THEN current_setting('fincopilot.user_id',true)::uuid ELSE NULL END
    $$;
    CREATE FUNCTION app.current_tenant_id() RETURNS uuid LANGUAGE sql STABLE
      SECURITY INVOKER SET search_path=pg_catalog AS $$
      SELECT CASE WHEN current_setting('fincopilot.tenant_id',true) ~*
        '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        THEN current_setting('fincopilot.tenant_id',true)::uuid ELSE NULL END
    $$;
    CREATE FUNCTION app.tenant_is_member(p_tenant uuid) RETURNS boolean LANGUAGE sql STABLE
      SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
      SELECT EXISTS(SELECT 1 FROM app.tenants t JOIN app.tenant_memberships m ON m.tenant_id=t.id
        WHERE t.id=p_tenant AND t.status='active' AND m.user_id=app.tenant_actor_id() AND m.status='active')
    $$;
    CREATE FUNCTION app.verify_tenant(p_tenant uuid)
      RETURNS TABLE(tenant_id uuid,tenant_version integer,membership_version integer,role text)
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    BEGIN
      RETURN QUERY SELECT t.id,t.version,m.version,m.role FROM app.tenants t
        JOIN app.tenant_memberships m ON m.tenant_id=t.id
        WHERE t.id=p_tenant AND t.status='active' AND m.status='active'
          AND m.user_id=app.tenant_actor_id() FOR SHARE OF t,m;
      IF NOT FOUND THEN RAISE EXCEPTION 'Tenant access denied' USING ERRCODE='42501'; END IF;
    END $$;
    CREATE FUNCTION app.tenant_version_update() RETURNS trigger
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    BEGIN
      IF TG_TABLE_NAME='tenants' THEN
        IF NEW.id<>OLD.id THEN RAISE EXCEPTION 'Immutable tenant identity' USING ERRCODE='23514'; END IF;
      ELSIF TG_TABLE_NAME='tenant_memberships' THEN
        IF ROW(NEW.id,NEW.tenant_id,NEW.user_id) IS DISTINCT FROM ROW(OLD.id,OLD.tenant_id,OLD.user_id)
          THEN RAISE EXCEPTION 'Immutable membership identity' USING ERRCODE='23514'; END IF;
      ELSIF NEW.tenant_id<>OLD.tenant_id THEN
        RAISE EXCEPTION 'Immutable settings identity' USING ERRCODE='23514';
      END IF;
      NEW.version=OLD.version+1; NEW.updated_at=clock_timestamp(); NEW.created_at=OLD.created_at;
      RETURN NEW;
    END $$;
    """)
    for table in ("tenants", "tenant_memberships", "tenant_settings"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM fincopilot_app")
        op.execute(f"GRANT SELECT ON app.{table} TO fincopilot_app")
        op.execute(f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)")
        op.execute(f"CREATE TRIGGER tenant_version BEFORE UPDATE ON app.{table} FOR EACH ROW EXECUTE FUNCTION app.tenant_version_update()")
    op.execute("""
    CREATE POLICY eligible_tenant_metadata ON app.tenants FOR SELECT TO fincopilot_app
      USING(app.tenant_is_member(id));
    CREATE POLICY own_membership_bootstrap ON app.tenant_memberships FOR SELECT TO fincopilot_app
      USING(user_id=app.tenant_actor_id() AND status='active' AND app.tenant_is_member(tenant_id));
    CREATE POLICY selected_tenant_settings ON app.tenant_settings FOR SELECT TO fincopilot_app
      USING(tenant_id=app.current_tenant_id() AND app.tenant_is_member(tenant_id));
    INSERT INTO app.tenants(slug,display_name) VALUES('fincopilot','FinCopilot');
    INSERT INTO app.tenant_settings(tenant_id,display_name,logo_asset,features)
      SELECT id,display_name,'orbit',jsonb_build_object('workspace_management',true) FROM app.tenants WHERE slug='fincopilot';
    """)
    for name, args in (("tenant_actor_id", ""), ("current_tenant_id", ""),
                       ("tenant_is_member", "uuid"), ("verify_tenant", "uuid"),
                       ("tenant_version_update", "")):
        op.execute(f"REVOKE ALL ON FUNCTION app.{name}({args}) FROM PUBLIC")
        if name != "tenant_version_update":
            op.execute(f"GRANT EXECUTE ON FUNCTION app.{name}({args}) TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Tenant identity/history removal requires reviewed recovery.")
