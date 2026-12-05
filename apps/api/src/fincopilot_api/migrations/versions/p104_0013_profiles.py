"""Explicit synthetic Profile intents and short-lived mediated session leases."""

from alembic import op

revision = "p104_0013"
down_revision = "p108_0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(WRITERS)
    for table in (
        "provider_profile_contexts",
        "provider_profile_scopes",
        "provider_profile_leases",
    ):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator "
            "USING(true) WITH CHECK(true)"
        )
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(f"GRANT SELECT ON app.{table} TO fincopilot_app")
        visible = (
            "EXISTS(SELECT 1 FROM app.provider_profile_scopes s "
            "WHERE (s.tenant_id,s.context_id)=(provider_profile_contexts.tenant_id,provider_profile_contexts.id) "
            "AND app.profile_scope_visible(s.tenant_id,s.context_id,s.workspace_id))"
            if table == "provider_profile_contexts"
            else "app.profile_scope_visible(tenant_id,context_id,workspace_id)"
        )
        op.execute(
            f"CREATE POLICY own_context ON app.{table} FOR SELECT TO fincopilot_app "
            "USING(tenant_id=app.current_tenant_id() AND app.tenant_is_member(tenant_id) "
            f"AND actor_user_id=app.tenant_actor_id() AND {visible})"
        )
    for signature in (
        "profile_reserve(uuid,uuid,uuid)",
        "profile_claim(uuid,uuid)",
        "profile_finish(uuid,uuid,text)",
        "profile_uncertain(uuid)",
        "profile_scope(uuid,uuid)",
        "profile_revoke(uuid)",
        "profile_lease(uuid,uuid)",
        "profile_consume(uuid)",
        "profile_resolve(uuid,uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Profile authorization history requires forward repair or protected restore")


SCHEMA = r"""
ALTER TABLE app.provider_profiles ADD CONSTRAINT profile_actor_configuration
  UNIQUE(tenant_id,configuration_id,authorized_user_id,id);
CREATE TABLE app.provider_profile_contexts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL,
  actor_user_id uuid NOT NULL, configuration_id uuid NOT NULL,
  configuration_generation integer NOT NULL CHECK(configuration_generation>0),
  request_id uuid NOT NULL, remote_uuid uuid NOT NULL DEFAULT gen_random_uuid(),
  state text NOT NULL DEFAULT 'reserved' CHECK(state IN ('reserved','creating','uncertain','active','revoked')),
  generation integer NOT NULL DEFAULT 1 CHECK(generation>0), profile_id uuid,
  UNIQUE(tenant_id,id), UNIQUE(tenant_id,id,actor_user_id),
  UNIQUE(tenant_id,actor_user_id,configuration_id,request_id),
  UNIQUE(configuration_id,remote_uuid), UNIQUE(profile_id),
  FOREIGN KEY(tenant_id,configuration_id) REFERENCES app.provider_configurations(tenant_id,id),
  FOREIGN KEY(tenant_id,actor_user_id) REFERENCES app.tenant_memberships(tenant_id,user_id),
  FOREIGN KEY(tenant_id,configuration_id,actor_user_id,profile_id)
    REFERENCES app.provider_profiles(tenant_id,configuration_id,authorized_user_id,id),
  CHECK(state<>'active' OR profile_id IS NOT NULL)
);
CREATE TABLE app.provider_profile_scopes (
  tenant_id uuid NOT NULL, context_id uuid NOT NULL, actor_user_id uuid NOT NULL,
  workspace_id uuid NOT NULL, consent_id uuid NOT NULL, consent_revision integer NOT NULL CHECK(consent_revision>0),
  PRIMARY KEY(tenant_id,context_id,workspace_id),
  UNIQUE(tenant_id,context_id,workspace_id,consent_id,consent_revision),
  FOREIGN KEY(tenant_id,context_id,actor_user_id)
    REFERENCES app.provider_profile_contexts(tenant_id,id,actor_user_id),
  FOREIGN KEY(tenant_id,workspace_id,consent_id) REFERENCES app.consents(tenant_id,workspace_id,id)
);
CREATE TABLE app.provider_profile_leases (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL,
  context_id uuid NOT NULL, actor_user_id uuid NOT NULL, workspace_id uuid NOT NULL,
  context_generation integer NOT NULL, configuration_generation integer NOT NULL,
  profile_generation integer NOT NULL, consent_id uuid NOT NULL, consent_revision integer NOT NULL,
  issued_at timestamptz NOT NULL DEFAULT clock_timestamp(), expires_at timestamptz NOT NULL,
  state text NOT NULL DEFAULT 'issued' CHECK(state IN ('issued','consumed','revoked')),
  UNIQUE(tenant_id,id),
  FOREIGN KEY(tenant_id,context_id,actor_user_id)
    REFERENCES app.provider_profile_contexts(tenant_id,id,actor_user_id),
  FOREIGN KEY(tenant_id,context_id,workspace_id)
    REFERENCES app.provider_profile_scopes(tenant_id,context_id,workspace_id),
  FOREIGN KEY(tenant_id,context_id,workspace_id,consent_id,consent_revision)
    REFERENCES app.provider_profile_scopes(tenant_id,context_id,workspace_id,consent_id,consent_revision),
  FOREIGN KEY(tenant_id,workspace_id,consent_id) REFERENCES app.consents(tenant_id,workspace_id,id),
  CHECK(expires_at>issued_at AND expires_at<=issued_at+interval '120 seconds'),
  CHECK(context_generation>0 AND configuration_generation>0 AND profile_generation>0 AND consent_revision>0)
);
CREATE INDEX own_profile_context ON app.provider_profile_contexts(tenant_id,actor_user_id,id);
CREATE INDEX own_profile_lease ON app.provider_profile_leases(tenant_id,actor_user_id,expires_at,id);
"""

WRITERS = r"""
CREATE FUNCTION app.profile_scope_visible(p_tenant uuid,p_context uuid,p_workspace uuid)
  RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
  SELECT p_tenant=app.current_tenant_id() AND app.tenant_is_member(p_tenant) AND EXISTS(
    SELECT 1 FROM app.provider_profile_scopes s
    JOIN app.provider_profile_contexts c ON (c.tenant_id,c.id)=(s.tenant_id,s.context_id)
    JOIN app.workspaces w ON (w.tenant_id,w.id)=(s.tenant_id,s.workspace_id)
    JOIN app.memberships m ON (m.tenant_id,m.workspace_id)=(w.tenant_id,w.id)
    JOIN app.consents x ON (x.tenant_id,x.id)=(s.tenant_id,s.consent_id)
    WHERE s.tenant_id=p_tenant AND s.context_id=p_context AND s.workspace_id=p_workspace
      AND c.actor_user_id=app.tenant_actor_id() AND w.owner_user_id=app.tenant_actor_id()
      AND m.user_id=app.tenant_actor_id() AND m.role='Owner'
      AND x.grantor_user_id=app.tenant_actor_id() AND x.revoked_at IS NULL
      AND x.revision=s.consent_revision AND x.purpose='financial_data'
      AND x.policy_version='phase0-synthetic-v1')
  $$;
REVOKE ALL ON FUNCTION app.profile_scope_visible(uuid,uuid,uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.profile_scope_visible(uuid,uuid,uuid) TO fincopilot_app;

CREATE FUNCTION app.profile_require(p_context uuid,p_workspace uuid)
  RETURNS app.provider_profile_contexts LANGUAGE plpgsql SECURITY DEFINER
  SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.provider_profile_contexts; cfg app.provider_configurations;
BEGIN
  PERFORM app.finance_require_owner(p_workspace);
  PERFORM app.privacy_require_consent(p_workspace,'financial_data');
  SELECT * INTO c FROM app.provider_profile_contexts WHERE tenant_id=app.current_tenant_id()
    AND id=p_context AND actor_user_id=app.tenant_actor_id() FOR UPDATE;
  IF NOT FOUND OR c.state='revoked' THEN RAISE EXCEPTION 'Profile denied' USING ERRCODE='42501'; END IF;
  PERFORM 1 FROM app.provider_profile_scopes s JOIN app.consents x
    ON (x.tenant_id,x.id)=(s.tenant_id,s.consent_id)
    WHERE s.tenant_id=c.tenant_id AND s.context_id=c.id AND s.workspace_id=p_workspace
      AND x.revoked_at IS NULL AND x.revision=s.consent_revision
      AND x.grantor_user_id=app.tenant_actor_id() AND x.purpose='financial_data'
      AND x.policy_version='phase0-synthetic-v1' FOR SHARE OF s,x;
  IF NOT FOUND THEN RAISE EXCEPTION 'Profile denied' USING ERRCODE='42501'; END IF;
  SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=c.tenant_id
    AND id=c.configuration_id FOR SHARE;
  IF cfg.status<>'active' OR cfg.generation<>c.configuration_generation OR
    NOT ((cfg.adapter='mock' AND cfg.environment='synthetic') OR
         (cfg.adapter='quiltt' AND cfg.environment='sandbox')) THEN
    RAISE EXCEPTION 'Profile denied' USING ERRCODE='42501';
  END IF;
  IF c.profile_id IS NOT NULL THEN
    PERFORM 1 FROM app.provider_profiles WHERE tenant_id=c.tenant_id AND id=c.profile_id
      AND status='active' FOR SHARE;
    IF NOT FOUND THEN RAISE EXCEPTION 'Profile denied' USING ERRCODE='42501'; END IF;
  END IF;
  RETURN c;
END $$;
REVOKE ALL ON FUNCTION app.profile_require(uuid,uuid) FROM PUBLIC,fincopilot_app;

CREATE FUNCTION app.profile_scope(p_context uuid,p_workspace uuid) RETURNS void
  LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.provider_profile_contexts; x app.consents;
BEGIN
  PERFORM app.finance_require_owner(p_workspace);
  PERFORM app.privacy_require_consent(p_workspace,'financial_data');
  SELECT * INTO c FROM app.provider_profile_contexts WHERE tenant_id=app.current_tenant_id()
    AND id=p_context AND actor_user_id=app.tenant_actor_id() FOR UPDATE;
  IF NOT FOUND OR c.state='revoked' THEN RAISE EXCEPTION 'Profile denied' USING ERRCODE='42501'; END IF;
  SELECT * INTO x FROM app.consents WHERE tenant_id=c.tenant_id AND workspace_id=p_workspace
    AND purpose='financial_data' AND grantor_user_id=app.tenant_actor_id() AND revoked_at IS NULL FOR SHARE;
  INSERT INTO app.provider_profile_scopes(tenant_id,context_id,actor_user_id,workspace_id,consent_id,consent_revision)
    VALUES(c.tenant_id,c.id,c.actor_user_id,p_workspace,x.id,x.revision) ON CONFLICT DO NOTHING;
  -- Never replace a revoked generation with a fresh grant through ON CONFLICT.
  PERFORM app.profile_require(c.id,p_workspace);
END $$;

CREATE FUNCTION app.profile_reserve(p_config uuid,p_workspace uuid,p_request uuid) RETURNS uuid
  LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE cfg app.provider_configurations; result uuid;
BEGIN
  PERFORM app.finance_require_owner(p_workspace);
  PERFORM app.privacy_require_consent(p_workspace,'financial_data');
  SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=app.current_tenant_id()
    AND id=p_config AND status='active' FOR SHARE;
  IF NOT FOUND OR NOT ((cfg.adapter='mock' AND cfg.environment='synthetic') OR
      (cfg.adapter='quiltt' AND cfg.environment='sandbox')) THEN
    RAISE EXCEPTION 'Profile denied' USING ERRCODE='42501'; END IF;
  INSERT INTO app.provider_profile_contexts(tenant_id,actor_user_id,configuration_id,configuration_generation,request_id)
    VALUES(cfg.tenant_id,app.tenant_actor_id(),cfg.id,cfg.generation,p_request)
    ON CONFLICT(tenant_id,actor_user_id,configuration_id,request_id) DO NOTHING RETURNING id INTO result;
  IF result IS NULL THEN
    SELECT id INTO result FROM app.provider_profile_contexts WHERE tenant_id=cfg.tenant_id
      AND actor_user_id=app.tenant_actor_id() AND configuration_id=cfg.id AND request_id=p_request FOR UPDATE;
    PERFORM app.profile_require(result,p_workspace);
  ELSE PERFORM app.profile_scope(result,p_workspace); END IF;
  RETURN result;
END $$;

CREATE FUNCTION app.profile_resolve(p_context uuid,p_workspace uuid) RETURNS jsonb
  LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.provider_profile_contexts; cfg app.provider_configurations; p app.provider_profiles;
BEGIN
  c=app.profile_require(p_context,p_workspace);
  SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=c.tenant_id AND id=c.configuration_id;
  IF c.profile_id IS NOT NULL THEN
    SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=c.tenant_id AND id=c.profile_id FOR SHARE;
    IF p.status<>'active' THEN RAISE EXCEPTION 'Profile denied' USING ERRCODE='42501'; END IF;
  END IF;
  RETURN to_jsonb(c)||jsonb_build_object('adapter',cfg.adapter,'environment',cfg.environment,
    'configuration_ref',cfg.configuration_ref,'external_id',p.external_id,'profile_generation',p.generation);
END $$;

CREATE FUNCTION app.profile_claim(p_context uuid,p_workspace uuid) RETURNS void
  LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.provider_profile_contexts;
BEGIN
  c=app.profile_require(p_context,p_workspace);
  IF c.state<>'reserved' THEN RAISE EXCEPTION 'Profile creation unavailable' USING ERRCODE='40001'; END IF;
  UPDATE app.provider_profile_contexts SET state='creating',generation=generation+1 WHERE id=c.id;
END $$;

CREATE FUNCTION app.profile_finish(p_context uuid,p_workspace uuid,p_external text) RETURNS uuid
  LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.provider_profile_contexts; result uuid;
BEGIN
  c=app.profile_require(p_context,p_workspace);
  IF c.state NOT IN ('creating','uncertain') OR p_external IS NULL OR p_external !~ '^p_[A-Za-z0-9]{1,120}$' THEN
    RAISE EXCEPTION 'Profile creation unavailable' USING ERRCODE='40001'; END IF;
  INSERT INTO app.provider_profiles(tenant_id,configuration_id,authorized_user_id,external_id)
    VALUES(c.tenant_id,c.configuration_id,c.actor_user_id,p_external) RETURNING id INTO result;
  UPDATE app.provider_profile_contexts SET state='active',profile_id=result,generation=generation+1 WHERE id=c.id;
  RETURN result;
END $$;

CREATE FUNCTION app.profile_uncertain(p_context uuid) RETURNS void
  LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
  PERFORM * FROM app.verify_tenant(app.current_tenant_id());
  UPDATE app.provider_profile_contexts SET state='uncertain',generation=generation+1
    WHERE tenant_id=app.current_tenant_id() AND id=p_context AND actor_user_id=app.tenant_actor_id()
      AND state='creating';
END $$;

CREATE FUNCTION app.profile_revoke(p_context uuid) RETURNS void
  LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.provider_profile_contexts;
BEGIN
  PERFORM * FROM app.verify_tenant(app.current_tenant_id());
  SELECT * INTO c FROM app.provider_profile_contexts WHERE tenant_id=app.current_tenant_id()
    AND id=p_context AND actor_user_id=app.tenant_actor_id() FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Profile denied' USING ERRCODE='42501'; END IF;
  IF c.state='revoked' THEN RETURN; END IF;
  UPDATE app.provider_profile_contexts SET state='revoked',generation=generation+1 WHERE id=c.id;
  UPDATE app.provider_profile_leases SET state='revoked' WHERE tenant_id=c.tenant_id
    AND context_id=c.id AND state='issued';
  IF c.profile_id IS NOT NULL THEN
    UPDATE app.provider_profiles SET status='revoked',generation=generation+1
      WHERE tenant_id=c.tenant_id AND id=c.profile_id AND status<>'revoked';
  END IF;
END $$;

CREATE FUNCTION app.profile_lease(p_context uuid,p_workspace uuid) RETURNS uuid
  LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.provider_profile_contexts; p app.provider_profiles; s app.provider_profile_scopes;
  result uuid; stamp timestamptz;
BEGIN
  c=app.profile_require(p_context,p_workspace);
  IF c.state<>'active' THEN RAISE EXCEPTION 'Profile denied' USING ERRCODE='42501'; END IF;
  SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=c.tenant_id AND id=c.profile_id FOR SHARE;
  IF p.status<>'active' THEN RAISE EXCEPTION 'Profile denied' USING ERRCODE='42501'; END IF;
  SELECT * INTO s FROM app.provider_profile_scopes WHERE tenant_id=c.tenant_id
    AND context_id=c.id AND workspace_id=p_workspace;
  stamp=clock_timestamp();
  INSERT INTO app.provider_profile_leases(tenant_id,context_id,actor_user_id,workspace_id,
    context_generation,configuration_generation,profile_generation,consent_id,consent_revision,issued_at,expires_at)
    VALUES(c.tenant_id,c.id,c.actor_user_id,p_workspace,c.generation,c.configuration_generation,p.generation,
      s.consent_id,s.consent_revision,stamp,stamp+interval '120 seconds') RETURNING id INTO result;
  RETURN result;
END $$;

CREATE FUNCTION app.profile_consume(p_lease uuid) RETURNS jsonb
  LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE l app.provider_profile_leases; c app.provider_profile_contexts; p app.provider_profiles;
BEGIN
  PERFORM * FROM app.verify_tenant(app.current_tenant_id());
  SELECT * INTO l FROM app.provider_profile_leases WHERE tenant_id=app.current_tenant_id()
    AND id=p_lease AND actor_user_id=app.tenant_actor_id();
  IF NOT FOUND THEN RAISE EXCEPTION 'Session denied' USING ERRCODE='42501'; END IF;
  c=app.profile_require(l.context_id,l.workspace_id);
  SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=c.tenant_id AND id=c.profile_id FOR SHARE;
  SELECT * INTO l FROM app.provider_profile_leases WHERE tenant_id=c.tenant_id AND id=p_lease FOR UPDATE;
  IF l.state<>'issued' OR l.expires_at<=clock_timestamp() OR c.state<>'active' OR p.status<>'active'
    OR c.generation<>l.context_generation OR c.configuration_generation<>l.configuration_generation
    OR p.generation<>l.profile_generation THEN
    RAISE EXCEPTION 'Session denied' USING ERRCODE='42501'; END IF;
  PERFORM 1 FROM app.consents WHERE tenant_id=c.tenant_id AND id=l.consent_id
    AND revision=l.consent_revision AND revoked_at IS NULL AND grantor_user_id=c.actor_user_id FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Session denied' USING ERRCODE='42501'; END IF;
  UPDATE app.provider_profile_leases SET state='consumed' WHERE id=l.id;
  RETURN jsonb_build_object('context_id',c.id,'workspace_id',l.workspace_id);
END $$;

CREATE FUNCTION app.profile_context_guard() RETURNS trigger LANGUAGE plpgsql
  SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
  IF (to_jsonb(NEW)-'state'-'generation'-'profile_id') IS DISTINCT FROM
     (to_jsonb(OLD)-'state'-'generation'-'profile_id') OR NEW.generation<>OLD.generation+1
     OR NOT ((OLD.state='reserved' AND NEW.state IN ('creating','revoked'))
       OR (OLD.state='creating' AND NEW.state IN ('active','uncertain','revoked'))
       OR (OLD.state='uncertain' AND NEW.state IN ('active','revoked'))
       OR (OLD.state='active' AND NEW.state='revoked'))
     OR (OLD.profile_id IS NOT NULL AND NEW.profile_id IS DISTINCT FROM OLD.profile_id) THEN
    RAISE EXCEPTION 'Immutable Profile context' USING ERRCODE='23514'; END IF;
  RETURN NEW; END $$;
REVOKE ALL ON FUNCTION app.profile_context_guard() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER profile_context_identity BEFORE UPDATE ON app.provider_profile_contexts
  FOR EACH ROW EXECUTE FUNCTION app.profile_context_guard();
CREATE FUNCTION app.profile_lease_guard() RETURNS trigger LANGUAGE plpgsql
  SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
  IF (to_jsonb(NEW)-'state') IS DISTINCT FROM (to_jsonb(OLD)-'state') OR OLD.state<>'issued'
     OR NEW.state NOT IN ('consumed','revoked') THEN
    RAISE EXCEPTION 'Immutable Profile lease' USING ERRCODE='23514'; END IF;
  RETURN NEW; END $$;
REVOKE ALL ON FUNCTION app.profile_lease_guard() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER profile_lease_identity BEFORE UPDATE ON app.provider_profile_leases
  FOR EACH ROW EXECUTE FUNCTION app.profile_lease_guard();
CREATE TRIGGER profile_scope_immutable BEFORE UPDATE ON app.provider_profile_scopes
  FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();

ALTER TABLE app.security_audit_events DROP CONSTRAINT security_audit_events_action_check;
ALTER TABLE app.security_audit_events ADD CONSTRAINT security_audit_events_action_check
  CHECK(action IN ('consent_granted','consent_revoked','tenant_changed',
    'tenant_membership_changed','workspace_owner_changed','workspace_membership_changed',
    'provider_namespace_changed','worker_principal_changed','worker_scope_changed',
    'provider_configuration_changed','provider_profile_changed','provider_binding_changed',
    'provider_context_changed','provider_scope_changed','provider_session_changed'));
CREATE FUNCTION app.profile_lifecycle_audit() RETURNS trigger LANGUAGE plpgsql
  SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE value jsonb; action text; target uuid;
BEGIN
  IF TG_OP='DELETE' THEN value=to_jsonb(OLD); ELSE value=to_jsonb(NEW); END IF;
  action=CASE TG_TABLE_NAME WHEN 'provider_profile_contexts' THEN 'provider_context_changed'
    WHEN 'provider_profile_scopes' THEN 'provider_scope_changed'
    WHEN 'provider_profile_leases' THEN 'provider_session_changed' END;
  target=COALESCE(value->>'id',value->>'context_id')::uuid;
  IF action IS NULL THEN RAISE EXCEPTION 'Unsupported Profile audit target'; END IF;
  PERFORM app.privacy_record_event((value->>'tenant_id')::uuid,action,target);
  IF TG_OP='DELETE' THEN RETURN OLD; END IF;
  RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION app.profile_lifecycle_audit() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER profile_context_audit AFTER INSERT OR UPDATE OR DELETE ON app.provider_profile_contexts
  FOR EACH ROW EXECUTE FUNCTION app.profile_lifecycle_audit();
CREATE TRIGGER profile_scope_audit AFTER INSERT OR DELETE ON app.provider_profile_scopes
  FOR EACH ROW EXECUTE FUNCTION app.profile_lifecycle_audit();
CREATE TRIGGER profile_session_audit AFTER INSERT OR UPDATE OR DELETE ON app.provider_profile_leases
  FOR EACH ROW EXECUTE FUNCTION app.profile_lifecycle_audit();
"""
