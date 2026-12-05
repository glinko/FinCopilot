"""Source-bound synthetic Connector attempts; callbacks cannot create financial facts."""

from alembic import op

revision = "p105_0014"
down_revision = "p104_0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(WRITERS)
    op.execute(AUDIT)
    for table in ("connector_attempts", "connector_verified_accounts"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(f"GRANT SELECT ON app.{table} TO fincopilot_app")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator "
            "USING(true) WITH CHECK(true)"
        )
        op.execute(
            f"CREATE POLICY source_read ON app.{table} FOR SELECT TO fincopilot_app "
            "USING(tenant_id=app.current_tenant_id() AND app.tenant_is_member(tenant_id) "
            "AND app.profile_scope_visible(tenant_id,context_id,workspace_id))"
        )
    for signature in (
        "connector_start_mock(uuid,uuid,text,text)",
        "connector_require(uuid,text,text)",
        "connector_mock_source(uuid,text,text)",
        "connector_cancel(uuid,text,text)",
        "connector_finish_mock(uuid,text,text,text)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Connector history requires forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.connector_attempts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL,
  actor_user_id uuid NOT NULL, workspace_id uuid NOT NULL, context_id uuid NOT NULL,
  request_id uuid NOT NULL, nonce_digest text NOT NULL CHECK(nonce_digest ~ '^[a-f0-9]{64}$'),
  browser_digest text NOT NULL CHECK(browser_digest ~ '^[a-f0-9]{64}$'),
  issuer text NOT NULL CHECK(issuer='mock'), environment text NOT NULL CHECK(environment='synthetic'),
  policy_version text NOT NULL CHECK(policy_version='phase0-synthetic-v1'),
  context_generation integer NOT NULL CHECK(context_generation>0),
  profile_generation integer NOT NULL CHECK(profile_generation>0),
  configuration_generation integer NOT NULL CHECK(configuration_generation>0),
  consent_id uuid NOT NULL, consent_revision integer NOT NULL CHECK(consent_revision>0),
  external_connection_id text NOT NULL CHECK(external_connection_id ~ '^mock-[a-f0-9]{32}$'),
  state text NOT NULL DEFAULT 'open' CHECK(state IN ('open','verified','cancelled')),
  created_at timestamptz NOT NULL, expires_at timestamptz NOT NULL,
  UNIQUE(tenant_id,id), UNIQUE(tenant_id,id,context_id,workspace_id),
  UNIQUE(tenant_id,actor_user_id,request_id), UNIQUE(context_id),
  FOREIGN KEY(tenant_id,context_id,actor_user_id)
    REFERENCES app.provider_profile_contexts(tenant_id,id,actor_user_id),
  FOREIGN KEY(tenant_id,context_id,workspace_id,consent_id,consent_revision)
    REFERENCES app.provider_profile_scopes(tenant_id,context_id,workspace_id,consent_id,consent_revision),
  CHECK(expires_at=created_at+interval '5 minutes')
);
CREATE TABLE app.connector_verified_accounts (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL, attempt_id uuid NOT NULL,
  context_id uuid NOT NULL, workspace_id uuid NOT NULL,
  external_account_id varchar(128) NOT NULL CHECK(length(external_account_id)>0),
  kind text NOT NULL CHECK(kind IN ('checking','credit_card')),
  currency text NOT NULL CHECK(currency ~ '^[A-Z]{3}$'),
  UNIQUE(tenant_id,attempt_id,external_account_id),
  FOREIGN KEY(tenant_id,attempt_id,context_id,workspace_id)
    REFERENCES app.connector_attempts(tenant_id,id,context_id,workspace_id)
);
CREATE INDEX connector_own_attempt ON app.connector_attempts(tenant_id,actor_user_id,workspace_id,id);
"""

WRITERS = r"""
CREATE FUNCTION app.connector_start_mock(p_workspace uuid,p_request uuid,p_nonce text,p_browser text)
  RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE cfg uuid; ctx uuid; c app.provider_profile_contexts; s app.provider_profile_scopes;
  p app.provider_profiles; existing app.connector_attempts; result uuid; stamp timestamptz;
BEGIN
  PERFORM app.finance_require_owner(p_workspace);
  PERFORM app.privacy_require_consent(p_workspace,'financial_data');
  SELECT * INTO existing FROM app.connector_attempts WHERE tenant_id=app.current_tenant_id()
    AND actor_user_id=app.tenant_actor_id() AND request_id=p_request;
  IF FOUND THEN
    PERFORM app.profile_require(existing.context_id,p_workspace);
    SELECT * INTO existing FROM app.connector_attempts WHERE tenant_id=app.current_tenant_id()
      AND connector_attempts.id=existing.id FOR UPDATE;
    IF existing.workspace_id<>p_workspace OR existing.nonce_digest IS DISTINCT FROM p_nonce
      OR existing.browser_digest IS DISTINCT FROM p_browser OR existing.expires_at<=clock_timestamp()
      OR existing.state<>'open' THEN
      RAISE EXCEPTION 'Connector request conflict' USING ERRCODE='40001'; END IF;
    RETURN existing.id;
  END IF;
  -- Narrow synthetic-only provisioning; cannot activate credentials or another adapter.
  INSERT INTO app.provider_configurations(tenant_id,adapter,environment,configuration_ref,status)
    VALUES(app.current_tenant_id(),'mock','synthetic','connector_mock_v1','active')
    ON CONFLICT(tenant_id,adapter,environment,configuration_ref) DO NOTHING;
  SELECT id INTO cfg FROM app.provider_configurations WHERE tenant_id=app.current_tenant_id()
    AND adapter='mock' AND environment='synthetic' AND configuration_ref='connector_mock_v1' AND status='active' FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
  ctx=app.profile_reserve(cfg,p_workspace,p_request);
  c=app.profile_require(ctx,p_workspace);
  IF c.state='reserved' THEN
    PERFORM app.profile_claim(ctx,p_workspace);
    PERFORM app.profile_finish(ctx,p_workspace,'p_Mock'||replace(c.remote_uuid::text,'-',''));
  END IF;
  c=app.profile_require(ctx,p_workspace);
  IF c.state<>'active' THEN RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
  SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=c.tenant_id AND id=c.profile_id FOR SHARE;
  SELECT * INTO s FROM app.provider_profile_scopes WHERE tenant_id=c.tenant_id AND context_id=ctx AND workspace_id=p_workspace;
  stamp=clock_timestamp();
  INSERT INTO app.connector_attempts(tenant_id,actor_user_id,workspace_id,context_id,request_id,nonce_digest,
    browser_digest,issuer,environment,policy_version,context_generation,profile_generation,
    configuration_generation,consent_id,consent_revision,external_connection_id,created_at,expires_at)
    VALUES(c.tenant_id,c.actor_user_id,p_workspace,ctx,p_request,p_nonce,p_browser,'mock','synthetic',
      'phase0-synthetic-v1',c.generation,p.generation,c.configuration_generation,s.consent_id,s.consent_revision,
      'mock-'||replace(c.remote_uuid::text,'-',''),stamp,stamp+interval '5 minutes')
    ON CONFLICT(tenant_id,actor_user_id,request_id) DO NOTHING RETURNING id INTO result;
  IF result IS NULL THEN
    SELECT id INTO result FROM app.connector_attempts WHERE tenant_id=c.tenant_id AND actor_user_id=c.actor_user_id
      AND request_id=p_request AND nonce_digest=p_nonce AND browser_digest=p_browser AND workspace_id=p_workspace
      AND state='open' AND expires_at>clock_timestamp();
    IF NOT FOUND THEN RAISE EXCEPTION 'Connector request conflict' USING ERRCODE='40001'; END IF;
  END IF;
  RETURN result;
END $$;

CREATE FUNCTION app.connector_require(p_attempt uuid,p_nonce text,p_browser text)
  RETURNS app.connector_attempts LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.connector_attempts; c app.provider_profile_contexts; p app.provider_profiles;
BEGIN
  PERFORM * FROM app.verify_tenant(app.current_tenant_id());
  SELECT * INTO a FROM app.connector_attempts WHERE tenant_id=app.current_tenant_id()
    AND actor_user_id=app.tenant_actor_id() AND id=p_attempt;
  IF NOT FOUND OR a.nonce_digest IS DISTINCT FROM p_nonce OR a.browser_digest IS DISTINCT FROM p_browser THEN
    RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
  c=app.profile_require(a.context_id,a.workspace_id);
  SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=c.tenant_id AND id=c.profile_id FOR SHARE;
  SELECT * INTO a FROM app.connector_attempts WHERE tenant_id=c.tenant_id AND id=p_attempt FOR UPDATE;
  IF c.generation<>a.context_generation OR c.configuration_generation<>a.configuration_generation
    OR p.generation<>a.profile_generation OR a.expires_at<=clock_timestamp() THEN
    RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
  RETURN a;
END $$;

CREATE FUNCTION app.connector_mock_source(p_attempt uuid,p_nonce text,p_browser text)
  RETURNS TABLE(remote_uuid uuid,profile_id text) LANGUAGE plpgsql SECURITY DEFINER
  SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.connector_attempts;
BEGIN
  a=app.connector_require(p_attempt,p_nonce,p_browser);
  IF a.state<>'open' OR a.issuer<>'mock' THEN
    RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
  RETURN QUERY SELECT c.remote_uuid,p.external_id::text FROM app.provider_profile_contexts c
    JOIN app.provider_profiles p ON (p.tenant_id,p.id)=(c.tenant_id,c.profile_id)
    WHERE c.tenant_id=a.tenant_id AND c.id=a.context_id;
END $$;

CREATE FUNCTION app.connector_finish_mock(p_attempt uuid,p_nonce text,p_browser text,p_connection text)
  RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.connector_attempts;
BEGIN
  a=app.connector_require(p_attempt,p_nonce,p_browser);
  IF a.state<>'open' THEN RAISE EXCEPTION 'Connector already finished' USING ERRCODE='40001'; END IF;
  IF a.issuer<>'mock' OR a.external_connection_id IS DISTINCT FROM p_connection THEN
    RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
  -- The closed Mock provider response, never callback-supplied account records.
  INSERT INTO app.connector_verified_accounts(tenant_id,attempt_id,context_id,workspace_id,external_account_id,kind,currency)
    VALUES(a.tenant_id,a.id,a.context_id,a.workspace_id,'cash','checking','USD'),
          (a.tenant_id,a.id,a.context_id,a.workspace_id,'card','credit_card','USD');
  UPDATE app.connector_attempts SET state='verified' WHERE id=a.id;
END $$;

CREATE FUNCTION app.connector_cancel(p_attempt uuid,p_nonce text,p_browser text)
  RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.connector_attempts;
BEGIN
  PERFORM * FROM app.verify_tenant(app.current_tenant_id());
  SELECT * INTO a FROM app.connector_attempts WHERE tenant_id=app.current_tenant_id()
    AND actor_user_id=app.tenant_actor_id() AND id=p_attempt;
  IF NOT FOUND OR a.nonce_digest IS DISTINCT FROM p_nonce OR a.browser_digest IS DISTINCT FROM p_browser THEN
    RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
  PERFORM 1 FROM app.provider_profile_contexts WHERE tenant_id=a.tenant_id AND id=a.context_id
    AND actor_user_id=app.tenant_actor_id() FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
  SELECT * INTO a FROM app.connector_attempts WHERE tenant_id=app.current_tenant_id()
    AND id=p_attempt FOR UPDATE;
  IF a.state='cancelled' THEN RETURN; END IF;
  IF a.state<>'open' THEN RAISE EXCEPTION 'Connector already finished' USING ERRCODE='40001'; END IF;
  PERFORM app.profile_revoke(a.context_id);
  UPDATE app.connector_attempts SET state='cancelled' WHERE id=a.id;
END $$;

CREATE FUNCTION app.connector_immutable() RETURNS trigger LANGUAGE plpgsql
  SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
  IF (to_jsonb(NEW)-'state') IS DISTINCT FROM (to_jsonb(OLD)-'state') OR OLD.state<>'open'
     OR NEW.state NOT IN ('verified','cancelled') THEN
    RAISE EXCEPTION 'Immutable Connector attempt' USING ERRCODE='23514'; END IF;
  RETURN NEW; END $$;
REVOKE ALL ON FUNCTION app.connector_immutable() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER connector_identity BEFORE UPDATE ON app.connector_attempts
  FOR EACH ROW EXECUTE FUNCTION app.connector_immutable();
CREATE TRIGGER connector_verified_immutable BEFORE UPDATE ON app.connector_verified_accounts
  FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();
"""


AUDIT = r"""
ALTER TABLE app.security_audit_events DROP CONSTRAINT security_audit_events_action_check;
ALTER TABLE app.security_audit_events ADD CONSTRAINT security_audit_events_action_check
  CHECK(action IN ('consent_granted','consent_revoked','tenant_changed',
    'tenant_membership_changed','workspace_owner_changed','workspace_membership_changed',
    'provider_namespace_changed','worker_principal_changed','worker_scope_changed',
    'provider_configuration_changed','provider_profile_changed','provider_binding_changed',
    'provider_context_changed','provider_scope_changed','provider_session_changed',
    'connector_attempt_changed','connector_account_staged'));
CREATE FUNCTION app.connector_audit() RETURNS trigger LANGUAGE plpgsql
  SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v jsonb;
BEGIN
  IF TG_OP='DELETE' THEN v=to_jsonb(OLD); ELSE v=to_jsonb(NEW); END IF;
  PERFORM app.privacy_record_event((v->>'tenant_id')::uuid,
    CASE TG_TABLE_NAME WHEN 'connector_attempts' THEN 'connector_attempt_changed'
      ELSE 'connector_account_staged' END,(v->>'id')::uuid);
  IF TG_OP='DELETE' THEN RETURN OLD; END IF;
  RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION app.connector_audit() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER connector_attempt_audit AFTER INSERT OR UPDATE OR DELETE ON app.connector_attempts
  FOR EACH ROW EXECUTE FUNCTION app.connector_audit();
CREATE TRIGGER connector_account_audit AFTER INSERT OR DELETE ON app.connector_verified_accounts
  FOR EACH ROW EXECUTE FUNCTION app.connector_audit();
"""
