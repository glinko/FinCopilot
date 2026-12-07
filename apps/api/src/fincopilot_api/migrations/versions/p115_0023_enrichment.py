"""Scoped embedded enrichment routes, immutable observations and notification."""

from alembic import op

revision = "p115_0023"
down_revision = "p114_0022"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(FUNCTIONS)
    for signature in (
        "enrichment_configure(uuid,uuid,integer,boolean,uuid)",
        "enrichment_prepare(uuid,uuid)",
        "enrichment_commit(uuid,uuid,jsonb,jsonb,timestamptz)",
        "enrichment_history(uuid,integer,integer)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Enrichment history requires forward repair or protected restore")


SCHEMA = r"""
ALTER TABLE app.sync_runs DROP CONSTRAINT sync_runs_kind_check;
ALTER TABLE app.sync_runs ADD CHECK(kind IN ('initial','historical','incremental','balances','enrichment'));
ALTER TABLE app.transaction_enrichments DROP CONSTRAINT transaction_enrichments_status_check;
ALTER TABLE app.transaction_enrichments ADD CHECK(status IN ('pending','partial','complete','not_applicable','failed','unsupported'));
ALTER TABLE app.transaction_enrichments
 ADD COLUMN canonical_transaction_id uuid,
 ADD COLUMN canonical_revision integer CHECK(canonical_revision>0),
 ADD COLUMN run_id uuid,
 ADD COLUMN record_digest text CHECK(record_digest ~ '^[a-f0-9]{64}$'),
 ADD COLUMN recurring boolean,
 ADD COLUMN tags jsonb CHECK(tags IS NULL OR (jsonb_typeof(tags)='array' AND jsonb_array_length(tags)<=100)),
 ADD COLUMN retrieved_at timestamptz,
 ADD COLUMN failure_code text,
 ADD COLUMN scope_proof jsonb,
 ADD FOREIGN KEY(tenant_id,workspace_id,canonical_transaction_id,canonical_revision)
  REFERENCES app.transaction_versions(tenant_id,source_workspace_id,transaction_id,revision),
 ADD FOREIGN KEY(tenant_id,binding_id,run_id) REFERENCES app.sync_runs(tenant_id,binding_id,id),
 ADD CHECK(record_digest IS NULL OR (canonical_transaction_id IS NOT NULL AND canonical_revision IS NOT NULL
  AND run_id IS NOT NULL AND retrieved_at IS NOT NULL AND scope_proof IS NOT NULL));
CREATE UNIQUE INDEX enrichment_record_identity ON app.transaction_enrichments(tenant_id,binding_id,record_digest) WHERE record_digest IS NOT NULL;
CREATE INDEX enrichment_canonical_version ON app.transaction_enrichments(tenant_id,canonical_transaction_id,canonical_revision);
CREATE TABLE app.enrichment_route_requests (
 tenant_id uuid NOT NULL,request_id uuid NOT NULL, binding_id uuid NOT NULL,account_id uuid NOT NULL,
 expected_revision integer NOT NULL,enabled boolean NOT NULL,route_id uuid NOT NULL,
 source_proof jsonb NOT NULL,actor_id uuid NOT NULL,recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,request_id),FOREIGN KEY(tenant_id) REFERENCES app.tenants(id),
 FOREIGN KEY(route_id) REFERENCES app.provider_route_revisions(id)
);
ALTER TABLE app.enrichment_route_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.enrichment_route_requests FORCE ROW LEVEL SECURITY;
CREATE POLICY migration_maintenance ON app.enrichment_route_requests TO fincopilot_migrator USING(true) WITH CHECK(true);
REVOKE ALL ON app.enrichment_route_requests FROM PUBLIC,fincopilot_app;
CREATE TRIGGER provider_append_only BEFORE UPDATE ON app.enrichment_route_requests FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();
"""

FUNCTIONS = r"""
CREATE FUNCTION app.enrichment_configure(p_binding uuid,p_account uuid,p_expected integer,p_enabled boolean,p_key uuid)
 RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb; b app.provider_source_bindings; r app.provider_route_revisions;
 old app.enrichment_route_requests; result uuid;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('enrichment-route:'||app.current_tenant_id()::text,0));
 proof=app.sync_source_lock(app.current_tenant_id(),p_binding);
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=app.current_tenant_id() AND id=p_binding;
 IF p_expected IS NULL OR p_expected<0 OR p_expected>=2147483647 OR p_enabled IS NULL OR p_key IS NULL
  OR NOT EXISTS(SELECT 1 FROM app.account_external_refs WHERE tenant_id=b.tenant_id AND binding_id=b.id AND account_id=p_account) THEN
  RAISE EXCEPTION 'Enrichment route denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO old FROM app.enrichment_route_requests WHERE tenant_id=b.tenant_id AND request_id=p_key;
 IF FOUND THEN
  IF ROW(old.binding_id,old.account_id,old.expected_revision,old.enabled) IS DISTINCT FROM ROW(p_binding,p_account,p_expected,p_enabled)
   THEN RAISE EXCEPTION 'Enrichment route conflict' USING ERRCODE='40001'; END IF;
  IF old.source_proof IS DISTINCT FROM proof THEN RAISE EXCEPTION 'Stale enrichment route' USING ERRCODE='42501'; END IF;
  RETURN old.route_id;
 END IF;
 SELECT * INTO r FROM app.provider_route_revisions WHERE tenant_id=b.tenant_id AND account_id=p_account ORDER BY revision DESC LIMIT 1;
 IF COALESCE(r.revision,0)<>p_expected THEN RAISE EXCEPTION 'Enrichment route conflict' USING ERRCODE='40001'; END IF;
 INSERT INTO app.provider_route_revisions(tenant_id,workspace_id,binding_id,account_id,revision,
  accounts_binding_id,balances_binding_id,transactions_binding_id,enrichment_binding_id,enrichment_configuration_id,
  enrichment_mode,external_processing_approved,upstream_enrichment_enabled)
 VALUES(b.tenant_id,b.workspace_id,b.id,p_account,p_expected+1,COALESCE(r.accounts_binding_id,b.id),
  COALESCE(r.balances_binding_id,b.id),COALESCE(r.transactions_binding_id,b.id),
  CASE WHEN p_enabled THEN b.id ELSE NULL END,CASE WHEN p_enabled THEN b.configuration_id ELSE NULL END,
  CASE WHEN p_enabled THEN 'embedded' ELSE 'none' END,false,NULL) RETURNING id INTO result;
 INSERT INTO app.enrichment_route_requests(tenant_id,request_id,binding_id,account_id,expected_revision,enabled,route_id,source_proof,actor_id)
 VALUES(b.tenant_id,p_key,b.id,p_account,p_expected,p_enabled,result,proof,app.tenant_actor_id());
 RETURN result;
END $$;

CREATE FUNCTION app.enrichment_prepare(p_binding uuid,p_target uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb; canonical_proof jsonb; b app.provider_source_bindings; cfg app.provider_configurations;
 p app.provider_profiles; f app.transaction_external_refs; t app.transactions; source app.transactions;
 v app.transaction_versions; sv app.transaction_versions; route app.provider_route_revisions;
 link app.reconciliation_transaction_links; account_link app.reconciliation_account_links; bank jsonb; result jsonb;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM pg_advisory_xact_lock(hashtextextended('enrichment-route:'||app.current_tenant_id()::text,0));
 proof=app.sync_source_lock(app.current_tenant_id(),p_binding);
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=app.current_tenant_id() AND id=p_binding;
 SELECT * INTO t FROM app.transactions WHERE tenant_id=b.tenant_id AND id=p_target AND source_workspace_id=b.workspace_id FOR SHARE;
 IF NOT FOUND OR NOT app.reconciliation_current(b.tenant_id,t.id,'transaction') THEN
  RAISE EXCEPTION 'Enrichment target denied' USING ERRCODE='42501'; END IF;
 IF (SELECT count(*) FROM app.reconciliation_transaction_links WHERE tenant_id=b.tenant_id AND binding_id=b.id AND canonical_transaction_id=t.id)>1 THEN
  RAISE EXCEPTION 'Ambiguous enrichment identity' USING ERRCODE='42501'; END IF;
 SELECT * INTO link FROM app.reconciliation_transaction_links WHERE tenant_id=b.tenant_id AND binding_id=b.id AND canonical_transaction_id=t.id;
 IF (SELECT count(*) FROM app.transaction_external_refs refs WHERE refs.tenant_id=b.tenant_id AND refs.binding_id=b.id
  AND (refs.transaction_id=t.id OR refs.transaction_id=link.transaction_id))<>1 THEN
  RAISE EXCEPTION 'Ambiguous enrichment source' USING ERRCODE='42501'; END IF;
 SELECT * INTO f FROM app.transaction_external_refs refs WHERE refs.tenant_id=b.tenant_id AND refs.binding_id=b.id
  AND (refs.transaction_id=t.id OR refs.transaction_id=link.transaction_id);
 SELECT * INTO source FROM app.transactions WHERE tenant_id=b.tenant_id AND id=f.transaction_id AND source_workspace_id=b.workspace_id FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Enrichment source denied' USING ERRCODE='42501'; END IF;
 canonical_proof=proof;
 IF source.id<>t.id THEN
  SELECT * INTO account_link FROM app.reconciliation_account_links WHERE tenant_id=b.tenant_id AND binding_id=b.id
   AND account_id=source.account_id AND canonical_account_id=t.account_id;
  IF NOT FOUND THEN RAISE EXCEPTION 'Enrichment identity denied' USING ERRCODE='42501'; END IF;
  canonical_proof=app.sync_source_lock(b.tenant_id,account_link.canonical_binding_id);
  IF account_link.source_proof IS DISTINCT FROM proof OR account_link.canonical_proof IS DISTINCT FROM canonical_proof THEN
   RAISE EXCEPTION 'Stale enrichment identity proof' USING ERRCODE='42501'; END IF;
 END IF;
 SELECT * INTO v FROM app.transaction_versions WHERE tenant_id=b.tenant_id AND transaction_id=t.id AND revision=t.source_revision;
 SELECT * INTO sv FROM app.transaction_versions WHERE tenant_id=b.tenant_id AND transaction_id=source.id AND revision=source.source_revision;
 IF v.revision IS NULL OR sv.revision IS NULL OR ROW(v.amount_minor,v.currency,v.currency_exponent,v.transaction_date,v.status)
  IS DISTINCT FROM ROW(sv.amount_minor,sv.currency,sv.currency_exponent,sv.transaction_date,sv.status) THEN
  RAISE EXCEPTION 'Enrichment bank versions differ' USING ERRCODE='40001'; END IF;
 SELECT * INTO route FROM app.provider_route_revisions WHERE tenant_id=b.tenant_id AND account_id=f.account_id ORDER BY revision DESC LIMIT 1;
 IF route.id IS NULL OR route.enrichment_mode<>'embedded' OR route.enrichment_binding_id IS DISTINCT FROM b.id
  OR route.enrichment_configuration_id IS DISTINCT FROM b.configuration_id THEN
  RAISE EXCEPTION 'Enrichment route disabled' USING ERRCODE='42501'; END IF;
 SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=b.tenant_id AND id=b.configuration_id;
 SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=b.tenant_id AND id=b.profile_id;
 bank=jsonb_build_object('amount_minor',v.amount_minor::text,'currency',v.currency,'currency_exponent',v.currency_exponent,
  'transaction_date',v.transaction_date,'status',v.status);
 result=jsonb_build_object('tenant',b.tenant_id,'binding',b.id,'adapter',cfg.adapter,'environment',cfg.environment,
  'configuration_ref',cfg.configuration_ref,'profile_id',p.external_id,'external_id',f.external_id,
  'external_account_id',(SELECT external_id FROM app.account_external_refs WHERE tenant_id=b.tenant_id AND binding_id=b.id AND account_id=f.account_id),
  'transaction',source.id,'canonical',t.id,'source_revision',source.source_revision,'canonical_revision',t.source_revision,
  'route_revision',route.revision,'facts',bank,
  'inventory',(SELECT jsonb_agg(jsonb_build_object('connection',z.external_connection_id,'account',refs.external_id) ORDER BY z.id,refs.account_id)
   FROM app.provider_source_bindings z JOIN app.account_external_refs refs ON refs.tenant_id=z.tenant_id AND refs.binding_id=z.id
   WHERE z.tenant_id=b.tenant_id AND z.profile_id=b.profile_id),
  'proof',jsonb_build_object('source',proof,'canonical_source',canonical_proof,'route',route.id,'mapping',link.id,
   'source_transaction',source.id,'canonical_transaction',t.id,'source_revision',source.source_revision,'canonical_revision',t.source_revision,
   'bank',encode(sha256(convert_to(bank::text,'UTF8')),'hex')));
 RETURN result;
END $$;

CREATE FUNCTION app.enrichment_commit(p_binding uuid,p_target uuid,p_proof jsonb,p_result jsonb,p_retrieved timestamptz)
 RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE scope jsonb; proof jsonb; b app.provider_source_bindings; r app.provider_route_revisions;
 cfg app.provider_configurations; selected_schema text; digest text; existing uuid; result uuid; run uuid; key uuid; next_revision integer;
 stage text; category text; recurring boolean; tags jsonb; observed timestamptz; reason text; moment timestamptz=clock_timestamp();
BEGIN
 scope=app.enrichment_prepare(p_binding,p_target);proof=scope->'proof';
 IF proof IS DISTINCT FROM p_proof THEN RAISE EXCEPTION 'Stale enrichment work' USING ERRCODE='42501'; END IF;
 IF p_result IS NULL OR jsonb_typeof(p_result)<>'object' OR octet_length(p_result::text)>32768 OR p_retrieved IS NULL OR NOT isfinite(p_retrieved)
  OR NOT (p_result ?& ARRAY['status','category','recurring','tags','observed_at','reason'])
  OR EXISTS(SELECT 1 FROM jsonb_object_keys(p_result) k WHERE k NOT IN ('status','category','recurring','tags','observed_at','reason')) THEN
  RAISE EXCEPTION 'Invalid enrichment result' USING ERRCODE='23514'; END IF;
 stage=p_result->>'status';category=p_result->>'category';reason=p_result->>'reason';tags=NULLIF(p_result->'tags','null'::jsonb);
 IF stage IS NULL OR stage NOT IN ('pending','partial','complete','not_applicable','unsupported','failed')
  OR jsonb_typeof(p_result->'category') NOT IN ('string','null')
  OR jsonb_typeof(p_result->'recurring') NOT IN ('boolean','null')
  OR (category IS NOT NULL AND (length(category)>255 OR btrim(category)='' OR category ~ '[[:cntrl:]]'))
  OR (tags IS NOT NULL AND (jsonb_typeof(tags)<>'array' OR jsonb_array_length(tags)>100)) THEN
  RAISE EXCEPTION 'Invalid enrichment fields' USING ERRCODE='23514'; END IF;
 IF tags IS NOT NULL AND EXISTS(SELECT 1 FROM jsonb_array_elements(tags) e WHERE jsonb_typeof(e)<>'string'
  OR length(e#>>'{}')>255 OR btrim(e#>>'{}')='' OR e#>>'{}' ~ '[[:cntrl:]]') THEN
  RAISE EXCEPTION 'Invalid enrichment tags' USING ERRCODE='23514'; END IF;
 recurring=(p_result->>'recurring')::boolean;
 IF p_result->>'observed_at' IS NOT NULL AND (p_result->>'observed_at') !~ '(Z|[+-][0-9]{2}:[0-9]{2})$' THEN
  RAISE EXCEPTION 'Invalid enrichment time' USING ERRCODE='23514'; END IF;
 observed=(p_result->>'observed_at')::timestamptz;
 IF observed IS NOT NULL AND NOT isfinite(observed) THEN RAISE EXCEPTION 'Invalid enrichment time' USING ERRCODE='23514'; END IF;
 IF stage IN ('partial','complete') THEN
  IF observed IS NULL OR (stage='complete') IS DISTINCT FROM (category IS NOT NULL AND recurring IS NOT NULL AND tags IS NOT NULL)
   THEN RAISE EXCEPTION 'Invalid enrichment coverage' USING ERRCODE='23514'; END IF;
 ELSIF category IS NOT NULL OR recurring IS NOT NULL OR tags IS NOT NULL OR (observed IS NOT NULL AND stage<>'pending') THEN
  RAISE EXCEPTION 'Unexpected enrichment fields' USING ERRCODE='23514';
 END IF;
 IF (stage='not_applicable') IS DISTINCT FROM (scope->'facts'->>'status'='removed') OR
  (reason IS NOT NULL AND reason NOT IN ('missing','schema_unsupported','provider_unavailable','provider_invalid','removed')) THEN
  RAISE EXCEPTION 'Invalid enrichment state' USING ERRCODE='23514'; END IF;
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=app.current_tenant_id() AND id=p_binding;
 SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=b.tenant_id AND id=b.configuration_id;
 SELECT * INTO r FROM app.provider_route_revisions WHERE id=(proof->>'route')::uuid;
 selected_schema=CASE WHEN cfg.adapter='quiltt' THEN 'quiltt/2026-04-01/fingoal-selected-v1' ELSE 'mock/enrichment-v1' END;
 digest=encode(sha256(convert_to(jsonb_build_array(b.id,cfg.id,cfg.adapter,cfg.environment,selected_schema,
  scope->'transaction',p_target,scope->'source_revision',scope->'canonical_revision',r.revision,
  stage,category,recurring,tags,extract(epoch FROM observed),reason)::text,'UTF8')),'hex');
 PERFORM pg_advisory_xact_lock(hashtextextended('enrichment:'||b.tenant_id::text||':'||b.id::text||':'||p_target::text,0));
 SELECT id INTO existing FROM app.transaction_enrichments WHERE tenant_id=b.tenant_id AND binding_id=b.id AND record_digest=digest;
 IF FOUND THEN RETURN existing; END IF;
 key=(substr(digest,1,8)||'-'||substr(digest,9,4)||'-'||substr(digest,13,4)||'-'||substr(digest,17,4)||'-'||substr(digest,21,12))::uuid;
 INSERT INTO app.sync_runs(tenant_id,workspace_id,binding_id,binding_generation,profile_generation,configuration_generation,
  consent_id,consent_revision,kind,status,idempotency_key,started_at,finished_at)
 VALUES(b.tenant_id,b.workspace_id,b.id,(proof->'source'->>'binding')::integer,(proof->'source'->>'profile')::integer,
  (proof->'source'->>'configuration')::integer,(proof->'source'->>'consent')::uuid,(proof->'source'->>'consent_revision')::integer,
  'enrichment',CASE WHEN stage='failed' THEN 'failed' ELSE 'complete' END,key,moment,moment) RETURNING id INTO run;
 SELECT COALESCE(max(result_revision),0)+1 INTO next_revision FROM app.transaction_enrichments
  WHERE tenant_id=b.tenant_id AND binding_id=b.id AND transaction_id=(scope->>'transaction')::uuid
   AND source_revision=(scope->>'source_revision')::integer AND route_revision=r.revision;
 INSERT INTO app.transaction_enrichments(tenant_id,workspace_id,binding_id,account_id,configuration_id,integration_ref,transaction_id,
  source_revision,route_revision,result_revision,schema_version,model_version,status,category,merchant_name,confidence,observed_at,
  canonical_transaction_id,canonical_revision,run_id,record_digest,recurring,tags,retrieved_at,failure_code,scope_proof)
 VALUES(b.tenant_id,b.workspace_id,b.id,r.account_id,b.configuration_id,CASE WHEN cfg.adapter='quiltt' THEN 'fingoal' ELSE 'mock' END,
  (scope->>'transaction')::uuid,(scope->>'source_revision')::integer,r.revision,next_revision,
  selected_schema,
  NULL,stage,category,NULL,NULL,observed,p_target,(scope->>'canonical_revision')::integer,run,digest,recurring,tags,p_retrieved,reason,proof)
 RETURNING id INTO result;
 INSERT INTO app.event_outbox(tenant_id,binding_id,run_id,event_type,idempotency_key)
 VALUES(b.tenant_id,b.id,run,'transaction.enrichment.updated',key);
 RETURN result;
END $$;

CREATE FUNCTION app.enrichment_history(p_target uuid,p_limit integer,p_offset integer) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.transactions; result jsonb; source_binding uuid;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM pg_advisory_xact_lock(hashtextextended('enrichment-route:'||app.current_tenant_id()::text,0));
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT * INTO t FROM app.transactions WHERE tenant_id=app.current_tenant_id() AND id=p_target;
 IF NOT FOUND OR p_limit IS NULL OR p_limit<1 OR p_limit>100 OR p_offset IS NULL OR p_offset<0 OR p_offset>10000
  OR NOT app.reconciliation_current(t.tenant_id,t.id,'transaction') THEN
  RAISE EXCEPTION 'Enrichment history denied' USING ERRCODE='42501'; END IF;
 PERFORM app.finance_require_owner(t.source_workspace_id);PERFORM app.privacy_require_consent(t.source_workspace_id,'financial_data');
 -- Canonical ownership never grants authority over another provider source.
 FOR source_binding IN SELECT DISTINCT e.binding_id FROM app.transaction_enrichments e
  WHERE e.tenant_id=t.tenant_id AND e.workspace_id=t.source_workspace_id
   AND COALESCE(e.canonical_transaction_id,e.transaction_id)=p_target ORDER BY e.binding_id LOOP
  PERFORM app.sync_source_lock(t.tenant_id,source_binding);
 END LOOP;
 SELECT COALESCE(jsonb_agg(value ORDER BY recorded_at DESC,id),'[]') INTO result FROM (
  SELECT e.id,e.recorded_at,jsonb_build_object('id',e.id,'transaction_id',p_target,'source_transaction_id',e.transaction_id,
   'source_revision',e.source_revision,'canonical_revision',COALESCE(e.canonical_revision,e.source_revision),
   'route_revision',e.route_revision,'result_revision',e.result_revision,'binding_id',e.binding_id,'provider',e.integration_ref,
   'schema_version',e.schema_version,'model_version',e.model_version,'status',e.status,'category',e.category,
   'merchant_name',e.merchant_name,'confidence',e.confidence,'recurring',e.recurring,'tags',e.tags,
   'observed_at',e.observed_at,'retrieved_at',e.retrieved_at,'recorded_at',e.recorded_at,'reason',e.failure_code,
   'matches_current_revision',COALESCE(e.canonical_revision,e.source_revision)=t.source_revision,
   'selected_route',e.route_revision=(SELECT max(revision) FROM app.provider_route_revisions WHERE tenant_id=e.tenant_id AND account_id=e.account_id),
   'source_alignment','unknown','completeness_scope','selected_fields') AS value
  FROM app.transaction_enrichments e WHERE e.tenant_id=t.tenant_id AND e.workspace_id=t.source_workspace_id
   AND COALESCE(e.canonical_transaction_id,e.transaction_id)=p_target ORDER BY e.recorded_at DESC,e.id LIMIT p_limit OFFSET p_offset
 ) rows;
 RETURN result;
END $$;
"""
