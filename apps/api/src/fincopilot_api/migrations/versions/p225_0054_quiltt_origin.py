"""Pin Quiltt connectivity origin without relabelling existing source history."""

from alembic import op

revision = "p225_0054"
down_revision = "p238_0053"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(FUNCTIONS)
    op.execute(DISCOVERY)
    op.execute(READERS)
    for signature in (
        "sandbox_origin_pin()",
        "sandbox_origin_require(uuid)",
        "sandbox_connector_require_pre_origin(uuid,text,text)",
        "sandbox_connector_valid_pre_origin(uuid)",
        "account_inventory_pre_origin(text,uuid,text,text)",
        "provider_source_origin(uuid,uuid)",
        "sync_source_lock_pre_origin(uuid,uuid)",
        "balance_prepare_pre_origin(uuid)",
        "enrichment_prepare_pre_origin(uuid,uuid)",
        "account_inventory(text,uuid,text,text)",
        "account_discover_pre_lifecycle(text,uuid,text,text)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
    for signature in (
        "sandbox_connector_finish(uuid,text,text,text,jsonb,text)",
        "sandbox_connector_finish(uuid,text,text,text,jsonb)",
        "balance_prepare(uuid)",
        "enrichment_prepare(uuid,uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")
    op.execute("REVOKE ALL ON FUNCTION app.sync_source_lock(uuid,uuid) FROM PUBLIC,fincopilot_app")
    op.execute(
        "REVOKE ALL ON FUNCTION worker.sync_claim_pre_origin(uuid,uuid,uuid) FROM PUBLIC,fincopilot_app"
    )
    op.execute(
        "REVOKE ALL ON FUNCTION worker.sync_claim(uuid,uuid,uuid) FROM PUBLIC,fincopilot_app"
    )
    op.execute(
        "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN "
        "REVOKE ALL ON FUNCTION worker.sync_claim_pre_origin(uuid,uuid,uuid) FROM fincopilot_worker; "
        "GRANT EXECUTE ON FUNCTION worker.sync_claim(uuid,uuid,uuid) TO fincopilot_worker; END IF;END $$"
    )


def downgrade() -> None:
    raise RuntimeError("Preserve verified source origin; use forward repair or protected restore")


SCHEMA = r"""
ALTER TABLE app.provider_configurations ADD COLUMN expected_connectivity_origin text NOT NULL DEFAULT 'mock'
 CHECK(expected_connectivity_origin IN('mock','plaid')),
 ADD CHECK(expected_connectivity_origin='mock' OR (adapter='quiltt' AND environment='sandbox'));
-- provider_identity_guard already makes this new configuration identity immutable.
-- Existing configurations/receipts remain MOCK; Plaid requires a distinct configuration.
ALTER TABLE app.sandbox_connector_attempts ADD COLUMN expected_connectivity_origin text NOT NULL DEFAULT 'mock'
 CHECK(expected_connectivity_origin IN('mock','plaid'));
"""

FUNCTIONS = r"""
CREATE FUNCTION app.sandbox_origin_pin() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF TG_OP='INSERT' THEN
  SELECT expected_connectivity_origin INTO NEW.expected_connectivity_origin FROM app.provider_configurations
   WHERE tenant_id=NEW.tenant_id AND id=NEW.configuration_id AND adapter='quiltt' AND environment='sandbox';
  IF NOT FOUND THEN RAISE EXCEPTION 'Connector origin denied' USING ERRCODE='42501'; END IF;
 ELSIF NEW.expected_connectivity_origin IS DISTINCT FROM OLD.expected_connectivity_origin THEN
  RAISE EXCEPTION 'Immutable connector origin' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER sandbox_origin_pin BEFORE INSERT OR UPDATE ON app.sandbox_connector_attempts
 FOR EACH ROW EXECUTE FUNCTION app.sandbox_origin_pin();

CREATE FUNCTION app.sandbox_origin_require(p_id uuid) RETURNS text LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE origin text; purpose text;
BEGIN
 SELECT a.expected_connectivity_origin,a.purpose INTO origin,purpose FROM app.sandbox_connector_attempts a
 JOIN app.provider_configurations cfg ON cfg.tenant_id=a.tenant_id AND cfg.id=a.configuration_id
 WHERE a.id=p_id AND a.tenant_id=app.current_tenant_id() AND a.actor_user_id=app.tenant_actor_id()
 AND cfg.adapter='quiltt' AND cfg.environment='sandbox' AND cfg.status='active'
 AND cfg.generation=a.configuration_generation AND cfg.expected_connectivity_origin=a.expected_connectivity_origin;
 IF NOT FOUND THEN RAISE EXCEPTION 'Connector origin denied' USING ERRCODE='42501'; END IF;
 IF purpose='repair' THEN
  IF NOT EXISTS(SELECT 1 FROM app.connection_repairs r JOIN app.provider_source_bindings b
   ON b.tenant_id=r.tenant_id AND b.id=r.binding_id WHERE r.attempt_id=p_id
   AND b.connectivity_origin=origin) THEN
   RAISE EXCEPTION 'Repair origin denied' USING ERRCODE='42501'; END IF;
 END IF;
 RETURN origin;
END $$;

ALTER FUNCTION app.sandbox_connector_require(uuid,text,text) RENAME TO sandbox_connector_require_pre_origin;
CREATE FUNCTION app.sandbox_connector_require(p_id uuid,p_nonce text,p_browser text)
 RETURNS app.sandbox_connector_attempts LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts;
BEGIN
 a=app.sandbox_connector_require_pre_origin(p_id,p_nonce,p_browser);
 PERFORM app.sandbox_origin_require(p_id);
 RETURN a;
END $$;
REVOKE ALL ON FUNCTION app.sandbox_connector_require(uuid,text,text) FROM PUBLIC,fincopilot_app;

-- Background cleanup must see invalid origins as denied, without actor impersonation.
ALTER FUNCTION app.sandbox_connector_valid(uuid) RENAME TO sandbox_connector_valid_pre_origin;
CREATE FUNCTION app.sandbox_connector_valid(p_id uuid) RETURNS boolean LANGUAGE plpgsql STABLE
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE purpose text; origin text;
BEGIN
 SELECT a.purpose,a.expected_connectivity_origin INTO purpose,origin FROM app.sandbox_connector_attempts a JOIN app.provider_configurations cfg
  ON cfg.tenant_id=a.tenant_id AND cfg.id=a.configuration_id WHERE a.id=p_id
  AND cfg.expected_connectivity_origin=a.expected_connectivity_origin;
 IF NOT FOUND THEN RETURN false; END IF;
 IF purpose='repair' THEN
  IF NOT EXISTS(SELECT 1 FROM app.connection_repairs r JOIN app.provider_source_bindings b
   ON b.tenant_id=r.tenant_id AND b.id=r.binding_id WHERE r.attempt_id=p_id
   AND b.connectivity_origin=origin) THEN RETURN false; END IF;
 END IF;
 RETURN app.sandbox_connector_valid_pre_origin(p_id);
END $$;
REVOKE ALL ON FUNCTION app.sandbox_connector_valid(uuid) FROM PUBLIC,fincopilot_app;

CREATE OR REPLACE FUNCTION app.sandbox_connector_data(p_id uuid,p_nonce text,p_browser text) RETURNS jsonb LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts; value jsonb;
BEGIN
 a=app.sandbox_connector_require(p_id,p_nonce,p_browser);
 value=app.profile_resolve(a.context_id,a.workspace_id);
 RETURN to_jsonb(a)||jsonb_build_object('source',value,'ciphertext',
  (SELECT ciphertext FROM app.sandbox_connector_sessions WHERE attempt_id=a.id AND cleanup_outcome IS NULL));
END $$;

CREATE FUNCTION app.sandbox_connector_finish(p_id uuid,p_nonce text,p_browser text,p_connection text,p_accounts jsonb,p_origin text)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts; row jsonb;
BEGIN
 a=app.sandbox_connector_require(p_id,p_nonce,p_browser);
 IF p_origin IS DISTINCT FROM app.sandbox_origin_require(p_id) THEN
  RAISE EXCEPTION 'Connector origin denied' USING ERRCODE='42501'; END IF;
 IF a.state<>'issued' OR a.empty_verified_at IS NULL THEN RAISE EXCEPTION 'Connector conflict' USING ERRCODE='40001'; END IF;
 IF p_connection IS NULL OR p_connection !~ '^conn_[A-Za-z0-9]{1,120}$' OR p_accounts IS NULL OR jsonb_typeof(p_accounts)<>'array'
  OR jsonb_array_length(p_accounts) NOT BETWEEN 1 AND 100 THEN
  RAISE EXCEPTION 'Invalid receipt' USING ERRCODE='23514'; END IF;
 FOR row IN SELECT value FROM jsonb_array_elements(p_accounts) LOOP
  IF jsonb_typeof(row)<>'object' OR (row-'id'-'kind'-'currency')<>'{}'::jsonb OR NOT(row ?& ARRAY['id','kind','currency']) THEN
   RAISE EXCEPTION 'Invalid receipt' USING ERRCODE='23514'; END IF;
  INSERT INTO app.sandbox_connector_accounts(tenant_id,attempt_id,external_id,kind,currency)
   VALUES(a.tenant_id,a.id,row->>'id',row->>'kind',row->>'currency');
 END LOOP;
 UPDATE app.sandbox_connector_attempts SET state='verified',external_connection_id=p_connection WHERE id=a.id;
 PERFORM app.sandbox_connector_event(a.id,'verified','user');
END $$;
-- Legacy callers can finish only a pinned Mock attempt.
CREATE OR REPLACE FUNCTION app.sandbox_connector_finish(p_id uuid,p_nonce text,p_browser text,p_connection text,p_accounts jsonb)
 RETURNS void LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 SELECT app.sandbox_connector_finish(p_id,p_nonce,p_browser,p_connection,p_accounts,'mock')
$$;

ALTER FUNCTION app.account_inventory(text,uuid,text,text) RENAME TO account_inventory_pre_origin;
CREATE FUNCTION app.account_inventory(p_issuer text,p_id uuid,p_nonce text,p_browser text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE value jsonb; origin text;
BEGIN
 value=app.account_inventory_pre_origin(p_issuer,p_id,p_nonce,p_browser);
 origin=CASE WHEN p_issuer='quiltt' THEN app.sandbox_origin_require(p_id) ELSE 'mock' END;
 RETURN value||jsonb_build_object('connectivity_origin',origin);
END $$;
"""

# The original discovery body is replaced below, keeping the existing outer
# lifecycle/history serialization wrappers and their private call chain intact.
DISCOVERY = r"""
CREATE OR REPLACE FUNCTION app.account_discover_pre_lifecycle(p_issuer text,p_id uuid,p_nonce text,p_browser text)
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
    IF source.workspace_id<>workspace OR source.configuration_id<>cfg OR source.status<>'verified' OR source.connectivity_origin IS DISTINCT FROM inventory->>'connectivity_origin' THEN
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
      VALUES(tenant,workspace,conn,profile,cfg,inventory->>'connection',inventory->>'connectivity_origin','verified',proof) RETURNING * INTO source;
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

"""

READERS = r"""
CREATE FUNCTION app.provider_source_origin(p_tenant uuid,p_binding uuid) RETURNS text LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE origin text;
BEGIN
 SELECT CASE WHEN cfg.adapter='mock' AND cfg.environment='synthetic' THEN 'mock'
  ELSE b.connectivity_origin END INTO origin FROM app.provider_source_bindings b
 JOIN app.provider_configurations cfg ON cfg.tenant_id=b.tenant_id AND cfg.id=b.configuration_id
 WHERE b.tenant_id=p_tenant AND b.id=p_binding AND b.status='verified' AND cfg.status='active'
 AND ((cfg.adapter='quiltt' AND cfg.environment='sandbox'
       AND b.connectivity_origin=cfg.expected_connectivity_origin)
  OR (cfg.adapter='mock' AND cfg.environment='synthetic' AND cfg.expected_connectivity_origin='mock'
      AND (b.connectivity_origin IS NULL OR b.connectivity_origin='mock')));
 IF NOT FOUND OR origin IS NULL THEN RAISE EXCEPTION 'Source origin denied' USING ERRCODE='42501'; END IF;
 RETURN origin;
END $$;

ALTER FUNCTION app.sync_source_lock(uuid,uuid) RENAME TO sync_source_lock_pre_origin;
CREATE FUNCTION app.sync_source_lock(p_tenant uuid,p_binding uuid) RETURNS jsonb LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE value jsonb;
BEGIN
 value=app.sync_source_lock_pre_origin(p_tenant,p_binding);
 PERFORM app.provider_source_origin(p_tenant,p_binding);
 RETURN value;
END $$;

ALTER FUNCTION app.balance_prepare(uuid) RENAME TO balance_prepare_pre_origin;
CREATE FUNCTION app.balance_prepare(p_binding uuid) RETURNS jsonb LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE value jsonb;
BEGIN
 value=app.balance_prepare_pre_origin(p_binding);
 RETURN value||jsonb_build_object('connectivity_origin',app.provider_source_origin(app.current_tenant_id(),p_binding));
END $$;

ALTER FUNCTION app.enrichment_prepare(uuid,uuid) RENAME TO enrichment_prepare_pre_origin;
CREATE FUNCTION app.enrichment_prepare(p_binding uuid,p_target uuid) RETURNS jsonb LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE value jsonb;
BEGIN
 value=app.enrichment_prepare_pre_origin(p_binding,p_target);
 RETURN value||jsonb_build_object('connectivity_origin',app.provider_source_origin(app.current_tenant_id(),p_binding));
END $$;

ALTER FUNCTION worker.sync_claim(uuid,uuid,uuid) RENAME TO sync_claim_pre_origin;
CREATE FUNCTION worker.sync_claim(p_principal uuid,p_tenant uuid,p_run uuid) RETURNS jsonb LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE value jsonb;
BEGIN
 value=worker.sync_claim_pre_origin(p_principal,p_tenant,p_run);
 IF value IS NULL THEN RETURN NULL; END IF;
 RETURN value||jsonb_build_object('connectivity_origin',app.provider_source_origin(p_tenant,(value->>'binding')::uuid));
END $$;
"""
