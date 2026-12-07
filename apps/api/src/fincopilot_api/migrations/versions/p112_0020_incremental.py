"""Durable incremental requests, periodic reconciliation and shared cooldowns."""

from alembic import op

revision = "p112_0020"
down_revision = "p111_0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(AUTHORITY)
    op.execute(WRAPPERS)
    op.execute(POLICIES)
    op.execute(POLL)
    for table in (
        "sync_polling_policies",
        "sync_refresh_requests",
        "sync_source_cooldowns",
        "sync_provider_cooldowns",
    ):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(
            f"CREATE POLICY maintenance ON app.{table} TO fincopilot_migrator "
            "USING(true) WITH CHECK(true)"
        )
    for signature in (
        "incremental_enroll(uuid,uuid,integer,uuid)",
        "incremental_request(uuid,uuid)",
        "incremental_status(uuid)",
        "incremental_stop(uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")
    for signature in (
        "sync_claim(uuid,uuid,uuid)",
        "sync_commit(uuid,uuid,uuid,uuid,integer,jsonb,bytea,text,text,boolean)",
        "sync_failed(uuid,uuid,uuid,uuid,boolean,integer,text)",
        "sync_pending(uuid,uuid,text)",
        "incremental_poll(uuid,uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION worker.{signature} FROM PUBLIC,fincopilot_app")
        op.execute(
            "DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN "
            f"GRANT EXECUTE ON FUNCTION worker.{signature} TO fincopilot_worker; END IF; END $$;"
        )
    for signature in (
        "sync_claim_pre_incremental(uuid,uuid,uuid)",
        "sync_commit_pre_incremental(uuid,uuid,uuid,uuid,integer,jsonb,bytea,text,text,boolean)",
        "sync_failed_pre_incremental(uuid,uuid,uuid,uuid,boolean,integer,text)",
        "sync_pending_pre_incremental(uuid,uuid,text)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION worker.{signature} FROM PUBLIC,fincopilot_app")
        op.execute(
            "DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN "
            f"REVOKE ALL ON FUNCTION worker.{signature} FROM fincopilot_worker; END IF; END $$;"
        )


def downgrade() -> None:
    raise RuntimeError("Polling/checkpoint history requires forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.sync_polling_policies (
 id uuid PRIMARY KEY, tenant_id uuid NOT NULL, binding_id uuid NOT NULL,
 actor_id uuid NOT NULL, principal_id uuid NOT NULL, source_proof jsonb NOT NULL,
 interval_seconds integer NOT NULL CHECK(interval_seconds BETWEEN 60 AND 86400),
 enabled boolean NOT NULL DEFAULT true, next_due timestamptz NOT NULL DEFAULT clock_timestamp(),
 requested_seq bigint NOT NULL DEFAULT 0 CHECK(requested_seq>=0),
 completed_seq bigint NOT NULL DEFAULT 0 CHECK(completed_seq BETWEEN 0 AND requested_seq),
 active_run uuid, active_target bigint NOT NULL DEFAULT 0 CHECK(active_target BETWEEN 0 AND requested_seq),
 last_run uuid, error_code text CHECK(error_code IN ('access_changed','sync_failed','stopped')),
 UNIQUE(tenant_id,binding_id,id),
 FOREIGN KEY(tenant_id,binding_id) REFERENCES app.provider_source_bindings(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,actor_id) REFERENCES app.tenant_memberships(tenant_id,user_id),
 FOREIGN KEY(tenant_id,principal_id) REFERENCES worker.principals(tenant_id,id),
 FOREIGN KEY(tenant_id,binding_id,active_run) REFERENCES app.sync_runs(tenant_id,binding_id,id),
 FOREIGN KEY(tenant_id,binding_id,last_run) REFERENCES app.sync_runs(tenant_id,binding_id,id)
);
CREATE UNIQUE INDEX sync_one_poll_policy ON app.sync_polling_policies(tenant_id,binding_id) WHERE enabled;
CREATE TABLE app.sync_refresh_requests (
 tenant_id uuid NOT NULL, binding_id uuid NOT NULL, policy_id uuid NOT NULL,
 request_key uuid NOT NULL, sequence bigint NOT NULL CHECK(sequence>0),
 reason text NOT NULL CHECK(reason IN ('manual','webhook','scheduled')),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,binding_id,request_key), UNIQUE(policy_id,sequence),
 FOREIGN KEY(tenant_id,binding_id,policy_id) REFERENCES app.sync_polling_policies(tenant_id,binding_id,id) ON DELETE CASCADE
);
CREATE TABLE app.sync_source_cooldowns (
 tenant_id uuid NOT NULL, binding_id uuid NOT NULL, not_before timestamptz NOT NULL,
 failures integer NOT NULL CHECK(failures BETWEEN 0 AND 1000),
 PRIMARY KEY(tenant_id,binding_id),
 FOREIGN KEY(tenant_id,binding_id) REFERENCES app.provider_source_bindings(tenant_id,id) ON DELETE CASCADE
);
CREATE TABLE app.sync_provider_cooldowns (
 tenant_id uuid NOT NULL, configuration_id uuid NOT NULL, not_before timestamptz NOT NULL,
 failures integer NOT NULL CHECK(failures BETWEEN 0 AND 1000),
 PRIMARY KEY(tenant_id,configuration_id),
 FOREIGN KEY(tenant_id,configuration_id) REFERENCES app.provider_configurations(tenant_id,id) ON DELETE CASCADE
);
CREATE FUNCTION app.sync_poll_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$ BEGIN
 IF (to_jsonb(NEW)-'enabled'-'next_due'-'requested_seq'-'completed_seq'-'active_run'-'active_target'-'last_run'-'error_code')
  IS DISTINCT FROM (to_jsonb(OLD)-'enabled'-'next_due'-'requested_seq'-'completed_seq'-'active_run'-'active_target'-'last_run'-'error_code')
  OR (NOT OLD.enabled AND NEW.enabled) OR NEW.requested_seq<OLD.requested_seq OR NEW.completed_seq<OLD.completed_seq
  OR (OLD.active_run IS NOT NULL AND NEW.active_run=OLD.active_run AND NEW.active_target<>OLD.active_target) THEN
  RAISE EXCEPTION 'Immutable polling authority' USING ERRCODE='23514'; END IF;
 RETURN NEW; END $$;
REVOKE ALL ON FUNCTION app.sync_poll_guard() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER sync_poll_guard BEFORE UPDATE ON app.sync_polling_policies FOR EACH ROW EXECUTE FUNCTION app.sync_poll_guard();
CREATE TRIGGER sync_request_guard BEFORE UPDATE ON app.sync_refresh_requests FOR EACH ROW EXECUTE FUNCTION app.sync_observation_guard();
"""

AUTHORITY = r"""
CREATE FUNCTION worker.sync_poll_principal(p_principal uuid,p_tenant uuid) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 IF session_user<>'fincopilot_worker' OR NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=session_user
  AND NOT rolsuper AND NOT rolbypassrls AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication) THEN
  RAISE EXCEPTION 'Polling denied' USING ERRCODE='42501'; END IF;
 PERFORM 1 FROM worker.principals WHERE tenant_id=p_tenant AND id=p_principal AND db_role=session_user AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Polling denied' USING ERRCODE='42501'; END IF;
END $$;
REVOKE ALL ON FUNCTION worker.sync_poll_principal(uuid,uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.sync_poll_policy(p_id uuid) RETURNS app.sync_polling_policies
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE p app.sync_polling_policies; proof jsonb; BEGIN
 SELECT * INTO p FROM app.sync_polling_policies WHERE tenant_id=app.current_tenant_id() AND id=p_id;
 IF NOT FOUND OR p.actor_id IS DISTINCT FROM app.tenant_actor_id() THEN RAISE EXCEPTION 'Polling denied' USING ERRCODE='42501'; END IF;
 proof=app.sync_source_lock(p.tenant_id,p.binding_id);
 SELECT * INTO p FROM app.sync_polling_policies WHERE id=p_id FOR UPDATE;
 IF NOT p.enabled OR proof IS DISTINCT FROM p.source_proof OR NOT EXISTS(SELECT 1 FROM worker.principals
  WHERE tenant_id=p.tenant_id AND id=p.principal_id AND status='active' AND db_role='fincopilot_worker') THEN
  RAISE EXCEPTION 'Stale polling policy' USING ERRCODE='42501'; END IF;
 RETURN p;
END $$;
REVOKE ALL ON FUNCTION app.sync_poll_policy(uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.sync_refresh_record(p_id uuid,p_key uuid,p_reason text) RETURNS bigint
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE p app.sync_polling_policies; old app.sync_refresh_requests; seq bigint; BEGIN
 p=app.sync_poll_policy(p_id);
 IF p_key IS NULL OR p_reason IS NULL OR p_reason NOT IN ('manual','webhook','scheduled') THEN
  RAISE EXCEPTION 'Invalid refresh request' USING ERRCODE='23514'; END IF;
 SELECT * INTO old FROM app.sync_refresh_requests WHERE tenant_id=p.tenant_id AND binding_id=p.binding_id AND request_key=p_key;
 IF FOUND THEN
  IF old.policy_id<>p.id OR old.reason<>p_reason THEN RAISE EXCEPTION 'Stale refresh request' USING ERRCODE='42501'; END IF;
  RETURN old.sequence;
 END IF;
 seq=p.requested_seq+1;
 INSERT INTO app.sync_refresh_requests(tenant_id,binding_id,policy_id,request_key,sequence,reason)
 VALUES(p.tenant_id,p.binding_id,p.id,p_key,seq,p_reason);
 UPDATE app.sync_polling_policies SET requested_seq=seq WHERE id=p.id;
 RETURN seq;
END $$;
REVOKE ALL ON FUNCTION app.sync_refresh_record(uuid,uuid,text) FROM PUBLIC,fincopilot_app;
"""

WRAPPERS = r"""
ALTER FUNCTION worker.sync_claim(uuid,uuid,uuid) RENAME TO sync_claim_pre_incremental;
ALTER FUNCTION worker.sync_commit(uuid,uuid,uuid,uuid,integer,jsonb,bytea,text,text,boolean) RENAME TO sync_commit_pre_incremental;
ALTER FUNCTION worker.sync_failed(uuid,uuid,uuid,uuid,boolean,integer,text) RENAME TO sync_failed_pre_incremental;
ALTER FUNCTION worker.sync_pending(uuid,uuid,text) RENAME TO sync_pending_pre_incremental;
CREATE FUNCTION worker.sync_claim(p_principal uuid,p_tenant uuid,p_run uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE w app.sync_work; cfg uuid; BEGIN
 w=worker.sync_access(p_principal,p_tenant,p_run);
 SELECT configuration_id INTO cfg FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=w.binding_id;
 IF EXISTS(SELECT 1 FROM app.sync_source_cooldowns WHERE tenant_id=p_tenant AND binding_id=w.binding_id AND not_before>clock_timestamp())
  OR EXISTS(SELECT 1 FROM app.sync_provider_cooldowns WHERE tenant_id=p_tenant AND configuration_id=cfg AND not_before>clock_timestamp()) THEN RETURN NULL; END IF;
 RETURN worker.sync_claim_pre_incremental(p_principal,p_tenant,p_run);
END $$;
CREATE FUNCTION worker.sync_commit(p_principal uuid,p_tenant uuid,p_run uuid,p_lease uuid,p_revision integer,
 p_page jsonb,p_cursor bytea,p_request_digest text,p_next_digest text,p_exhausted boolean) RETURNS text
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE w app.sync_work; cfg uuid; result text; BEGIN
 result=worker.sync_commit_pre_incremental(p_principal,p_tenant,p_run,p_lease,p_revision,p_page,p_cursor,p_request_digest,p_next_digest,p_exhausted);
 SELECT * INTO w FROM app.sync_work WHERE tenant_id=p_tenant AND run_id=p_run;
 SELECT configuration_id INTO cfg FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=w.binding_id;
 UPDATE app.sync_provider_cooldowns SET failures=0 WHERE tenant_id=p_tenant AND configuration_id=cfg;
 UPDATE app.sync_source_cooldowns SET failures=0 WHERE tenant_id=p_tenant AND binding_id=w.binding_id;
 RETURN result;
END $$;
CREATE FUNCTION worker.sync_failed(p_principal uuid,p_tenant uuid,p_run uuid,p_lease uuid,p_terminal boolean,p_delay integer,p_code text)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE w app.sync_work; cfg uuid; count integer; delay integer; BEGIN
 w=worker.sync_access(p_principal,p_tenant,p_run);
 PERFORM worker.sync_failed_pre_incremental(p_principal,p_tenant,p_run,p_lease,p_terminal,p_delay,p_code);
 IF w.lease_id IS NULL OR p_lease IS NULL OR w.lease_id IS DISTINCT FROM p_lease OR w.lease_until<=clock_timestamp()
  OR p_code IS DISTINCT FROM 'temporarily_unavailable' THEN RETURN; END IF;
 SELECT configuration_id INTO cfg FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=w.binding_id;
 INSERT INTO app.sync_provider_cooldowns(tenant_id,configuration_id,not_before,failures) VALUES(p_tenant,cfg,clock_timestamp(),0)
 ON CONFLICT DO NOTHING;
 SELECT failures+1 INTO count FROM app.sync_provider_cooldowns WHERE tenant_id=p_tenant AND configuration_id=cfg FOR UPDATE;
 count=LEAST(count,1000);
 delay=GREATEST(p_delay,CASE WHEN count>=5 THEN LEAST(3600,300*(1<<LEAST(count-5,4))) ELSE 1 END);
 UPDATE app.sync_provider_cooldowns SET failures=count,not_before=GREATEST(not_before,clock_timestamp()+make_interval(secs=>delay))
 WHERE tenant_id=p_tenant AND configuration_id=cfg;
 INSERT INTO app.sync_source_cooldowns(tenant_id,binding_id,not_before,failures)
 VALUES(p_tenant,w.binding_id,clock_timestamp()+make_interval(secs=>delay),1)
 ON CONFLICT(tenant_id,binding_id) DO UPDATE SET failures=LEAST(app.sync_source_cooldowns.failures+1,1000),
 not_before=GREATEST(app.sync_source_cooldowns.not_before,EXCLUDED.not_before);
END $$;
CREATE FUNCTION worker.sync_pending(p_principal uuid,p_tenant uuid,p_kind text) RETURNS SETOF uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM worker.sync_poll_principal(p_principal,p_tenant);
 IF p_kind IS NULL OR p_kind NOT IN ('initial','historical','incremental') THEN RAISE EXCEPTION 'Invalid sync kind' USING ERRCODE='23514'; END IF;
 RETURN QUERY SELECT w.run_id FROM app.sync_work w JOIN app.sync_runs r ON r.id=w.run_id
 JOIN app.provider_source_bindings b ON b.tenant_id=w.tenant_id AND b.id=w.binding_id
 LEFT JOIN app.sync_source_cooldowns s ON s.tenant_id=b.tenant_id AND s.binding_id=b.id
 LEFT JOIN app.sync_provider_cooldowns c ON c.tenant_id=b.tenant_id AND c.configuration_id=b.configuration_id
 WHERE w.tenant_id=p_tenant AND w.principal_id=p_principal AND r.kind=p_kind AND w.active
 AND w.not_before<=clock_timestamp() AND (w.lease_until IS NULL OR w.lease_until<=clock_timestamp())
 AND (s.not_before IS NULL OR s.not_before<=clock_timestamp()) AND (c.not_before IS NULL OR c.not_before<=clock_timestamp())
 ORDER BY w.run_id LIMIT 20;
END $$;
"""

POLICIES = r"""
CREATE FUNCTION app.incremental_enroll(p_binding uuid,p_principal uuid,p_interval integer,p_key uuid) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb; old app.sync_polling_policies; BEGIN
 proof=app.sync_source_lock(app.current_tenant_id(),p_binding);
 IF p_key IS NULL OR p_interval IS NULL OR p_interval NOT BETWEEN 60 AND 86400 THEN RAISE EXCEPTION 'Invalid polling policy' USING ERRCODE='23514'; END IF;
 PERFORM 1 FROM worker.principals WHERE tenant_id=app.current_tenant_id() AND id=p_principal AND status='active' AND db_role='fincopilot_worker' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Polling denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO old FROM app.sync_polling_policies WHERE tenant_id=app.current_tenant_id() AND id=p_key;
 IF FOUND THEN
  IF NOT old.enabled OR old.binding_id<>p_binding OR old.principal_id<>p_principal OR old.interval_seconds<>p_interval
   OR old.source_proof IS DISTINCT FROM proof THEN RAISE EXCEPTION 'Stale polling intent' USING ERRCODE='42501'; END IF;
  RETURN old.id;
 END IF;
 INSERT INTO app.sync_polling_policies(id,tenant_id,binding_id,actor_id,principal_id,source_proof,interval_seconds)
 VALUES(p_key,app.current_tenant_id(),p_binding,app.tenant_actor_id(),p_principal,proof,p_interval);
 RETURN p_key;
END $$;
CREATE FUNCTION app.incremental_request(p_id uuid,p_key uuid) RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$ BEGIN RETURN app.sync_refresh_record(p_id,p_key,'manual'); END $$;
CREATE FUNCTION app.incremental_status(p_id uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$ DECLARE p app.sync_polling_policies; cfg uuid; proof jsonb; cooldown timestamptz; BEGIN
 SELECT * INTO p FROM app.sync_polling_policies WHERE tenant_id=app.current_tenant_id() AND id=p_id;
 IF NOT FOUND OR p.actor_id IS DISTINCT FROM app.tenant_actor_id() THEN RAISE EXCEPTION 'Polling denied' USING ERRCODE='42501'; END IF;
 proof=app.sync_source_lock(p.tenant_id,p.binding_id);
 IF proof IS DISTINCT FROM p.source_proof THEN RAISE EXCEPTION 'Stale polling status' USING ERRCODE='42501'; END IF;
 SELECT configuration_id INTO cfg FROM app.provider_source_bindings WHERE tenant_id=p.tenant_id AND id=p.binding_id;
 SELECT GREATEST((SELECT not_before FROM app.sync_source_cooldowns WHERE tenant_id=p.tenant_id AND binding_id=p.binding_id),
  (SELECT not_before FROM app.sync_provider_cooldowns WHERE tenant_id=p.tenant_id AND configuration_id=cfg)) INTO cooldown;
 RETURN jsonb_build_object('id',p.id,'enabled',p.enabled,'requested',p.requested_seq,'completed',p.completed_seq,
  'active_run',p.active_run,'active_target',p.active_target,'last_run',p.last_run,'next_due',p.next_due,
  'not_before',cooldown,'error_code',p.error_code,'scope','all_available','mode','overlapping_snapshot',
  'provider_refresh_supported',false);
END $$;
CREATE FUNCTION app.incremental_stop(p_id uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$ DECLARE p app.sync_polling_policies; captured uuid; BEGIN
 SELECT * INTO p FROM app.sync_polling_policies WHERE tenant_id=app.current_tenant_id() AND id=p_id;
 IF NOT FOUND OR p.actor_id IS DISTINCT FROM app.tenant_actor_id() THEN RAISE EXCEPTION 'Polling denied' USING ERRCODE='42501'; END IF;
 captured=p.active_run;
 -- Match page-commit lock order: work before source lifecycle, policy last.
 IF captured IS NOT NULL THEN PERFORM 1 FROM app.sync_work WHERE tenant_id=p.tenant_id AND run_id=captured FOR UPDATE; END IF;
 PERFORM app.sync_source_lock(p.tenant_id,p.binding_id);
 SELECT * INTO p FROM app.sync_polling_policies WHERE id=p_id FOR UPDATE;
 IF p.active_run IS DISTINCT FROM captured THEN RAISE EXCEPTION 'Polling state changed' USING ERRCODE='40001'; END IF;
 IF captured IS NOT NULL THEN
  UPDATE app.sync_work SET active=false,lease_id=NULL,lease_until=NULL,error_code='access_changed' WHERE run_id=captured AND active;
  IF FOUND THEN UPDATE app.sync_runs SET status='cancelled',started_at=COALESCE(started_at,clock_timestamp()),finished_at=clock_timestamp() WHERE id=captured; END IF;
 END IF;
 UPDATE app.sync_polling_policies SET enabled=false,error_code='stopped' WHERE id=p.id;
END $$;
"""

POLL = r"""
CREATE FUNCTION worker.incremental_poll(p_principal uuid,p_tenant uuid) RETURNS integer
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE candidate record; p app.sync_polling_policies; proof jsonb; b app.provider_source_bindings;
 r app.sync_runs; run uuid; seeded integer=0; BEGIN
 PERFORM worker.sync_poll_principal(p_principal,p_tenant);
 -- Notification IDs are idempotency keys, never financial ordering timestamps.
 FOR candidate IN SELECT e.id,e.binding_id,v.source_proof,policy.id AS policy,policy.actor_id FROM app.webhook_events e
  JOIN app.webhook_deliveries v ON v.event_id=e.id AND v.tenant_id=e.tenant_id
  JOIN app.webhook_subscriptions s ON s.tenant_id=v.tenant_id AND s.id=v.subscription_id
  JOIN app.sync_polling_policies policy ON policy.tenant_id=e.tenant_id AND policy.binding_id=e.binding_id AND policy.enabled AND policy.principal_id=p_principal
  WHERE e.tenant_id=p_tenant AND e.event_type='connection.synced.successful' AND v.state='ready'
  AND s.enabled AND s.worker_principal_id=p_principal AND s.generation=v.subscription_generation
  AND NOT EXISTS(SELECT 1 FROM app.sync_refresh_requests q WHERE q.tenant_id=e.tenant_id AND q.binding_id=e.binding_id AND q.request_key=e.id)
  ORDER BY e.id LIMIT 20 FOR UPDATE OF v LOOP
  PERFORM set_config('fincopilot.user_id',candidate.actor_id::text,true);
  PERFORM set_config('fincopilot.tenant_id',p_tenant::text,true);
  BEGIN
   p=app.sync_poll_policy(candidate.policy);
   IF p.source_proof-'mapping'-'context'-'context_generation' IS DISTINCT FROM candidate.source_proof THEN
    RAISE EXCEPTION 'Stale notification' USING ERRCODE='42501'; END IF;
   PERFORM app.sync_refresh_record(p.id,candidate.id,'webhook');
  EXCEPTION WHEN insufficient_privilege THEN
   UPDATE app.webhook_deliveries SET state='suppressed',completed_at=clock_timestamp() WHERE event_id=candidate.id;
  END;
 END LOOP;
 FOR candidate IN SELECT id,actor_id FROM app.sync_polling_policies WHERE tenant_id=p_tenant AND principal_id=p_principal
  AND enabled AND (next_due<=clock_timestamp() OR requested_seq>completed_seq OR active_run IS NOT NULL)
  ORDER BY next_due,id LIMIT 20 LOOP
  PERFORM set_config('fincopilot.user_id',candidate.actor_id::text,true);
  PERFORM set_config('fincopilot.tenant_id',p_tenant::text,true);
  BEGIN p=app.sync_poll_policy(candidate.id);
  EXCEPTION WHEN insufficient_privilege THEN
   UPDATE app.sync_polling_policies SET enabled=false,error_code='access_changed' WHERE id=candidate.id;
   CONTINUE;
  END;
  IF p.active_run IS NOT NULL THEN
   SELECT * INTO r FROM app.sync_runs WHERE tenant_id=p_tenant AND id=p.active_run;
   IF r.status='complete' AND EXISTS(SELECT 1 FROM app.sync_work WHERE run_id=r.id AND exhausted AND NOT active) THEN
    UPDATE app.sync_polling_policies SET completed_seq=GREATEST(completed_seq,active_target),last_run=active_run,
     active_run=NULL,active_target=0 WHERE id=p.id RETURNING * INTO p;
   ELSIF r.status IN ('failed','cancelled') THEN
    UPDATE app.sync_polling_policies SET enabled=false,error_code='sync_failed',last_run=active_run WHERE id=p.id;
    CONTINUE;
   END IF;
  END IF;
  IF p.next_due<=clock_timestamp() THEN
   -- At most one pending periodic follow-up beyond the active pass's barrier.
   IF p.requested_seq<=GREATEST(p.completed_seq,p.active_target) THEN
    PERFORM app.sync_refresh_record(p.id,gen_random_uuid(),'scheduled');
   END IF;
   UPDATE app.sync_polling_policies SET next_due=clock_timestamp()+make_interval(secs=>interval_seconds) WHERE id=p.id RETURNING * INTO p;
  END IF;
  IF p.active_run IS NOT NULL OR p.requested_seq<=p.completed_seq THEN CONTINUE; END IF;
  SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=p.binding_id;
  PERFORM pg_advisory_xact_lock(hashtextextended('initial-sync:'||b.connection_id::text,0));
  IF EXISTS(SELECT 1 FROM app.sync_work WHERE tenant_id=p_tenant AND connection_id=b.connection_id AND active) THEN CONTINUE; END IF;
  IF EXISTS(SELECT 1 FROM app.sync_source_cooldowns WHERE tenant_id=p_tenant AND binding_id=b.id AND not_before>clock_timestamp()) OR
   EXISTS(SELECT 1 FROM app.sync_provider_cooldowns WHERE tenant_id=p_tenant AND configuration_id=b.configuration_id AND not_before>clock_timestamp()) THEN CONTINUE; END IF;
  proof=p.source_proof;
  INSERT INTO app.sync_runs(tenant_id,workspace_id,binding_id,binding_generation,profile_generation,configuration_generation,
   consent_id,consent_revision,kind,idempotency_key)
  VALUES(p_tenant,b.workspace_id,b.id,(proof->>'binding')::integer,(proof->>'profile')::integer,
   (proof->>'configuration')::integer,(proof->>'consent')::uuid,(proof->>'consent_revision')::integer,'incremental',gen_random_uuid()) RETURNING id INTO run;
  INSERT INTO app.sync_work(run_id,tenant_id,binding_id,connection_id,actor_id,principal_id,source_proof)
  VALUES(run,p_tenant,b.id,b.connection_id,p.actor_id,p.principal_id,proof);
  UPDATE app.sync_polling_policies SET active_run=run,active_target=requested_seq WHERE id=p.id;
  seeded=seeded+1;
 END LOOP;
 RETURN seeded;
END $$;
"""
