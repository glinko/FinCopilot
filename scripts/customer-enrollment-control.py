"""Fixed metadata-only operator for one owned L1 enrollment run.

The parent supplies its already resource-guarded compose callback. This module
does not discover resources, launch services, read credentials or grant customers
membership. Completion is emitted only after the guarded SQL transaction commits.
"""

import importlib.util
import re
from pathlib import Path
from uuid import UUID


class EnrollmentControlError(Exception):
    pass


def require(value):
    if not value:
        raise EnrollmentControlError("Owned enrollment operator unavailable") from None


def _uuid(value):
    require(isinstance(value, str))
    try:
        require(str(UUID(value)) == value)
    except ValueError:
        require(False)
    return value


def _tenants(nonce):
    # Import the reviewed pure descriptor function, not another fixture engine.
    spec = importlib.util.spec_from_file_location(
        "customer_enrollment_capture", Path(__file__).with_name("customer-enrollment-fixture.py")
    )
    require(spec is not None and spec.loader is not None)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.fixture_tenants(nonce)


def statement(phase, *, nonce, run_id, admin_subject, customer_subject, custody_closed=False):
    require(phase in {"begin", "end"})
    require(isinstance(nonce, str) and re.fullmatch(r"[a-f0-9]{32}", nonce))
    for value in (run_id, admin_subject, customer_subject):
        _uuid(value)
    require(admin_subject != customer_subject and type(custody_closed) is bool)
    if phase == "end":
        # A private native-process/capture closure receipt, never a browser flag.
        # Without it no SQL mutation/cleanup is attempted and metadata is retained.
        require(custody_closed is True)
    tenants = _tenants(nonce)
    ids = "ARRAY[" + ",".join("'" + tenant["id"] + "'::uuid" for tenant in tenants) + "]"
    slugs = "ARRAY[" + ",".join("'" + tenant["slug"] + "'" for tenant in tenants) + "]"
    descriptors = ",".join(
        "('" + tenant["id"] + "'::uuid,'" + tenant["slug"] + "','" + tenant["mode"] + "')"
        for tenant in tenants
    )
    guard = f"""
BEGIN;
DO $owned_enrollment$
DECLARE guard infra.environment_guard;admin_actor uuid;customer_actor uuid;t record;grant_row record;
 ids uuid[]={ids};slugs text[]={slugs};
BEGIN
 IF session_user<>'fincopilot_migrator' OR current_user<>'fincopilot_migrator'
  OR EXISTS(SELECT 1 FROM pg_roles WHERE rolname=current_user AND(rolsuper OR rolbypassrls))
 THEN RAISE EXCEPTION 'Owned operator identity unavailable' USING ERRCODE='42501';END IF;
 guard=app.platform_management_environment();
 IF(guard.environment,guard.data_mode,guard.project,guard.instance_id)
  IS DISTINCT FROM('development','synthetic','fincopilot-dev','{nonce}')
 THEN RAISE EXCEPTION 'Owned fixture environment unavailable' USING ERRCODE='42501';END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('customer-enrollment-fixture:{nonce}',0));
 SELECT id INTO admin_actor FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='{admin_subject}' FOR SHARE;
 SELECT id INTO customer_actor FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='{customer_subject}' FOR SHARE;
 IF admin_actor IS NULL OR customer_actor IS NULL OR admin_actor=customer_actor
 THEN RAISE EXCEPTION 'Owned canonical actors unavailable' USING ERRCODE='42501';END IF;
"""
    if phase == "begin":
        body = f"""
 IF EXISTS(SELECT 1 FROM app.tenants WHERE id=ANY(ids) OR slug=ANY(slugs))
  OR EXISTS(SELECT 1 FROM app.tenant_memberships WHERE user_id=customer_actor)
 THEN RAISE EXCEPTION 'Owned fresh fixture unavailable' USING ERRCODE='23514';END IF;
 FOR t IN SELECT * FROM(VALUES {descriptors}) AS expected(id,slug,mode) ORDER BY id LOOP
  INSERT INTO app.tenants(id,slug,display_name) VALUES(t.id,t.slug,'Synthetic enrollment fixture');
  INSERT INTO app.tenant_settings(tenant_id,display_name,features) VALUES(t.id,'Synthetic enrollment fixture','{{"workspace_management":true}}'::jsonb);
  INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES(t.id,admin_actor,'tenant_admin');
  PERFORM app.platform_management_enroll(jsonb_build_object('user_id',admin_actor,'capability','configuration_publish','scope_kind','tenant','tenant_id',t.id,'expected_revision',0));
 END LOOP;
 IF(SELECT count(*) FROM app.tenants WHERE id=ANY(ids))<>4
  OR(SELECT count(*) FROM app.tenant_memberships WHERE tenant_id=ANY(ids) AND user_id=admin_actor AND role='tenant_admin' AND status='active')<>4
  OR(SELECT count(*) FROM app.platform_management_grants WHERE tenant_id=ANY(ids) AND user_id=admin_actor AND capability='configuration_publish' AND scope_kind='tenant' AND instance_id='{nonce}' AND status='active')<>4
  OR EXISTS(SELECT 1 FROM app.tenant_memberships WHERE user_id=customer_actor)
 THEN RAISE EXCEPTION 'Owned fixture setup incomplete' USING ERRCODE='23514';END IF;
"""
    else:
        body = f"""
 -- Serialize with every join and publication before checking/delete. No SQL,
 -- pool or request deadline is increased for this teardown.
 PERFORM id FROM app.tenants WHERE id=ANY(ids) ORDER BY id FOR UPDATE;
 IF EXISTS(SELECT 1 FROM app.tenants x WHERE(x.id=ANY(ids) OR x.slug=ANY(slugs))
   AND NOT EXISTS(SELECT 1 FROM(VALUES {descriptors}) AS expected(id,slug,mode) WHERE expected.id=x.id AND expected.slug=x.slug AND x.display_name='Synthetic enrollment fixture'))
  OR EXISTS(SELECT 1 FROM app.tenant_memberships WHERE user_id=customer_actor AND NOT(tenant_id=ANY(ids)))
  OR EXISTS(SELECT 1 FROM app.tenant_memberships WHERE tenant_id=ANY(ids) AND(user_id NOT IN(admin_actor,customer_actor) OR(user_id=admin_actor AND role<>'tenant_admin') OR(user_id=customer_actor AND role<>'tenant_user')))
  OR EXISTS(SELECT 1 FROM app.customer_enrollment_contexts WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.customer_enrollments WHERE tenant_id=ANY(ids) AND(user_id<>customer_actor OR state='joining'))
  OR EXISTS(SELECT 1 FROM app.customer_enrollment_commands WHERE tenant_id=ANY(ids) AND actor_id NOT IN(admin_actor,customer_actor))
  OR EXISTS(SELECT 1 FROM app.customer_invitations WHERE tenant_id=ANY(ids) AND(actor_id<>admin_actor OR ciphertext IS NOT NULL OR delivery_state='sending'))
 THEN RAISE EXCEPTION 'Owned fixture custody not settled' USING ERRCODE='23514';END IF;
 -- Empty source context only. Existing FKs also refuse unexpected dependencies;
 -- this is not a second financial erasure engine or a tenant-wide reset.
 IF EXISTS(SELECT 1 FROM app.connections WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.accounts WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.transactions WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.business_entities WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.consents WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.provider_profiles WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.staff_analysis_agreements WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.staff_analysis_source_rights WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.staff_analysis_delegations WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.analytics_job_grants WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.privacy_jobs WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.privacy_intents WHERE tenant_id=ANY(ids))
 THEN RAISE EXCEPTION 'Owned fixture is not source-empty' USING ERRCODE='23514';END IF;
 IF EXISTS(SELECT 1 FROM app.workspaces w WHERE w.tenant_id=ANY(ids) AND(w.owner_user_id<>customer_actor OR w.type<>'personal'
   OR NOT EXISTS(SELECT 1 FROM app.customer_enrollments e WHERE(e.tenant_id,e.user_id,e.workspace_id,e.state)=(w.tenant_id,customer_actor,w.id,'completed'))))
  OR EXISTS(SELECT 1 FROM app.memberships WHERE tenant_id=ANY(ids) AND(user_id<>customer_actor OR role<>'Owner'))
  OR EXISTS(SELECT 1 FROM app.public_brand_publications WHERE tenant_id=ANY(ids) AND actor_id<>admin_actor)
  OR EXISTS(SELECT 1 FROM app.platform_management_grants WHERE tenant_id=ANY(ids) AND(user_id<>admin_actor OR capability<>'configuration_publish' OR scope_kind<>'tenant' OR instance_id<>'{nonce}' OR status NOT IN('active','revoked')))
  OR EXISTS(SELECT 1 FROM app.tenant_member_changes WHERE tenant_id=ANY(ids) AND(actor_id NOT IN(admin_actor,customer_actor) OR user_id NOT IN(admin_actor,customer_actor)))
 THEN RAISE EXCEPTION 'Owned fixture scope changed' USING ERRCODE='23514';END IF;
 FOR grant_row IN SELECT id,revision FROM app.platform_management_grants WHERE tenant_id=ANY(ids) AND status='active' ORDER BY id FOR UPDATE LOOP
  PERFORM app.platform_management_revoke(jsonb_build_object('grant_id',grant_row.id,'expected_revision',grant_row.revision));
 END LOOP;
 DELETE FROM app.customer_enrollment_commands WHERE tenant_id=ANY(ids);
 DELETE FROM app.customer_invitations WHERE tenant_id=ANY(ids);
 DELETE FROM app.customer_enrollments WHERE tenant_id=ANY(ids);
 DELETE FROM app.tenant_member_changes WHERE tenant_id=ANY(ids);
 DELETE FROM app.platform_management_grants WHERE tenant_id=ANY(ids);
 -- workspace_requires_owner / workspace_tenant_owner are deferred; delete both
 -- owned halves in this same transaction, preserving all financial FKs.
 DELETE FROM app.memberships WHERE tenant_id=ANY(ids);
 DELETE FROM app.workspaces WHERE tenant_id=ANY(ids);
 DELETE FROM app.tenant_memberships WHERE tenant_id=ANY(ids);
 DELETE FROM app.tenant_settings WHERE tenant_id=ANY(ids);
 DELETE FROM app.tenants WHERE id=ANY(ids);
 IF EXISTS(SELECT 1 FROM app.tenants WHERE id=ANY(ids) OR slug=ANY(slugs))
  OR EXISTS(SELECT 1 FROM app.tenant_memberships WHERE user_id=customer_actor)
  OR EXISTS(SELECT 1 FROM app.workspaces WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.customer_invitations WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.customer_enrollments WHERE tenant_id=ANY(ids))
  OR EXISTS(SELECT 1 FROM app.platform_management_grants WHERE tenant_id=ANY(ids))
 THEN RAISE EXCEPTION 'Owned fixture cleanup incomplete' USING ERRCODE='23514';END IF;
"""
    return guard + body + f"END $owned_enrollment$;\nCOMMIT;\nSELECT 'P241_{phase.upper()}_OK';\n"


def operate(
    phase, *, nonce, run_id, admin_subject, customer_subject, compose, custody_closed=False
):
    try:
        require(callable(compose))
        sql = statement(
            phase,
            nonce=nonce,
            run_id=run_id,
            admin_subject=admin_subject,
            customer_subject=customer_subject,
            custody_closed=custody_closed,
        )
        result = compose(
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            "fincopilot_migrator",
            "-d",
            "fincopilot_demo",
            "-XAtq",
            "-v",
            "ON_ERROR_STOP=1",
            "-v",
            "VERBOSITY=sqlstate",
            "-v",
            "SHOW_CONTEXT=never",
            stdin=sql,
        )
        require(isinstance(result, str) and result.strip() == f"P241_{phase.upper()}_OK")
        if phase == "begin":
            return {"instance_id": nonce, "run_id": run_id, "tenants": _tenants(nonce)}
        return {"ok": True, "cleaned": True, "custody_closed": True, "customer_memberships": 0}
    except Exception:
        raise EnrollmentControlError("Owned enrollment operator unavailable") from None


def main(phase, **trusted):
    """Called only from the existing resource-guarded native operator closure."""
    return operate(phase, **trusted)


if __name__ == "__main__":
    raise SystemExit("Private operator callback required")
