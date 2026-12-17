"""Private, independently scoped synthetic operations authority."""

from alembic import op

revision = "p235_0061"
down_revision = "p248_0060"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(HELPERS)
    op.execute(MANUAL)
    op.execute(READER)
    op.execute("ALTER TABLE app.operations_grants ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE app.operations_grants FORCE ROW LEVEL SECURITY")
    op.execute("REVOKE ALL ON app.operations_grants FROM PUBLIC,fincopilot_app")
    op.execute(
        "CREATE POLICY migration_maintenance ON app.operations_grants "
        "TO fincopilot_migrator USING(true) WITH CHECK(true)"
    )
    for signature in (
        "operations_scope(jsonb)",
        "operations_environment()",
        "operations_close_tenant()",
        "operations_enroll(jsonb)",
        "operations_revoke(jsonb)",
        "operations_context(jsonb)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
    for name in ("operations_enroll", "operations_revoke"):
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{name}(jsonb) TO fincopilot_migrator")
    op.execute("GRANT EXECUTE ON FUNCTION app.operations_context(jsonb) TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Preserve operations authority: use forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.operations_grants(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 user_id uuid NOT NULL REFERENCES app.users(id),
 oidc_issuer varchar(512) NOT NULL,oidc_subject varchar(255) NOT NULL CHECK(length(btrim(oidc_subject))>0),
 environment text NOT NULL CHECK(environment='development'),
 instance_id text NOT NULL CHECK(instance_id~'^[a-f0-9]{32}$'),
 capability text NOT NULL CHECK(capability IN('statistics_read')),
 scope_kind text NOT NULL CHECK(scope_kind IN('platform','tenant')),
 tenant_id uuid REFERENCES app.tenants(id),
 revision integer NOT NULL CHECK(revision>0),
 status text NOT NULL CHECK(status IN('active','revoked','quarantined')),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK(scope_kind='tenant'),
 CHECK((scope_kind='platform' AND tenant_id IS NULL) OR(scope_kind='tenant' AND tenant_id IS NOT NULL))
);
CREATE UNIQUE INDEX operations_platform_unique ON app.operations_grants
 (environment,instance_id,user_id,capability) WHERE scope_kind='platform';
CREATE UNIQUE INDEX operations_tenant_unique ON app.operations_grants
 (environment,instance_id,user_id,capability,tenant_id) WHERE scope_kind='tenant';
"""


HELPERS = r"""
CREATE FUNCTION app.operations_scope(p jsonb) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR length(p::text)>2048
  OR NOT(p ?& ARRAY['capability','scope_kind','tenant_id'])
  OR p-'capability'-'scope_kind'-'tenant_id'<>'{}'::jsonb
  OR jsonb_typeof(p->'capability') IS DISTINCT FROM 'string'
  OR p->>'capability' NOT IN('statistics_read')
  OR jsonb_typeof(p->'scope_kind') IS DISTINCT FROM 'string' OR p->>'scope_kind'<>'tenant'
 THEN RAISE EXCEPTION 'Invalid operations scope' USING ERRCODE='23514';END IF;
 IF(p->>'scope_kind'='platform' AND p->'tenant_id'<>'null'::jsonb)
  OR(p->>'scope_kind'='tenant' AND(jsonb_typeof(p->'tenant_id') IS DISTINCT FROM 'string'
   OR p->>'tenant_id'!~*'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'))
 THEN RAISE EXCEPTION 'Invalid operations scope' USING ERRCODE='23514';END IF;
END $$;

CREATE FUNCTION app.operations_environment() RETURNS infra.environment_guard
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE guard_row infra.environment_guard;
BEGIN
 guard_row=app.platform_management_environment();
 IF guard_row.environment IS DISTINCT FROM 'development'
 THEN RAISE EXCEPTION 'Operations environment denied' USING ERRCODE='42501';END IF;
 RETURN guard_row;
END $$;

CREATE TRIGGER operations_immutable BEFORE UPDATE ON app.operations_grants
 FOR EACH ROW EXECUTE FUNCTION app.platform_management_immutable();

CREATE FUNCTION app.operations_close_tenant() RETURNS trigger
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 UPDATE app.operations_grants SET status='revoked',revision=revision+1
 WHERE tenant_id=NEW.id AND capability='statistics_read' AND status='active';
 RETURN NEW;
END $$;
CREATE TRIGGER operations_close_tenant AFTER UPDATE OF status ON app.tenants
 FOR EACH ROW WHEN(NEW.status<>'active') EXECUTE FUNCTION app.operations_close_tenant();
"""


MANUAL = r"""
CREATE FUNCTION app.operations_enroll(p jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE guard_row infra.environment_guard;identity_row app.users;grant_row app.operations_grants;
 target_user uuid;target_tenant uuid;expected integer;trusted_issuer text;
BEGIN
 IF session_user<>'fincopilot_migrator'
 THEN RAISE EXCEPTION 'Protected operations enrollment required' USING ERRCODE='42501';END IF;
 guard_row=app.operations_environment();
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR length(p::text)>4096
  OR NOT(p ?& ARRAY['user_id','capability','scope_kind','tenant_id','expected_revision'])
  OR p-'user_id'-'capability'-'scope_kind'-'tenant_id'-'expected_revision'<>'{}'::jsonb
  OR jsonb_typeof(p->'user_id') IS DISTINCT FROM 'string'
  OR p->>'user_id'!~*'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
  OR jsonb_typeof(p->'expected_revision') IS DISTINCT FROM 'number'
  OR p->>'expected_revision'!~'^(0|[1-9][0-9]{0,9})$'
 THEN RAISE EXCEPTION 'Invalid operations enrollment' USING ERRCODE='23514';END IF;
 PERFORM app.operations_scope(p-'user_id'-'expected_revision');
 IF(p->>'expected_revision')::bigint>=2147483647
 THEN RAISE EXCEPTION 'Invalid operations revision' USING ERRCODE='23514';END IF;
 target_user=(p->>'user_id')::uuid;target_tenant=(p->>'tenant_id')::uuid;expected=(p->>'expected_revision')::integer;
 IF target_tenant IS NOT NULL THEN
  PERFORM 1 FROM app.tenants WHERE id=target_tenant AND status='active' FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Operations target denied' USING ERRCODE='42501';END IF;
 END IF;
 SELECT * INTO identity_row FROM app.users WHERE id=target_user FOR UPDATE;
 trusted_issuer='http://localhost:18080/realms/fincopilot-dev';
 IF NOT FOUND OR identity_row.oidc_issuer IS DISTINCT FROM trusted_issuer OR length(btrim(identity_row.oidc_subject))=0
 THEN RAISE EXCEPTION 'Canonical operations identity required' USING ERRCODE='42501';END IF;
 SELECT * INTO grant_row FROM app.operations_grants WHERE user_id=target_user
  AND environment=guard_row.environment AND instance_id=guard_row.instance_id
  AND capability=p->>'capability' AND scope_kind=p->>'scope_kind' AND tenant_id IS NOT DISTINCT FROM target_tenant FOR UPDATE;
 IF FOUND THEN
  IF grant_row.revision<>expected THEN RAISE EXCEPTION 'Operations revision changed' USING ERRCODE='40001';END IF;
  IF grant_row.oidc_issuer IS DISTINCT FROM identity_row.oidc_issuer OR grant_row.oidc_subject IS DISTINCT FROM identity_row.oidc_subject
  THEN RAISE EXCEPTION 'Canonical operations identity changed' USING ERRCODE='42501';END IF;
  UPDATE app.operations_grants SET status='active',revision=revision+1 WHERE id=grant_row.id RETURNING * INTO grant_row;
 ELSE
  IF expected<>0 THEN RAISE EXCEPTION 'Operations revision changed' USING ERRCODE='40001';END IF;
  INSERT INTO app.operations_grants(user_id,oidc_issuer,oidc_subject,environment,instance_id,capability,scope_kind,tenant_id,revision,status)
   VALUES(target_user,identity_row.oidc_issuer,identity_row.oidc_subject,guard_row.environment,guard_row.instance_id,
    p->>'capability',p->>'scope_kind',target_tenant,1,'active') RETURNING * INTO grant_row;
 END IF;
 RETURN jsonb_build_object('grant_id',grant_row.id,'revision',grant_row.revision,'status',grant_row.status);
END $$;

CREATE FUNCTION app.operations_revoke(p jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE guard_row infra.environment_guard;grant_row app.operations_grants;expected integer;
BEGIN
 IF session_user<>'fincopilot_migrator'
 THEN RAISE EXCEPTION 'Protected operations revocation required' USING ERRCODE='42501';END IF;
 guard_row=app.operations_environment();
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR length(p::text)>2048
  OR NOT(p ?& ARRAY['grant_id','expected_revision']) OR p-'grant_id'-'expected_revision'<>'{}'::jsonb
  OR jsonb_typeof(p->'grant_id') IS DISTINCT FROM 'string'
  OR p->>'grant_id'!~*'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
  OR jsonb_typeof(p->'expected_revision') IS DISTINCT FROM 'number'
  OR p->>'expected_revision'!~'^[1-9][0-9]{0,9}$'
 THEN RAISE EXCEPTION 'Invalid operations revocation' USING ERRCODE='23514';END IF;
 IF(p->>'expected_revision')::bigint>=2147483647
 THEN RAISE EXCEPTION 'Invalid operations revision' USING ERRCODE='23514';END IF;
 expected=(p->>'expected_revision')::integer;
 SELECT * INTO grant_row FROM app.operations_grants WHERE id=(p->>'grant_id')::uuid
  AND environment=guard_row.environment AND instance_id=guard_row.instance_id FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Operations grant denied' USING ERRCODE='42501';END IF;
 IF grant_row.revision<>expected THEN RAISE EXCEPTION 'Operations revision changed' USING ERRCODE='40001';END IF;
 UPDATE app.operations_grants SET status='revoked',revision=revision+1 WHERE id=grant_row.id RETURNING * INTO grant_row;
 RETURN jsonb_build_object('grant_id',grant_row.id,'revision',grant_row.revision,'status',grant_row.status);
END $$;

CREATE OR REPLACE FUNCTION app.platform_management_restore_quarantine() RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF session_user NOT IN('fincopilot_migrator','fincopilot_admin','postgres')
 THEN RAISE EXCEPTION 'Protected operations recovery required' USING ERRCODE='42501';END IF;
 PERFORM app.platform_management_environment();
 UPDATE app.platform_management_grants SET status='quarantined',revision=revision+1 WHERE status='active';
 -- Historical records remain, but none can restore current operations authority.
 -- Each re-enrollment is an explicit new operator decision with current CAS.
 UPDATE app.operations_grants SET status='quarantined',revision=revision+1 WHERE status='active';
END $$;
"""


READER = r"""
CREATE FUNCTION app.operations_context(p jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE guard_row infra.environment_guard;identity_row app.users;grant_row app.operations_grants;
 target_tenant uuid;trusted_issuer text;
BEGIN
 IF session_user<>'fincopilot_app' OR app.tenant_actor_id() IS NULL
 THEN RAISE EXCEPTION 'Operations authority denied' USING ERRCODE='42501';END IF;
 PERFORM app.operations_scope(p);guard_row=app.operations_environment();
 target_tenant=(p->>'tenant_id')::uuid;
 IF target_tenant IS NOT NULL THEN
  PERFORM 1 FROM app.tenants WHERE id=target_tenant AND status='active' FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Operations target denied' USING ERRCODE='42501';END IF;
 END IF;
 SELECT * INTO identity_row FROM app.users WHERE id=app.tenant_actor_id() FOR SHARE;
 trusted_issuer='http://localhost:18080/realms/fincopilot-dev';
 IF NOT FOUND OR identity_row.oidc_issuer IS DISTINCT FROM trusted_issuer OR length(btrim(identity_row.oidc_subject))=0
 THEN RAISE EXCEPTION 'Canonical operations identity required' USING ERRCODE='42501';END IF;
 SELECT * INTO grant_row FROM app.operations_grants WHERE user_id=identity_row.id
  AND oidc_issuer=identity_row.oidc_issuer AND oidc_subject=identity_row.oidc_subject
  AND environment=guard_row.environment AND instance_id=guard_row.instance_id
  AND capability=p->>'capability' AND scope_kind=p->>'scope_kind' AND tenant_id IS NOT DISTINCT FROM target_tenant
  AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Operations authority denied' USING ERRCODE='42501';END IF;
 -- No tenant/workspace/Owner identity settings or financial privileges are set.
 RETURN jsonb_build_object('grant_id',grant_row.id,'capability',grant_row.capability,'scope_kind',grant_row.scope_kind,
  'tenant_id',grant_row.tenant_id,'revision',grant_row.revision);
END $$;
"""
