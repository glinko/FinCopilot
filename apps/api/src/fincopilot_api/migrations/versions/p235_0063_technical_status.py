"""Separate environment-only operations and exact tenant finding grants."""

from alembic import op

revision = "p235_0063"
down_revision = "p235_0062"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The second scope_kind check previously limited new grants to tenant only.
    # Preserve the other scope, privilege, immutable-identity and quarantine controls.
    op.execute("""
        ALTER TABLE app.operations_grants
          DROP CONSTRAINT operations_grants_capability_check,
          DROP CONSTRAINT operations_grants_scope_kind_check1,
          ADD CONSTRAINT operations_capability_scope CHECK (
            (scope_kind='tenant' AND capability IN('statistics_read','finding_read','finding_write'))
            OR (scope_kind='platform' AND capability IN('technical_read','incident_read','incident_write'))
          )
    """)
    op.execute(FUNCTIONS)


def downgrade() -> None:
    raise RuntimeError("Use forward repair or protected restore to preserve operations grants")


FUNCTIONS = r"""
CREATE OR REPLACE FUNCTION app.operations_scope(p jsonb) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR length(p::text)>2048
  OR NOT(p ?& ARRAY['capability','scope_kind','tenant_id'])
  OR p-'capability'-'scope_kind'-'tenant_id'<>'{}'::jsonb
  OR jsonb_typeof(p->'capability') IS DISTINCT FROM 'string'
  OR p->>'capability' NOT IN('statistics_read','technical_read','incident_read','incident_write','finding_read','finding_write')
  OR jsonb_typeof(p->'scope_kind') IS DISTINCT FROM 'string' OR p->>'scope_kind' IS DISTINCT FROM
   (CASE WHEN p->>'capability' IN('statistics_read','finding_read','finding_write') THEN 'tenant' ELSE 'platform' END)
 THEN RAISE EXCEPTION 'Invalid operations scope' USING ERRCODE='23514';END IF;
 IF(p->>'scope_kind'='platform' AND p->'tenant_id'<>'null'::jsonb)
  OR(p->>'scope_kind'='tenant' AND(jsonb_typeof(p->'tenant_id') IS DISTINCT FROM 'string'
   OR p->>'tenant_id'!~*'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'))
 THEN RAISE EXCEPTION 'Invalid operations scope' USING ERRCODE='23514';END IF;
END $$;

CREATE OR REPLACE FUNCTION app.operations_enroll(p jsonb) RETURNS jsonb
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
  PERFORM 1 FROM app.tenants WHERE id=target_tenant
   AND (p->>'capability' IN('finding_read','finding_write') OR status='active') FOR SHARE;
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

CREATE OR REPLACE FUNCTION app.operations_context(p jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE guard_row infra.environment_guard;identity_row app.users;grant_row app.operations_grants;
 target_tenant uuid;trusted_issuer text;
BEGIN
 IF session_user<>'fincopilot_app' OR app.tenant_actor_id() IS NULL
 THEN RAISE EXCEPTION 'Operations authority denied' USING ERRCODE='42501';END IF;
 PERFORM app.operations_scope(p);guard_row=app.operations_environment();
 target_tenant=(p->>'tenant_id')::uuid;
 IF target_tenant IS NOT NULL THEN
  PERFORM 1 FROM app.tenants WHERE id=target_tenant
   AND (p->>'capability' IN('finding_read','finding_write') OR status='active') FOR SHARE;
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
