"""Authorized bounded initial/history work and atomic canonical page commits."""

from alembic import op

revision = "p111_0019"
down_revision = "p110_0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(IMPORT_GUARD)
    op.execute(SOURCE_LOCK)
    op.execute(FUNCTIONS)
    for name in ("sync_work", "sync_pages", "sync_observations", "sync_issues"):
        op.execute(f"ALTER TABLE app.{name} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{name} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{name} FROM PUBLIC,fincopilot_app")
        op.execute(
            f"CREATE POLICY maintenance ON app.{name} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
    for signature in (
        "sync_schedule(uuid,uuid,text,uuid)",
        "sync_status(uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")
    for signature in (
        "sync_claim(uuid,uuid,uuid)",
        "sync_commit(uuid,uuid,uuid,uuid,integer,jsonb,bytea,text,text,boolean)",
        "sync_failed(uuid,uuid,uuid,uuid,boolean,integer,text)",
        "sync_pending(uuid,uuid,text)",
        "sync_seed(uuid,uuid,text)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION worker.{signature} FROM PUBLIC,fincopilot_app")
        op.execute(
            "DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN "
            f"GRANT EXECUTE ON FUNCTION worker.{signature} TO fincopilot_worker; "
            "END IF; END $$;"
        )


def downgrade() -> None:
    raise RuntimeError("Sync history requires forward repair or protected restore")


SCHEMA = r"""
ALTER TABLE app.transactions DROP CONSTRAINT transactions_provider_check;
ALTER TABLE app.transactions ADD CONSTRAINT transactions_provider_check CHECK(provider IN ('mock','quiltt'));
CREATE TABLE app.sync_work (
 run_id uuid PRIMARY KEY, tenant_id uuid NOT NULL, binding_id uuid NOT NULL,
 connection_id uuid NOT NULL, actor_id uuid NOT NULL, principal_id uuid NOT NULL,
 source_proof jsonb NOT NULL, active boolean NOT NULL DEFAULT true,
 lease_id uuid, lease_until timestamptz, not_before timestamptz NOT NULL DEFAULT clock_timestamp(), page_revision integer NOT NULL DEFAULT 0 CHECK(page_revision>=0),
 attempts integer NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 5),
 accepted_count bigint NOT NULL DEFAULT 0 CHECK(accepted_count>=0),
 created_count bigint NOT NULL DEFAULT 0 CHECK(created_count>=0),
 issue_count bigint NOT NULL DEFAULT 0 CHECK(issue_count>=0),
 observed_from date, observed_through date, last_committed_at timestamptz,
 error_code text CHECK(error_code IN ('temporarily_unavailable','access_changed','invalid_page',
 'retry_exhausted','scope_changed','checkpoint_invalid','unknown_failure')),
 CHECK((observed_from IS NULL)=(observed_through IS NULL)),
 CHECK(observed_from IS NULL OR observed_through>=observed_from),
 exhausted boolean NOT NULL DEFAULT false,
 FOREIGN KEY(tenant_id,binding_id,run_id) REFERENCES app.sync_runs(tenant_id,binding_id,id),
 FOREIGN KEY(tenant_id,principal_id) REFERENCES worker.principals(tenant_id,id),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES app.tenant_memberships(tenant_id,user_id),
 FOREIGN KEY(tenant_id,connection_id) REFERENCES app.connections(tenant_id,id),
 CHECK((lease_id IS NULL)=(lease_until IS NULL))
);
CREATE UNIQUE INDEX sync_one_active_source ON app.sync_work(tenant_id,connection_id) WHERE active;
CREATE FUNCTION app.sync_work_guard() RETURNS trigger LANGUAGE plpgsql
 SET search_path=pg_catalog AS $$ BEGIN
 IF ROW(NEW.run_id,NEW.tenant_id,NEW.binding_id,NEW.connection_id,NEW.actor_id,NEW.principal_id,NEW.source_proof)
  IS DISTINCT FROM ROW(OLD.run_id,OLD.tenant_id,OLD.binding_id,OLD.connection_id,OLD.actor_id,OLD.principal_id,OLD.source_proof)
  OR (NOT OLD.active AND NEW.active) OR (OLD.exhausted AND NOT NEW.exhausted) THEN
  RAISE EXCEPTION 'Immutable sync authority' USING ERRCODE='23514'; END IF;
 RETURN NEW; END $$;
REVOKE ALL ON FUNCTION app.sync_work_guard() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER sync_work_guard BEFORE UPDATE ON app.sync_work FOR EACH ROW EXECUTE FUNCTION app.sync_work_guard();
CREATE TABLE app.sync_pages (
 run_id uuid NOT NULL REFERENCES app.sync_work(run_id), tenant_id uuid NOT NULL, binding_id uuid NOT NULL, revision integer NOT NULL CHECK(revision>0),
 event_key uuid NOT NULL UNIQUE DEFAULT gen_random_uuid(),
 request_digest text NOT NULL CHECK(request_digest ~ '^[0-9a-f]{64}$'),
 next_digest text CHECK(next_digest ~ '^[0-9a-f]{64}$'),
 accepted_count integer NOT NULL CHECK(accepted_count BETWEEN 0 AND 100),
 issue_count integer NOT NULL CHECK(issue_count BETWEEN 0 AND 100),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(run_id,revision), UNIQUE(run_id,request_digest),
 FOREIGN KEY(tenant_id,binding_id,run_id) REFERENCES app.sync_runs(tenant_id,binding_id,id)
);
CREATE TABLE app.sync_observations (
 run_id uuid NOT NULL, page_revision integer NOT NULL, position integer NOT NULL CHECK(position BETWEEN 0 AND 99),
 tenant_id uuid NOT NULL, workspace_id uuid NOT NULL, binding_id uuid NOT NULL,
 transaction_id uuid NOT NULL, source_revision integer NOT NULL,
 source_effect text NOT NULL CHECK(source_effect IN ('created','unchanged')),
 source_schema_version varchar(100) NOT NULL, rule_version varchar(100) NOT NULL,
 entry_type text CHECK(entry_type IN ('debit','credit')), description varchar(2000),
 authorized_date date, authorized_at timestamptz, posted_date date, posted_at timestamptz,
 provider_updated_at timestamptz, ingested_at timestamptz NOT NULL, upstream_provider varchar(128),
 PRIMARY KEY(run_id,page_revision,position),
 FOREIGN KEY(run_id,page_revision) REFERENCES app.sync_pages(run_id,revision),
 FOREIGN KEY(tenant_id,binding_id,run_id) REFERENCES app.sync_runs(tenant_id,binding_id,id),
 FOREIGN KEY(tenant_id,workspace_id,transaction_id,source_revision)
  REFERENCES app.transaction_versions(tenant_id,source_workspace_id,transaction_id,revision)
);
CREATE TABLE app.sync_issues (
 run_id uuid NOT NULL, tenant_id uuid NOT NULL, binding_id uuid NOT NULL, page_revision integer NOT NULL, position integer NOT NULL CHECK(position BETWEEN -1 AND 99),
 reason varchar(63) NOT NULL CHECK(reason IN (
 'payload_bounds','invalid_record','invalid_reference','account_mismatch','duplicate_reference',
 'invalid_source_format','missing_currency','unsupported_currency','account_currency_unknown',
 'currency_mismatch','exponent_mismatch','invalid_amount','invalid_status','invalid_direction',
 'invalid_date','invalid_timestamp','invalid_text','unmapped_account','source_revision_requires_reconciliation',
 'source_mapping_requires_reconciliation')),
 PRIMARY KEY(run_id,page_revision,position),
 FOREIGN KEY(tenant_id,binding_id,run_id) REFERENCES app.sync_runs(tenant_id,binding_id,id),
 FOREIGN KEY(run_id,page_revision) REFERENCES app.sync_pages(run_id,revision)
);
CREATE FUNCTION app.sync_observation_guard() RETURNS trigger LANGUAGE plpgsql
 SET search_path=pg_catalog AS $$ BEGIN RAISE EXCEPTION 'Immutable sync observation' USING ERRCODE='23514'; END $$;
REVOKE ALL ON FUNCTION app.sync_observation_guard() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER sync_observation_guard BEFORE UPDATE ON app.sync_observations FOR EACH ROW EXECUTE FUNCTION app.sync_observation_guard();
CREATE TRIGGER sync_issue_guard BEFORE UPDATE ON app.sync_issues FOR EACH ROW EXECUTE FUNCTION app.sync_observation_guard();
CREATE FUNCTION app.sync_route_lock() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$ DECLARE connection uuid; BEGIN
 SELECT connection_id INTO connection FROM app.accounts WHERE tenant_id=NEW.tenant_id
  AND source_workspace_id=NEW.workspace_id AND id=NEW.account_id;
 IF NOT FOUND THEN RAISE EXCEPTION 'Invalid route account' USING ERRCODE='23503'; END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('connection-lifecycle:'||connection::text,0));
 RETURN NEW; END $$;
REVOKE ALL ON FUNCTION app.sync_route_lock() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER sync_route_lock BEFORE INSERT ON app.provider_route_revisions FOR EACH ROW EXECUTE FUNCTION app.sync_route_lock();
"""

IMPORT_GUARD = r"""
-- Retain the original public Mock-only import boundary. Sandbox bank facts can
-- enter only via the source-bound atomic page writer below, with full metadata.
CREATE OR REPLACE FUNCTION app.finance_import(p_workspace uuid,p_account uuid,p_external text,p_expected integer,p_data jsonb)
 RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM app.lifecycle_require_acquisition((SELECT connection_id FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=p_account));
 IF NOT EXISTS(SELECT 1 FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND source_workspace_id=p_workspace
  AND id=p_account AND provider='mock') THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
 RETURN app.finance_import_pre_lifecycle(p_workspace,p_account,p_external,p_expected,p_data);
END $$;
REVOKE ALL ON FUNCTION app.finance_import(uuid,uuid,text,integer,jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.finance_import(uuid,uuid,text,integer,jsonb) TO fincopilot_app;
"""

# Source proof is a new fixed private function; predecessors remain immutable.
SOURCE_LOCK = r"""
CREATE FUNCTION app.sync_source_lock(p_tenant uuid,p_binding uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE b app.provider_source_bindings; p app.provider_profiles; cfg app.provider_configurations;
 t app.tenants; tm app.tenant_memberships; w app.workspaces; wm app.memberships;
 x app.consents; n app.provider_namespaces; c app.connections; l app.connection_lifecycle;
 ctx app.provider_profile_contexts; mapping text;
BEGIN
 IF p_tenant IS DISTINCT FROM app.current_tenant_id() THEN RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 PERFORM * FROM app.verify_tenant(p_tenant);
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=p_binding;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=p_tenant AND id=b.profile_id;
 IF p.authorized_user_id IS DISTINCT FROM app.tenant_actor_id() THEN RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO t FROM app.tenants WHERE id=p_tenant AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO tm FROM app.tenant_memberships WHERE tenant_id=p_tenant
  AND user_id=p.authorized_user_id AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO w FROM app.workspaces WHERE tenant_id=p_tenant AND id=b.workspace_id
  AND owner_user_id=p.authorized_user_id FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO wm FROM app.memberships WHERE tenant_id=p_tenant AND workspace_id=w.id
  AND user_id=p.authorized_user_id AND role='Owner' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO x FROM app.consents WHERE tenant_id=p_tenant AND workspace_id=w.id
  AND grantor_user_id=p.authorized_user_id AND purpose='financial_data'
  AND policy_version='phase0-synthetic-v1' AND revoked_at IS NULL FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO ctx FROM app.provider_profile_contexts WHERE tenant_id=p_tenant AND profile_id=p.id FOR SHARE;
 IF FOUND THEN
  IF ctx.state<>'active' OR ctx.actor_user_id<>p.authorized_user_id OR
   (SELECT count(*) FROM app.provider_profile_scopes WHERE tenant_id=p_tenant AND context_id=ctx.id)<>1 THEN
   RAISE EXCEPTION 'Sync profile scope denied' USING ERRCODE='42501'; END IF;
  PERFORM 1 FROM app.provider_profile_scopes WHERE tenant_id=p_tenant AND context_id=ctx.id
   AND workspace_id=w.id AND consent_id=x.id AND consent_revision=x.revision FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Sync profile scope denied' USING ERRCODE='42501'; END IF;
 END IF;
 SELECT * INTO c FROM app.connections WHERE tenant_id=p_tenant AND id=b.connection_id;
 SELECT * INTO n FROM app.provider_namespaces WHERE tenant_id=p_tenant AND id=c.provider_namespace_id
  AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 PERFORM 1 FROM app.connections WHERE tenant_id=p_tenant AND id=c.id AND status='synthetic' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=p_tenant AND id=b.profile_id AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=p_tenant AND id=b.configuration_id
  AND status='active' AND ((adapter='quiltt' AND environment='sandbox') OR (adapter='mock' AND environment='synthetic')) FOR SHARE;
 IF NOT FOUND OR p.configuration_id IS DISTINCT FROM cfg.id OR n.provider<>cfg.adapter OR n.environment<>cfg.environment
  OR n.configuration_ref<>cfg.configuration_ref OR c.provider<>cfg.adapter
  OR (cfg.adapter='quiltt' AND (ctx.id IS NULL OR ctx.configuration_id<>cfg.id OR ctx.configuration_generation<>cfg.generation)) THEN
  RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=p_binding
  AND status='verified' AND proof_digest IS NOT NULL FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('connection-lifecycle:'||c.id::text,0));
 SELECT * INTO l FROM app.connection_lifecycle WHERE tenant_id=p_tenant AND connection_id=c.id FOR SHARE;
 IF FOUND AND (l.control<>'enabled' OR l.pending_attempt IS NOT NULL OR l.source_authorization IN ('expired','revoked')) THEN
  RAISE EXCEPTION 'Sync source denied' USING ERRCODE='42501'; END IF;
 PERFORM app.lifecycle_require_acquisition(c.id);
 IF EXISTS(SELECT 1 FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND profile_id=p.id
  AND (workspace_id<>w.id OR status<>'verified')) THEN RAISE EXCEPTION 'Incomplete profile mapping' USING ERRCODE='42501'; END IF;
 IF NOT EXISTS(SELECT 1 FROM app.account_external_refs WHERE tenant_id=p_tenant AND binding_id=b.id) OR
  (SELECT count(*) FROM app.provider_source_bindings z JOIN app.account_external_refs f
   ON f.tenant_id=z.tenant_id AND f.binding_id=z.id WHERE z.tenant_id=p_tenant AND z.profile_id=p.id)>100 THEN
  RAISE EXCEPTION 'Sync inventory unavailable' USING ERRCODE='42501'; END IF;
 IF EXISTS(SELECT 1 FROM app.account_external_refs f JOIN LATERAL
  (SELECT transactions_binding_id FROM app.provider_route_revisions r WHERE r.tenant_id=f.tenant_id
    AND r.account_id=f.account_id ORDER BY r.revision DESC LIMIT 1) selected ON true
  WHERE f.tenant_id=p_tenant AND f.binding_id=b.id AND selected.transactions_binding_id<>b.id) THEN
  RAISE EXCEPTION 'Source route not selected' USING ERRCODE='42501'; END IF;
 SELECT encode(sha256(convert_to(COALESCE(jsonb_agg(jsonb_build_array(z.id,z.generation,f.account_id,f.external_id,
  CASE WHEN z.id=b.id THEN COALESCE((SELECT transactions_binding_id FROM app.provider_route_revisions route WHERE route.tenant_id=f.tenant_id
   AND route.account_id=f.account_id ORDER BY route.revision DESC LIMIT 1),f.binding_id) ELSE NULL END)
  ORDER BY z.id,f.account_id)::text,'[]'),'UTF8')),'hex') INTO mapping
 FROM app.provider_source_bindings z LEFT JOIN app.account_external_refs f ON f.tenant_id=z.tenant_id AND f.binding_id=z.id
 WHERE z.tenant_id=p_tenant AND z.profile_id=p.id;
 RETURN jsonb_build_object('mapping',mapping,'context',ctx.id,'context_generation',ctx.generation,'binding',b.generation,'profile',p.generation,'configuration',cfg.generation,
  'tenant',t.version,'membership',tm.version,'workspace',w.version,'owner_membership',wm.id,
  'consent',x.id,'consent_revision',x.revision,'namespace',n.id,'lifecycle',COALESCE(l.generation,1));
END $$;
REVOKE ALL ON FUNCTION app.sync_source_lock(uuid,uuid) FROM PUBLIC,fincopilot_app;
"""

FUNCTIONS = r"""
CREATE FUNCTION app.sync_schedule(p_binding uuid,p_principal uuid,p_kind text,p_key uuid)
 RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb; b app.provider_source_bindings; result uuid; old app.sync_work;
BEGIN
 proof=app.sync_source_lock(app.current_tenant_id(),p_binding);
 SELECT * INTO b FROM app.provider_source_bindings WHERE id=p_binding AND tenant_id=app.current_tenant_id();
 IF p_kind NOT IN ('initial','historical') OR p_key IS NULL THEN RAISE EXCEPTION 'Invalid sync request' USING ERRCODE='23514'; END IF;
 PERFORM 1 FROM worker.principals WHERE tenant_id=b.tenant_id AND id=p_principal
  AND status='active' AND db_role='fincopilot_worker' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync denied' USING ERRCODE='42501'; END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('initial-sync:'||b.connection_id::text,0));
 SELECT w.* INTO old FROM app.sync_work w JOIN app.sync_runs r ON r.id=w.run_id
  WHERE r.tenant_id=b.tenant_id AND r.binding_id=b.id AND r.idempotency_key=p_key;
 IF FOUND THEN
  IF old.source_proof IS DISTINCT FROM proof OR old.principal_id<>p_principal OR
   (SELECT kind FROM app.sync_runs WHERE id=old.run_id)<>p_kind THEN
   RAISE EXCEPTION 'Stale sync request' USING ERRCODE='42501'; END IF;
  RETURN old.run_id;
 END IF;
 IF EXISTS(SELECT 1 FROM app.sync_work WHERE tenant_id=b.tenant_id AND connection_id=b.connection_id AND active) THEN
  RAISE EXCEPTION 'Source already syncing' USING ERRCODE='40001'; END IF;
 INSERT INTO app.sync_runs(tenant_id,workspace_id,binding_id,binding_generation,profile_generation,
  configuration_generation,consent_id,consent_revision,kind,idempotency_key)
 VALUES(b.tenant_id,b.workspace_id,b.id,(proof->>'binding')::integer,(proof->>'profile')::integer,
  (proof->>'configuration')::integer,(proof->>'consent')::uuid,(proof->>'consent_revision')::integer,p_kind,p_key)
 RETURNING id INTO result;
 INSERT INTO app.sync_work(run_id,tenant_id,binding_id,connection_id,actor_id,principal_id,source_proof)
 VALUES(result,b.tenant_id,b.id,b.connection_id,app.tenant_actor_id(),p_principal,proof);
 RETURN result;
END $$;
CREATE FUNCTION app.sync_status(p_run uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE w app.sync_work; r app.sync_runs;
BEGIN
 SELECT * INTO w FROM app.sync_work WHERE tenant_id=app.current_tenant_id() AND run_id=p_run;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync denied' USING ERRCODE='42501'; END IF;
 PERFORM app.sync_source_lock(w.tenant_id,w.binding_id);
 SELECT * INTO r FROM app.sync_runs WHERE id=w.run_id;
 RETURN jsonb_build_object('id',w.run_id,'kind',r.kind,'stage',r.status,'pages',w.page_revision,
  'accepted',w.accepted_count,'created',w.created_count,'issues',w.issue_count,'available_pages_exhausted',w.exhausted,
  'observed_from',w.observed_from,'observed_through',w.observed_through,'last_committed_at',w.last_committed_at,
  'error_code',w.error_code,'history_coverage',CASE WHEN w.issue_count>0 OR (w.page_revision>0 AND NOT w.exhausted) THEN 'partial' ELSE 'unknown' END,
  'total',NULL,'percentage',NULL,'scope','all_available');
END $$;

CREATE FUNCTION worker.sync_access(p_principal uuid,p_tenant uuid,p_run uuid)
 RETURNS app.sync_work LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE w app.sync_work;
BEGIN
 IF session_user<>'fincopilot_worker' OR NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=session_user
  AND NOT rolsuper AND NOT rolbypassrls AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication) THEN
  RAISE EXCEPTION 'Sync worker denied' USING ERRCODE='42501'; END IF;
 PERFORM 1 FROM worker.principals WHERE tenant_id=p_tenant AND id=p_principal
  AND db_role=session_user AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync worker denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO w FROM app.sync_work WHERE tenant_id=p_tenant AND run_id=p_run AND principal_id=p_principal FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Sync worker denied' USING ERRCODE='42501'; END IF;
 PERFORM set_config('fincopilot.user_id',w.actor_id::text,true);
 PERFORM set_config('fincopilot.tenant_id',w.tenant_id::text,true);
 RETURN w;
END $$;
REVOKE ALL ON FUNCTION worker.sync_access(uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;

CREATE FUNCTION worker.sync_claim(p_principal uuid,p_tenant uuid,p_run uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE w app.sync_work; proof jsonb; r app.sync_runs; b app.provider_source_bindings;
 p app.provider_profiles; cfg app.provider_configurations; ctx app.provider_profile_contexts;
 accounts jsonb; inventory jsonb; token uuid; cursor bytea;
BEGIN
 w=worker.sync_access(p_principal,p_tenant,p_run);
 IF NOT w.active OR w.lease_until>clock_timestamp() OR w.not_before>clock_timestamp() THEN RETURN NULL; END IF;
 BEGIN proof=app.sync_source_lock(p_tenant,w.binding_id);
 EXCEPTION WHEN insufficient_privilege THEN proof=NULL; END;
 IF proof IS DISTINCT FROM w.source_proof OR w.attempts>=5 THEN
  UPDATE app.sync_work SET active=false,lease_id=NULL,lease_until=NULL,
   error_code=CASE WHEN proof IS DISTINCT FROM w.source_proof THEN 'access_changed' ELSE 'retry_exhausted' END WHERE run_id=w.run_id;
  UPDATE app.sync_runs SET status=CASE WHEN proof IS DISTINCT FROM w.source_proof THEN 'cancelled' ELSE 'failed' END,
   started_at=COALESCE(started_at,clock_timestamp()),finished_at=clock_timestamp() WHERE id=w.run_id;
  RETURN NULL;
 END IF;
 SELECT * INTO r FROM app.sync_runs WHERE id=w.run_id;
 SELECT * INTO b FROM app.provider_source_bindings WHERE id=w.binding_id;
 SELECT * INTO p FROM app.provider_profiles WHERE id=b.profile_id;
 SELECT * INTO cfg FROM app.provider_configurations WHERE id=b.configuration_id;
 SELECT * INTO ctx FROM app.provider_profile_contexts WHERE tenant_id=p_tenant AND profile_id=p.id AND state='active';
 SELECT COALESCE(jsonb_agg(jsonb_build_object('id',a.id,'external_id',f.external_id,'currency',a.currency,
  'exponent',a.currency_exponent) ORDER BY a.id),'[]') INTO accounts FROM app.account_external_refs f
  JOIN app.accounts a ON a.id=f.account_id AND a.tenant_id=f.tenant_id
  WHERE f.tenant_id=p_tenant AND f.binding_id=b.id;
 IF jsonb_array_length(accounts)=0 OR jsonb_array_length(accounts)>100 THEN
  RAISE EXCEPTION 'Sync account scope unavailable' USING ERRCODE='42501'; END IF;
 SELECT COALESCE(jsonb_agg(jsonb_build_object('connection',x.external_connection_id,'account',f.external_id)
  ORDER BY x.external_connection_id,f.external_id),'[]') INTO inventory FROM app.provider_source_bindings x
  JOIN app.account_external_refs f ON f.tenant_id=x.tenant_id AND f.binding_id=x.id
  WHERE x.tenant_id=p_tenant AND x.profile_id=p.id AND x.workspace_id=b.workspace_id AND x.status='verified';
 SELECT sealed_cursor INTO cursor FROM app.sync_checkpoints WHERE tenant_id=p_tenant AND binding_id=b.id
  AND stream=r.kind AND run_id=r.id;
 token=gen_random_uuid();
 UPDATE app.sync_work SET lease_id=token,lease_until=clock_timestamp()+interval '120 seconds',attempts=attempts+1 WHERE run_id=w.run_id;
 UPDATE app.sync_runs SET status='running',started_at=COALESCE(started_at,clock_timestamp()) WHERE id=w.run_id;
 RETURN jsonb_build_object('id',r.id,'tenant',p_tenant,'binding',b.id,'workspace',b.workspace_id,
  'connection',b.connection_id,'namespace',(proof->>'namespace')::uuid,'adapter',cfg.adapter,
  'environment',cfg.environment,'configuration_ref',cfg.configuration_ref,'profile_id',p.external_id,
  'profile_uuid',ctx.remote_uuid,'inventory',inventory,'accounts',accounts,'kind',r.kind,
  'lease',token,'revision',w.page_revision,'cursor',CASE WHEN cursor IS NULL THEN NULL ELSE encode(cursor,'base64') END);
END $$;

CREATE FUNCTION worker.sync_commit(p_principal uuid,p_tenant uuid,p_run uuid,p_lease uuid,p_revision integer,
 p_page jsonb,p_cursor bytea,p_request_digest text,p_next_digest text,p_exhausted boolean) RETURNS text
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE w app.sync_work; proof jsonb; r app.sync_runs; b app.provider_source_bindings;
 item jsonb; account uuid; tx uuid; expected integer; revision integer; accepted integer; issues integer;
 old app.transaction_versions; canonical_external text; created integer=0; from_day date; through_day date;
BEGIN
 w=worker.sync_access(p_principal,p_tenant,p_run);
 proof=app.sync_source_lock(p_tenant,w.binding_id);
 IF proof IS DISTINCT FROM w.source_proof OR NOT w.active OR p_lease IS NULL OR w.lease_id IS NULL
  OR w.lease_until IS NULL OR w.lease_id IS DISTINCT FROM p_lease
  OR w.lease_until<=clock_timestamp() OR p_revision IS NULL OR w.page_revision<>p_revision THEN
  RAISE EXCEPTION 'Stale sync page' USING ERRCODE='42501'; END IF;
 IF jsonb_typeof(p_page) IS DISTINCT FROM 'object' OR jsonb_typeof(p_page->'accepted') IS DISTINCT FROM 'array'
  OR jsonb_typeof(p_page->'issues') IS DISTINCT FROM 'array' OR octet_length(p_page::text)>524288
  OR p_cursor IS NULL OR octet_length(p_cursor) NOT BETWEEN 28 AND 16384 OR p_exhausted IS NULL
  OR p_request_digest IS NULL OR p_request_digest !~ '^[0-9a-f]{64}$'
  OR (NOT p_exhausted AND (p_next_digest IS NULL OR p_next_digest !~ '^[0-9a-f]{64}$'))
  OR (p_exhausted AND p_next_digest IS NOT NULL) THEN
  RAISE EXCEPTION 'Invalid sync page' USING ERRCODE='23514'; END IF;
 accepted=jsonb_array_length(p_page->'accepted');issues=jsonb_array_length(p_page->'issues');
 IF p_request_digest IS DISTINCT FROM (CASE WHEN p_revision=0 THEN encode(sha256(convert_to('null','UTF8')),'hex')
   ELSE (SELECT s.next_digest FROM app.sync_pages s WHERE s.run_id=w.run_id AND s.revision=p_revision) END) THEN
  RAISE EXCEPTION 'Checkpoint chain differs' USING ERRCODE='23514'; END IF;
 IF (SELECT count(DISTINCT (value->>'position')::integer) FROM jsonb_array_elements(
   (p_page->'accepted')||(p_page->'issues')))<>accepted+issues THEN
  RAISE EXCEPTION 'Ambiguous sync positions' USING ERRCODE='23514'; END IF;
 IF accepted+issues>100 OR (NOT p_exhausted AND accepted+issues=0) OR
  p_next_digest=p_request_digest OR EXISTS(SELECT 1 FROM app.sync_pages WHERE run_id=w.run_id
  AND request_digest=p_next_digest) THEN RAISE EXCEPTION 'Invalid pagination' USING ERRCODE='23514'; END IF;
 SELECT * INTO r FROM app.sync_runs WHERE id=w.run_id;
 SELECT * INTO b FROM app.provider_source_bindings WHERE id=w.binding_id;
 INSERT INTO app.sync_pages(run_id,tenant_id,binding_id,revision,request_digest,next_digest,accepted_count,issue_count)
 VALUES(w.run_id,p_tenant,w.binding_id,p_revision+1,p_request_digest,p_next_digest,accepted,issues);
 FOR item IN SELECT value FROM jsonb_array_elements(p_page->'accepted') LOOP
  SELECT account_id INTO account FROM app.account_external_refs WHERE tenant_id=p_tenant
   AND binding_id=b.id AND external_id=item->>'account';
  IF NOT FOUND THEN RAISE EXCEPTION 'Unmapped sync account' USING ERRCODE='42501'; END IF;
  IF item->'facts'->>'status' NOT IN ('pending','posted') THEN
   RAISE EXCEPTION 'Initial snapshot cannot remove facts' USING ERRCODE='23514'; END IF;
  SELECT t.external_id INTO canonical_external FROM app.transaction_external_refs f
   JOIN app.transactions t ON t.tenant_id=f.tenant_id AND t.id=f.transaction_id
   WHERE f.tenant_id=p_tenant AND f.binding_id=b.id AND f.account_id=account AND f.external_id=item->>'external_id';
  IF NOT FOUND THEN
   IF NOT EXISTS(SELECT 1 FROM app.accounts a JOIN app.connections c
    ON c.tenant_id=a.tenant_id AND c.id=a.connection_id WHERE a.tenant_id=p_tenant AND a.id=account
    AND a.external_id=item->>'account' AND (c.external_id=b.external_connection_id OR
     EXISTS(SELECT 1 FROM (
       SELECT id,tenant_id,workspace_id,context_id,external_connection_id,state,'mock' AS adapter FROM app.connector_attempts
       UNION ALL
       SELECT id,tenant_id,workspace_id,context_id,external_connection_id,state,'quiltt' FROM app.sandbox_connector_attempts
      ) receipt WHERE receipt.tenant_id=p_tenant AND receipt.workspace_id=b.workspace_id
       AND receipt.state='verified' AND receipt.adapter=c.provider
       AND receipt.context_id::text=c.external_id AND receipt.external_connection_id=b.external_connection_id
       AND b.proof_digest=encode(sha256(convert_to(receipt.adapter||':'||receipt.id::text,'UTF8')),'hex')))) THEN
    INSERT INTO app.sync_issues(run_id,tenant_id,binding_id,page_revision,position,reason)
    VALUES(w.run_id,p_tenant,w.binding_id,p_revision+1,(item->>'position')::integer,'source_mapping_requires_reconciliation');
    accepted=accepted-1;issues=issues+1;CONTINUE;
   END IF;
   canonical_external=item->>'external_id';
  END IF;
  SELECT source_revision INTO expected FROM app.transactions WHERE tenant_id=p_tenant
   AND account_id=account AND external_id=canonical_external;
  IF expected IS NOT NULL THEN
   SELECT v.* INTO old FROM app.transactions t JOIN app.transaction_versions v
    ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision
    WHERE t.tenant_id=p_tenant AND t.account_id=account AND t.external_id=canonical_external;
   IF ROW(old.amount_minor,old.source_amount_minor,old.source_sign,old.transaction_date,old.status,old.merchant_name,old.provider_category)
    IS DISTINCT FROM ROW((item->'facts'->>'amount_minor')::bigint,(item->'facts'->>'source_amount_minor')::bigint,
     item->'facts'->>'source_sign',(item->'facts'->>'transaction_date')::date,item->'facts'->>'status',
     item->'facts'->>'merchant_name',item->'facts'->>'provider_category') THEN
    INSERT INTO app.sync_issues(run_id,tenant_id,binding_id,page_revision,position,reason)
    VALUES(w.run_id,p_tenant,w.binding_id,p_revision+1,(item->>'position')::integer,'source_revision_requires_reconciliation');
    accepted=accepted-1;issues=issues+1;
    CONTINUE;
   END IF;
  END IF;
  IF expected IS NULL THEN created=created+1; END IF;
  tx=app.finance_import_pre_lifecycle(b.workspace_id,account,canonical_external,COALESCE(expected,0),item->'facts');
  from_day=LEAST(from_day,(item->'facts'->>'transaction_date')::date);
  through_day=GREATEST(through_day,(item->'facts'->>'transaction_date')::date);
  SELECT source_revision INTO revision FROM app.transactions WHERE id=tx AND tenant_id=p_tenant;
  INSERT INTO app.transaction_external_refs(tenant_id,workspace_id,account_id,binding_id,transaction_id,external_id,proof_digest)
  VALUES(p_tenant,b.workspace_id,account,b.id,tx,item->>'external_id',
   encode(sha256(convert_to(b.id::text||':'||account::text||':'||(item->>'external_id'),'UTF8')),'hex'))
  ON CONFLICT(tenant_id,binding_id,account_id,external_id) DO NOTHING;
  IF NOT EXISTS(SELECT 1 FROM app.transaction_external_refs WHERE tenant_id=p_tenant AND binding_id=b.id
   AND account_id=account AND external_id=item->>'external_id' AND transaction_id=tx) THEN
   RAISE EXCEPTION 'Conflicting proved transaction mapping' USING ERRCODE='23514'; END IF;
  INSERT INTO app.sync_observations(run_id,page_revision,position,tenant_id,workspace_id,binding_id,transaction_id,
   source_revision,source_effect,source_schema_version,rule_version,entry_type,description,authorized_date,authorized_at,
   posted_date,posted_at,provider_updated_at,ingested_at,upstream_provider)
  VALUES(w.run_id,p_revision+1,(item->>'position')::integer,p_tenant,b.workspace_id,b.id,tx,revision,
   CASE WHEN expected IS NULL THEN 'created' ELSE 'unchanged' END,
   item->>'schema',item->>'rule',item->>'entry_type',item->>'description',(item->>'authorized_date')::date,
   (item->>'authorized_at')::timestamptz,(item->>'posted_date')::date,(item->>'posted_at')::timestamptz,
   (item->>'provider_updated_at')::timestamptz,(item->>'ingested_at')::timestamptz,item->>'upstream_provider');
 END LOOP;
 FOR item IN SELECT value FROM jsonb_array_elements(p_page->'issues') LOOP
  INSERT INTO app.sync_issues(run_id,tenant_id,binding_id,page_revision,position,reason)
  VALUES(w.run_id,p_tenant,w.binding_id,p_revision+1,(item->>'position')::integer,item->>'reason');
 END LOOP;
 UPDATE app.sync_pages s SET accepted_count=accepted,issue_count=issues WHERE s.run_id=w.run_id AND s.revision=p_revision+1;
 INSERT INTO app.sync_checkpoints(tenant_id,binding_id,stream,revision,run_id,binding_generation,profile_generation,
  configuration_generation,consent_id,consent_revision,sealed_cursor)
 VALUES(p_tenant,b.id,r.kind,1,r.id,r.binding_generation,r.profile_generation,r.configuration_generation,
  r.consent_id,r.consent_revision,p_cursor) ON CONFLICT(tenant_id,binding_id,stream) DO UPDATE
 SET revision=app.sync_checkpoints.revision+1,run_id=EXCLUDED.run_id,binding_generation=EXCLUDED.binding_generation,
  profile_generation=EXCLUDED.profile_generation,configuration_generation=EXCLUDED.configuration_generation,
  consent_id=EXCLUDED.consent_id,consent_revision=EXCLUDED.consent_revision,sealed_cursor=EXCLUDED.sealed_cursor;
 INSERT INTO app.event_outbox(tenant_id,binding_id,run_id,event_type,idempotency_key)
 VALUES(p_tenant,b.id,r.id,'source.page_committed.v1',
  (SELECT s.event_key FROM app.sync_pages s WHERE s.run_id=w.run_id AND s.revision=p_revision+1));
 UPDATE app.sync_work SET page_revision=page_revision+1,attempts=0,lease_id=NULL,lease_until=NULL,
  accepted_count=accepted_count+accepted,created_count=created_count+created,issue_count=issue_count+issues,
  observed_from=LEAST(observed_from,from_day),observed_through=GREATEST(observed_through,through_day),
  last_committed_at=clock_timestamp(),error_code=NULL,exhausted=p_exhausted,active=NOT p_exhausted
  WHERE run_id=w.run_id;
 UPDATE app.sync_runs SET status=CASE WHEN p_exhausted THEN 'complete' ELSE 'running' END,
  finished_at=CASE WHEN p_exhausted THEN clock_timestamp() ELSE NULL END WHERE id=w.run_id;
 RETURN CASE WHEN p_exhausted THEN 'complete' ELSE 'more' END;
END $$;
CREATE FUNCTION worker.sync_failed(p_principal uuid,p_tenant uuid,p_run uuid,p_lease uuid,p_terminal boolean,p_delay integer,p_code text)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE w app.sync_work;
BEGIN
 w=worker.sync_access(p_principal,p_tenant,p_run);
 IF p_lease IS NULL OR w.lease_id IS NULL OR w.lease_until IS NULL OR w.lease_until<=clock_timestamp()
  OR w.lease_id IS DISTINCT FROM p_lease THEN RETURN; END IF;
 IF p_delay IS NULL OR p_delay NOT BETWEEN 0 AND 86400 OR p_terminal IS NULL OR p_code IS NULL OR
  p_code NOT IN ('temporarily_unavailable','access_changed','invalid_page','scope_changed','checkpoint_invalid','unknown_failure')
  THEN RAISE EXCEPTION 'Invalid sync failure' USING ERRCODE='23514'; END IF;
 UPDATE app.sync_work SET lease_id=NULL,lease_until=NULL,not_before=clock_timestamp()+make_interval(secs=>p_delay),
  error_code=CASE WHEN attempts>=5 THEN 'retry_exhausted' ELSE p_code END,
  active=NOT(p_terminal OR attempts>=5) WHERE run_id=w.run_id;
 IF p_terminal OR w.attempts>=5 THEN UPDATE app.sync_runs SET status='failed',finished_at=clock_timestamp() WHERE id=w.run_id; END IF;
END $$;
CREATE FUNCTION worker.sync_pending(p_principal uuid,p_tenant uuid,p_kind text) RETURNS SETOF uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF session_user<>'fincopilot_worker' OR p_kind IS NULL OR p_kind NOT IN ('initial','historical') OR
  NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=session_user AND NOT rolsuper AND NOT rolbypassrls
  AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication) OR NOT EXISTS(SELECT 1 FROM worker.principals
  WHERE tenant_id=p_tenant AND id=p_principal AND db_role=session_user AND status='active') THEN
  RAISE EXCEPTION 'Sync worker denied' USING ERRCODE='42501'; END IF;
 RETURN QUERY SELECT w.run_id FROM app.sync_work w JOIN app.sync_runs r ON r.id=w.run_id
  WHERE w.tenant_id=p_tenant AND w.principal_id=p_principal AND r.kind=p_kind
  AND w.active AND w.not_before<=clock_timestamp() AND (w.lease_until IS NULL OR w.lease_until<=clock_timestamp()) ORDER BY w.run_id LIMIT 20;
END $$;
CREATE FUNCTION worker.sync_seed(p_principal uuid,p_tenant uuid,p_kind text) RETURNS integer
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE d record; actor uuid; proof jsonb; amount integer=0;
BEGIN
 IF session_user<>'fincopilot_worker' OR p_kind IS NULL OR p_kind NOT IN ('initial','historical') OR
  NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=session_user AND NOT rolsuper AND NOT rolbypassrls
  AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication) OR NOT EXISTS(
  SELECT 1 FROM worker.principals WHERE tenant_id=p_tenant AND id=p_principal AND db_role=session_user AND status='active') THEN
  RAISE EXCEPTION 'Sync worker denied' USING ERRCODE='42501'; END IF;
 FOR d IN SELECT e.id,e.binding_id,v.source_proof FROM app.webhook_events e
  JOIN app.webhook_deliveries v ON v.tenant_id=e.tenant_id AND v.binding_id=e.binding_id AND v.event_id=e.id
  JOIN app.webhook_subscriptions s ON s.tenant_id=v.tenant_id AND s.id=v.subscription_id
  WHERE e.tenant_id=p_tenant AND s.worker_principal_id=p_principal AND s.enabled AND s.generation=v.subscription_generation
  AND v.state='ready' AND e.event_type='connection.synced.successful.'||p_kind
  AND NOT EXISTS(SELECT 1 FROM app.sync_runs r WHERE r.tenant_id=p_tenant AND r.binding_id=e.binding_id AND r.idempotency_key=e.id)
  ORDER BY e.id LIMIT 20 FOR UPDATE OF v LOOP
  SELECT p.authorized_user_id INTO actor FROM app.provider_source_bindings b
   JOIN app.provider_profiles p ON p.tenant_id=b.tenant_id AND p.id=b.profile_id WHERE b.tenant_id=p_tenant AND b.id=d.binding_id;
  PERFORM set_config('fincopilot.user_id',actor::text,true);
  PERFORM set_config('fincopilot.tenant_id',p_tenant::text,true);
  BEGIN
   proof=app.sync_source_lock(p_tenant,d.binding_id);
   IF proof-'mapping'-'context'-'context_generation' IS DISTINCT FROM d.source_proof THEN
    UPDATE app.webhook_deliveries SET state='suppressed',completed_at=clock_timestamp() WHERE event_id=d.id;
    CONTINUE;
   END IF;
   PERFORM app.sync_schedule(d.binding_id,p_principal,p_kind,d.id);
   amount=amount+1;
  EXCEPTION WHEN insufficient_privilege THEN
   UPDATE app.webhook_deliveries SET state='suppressed',completed_at=clock_timestamp() WHERE event_id=d.id;
  WHEN serialization_failure OR unique_violation THEN NULL;
  END;
 END LOOP;
 RETURN amount;
END $$;
"""
