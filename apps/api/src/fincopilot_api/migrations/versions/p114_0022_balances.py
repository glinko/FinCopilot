"""Balance provenance and an independent, explicit authoritative source."""

from alembic import op
from fincopilot_api.migrations.versions.p111_0019_initial_sync import SOURCE_LOCK

revision = "p114_0022"
down_revision = "p113_0021"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Reuse the immutable reviewed acquisition guard with only the capability
    # changed. This is static source SQL, never pg_get_functiondef or payload SQL.
    op.execute(
        SOURCE_LOCK.replace("sync_source_lock", "balance_source_lock_base").replace(
            "transactions_binding_id", "balances_binding_id"
        )
    )
    op.execute(SCHEMA)
    op.execute(FUNCTIONS)
    op.execute(VIEWS)
    for signature in (
        "balance_prepare(uuid)",
        "balance_commit(uuid,jsonb,jsonb,timestamptz)",
        "balance_choose_source(uuid,uuid,integer,uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Balance provenance requires forward repair or protected restore")


SCHEMA = r"""
ALTER TABLE app.balance_snapshots
 ADD COLUMN binding_id uuid,
 ADD COLUMN source_proof jsonb,
 ADD COLUMN retrieved_at timestamptz,
 ADD COLUMN timestamp_source text,
 ADD COLUMN timestamp_precision text,
 ADD COLUMN provider_balance_id varchar(128),
 ADD COLUMN provider_source varchar(64),
 ADD COLUMN raw_values jsonb,
 ADD COLUMN rule_version text,
 ADD FOREIGN KEY(tenant_id,binding_id) REFERENCES app.provider_source_bindings(tenant_id,id),
 ADD CHECK(binding_id IS NULL OR (source_proof IS NOT NULL AND jsonb_typeof(source_proof)='object'
  AND retrieved_at IS NOT NULL AND rule_version='balance-v1'
  AND raw_values IS NOT NULL AND jsonb_typeof(raw_values)='object' AND octet_length(raw_values::text)<=1024
  AND timestamp_source IS NOT NULL AND timestamp_precision IS NOT NULL
  AND ((observed_at IS NULL AND timestamp_source='unknown' AND timestamp_precision='unknown') OR
   (observed_at IS NOT NULL AND timestamp_source='provider_record' AND timestamp_precision='instant'))));
CREATE INDEX balance_source_time ON app.balance_snapshots(tenant_id,account_id,binding_id,observed_at DESC,recorded_at DESC);
CREATE TABLE app.balance_source_choices (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL REFERENCES app.tenants(id),
 workspace_id uuid NOT NULL, account_id uuid NOT NULL, source_account_id uuid NOT NULL,
 binding_id uuid NOT NULL, canonical_binding_id uuid NOT NULL,
 revision integer NOT NULL CHECK(revision>0), source_proof jsonb NOT NULL,
 canonical_proof jsonb NOT NULL, actor_id uuid NOT NULL, request_id uuid NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,account_id,revision), UNIQUE(tenant_id,request_id),
 FOREIGN KEY(tenant_id,workspace_id,binding_id,source_account_id)
  REFERENCES app.account_external_refs(tenant_id,workspace_id,binding_id,account_id),
 FOREIGN KEY(tenant_id,workspace_id,canonical_binding_id,account_id)
  REFERENCES app.account_external_refs(tenant_id,workspace_id,binding_id,account_id)
);
ALTER TABLE app.balance_source_choices ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.balance_source_choices FORCE ROW LEVEL SECURITY;
CREATE POLICY migration_maintenance ON app.balance_source_choices TO fincopilot_migrator USING(true) WITH CHECK(true);
CREATE POLICY source_read ON app.balance_source_choices FOR SELECT TO fincopilot_app
 USING(tenant_id=app.current_tenant_id() AND app.tenant_is_member(tenant_id)
  AND EXISTS(SELECT 1 FROM app.workspaces w WHERE w.tenant_id=balance_source_choices.tenant_id
   AND w.id=balance_source_choices.workspace_id AND w.owner_user_id=app.tenant_actor_id())
  AND app.privacy_has_consent(workspace_id,'financial_data'));
REVOKE ALL ON app.balance_source_choices FROM PUBLIC,fincopilot_app;
GRANT SELECT ON app.balance_source_choices TO fincopilot_app;
CREATE TRIGGER provider_append_only BEFORE UPDATE ON app.balance_source_choices FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();
"""

FUNCTIONS = r"""
CREATE FUNCTION app.balance_source_lock(p_tenant uuid,p_binding uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb; semantics text;
BEGIN
 proof=app.balance_source_lock_base(p_tenant,p_binding);
 PERFORM a.id FROM app.accounts a JOIN app.account_external_refs f ON f.tenant_id=a.tenant_id AND f.account_id=a.id
  JOIN app.provider_source_bindings b ON b.tenant_id=f.tenant_id AND b.id=f.binding_id
  WHERE a.tenant_id=p_tenant AND b.profile_id=(SELECT profile_id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=p_binding)
  ORDER BY a.id FOR SHARE OF a;
 SELECT encode(sha256(convert_to(jsonb_agg(jsonb_build_array(a.id,a.account_type,a.currency,a.currency_exponent,a.ownership,a.usage)
  ORDER BY a.id)::text,'UTF8')),'hex') INTO semantics FROM app.accounts a JOIN app.account_external_refs f
  ON f.tenant_id=a.tenant_id AND f.account_id=a.id JOIN app.provider_source_bindings b ON b.tenant_id=f.tenant_id AND b.id=f.binding_id
  WHERE a.tenant_id=p_tenant AND b.profile_id=(SELECT profile_id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=p_binding);
 RETURN proof||jsonb_build_object('account_semantics',semantics);
END $$;
REVOKE ALL ON FUNCTION app.balance_source_lock(uuid,uuid) FROM PUBLIC,fincopilot_app;

CREATE FUNCTION app.balance_prepare(p_binding uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb; b app.provider_source_bindings; result jsonb;
BEGIN
 proof=app.balance_source_lock(app.current_tenant_id(),p_binding);
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=app.current_tenant_id() AND id=p_binding;
 SELECT jsonb_build_object('tenant',b.tenant_id,'binding',b.id,'adapter',cfg.adapter,'environment',cfg.environment,
  'configuration_ref',cfg.configuration_ref,'profile_id',p.external_id,'proof',proof,
  'accounts',(SELECT jsonb_agg(jsonb_build_object('id',a.id,'external_id',f.external_id,'currency',a.currency,
    'exponent',a.currency_exponent,'account_type',a.account_type) ORDER BY a.id)
   FROM app.account_external_refs f JOIN app.accounts a ON a.tenant_id=f.tenant_id AND a.id=f.account_id
   WHERE f.tenant_id=b.tenant_id AND f.binding_id=b.id),
  'inventory',(SELECT jsonb_agg(jsonb_build_object('connection',z.external_connection_id,'account',f.external_id) ORDER BY z.id,f.account_id)
   FROM app.provider_source_bindings z JOIN app.account_external_refs f ON f.tenant_id=z.tenant_id AND f.binding_id=z.id
   WHERE z.tenant_id=b.tenant_id AND z.profile_id=b.profile_id)) INTO result
 FROM app.provider_configurations cfg JOIN app.provider_profiles p ON p.tenant_id=cfg.tenant_id AND p.configuration_id=cfg.id
 WHERE cfg.tenant_id=b.tenant_id AND cfg.id=b.configuration_id AND p.id=b.profile_id;
 RETURN result;
END $$;

CREATE FUNCTION app.balance_commit(p_binding uuid,p_proof jsonb,p_rows jsonb,p_retrieved timestamptz)
 RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb; b app.provider_source_bindings; a app.accounts; row jsonb; result jsonb='[]';
 inserted uuid; old app.balance_snapshots; observed timestamptz; adapter text; debt boolean;
BEGIN
 proof=app.balance_source_lock(app.current_tenant_id(),p_binding);
 IF proof IS DISTINCT FROM p_proof THEN RAISE EXCEPTION 'Stale balance scope' USING ERRCODE='42501'; END IF;
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=app.current_tenant_id() AND id=p_binding;
 SELECT cfg.adapter INTO adapter FROM app.provider_configurations cfg WHERE cfg.tenant_id=b.tenant_id AND cfg.id=b.configuration_id;
 IF p_rows IS NULL OR jsonb_typeof(p_rows)<>'array' OR jsonb_array_length(p_rows)>100 OR p_retrieved IS NULL OR NOT isfinite(p_retrieved)
  OR (SELECT count(*)<>count(DISTINCT e->>'account') FROM jsonb_array_elements(p_rows) e) THEN
  RAISE EXCEPTION 'Invalid balances' USING ERRCODE='23514'; END IF;
 FOR row IN SELECT value FROM jsonb_array_elements(p_rows) LOOP
  SELECT a0.* INTO a FROM app.accounts a0 JOIN app.account_external_refs f ON f.tenant_id=a0.tenant_id AND f.account_id=a0.id
   WHERE f.tenant_id=b.tenant_id AND f.binding_id=b.id AND f.external_id=row->>'account';
  IF NOT FOUND OR a.currency IS NULL OR a.currency_exponent IS NULL
   OR jsonb_typeof(row) IS DISTINCT FROM 'object'
   OR NOT row ?& ARRAY['current_minor','available_minor','credit_limit_minor','available_credit_minor','observed_at','raw_values']
   OR jsonb_typeof(row->'currency_exponent') IS DISTINCT FROM 'number'
   OR row->>'currency' IS DISTINCT FROM a.currency OR (row->>'currency_exponent')::integer IS DISTINCT FROM a.currency_exponent
   OR row->>'snapshot_ref' IS NULL OR row->>'snapshot_ref' !~ '^balance-v1:[a-f0-9]{64}$'
   OR jsonb_typeof(row->'raw_values') IS DISTINCT FROM 'object' OR octet_length((row->'raw_values')::text)>1024
   OR NOT (row->'raw_values') ?& ARRAY['current','available','limit']
   OR EXISTS(SELECT 1 FROM jsonb_object_keys(row->'raw_values') k WHERE k NOT IN ('current','available','limit','available_credit'))
   OR EXISTS(SELECT 1 FROM jsonb_each(row) e WHERE e.key IN ('current_minor','available_minor','credit_limit_minor','available_credit_minor')
      AND (jsonb_typeof(e.value) NOT IN ('null','string') OR (jsonb_typeof(e.value)='string' AND e.value#>>'{}' !~ '^-?(0|[1-9][0-9]*)$')))
   OR EXISTS(SELECT 1 FROM jsonb_each(row->'raw_values') e WHERE jsonb_typeof(e.value) NOT IN ('null','string')
      OR (jsonb_typeof(e.value)='string' AND e.value#>>'{}' !~ '^-?(0|[1-9][0-9]*)$')) THEN
   RAISE EXCEPTION 'Invalid balance facts' USING ERRCODE='23514'; END IF;
  PERFORM (e.value#>>'{}')::bigint FROM jsonb_each(row->'raw_values') e WHERE jsonb_typeof(e.value)='string';
  debt=a.account_type IN ('credit_card','loan');
  IF adapter='quiltt' AND a.account_type='other' THEN
   IF row->>'current_minor' IS NOT NULL OR row->>'available_minor' IS NOT NULL OR
    row->>'available_credit_minor' IS NOT NULL OR row->>'credit_limit_minor' IS NOT NULL THEN
    RAISE EXCEPTION 'Balance semantics unavailable' USING ERRCODE='23514'; END IF;
  ELSIF adapter='quiltt' THEN
   IF (row->>'current_minor')::bigint IS DISTINCT FROM (CASE WHEN debt THEN -1 ELSE 1 END)*(row->'raw_values'->>'current')::bigint
    OR (row->>'available_minor')::bigint IS DISTINCT FROM (CASE WHEN debt THEN NULL::bigint ELSE (row->'raw_values'->>'available')::bigint END)
    OR (row->>'available_credit_minor')::bigint IS DISTINCT FROM (CASE WHEN a.account_type='credit_card' THEN (row->'raw_values'->>'available')::bigint ELSE NULL::bigint END)
    OR (row->>'credit_limit_minor')::bigint IS DISTINCT FROM (CASE WHEN a.account_type='credit_card' THEN abs((row->'raw_values'->>'limit')::bigint) ELSE NULL::bigint END) THEN
    RAISE EXCEPTION 'Balance normalization mismatch' USING ERRCODE='23514'; END IF;
  ELSIF ROW((row->>'current_minor')::bigint,(row->>'available_minor')::bigint,(row->>'credit_limit_minor')::bigint,(row->>'available_credit_minor')::bigint)
   IS DISTINCT FROM ROW((row->'raw_values'->>'current')::bigint,(row->'raw_values'->>'available')::bigint,(row->'raw_values'->>'limit')::bigint,(row->'raw_values'->>'available_credit')::bigint) THEN
   RAISE EXCEPTION 'Balance normalization mismatch' USING ERRCODE='23514'; END IF;
  IF row->>'observed_at' IS NOT NULL AND row->>'observed_at' !~ '(Z|[+-][0-9]{2}:[0-9]{2})$' THEN
   RAISE EXCEPTION 'Invalid balance time' USING ERRCODE='23514'; END IF;
  observed=(row->>'observed_at')::timestamptz;
  IF observed IS NOT NULL AND NOT isfinite(observed) THEN RAISE EXCEPTION 'Invalid balance time' USING ERRCODE='23514'; END IF;
  -- Serialize identical source observations; no lease/cursor or arrival-order update needed.
  PERFORM pg_advisory_xact_lock(hashtextextended('balance:'||a.id::text||':'||(row->>'snapshot_ref'),0));
  SELECT * INTO old FROM app.balance_snapshots WHERE tenant_id=b.tenant_id AND account_id=a.id AND snapshot_ref=row->>'snapshot_ref';
  IF FOUND THEN
   IF old.binding_id IS DISTINCT FROM b.id OR ROW(old.current_minor,old.available_minor,old.credit_limit_minor,old.available_credit_minor,old.observed_at,old.provider_balance_id,old.provider_source,old.raw_values)
    IS DISTINCT FROM ROW((row->>'current_minor')::bigint,(row->>'available_minor')::bigint,(row->>'credit_limit_minor')::bigint,
     (row->>'available_credit_minor')::bigint,observed,row->>'provider_balance_id',row->>'provider_source',row->'raw_values') THEN
    RAISE EXCEPTION 'Balance identity conflict' USING ERRCODE='40001'; END IF;
   inserted=old.id;
  ELSE
   INSERT INTO app.balance_snapshots(tenant_id,account_id,source_workspace_id,snapshot_ref,currency,currency_exponent,account_type,
    current_minor,available_minor,credit_limit_minor,available_credit_minor,observed_at,binding_id,source_proof,retrieved_at,
    timestamp_source,timestamp_precision,provider_balance_id,provider_source,raw_values,rule_version)
   VALUES(b.tenant_id,a.id,a.source_workspace_id,row->>'snapshot_ref',a.currency,a.currency_exponent,a.account_type,
    (row->>'current_minor')::bigint,(row->>'available_minor')::bigint,(row->>'credit_limit_minor')::bigint,(row->>'available_credit_minor')::bigint,
    observed,b.id,proof,p_retrieved,CASE WHEN observed IS NULL THEN 'unknown' ELSE 'provider_record' END,
    CASE WHEN observed IS NULL THEN 'unknown' ELSE 'instant' END,row->>'provider_balance_id',row->>'provider_source',row->'raw_values','balance-v1') RETURNING id INTO inserted;
  END IF;
  result=result||jsonb_build_array(inserted);
 END LOOP;
 RETURN result;
END $$;

CREATE FUNCTION app.balance_choose_source(p_account uuid,p_binding uuid,p_expected integer,p_key uuid) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb; canonical_proof jsonb; a app.accounts; link app.reconciliation_account_links;
 old app.balance_source_choices; current_revision integer; result uuid; source_account uuid; canonical_binding uuid;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 proof=app.balance_source_lock(app.current_tenant_id(),p_binding);
 SELECT * INTO a FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=p_account;
 IF NOT FOUND OR p_key IS NULL OR p_expected IS NULL OR p_expected<0 OR p_expected>=2147483647 OR
  EXISTS(SELECT 1 FROM app.reconciliation_account_links WHERE tenant_id=a.tenant_id AND account_id=a.id) THEN
  RAISE EXCEPTION 'Balance choice denied' USING ERRCODE='42501'; END IF;
 PERFORM app.finance_require_owner(a.source_workspace_id);
 PERFORM app.privacy_require_consent(a.source_workspace_id,'financial_data');
 SELECT * INTO link FROM app.reconciliation_account_links WHERE tenant_id=a.tenant_id AND canonical_account_id=a.id AND binding_id=p_binding;
 IF FOUND THEN
  source_account=link.account_id; canonical_binding=link.canonical_binding_id;
 ELSE
  source_account=a.id; canonical_binding=p_binding;
 END IF;
 canonical_proof=app.balance_source_lock(a.tenant_id,canonical_binding);
 IF NOT EXISTS(SELECT 1 FROM app.account_external_refs WHERE tenant_id=a.tenant_id AND binding_id=p_binding AND account_id=source_account)
  OR EXISTS(SELECT 1 FROM app.accounts s WHERE s.tenant_id=a.tenant_id AND s.id=source_account AND
    (ROW(s.source_workspace_id,s.currency,s.currency_exponent,s.account_type)
     IS DISTINCT FROM ROW(a.source_workspace_id,a.currency,a.currency_exponent,a.account_type)
     OR (s.ownership<>'unknown' AND a.ownership<>'unknown' AND s.ownership<>a.ownership))) THEN
  RAISE EXCEPTION 'Balance mapping denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO old FROM app.balance_source_choices WHERE tenant_id=a.tenant_id AND request_id=p_key;
 IF FOUND THEN
  IF ROW(old.account_id,old.binding_id,old.revision) IS DISTINCT FROM ROW(a.id,p_binding,p_expected+1) THEN
   RAISE EXCEPTION 'Balance choice conflict' USING ERRCODE='40001'; END IF; RETURN old.id;
 END IF;
 SELECT COALESCE(max(revision),0) INTO current_revision FROM app.balance_source_choices WHERE tenant_id=a.tenant_id AND account_id=a.id;
 IF current_revision<>p_expected THEN RAISE EXCEPTION 'Balance choice conflict' USING ERRCODE='40001'; END IF;
 INSERT INTO app.balance_source_choices(tenant_id,workspace_id,account_id,source_account_id,binding_id,canonical_binding_id,revision,source_proof,canonical_proof,actor_id,request_id)
 VALUES(a.tenant_id,a.source_workspace_id,a.id,source_account,p_binding,canonical_binding,p_expected+1,proof,canonical_proof,app.tenant_actor_id(),p_key)
 RETURNING id INTO result; RETURN result;
END $$;
"""

VIEWS = r"""
CREATE VIEW app.balance_history WITH (security_invoker=true) AS
 WITH mappings AS (
  SELECT DISTINCT tenant_id,account_id,source_account_id FROM app.balance_source_choices WHERE account_id<>source_account_id
 ), history AS (
  SELECT s.*,s.account_id AS display_account_id FROM app.balance_snapshots s
  UNION ALL
  SELECT s.*,m.account_id AS display_account_id FROM app.balance_snapshots s JOIN mappings m
   ON m.tenant_id=s.tenant_id AND m.source_account_id=s.account_id
 )
 SELECT h.*,CASE WHEN choice.id IS NULL THEN h.account_id=h.display_account_id
  ELSE h.account_id=choice.source_account_id AND h.binding_id IS NOT DISTINCT FROM choice.binding_id
   AND ROW(origin.source_workspace_id,origin.currency,origin.currency_exponent,origin.account_type)
    IS NOT DISTINCT FROM ROW(target.source_workspace_id,target.currency,target.currency_exponent,target.account_type)
   AND (origin.ownership='unknown' OR target.ownership='unknown' OR origin.ownership=target.ownership) END AS source_current
 FROM history h JOIN app.accounts origin ON origin.tenant_id=h.tenant_id AND origin.id=h.account_id
 JOIN app.accounts target ON target.tenant_id=h.tenant_id AND target.id=h.display_account_id
 LEFT JOIN LATERAL (
  SELECT c.* FROM app.balance_source_choices c WHERE c.tenant_id=h.tenant_id AND c.account_id=h.display_account_id
   ORDER BY c.revision DESC LIMIT 1
 ) choice ON true;
GRANT SELECT ON app.balance_history TO fincopilot_app;
"""
