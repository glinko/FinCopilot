"""Private current-generation bounded Mock history evidence; no hosted capability."""

from alembic import op

revision = "p213_0035"
down_revision = "p204_0034"
branch_labels = None
depends_on = None


COMMIT_SIGNATURE = "sync_commit(uuid,uuid,uuid,uuid,integer,jsonb,bytea,text,text,boolean)"


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(PRODUCER)
    op.execute(READER)
    op.execute(SERIALIZATION)
    op.execute(PRIVACY)
    op.execute("ALTER TABLE app.analytics_history_heads ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE app.analytics_history_heads FORCE ROW LEVEL SECURITY")
    op.execute("REVOKE ALL ON app.analytics_history_heads FROM PUBLIC,fincopilot_app")
    op.execute(
        "CREATE POLICY maintenance ON app.analytics_history_heads TO fincopilot_migrator "
        "USING(true) WITH CHECK(true)"
    )
    for signature in (
        "analytics_history_new_run()",
        "analytics_history_changed()",
        "analytics_history_valid(jsonb)",
        "analytics_history_inventory(uuid,uuid,jsonb)",
        "account_discover_pre_history(text,uuid,text,text)",
        "enrichment_configure_pre_history(uuid,uuid,integer,boolean,uuid)",
        "finance_import_pre_history(uuid,uuid,text,integer,jsonb)",
        "sync_schedule_pre_history(uuid,uuid,text,uuid)",
        "demo_reset_pre_history(uuid,text)",
        "demo_reset_batch_pre_history(uuid,text)",
        "privacy_export_rows_pre_coverage(uuid,uuid,uuid,integer,text)",
        "privacy_export_rows(uuid,uuid,uuid,integer,text)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
    op.execute("REVOKE ALL ON FUNCTION app.analytics_history_evidence(uuid) FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION app.analytics_history_evidence(uuid) TO fincopilot_app")
    for signature in (
        "account_discover(text,uuid,text,text)",
        "enrichment_configure(uuid,uuid,integer,boolean,uuid)",
        "finance_import(uuid,uuid,text,integer,jsonb)",
        "sync_schedule(uuid,uuid,text,uuid)",
        "demo_reset(uuid,text)",
        "demo_reset_batch(uuid,text)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")
    for signature in (
        "sync_seed_pre_history(uuid,uuid,text)",
        "sync_seed(uuid,uuid,text)",
        "incremental_poll_pre_history(uuid,uuid)",
        "incremental_poll(uuid,uuid)",
        "privacy_erase_pre_coverage(uuid,uuid,uuid,uuid)",
        "privacy_erase(uuid,uuid,uuid,uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION worker.{signature} FROM PUBLIC,fincopilot_app")
    op.execute(
        "REVOKE ALL ON FUNCTION worker.sync_commit_pre_coverage"
        "(uuid,uuid,uuid,uuid,integer,jsonb,bytea,text,text,boolean) FROM PUBLIC,fincopilot_app"
    )
    op.execute(f"REVOKE ALL ON FUNCTION worker.{COMMIT_SIGNATURE} FROM PUBLIC,fincopilot_app")
    op.execute(
        "DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN "
        "REVOKE ALL ON app.analytics_history_heads FROM fincopilot_worker; "
        "REVOKE ALL ON FUNCTION worker.sync_seed_pre_history(uuid,uuid,text),"
        "worker.incremental_poll_pre_history(uuid,uuid),"
        "worker.privacy_erase_pre_coverage(uuid,uuid,uuid,uuid) FROM fincopilot_worker; "
        "GRANT EXECUTE ON FUNCTION worker.sync_seed(uuid,uuid,text),"
        "worker.incremental_poll(uuid,uuid),"
        "worker.privacy_erase(uuid,uuid,uuid,uuid) TO fincopilot_worker; "
        "REVOKE ALL ON FUNCTION worker.sync_commit_pre_coverage"
        "(uuid,uuid,uuid,uuid,integer,jsonb,bytea,text,text,boolean) FROM fincopilot_worker; "
        f"GRANT EXECUTE ON FUNCTION worker.{COMMIT_SIGNATURE} TO fincopilot_worker; "
        "END IF; END $$;"
    )


def downgrade() -> None:
    raise RuntimeError("Coverage evidence requires forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.analytics_history_heads (
 tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,binding_id uuid NOT NULL,run_id uuid NOT NULL,
 generation bigint NOT NULL DEFAULT 1 CHECK(generation>0),
 page_revision integer NOT NULL DEFAULT 0 CHECK(page_revision>=0),
 state text NOT NULL DEFAULT 'unknown' CHECK(state IN ('unknown','partial','complete')),
 reason text NOT NULL DEFAULT 'new_acquisition' CHECK(reason IN
  ('new_acquisition','unattested','acquiring','inconsistent','normalization_issues','inventory_gap','verified','source_changed')),
 consistent boolean NOT NULL DEFAULT true,attestation jsonb,source_proof jsonb,
 account_ids uuid[] NOT NULL DEFAULT '{}',
 PRIMARY KEY(tenant_id,binding_id),UNIQUE(tenant_id,run_id),
 FOREIGN KEY(tenant_id,workspace_id,binding_id) REFERENCES app.provider_source_bindings(tenant_id,workspace_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,binding_id,run_id) REFERENCES app.sync_runs(tenant_id,binding_id,id) ON DELETE CASCADE,
 CHECK(cardinality(account_ids)<=100),
 CHECK(attestation IS NULL OR (jsonb_typeof(attestation)='object' AND octet_length(attestation::text)<=32768)),
 CHECK(source_proof IS NULL OR (jsonb_typeof(source_proof)='object' AND octet_length(source_proof::text)<=32768))
);
CREATE FUNCTION app.analytics_history_new_run() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 IF NEW.kind IN ('initial','historical','incremental') THEN
  INSERT INTO app.analytics_history_heads(tenant_id,workspace_id,binding_id,run_id)
   VALUES(NEW.tenant_id,NEW.workspace_id,NEW.binding_id,NEW.id)
   ON CONFLICT(tenant_id,binding_id) DO UPDATE SET run_id=EXCLUDED.run_id,
    generation=app.analytics_history_heads.generation+1,page_revision=0,state='unknown',reason='new_acquisition',
    consistent=true,attestation=NULL,source_proof=NULL,account_ids='{}';
 END IF;
 RETURN NEW;END $$;
CREATE TRIGGER analytics_history_new_run AFTER INSERT ON app.sync_runs
 FOR EACH ROW EXECUTE FUNCTION app.analytics_history_new_run();

CREATE FUNCTION app.analytics_history_changed() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE data jsonb;ids uuid[];tenant uuid;account uuid;BEGIN
 IF TG_OP='DELETE' THEN data=to_jsonb(OLD);ELSE data=to_jsonb(NEW);END IF;
 tenant=(data->>'tenant_id')::uuid;
 IF TG_TABLE_NAME='transaction_versions' THEN
  SELECT t.account_id INTO account FROM app.transactions t WHERE t.tenant_id=tenant AND t.id=(data->>'transaction_id')::uuid;
  ids=ARRAY[account];
 ELSIF TG_TABLE_NAME='transactions' THEN
  IF TG_OP='UPDATE' AND NEW.source_revision=OLD.source_revision THEN RETURN NEW;END IF;
  ids=ARRAY[(data->>'account_id')::uuid];
 ELSIF TG_TABLE_NAME IN ('reconciliation_source_choices','provider_route_revisions','account_external_refs') THEN
  ids=ARRAY[(data->>'account_id')::uuid];
 ELSIF TG_TABLE_NAME='reconciliation_account_links' THEN
  ids=ARRAY[(data->>'account_id')::uuid,(data->>'canonical_account_id')::uuid];
 ELSE
  SELECT array_agg(DISTINCT t.account_id) INTO ids FROM app.transactions t WHERE t.tenant_id=tenant
   AND t.id=ANY(ARRAY[(data->>'transaction_id')::uuid,(data->>'canonical_transaction_id')::uuid]);
 END IF;
 UPDATE app.analytics_history_heads h SET consistent=false,state='unknown',reason='source_changed',generation=h.generation+1
  WHERE h.tenant_id=tenant AND (h.account_ids && ids OR EXISTS(
   SELECT 1 FROM app.account_external_refs f WHERE f.tenant_id=tenant AND f.binding_id=h.binding_id AND f.account_id=ANY(ids)));
 IF TG_OP='DELETE' THEN RETURN OLD;ELSE RETURN NEW;END IF;END $$;
CREATE TRIGGER analytics_history_transaction AFTER INSERT OR UPDATE OF source_revision OR DELETE ON app.transactions
 FOR EACH ROW EXECUTE FUNCTION app.analytics_history_changed();
CREATE TRIGGER analytics_history_version AFTER INSERT OR DELETE ON app.transaction_versions
 FOR EACH ROW EXECUTE FUNCTION app.analytics_history_changed();
CREATE TRIGGER analytics_history_source_choice AFTER INSERT OR DELETE ON app.reconciliation_source_choices
 FOR EACH ROW EXECUTE FUNCTION app.analytics_history_changed();
CREATE TRIGGER analytics_history_route AFTER INSERT OR DELETE ON app.provider_route_revisions
 FOR EACH ROW EXECUTE FUNCTION app.analytics_history_changed();
CREATE TRIGGER analytics_history_mapping AFTER INSERT OR DELETE ON app.account_external_refs
 FOR EACH ROW EXECUTE FUNCTION app.analytics_history_changed();
CREATE TRIGGER analytics_history_account_link AFTER INSERT OR DELETE ON app.reconciliation_account_links
 FOR EACH ROW EXECUTE FUNCTION app.analytics_history_changed();
CREATE TRIGGER analytics_history_transaction_link AFTER INSERT OR DELETE ON app.reconciliation_transaction_links
 FOR EACH ROW EXECUTE FUNCTION app.analytics_history_changed();
"""


PRODUCER = r"""
CREATE FUNCTION app.analytics_history_valid(p jsonb) RETURNS boolean LANGUAGE plpgsql IMMUTABLE
 SET search_path=pg_catalog AS $$ DECLARE item jsonb;total integer=0;BEGIN
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR octet_length(p::text)>32768
  OR p->>'origin' IS DISTINCT FROM 'mock-bounded-snapshot-v1'
  OR p->>'snapshot_digest' IS NULL OR p->>'snapshot_digest'!~'^[0-9a-f]{64}$'
  OR p->>'manifest_digest' IS NULL OR p->>'manifest_digest'!~'^[0-9a-f]{64}$'
  OR p->>'start' IS NULL OR p->>'start'!~'^\d{4}-\d{2}-\d{2}$'
  OR p->>'end_exclusive' IS NULL OR p->>'end_exclusive'!~'^\d{4}-\d{2}-\d{2}$'
  OR p->>'observed_at' IS NULL OR p->>'observed_at'!~'(Z|[+-]\d{2}:\d{2})$'
  OR jsonb_typeof(p->'account_counts') IS DISTINCT FROM 'array' THEN RETURN false;END IF;
 IF (SELECT count(*) FROM jsonb_object_keys(p))<>7 OR jsonb_array_length(p->'account_counts') NOT BETWEEN 1 AND 100
  OR (p->>'end_exclusive')::date<=(p->>'start')::date
  OR (p->>'end_exclusive')::date-(p->>'start')::date>3660
  OR (p->>'end_exclusive')::date>((p->>'observed_at')::timestamptz AT TIME ZONE 'UTC')::date+1
  OR NOT isfinite((p->>'observed_at')::timestamptz) THEN RETURN false;END IF;
 FOR item IN SELECT value FROM jsonb_array_elements(p->'account_counts') LOOP
  IF jsonb_typeof(item) IS DISTINCT FROM 'object' OR (SELECT count(*) FROM jsonb_object_keys(item))<>2
   OR jsonb_typeof(item->'external_id') IS DISTINCT FROM 'string'
   OR length(item->>'external_id') NOT BETWEEN 1 AND 128
   OR jsonb_typeof(item->'records') IS DISTINCT FROM 'number' OR item->>'records'!~'^[0-9]{1,3}$'
   OR (item->>'records')::integer>100 THEN RETURN false;END IF;
  total=total+(item->>'records')::integer;
 END LOOP;
 RETURN total<=100 AND (SELECT count(DISTINCT value->>'external_id') FROM jsonb_array_elements(p->'account_counts'))
  =jsonb_array_length(p->'account_counts');
 EXCEPTION WHEN data_exception THEN RETURN false;
END $$;

-- At most100 declared source rows; inspect bounded canonical candidate windows
-- before versions/observations. Extra facts remain stored and make proof partial.
CREATE FUNCTION app.analytics_history_inventory(p_tenant uuid,p_run uuid,p jsonb) RETURNS boolean
 LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.sync_runs;f record;expected integer;actual integer;bad integer;total integer=0;BEGIN
 SELECT * INTO r FROM app.sync_runs WHERE tenant_id=p_tenant AND id=p_run;
 IF NOT FOUND OR NOT app.analytics_history_valid(p) THEN RETURN false;END IF;
 IF (SELECT count(*) FROM app.account_external_refs WHERE tenant_id=p_tenant AND binding_id=r.binding_id)
  <>jsonb_array_length(p->'account_counts') THEN RETURN false;END IF;
 FOR f IN SELECT account_id,external_id FROM app.account_external_refs WHERE tenant_id=p_tenant AND binding_id=r.binding_id LOOP
  SELECT (value->>'records')::integer INTO expected FROM jsonb_array_elements(p->'account_counts') WHERE value->>'external_id'=f.external_id;
  IF expected IS NULL THEN RETURN false;END IF;
  WITH candidates AS MATERIALIZED (
   SELECT t.id,t.source_revision FROM app.transactions t WHERE t.tenant_id=p_tenant AND t.account_id=f.account_id
    AND t.source_workspace_id=r.workspace_id ORDER BY t.external_id LIMIT expected+1
  ) SELECT count(*),count(*) FILTER(WHERE v.transaction_id IS NULL OR v.status NOT IN ('posted','pending')
    OR v.transaction_date<(p->>'start')::date OR v.transaction_date>=(p->>'end_exclusive')::date
    OR NOT EXISTS(SELECT 1 FROM app.sync_observations o WHERE o.run_id=p_run AND o.tenant_id=p_tenant
      AND o.transaction_id=c.id AND o.source_revision=c.source_revision)) INTO actual,bad
   FROM candidates c LEFT JOIN app.transaction_versions v ON v.tenant_id=p_tenant AND v.transaction_id=c.id
    AND v.revision=c.source_revision AND v.source_workspace_id=r.workspace_id;
  IF actual<>expected OR bad<>0 THEN RETURN false;END IF;
  total=total+actual;
 END LOOP;
 RETURN total=(SELECT accepted_count FROM app.sync_work WHERE tenant_id=p_tenant AND run_id=p_run)
  AND total=(SELECT count(*) FROM app.sync_observations WHERE tenant_id=p_tenant AND run_id=p_run);
END $$;

ALTER FUNCTION worker.sync_commit(uuid,uuid,uuid,uuid,integer,jsonb,bytea,text,text,boolean) RENAME TO sync_commit_pre_coverage;
CREATE FUNCTION worker.sync_commit(p_principal uuid,p_tenant uuid,p_run uuid,p_lease uuid,p_revision integer,
 p_page jsonb,p_cursor bytea,p_request_digest text,p_next_digest text,p_exhausted boolean) RETURNS text
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE w app.sync_work;h app.analytics_history_heads;b app.provider_source_bindings;cfg app.provider_configurations;
 result text;att jsonb;valid boolean;prior boolean;candidate jsonb;ids uuid[];next_state text;next_reason text;BEGIN
 -- Validate the exact registered worker before taking the tenant mutex. The
 -- unchanged chain below still revalidates current run/lease/source authority.
 PERFORM worker.sync_poll_principal(p_principal,p_tenant);
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 w=worker.sync_access(p_principal,p_tenant,p_run);
 INSERT INTO app.analytics_history_heads(tenant_id,workspace_id,binding_id,run_id)
  SELECT tenant_id,workspace_id,binding_id,id FROM app.sync_runs WHERE tenant_id=p_tenant AND id=p_run
   AND kind IN ('initial','historical','incremental') ON CONFLICT DO NOTHING;
 SELECT * INTO h FROM app.analytics_history_heads WHERE tenant_id=p_tenant AND binding_id=w.binding_id FOR UPDATE;
 prior=COALESCE(h.consistent,false);
 att=p_page->'history_attestation';valid=app.analytics_history_valid(att);
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=w.binding_id;
 SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=p_tenant AND id=b.configuration_id;
 valid=valid AND cfg.adapter='mock' AND cfg.environment='synthetic';
 IF h.page_revision=0 AND p_revision=0 THEN candidate=CASE WHEN valid THEN att ELSE NULL END;
 ELSE candidate=h.attestation;valid=valid AND candidate IS NOT NULL AND candidate=att AND h.page_revision=p_revision;END IF;
 -- This exact call retains all current source/lease/normalization/checkpoint/
 -- reconciliation/budget behavior. Any failure rolls back proof updates too.
 result=worker.sync_commit_pre_coverage(p_principal,p_tenant,p_run,p_lease,p_revision,p_page,p_cursor,p_request_digest,p_next_digest,p_exhausted);
 IF h.run_id IS DISTINCT FROM p_run THEN RETURN result;END IF;
 SELECT * INTO w FROM app.sync_work WHERE tenant_id=p_tenant AND run_id=p_run;
 SELECT array_agg(account_id ORDER BY account_id) INTO ids FROM app.account_external_refs WHERE tenant_id=p_tenant AND binding_id=w.binding_id;
 next_state='unknown';next_reason='unattested';
 IF candidate IS NOT NULL THEN
  next_state='partial';next_reason='acquiring';
  IF NOT prior OR NOT COALESCE(valid,false) THEN next_reason='inconsistent';
  ELSIF w.issue_count<>0 THEN next_reason='normalization_issues';
  ELSIF w.exhausted THEN
   IF w.accepted_count<=100 AND app.analytics_history_inventory(p_tenant,p_run,candidate) THEN
    next_state='complete';next_reason='verified';
   ELSE next_reason='inventory_gap';END IF;
  END IF;
 END IF;
 -- Own atomic source writes caused invalidation triggers. Only restore the
 -- pre-page consistency bit; a mutation between pages remains invalid forever.
 UPDATE app.analytics_history_heads SET page_revision=w.page_revision,consistent=prior AND COALESCE(valid,false),
  attestation=candidate,source_proof=w.source_proof,account_ids=COALESCE(ids,'{}'),state=next_state,reason=next_reason,generation=generation+1
  WHERE tenant_id=p_tenant AND binding_id=w.binding_id AND run_id=p_run;
 RETURN result;END $$;
"""


READER = r"""
CREATE FUNCTION app.analytics_history_evidence(p_account uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE tenant uuid=app.current_tenant_id();a app.accounts;binding uuid;h app.analytics_history_heads;proof jsonb;
 state text='unknown';reason text='no_acquisition';revision text;BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||tenant::text,0));
 SELECT * INTO a FROM app.accounts WHERE tenant_id=tenant AND id=p_account;
 IF NOT FOUND THEN RAISE EXCEPTION 'History access denied' USING ERRCODE='42501';END IF;
 PERFORM app.analytics_owner_authority(ARRAY[a.source_workspace_id]);
 IF EXISTS(SELECT 1 FROM app.reconciliation_excluded(tenant,ARRAY[a.source_workspace_id],'account') excluded WHERE excluded=p_account) THEN
  RAISE EXCEPTION 'History account is not canonical' USING ERRCODE='42501';END IF;
 SELECT choice.binding_id INTO binding FROM app.reconciliation_source_choices choice WHERE choice.tenant_id=tenant AND choice.account_id=p_account ORDER BY choice.revision DESC LIMIT 1;
 IF NOT FOUND THEN
  SELECT route.transactions_binding_id INTO binding FROM app.provider_route_revisions route WHERE route.tenant_id=tenant AND route.account_id=p_account ORDER BY route.revision DESC LIMIT 1;
 END IF;
 IF binding IS NULL THEN
  SELECT CASE WHEN count(*)=1 THEN min(binding_id::text)::uuid ELSE NULL END INTO binding FROM app.account_external_refs WHERE tenant_id=tenant AND account_id=p_account;
 END IF;
 IF binding IS NOT NULL THEN
  BEGIN proof=app.sync_source_lock(tenant,binding);EXCEPTION WHEN insufficient_privilege THEN proof=NULL;END;
  SELECT * INTO h FROM app.analytics_history_heads WHERE tenant_id=tenant AND binding_id=binding FOR SHARE;
  IF FOUND THEN
   reason='source_changed';
   IF proof IS NOT NULL AND proof=h.source_proof AND p_account=ANY(h.account_ids) THEN
    state=h.state;reason=h.reason;
    IF NOT h.consistent THEN state='unknown';reason='source_changed';END IF;
    IF state='complete' AND NOT EXISTS(SELECT 1 FROM app.sync_runs WHERE tenant_id=tenant AND id=h.run_id AND status='complete') THEN
     state='unknown';reason='new_acquisition';END IF;
   END IF;
  END IF;
 END IF;
 revision=encode(sha256(convert_to(jsonb_build_array(p_account,binding,h.generation,h.run_id,h.source_proof,proof,state,reason)::text,'UTF8')),'hex');
 RETURN jsonb_build_object('state',state,'reason',reason,'generation',COALESCE(h.generation,0),'revision',revision,
  'origin',CASE WHEN state IN ('partial','complete') THEN h.attestation->'origin' ELSE NULL END,
  'start',CASE WHEN state IN ('partial','complete') THEN h.attestation->'start' ELSE NULL END,
  'end_exclusive',CASE WHEN state IN ('partial','complete') THEN h.attestation->'end_exclusive' ELSE NULL END,
  'observed_at',CASE WHEN state IN ('partial','complete') THEN h.attestation->'observed_at' ELSE NULL END);
END $$;
"""


PRIVACY = r"""
-- Wrap the immediate0034 economic wrapper, preserving its section7 keysets and
-- every section/cursor. Add only captured minimal metadata to existing accounts.
ALTER FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) RENAME TO privacy_export_rows_pre_coverage;
CREATE FUNCTION app.privacy_export_rows(p_tenant uuid,p_actor uuid,p_workspace uuid,p_section integer,p_cursor text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE page jsonb;item jsonb;coverage jsonb;result jsonb='[]';BEGIN
 page=app.privacy_export_rows_pre_coverage(p_tenant,p_actor,p_workspace,p_section,p_cursor);
 IF p_section<>0 THEN RETURN page;END IF;
 FOR item IN SELECT value FROM jsonb_array_elements(page) LOOP
  SELECT jsonb_build_object('state_at_capture',h.state,'reason_at_capture',h.reason,'generation',h.generation,
   'origin',h.attestation->'origin','start',h.attestation->'start','end_exclusive',h.attestation->'end_exclusive',
   'observed_at',h.attestation->'observed_at') INTO coverage FROM app.analytics_history_heads h
   WHERE h.tenant_id=p_tenant AND h.workspace_id=p_workspace AND (item->>'key')::uuid=ANY(h.account_ids)
   ORDER BY h.binding_id LIMIT 1;
  result=result||jsonb_build_array(CASE WHEN coverage IS NULL THEN item
   ELSE jsonb_set(item,'{value,history_evidence_capture}',coverage,true) END);
 END LOOP;
 RETURN result;END $$;
"""


# Use the existing tenant mutex before any normal source-row -> head path.
# Private aliases preserve the immediate predecessor's guards and financial CAS.
SERIALIZATION = r"""
ALTER FUNCTION app.account_discover(text,uuid,text,text) RENAME TO account_discover_pre_history;
CREATE FUNCTION app.account_discover(p_issuer text,p_id uuid,p_nonce text,p_browser text)
 RETURNS TABLE(stage_id uuid,account_id uuid,state text) LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 RETURN QUERY SELECT * FROM app.account_discover_pre_history(p_issuer,p_id,p_nonce,p_browser);
END $$;
ALTER FUNCTION app.enrichment_configure(uuid,uuid,integer,boolean,uuid) RENAME TO enrichment_configure_pre_history;
CREATE FUNCTION app.enrichment_configure(p_binding uuid,p_account uuid,p_expected integer,p_enabled boolean,p_key uuid)
 RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 RETURN app.enrichment_configure_pre_history(p_binding,p_account,p_expected,p_enabled,p_key);
END $$;
ALTER FUNCTION app.finance_import(uuid,uuid,text,integer,jsonb) RENAME TO finance_import_pre_history;
CREATE FUNCTION app.finance_import(p_workspace uuid,p_account uuid,p_external text,p_expected integer,p_data jsonb) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 RETURN app.finance_import_pre_history(p_workspace,p_account,p_external,p_expected,p_data);
END $$;
ALTER FUNCTION app.sync_schedule(uuid,uuid,text,uuid) RENAME TO sync_schedule_pre_history;
CREATE FUNCTION app.sync_schedule(p_binding uuid,p_principal uuid,p_kind text,p_key uuid) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 RETURN app.sync_schedule_pre_history(p_binding,p_principal,p_kind,p_key);
END $$;
ALTER FUNCTION worker.sync_seed(uuid,uuid,text) RENAME TO sync_seed_pre_history;
CREATE FUNCTION worker.sync_seed(p_principal uuid,p_tenant uuid,p_kind text) RETURNS integer
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM worker.sync_poll_principal(p_principal,p_tenant);
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 RETURN worker.sync_seed_pre_history(p_principal,p_tenant,p_kind);
END $$;
ALTER FUNCTION worker.incremental_poll(uuid,uuid) RENAME TO incremental_poll_pre_history;
CREATE FUNCTION worker.incremental_poll(p_principal uuid,p_tenant uuid) RETURNS integer
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM worker.sync_poll_principal(p_principal,p_tenant);
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 RETURN worker.incremental_poll_pre_history(p_principal,p_tenant);
END $$;
ALTER FUNCTION app.demo_reset(uuid,text) RENAME TO demo_reset_pre_history;
CREATE FUNCTION app.demo_reset(p_id uuid,p_instance text) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM app.demo_reset_pre_history(p_id,p_instance);
END $$;
ALTER FUNCTION app.demo_reset_batch(uuid,text) RENAME TO demo_reset_batch_pre_history;
CREATE FUNCTION app.demo_reset_batch(p_id uuid,p_instance text) RETURNS integer
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 RETURN app.demo_reset_batch_pre_history(p_id,p_instance);
END $$;
ALTER FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) RENAME TO privacy_erase_pre_coverage;
CREATE FUNCTION worker.privacy_erase(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE claim jsonb;BEGIN
 -- This fixed verified privacy job path retains its independent authority and
 -- budgets: financial_data consent and provider spend limits are never required.
 claim=worker.privacy_claim(p_principal,p_tenant,p_id,p_claim);
 IF claim ? 'terminal' THEN RETURN claim;END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 RETURN worker.privacy_erase_pre_coverage(p_principal,p_tenant,p_id,p_claim);
END $$;
"""
