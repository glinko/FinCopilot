"""Minimized verified inbox, scoped notification leases and durable wakeups."""

from alembic import op

revision = "p110_0018"
down_revision = "p107_0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(INITIAL_SCOPE)
    op.execute(SCHEMA)
    for table in ("webhook_subscriptions", "webhook_deliveries"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(
            f"CREATE POLICY maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
    op.execute(FUNCTIONS)
    for signature in (
        "webhook_receive(uuid,uuid,uuid,integer,text,jsonb,text)",
        "webhook_claim(uuid,uuid,integer)",
        "webhook_published(uuid,uuid,uuid,uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")
    op.execute(CONSUME)


def downgrade() -> None:
    raise RuntimeError("Inbox history requires forward repair or protected restore")


INITIAL_SCOPE = r"""
-- Preserve every P1-05 empty-Profile predicate. The original ten-way SQL join
-- repeatedly hit statement_timeout inside sandbox_connector_claim under the
-- real broker profile. Separate indexed lookups retain the STABLE snapshot and
-- private SECURITY DEFINER/ACL contract without increasing any query deadline.
CREATE OR REPLACE FUNCTION app.sandbox_connect_valid(p_id uuid) RETURNS boolean
 LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts; c app.provider_profile_contexts;
 cfg app.provider_configurations; p app.provider_profiles;
BEGIN
 SELECT * INTO a FROM app.sandbox_connector_attempts WHERE id=p_id;
 IF NOT FOUND THEN RETURN false; END IF;
 SELECT * INTO c FROM app.provider_profile_contexts WHERE tenant_id=a.tenant_id AND id=a.context_id;
 SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=a.tenant_id AND id=a.configuration_id;
 SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=c.tenant_id AND id=c.profile_id;
 IF NOT COALESCE(c.id IS NOT NULL AND cfg.id IS NOT NULL AND p.id IS NOT NULL
  AND c.state='active' AND c.generation=a.context_generation
  AND p.status='active' AND p.generation=a.profile_generation
  AND cfg.status='active' AND cfg.adapter='quiltt' AND cfg.environment='sandbox'
  AND cfg.generation=a.configuration_generation AND a.expires_at>clock_timestamp(),false) THEN RETURN false; END IF;
 PERFORM 1 FROM app.tenants WHERE id=a.tenant_id AND status='active' AND version=a.tenant_version;
 IF NOT FOUND THEN RETURN false; END IF;
 PERFORM 1 FROM app.tenant_memberships WHERE tenant_id=a.tenant_id AND user_id=a.actor_user_id
  AND status='active' AND version=a.membership_version;
 IF NOT FOUND THEN RETURN false; END IF;
 PERFORM 1 FROM app.workspaces WHERE tenant_id=a.tenant_id AND id=a.workspace_id
  AND owner_user_id=a.actor_user_id AND version=a.workspace_version;
 IF NOT FOUND THEN RETURN false; END IF;
 PERFORM 1 FROM app.memberships WHERE tenant_id=a.tenant_id AND workspace_id=a.workspace_id
  AND user_id=a.actor_user_id AND role='Owner' AND id=a.owner_membership_id;
 IF NOT FOUND THEN RETURN false; END IF;
 PERFORM 1 FROM app.provider_profile_scopes s JOIN app.consents x
  ON (x.tenant_id,x.id)=(s.tenant_id,s.consent_id)
  WHERE s.tenant_id=a.tenant_id AND s.context_id=a.context_id AND s.workspace_id=a.workspace_id
   AND x.revoked_at IS NULL AND x.grantor_user_id=a.actor_user_id AND x.revision=s.consent_revision
   AND x.purpose='financial_data' AND x.policy_version='phase0-synthetic-v1';
 IF NOT FOUND THEN RETURN false; END IF;
 IF (SELECT count(*) FROM app.provider_profile_scopes WHERE context_id=c.id)<>1 THEN RETURN false; END IF;
 IF EXISTS(SELECT 1 FROM app.provider_profile_leases WHERE context_id=c.id) THEN RETURN false; END IF;
 IF EXISTS(SELECT 1 FROM app.provider_source_bindings WHERE profile_id=c.profile_id) THEN RETURN false; END IF;
 RETURN true;
END $$;
REVOKE ALL ON FUNCTION app.sandbox_connect_valid(uuid) FROM PUBLIC,fincopilot_app;
"""


SCHEMA = r"""
CREATE TABLE app.webhook_subscriptions (
 id uuid PRIMARY KEY, tenant_id uuid NOT NULL, configuration_id uuid NOT NULL,
 configuration_generation integer NOT NULL CHECK(configuration_generation>0),
 environment_id varchar(128) NOT NULL CHECK(environment_id ~ '^env_[A-Za-z0-9]{1,120}$'),
 generation integer NOT NULL DEFAULT 1 CHECK(generation>0),
 enabled boolean NOT NULL DEFAULT false, worker_principal_id uuid,
 UNIQUE(tenant_id,id),
 FOREIGN KEY(tenant_id,configuration_id) REFERENCES app.provider_configurations(tenant_id,id),
 FOREIGN KEY(tenant_id,worker_principal_id) REFERENCES worker.principals(tenant_id,id)
);
CREATE FUNCTION app.webhook_subscription_guard() RETURNS trigger LANGUAGE plpgsql
 SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
 IF ROW(NEW.id,NEW.tenant_id,NEW.configuration_id,NEW.configuration_generation,NEW.environment_id)
  IS DISTINCT FROM ROW(OLD.id,OLD.tenant_id,OLD.configuration_id,OLD.configuration_generation,OLD.environment_id)
  OR NEW.generation<>OLD.generation+1 THEN
  RAISE EXCEPTION 'Immutable webhook identity or stale generation' USING ERRCODE='23514'; END IF;
 RETURN NEW; END $$;
REVOKE ALL ON FUNCTION app.webhook_subscription_guard() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER subscription_guard BEFORE UPDATE ON app.webhook_subscriptions
 FOR EACH ROW EXECUTE FUNCTION app.webhook_subscription_guard();
ALTER TABLE app.webhook_events ADD UNIQUE(tenant_id,binding_id,id);
CREATE TABLE app.webhook_deliveries (
 event_id uuid PRIMARY KEY, tenant_id uuid NOT NULL, binding_id uuid NOT NULL,
 subscription_id uuid NOT NULL, subscription_generation integer NOT NULL,
 source_proof jsonb NOT NULL CHECK(jsonb_typeof(source_proof)='object'),
 occurred_at timestamptz NOT NULL, start_date date, end_date date,
 state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','claimed','published','ready','suppressed','dead_letter')),
 attempts integer NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 10),
 claim_id uuid, lease_until timestamptz, completed_at timestamptz,
 FOREIGN KEY(tenant_id,subscription_id) REFERENCES app.webhook_subscriptions(tenant_id,id),
 FOREIGN KEY(tenant_id,binding_id,event_id) REFERENCES app.webhook_events(tenant_id,binding_id,id) ON DELETE CASCADE,
 CHECK((start_date IS NULL AND end_date IS NULL) OR (start_date IS NOT NULL AND end_date IS NOT NULL AND start_date<=end_date)),
 CHECK((claim_id IS NULL)=(lease_until IS NULL))
);
CREATE INDEX webhook_dispatch_pending ON app.webhook_deliveries(subscription_id,state,lease_until,event_id);
CREATE FUNCTION app.webhook_delivery_guard() RETURNS trigger LANGUAGE plpgsql
 SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
 IF (to_jsonb(NEW)-'state'-'attempts'-'claim_id'-'lease_until'-'completed_at') IS DISTINCT FROM
    (to_jsonb(OLD)-'state'-'attempts'-'claim_id'-'lease_until'-'completed_at')
  OR NEW.attempts<OLD.attempts THEN
  RAISE EXCEPTION 'Immutable notification proof' USING ERRCODE='23514'; END IF;
 RETURN NEW; END $$;
REVOKE ALL ON FUNCTION app.webhook_delivery_guard() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER delivery_guard BEFORE UPDATE ON app.webhook_deliveries
 FOR EACH ROW EXECUTE FUNCTION app.webhook_delivery_guard();
"""


FUNCTIONS = r"""
-- No selected-user impersonation, tenant-admin bypass or financial DML. This
-- private gate checks the independently recorded source authorizer and locks
-- authorization roots through the metadata transaction's commit.
CREATE FUNCTION app.webhook_source_lock(p_tenant uuid,p_binding uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE b app.provider_source_bindings; p app.provider_profiles; cfg app.provider_configurations;
 t app.tenants; tm app.tenant_memberships; w app.workspaces; wm app.memberships;
 x app.consents; n app.provider_namespaces; c app.connections; l app.connection_lifecycle;
BEGIN
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=p_binding;
 IF NOT FOUND THEN RAISE EXCEPTION 'Webhook source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=p_tenant AND id=b.profile_id;
 SELECT * INTO t FROM app.tenants WHERE id=p_tenant AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Webhook source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO tm FROM app.tenant_memberships WHERE tenant_id=p_tenant
  AND user_id=p.authorized_user_id AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Webhook source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO w FROM app.workspaces WHERE tenant_id=p_tenant AND id=b.workspace_id
  AND owner_user_id=p.authorized_user_id FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Webhook source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO wm FROM app.memberships WHERE tenant_id=p_tenant AND workspace_id=w.id
  AND user_id=p.authorized_user_id AND role='Owner' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Webhook source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO x FROM app.consents WHERE tenant_id=p_tenant AND workspace_id=w.id
  AND grantor_user_id=p.authorized_user_id AND purpose='financial_data'
  AND policy_version='phase0-synthetic-v1' AND revoked_at IS NULL FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Webhook source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO c FROM app.connections WHERE tenant_id=p_tenant AND id=b.connection_id;
 SELECT * INTO n FROM app.provider_namespaces WHERE tenant_id=p_tenant AND id=c.provider_namespace_id
  AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Webhook source denied' USING ERRCODE='42501'; END IF;
 PERFORM 1 FROM app.connections WHERE tenant_id=p_tenant AND id=c.id AND status='synthetic' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Webhook source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=p_tenant AND id=b.profile_id AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Webhook source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=p_tenant AND id=b.configuration_id
  AND status='active' AND adapter='quiltt' AND environment='sandbox' FOR SHARE;
 IF NOT FOUND OR p.configuration_id IS DISTINCT FROM cfg.id OR n.provider<>'quiltt'
  OR n.environment<>'sandbox' OR n.configuration_ref<>cfg.configuration_ref OR c.provider<>'quiltt' THEN
  RAISE EXCEPTION 'Webhook source denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=p_binding
  AND status='verified' AND proof_digest IS NOT NULL FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Webhook source denied' USING ERRCODE='42501'; END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('connection-lifecycle:'||c.id::text,0));
 SELECT * INTO l FROM app.connection_lifecycle WHERE tenant_id=p_tenant AND connection_id=c.id FOR SHARE;
 IF FOUND AND (l.control<>'enabled' OR l.pending_attempt IS NOT NULL OR l.source_authorization IN ('expired','revoked')) THEN
  RAISE EXCEPTION 'Webhook source denied' USING ERRCODE='42501'; END IF;
 RETURN jsonb_build_object('binding',b.generation,'profile',p.generation,'configuration',cfg.generation,
  'tenant',t.version,'membership',tm.version,'workspace',w.version,'owner_membership',wm.id,
  'consent',x.id,'consent_revision',x.revision,'namespace',n.id,'lifecycle',COALESCE(l.generation,1));
END $$;
REVOKE ALL ON FUNCTION app.webhook_source_lock(uuid,uuid) FROM PUBLIC,fincopilot_app;

CREATE FUNCTION app.webhook_subscription(p_id uuid,p_tenant uuid,p_generation integer)
 RETURNS app.webhook_subscriptions LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE s app.webhook_subscriptions;
BEGIN
 SELECT * INTO s FROM app.webhook_subscriptions WHERE id=p_id AND tenant_id=p_tenant
  AND generation=p_generation AND enabled FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Webhook subscription denied' USING ERRCODE='42501'; END IF;
 RETURN s;
END $$;
REVOKE ALL ON FUNCTION app.webhook_subscription(uuid,uuid,integer) FROM PUBLIC,fincopilot_app;

CREATE FUNCTION app.webhook_receive(p_id uuid,p_tenant uuid,p_cfg uuid,p_generation integer,p_environment text,p_notice jsonb,p_digest text)
 RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE s app.webhook_subscriptions; source uuid; proof jsonb; result uuid; old app.webhook_events;
BEGIN
 IF session_user<>'fincopilot_app' THEN RAISE EXCEPTION 'Webhook receiver denied' USING ERRCODE='42501'; END IF;
 s=app.webhook_subscription(p_id,p_tenant,p_generation);
 IF s.configuration_id IS DISTINCT FROM p_cfg OR s.environment_id IS DISTINCT FROM p_environment
  OR p_digest IS NULL OR p_digest !~ '^[a-f0-9]{64}$' OR jsonb_typeof(p_notice)<>'object'
  OR p_notice->>'external_id' IS NULL OR p_notice->>'external_id' !~ '^[A-Za-z0-9_-]{1,128}$'
  OR p_notice->>'event_type' IS NULL OR p_notice->>'event_type' NOT IN (
   'connection.created','connection.synced.successful','connection.synced.successful.initial',
   'connection.synced.successful.historical','connection.synced.errored.repairable',
   'connection.synced.errored.institution','connection.synced.errored.provider','connection.synced.errored.service',
   'connection.disconnected','account.created','account.reconnected','profile.ready') THEN
  RAISE EXCEPTION 'Webhook metadata denied' USING ERRCODE='23514'; END IF;
 -- Uniqueness includes tenant/config/Profile. No incoming tenant/owner claim.
 IF p_notice->>'record_kind'='connection' THEN
  SELECT b.id INTO source FROM app.provider_source_bindings b JOIN app.provider_profiles p
   ON (p.tenant_id,p.id)=(b.tenant_id,b.profile_id)
   WHERE b.tenant_id=s.tenant_id AND b.configuration_id=s.configuration_id
    AND p.external_id=p_notice->>'profile_id' AND b.external_connection_id=p_notice->>'record_id';
 ELSIF p_notice->>'record_kind'='account' THEN
  SELECT b.id INTO source FROM app.account_external_refs r JOIN app.provider_source_bindings b
   ON (b.tenant_id,b.id)=(r.tenant_id,r.binding_id)
   JOIN app.provider_profiles p ON (p.tenant_id,p.id)=(b.tenant_id,b.profile_id)
   WHERE b.tenant_id=s.tenant_id AND b.configuration_id=s.configuration_id
    AND p.external_id=p_notice->>'profile_id' AND r.external_id=p_notice->>'record_id';
 ELSE RAISE EXCEPTION 'Webhook reference denied' USING ERRCODE='42501'; END IF;
 -- Ambiguous account references cannot be resolved with LIMIT1.
 IF source IS NULL OR (p_notice->>'record_kind'='account' AND (
  SELECT count(*) FROM app.account_external_refs r JOIN app.provider_source_bindings b
   ON (b.tenant_id,b.id)=(r.tenant_id,r.binding_id) JOIN app.provider_profiles p
   ON (p.tenant_id,p.id)=(b.tenant_id,b.profile_id) WHERE b.tenant_id=s.tenant_id
   AND b.configuration_id=s.configuration_id AND p.external_id=p_notice->>'profile_id'
   AND r.external_id=p_notice->>'record_id')<>1) THEN
  RAISE EXCEPTION 'Webhook reference denied' USING ERRCODE='42501'; END IF;
 proof=app.webhook_source_lock(p_tenant,source);
 IF (proof->>'configuration')::integer<>s.configuration_generation THEN
  RAISE EXCEPTION 'Webhook source denied' USING ERRCODE='42501'; END IF;
 INSERT INTO app.webhook_events(tenant_id,binding_id,external_event_id,event_type,verification_digest,verified_at)
  VALUES(p_tenant,source,p_notice->>'external_id',p_notice->>'event_type',p_digest,clock_timestamp())
  ON CONFLICT DO NOTHING RETURNING id INTO result;
 IF result IS NULL THEN
  SELECT * INTO old FROM app.webhook_events WHERE tenant_id=p_tenant AND binding_id=source
   AND external_event_id=p_notice->>'external_id';
  IF old.verification_digest IS DISTINCT FROM p_digest OR old.event_type IS DISTINCT FROM p_notice->>'event_type' THEN
   RAISE EXCEPTION 'Webhook identity conflict' USING ERRCODE='40001'; END IF;
  RETURN old.id;
 END IF;
 INSERT INTO app.webhook_deliveries(event_id,tenant_id,binding_id,subscription_id,subscription_generation,
  source_proof,occurred_at,start_date,end_date)
 VALUES(result,p_tenant,source,s.id,s.generation,proof,(p_notice->>'occurred_at')::timestamptz,
  (p_notice->>'start_date')::date,(p_notice->>'end_date')::date);
 RETURN result;
END $$;

CREATE FUNCTION app.webhook_claim(p_id uuid,p_tenant uuid,p_generation integer)
 RETURNS TABLE(tenant_id uuid,subscription_id uuid,event_id uuid,claim_id uuid)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE s app.webhook_subscriptions; d app.webhook_deliveries; proof jsonb; token uuid;
BEGIN
 s=app.webhook_subscription(p_id,p_tenant,p_generation);
 FOR d IN SELECT * FROM app.webhook_deliveries v WHERE v.subscription_id=s.id AND v.tenant_id=p_tenant
  AND (v.state='pending' OR (v.state IN ('claimed','published') AND v.lease_until<=clock_timestamp()))
  ORDER BY v.event_id LIMIT 20 FOR UPDATE SKIP LOCKED LOOP
  BEGIN proof=app.webhook_source_lock(p_tenant,d.binding_id);
  EXCEPTION WHEN insufficient_privilege THEN proof=NULL; END;
  IF proof IS DISTINCT FROM d.source_proof OR d.subscription_generation<>s.generation THEN
   UPDATE app.webhook_deliveries SET state='suppressed',completed_at=clock_timestamp() WHERE app.webhook_deliveries.event_id=d.event_id;
  ELSIF d.attempts>=10 THEN
   UPDATE app.webhook_deliveries SET state='dead_letter',completed_at=clock_timestamp() WHERE app.webhook_deliveries.event_id=d.event_id;
  ELSE
   token=gen_random_uuid();
   UPDATE app.webhook_deliveries SET state='claimed',attempts=attempts+1,claim_id=token,
    lease_until=clock_timestamp()+interval '60 seconds' WHERE app.webhook_deliveries.event_id=d.event_id;
   tenant_id=p_tenant; subscription_id=s.id; event_id=d.event_id; claim_id=token; RETURN NEXT;
  END IF;
 END LOOP;
END $$;

CREATE FUNCTION app.webhook_published(p_id uuid,p_tenant uuid,p_event uuid,p_claim uuid)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 UPDATE app.webhook_deliveries SET state='published' WHERE tenant_id=p_tenant AND subscription_id=p_id
  AND event_id=p_event AND claim_id=p_claim AND lease_until>clock_timestamp() AND state='claimed';
END $$;
"""


CONSUME = r"""
CREATE FUNCTION worker.webhook_consume(p_principal uuid,p_tenant uuid,p_subscription uuid,p_event uuid,p_claim uuid)
 RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE d app.webhook_deliveries; s app.webhook_subscriptions; proof jsonb;
BEGIN
 IF session_user<>'fincopilot_worker' OR NOT EXISTS(
  SELECT 1 FROM pg_roles WHERE rolname=session_user AND NOT rolsuper AND NOT rolbypassrls
   AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication) THEN
  RAISE EXCEPTION 'Notification worker denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO s FROM app.webhook_subscriptions WHERE tenant_id=p_tenant AND id=p_subscription
  AND worker_principal_id=p_principal AND enabled FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Notification worker denied' USING ERRCODE='42501'; END IF;
 PERFORM 1 FROM worker.principals WHERE tenant_id=p_tenant AND id=p_principal
  AND db_role=session_user AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Notification worker denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO d FROM app.webhook_deliveries WHERE tenant_id=p_tenant AND subscription_id=s.id
  AND event_id=p_event AND claim_id=p_claim FOR UPDATE;
 IF NOT FOUND OR d.subscription_generation<>s.generation OR d.state NOT IN ('claimed','published','ready') THEN
  RAISE EXCEPTION 'Notification claim denied' USING ERRCODE='42501'; END IF;
 BEGIN proof=app.webhook_source_lock(p_tenant,d.binding_id);
 EXCEPTION WHEN insufficient_privilege THEN proof=NULL; END;
 IF proof IS DISTINCT FROM d.source_proof THEN
  UPDATE app.webhook_deliveries SET state='suppressed',completed_at=clock_timestamp() WHERE event_id=d.event_id;
  RETURN 'suppressed';
 END IF;
 IF d.state='ready' THEN RETURN 'duplicate'; END IF;
 IF d.lease_until<=clock_timestamp() THEN RAISE EXCEPTION 'Expired notification claim' USING ERRCODE='42501'; END IF;
 UPDATE app.webhook_deliveries SET state='ready',completed_at=clock_timestamp() WHERE event_id=d.event_id;
 -- This is only a durable wakeup. No facts, status, completeness or cursor change.
 RETURN 'ready';
END $$;
REVOKE ALL ON FUNCTION worker.webhook_consume(uuid,uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;
DO $$ BEGIN
 IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN
  GRANT EXECUTE ON FUNCTION worker.webhook_consume(uuid,uuid,uuid,uuid,uuid) TO fincopilot_worker;
 END IF;
END $$;
"""
