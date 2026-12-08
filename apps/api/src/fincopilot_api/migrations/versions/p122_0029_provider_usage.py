"""Private scoped provider usage reservations and explicit attempt budgets."""

from alembic import op
from sqlalchemy import text

revision = "p122_0029"
down_revision = "p118_0028"
branch_labels = None
depends_on = None

TABLES = ("provider_usage_policies", "provider_usage_rates", "provider_usage_events")


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(FUNCTIONS)
    worker_present = bool(
        op.get_bind().scalar(
            text("SELECT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker')")
        )
    )
    for table in TABLES:
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        if worker_present:
            op.execute(f"REVOKE ALL ON app.{table} FROM fincopilot_worker")
    public = (
        "provider_usage_configure(uuid,uuid,integer,jsonb)",
        "provider_usage_reserve(uuid,uuid,text,uuid)",
        "provider_usage_finish(uuid,text,integer)",
        "provider_usage_summary(uuid,uuid)",
    )
    for signature in public + (
        "provider_usage_require(uuid,uuid,boolean)",
        "provider_usage_reserve_internal(uuid,uuid,uuid,text,uuid,uuid)",
        "provider_usage_finish_internal(uuid,uuid,text,integer)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
        if worker_present:
            op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM fincopilot_worker")
    for signature in public:
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")
    for signature in (
        "provider_usage_reserve(uuid,uuid,uuid,uuid,text,uuid)",
        "provider_usage_finish(uuid,uuid,uuid,uuid,text,integer)",
        "provider_usage_workloads(uuid,uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION worker.{signature} FROM PUBLIC,fincopilot_app")
        if worker_present:
            op.execute(f"GRANT EXECUTE ON FUNCTION worker.{signature} TO fincopilot_worker")


def downgrade() -> None:
    raise RuntimeError("Usage evidence requires reviewed forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.provider_usage_policies (
 tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,configuration_id uuid NOT NULL,
 revision integer NOT NULL CHECK(revision>0),configured_by uuid NOT NULL,
 window_start timestamptz NOT NULL,window_end timestamptz NOT NULL,
 max_attempts bigint CHECK(max_attempts BETWEEN 1 AND 1000000000),
 max_estimated_atoms numeric(30,0) CHECK(max_estimated_atoms BETWEEN 1 AND 1e24),
 currency text CHECK(currency IN ('USD','EUR')),rate_card_version varchar(64),
 PRIMARY KEY(tenant_id,workspace_id,configuration_id),
 FOREIGN KEY(tenant_id,workspace_id) REFERENCES app.workspaces(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,configuration_id) REFERENCES app.provider_configurations(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,configured_by) REFERENCES app.tenant_memberships(tenant_id,user_id),
 CHECK(window_end>window_start AND window_end<=window_start+interval '366 days'),
 CHECK((currency IS NULL)=(rate_card_version IS NULL)),
 CHECK(max_estimated_atoms IS NULL OR currency IS NOT NULL)
);
CREATE TABLE app.provider_usage_rates (
 tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,configuration_id uuid NOT NULL,
 version varchar(64) NOT NULL CHECK(version ~ '^[A-Za-z0-9._-]{1,64}$'),
 provenance varchar(64) NOT NULL CHECK(provenance ~ '^[A-Za-z0-9._-]{1,64}$'),
 operation text NOT NULL,unit_atoms numeric(30,0) NOT NULL CHECK(unit_atoms BETWEEN 0 AND 1e12),
 currency text NOT NULL CHECK(currency IN ('USD','EUR')),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,workspace_id,configuration_id,version,operation),
 FOREIGN KEY(tenant_id,workspace_id) REFERENCES app.workspaces(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,configuration_id) REFERENCES app.provider_configurations(tenant_id,id) ON DELETE CASCADE,
 CHECK(operation IN ('schema','inventory','bank_page','balance','enrichment_read','profile_read',
  'profile_create','session_issue','session_check','environment_check','privacy_revoke','privacy_delete','synthetic_read'))
);
CREATE TRIGGER append_only BEFORE UPDATE ON app.provider_usage_rates FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();
CREATE TABLE app.provider_usage_events (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,
 configuration_id uuid NOT NULL,binding_id uuid,run_id uuid,actor_id uuid NOT NULL,request_key uuid NOT NULL,
 operation text NOT NULL CHECK(operation IN ('schema','inventory','bank_page','balance','enrichment_read','profile_read',
  'profile_create','session_issue','session_check','environment_check','privacy_revoke','privacy_delete','synthetic_read')),
 outcome text NOT NULL DEFAULT 'unknown' CHECK(outcome IN ('success','transient','denied','invalid','unknown')),
 started_at timestamptz NOT NULL DEFAULT clock_timestamp(),finished_at timestamptz,
 duration_ms integer CHECK(duration_ms>=0),estimated_atoms numeric(30,0),
 currency text CHECK(currency IN ('USD','EUR')),rate_card_version varchar(64),
 budget_exempt boolean NOT NULL,
 UNIQUE(tenant_id,workspace_id,configuration_id,request_key),UNIQUE(tenant_id,id),
 FOREIGN KEY(tenant_id,workspace_id) REFERENCES app.workspaces(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,configuration_id) REFERENCES app.provider_configurations(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,workspace_id,binding_id) REFERENCES app.provider_source_bindings(tenant_id,workspace_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,actor_id) REFERENCES app.tenant_memberships(tenant_id,user_id),
 FOREIGN KEY(tenant_id,binding_id,run_id) REFERENCES app.sync_runs(tenant_id,binding_id,id) ON DELETE CASCADE,
 CHECK((estimated_atoms IS NULL)=(currency IS NULL)),
 CHECK((estimated_atoms IS NULL)=(rate_card_version IS NULL)),
 CHECK((finished_at IS NULL)=(duration_ms IS NULL)),
 CHECK(finished_at IS NULL OR finished_at>=started_at),
 CHECK(budget_exempt=(operation IN ('privacy_revoke','privacy_delete')))
);
CREATE INDEX provider_usage_window ON app.provider_usage_events(tenant_id,workspace_id,configuration_id,started_at)
 INCLUDE(estimated_atoms,currency,budget_exempt);
"""

FUNCTIONS = r"""
CREATE FUNCTION app.provider_usage_require(p_workspace uuid,p_configuration uuid,p_privacy boolean)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 PERFORM app.finance_require_owner(p_workspace);
 IF NOT p_privacy THEN PERFORM app.privacy_require_consent(p_workspace,'financial_data');END IF;
 PERFORM 1 FROM app.provider_configurations WHERE tenant_id=app.current_tenant_id() AND id=p_configuration
  AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Usage scope denied' USING ERRCODE='42501';END IF;
END $$;

CREATE FUNCTION app.provider_usage_configure(p_workspace uuid,p_configuration uuid,p_expected integer,p_policy jsonb)
 RETURNS integer LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE old app.provider_usage_policies; rate jsonb; a bigint;cost numeric;start_time timestamptz;end_time timestamptz;
 v_currency text;v_version text;v_source text;old_rate app.provider_usage_rates; BEGIN
 PERFORM app.provider_usage_require(p_workspace,p_configuration,true);
 PERFORM pg_advisory_xact_lock(hashtextextended('provider-usage:'||app.current_tenant_id()||':'||p_workspace||':'||p_configuration,0));
 IF p_expected IS NULL OR p_expected<0 OR p_policy IS NULL OR jsonb_typeof(p_policy)<>'object'
  OR (SELECT array_agg(k ORDER BY k) FROM jsonb_object_keys(p_policy) k)<>ARRAY['currency','end','max_attempts','max_estimated_atoms','provenance','rate_card_version','rates','start']
  OR jsonb_typeof(p_policy->'rates')<>'array' OR jsonb_array_length(p_policy->'rates')>13 THEN
  RAISE EXCEPTION 'Invalid usage policy' USING ERRCODE='23514';END IF;
 SELECT * INTO old FROM app.provider_usage_policies WHERE tenant_id=app.current_tenant_id()
  AND workspace_id=p_workspace AND configuration_id=p_configuration FOR UPDATE;
 IF COALESCE(old.revision,0)<>p_expected THEN RAISE EXCEPTION 'Stale usage policy' USING ERRCODE='40001';END IF;
 IF (p_policy->>'max_attempts') IS NOT NULL AND (p_policy->>'max_attempts') !~ '^[1-9][0-9]{0,9}$'
  OR (p_policy->>'max_estimated_atoms') IS NOT NULL AND (p_policy->>'max_estimated_atoms') !~ '^[1-9][0-9]{0,24}$' THEN
  RAISE EXCEPTION 'Invalid usage cap' USING ERRCODE='23514';END IF;
 a=(p_policy->>'max_attempts')::bigint;cost=(p_policy->>'max_estimated_atoms')::numeric;
 start_time=(p_policy->>'start')::timestamptz;end_time=(p_policy->>'end')::timestamptz;
 v_currency=p_policy->>'currency';v_version=p_policy->>'rate_card_version';v_source=p_policy->>'provenance';
 IF start_time IS NULL OR end_time IS NULL OR end_time<=start_time OR end_time>start_time+interval '366 days'
  OR a IS NOT NULL AND a NOT BETWEEN 1 AND 1000000000 OR cost IS NOT NULL AND cost NOT BETWEEN 1 AND 1e24
  OR jsonb_array_length(p_policy->'rates')=0 AND (v_currency IS NOT NULL OR v_version IS NOT NULL OR v_source IS NOT NULL OR cost IS NOT NULL)
  OR jsonb_array_length(p_policy->'rates')>0 AND (v_currency IS NULL OR v_currency NOT IN ('USD','EUR') OR v_version IS NULL
   OR v_version !~ '^[A-Za-z0-9._-]{1,64}$' OR v_source IS NULL OR v_source !~ '^[A-Za-z0-9._-]{1,64}$') THEN
  RAISE EXCEPTION 'Invalid usage quote' USING ERRCODE='23514';END IF;
 IF (SELECT count(DISTINCT r->>'operation') FROM jsonb_array_elements(p_policy->'rates') r)<>jsonb_array_length(p_policy->'rates') THEN
  RAISE EXCEPTION 'Duplicate usage rate' USING ERRCODE='23514';END IF;
 IF EXISTS(SELECT 1 FROM app.provider_usage_rates WHERE tenant_id=app.current_tenant_id() AND workspace_id=p_workspace
  AND configuration_id=p_configuration AND version=v_version AND (currency<>v_currency OR provenance<>v_source)) THEN
  RAISE EXCEPTION 'Immutable quote denomination' USING ERRCODE='40001';END IF;
 FOR rate IN SELECT * FROM jsonb_array_elements(p_policy->'rates') LOOP
  IF jsonb_typeof(rate)<>'object' OR (SELECT array_agg(k ORDER BY k) FROM jsonb_object_keys(rate) k)<>ARRAY['operation','unit_atoms']
   OR rate->>'operation' IS NULL OR rate->>'operation' NOT IN ('schema','inventory','bank_page','balance','enrichment_read','profile_read',
    'profile_create','session_issue','session_check','environment_check','privacy_revoke','privacy_delete','synthetic_read')
   OR rate->>'unit_atoms' IS NULL OR rate->>'unit_atoms' !~ '^(0|[1-9][0-9]{0,12})$' OR (rate->>'unit_atoms')::numeric>1e12 THEN
   RAISE EXCEPTION 'Invalid usage rate' USING ERRCODE='23514';END IF;
  SELECT * INTO old_rate FROM app.provider_usage_rates WHERE tenant_id=app.current_tenant_id() AND workspace_id=p_workspace
   AND configuration_id=p_configuration AND app.provider_usage_rates.version=v_version AND operation=rate->>'operation';
  IF FOUND AND (old_rate.unit_atoms<>(rate->>'unit_atoms')::numeric OR old_rate.currency<>v_currency OR old_rate.provenance<>v_source) THEN
   RAISE EXCEPTION 'Immutable usage quote' USING ERRCODE='40001';END IF;
  INSERT INTO app.provider_usage_rates(tenant_id,workspace_id,configuration_id,version,provenance,operation,unit_atoms,currency)
   VALUES(app.current_tenant_id(),p_workspace,p_configuration,v_version,v_source,rate->>'operation',(rate->>'unit_atoms')::numeric,v_currency)
   ON CONFLICT DO NOTHING;
 END LOOP;
 INSERT INTO app.provider_usage_policies(tenant_id,workspace_id,configuration_id,revision,configured_by,window_start,window_end,
  max_attempts,max_estimated_atoms,currency,rate_card_version) VALUES(app.current_tenant_id(),p_workspace,p_configuration,
  p_expected+1,app.tenant_actor_id(),start_time,end_time,a,cost,v_currency,v_version)
 ON CONFLICT(tenant_id,workspace_id,configuration_id) DO UPDATE SET revision=EXCLUDED.revision,configured_by=EXCLUDED.configured_by,
  window_start=EXCLUDED.window_start,window_end=EXCLUDED.window_end,max_attempts=EXCLUDED.max_attempts,
  max_estimated_atoms=EXCLUDED.max_estimated_atoms,currency=EXCLUDED.currency,rate_card_version=EXCLUDED.rate_card_version;
 RETURN p_expected+1;
END $$;

-- Private trusted seam. Privacy worker functions may call only after their own
-- job authorization; no direct app/worker EXECUTE and no caller-selected URL.
CREATE FUNCTION app.provider_usage_reserve_internal(p_workspace uuid,p_configuration uuid,p_binding uuid,p_operation text,p_key uuid,p_actor uuid)
 RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE policy app.provider_usage_policies;rate app.provider_usage_rates;counted bigint;cost numeric;result uuid;exempt boolean; BEGIN
 IF p_operation IS NULL OR p_operation NOT IN ('schema','inventory','bank_page','balance','enrichment_read','profile_read',
  'profile_create','session_issue','session_check','environment_check','privacy_revoke','privacy_delete','synthetic_read') OR p_key IS NULL
  OR p_actor IS NULL OR app.current_tenant_id() IS NULL THEN RAISE EXCEPTION 'Invalid usage attempt' USING ERRCODE='23514';END IF;
 exempt=p_operation IN ('privacy_revoke','privacy_delete');
 PERFORM pg_advisory_xact_lock(hashtextextended('provider-usage:'||app.current_tenant_id()||':'||p_workspace||':'||p_configuration,0));
 -- Reusing a request key must never dispatch another HTTP attempt.
 IF EXISTS(SELECT 1 FROM app.provider_usage_events WHERE tenant_id=app.current_tenant_id() AND workspace_id=p_workspace
  AND configuration_id=p_configuration AND request_key=p_key) THEN RETURN NULL;END IF;
 SELECT * INTO policy FROM app.provider_usage_policies WHERE tenant_id=app.current_tenant_id() AND workspace_id=p_workspace
  AND configuration_id=p_configuration AND clock_timestamp()>=window_start AND clock_timestamp()<window_end FOR SHARE;
 IF FOUND THEN
  SELECT * INTO rate FROM app.provider_usage_rates WHERE tenant_id=app.current_tenant_id() AND workspace_id=p_workspace
   AND configuration_id=p_configuration AND version=policy.rate_card_version AND operation=p_operation;
  IF rate.unit_atoms IS NOT NULL AND rate.currency IS DISTINCT FROM policy.currency THEN
   RAISE EXCEPTION 'Usage quote denomination changed' USING ERRCODE='40001';END IF;
  IF NOT exempt THEN
   SELECT count(*),COALESCE(sum(estimated_atoms),0) INTO counted,cost FROM app.provider_usage_events
    WHERE tenant_id=app.current_tenant_id() AND workspace_id=p_workspace AND configuration_id=p_configuration
     AND NOT budget_exempt AND started_at>=policy.window_start AND started_at<policy.window_end;
   IF policy.max_attempts IS NOT NULL AND counted>=policy.max_attempts OR policy.max_estimated_atoms IS NOT NULL
    AND (rate.unit_atoms IS NULL OR EXISTS(SELECT 1 FROM app.provider_usage_events WHERE tenant_id=app.current_tenant_id()
     AND workspace_id=p_workspace AND configuration_id=p_configuration AND NOT budget_exempt
     AND started_at>=policy.window_start AND started_at<policy.window_end AND (estimated_atoms IS NULL OR currency<>policy.currency))
     OR cost+rate.unit_atoms>policy.max_estimated_atoms) THEN RETURN NULL;END IF;
  END IF;
 END IF;
 INSERT INTO app.provider_usage_events(tenant_id,workspace_id,configuration_id,binding_id,actor_id,request_key,operation,
  estimated_atoms,currency,rate_card_version,budget_exempt) VALUES(app.current_tenant_id(),p_workspace,p_configuration,p_binding,p_actor,
  p_key,p_operation,rate.unit_atoms,rate.currency,rate.version,exempt) RETURNING id INTO result;
 RETURN result;
END $$;

CREATE FUNCTION app.provider_usage_reserve(p_workspace uuid,p_configuration uuid,p_operation text,p_key uuid)
 RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 IF p_operation IN ('privacy_revoke','privacy_delete') THEN RAISE EXCEPTION 'Privacy worker authorization required' USING ERRCODE='42501';END IF;
 PERFORM app.provider_usage_require(p_workspace,p_configuration,p_operation IN ('schema','profile_read','profile_create','session_issue','session_check','environment_check'));
 RETURN app.provider_usage_reserve_internal(p_workspace,p_configuration,NULL,p_operation,p_key,app.tenant_actor_id());
END $$;

CREATE FUNCTION app.provider_usage_finish_internal(p_tenant uuid,p_id uuid,p_outcome text,p_duration integer)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 IF p_outcome IS NULL OR p_outcome NOT IN ('success','transient','denied','invalid','unknown') OR p_duration IS NULL OR p_duration<0 THEN
  RAISE EXCEPTION 'Invalid usage outcome' USING ERRCODE='23514';END IF;
 UPDATE app.provider_usage_events SET outcome=p_outcome,duration_ms=p_duration,finished_at=clock_timestamp()
  WHERE tenant_id=p_tenant AND id=p_id AND finished_at IS NULL;
END $$;
CREATE FUNCTION app.provider_usage_finish(p_id uuid,p_outcome text,p_duration integer)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ DECLARE row app.provider_usage_events;BEGIN
 SELECT * INTO row FROM app.provider_usage_events WHERE tenant_id=app.current_tenant_id() AND id=p_id AND actor_id=app.tenant_actor_id();
 IF NOT FOUND THEN RETURN;END IF;
 PERFORM app.provider_usage_require(row.workspace_id,row.configuration_id,true);
 PERFORM app.provider_usage_finish_internal(row.tenant_id,p_id,p_outcome,p_duration);
END $$;

CREATE FUNCTION worker.provider_usage_reserve(p_principal uuid,p_tenant uuid,p_run uuid,p_lease uuid,p_operation text,p_key uuid)
 RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE work app.sync_work;proof jsonb;cfg uuid;workspace uuid;result uuid;BEGIN
 work=worker.sync_access(p_principal,p_tenant,p_run);
 IF p_operation IN ('privacy_revoke','privacy_delete') OR NOT work.active OR p_lease IS NULL OR work.lease_id IS NULL OR work.lease_until IS NULL OR work.lease_id IS DISTINCT FROM p_lease
  OR work.lease_until<=clock_timestamp() THEN RAISE EXCEPTION 'Usage worker denied' USING ERRCODE='42501';END IF;
 proof=app.sync_source_lock(p_tenant,work.binding_id);
 IF proof IS DISTINCT FROM work.source_proof THEN RAISE EXCEPTION 'Usage source changed' USING ERRCODE='42501';END IF;
 SELECT configuration_id,workspace_id INTO cfg,workspace FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=work.binding_id;
 result=app.provider_usage_reserve_internal(workspace,cfg,work.binding_id,p_operation,p_key,work.actor_id);
 UPDATE app.provider_usage_events SET run_id=p_run WHERE tenant_id=p_tenant AND id=result;
 RETURN result;
END $$;
CREATE FUNCTION worker.provider_usage_finish(p_principal uuid,p_tenant uuid,p_run uuid,p_id uuid,p_outcome text,p_duration integer)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ DECLARE work app.sync_work;BEGIN
 work=worker.sync_access(p_principal,p_tenant,p_run);
 IF NOT EXISTS(SELECT 1 FROM app.provider_usage_events WHERE tenant_id=p_tenant AND id=p_id AND binding_id=work.binding_id
  AND actor_id=work.actor_id AND run_id=p_run) THEN RETURN;END IF;
 PERFORM app.provider_usage_finish_internal(p_tenant,p_id,p_outcome,p_duration);
END $$;

CREATE FUNCTION app.provider_usage_summary(p_workspace uuid,p_configuration uuid)
 RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE policy app.provider_usage_policies;result jsonb;BEGIN
 PERFORM app.provider_usage_require(p_workspace,p_configuration,true);
 SELECT * INTO policy FROM app.provider_usage_policies WHERE tenant_id=app.current_tenant_id() AND workspace_id=p_workspace
  AND configuration_id=p_configuration;
 SELECT COALESCE(jsonb_agg(to_jsonb(v)),'[]') INTO result FROM (SELECT operation,outcome,count(*) AS reservations,
  count(finished_at) AS finished,count(*) FILTER (WHERE estimated_atoms IS NULL) AS unpriced,
  bool_and(estimated_atoms IS NOT NULL) AS estimate_complete,sum(estimated_atoms)::text AS estimated_atoms,currency,min(started_at) AS oldest_started_at
  FROM app.provider_usage_events WHERE tenant_id=app.current_tenant_id() AND workspace_id=p_workspace AND configuration_id=p_configuration
   AND (policy.revision IS NULL OR started_at>=policy.window_start AND started_at<policy.window_end)
  GROUP BY operation,outcome,currency ORDER BY operation,outcome,currency) v;
 RETURN jsonb_build_object('policy_revision',policy.revision,'window_start',policy.window_start,'window_end',policy.window_end,
  'max_attempts',policy.max_attempts,'max_estimated_atoms',policy.max_estimated_atoms::text,'currency',policy.currency,
  'groups',result,'estimate_atom_scale',6,'invoiced_cost',NULL,'actual_upstream_delivery','unknown');
END $$;

CREATE FUNCTION worker.provider_usage_workloads(p_principal uuid,p_tenant uuid)
 RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE sync_count bigint;sync_time timestamptz;webhook_count bigint;webhook_time timestamptz;BEGIN
 IF session_user<>'fincopilot_worker' OR NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=session_user
  AND NOT rolsuper AND NOT rolbypassrls AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication)
  OR NOT EXISTS(SELECT 1 FROM worker.principals WHERE id=p_principal AND tenant_id=p_tenant AND status='active' AND db_role=session_user)
  OR NOT EXISTS(SELECT 1 FROM app.tenants WHERE id=p_tenant AND status='active') THEN
  RAISE EXCEPTION 'Workload observation denied' USING ERRCODE='42501';END IF;
 SELECT count(*),CASE WHEN count(*)=count(r.started_at) THEN min(r.started_at) END
  INTO sync_count,sync_time FROM app.sync_work w
  JOIN app.sync_runs r ON r.tenant_id=w.tenant_id AND r.binding_id=w.binding_id AND r.id=w.run_id
  WHERE w.tenant_id=p_tenant AND w.principal_id=p_principal AND w.active;
 SELECT count(*),min(e.received_at) INTO webhook_count,webhook_time FROM app.webhook_deliveries d
  JOIN app.webhook_subscriptions s ON s.tenant_id=d.tenant_id AND s.id=d.subscription_id
  JOIN app.webhook_events e ON e.tenant_id=d.tenant_id AND e.id=d.event_id
  WHERE d.tenant_id=p_tenant AND s.worker_principal_id=p_principal AND d.state IN ('pending','claimed','published');
 RETURN jsonb_build_array(jsonb_build_object('kind','sync','count',sync_count,'oldest',extract(epoch FROM sync_time)),
  jsonb_build_object('kind','webhook','count',webhook_count,'oldest',extract(epoch FROM webhook_time)));
END $$;
"""
