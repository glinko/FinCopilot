"""Verified account inventories and independent, versioned usage designation."""

from alembic import op

revision = "p106_0016"
down_revision = "p105_0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Only metadata import is enabled. Transaction writers retain Mock constraints.
    op.execute("""
      ALTER TABLE app.provider_namespaces DROP CONSTRAINT provider_namespaces_provider_check;
      ALTER TABLE app.provider_namespaces DROP CONSTRAINT provider_namespaces_environment_check;
      ALTER TABLE app.provider_namespaces ADD CONSTRAINT account_namespace_environment
        CHECK((provider='mock' AND environment='synthetic') OR (provider='quiltt' AND environment='sandbox'));
      ALTER TABLE app.connections DROP CONSTRAINT connections_provider_check;
      ALTER TABLE app.connections ADD CHECK(provider IN ('mock','quiltt'));
      ALTER TABLE app.accounts DROP CONSTRAINT accounts_provider_check;
      ALTER TABLE app.accounts ADD CHECK(provider IN ('mock','quiltt'));
      ALTER TABLE app.accounts ADD UNIQUE(tenant_id,source_workspace_id,id);
      ALTER TABLE app.security_audit_events DROP CONSTRAINT security_audit_events_action_check;
      ALTER TABLE app.security_audit_events ADD CONSTRAINT security_audit_events_action_check
        CHECK(action IN ('consent_granted','consent_revoked','tenant_changed',
          'tenant_membership_changed','workspace_owner_changed','workspace_membership_changed',
          'provider_namespace_changed','worker_principal_changed','worker_scope_changed',
          'provider_configuration_changed','provider_profile_changed','provider_binding_changed',
          'provider_context_changed','provider_scope_changed','provider_session_changed',
          'connector_attempt_changed','connector_account_staged','account_designation_changed'));
    """)
    op.execute(SCHEMA)
    op.execute(FUNCTIONS)
    op.execute("""
      ALTER TABLE app.account_designations ENABLE ROW LEVEL SECURITY;
      ALTER TABLE app.account_designations FORCE ROW LEVEL SECURITY;
      REVOKE ALL ON app.account_designations FROM PUBLIC,fincopilot_app;
      GRANT SELECT ON app.account_designations TO fincopilot_app;
      CREATE POLICY maintenance ON app.account_designations TO fincopilot_migrator USING(true) WITH CHECK(true);
      CREATE POLICY source_owner ON app.account_designations FOR SELECT TO fincopilot_app
        USING(EXISTS(SELECT 1 FROM app.accounts a WHERE a.tenant_id=account_designations.tenant_id
          AND a.id=account_designations.account_id));
      CREATE TRIGGER designation_history BEFORE UPDATE ON app.account_designations
        FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();
    """)
    for signature in (
        "account_discover(text,uuid,text,text)",
        "account_designate(uuid,integer,text,uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")
    # Existing generic Mock writers must not manufacture provider account facts.
    op.execute("""
      ALTER FUNCTION app.finance_account(uuid,uuid,jsonb) RENAME TO finance_account_mock;
      REVOKE ALL ON FUNCTION app.finance_account_mock(uuid,uuid,jsonb) FROM PUBLIC,fincopilot_app;
      CREATE FUNCTION app.finance_account(p_workspace uuid,p_connection uuid,p_data jsonb) RETURNS uuid
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
        PERFORM app.finance_require_owner(p_workspace);
        IF NOT EXISTS(SELECT 1 FROM app.connections WHERE tenant_id=app.current_tenant_id()
          AND id=p_connection AND provider='mock') THEN
          RAISE EXCEPTION 'Source denied' USING ERRCODE='42501'; END IF;
        RETURN app.finance_account_mock(p_workspace,p_connection,p_data);
      END $$;
      REVOKE ALL ON FUNCTION app.finance_account(uuid,uuid,jsonb) FROM PUBLIC;
      GRANT EXECUTE ON FUNCTION app.finance_account(uuid,uuid,jsonb) TO fincopilot_app;
      ALTER FUNCTION app.finance_balance(uuid,uuid,text,jsonb) RENAME TO finance_balance_mock;
      REVOKE ALL ON FUNCTION app.finance_balance_mock(uuid,uuid,text,jsonb) FROM PUBLIC,fincopilot_app;
      CREATE FUNCTION app.finance_balance(p_workspace uuid,p_account uuid,p_ref text,p_data jsonb) RETURNS uuid
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
        PERFORM app.finance_require_owner(p_workspace);
        IF NOT EXISTS(SELECT 1 FROM app.accounts WHERE tenant_id=app.current_tenant_id()
          AND id=p_account AND provider='mock') THEN
          RAISE EXCEPTION 'Source denied' USING ERRCODE='42501'; END IF;
        RETURN app.finance_balance_mock(p_workspace,p_account,p_ref,p_data);
      END $$;
      REVOKE ALL ON FUNCTION app.finance_balance(uuid,uuid,text,jsonb) FROM PUBLIC;
      GRANT EXECUTE ON FUNCTION app.finance_balance(uuid,uuid,text,jsonb) TO fincopilot_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Account identity/history requires forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.account_designations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL, account_id uuid NOT NULL,
  source_workspace_id uuid NOT NULL, actor_user_id uuid NOT NULL,
  revision integer NOT NULL CHECK(revision>0),
  designation text NOT NULL CHECK(designation IN ('personal','household','business','mixed','unknown')),
  target_workspace_id uuid, recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE(tenant_id,account_id,revision),
  FOREIGN KEY(tenant_id,source_workspace_id,account_id)
    REFERENCES app.accounts(tenant_id,source_workspace_id,id) ON DELETE CASCADE,
  FOREIGN KEY(tenant_id,target_workspace_id) REFERENCES app.workspaces(tenant_id,id),
  FOREIGN KEY(tenant_id,actor_user_id) REFERENCES app.tenant_memberships(tenant_id,user_id),
  CHECK((designation IN ('business','household'))=(target_workspace_id IS NOT NULL))
);
"""


FUNCTIONS = r"""
-- This receipt reader is not callable by runtime. It imports no callback fields.
CREATE FUNCTION app.account_inventory(p_issuer text,p_id uuid,p_nonce text,p_browser text)
  RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.connector_attempts; s app.sandbox_connector_attempts;
  c app.provider_profile_contexts; p app.provider_profiles; cfg app.provider_configurations;
  auth record; ws app.workspaces; member uuid; items jsonb;
BEGIN
  SELECT * INTO auth FROM app.verify_tenant(app.current_tenant_id());
  IF p_issuer='mock' THEN
    a=app.connector_require(p_id,p_nonce,p_browser);
    IF a.state<>'verified' THEN RAISE EXCEPTION 'Unverified source' USING ERRCODE='42501'; END IF;
    c=app.profile_require(a.context_id,a.workspace_id);
    SELECT jsonb_agg(jsonb_build_object('id',id,'external',external_account_id,'kind',kind,'currency',currency) ORDER BY id)
      INTO items FROM app.connector_verified_accounts WHERE tenant_id=a.tenant_id AND attempt_id=a.id;
  ELSIF p_issuer='quiltt' THEN
    SELECT * INTO s FROM app.sandbox_connector_attempts WHERE tenant_id=app.current_tenant_id()
      AND actor_user_id=app.tenant_actor_id() AND id=p_id;
    IF NOT FOUND OR s.nonce_digest IS DISTINCT FROM p_nonce OR s.browser_digest IS DISTINCT FROM p_browser THEN
      RAISE EXCEPTION 'Source denied' USING ERRCODE='42501'; END IF;
    c=app.profile_require(s.context_id,s.workspace_id);
    SELECT * INTO s FROM app.sandbox_connector_attempts WHERE id=p_id FOR UPDATE;
    SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=c.tenant_id AND id=c.profile_id FOR SHARE;
    SELECT * INTO ws FROM app.workspaces WHERE tenant_id=c.tenant_id AND id=s.workspace_id;
    SELECT id INTO member FROM app.memberships WHERE tenant_id=c.tenant_id AND workspace_id=s.workspace_id
      AND user_id=app.tenant_actor_id() AND role='Owner';
    IF s.state<>'verified' OR s.expires_at<=clock_timestamp() OR s.empty_verified_at IS NULL
      OR s.tenant_version<>auth.tenant_version OR s.membership_version<>auth.membership_version
      OR s.workspace_version<>ws.version OR s.owner_membership_id IS DISTINCT FROM member
      OR s.context_generation IS DISTINCT FROM c.generation
      OR s.configuration_generation IS DISTINCT FROM c.configuration_generation
      OR s.profile_generation IS DISTINCT FROM p.generation
      OR (SELECT count(*) FROM app.provider_profile_scopes WHERE tenant_id=c.tenant_id AND context_id=c.id)<>1
      OR p.authorized_user_id IS DISTINCT FROM app.tenant_actor_id() THEN
      RAISE EXCEPTION 'Stale source' USING ERRCODE='42501'; END IF;
    -- Session revocation after a verified receipt does not erase its identity proof.
    -- No new remote query or browser token is issued by this function.
    SELECT jsonb_agg(jsonb_build_object('id',id,'external',external_id,'kind',kind,'currency',currency) ORDER BY id)
      INTO items FROM app.sandbox_connector_accounts WHERE tenant_id=s.tenant_id AND attempt_id=s.id;
  ELSE RAISE EXCEPTION 'Source denied' USING ERRCODE='42501'; END IF;
  SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=c.tenant_id AND id=c.configuration_id FOR SHARE;
  IF c.state<>'active' OR cfg.adapter<>p_issuer OR cfg.status<>'active' OR items IS NULL OR jsonb_array_length(items)>100 THEN
    RAISE EXCEPTION 'Source denied' USING ERRCODE='42501'; END IF;
  RETURN jsonb_build_object('context',c.id,'workspace',COALESCE(a.workspace_id,s.workspace_id),
    'profile',c.profile_id,'configuration',cfg.id,'reference',cfg.configuration_ref,
    'environment',cfg.environment,'connection',COALESCE(a.external_connection_id,s.external_connection_id),'items',items);
END $$;
REVOKE ALL ON FUNCTION app.account_inventory(text,uuid,text,text) FROM PUBLIC,fincopilot_app;

CREATE FUNCTION app.account_discover(p_issuer text,p_id uuid,p_nonce text,p_browser text)
  RETURNS TABLE(stage_id uuid,account_id uuid,state text) LANGUAGE plpgsql SECURITY DEFINER
  SET search_path=pg_catalog,pg_temp AS $$
DECLARE inventory jsonb; item jsonb; tenant uuid; workspace uuid; profile uuid; cfg uuid;
  source app.provider_source_bindings; ns uuid; conn uuid; canonical uuid; proof text; kind text;
BEGIN
  inventory=app.account_inventory(p_issuer,p_id,p_nonce,p_browser);
  tenant=app.current_tenant_id(); workspace=(inventory->>'workspace')::uuid;
  profile=(inventory->>'profile')::uuid; cfg=(inventory->>'configuration')::uuid;
  SELECT * INTO source FROM app.provider_source_bindings WHERE tenant_id=tenant
    AND profile_id=profile AND external_connection_id=inventory->>'connection' FOR UPDATE;
  IF FOUND THEN
    IF source.workspace_id<>workspace OR source.configuration_id<>cfg OR source.status<>'verified' THEN
      RAISE EXCEPTION 'Source conflict' USING ERRCODE='40001'; END IF;
    conn=source.connection_id;
  ELSE
    -- Configuration namespace and Profile-bound binding are distinct identities.
    INSERT INTO app.provider_namespaces(id,tenant_id,provider,environment,configuration_ref)
      VALUES(cfg,tenant,p_issuer,inventory->>'environment',inventory->>'reference')
      ON CONFLICT(tenant_id,provider,environment,configuration_ref) DO NOTHING;
    SELECT id INTO ns FROM app.provider_namespaces WHERE tenant_id=tenant AND provider=p_issuer
      AND environment=inventory->>'environment' AND configuration_ref=inventory->>'reference' AND status='active' FOR SHARE;
    IF ns IS NULL THEN RAISE EXCEPTION 'Namespace denied' USING ERRCODE='42501'; END IF;
    INSERT INTO app.connections(tenant_id,provider_namespace_id,workspace_id,provider,namespace,external_id)
      VALUES(tenant,ns,workspace,p_issuer,app.tenant_actor_id(),inventory->>'context') RETURNING id INTO conn;
    proof=encode(sha256(convert_to(p_issuer||':'||p_id::text,'UTF8')),'hex');
    INSERT INTO app.provider_source_bindings(tenant_id,workspace_id,connection_id,profile_id,configuration_id,
      external_connection_id,connectivity_origin,status,proof_digest)
      VALUES(tenant,workspace,conn,profile,cfg,inventory->>'connection','mock','verified',proof) RETURNING * INTO source;
  END IF;
  PERFORM app.finance_require_namespace((SELECT provider_namespace_id FROM app.connections WHERE id=conn));
  FOR item IN SELECT value FROM jsonb_array_elements(inventory->'items') LOOP
    stage_id=(item->>'id')::uuid; account_id=NULL;
    IF COALESCE(item->>'currency','') NOT IN ('USD','EUR') THEN
      state='needs_review'; RETURN NEXT; CONTINUE;
    END IF;
    SELECT r.account_id INTO canonical FROM app.account_external_refs r WHERE r.tenant_id=tenant
      AND r.binding_id=source.id AND r.external_id=item->>'external';
    IF canonical IS NULL THEN
      kind=CASE item->>'kind' WHEN 'checking' THEN 'checking' WHEN 'savings' THEN 'savings'
        WHEN 'credit_card' THEN 'credit_card' WHEN 'CHECKING' THEN 'checking' WHEN 'SAVINGS' THEN 'savings'
        WHEN 'CREDIT_CARD' THEN 'credit_card' WHEN 'LOAN' THEN 'loan' ELSE 'other' END;
      INSERT INTO app.accounts(tenant_id,connection_id,provider,source_workspace_id,external_id,name,
        account_type,ownership,usage,currency,currency_exponent)
        VALUES(tenant,conn,p_issuer,workspace,item->>'external','Connected '||kind,kind,'unknown','unknown',item->>'currency',2)
        RETURNING id INTO canonical;
      INSERT INTO app.account_external_refs(tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest)
        VALUES(tenant,workspace,conn,source.id,canonical,item->>'external',source.proof_digest);
    END IF;
    account_id=canonical; state='imported'; RETURN NEXT;
  END LOOP;
END $$;

CREATE FUNCTION app.account_designate(p_account uuid,p_expected integer,p_designation text,p_target uuid)
  RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.accounts; latest app.account_designations; result uuid; target_type text;
BEGIN
  PERFORM * FROM app.verify_tenant(app.current_tenant_id());
  SELECT * INTO a FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=p_account;
  IF NOT FOUND THEN RAISE EXCEPTION 'Account denied' USING ERRCODE='42501'; END IF;
  -- Sort workspace locks consistently before the account lock.
  PERFORM app.finance_require_owner(id) FROM app.workspaces WHERE tenant_id=a.tenant_id
    AND id IN (a.source_workspace_id,p_target) ORDER BY id;
  PERFORM app.finance_require_owner(a.source_workspace_id);
  PERFORM app.privacy_require_consent(a.source_workspace_id,'financial_data');
  IF p_target IS NOT NULL THEN
    PERFORM app.finance_require_owner(p_target);
    SELECT type::text INTO target_type FROM app.workspaces WHERE tenant_id=a.tenant_id AND id=p_target;
  END IF;
  IF p_designation IS NULL OR p_designation NOT IN ('personal','household','business','mixed','unknown')
    OR ((p_designation IN ('business','household')) IS DISTINCT FROM (p_target IS NOT NULL))
    OR (p_designation='business' AND target_type<>'business')
    OR (p_designation='household' AND target_type<>'household') THEN
    RAISE EXCEPTION 'Invalid designation' USING ERRCODE='23514'; END IF;
  SELECT * INTO a FROM app.accounts WHERE id=p_account FOR UPDATE;
  SELECT * INTO latest FROM app.account_designations WHERE tenant_id=a.tenant_id AND account_id=a.id ORDER BY revision DESC LIMIT 1;
  IF p_expected IS NULL OR p_expected<>COALESCE(latest.revision,0) THEN
    RAISE EXCEPTION 'Designation conflict' USING ERRCODE='40001'; END IF;
  INSERT INTO app.account_designations(tenant_id,account_id,source_workspace_id,actor_user_id,revision,designation,target_workspace_id)
    VALUES(a.tenant_id,a.id,a.source_workspace_id,app.tenant_actor_id(),p_expected+1,p_designation,p_target) RETURNING id INTO result;
  -- Ownership, source workspace, source usage, grants and transactions stay facts.
  PERFORM app.privacy_record_event(a.tenant_id,'account_designation_changed',a.id);
  RETURN result;
END $$;
"""
