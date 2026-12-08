"""Scoped synthetic privacy jobs, restricted readers and verified erasure stages."""

from alembic import op

revision = "p121_0030"
down_revision = "p122_0029"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for value in (SCHEMA, PROOFS, REQUESTS, WORK, ERASURE, EXPORT, AUDIT):
        op.execute(value)
    for table in (
        "privacy_erasure_audit",
        "privacy_authority",
        "privacy_jobs",
        "privacy_chunks",
        "privacy_intents",
        "privacy_fences",
        "privacy_workers",
    ):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
    op.execute(r"""
DO $$ DECLARE item record; BEGIN
 FOR item IN SELECT p.oid::regprocedure AS signature FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace
  WHERE n.nspname IN ('app','worker') AND p.proname IN
  ('privacy_authority_head','privacy_fence_consent','privacy_owner_proof','privacy_projection','privacy_scope_authority',
   'privacy_authorize','privacy_job_value','privacy_apply_intent_internal','privacy_record_revoke','privacy_existing',
   'privacy_request','privacy_get','privacy_list','privacy_download','privacy_expire','privacy_worker','privacy_claim',
   'privacy_aggregate','privacy_cross_scope','privacy_erase','privacy_export_read','privacy_export_write','privacy_export_rows',
   'privacy_replay_intent','privacy_record_projection_revoke','privacy_projection_revoke_scope','privacy_fail','privacy_transaction_erase_step','privacy_delivery_uncertain','privacy_expire_assigned','privacy_erasure_audit_complete','privacy_erasure_audit_immutable','privacy_verify_erasure_audit') LOOP
  EXECUTE format('REVOKE ALL ON FUNCTION %s FROM PUBLIC,fincopilot_app',item.signature);
 END LOOP;
END $$;
GRANT EXECUTE ON FUNCTION app.privacy_authority_head(),app.privacy_authorize(text,jsonb),
 app.privacy_request(text,jsonb,uuid,text,bigint,integer,text,bigint,text,text),
 app.privacy_record_revoke(bigint,text,text,uuid,uuid),app.privacy_get(uuid),app.privacy_list(integer,integer),
 app.privacy_existing(uuid,text),app.privacy_download(uuid),app.privacy_expire(integer),
 app.privacy_claim(uuid,uuid,uuid),app.privacy_record_projection_revoke(bigint,text,text,uuid,uuid),
 app.privacy_projection_revoke_scope(uuid),app.privacy_delivery_uncertain(uuid,uuid) TO fincopilot_app;
DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN
 GRANT USAGE ON SCHEMA app TO fincopilot_worker;
 GRANT EXECUTE ON FUNCTION app.privacy_authority_head(),worker.privacy_claim(uuid,uuid,uuid,uuid),
 worker.privacy_export_read(uuid,uuid,uuid,uuid),worker.privacy_export_write(uuid,uuid,uuid,uuid,integer,text,bytea,integer,boolean),
 worker.privacy_erase(uuid,uuid,uuid,uuid),worker.privacy_fail(uuid,uuid,uuid,uuid,text),worker.privacy_aggregate(uuid,uuid),worker.privacy_expire(uuid,uuid,integer),worker.privacy_expire_assigned(uuid,integer)
 TO fincopilot_worker;
END IF; END $$;
""")


def downgrade() -> None:
    raise RuntimeError(
        "Privacy suppression authority requires reviewed forward repair; never undo an erasure"
    )


SCHEMA = r"""
CREATE TABLE app.privacy_authority(
 singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),seq bigint NOT NULL DEFAULT 0 CHECK(seq>=0),
 mac text NOT NULL DEFAULT repeat('0',64) CHECK(mac ~ '^[a-f0-9]{64}$')
);
INSERT INTO app.privacy_authority(singleton) VALUES(true);
REVOKE ALL ON app.privacy_authority FROM PUBLIC,fincopilot_app;
CREATE TABLE app.privacy_intents(
 seq bigint PRIMARY KEY CHECK(seq>0),operation_id uuid NOT NULL UNIQUE,tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,
 actor_id uuid NOT NULL,workspace_id uuid NOT NULL,kind text NOT NULL CHECK(kind IN ('revoke','delete','projection_revoke')),consent_id uuid,projection_id uuid,
 previous text NOT NULL CHECK(previous ~ '^[a-f0-9]{64}$'),mac text NOT NULL CHECK(mac ~ '^[a-f0-9]{64}$'),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),CHECK((kind='revoke')=(consent_id IS NOT NULL)),CHECK((kind='projection_revoke')=(projection_id IS NOT NULL))
);
CREATE TABLE app.privacy_jobs(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,requester_id uuid NOT NULL,
 kind text NOT NULL CHECK(kind IN ('export','delete')),scope jsonb NOT NULL CHECK(jsonb_typeof(scope)='object' AND octet_length(scope::text)<512),
 workspace_id uuid NOT NULL,request_id uuid NOT NULL,action_digest text NOT NULL CHECK(action_digest ~ '^[a-f0-9]{64}$'),
 authority jsonb NOT NULL CHECK(octet_length(authority::text)<16384),
 status text NOT NULL DEFAULT 'queued' CHECK(status IN ('queued','running','waiting_external','waiting_backup','ready','completed','failed','expired','cancelled')),
 revision integer NOT NULL DEFAULT 1 CHECK(revision>0),created_at timestamptz NOT NULL DEFAULT clock_timestamp(),updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 artifact_expires_epoch bigint,max_bytes integer NOT NULL CHECK(max_bytes BETWEEN 1024 AND 20000000),
 artifact_key_id text NOT NULL CHECK(artifact_key_id ~ '^[a-f0-9]{64}$'),
 section integer NOT NULL DEFAULT 0 CHECK(section BETWEEN 0 AND 32),cursor text,ordinal integer NOT NULL DEFAULT 0 CHECK(ordinal BETWEEN 0 AND 100000),
 plain_bytes integer NOT NULL DEFAULT 0 CHECK(plain_bytes>=0),erase_phase integer NOT NULL DEFAULT 0 CHECK(erase_phase BETWEEN 0 AND 64),erase_tx_phase integer NOT NULL DEFAULT 0 CHECK(erase_tx_phase BETWEEN 0 AND 12),
 claim_id uuid,lease_until timestamptz,principal_id uuid,principal_generation bigint,registration_generation integer,
 processing_state text NOT NULL DEFAULT 'pending',local_state text NOT NULL DEFAULT 'pending',external_state text NOT NULL DEFAULT 'pending',backup_state text NOT NULL DEFAULT 'pending',
 reason text NOT NULL DEFAULT 'queued',has_external boolean NOT NULL DEFAULT false,
 UNIQUE(tenant_id,id),UNIQUE(tenant_id,requester_id,request_id),
 CHECK((claim_id IS NULL)=(lease_until IS NULL)),CHECK(kind<>'export' OR artifact_expires_epoch IS NOT NULL),
 CHECK(kind<>'delete' OR (artifact_expires_epoch IS NULL AND scope->>'kind'='workspace')),
 CHECK(processing_state IN ('pending','running','confirmed','not_applicable','manual_action','failed')),
 CHECK(local_state IN ('pending','running','confirmed','not_applicable','manual_action','failed')),
 CHECK(external_state IN ('pending','running','confirmed','not_applicable','manual_action','failed')),
 CHECK(backup_state IN ('pending','running','confirmed','not_applicable','manual_action','failed'))
);
CREATE INDEX privacy_workspace_jobs ON app.privacy_jobs(tenant_id,workspace_id,kind,id);
CREATE INDEX privacy_requester_jobs ON app.privacy_jobs(tenant_id,requester_id,id);
CREATE INDEX privacy_pending_jobs ON app.privacy_jobs(tenant_id,status,kind,id);
CREATE INDEX privacy_expired_jobs ON app.privacy_jobs(artifact_expires_epoch,id) WHERE kind='export';
CREATE TABLE app.privacy_chunks(
 tenant_id uuid NOT NULL,job_id uuid NOT NULL,ordinal integer NOT NULL CHECK(ordinal>=0),
 sealed bytea NOT NULL CHECK(octet_length(sealed) BETWEEN 29 AND 262172),plain_bytes integer NOT NULL CHECK(plain_bytes BETWEEN 1 AND 262144),
 PRIMARY KEY(tenant_id,job_id,ordinal),FOREIGN KEY(tenant_id,job_id) REFERENCES app.privacy_jobs(tenant_id,id) ON DELETE CASCADE
);
CREATE TABLE app.privacy_erasure_audit(
 tenant_id uuid NOT NULL,job_id uuid NOT NULL,principal_id uuid NOT NULL,object_kind text NOT NULL CHECK(object_kind IN('binding','profile_scope','profile_lease','connector_attempt','connector_account')),object_id uuid NOT NULL,workspace_id uuid NOT NULL,claim_id uuid NOT NULL,
 principal_generation bigint NOT NULL CHECK(principal_generation>0),registration_generation integer NOT NULL CHECK(registration_generation>0),
 backend_id integer NOT NULL CHECK(backend_id>0),transaction_id bigint NOT NULL CHECK(transaction_id>0),
 verified boolean NOT NULL DEFAULT false,recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,job_id,object_kind,object_id),FOREIGN KEY(tenant_id,job_id) REFERENCES app.privacy_jobs(tenant_id,id) ON DELETE CASCADE
);
CREATE TABLE app.privacy_fences(
 tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,workspace_id uuid NOT NULL,job_id uuid NOT NULL,
 active boolean NOT NULL DEFAULT true,PRIMARY KEY(tenant_id,workspace_id)
);
CREATE TABLE app.privacy_workers(
 tenant_id uuid NOT NULL,principal_id uuid NOT NULL,enabled boolean NOT NULL DEFAULT false,generation integer NOT NULL DEFAULT 1 CHECK(generation>0),
 PRIMARY KEY(tenant_id,principal_id),FOREIGN KEY(tenant_id,principal_id) REFERENCES worker.principals(tenant_id,id) ON DELETE CASCADE
);
CREATE FUNCTION app.privacy_authority_head() RETURNS TABLE(seq bigint,mac text) LANGUAGE sql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$ SELECT a.seq,a.mac FROM app.privacy_authority a WHERE singleton $$;
CREATE FUNCTION app.privacy_fence_consent() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN IF EXISTS(SELECT 1 FROM app.privacy_fences WHERE tenant_id=NEW.tenant_id AND workspace_id=NEW.workspace_id AND active) THEN
 RAISE EXCEPTION 'Privacy processing fence' USING ERRCODE='42501';END IF;RETURN NEW;END $$;
CREATE TRIGGER privacy_delete_fence BEFORE INSERT ON app.consents FOR EACH ROW EXECUTE FUNCTION app.privacy_fence_consent();
"""


PROOFS = r"""
CREATE FUNCTION app.privacy_owner_proof(p_tenant uuid,p_actor uuid,p_workspace uuid,p_consent boolean)
 RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.tenants;m app.tenant_memberships;w app.workspaces;wm app.memberships;c app.consents;marker jsonb;
BEGIN
 IF NOT EXISTS(SELECT 1 FROM infra.environment_guard WHERE singleton AND data_mode='synthetic') THEN RETURN NULL;END IF;
 SELECT * INTO t FROM app.tenants WHERE id=p_tenant AND status='active' FOR SHARE;IF NOT FOUND THEN RETURN NULL;END IF;
 SELECT * INTO m FROM app.tenant_memberships WHERE tenant_id=p_tenant AND user_id=p_actor AND status='active' FOR SHARE;IF NOT FOUND THEN RETURN NULL;END IF;
 SELECT * INTO w FROM app.workspaces WHERE tenant_id=p_tenant AND id=p_workspace AND owner_user_id=p_actor FOR SHARE;IF NOT FOUND THEN RETURN NULL;END IF;
 SELECT * INTO wm FROM app.memberships WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND user_id=p_actor AND role='Owner' FOR SHARE;IF NOT FOUND THEN RETURN NULL;END IF;
 IF p_consent THEN
  SELECT * INTO c FROM app.consents WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND grantor_user_id=p_actor
   AND purpose='financial_data' AND policy_version='phase0-synthetic-v1' AND revoked_at IS NULL FOR SHARE;
  IF NOT FOUND THEN RETURN NULL;END IF;
  SELECT jsonb_build_object('id',id,'at',recorded_at) INTO marker FROM app.event_outbox
   WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND event_version=1 ORDER BY recorded_at DESC,id DESC LIMIT 1;
 END IF;
 RETURN jsonb_build_object('tenant',t.version,'member',m.version,'owner',w.event_generation,
  'membership',wm.id,'disclosure',wm.disclosure_version,'consent',c.id,'consent_revision',c.revision,'marker',marker);
END $$;
CREATE FUNCTION app.privacy_projection(p_tenant uuid,p_actor uuid,p_id uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE g app.business_projections;m app.memberships;t app.tenants;tm app.tenant_memberships;gm app.tenant_memberships;token text;
BEGIN
 IF NOT EXISTS(SELECT 1 FROM infra.environment_guard WHERE singleton AND data_mode='synthetic') THEN RETURN NULL;END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 SELECT * INTO g FROM app.business_projections WHERE tenant_id=p_tenant AND id=p_id AND recipient_id=p_actor;
 IF NOT FOUND OR EXISTS(SELECT 1 FROM app.projection_revocations WHERE tenant_id=p_tenant AND projection_id=g.id) THEN RETURN NULL;END IF;
 SELECT * INTO m FROM app.memberships WHERE tenant_id=p_tenant AND workspace_id=g.business_id AND user_id=p_actor
  AND id=g.membership_id AND disclosure_version=g.membership_version AND role='Accountant' FOR SHARE;
 IF NOT FOUND THEN RETURN NULL;END IF;
 SELECT * INTO t FROM app.tenants WHERE id=p_tenant AND status='active' AND version=g.tenant_version FOR SHARE;IF NOT FOUND THEN RETURN NULL;END IF;
 SELECT * INTO tm FROM app.tenant_memberships WHERE tenant_id=p_tenant AND user_id=p_actor AND status='active' AND version=g.recipient_version FOR SHARE;IF NOT FOUND THEN RETURN NULL;END IF;
 SELECT * INTO gm FROM app.tenant_memberships WHERE tenant_id=p_tenant AND user_id=g.grantor_id AND status='active' AND version=g.grantor_version FOR SHARE;IF NOT FOUND THEN RETURN NULL;END IF;
 PERFORM 1 FROM app.workspaces w JOIN app.memberships x ON x.tenant_id=w.tenant_id AND x.workspace_id=w.id AND x.user_id=w.owner_user_id
  WHERE w.tenant_id=p_tenant AND w.id IN (g.workspace_id,g.business_id) AND w.owner_user_id=g.grantor_id AND x.role='Owner' FOR SHARE OF w,x;
 IF (SELECT count(*) FROM app.workspaces w JOIN app.memberships x ON x.tenant_id=w.tenant_id AND x.workspace_id=w.id AND x.user_id=w.owner_user_id
  WHERE w.tenant_id=p_tenant AND w.id IN(g.workspace_id,g.business_id) AND w.owner_user_id=g.grantor_id AND x.role='Owner')<>(CASE WHEN g.workspace_id=g.business_id THEN 1 ELSE 2 END) THEN RETURN NULL;END IF;
 PERFORM 1 FROM app.consents WHERE tenant_id=p_tenant AND id=g.consent_id AND revision=g.consent_revision
  AND grantor_user_id=g.grantor_id AND workspace_id=g.workspace_id AND purpose='financial_data' AND revoked_at IS NULL FOR SHARE;IF NOT FOUND THEN RETURN NULL;END IF;
 PERFORM 1 FROM app.transactions WHERE tenant_id=p_tenant AND id=g.transaction_id FOR SHARE;
 IF NOT FOUND OR EXISTS(SELECT 1 FROM app.reconciliation_transaction_links WHERE tenant_id=p_tenant AND transaction_id=g.transaction_id) THEN RETURN NULL;END IF;
 PERFORM set_config('fincopilot.tenant_id',p_tenant::text,true);
 token=app.attribution_raw(g.transaction_id)->>'input_token';IF token IS DISTINCT FROM g.input_token THEN RETURN NULL;END IF;
 RETURN jsonb_build_object('workspace_id',g.workspace_id,'value',g.projection||jsonb_build_object('id',g.id),
  'proof',jsonb_build_object('id',g.id,'token',token,'membership',m.id,'generation',m.disclosure_version,
   'tenant',t.version,'grantor',gm.version,'recipient',tm.version,'consent',g.consent_id,'consent_revision',g.consent_revision));
END $$;
CREATE FUNCTION app.privacy_scope_authority(p_tenant uuid,p_actor uuid,p_kind text,p_scope jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb;value jsonb;workspace uuid;
BEGIN
 IF p_kind NOT IN('export','delete') OR jsonb_typeof(p_scope)<>'object' OR (SELECT count(*) FROM jsonb_object_keys(p_scope))<>2 THEN RETURN NULL;END IF;
 IF p_scope->>'kind'='workspace' AND p_scope ? 'workspace_id' THEN
  workspace=(p_scope->>'workspace_id')::uuid;proof=app.privacy_owner_proof(p_tenant,p_actor,workspace,p_kind='export');
 ELSIF p_scope->>'kind'='business_projection' AND p_scope ? 'projection_id' AND p_kind='export' THEN
  value=app.privacy_projection(p_tenant,p_actor,(p_scope->>'projection_id')::uuid);
  proof=value->'proof';workspace=(value->>'workspace_id')::uuid;
 ELSE RETURN NULL;END IF;
 IF proof IS NULL THEN RETURN NULL;END IF;
 RETURN jsonb_build_object('proof',proof,'workspace_id',workspace,'value',value->'value');
END $$;
CREATE FUNCTION app.privacy_authorize(p_kind text,p_scope jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE result jsonb;BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 result=app.privacy_scope_authority(app.current_tenant_id(),app.tenant_actor_id(),p_kind,p_scope);
 IF result IS NULL THEN RAISE EXCEPTION 'Privacy access denied' USING ERRCODE='42501';END IF;
 IF p_kind='delete' AND app.privacy_cross_scope(app.current_tenant_id(),(result->>'workspace_id')::uuid) THEN RAISE EXCEPTION 'Privacy scope conflict' USING ERRCODE='40001';END IF;RETURN result;
END $$;
CREATE FUNCTION app.privacy_job_value(j app.privacy_jobs) RETURNS jsonb LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
SELECT jsonb_build_object('id',j.id,'tenant_id',j.tenant_id,'kind',j.kind,'scope',j.scope,'revision',j.revision,'status',j.status,
 'created_at',j.created_at,'updated_at',j.updated_at,'expires_at',CASE WHEN j.artifact_expires_epoch IS NULL THEN NULL ELSE to_timestamp(j.artifact_expires_epoch) END,
 'stages',jsonb_build_array(
 jsonb_build_object('name','processing','state',j.processing_state,'reason',CASE WHEN j.processing_state='confirmed' THEN 'processing_blocked' ELSE j.reason END),
 jsonb_build_object('name','local','state',j.local_state,'reason',CASE WHEN j.local_state='confirmed' THEN 'verified' ELSE j.reason END),
 jsonb_build_object('name','external','state',j.external_state,'reason',CASE WHEN j.kind='export' THEN 'none' WHEN j.external_state='not_applicable' THEN 'no_external_source' ELSE 'external_not_activated' END),
 jsonb_build_object('name','backup','state',j.backup_state,'reason',CASE WHEN j.kind='export' THEN 'none' WHEN j.backup_state='confirmed' THEN 'verified' ELSE 'backup_confirmation_required' END))) $$;
"""


REQUESTS = r"""
CREATE FUNCTION app.privacy_apply_intent_internal(p_seq bigint,p_previous text,p_mac text,p_operation uuid,p_tenant uuid,p_actor uuid,p_workspace uuid,p_kind text,p_consent uuid,p_projection uuid DEFAULT NULL)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE head app.privacy_authority;BEGIN
 IF p_kind NOT IN('revoke','delete','projection_revoke') OR
  (p_kind='revoke' AND (p_consent IS NULL OR p_projection IS NOT NULL)) OR
  (p_kind='delete' AND (p_consent IS NOT NULL OR p_projection IS NOT NULL)) OR
  (p_kind='projection_revoke' AND (p_consent IS NOT NULL OR p_projection IS NULL)) THEN
  RAISE EXCEPTION 'Invalid privacy intent' USING ERRCODE='23514';END IF;
 SELECT * INTO head FROM app.privacy_authority WHERE singleton FOR UPDATE;
 IF p_seq<=head.seq THEN
  IF EXISTS(SELECT 1 FROM app.privacy_intents WHERE seq=p_seq AND operation_id=p_operation AND mac=p_mac) THEN RETURN;END IF;
  RAISE EXCEPTION 'Privacy authority conflict' USING ERRCODE='40001';END IF;
 IF p_seq<>head.seq+1 OR p_previous<>head.mac OR p_mac!~'^[a-f0-9]{64}$' THEN RAISE EXCEPTION 'Privacy authority conflict' USING ERRCODE='40001';END IF;
 INSERT INTO app.privacy_intents VALUES(p_seq,p_operation,p_tenant,p_actor,p_workspace,p_kind,p_consent,p_projection,p_previous,p_mac,clock_timestamp());
 IF p_kind='revoke' THEN
  UPDATE app.consents SET revoked_at=clock_timestamp(),revision=revision+1 WHERE tenant_id=p_tenant AND id=p_consent AND workspace_id=p_workspace AND grantor_user_id=p_actor AND revoked_at IS NULL;
 ELSIF p_kind='projection_revoke' THEN
  INSERT INTO app.projection_revocations(tenant_id,projection_id,actor_id)
   SELECT p_tenant,g.id,p_actor FROM app.business_projections g WHERE g.tenant_id=p_tenant AND g.id=p_projection AND g.grantor_id=p_actor AND g.workspace_id=p_workspace ON CONFLICT DO NOTHING;
 ELSE
  IF EXISTS(SELECT 1 FROM app.privacy_fences WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND active AND job_id<>p_operation) THEN
   RAISE EXCEPTION 'Privacy deletion already pending' USING ERRCODE='40001';END IF;
  INSERT INTO app.privacy_fences VALUES(p_tenant,p_workspace,p_operation,true)
   ON CONFLICT(tenant_id,workspace_id) DO UPDATE SET job_id=excluded.job_id,active=true;
  UPDATE app.consents SET revoked_at=clock_timestamp(),revision=revision+1 WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND revoked_at IS NULL;
  UPDATE app.provider_source_bindings SET status='revoked',generation=generation+1 WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND status<>'revoked';
  UPDATE app.event_subscriptions SET enabled=false,generation=generation+1 WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND enabled;
  UPDATE app.sync_polling_policies SET enabled=false WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=p_workspace) AND enabled;
  UPDATE app.provider_profile_leases SET state='revoked' WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND state='issued';
 END IF;
 UPDATE app.privacy_authority SET seq=p_seq,mac=p_mac WHERE singleton;
END $$;
CREATE FUNCTION app.privacy_replay_intent(p_seq bigint,p_previous text,p_mac text,p_operation uuid,p_tenant uuid,p_actor uuid,p_workspace uuid,p_kind text,p_consent uuid,p_projection uuid DEFAULT NULL)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb;external_source boolean;BEGIN
 IF session_user NOT IN ('fincopilot_migrator','fincopilot_admin','postgres') OR NOT EXISTS(SELECT 1 FROM infra.environment_guard WHERE singleton AND data_mode='synthetic') THEN
  RAISE EXCEPTION 'Privacy recovery denied' USING ERRCODE='42501';END IF;
 IF p_kind='delete' THEN
  proof=app.privacy_owner_proof(p_tenant,p_actor,p_workspace,false);
  IF proof IS NULL THEN RAISE EXCEPTION 'Privacy recovery scope conflict' USING ERRCODE='42501';END IF;
  external_source=(EXISTS(SELECT 1 FROM app.provider_source_bindings b JOIN app.provider_configurations c ON(c.tenant_id,c.id)=(b.tenant_id,b.configuration_id) WHERE b.tenant_id=p_tenant AND b.workspace_id=p_workspace AND c.adapter<>'mock')
   OR EXISTS(SELECT 1 FROM app.connections c JOIN app.provider_namespaces n ON(n.tenant_id,n.id)=(c.tenant_id,c.provider_namespace_id) WHERE c.tenant_id=p_tenant AND c.workspace_id=p_workspace AND n.provider<>'mock'));
 END IF;
 PERFORM app.privacy_apply_intent_internal(p_seq,p_previous,p_mac,p_operation,p_tenant,p_actor,p_workspace,p_kind,p_consent,p_projection);
 IF p_kind='delete' THEN
  INSERT INTO app.privacy_jobs(id,tenant_id,requester_id,kind,scope,workspace_id,request_id,action_digest,authority,max_bytes,artifact_key_id,has_external,processing_state)
   VALUES(p_operation,p_tenant,p_actor,'delete',jsonb_build_object('kind','workspace','workspace_id',p_workspace),p_workspace,p_operation,
    md5(p_operation::text)||md5('privacy-replay:'||p_operation::text),proof,1024,repeat('0',64),external_source,'confirmed') ON CONFLICT(id) DO NOTHING;
 END IF;
END $$;
CREATE FUNCTION app.privacy_record_revoke(p_seq bigint,p_previous text,p_mac text,p_operation uuid,p_consent uuid) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.consents;BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT * INTO c FROM app.consents WHERE tenant_id=app.current_tenant_id() AND id=p_consent AND grantor_user_id=app.tenant_actor_id() FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Privacy access denied' USING ERRCODE='42501';END IF;
 PERFORM app.privacy_apply_intent_internal(p_seq,p_previous,p_mac,p_operation,c.tenant_id,c.grantor_user_id,c.workspace_id,'revoke',c.id);
END $$;
CREATE FUNCTION app.privacy_projection_revoke_scope(p_id uuid) RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE g app.business_projections;BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT * INTO g FROM app.business_projections WHERE tenant_id=app.current_tenant_id() AND id=p_id AND grantor_id=app.tenant_actor_id();
 IF NOT FOUND THEN RAISE EXCEPTION 'Projection revoke denied' USING ERRCODE='42501';END IF;
 PERFORM app.finance_require_owner(g.workspace_id);RETURN g.workspace_id;
END $$;
CREATE FUNCTION app.privacy_record_projection_revoke(p_seq bigint,p_previous text,p_mac text,p_operation uuid,p_id uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE workspace uuid;BEGIN
 workspace=app.privacy_projection_revoke_scope(p_id);
 PERFORM app.privacy_apply_intent_internal(p_seq,p_previous,p_mac,p_operation,app.current_tenant_id(),app.tenant_actor_id(),workspace,'projection_revoke',NULL,p_id);
END $$;
CREATE FUNCTION app.privacy_existing(p_request uuid,p_digest text) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE j app.privacy_jobs;BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=app.current_tenant_id() AND requester_id=app.tenant_actor_id() AND request_id=p_request;
 IF NOT FOUND THEN RETURN NULL;END IF;
 IF j.action_digest<>p_digest THEN RAISE EXCEPTION 'Privacy request conflict' USING ERRCODE='40001';END IF;
 RETURN app.privacy_get(j.id);
END $$;
CREATE FUNCTION app.privacy_request(p_kind text,p_scope jsonb,p_request uuid,p_digest text,p_expires bigint,p_max integer,p_key text,p_seq bigint,p_previous text,p_mac text)
 RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE authority jsonb;j app.privacy_jobs;workspace uuid;BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 authority=app.privacy_authorize(p_kind,p_scope);workspace=(authority->>'workspace_id')::uuid;
 IF p_digest!~'^[a-f0-9]{64}$' OR p_key!~'^[a-f0-9]{64}$' OR p_max NOT BETWEEN 1024 AND 20000000
  OR (p_kind='export' AND (p_expires IS NULL OR p_expires<=extract(epoch FROM clock_timestamp()) OR p_expires>extract(epoch FROM clock_timestamp())+3600)) THEN
  RAISE EXCEPTION 'Privacy request invalid' USING ERRCODE='23514';END IF;
 IF p_kind='delete' THEN
  PERFORM app.privacy_apply_intent_internal(p_seq,p_previous,p_mac,p_request,app.current_tenant_id(),app.tenant_actor_id(),workspace,'delete',NULL);
 END IF;
 INSERT INTO app.privacy_jobs(id,tenant_id,requester_id,kind,scope,workspace_id,request_id,action_digest,authority,
  artifact_expires_epoch,max_bytes,artifact_key_id,has_external,processing_state)
 VALUES(p_request,app.current_tenant_id(),app.tenant_actor_id(),p_kind,p_scope,workspace,p_request,p_digest,authority->'proof',
  CASE WHEN p_kind='export' THEN p_expires ELSE NULL END,p_max,p_key,
  (EXISTS(SELECT 1 FROM app.provider_source_bindings b JOIN app.provider_configurations c ON(c.tenant_id,c.id)=(b.tenant_id,b.configuration_id) WHERE b.tenant_id=app.current_tenant_id() AND b.workspace_id=workspace AND c.adapter<>'mock')
   OR EXISTS(SELECT 1 FROM app.connections c JOIN app.provider_namespaces n ON(n.tenant_id,n.id)=(c.tenant_id,c.provider_namespace_id) WHERE c.tenant_id=app.current_tenant_id() AND c.workspace_id=workspace AND n.provider<>'mock')),
  CASE WHEN p_kind='delete' THEN 'confirmed' ELSE 'not_applicable' END) RETURNING * INTO j;
 RETURN app.privacy_job_value(j);
END $$;
CREATE FUNCTION app.privacy_get(p_id uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE j app.privacy_jobs;authority jsonb;BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=app.current_tenant_id() AND requester_id=app.tenant_actor_id() AND id=p_id;
 IF NOT FOUND THEN RAISE EXCEPTION 'Privacy access denied' USING ERRCODE='42501';END IF;
 authority=app.privacy_scope_authority(j.tenant_id,j.requester_id,j.kind,j.scope);
 IF authority IS NULL OR authority->'proof' IS DISTINCT FROM j.authority THEN RAISE EXCEPTION 'Privacy access denied' USING ERRCODE='42501';END IF;
 IF j.kind='export' AND j.artifact_expires_epoch<=extract(epoch FROM clock_timestamp()) THEN
  DELETE FROM app.privacy_chunks WHERE tenant_id=j.tenant_id AND job_id=j.id;
  UPDATE app.privacy_jobs SET status='expired',reason='expired',local_state='failed',revision=revision+1,updated_at=clock_timestamp()
   WHERE id=j.id AND status<>'expired' RETURNING * INTO j;
  IF NOT FOUND THEN SELECT * INTO j FROM app.privacy_jobs WHERE id=p_id;END IF;
 END IF;
 RETURN app.privacy_job_value(j);
END $$;
CREATE FUNCTION app.privacy_list(p_limit integer,p_offset integer) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE j app.privacy_jobs;result jsonb='[]';BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 IF p_limit NOT BETWEEN 1 AND 26 OR p_offset NOT BETWEEN 0 AND 10000 THEN RAISE EXCEPTION 'Invalid privacy bounds' USING ERRCODE='23514';END IF;
 FOR j IN SELECT * FROM app.privacy_jobs WHERE tenant_id=app.current_tenant_id() AND requester_id=app.tenant_actor_id()
  AND app.privacy_scope_authority(tenant_id,requester_id,kind,scope)->'proof'=authority ORDER BY id LIMIT p_limit OFFSET p_offset LOOP
  result=result||jsonb_build_array(app.privacy_get(j.id));
 END LOOP;
 RETURN result;
END $$;
CREATE FUNCTION app.privacy_download(p_id uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE j app.privacy_jobs;chunks jsonb;BEGIN
 PERFORM app.privacy_get(p_id);
 SELECT * INTO j FROM app.privacy_jobs WHERE id=p_id AND tenant_id=app.current_tenant_id() AND requester_id=app.tenant_actor_id() FOR SHARE;
 IF j.status<>'ready' OR j.artifact_expires_epoch<=extract(epoch FROM clock_timestamp()) THEN RAISE EXCEPTION 'Privacy artifact unavailable' USING ERRCODE='40001';END IF;
 SELECT coalesce(jsonb_agg(jsonb_build_object('ordinal',ordinal,'sealed',encode(sealed,'base64')) ORDER BY ordinal),'[]') INTO chunks FROM app.privacy_chunks WHERE tenant_id=j.tenant_id AND job_id=j.id;
 RETURN jsonb_build_object('id',j.id,'tenant_id',j.tenant_id,'requester_id',j.requester_id,'scope',j.scope,
  'artifact_expires_epoch',j.artifact_expires_epoch,'artifact_key_id',j.artifact_key_id,'plain_bytes',j.plain_bytes,'chunks',chunks);
END $$;
CREATE FUNCTION app.privacy_expire(p_limit integer) RETURNS integer LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE j app.privacy_jobs;removed integer=0;BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 IF p_limit NOT BETWEEN 1 AND 25 THEN RAISE EXCEPTION 'Invalid privacy bounds' USING ERRCODE='23514';END IF;
 FOR j IN SELECT * FROM app.privacy_jobs WHERE tenant_id=app.current_tenant_id() AND requester_id=app.tenant_actor_id() AND kind='export'
  AND artifact_expires_epoch<=extract(epoch FROM clock_timestamp()) AND status<>'expired' ORDER BY id LIMIT p_limit FOR UPDATE LOOP
  DELETE FROM app.privacy_chunks WHERE tenant_id=j.tenant_id AND job_id=j.id;
  UPDATE app.privacy_jobs SET status='expired',reason='expired',revision=revision+1,updated_at=clock_timestamp() WHERE id=j.id;removed=removed+1;
 END LOOP;RETURN removed;
END $$;
"""


WORK = r"""
CREATE FUNCTION app.privacy_worker(p_principal uuid,p_tenant uuid) RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE generation bigint;BEGIN
 IF session_user<>'fincopilot_worker' OR NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=session_user AND NOT rolsuper AND NOT rolbypassrls AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication)
 THEN RAISE EXCEPTION 'Privacy worker denied' USING ERRCODE='42501';END IF;
 SELECT p.event_generation INTO generation FROM worker.principals p JOIN app.privacy_workers r ON(r.tenant_id,r.principal_id)=(p.tenant_id,p.id)
  WHERE p.tenant_id=p_tenant AND p.id=p_principal AND p.db_role=session_user AND p.status='active' AND r.enabled FOR SHARE OF p,r;
 IF NOT FOUND THEN RAISE EXCEPTION 'Privacy worker denied' USING ERRCODE='42501';END IF;
 RETURN generation;
END $$;
CREATE FUNCTION app.privacy_delivery_uncertain(p_id uuid,p_claim uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 UPDATE app.privacy_jobs SET reason='retry_required',revision=revision+1,updated_at=clock_timestamp()
  WHERE tenant_id=app.current_tenant_id() AND requester_id=app.tenant_actor_id() AND id=p_id AND claim_id=p_claim AND status='running';
END $$;
CREATE FUNCTION app.privacy_claim(p_tenant uuid,p_id uuid,p_claim uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE j app.privacy_jobs;BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 IF p_tenant<>app.current_tenant_id() OR p_claim IS NULL THEN RAISE EXCEPTION 'Privacy dispatch denied' USING ERRCODE='42501';END IF;
 PERFORM app.privacy_get(p_id);
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=p_tenant AND id=p_id AND requester_id=app.tenant_actor_id() FOR UPDATE;
 IF j.status NOT IN('queued','running') OR (j.lease_until>clock_timestamp()) THEN RETURN NULL;END IF;
 UPDATE app.privacy_jobs SET claim_id=p_claim,lease_until=clock_timestamp()+interval '30 seconds',status='running',revision=revision+1,updated_at=clock_timestamp()
  WHERE id=j.id;
 RETURN jsonb_build_object('tenant_id',j.tenant_id,'job_id',j.id,'claim_id',p_claim,'kind',j.kind);
END $$;
CREATE FUNCTION worker.privacy_claim(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE j app.privacy_jobs;authority jsonb;generation bigint;registration integer;BEGIN
 generation=app.privacy_worker(p_principal,p_tenant);
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=p_tenant AND id=p_id AND claim_id=p_claim FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Privacy claim denied' USING ERRCODE='42501';END IF;
 IF j.status NOT IN('queued','running') THEN RETURN jsonb_build_object('terminal',j.status);END IF;
 IF j.lease_until<=clock_timestamp() THEN RAISE EXCEPTION 'Privacy claim expired' USING ERRCODE='40001';END IF;
 authority=app.privacy_scope_authority(j.tenant_id,j.requester_id,j.kind,j.scope);
 IF authority IS NULL OR authority->'proof' IS DISTINCT FROM j.authority THEN
  DELETE FROM app.privacy_chunks WHERE tenant_id=p_tenant AND job_id=p_id;
  UPDATE app.privacy_jobs SET status='cancelled',reason='authority_changed',local_state='failed',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;
  RETURN jsonb_build_object('terminal','cancelled');
 END IF;
 SELECT r.generation INTO registration FROM app.privacy_workers r WHERE tenant_id=p_tenant AND principal_id=p_principal;
 IF j.principal_id IS NOT NULL AND (j.principal_id<>p_principal OR j.principal_generation<>generation OR j.registration_generation<>registration) THEN
  RAISE EXCEPTION 'Privacy worker generation changed' USING ERRCODE='42501';END IF;
 UPDATE app.privacy_jobs SET principal_id=p_principal,principal_generation=generation,registration_generation=registration,
  lease_until=clock_timestamp()+interval '30 seconds' WHERE id=p_id RETURNING * INTO j;
 IF j.kind='export' AND j.artifact_expires_epoch<=extract(epoch FROM clock_timestamp()) THEN
  DELETE FROM app.privacy_chunks WHERE tenant_id=p_tenant AND job_id=p_id;
  UPDATE app.privacy_jobs SET status='expired',reason='expired',local_state='failed',revision=revision+1 WHERE id=p_id;
  RETURN jsonb_build_object('terminal','expired');END IF;
 RETURN to_jsonb(j);
END $$;
CREATE FUNCTION worker.privacy_fail(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid,p_reason text) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE claim jsonb;BEGIN
 claim=worker.privacy_claim(p_principal,p_tenant,p_id,p_claim);IF claim ? 'terminal' THEN RETURN claim->>'terminal';END IF;
 IF p_reason NOT IN('limit_exceeded','storage_unavailable','retry_required') THEN RAISE EXCEPTION 'Privacy failure denied' USING ERRCODE='23514';END IF;
 DELETE FROM app.privacy_chunks WHERE tenant_id=p_tenant AND job_id=p_id;
 UPDATE app.privacy_jobs SET status='failed',reason=p_reason,local_state='failed',revision=revision+1,updated_at=clock_timestamp() WHERE tenant_id=p_tenant AND id=p_id;
 RETURN 'failed';END $$;
CREATE FUNCTION worker.privacy_aggregate(p_principal uuid,p_tenant uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN PERFORM app.privacy_worker(p_principal,p_tenant);
 RETURN (SELECT coalesce(jsonb_agg(value),'[]') FROM(SELECT jsonb_build_object('kind',kind,'count',count(*),'oldest',extract(epoch FROM min(created_at))) AS value
  FROM app.privacy_jobs WHERE tenant_id=p_tenant AND status IN('queued','running','waiting_external','waiting_backup') GROUP BY kind) aggregate);
END $$;
CREATE FUNCTION worker.privacy_expire(p_principal uuid,p_tenant uuid,p_limit integer) RETURNS integer LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE j app.privacy_jobs;removed integer=0;BEGIN
 PERFORM app.privacy_worker(p_principal,p_tenant);
 IF p_limit NOT BETWEEN 1 AND 25 THEN RAISE EXCEPTION 'Invalid privacy bounds' USING ERRCODE='23514';END IF;
 FOR j IN SELECT * FROM app.privacy_jobs WHERE tenant_id=p_tenant AND kind='export' AND artifact_expires_epoch<=extract(epoch FROM clock_timestamp()) AND status<>'expired' ORDER BY id LIMIT p_limit FOR UPDATE LOOP
  DELETE FROM app.privacy_chunks WHERE tenant_id=p_tenant AND job_id=j.id;
  UPDATE app.privacy_jobs SET status='expired',reason='expired',revision=revision+1,updated_at=clock_timestamp() WHERE id=j.id;removed=removed+1;
 END LOOP;RETURN removed;
END $$;
CREATE FUNCTION worker.privacy_expire_assigned(p_principal uuid,p_limit integer) RETURNS integer LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE tenant uuid;BEGIN
 SELECT tenant_id INTO tenant FROM worker.principals WHERE id=p_principal AND db_role=session_user AND status='active';
 IF NOT FOUND THEN RAISE EXCEPTION 'Privacy worker denied' USING ERRCODE='42501';END IF;
 PERFORM app.privacy_worker(p_principal,tenant);
 RETURN worker.privacy_expire(p_principal,tenant,p_limit);
END $$;
"""


ERASURE = r"""
CREATE FUNCTION app.privacy_cross_scope(p_tenant uuid,p_workspace uuid) RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 SELECT EXISTS(SELECT 1 FROM app.reconciliation_observations o JOIN app.transactions t ON t.tenant_id=o.tenant_id AND t.id IN(o.transaction_id,o.canonical_transaction_id)
  WHERE t.tenant_id=p_tenant AND t.source_workspace_id=p_workspace AND o.workspace_id<>p_workspace)
 OR EXISTS(SELECT 1 FROM app.reconciliation_transaction_links l JOIN app.transactions t ON t.tenant_id=l.tenant_id AND t.id IN(l.transaction_id,l.canonical_transaction_id)
  WHERE t.tenant_id=p_tenant AND t.source_workspace_id=p_workspace AND l.workspace_id<>p_workspace)
 OR EXISTS(SELECT 1 FROM app.reconciliation_account_links l JOIN app.accounts a ON a.tenant_id=l.tenant_id AND a.id IN(l.account_id,l.canonical_account_id)
  WHERE a.tenant_id=p_tenant AND a.source_workspace_id=p_workspace AND l.workspace_id<>p_workspace)
 OR EXISTS(SELECT 1 FROM app.balance_source_choices l JOIN app.accounts a ON a.tenant_id=l.tenant_id AND a.id IN(l.account_id,l.source_account_id)
  WHERE a.tenant_id=p_tenant AND a.source_workspace_id=p_workspace AND l.workspace_id<>p_workspace)
 OR EXISTS(SELECT 1 FROM app.transaction_allocations a WHERE a.tenant_id=p_tenant AND a.source_workspace_id=p_workspace AND a.workspace_id<>p_workspace AND EXISTS(
  SELECT 1 FROM app.memberships target WHERE target.tenant_id=p_tenant AND target.workspace_id=a.workspace_id AND target.role='Owner' AND NOT EXISTS(
   SELECT 1 FROM app.memberships source WHERE source.tenant_id=p_tenant AND source.workspace_id=p_workspace AND source.user_id=target.user_id AND source.role='Owner')))
 OR EXISTS(SELECT 1 FROM app.transfer_reviews WHERE tenant_id=p_tenant AND
  ((left_workspace=p_workspace AND right_workspace<>p_workspace) OR(right_workspace=p_workspace AND left_workspace<>p_workspace))) $$;
CREATE FUNCTION app.privacy_transaction_erase_step(p_tenant uuid,p_workspace uuid,p_phase integer) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE removed integer;selected uuid;ids uuid[];BEGIN
 removed=0;
 CASE p_phase
 WHEN 0 THEN DELETE FROM app.projection_revocations WHERE ctid IN(SELECT r.ctid FROM app.projection_revocations r JOIN app.business_projections g ON(g.tenant_id,g.id)=(r.tenant_id,r.projection_id) WHERE g.tenant_id=p_tenant AND g.workspace_id=p_workspace LIMIT 128);
 WHEN 1 THEN DELETE FROM app.business_projections WHERE ctid IN(SELECT ctid FROM app.business_projections WHERE tenant_id=p_tenant AND workspace_id=p_workspace LIMIT 128);
 WHEN 2 THEN DELETE FROM app.transfer_reviews WHERE ctid IN(SELECT ctid FROM app.transfer_reviews WHERE tenant_id=p_tenant AND (left_workspace=p_workspace OR right_workspace=p_workspace) LIMIT 128);
 WHEN 3 THEN DELETE FROM app.purpose_reviews WHERE ctid IN(SELECT ctid FROM app.purpose_reviews WHERE tenant_id=p_tenant AND workspace_id=p_workspace LIMIT 128);
 WHEN 4 THEN DELETE FROM app.category_decisions WHERE ctid IN(SELECT ctid FROM app.category_decisions WHERE tenant_id=p_tenant AND workspace_id=p_workspace LIMIT 128);
 WHEN 5 THEN DELETE FROM app.attribution_source_versions WHERE ctid IN(SELECT ctid FROM app.attribution_source_versions WHERE tenant_id=p_tenant AND workspace_id=p_workspace LIMIT 128);
 WHEN 6 THEN UPDATE app.transactions SET active_allocation_set_id=NULL,effective_classification_id=NULL,allocation_state='unresolved'
  WHERE id IN(SELECT id FROM app.transactions WHERE tenant_id=p_tenant AND source_workspace_id=p_workspace AND (active_allocation_set_id IS NOT NULL OR effective_classification_id IS NOT NULL) LIMIT 128);
 WHEN 7 THEN DELETE FROM app.transaction_external_refs WHERE ctid IN(SELECT ctid FROM app.transaction_external_refs WHERE tenant_id=p_tenant AND workspace_id=p_workspace LIMIT 128);
 WHEN 8 THEN
  SELECT id INTO selected FROM app.allocation_sets WHERE tenant_id=p_tenant AND source_workspace_id=p_workspace ORDER BY id LIMIT 1 FOR UPDATE;
  IF FOUND THEN
   DELETE FROM app.transaction_allocations WHERE tenant_id=p_tenant AND set_id=selected;
   DELETE FROM app.allocation_sets WHERE tenant_id=p_tenant AND id=selected;
  ELSE RETURN jsonb_build_object('phase',p_phase+1,'done',false);END IF;
 WHEN 9 THEN DELETE FROM app.classifications WHERE ctid IN(SELECT ctid FROM app.classifications WHERE tenant_id=p_tenant AND source_workspace_id=p_workspace LIMIT 128);
 WHEN 10 THEN DELETE FROM app.transaction_versions WHERE ctid IN(SELECT v.ctid FROM app.transaction_versions v JOIN app.transactions t ON(t.tenant_id,t.id)=(v.tenant_id,v.transaction_id)
  WHERE v.tenant_id=p_tenant AND v.source_workspace_id=p_workspace AND v.revision<>t.source_revision LIMIT 128);
 WHEN 11 THEN
  SELECT coalesce(array_agg(id),'{}'::uuid[]) INTO ids FROM(SELECT id FROM app.transactions WHERE tenant_id=p_tenant AND source_workspace_id=p_workspace ORDER BY id LIMIT 128 FOR UPDATE) batch;
  IF cardinality(ids)>0 THEN
   SET CONSTRAINTS ALL DEFERRED;
   DELETE FROM app.transaction_versions WHERE tenant_id=p_tenant AND transaction_id=ANY(ids);
   DELETE FROM app.transactions WHERE tenant_id=p_tenant AND id=ANY(ids);
  ELSE RETURN jsonb_build_object('phase',12,'done',true);END IF;
 ELSE RETURN jsonb_build_object('phase',12,'done',true);
 END CASE;
 GET DIAGNOSTICS removed=ROW_COUNT;
 RETURN jsonb_build_object('phase',p_phase+CASE WHEN removed=0 THEN 1 ELSE 0 END,'done',false);
END $$;
CREATE FUNCTION worker.privacy_erase(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE j app.privacy_jobs;claim jsonb;removed integer;phase integer;BEGIN
 claim=worker.privacy_claim(p_principal,p_tenant,p_id,p_claim);IF claim ? 'terminal' THEN RETURN claim;END IF;
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=p_tenant AND id=p_id FOR UPDATE;
 IF j.kind<>'delete' THEN RAISE EXCEPTION 'Privacy operation denied' USING ERRCODE='42501';END IF;
 IF app.privacy_cross_scope(p_tenant,j.workspace_id) THEN
  UPDATE app.privacy_jobs SET status='failed',reason='scope_conflict',local_state='failed',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;
  RETURN jsonb_build_object('terminal','failed');END IF;
 phase=j.erase_phase;
 -- Only fixed SQL below; bounded child deletion precedes referenced parents.
 LOOP
  removed=0;
  CASE phase
   WHEN 0 THEN DELETE FROM app.privacy_chunks WHERE ctid IN(SELECT ctid FROM app.privacy_chunks WHERE tenant_id=p_tenant AND job_id IN(SELECT id FROM app.privacy_jobs WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id AND kind='export') LIMIT 128);
   WHEN 1 THEN DELETE FROM app.reconciliation_decisions WHERE ctid IN(SELECT ctid FROM app.reconciliation_decisions WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
   WHEN 2 THEN DELETE FROM app.reconciliation_transaction_links WHERE ctid IN(SELECT ctid FROM app.reconciliation_transaction_links WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 3 THEN DELETE FROM app.reconciliation_observations WHERE ctid IN(SELECT ctid FROM app.reconciliation_observations WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 4 THEN DELETE FROM app.reconciliation_account_links WHERE ctid IN(SELECT ctid FROM app.reconciliation_account_links WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 5 THEN DELETE FROM app.reconciliation_source_choices WHERE ctid IN(SELECT ctid FROM app.reconciliation_source_choices WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 6 THEN DELETE FROM app.balance_source_choices WHERE ctid IN(SELECT ctid FROM app.balance_source_choices WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 7 THEN DELETE FROM app.sync_observations WHERE ctid IN(SELECT ctid FROM app.sync_observations WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 8 THEN DELETE FROM app.transaction_enrichments WHERE ctid IN(SELECT ctid FROM app.transaction_enrichments WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 9 THEN DELETE FROM app.enrichment_route_requests WHERE ctid IN(SELECT ctid FROM app.enrichment_route_requests WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
   WHEN 10 THEN DELETE FROM app.reconciliation_transaction_roots WHERE ctid IN(SELECT r.ctid FROM app.reconciliation_transaction_roots r JOIN app.transactions t ON(t.tenant_id,t.id)=(r.tenant_id,r.transaction_id) WHERE t.tenant_id=p_tenant AND t.source_workspace_id=j.workspace_id LIMIT 128);
   WHEN 11 THEN
    claim=app.privacy_transaction_erase_step(p_tenant,j.workspace_id,j.erase_tx_phase);
    IF NOT (claim->>'done')::boolean THEN
     UPDATE app.privacy_jobs SET erase_tx_phase=(claim->>'phase')::integer,local_state='running',reason='working',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;
     RETURN jsonb_build_object('continue',true);
    END IF;
   WHEN 12 THEN DELETE FROM app.balance_snapshots WHERE ctid IN(SELECT ctid FROM app.balance_snapshots WHERE tenant_id=p_tenant AND source_workspace_id=j.workspace_id LIMIT 128);
   WHEN 13 THEN DELETE FROM app.provider_route_revisions WHERE ctid IN(SELECT ctid FROM app.provider_route_revisions WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 14 THEN DELETE FROM app.account_external_refs WHERE ctid IN(SELECT ctid FROM app.account_external_refs WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 15 THEN DELETE FROM app.accounts WHERE ctid IN(SELECT ctid FROM app.accounts WHERE tenant_id=p_tenant AND source_workspace_id=j.workspace_id LIMIT 128);
   WHEN 16 THEN DELETE FROM app.event_receipts WHERE ctid IN(SELECT r.ctid FROM app.event_receipts r JOIN app.event_deliveries d USING(tenant_id,subscription_id,event_id) JOIN app.event_subscriptions sub ON(sub.tenant_id,sub.id)=(d.tenant_id,d.subscription_id) JOIN app.event_outbox e ON(e.tenant_id,e.id)=(d.tenant_id,d.event_id) WHERE r.tenant_id=p_tenant AND (sub.workspace_id=j.workspace_id OR e.workspace_id=j.workspace_id) LIMIT 128);
    GET DIAGNOSTICS removed=ROW_COUNT;
    IF removed>0 THEN UPDATE app.privacy_jobs SET erase_phase=phase WHERE id=p_id;RETURN jsonb_build_object('continue',true);END IF;
    DELETE FROM app.event_deliveries WHERE ctid IN(SELECT d.ctid FROM app.event_deliveries d JOIN app.event_subscriptions sub ON(sub.tenant_id,sub.id)=(d.tenant_id,d.subscription_id) JOIN app.event_outbox e ON(e.tenant_id,e.id)=(d.tenant_id,d.event_id) WHERE d.tenant_id=p_tenant AND (sub.workspace_id=j.workspace_id OR e.workspace_id=j.workspace_id) LIMIT 128);
    GET DIAGNOSTICS removed=ROW_COUNT;
    IF removed>0 THEN UPDATE app.privacy_jobs SET erase_phase=phase WHERE id=p_id;RETURN jsonb_build_object('continue',true);END IF;
    DELETE FROM app.event_streams WHERE ctid IN(SELECT stream.ctid FROM app.event_streams stream JOIN app.event_outbox e ON(e.tenant_id,e.aggregate_type,e.aggregate_id)=(stream.tenant_id,stream.aggregate_type,stream.aggregate_id) WHERE e.tenant_id=p_tenant AND e.workspace_id=j.workspace_id LIMIT 128);
    GET DIAGNOSTICS removed=ROW_COUNT;
    IF removed>0 THEN UPDATE app.privacy_jobs SET erase_phase=phase WHERE id=p_id;RETURN jsonb_build_object('continue',true);END IF;
    DELETE FROM app.event_outbox WHERE ctid IN(SELECT ctid FROM app.event_outbox WHERE tenant_id=p_tenant AND (workspace_id=j.workspace_id OR binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id)) LIMIT 128);
   WHEN 17 THEN DELETE FROM app.event_subscriptions WHERE ctid IN(SELECT ctid FROM app.event_subscriptions WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 18 THEN DELETE FROM app.sync_checkpoints WHERE ctid IN(SELECT ctid FROM app.sync_checkpoints WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
   WHEN 19 THEN DELETE FROM app.sync_issues WHERE ctid IN(SELECT ctid FROM app.sync_issues WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
   WHEN 20 THEN DELETE FROM app.sync_pages WHERE ctid IN(SELECT ctid FROM app.sync_pages WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
   WHEN 21 THEN DELETE FROM app.sync_refresh_requests WHERE ctid IN(SELECT ctid FROM app.sync_refresh_requests WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
    GET DIAGNOSTICS removed=ROW_COUNT;
    IF removed>0 THEN UPDATE app.privacy_jobs SET erase_phase=phase WHERE id=p_id;RETURN jsonb_build_object('continue',true);END IF;
    DELETE FROM app.sync_polling_policies WHERE ctid IN(SELECT ctid FROM app.sync_polling_policies WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
   WHEN 22 THEN DELETE FROM app.sync_work WHERE ctid IN(SELECT ctid FROM app.sync_work WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
    GET DIAGNOSTICS removed=ROW_COUNT;
    IF removed=0 THEN DELETE FROM app.sync_runs WHERE ctid IN(SELECT ctid FROM app.sync_runs WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);END IF;
   WHEN 23 THEN DELETE FROM app.webhook_deliveries WHERE ctid IN(SELECT ctid FROM app.webhook_deliveries WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
    GET DIAGNOSTICS removed=ROW_COUNT;
    IF removed>0 THEN UPDATE app.privacy_jobs SET erase_phase=phase WHERE id=p_id;RETURN jsonb_build_object('continue',true);END IF;
    -- Webhook subscriptions belong to the provider configuration, not this
    -- binding. Preserve shared source delivery capability and opaque metadata.
    removed=0;
   WHEN 24 THEN DELETE FROM app.webhook_events WHERE ctid IN(SELECT ctid FROM app.webhook_events WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
   WHEN 25 THEN DELETE FROM app.source_readiness WHERE ctid IN(SELECT ctid FROM app.source_readiness WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
   WHEN 26 THEN DELETE FROM app.provider_usage_events WHERE ctid IN(SELECT ctid FROM app.provider_usage_events WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 27 THEN DELETE FROM app.provider_usage_policies WHERE ctid IN(SELECT ctid FROM app.provider_usage_policies WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 28 THEN DELETE FROM app.provider_usage_rates WHERE ctid IN(SELECT ctid FROM app.provider_usage_rates WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 29 THEN DELETE FROM app.connection_repairs WHERE ctid IN(SELECT ctid FROM app.connection_repairs WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
    GET DIAGNOSTICS removed=ROW_COUNT;
    IF removed>0 THEN UPDATE app.privacy_jobs SET erase_phase=phase WHERE id=p_id;RETURN jsonb_build_object('continue',true);END IF;
    DELETE FROM app.category_mapping_entries WHERE ctid IN(SELECT ctid FROM app.category_mapping_entries WHERE tenant_id=p_tenant AND binding_id IN(SELECT id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
    GET DIAGNOSTICS removed=ROW_COUNT;
    IF removed=0 THEN DELETE FROM app.category_mapping_releases WHERE ctid IN(SELECT ctid FROM app.category_mapping_releases WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);GET DIAGNOSTICS removed=ROW_COUNT;
     IF removed=0 THEN
      INSERT INTO app.privacy_erasure_audit(tenant_id,job_id,principal_id,object_kind,object_id,workspace_id,claim_id,principal_generation,registration_generation,backend_id,transaction_id)
       SELECT p_tenant,j.id,p_principal,'binding',source_row.id,j.workspace_id,j.claim_id,j.principal_generation,j.registration_generation,pg_backend_pid(),txid_current() FROM app.provider_source_bindings source_row
       WHERE source_row.tenant_id=p_tenant AND source_row.workspace_id=j.workspace_id ORDER BY source_row.id LIMIT 128 FOR UPDATE OF source_row;
      DELETE FROM app.provider_source_bindings source_row WHERE source_row.tenant_id=p_tenant AND source_row.workspace_id=j.workspace_id AND source_row.id IN(
       SELECT audit_row.object_id FROM app.privacy_erasure_audit audit_row WHERE audit_row.tenant_id=p_tenant AND audit_row.job_id=j.id AND audit_row.principal_id=p_principal AND audit_row.object_kind='binding'
        AND audit_row.backend_id=pg_backend_pid() AND audit_row.transaction_id=txid_current() AND NOT audit_row.verified);
     END IF;END IF;
   WHEN 30 THEN DELETE FROM app.demo_resources WHERE ctid IN(SELECT ctid FROM app.demo_resources WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 31 THEN DELETE FROM app.connection_actions WHERE ctid IN(SELECT ctid FROM app.connection_actions WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
    GET DIAGNOSTICS removed=ROW_COUNT;
    IF removed>0 THEN UPDATE app.privacy_jobs SET erase_phase=phase WHERE id=p_id;RETURN jsonb_build_object('continue',true);END IF;
    DELETE FROM app.connection_lifecycle WHERE ctid IN(SELECT ctid FROM app.connection_lifecycle WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
    GET DIAGNOSTICS removed=ROW_COUNT;
    IF removed>0 THEN UPDATE app.privacy_jobs SET erase_phase=phase WHERE id=p_id;RETURN jsonb_build_object('continue',true);END IF;
    DELETE FROM app.connections WHERE ctid IN(SELECT ctid FROM app.connections WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 32 THEN
    INSERT INTO app.privacy_erasure_audit(tenant_id,job_id,principal_id,object_kind,object_id,workspace_id,claim_id,principal_generation,registration_generation,backend_id,transaction_id)
     SELECT p_tenant,j.id,p_principal,'connector_account',source_row.id,j.workspace_id,j.claim_id,j.principal_generation,j.registration_generation,pg_backend_pid(),txid_current()
     FROM app.connector_verified_accounts source_row WHERE source_row.tenant_id=p_tenant AND source_row.workspace_id=j.workspace_id ORDER BY source_row.id LIMIT 128 FOR UPDATE OF source_row;
    DELETE FROM app.connector_verified_accounts source_row WHERE source_row.tenant_id=p_tenant AND source_row.workspace_id=j.workspace_id AND source_row.id IN(
     SELECT audit_row.object_id FROM app.privacy_erasure_audit audit_row WHERE audit_row.tenant_id=p_tenant AND audit_row.job_id=j.id AND audit_row.principal_id=p_principal AND audit_row.object_kind='connector_account'
      AND audit_row.backend_id=pg_backend_pid() AND audit_row.transaction_id=txid_current() AND NOT audit_row.verified);
   WHEN 33 THEN
    INSERT INTO app.privacy_erasure_audit(tenant_id,job_id,principal_id,object_kind,object_id,workspace_id,claim_id,principal_generation,registration_generation,backend_id,transaction_id)
     SELECT p_tenant,j.id,p_principal,'connector_attempt',source_row.id,j.workspace_id,j.claim_id,j.principal_generation,j.registration_generation,pg_backend_pid(),txid_current()
     FROM app.connector_attempts source_row WHERE source_row.tenant_id=p_tenant AND source_row.workspace_id=j.workspace_id ORDER BY source_row.id LIMIT 128 FOR UPDATE OF source_row;
    DELETE FROM app.connector_attempts source_row WHERE source_row.tenant_id=p_tenant AND source_row.workspace_id=j.workspace_id AND source_row.id IN(
     SELECT audit_row.object_id FROM app.privacy_erasure_audit audit_row WHERE audit_row.tenant_id=p_tenant AND audit_row.job_id=j.id AND audit_row.principal_id=p_principal AND audit_row.object_kind='connector_attempt'
      AND audit_row.backend_id=pg_backend_pid() AND audit_row.transaction_id=txid_current() AND NOT audit_row.verified);
   WHEN 34 THEN DELETE FROM app.sandbox_connector_accounts WHERE ctid IN(SELECT ctid FROM app.sandbox_connector_accounts WHERE tenant_id=p_tenant AND attempt_id IN(SELECT id FROM app.sandbox_connector_attempts WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
   WHEN 35 THEN
    IF EXISTS(SELECT 1 FROM app.sandbox_connector_sessions s JOIN app.sandbox_connector_attempts a ON a.id=s.attempt_id WHERE a.tenant_id=p_tenant AND a.workspace_id=j.workspace_id AND s.cleanup_outcome IS NULL) THEN
     UPDATE app.privacy_jobs SET erase_phase=phase,local_state='running',reason='retry_required',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;
     RETURN jsonb_build_object('terminal','deferred');
    END IF;
    DELETE FROM app.sandbox_connector_sessions WHERE ctid IN(SELECT s.ctid FROM app.sandbox_connector_sessions s JOIN app.sandbox_connector_attempts a ON a.id=s.attempt_id WHERE a.tenant_id=p_tenant AND a.workspace_id=j.workspace_id LIMIT 128);
   WHEN 36 THEN DELETE FROM app.sandbox_connector_events WHERE ctid IN(SELECT ctid FROM app.sandbox_connector_events WHERE tenant_id=p_tenant AND attempt_id IN(SELECT id FROM app.sandbox_connector_attempts WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id) LIMIT 128);
   WHEN 37 THEN DELETE FROM app.sandbox_connector_attempts WHERE ctid IN(SELECT ctid FROM app.sandbox_connector_attempts WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   WHEN 38 THEN
    INSERT INTO app.privacy_erasure_audit(tenant_id,job_id,principal_id,object_kind,object_id,workspace_id,claim_id,principal_generation,registration_generation,backend_id,transaction_id)
     SELECT p_tenant,j.id,p_principal,'profile_lease',source_row.id,j.workspace_id,j.claim_id,j.principal_generation,j.registration_generation,pg_backend_pid(),txid_current()
     FROM app.provider_profile_leases source_row WHERE source_row.tenant_id=p_tenant AND source_row.workspace_id=j.workspace_id ORDER BY source_row.id LIMIT 128 FOR UPDATE OF source_row;
    DELETE FROM app.provider_profile_leases source_row WHERE source_row.tenant_id=p_tenant AND source_row.workspace_id=j.workspace_id AND source_row.id IN(
     SELECT audit_row.object_id FROM app.privacy_erasure_audit audit_row WHERE audit_row.tenant_id=p_tenant AND audit_row.job_id=j.id AND audit_row.principal_id=p_principal AND audit_row.object_kind='profile_lease'
      AND audit_row.backend_id=pg_backend_pid() AND audit_row.transaction_id=txid_current() AND NOT audit_row.verified);
   WHEN 39 THEN
    INSERT INTO app.privacy_erasure_audit(tenant_id,job_id,principal_id,object_kind,object_id,workspace_id,claim_id,principal_generation,registration_generation,backend_id,transaction_id)
     SELECT p_tenant,j.id,p_principal,'profile_scope',source_row.context_id,j.workspace_id,j.claim_id,j.principal_generation,j.registration_generation,pg_backend_pid(),txid_current()
     FROM app.provider_profile_scopes source_row WHERE source_row.tenant_id=p_tenant AND source_row.workspace_id=j.workspace_id ORDER BY source_row.context_id LIMIT 128 FOR UPDATE OF source_row;
    DELETE FROM app.provider_profile_scopes source_row WHERE source_row.tenant_id=p_tenant AND source_row.workspace_id=j.workspace_id AND source_row.context_id IN(
     SELECT audit_row.object_id FROM app.privacy_erasure_audit audit_row WHERE audit_row.tenant_id=p_tenant AND audit_row.job_id=j.id AND audit_row.principal_id=p_principal AND audit_row.object_kind='profile_scope'
      AND audit_row.backend_id=pg_backend_pid() AND audit_row.transaction_id=txid_current() AND NOT audit_row.verified);
   ELSE
    UPDATE app.privacy_fences SET active=false WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id AND job_id=j.id;
    UPDATE app.privacy_jobs SET local_state='confirmed',external_state=CASE WHEN has_external THEN 'manual_action' ELSE 'not_applicable' END,
     backup_state='manual_action',status=CASE WHEN has_external THEN 'waiting_external' ELSE 'waiting_backup' END,
     reason=CASE WHEN has_external THEN 'external_not_activated' ELSE 'backup_confirmation_required' END,
     revision=revision+1,updated_at=clock_timestamp(),erase_phase=40 WHERE id=p_id;
    RETURN jsonb_build_object('terminal',CASE WHEN j.has_external THEN 'waiting_external' ELSE 'waiting_backup' END);
  END CASE;
  IF phase<>11 THEN GET DIAGNOSTICS removed=ROW_COUNT;END IF;
  IF removed>0 THEN
   UPDATE app.privacy_jobs SET local_state='running',reason='working',revision=revision+1,updated_at=clock_timestamp(),erase_phase=phase WHERE id=p_id;
   RETURN jsonb_build_object('continue',true);
  END IF;
  phase=phase+1;
 END LOOP;
END $$;
"""


EXPORT = r"""
CREATE FUNCTION worker.privacy_export_read(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE j app.privacy_jobs;claim jsonb;rows jsonb;result jsonb;BEGIN
 claim=worker.privacy_claim(p_principal,p_tenant,p_id,p_claim);IF claim ? 'terminal' THEN RETURN claim;END IF;
 SELECT * INTO j FROM app.privacy_jobs WHERE id=p_id AND tenant_id=p_tenant;
 IF j.kind<>'export' THEN RAISE EXCEPTION 'Privacy operation denied' USING ERRCODE='42501';END IF;
 IF j.scope->>'kind'='business_projection' THEN
  IF j.section=0 AND j.cursor IS NULL THEN rows=jsonb_build_array(jsonb_build_object('key','projection','value',app.privacy_projection(p_tenant,j.requester_id,(j.scope->>'projection_id')::uuid)->'value'));
  ELSE rows='[]';END IF;
 ELSE rows=app.privacy_export_rows(p_tenant,j.requester_id,j.workspace_id,j.section,j.cursor);END IF;
 result=to_jsonb(j)||jsonb_build_object('rows',rows,'done',CASE WHEN j.scope->>'kind'='business_projection' THEN j.section>0 ELSE j.section>13 END);
 RETURN result;
END $$;
CREATE FUNCTION worker.privacy_export_write(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid,p_expected integer,p_cursor text,p_sealed bytea,p_plain integer,p_advance boolean) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE j app.privacy_jobs;claim jsonb;done boolean;BEGIN
 claim=worker.privacy_claim(p_principal,p_tenant,p_id,p_claim);IF claim ? 'terminal' THEN RETURN claim->>'terminal';END IF;
 SELECT * INTO j FROM app.privacy_jobs WHERE id=p_id AND tenant_id=p_tenant FOR UPDATE;
 IF j.kind<>'export' THEN RAISE EXCEPTION 'Privacy operation denied' USING ERRCODE='42501';END IF;
 IF j.revision<>p_expected THEN RETURN 'duplicate';END IF;
 IF p_sealed IS NOT NULL THEN
  IF p_plain NOT BETWEEN 1 AND 262144 OR octet_length(p_sealed)<>p_plain+28 OR j.plain_bytes+p_plain>j.max_bytes THEN
   DELETE FROM app.privacy_chunks WHERE tenant_id=p_tenant AND job_id=p_id;
   UPDATE app.privacy_jobs SET status='failed',local_state='failed',reason='limit_exceeded',revision=revision+1 WHERE id=p_id;
   RETURN 'failed';END IF;
  INSERT INTO app.privacy_chunks VALUES(p_tenant,p_id,j.ordinal,p_sealed,p_plain);
 END IF;
 done=CASE WHEN j.scope->>'kind'='business_projection' THEN j.section>0 ELSE j.section>13 END;
 UPDATE app.privacy_jobs SET section=section+CASE WHEN p_advance THEN 1 ELSE 0 END,cursor=CASE WHEN p_advance THEN NULL ELSE p_cursor END,
  ordinal=ordinal+CASE WHEN p_sealed IS NULL THEN 0 ELSE 1 END,plain_bytes=plain_bytes+coalesce(p_plain,0),
  status=CASE WHEN done THEN 'ready' ELSE 'running' END,local_state=CASE WHEN done THEN 'confirmed' ELSE 'running' END,
  external_state='not_applicable',backup_state='not_applicable',reason=CASE WHEN done THEN 'verified' ELSE 'working' END,
  revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;
 RETURN CASE WHEN done THEN 'ready' ELSE 'continue' END;
END $$;
CREATE FUNCTION app.privacy_export_rows(p_tenant uuid,p_actor uuid,p_workspace uuid,p_section integer,p_cursor text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE result jsonb;BEGIN
 CASE p_section
 WHEN 0 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT id::text AS key,jsonb_build_object('key',id,'value',jsonb_build_object('record_type','account','id',id,'name',name,'account_type',account_type,'ownership',ownership,'usage',usage,'currency',currency,'currency_exponent',currency_exponent,'created_at',created_at)) AS value FROM app.accounts WHERE tenant_id=p_tenant AND source_workspace_id=p_workspace AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 WHEN 1 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT v.id::text AS key,jsonb_build_object('key',v.id,'value',jsonb_build_object('record_type','bank_version','id',v.id,'transaction_id',v.transaction_id,'revision',v.revision,'amount_minor',v.amount_minor::text,'source_amount_minor',v.source_amount_minor::text,'source_sign',v.source_sign,'currency',v.currency,'currency_exponent',v.currency_exponent,'date',v.transaction_date,'status',v.status,'merchant',v.merchant_name,'bank_category',v.provider_category,'recorded_at',v.recorded_at)) AS value FROM app.transaction_versions v WHERE tenant_id=p_tenant AND source_workspace_id=p_workspace AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 WHEN 2 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT id::text AS key,jsonb_build_object('key',id,'value',jsonb_build_object('record_type','classification','id',id,'transaction_id',transaction_id,'revision',revision,'source_revision',source_revision,'purpose',purpose,'category',category,'economic_type',economic_type,'tax_review_status',tax_review_status,'provenance',provenance,'confidence',confidence::text,'model_version',model_version,'recorded_at',recorded_at)) AS value FROM app.classifications WHERE tenant_id=p_tenant AND source_workspace_id=p_workspace AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 WHEN 3 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT id::text AS key,jsonb_build_object('key',id,'value',jsonb_build_object('record_type','allocation','id',id,'set_id',set_id,'workspace_id',workspace_id,'amount_minor',amount_minor::text,'currency',currency,'currency_exponent',currency_exponent,'purpose',purpose)) AS value FROM app.transaction_allocations WHERE tenant_id=p_tenant AND source_workspace_id=p_workspace AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 WHEN 4 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT id::text AS key,jsonb_build_object('key',id,'value',jsonb_build_object('record_type','balance_observation','id',id,'account_id',account_id,'currency',currency,'currency_exponent',currency_exponent,'current_minor',current_minor::text,'available_minor',available_minor::text,'credit_limit_minor',credit_limit_minor::text,'available_credit_minor',available_credit_minor::text,'observed_at',observed_at,'recorded_at',recorded_at)) AS value FROM app.balance_snapshots WHERE tenant_id=p_tenant AND source_workspace_id=p_workspace AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 WHEN 5 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT id::text AS key,jsonb_build_object('key',id,'value',jsonb_build_object('record_type','enrichment','id',id,'transaction_id',transaction_id,'source_revision',source_revision,'result_revision',result_revision,'schema_version',schema_version,'model_version',model_version,'status',status,'category',category,'merchant',merchant_name,'confidence',confidence::text,'observed_at',observed_at,'recorded_at',recorded_at)) AS value FROM app.transaction_enrichments WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 WHEN 6 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT id::text AS key,jsonb_build_object('key',id,'value',jsonb_build_object('record_type','category_decision','id',id,'transaction_id',transaction_id,'source_revision',source_revision,'revision',revision,'expected_classification_revision',expected_classification_revision,'taxonomy_version',taxonomy_version,'category_code',category_code,'recorded_at',recorded_at)) AS value FROM app.category_decisions d WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 WHEN 7 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT id::text AS key,jsonb_build_object('key',id,'value',jsonb_build_object('record_type','purpose_review','id',id,'transaction_id',transaction_id,'source_revision',source_revision,'allocation_revision',allocation_revision,'revision',revision,'purpose',purpose,'state',state,'recorded_at',recorded_at)) AS value FROM app.purpose_reviews WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 WHEN 8 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT id::text AS key,jsonb_build_object('key',id,'value',jsonb_build_object('record_type','disclosure_snapshot','snapshot',projection||jsonb_build_object('id',id),'recorded_at',recorded_at,'revoked',EXISTS(SELECT 1 FROM app.projection_revocations r WHERE r.tenant_id=g.tenant_id AND r.projection_id=g.id))) AS value FROM app.business_projections g WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND grantor_id=p_actor AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 WHEN 9 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT id::text AS key,jsonb_build_object('key',id,'value',jsonb_build_object('record_type','consent','id',id,'purpose',purpose,'policy_version',policy_version,'revision',revision,'granted_at',granted_at,'revoked_at',revoked_at)) AS value FROM app.consents WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND grantor_user_id=p_actor AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 WHEN 10 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT id::text AS key,jsonb_build_object('key',id,'value',jsonb_build_object('record_type','sync_run','id',id,'kind',kind,'status',status,'started_at',started_at,'finished_at',finished_at)) AS value FROM app.sync_runs WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 WHEN 11 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT id::text AS key,jsonb_build_object('key',id,'value',jsonb_build_object('record_type','domain_event','id',id,'event_type',event_type,'aggregate_type',aggregate_type,'aggregate_id',aggregate_id,'aggregate_revision',aggregate_revision,'recorded_at',recorded_at)) AS value FROM app.event_outbox WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND event_version=1 AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 WHEN 12 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT id::text AS key,jsonb_build_object('key',id,'value',jsonb_build_object('record_type','usage_attempt','id',id,'operation',operation,'outcome',outcome,'started_at',started_at,'finished_at',finished_at,'estimated_atoms',estimated_atoms::text,'currency',currency,'rate_card_version',rate_card_version)) AS value FROM app.provider_usage_events WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 WHEN 13 THEN SELECT jsonb_agg(value ORDER BY key) INTO result FROM(SELECT id::text AS key,jsonb_build_object('key',id,'value',jsonb_build_object('record_type','connection','id',id,'provider',provider,'created_at',created_at)) AS value FROM app.connections WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND (p_cursor IS NULL OR id::text>p_cursor) ORDER BY id LIMIT 25) page;
 ELSE RETURN '[]';END CASE;
 RETURN coalesce(result,'[]');
END $$;
"""


AUDIT = r"""
CREATE FUNCTION app.privacy_erasure_audit_complete() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF EXISTS(SELECT 1 FROM app.privacy_erasure_audit WHERE tenant_id=NEW.tenant_id AND job_id=NEW.job_id AND object_kind=NEW.object_kind AND object_id=NEW.object_id AND NOT verified) THEN
  RAISE EXCEPTION 'Incomplete privacy erasure' USING ERRCODE='23514';END IF;
 RETURN NULL;END $$;
CREATE CONSTRAINT TRIGGER privacy_erasure_audit_complete AFTER INSERT ON app.privacy_erasure_audit
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION app.privacy_erasure_audit_complete();
CREATE FUNCTION app.privacy_erasure_audit_immutable() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF OLD.verified OR NOT NEW.verified OR OLD.backend_id<>pg_backend_pid() OR OLD.transaction_id<>txid_current()
  OR (to_jsonb(NEW)-'verified') IS DISTINCT FROM(to_jsonb(OLD)-'verified') THEN
  RAISE EXCEPTION 'Immutable privacy erasure audit' USING ERRCODE='23514';END IF;
 RETURN NEW;END $$;
CREATE TRIGGER privacy_erasure_audit_immutable BEFORE UPDATE ON app.privacy_erasure_audit
 FOR EACH ROW EXECUTE FUNCTION app.privacy_erasure_audit_immutable();
CREATE FUNCTION app.privacy_verify_erasure_audit(p_tenant uuid,p_workspace uuid,p_kind text,p_id uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.privacy_erasure_audit;j app.privacy_jobs;generation bigint;registration integer;proof jsonb;
BEGIN
 IF session_user<>'fincopilot_worker' THEN RAISE EXCEPTION 'Privacy erasure audit denied' USING ERRCODE='42501';END IF;
 SELECT * INTO a FROM app.privacy_erasure_audit WHERE tenant_id=p_tenant AND workspace_id=p_workspace AND object_kind=p_kind AND object_id=p_id
  AND backend_id=pg_backend_pid() AND transaction_id=txid_current() AND NOT verified FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Privacy erasure audit denied' USING ERRCODE='42501';END IF;
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=a.tenant_id AND id=a.job_id AND principal_id=a.principal_id
  AND workspace_id=a.workspace_id AND claim_id=a.claim_id AND kind='delete' AND status='running' AND lease_until>clock_timestamp() FOR UPDATE;
 IF NOT FOUND OR NOT EXISTS(SELECT 1 FROM app.privacy_fences WHERE tenant_id=j.tenant_id AND workspace_id=j.workspace_id AND job_id=j.id AND active) THEN
  RAISE EXCEPTION 'Privacy erasure audit denied' USING ERRCODE='42501';END IF;
 generation=app.privacy_worker(a.principal_id,a.tenant_id);
 SELECT r.generation INTO registration FROM app.privacy_workers r WHERE tenant_id=a.tenant_id AND principal_id=a.principal_id;
 proof=app.privacy_scope_authority(j.tenant_id,j.requester_id,j.kind,j.scope);
 IF generation IS DISTINCT FROM j.principal_generation OR generation IS DISTINCT FROM a.principal_generation
  OR registration IS DISTINCT FROM j.registration_generation OR registration IS DISTINCT FROM a.registration_generation
  OR proof IS NULL OR proof->'proof' IS DISTINCT FROM j.authority THEN RAISE EXCEPTION 'Privacy erasure audit denied' USING ERRCODE='42501';END IF;
 UPDATE app.privacy_erasure_audit SET verified=true WHERE tenant_id=a.tenant_id AND job_id=a.job_id AND object_kind=a.object_kind AND object_id=a.object_id;
END $$;
CREATE OR REPLACE FUNCTION app.provider_lifecycle_audit() RETURNS trigger LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_tenant uuid;v_id uuid;v_action text;
BEGIN
 IF session_user='fincopilot_worker' THEN
  IF TG_TABLE_NAME<>'provider_source_bindings' OR TG_OP<>'DELETE' THEN RAISE EXCEPTION 'Privacy binding audit denied' USING ERRCODE='42501';END IF;
  PERFORM app.privacy_verify_erasure_audit(OLD.tenant_id,OLD.workspace_id,'binding',OLD.id);RETURN OLD;
 END IF;
 IF TG_OP='DELETE' THEN v_tenant=OLD.tenant_id;v_id=OLD.id;ELSE v_tenant=NEW.tenant_id;v_id=NEW.id;END IF;
 v_action=CASE TG_TABLE_NAME WHEN 'provider_configurations' THEN 'provider_configuration_changed' WHEN 'provider_profiles' THEN 'provider_profile_changed' WHEN 'provider_source_bindings' THEN 'provider_binding_changed' END;
 IF v_action IS NULL THEN RAISE EXCEPTION 'Unsupported provider audit target';END IF;
 PERFORM app.privacy_record_event(v_tenant,v_action,v_id);
 IF TG_OP='DELETE' THEN RETURN OLD;END IF;RETURN NEW;
END $$;
CREATE OR REPLACE FUNCTION app.profile_lifecycle_audit() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE value jsonb;action text;target uuid;kind text;BEGIN
 IF session_user='fincopilot_worker' THEN
  IF TG_OP<>'DELETE' OR TG_TABLE_NAME NOT IN('provider_profile_scopes','provider_profile_leases') THEN RAISE EXCEPTION 'Privacy Profile audit denied' USING ERRCODE='42501';END IF;
  value=to_jsonb(OLD);kind=CASE TG_TABLE_NAME WHEN 'provider_profile_scopes' THEN 'profile_scope' ELSE 'profile_lease' END;
  PERFORM app.privacy_verify_erasure_audit(OLD.tenant_id,OLD.workspace_id,kind,COALESCE(value->>'id',value->>'context_id')::uuid);RETURN OLD;
 END IF;
 IF TG_OP='DELETE' THEN value=to_jsonb(OLD);ELSE value=to_jsonb(NEW);END IF;
 action=CASE TG_TABLE_NAME WHEN 'provider_profile_contexts' THEN 'provider_context_changed' WHEN 'provider_profile_scopes' THEN 'provider_scope_changed' WHEN 'provider_profile_leases' THEN 'provider_session_changed' END;
 target=COALESCE(value->>'id',value->>'context_id')::uuid;
 IF action IS NULL THEN RAISE EXCEPTION 'Unsupported Profile audit target';END IF;
 PERFORM app.privacy_record_event((value->>'tenant_id')::uuid,action,target);
 IF TG_OP='DELETE' THEN RETURN OLD;END IF;RETURN NEW;
END $$;
CREATE OR REPLACE FUNCTION app.connector_audit() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v jsonb;kind text;BEGIN
 IF session_user='fincopilot_worker' THEN
  IF TG_OP<>'DELETE' OR TG_TABLE_NAME NOT IN('connector_attempts','connector_verified_accounts') THEN RAISE EXCEPTION 'Privacy Connector audit denied' USING ERRCODE='42501';END IF;
  kind=CASE TG_TABLE_NAME WHEN 'connector_attempts' THEN 'connector_attempt' ELSE 'connector_account' END;
  PERFORM app.privacy_verify_erasure_audit(OLD.tenant_id,OLD.workspace_id,kind,OLD.id);RETURN OLD;
 END IF;
 IF TG_OP='DELETE' THEN v=to_jsonb(OLD);ELSE v=to_jsonb(NEW);END IF;
 PERFORM app.privacy_record_event((v->>'tenant_id')::uuid,CASE TG_TABLE_NAME WHEN 'connector_attempts' THEN 'connector_attempt_changed' ELSE 'connector_account_staged' END,(v->>'id')::uuid);
 IF TG_OP='DELETE' THEN RETURN OLD;END IF;RETURN NEW;
END $$;
"""
