"""Transactional domain envelopes and recoverable, authorization-bound receipts."""

from alembic import op

revision = "p118_0026"
down_revision = "p117_0025"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(PROOF)
    op.execute(EMISSION)
    op.execute(DELIVERY)
    for table in ("event_streams", "event_subscriptions", "event_deliveries", "event_receipts"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
    # The worker receives no table access, enrollment right or financial reader.
    op.execute(
        "REVOKE ALL ON FUNCTION worker.event_consume(uuid,uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app"
    )
    op.execute("""DO $$ BEGIN
      IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN
       GRANT EXECUTE ON FUNCTION worker.event_consume(uuid,uuid,uuid,uuid,uuid) TO fincopilot_worker;
      END IF;
    END $$;""")
    for signature in (
        "event_generation()",
        "event_proof(uuid,uuid,uuid,text,uuid)",
        "event_emit(uuid,uuid,uuid,text,uuid,text,uuid)",
        "event_capture()",
        "event_deleted()",
        "event_subscription_guard()",
        "event_principal(uuid,uuid)",
        "event_claim(uuid,uuid,integer)",
        "event_published(uuid,uuid,uuid,uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
    # Explicit protected operator configuration, no enrollment from user input.
    for signature in ("event_claim(uuid,uuid,integer)", "event_published(uuid,uuid,uuid,uuid)"):
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Event receipts require reviewed forward repair or protected restore")


SCHEMA = r"""
-- Preserve legacy run-bound outbox rows, their FKs, keys and read policies.
-- New financial rows are emitted by fixed triggers, not a public publisher.
ALTER TABLE app.event_outbox ALTER COLUMN binding_id DROP NOT NULL;
ALTER TABLE app.event_outbox ALTER COLUMN run_id DROP NOT NULL;
ALTER TABLE app.event_outbox ADD UNIQUE(tenant_id,id);
ALTER TABLE app.event_outbox ADD FOREIGN KEY(tenant_id) REFERENCES app.tenants(id) ON DELETE CASCADE;
ALTER TABLE app.event_outbox ADD COLUMN event_version integer;
ALTER TABLE app.event_outbox ADD COLUMN workspace_id uuid;
ALTER TABLE app.event_outbox ADD COLUMN connection_id uuid;
ALTER TABLE app.event_outbox ADD COLUMN aggregate_type text;
ALTER TABLE app.event_outbox ADD COLUMN aggregate_id uuid;
ALTER TABLE app.event_outbox ADD COLUMN aggregate_revision bigint;
ALTER TABLE app.event_outbox ADD COLUMN correlation_id uuid;
ALTER TABLE app.event_outbox ADD COLUMN purpose text;
ALTER TABLE app.event_outbox ADD COLUMN authorization_proof jsonb;
ALTER TABLE app.event_outbox ADD CONSTRAINT domain_envelope CHECK(
 (event_version IS NULL AND binding_id IS NOT NULL AND run_id IS NOT NULL) OR
 (event_version IS NOT NULL AND event_version=1 AND workspace_id IS NOT NULL AND aggregate_id IS NOT NULL
  AND aggregate_type IS NOT NULL AND aggregate_revision IS NOT NULL AND purpose IS NOT NULL
  AND aggregate_type IN ('connection','account','transaction','sync','consent')
  AND aggregate_revision>0 AND correlation_id IS NOT NULL AND purpose='financial_data'
  AND binding_id IS NULL AND run_id IS NULL
  AND event_type IN ('connection.created','connection.status_changed','connection.disconnected',
   'account.discovered','account.updated','account.usage_changed','balance.updated',
   'transaction.created','transaction.updated','transaction.posted','transaction.removed',
   'transaction.enriched','transaction.classified','transaction.allocated','transaction.review_requested',
   'consent.revoked','sync.completed','sync.failed','data_quality.issue_detected','financial_data.deleted'))
);
CREATE TABLE app.event_streams(
 tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,
 aggregate_type text NOT NULL,aggregate_id uuid NOT NULL,revision bigint NOT NULL CHECK(revision>0),
 PRIMARY KEY(tenant_id,aggregate_type,aggregate_id)
);
-- No new FK callbacks on every source row: opaque references are revalidated.
-- Tenant deletion cascades only the minimal new metadata, never bank facts.
CREATE TABLE app.event_subscriptions(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,
 workspace_id uuid NOT NULL,principal_id uuid NOT NULL,generation integer NOT NULL DEFAULT 1 CHECK(generation>0),
 purpose text NOT NULL DEFAULT 'financial_data' CHECK(purpose='financial_data'),
 consumer text NOT NULL DEFAULT 'receipt.v1' CHECK(consumer='receipt.v1'),
 enabled boolean NOT NULL DEFAULT false,UNIQUE(tenant_id,id),
 FOREIGN KEY(tenant_id,workspace_id) REFERENCES app.workspaces(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,principal_id) REFERENCES worker.principals(tenant_id,id) ON DELETE CASCADE
);
CREATE TABLE app.event_deliveries(
 tenant_id uuid NOT NULL,subscription_id uuid NOT NULL,event_id uuid NOT NULL,
 subscription_generation integer NOT NULL,principal_generation bigint NOT NULL,
 state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','claimed','published','completed','superseded','suppressed','dead_letter')),
 attempts integer NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 10),
 claim_id uuid,lease_until timestamptz,completed_at timestamptz,
 PRIMARY KEY(subscription_id,event_id),
 UNIQUE(tenant_id,subscription_id,event_id),
 FOREIGN KEY(tenant_id,subscription_id) REFERENCES app.event_subscriptions(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,event_id) REFERENCES app.event_outbox(tenant_id,id) ON DELETE CASCADE,
 CHECK((claim_id IS NULL)=(lease_until IS NULL))
);
CREATE INDEX event_delivery_pending ON app.event_deliveries(subscription_id,state,lease_until,event_id);
CREATE INDEX event_delivery_parent ON app.event_deliveries(tenant_id,event_id);
CREATE INDEX event_envelope_time ON app.event_outbox(tenant_id,workspace_id,recorded_at,id) WHERE event_version=1;
CREATE TABLE app.event_receipts(
 tenant_id uuid NOT NULL,subscription_id uuid NOT NULL,event_id uuid NOT NULL,
 aggregate_type text NOT NULL,aggregate_id uuid NOT NULL,aggregate_revision bigint NOT NULL,
 completed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(subscription_id,event_id),
 FOREIGN KEY(tenant_id,subscription_id,event_id) REFERENCES app.event_deliveries(tenant_id,subscription_id,event_id) ON DELETE CASCADE
);
-- Revoke/restore of otherwise identical status never revives an old delivery.
ALTER TABLE worker.principals ADD COLUMN event_generation bigint NOT NULL DEFAULT 1 CHECK(event_generation>0);
ALTER TABLE app.provider_namespaces ADD COLUMN event_generation bigint NOT NULL DEFAULT 1 CHECK(event_generation>0);
ALTER TABLE app.workspaces ADD COLUMN event_generation bigint NOT NULL DEFAULT 1 CHECK(event_generation>0);
CREATE FUNCTION app.event_generation() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN NEW.event_generation=OLD.event_generation+1;RETURN NEW;END $$;
CREATE TRIGGER event_generation BEFORE UPDATE ON worker.principals FOR EACH ROW EXECUTE FUNCTION app.event_generation();
CREATE TRIGGER event_generation BEFORE UPDATE ON app.provider_namespaces FOR EACH ROW EXECUTE FUNCTION app.event_generation();
CREATE TRIGGER event_generation BEFORE UPDATE ON app.workspaces FOR EACH ROW EXECUTE FUNCTION app.event_generation();
"""


PROOF = r"""
-- This private gate grants no actor identity and returns no financial payload.
-- Authorization roots remain locked through dispatch/receipt commit.
CREATE FUNCTION app.event_proof(p_tenant uuid,p_workspace uuid,p_connection uuid,p_kind text,p_aggregate uuid)
 RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.tenants;w app.workspaces;tm app.tenant_memberships;wm app.memberships;x app.consents;
 c app.connections;n app.provider_namespaces;l app.connection_lifecycle;b app.provider_source_bindings;
 cfg app.provider_configurations;p app.provider_profiles;ctx app.provider_profile_contexts;
 roots jsonb;provider_roots jsonb='[]';source integer;account app.accounts;semantics jsonb;
BEGIN
 SELECT * INTO t FROM app.tenants WHERE id=p_tenant AND status='active' FOR SHARE;
 IF NOT FOUND THEN RETURN NULL; END IF;
 SELECT * INTO w FROM app.workspaces WHERE tenant_id=p_tenant AND id=p_workspace FOR SHARE;
 IF NOT FOUND THEN RETURN NULL; END IF;
 SELECT * INTO tm FROM app.tenant_memberships WHERE tenant_id=p_tenant AND user_id=w.owner_user_id AND status='active' FOR SHARE;
 IF NOT FOUND THEN RETURN NULL; END IF;
 SELECT * INTO wm FROM app.memberships WHERE tenant_id=p_tenant AND workspace_id=w.id AND user_id=w.owner_user_id AND role='Owner' FOR SHARE;
 IF NOT FOUND THEN RETURN NULL; END IF;
 SELECT * INTO x FROM app.consents WHERE tenant_id=p_tenant AND workspace_id=w.id AND grantor_user_id=w.owner_user_id
  AND purpose='financial_data' AND policy_version='phase0-synthetic-v1' AND revoked_at IS NULL FOR SHARE;
 IF NOT FOUND THEN RETURN NULL; END IF;
 SELECT * INTO c FROM app.connections WHERE tenant_id=p_tenant AND workspace_id=w.id AND id=p_connection AND status='synthetic' FOR SHARE;
 IF NOT FOUND THEN RETURN NULL; END IF;
 SELECT * INTO n FROM app.provider_namespaces WHERE tenant_id=p_tenant AND id=c.provider_namespace_id AND status='active' FOR SHARE;
 IF NOT FOUND OR n.provider<>c.provider THEN RETURN NULL; END IF;
 SELECT * INTO l FROM app.connection_lifecycle WHERE tenant_id=p_tenant AND connection_id=c.id FOR SHARE;
 IF FOUND AND (l.control<>'enabled' OR l.pending_attempt IS NOT NULL OR l.source_authorization IN ('expired','revoked')) THEN RETURN NULL; END IF;
 IF p_kind='transaction' THEN
  SELECT source_revision,account_id INTO source,account.id FROM app.transactions WHERE tenant_id=p_tenant AND source_workspace_id=w.id AND id=p_aggregate FOR SHARE;
  IF NOT FOUND THEN RETURN NULL; END IF;
  IF EXISTS(SELECT 1 FROM app.reconciliation_transaction_links WHERE tenant_id=p_tenant AND transaction_id=p_aggregate) THEN RETURN NULL; END IF;
  SELECT * INTO account FROM app.accounts WHERE tenant_id=p_tenant AND source_workspace_id=w.id AND id=account.id AND connection_id=c.id FOR SHARE;
  IF NOT FOUND THEN RETURN NULL; END IF;
 ELSIF p_kind='account' THEN
  SELECT * INTO account FROM app.accounts WHERE tenant_id=p_tenant AND source_workspace_id=w.id AND connection_id=c.id AND id=p_aggregate FOR SHARE;
  IF NOT FOUND THEN RETURN NULL; END IF;
 ELSIF p_kind='sync' THEN
  PERFORM 1 FROM app.sync_runs WHERE tenant_id=p_tenant AND workspace_id=w.id AND id=p_aggregate FOR SHARE;
  IF NOT FOUND THEN RETURN NULL; END IF;
 ELSIF p_kind<>'connection' OR p_aggregate<>c.id THEN RETURN NULL;
 END IF;
 FOR b IN SELECT * FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND workspace_id=w.id AND connection_id=c.id ORDER BY id FOR SHARE LOOP
  IF b.status<>'verified' OR b.proof_digest IS NULL THEN RETURN NULL; END IF;
  SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=p_tenant AND id=b.configuration_id AND status='active' FOR SHARE;
  IF NOT FOUND OR cfg.adapter<>n.provider OR cfg.environment<>n.environment OR cfg.configuration_ref<>n.configuration_ref THEN RETURN NULL; END IF;
  SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=p_tenant AND id=b.profile_id AND configuration_id=cfg.id AND authorized_user_id=w.owner_user_id AND status='active' FOR SHARE;
  IF NOT FOUND THEN RETURN NULL; END IF;
  SELECT * INTO ctx FROM app.provider_profile_contexts WHERE tenant_id=p_tenant AND profile_id=p.id FOR SHARE;
  IF FOUND THEN
   IF ctx.state<>'active' OR ctx.actor_user_id<>w.owner_user_id OR ctx.configuration_id<>cfg.id OR ctx.configuration_generation<>cfg.generation THEN RETURN NULL; END IF;
   PERFORM 1 FROM app.provider_profile_scopes WHERE tenant_id=p_tenant AND context_id=ctx.id AND workspace_id=w.id AND consent_id=x.id AND consent_revision=x.revision FOR SHARE;
   IF NOT FOUND OR (SELECT count(*) FROM app.provider_profile_scopes WHERE tenant_id=p_tenant AND context_id=ctx.id)<>1 THEN RETURN NULL; END IF;
  ELSIF cfg.adapter='quiltt' THEN RETURN NULL;
  END IF;
  provider_roots=provider_roots||jsonb_build_array(jsonb_build_array(b.id,b.generation,p.id,p.generation,cfg.id,cfg.generation,ctx.id,ctx.generation));
 END LOOP;
 IF n.provider<>'mock' AND provider_roots='[]'::jsonb THEN RETURN NULL; END IF;
 semantics=jsonb_build_array(account.id,account.usage,account.ownership,account.account_type,account.currency,account.currency_exponent,
  (SELECT revision FROM app.event_streams WHERE tenant_id=p_tenant AND aggregate_type='account' AND aggregate_id=account.id),
  (SELECT jsonb_agg(jsonb_build_array(r.id,r.revision) ORDER BY r.revision) FROM app.provider_route_revisions r WHERE r.tenant_id=p_tenant AND r.account_id=account.id));
 roots=jsonb_build_array(t.version,w.version,w.event_generation,tm.version,wm.id,wm.disclosure_version,x.id,x.revision,n.id,n.event_generation,l.generation,source,semantics,provider_roots);
 RETURN jsonb_build_object('generation',encode(sha256(convert_to(roots::text,'UTF8')),'hex'));
END $$;
"""


EMISSION = r"""
CREATE FUNCTION app.event_emit(p_tenant uuid,p_workspace uuid,p_connection uuid,p_kind text,p_aggregate uuid,p_type text,p_correlation uuid)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE rev bigint;eid uuid=gen_random_uuid();proof jsonb;
BEGIN
 -- Row-level serialization gives every aggregate a transactional sequence.
 INSERT INTO app.event_streams AS s(tenant_id,aggregate_type,aggregate_id,revision) VALUES(p_tenant,p_kind,p_aggregate,1)
  ON CONFLICT(tenant_id,aggregate_type,aggregate_id) DO UPDATE SET revision=s.revision+1 RETURNING revision INTO rev;
 proof=app.event_proof(p_tenant,p_workspace,p_connection,p_kind,p_aggregate);
 INSERT INTO app.event_outbox(id,tenant_id,event_type,idempotency_key,event_version,workspace_id,connection_id,
  aggregate_type,aggregate_id,aggregate_revision,correlation_id,purpose,authorization_proof)
 VALUES(eid,p_tenant,p_type,eid,1,p_workspace,p_connection,p_kind,p_aggregate,rev,COALESCE(p_correlation,eid),'financial_data',proof);
 INSERT INTO app.event_deliveries(tenant_id,subscription_id,event_id,subscription_generation,principal_generation)
 SELECT p_tenant,s.id,eid,s.generation,p.event_generation FROM app.event_subscriptions s JOIN worker.principals p
  ON p.tenant_id=s.tenant_id AND p.id=s.principal_id WHERE s.tenant_id=p_tenant AND s.workspace_id=p_workspace AND s.enabled AND p.status='active';
END $$;

CREATE FUNCTION app.event_capture() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE row jsonb;prior jsonb;ws uuid;conn uuid;aggregate uuid;kind text;etype text;tx app.transactions;run app.sync_runs;bank app.transaction_versions;
BEGIN
 IF TG_OP='DELETE' THEN row=to_jsonb(OLD); ELSE row=to_jsonb(NEW); END IF;
 IF TG_OP='UPDATE' THEN prior=to_jsonb(OLD);IF row=prior THEN RETURN NEW;END IF;END IF;
 ws=COALESCE((row->>'source_workspace_id')::uuid,(row->>'workspace_id')::uuid);
 aggregate=(row->>'id')::uuid;
 IF TG_TABLE_NAME='connections' THEN
  conn=aggregate;kind='connection';etype=CASE TG_OP WHEN 'INSERT' THEN 'connection.created' WHEN 'DELETE' THEN 'connection.disconnected' ELSE 'connection.status_changed' END;
 ELSIF TG_TABLE_NAME='connection_lifecycle' THEN
  conn=(row->>'connection_id')::uuid;aggregate=conn;kind='connection';
  SELECT workspace_id INTO ws FROM app.connections WHERE tenant_id=(row->>'tenant_id')::uuid AND id=conn;
  etype=CASE WHEN row->>'control'='disconnected' THEN 'connection.disconnected' ELSE 'connection.status_changed' END;
 ELSIF TG_TABLE_NAME='accounts' THEN
  conn=(row->>'connection_id')::uuid;kind='account';etype=CASE TG_OP WHEN 'INSERT' THEN 'account.discovered' ELSE 'account.updated' END;
  IF TG_OP='UPDATE' AND row->>'usage' IS DISTINCT FROM prior->>'usage' THEN etype='account.usage_changed';END IF;
 ELSIF TG_TABLE_NAME='balance_snapshots' THEN
  aggregate=(row->>'account_id')::uuid;kind='account';etype='balance.updated';
  SELECT connection_id INTO conn FROM app.accounts WHERE tenant_id=(row->>'tenant_id')::uuid AND id=aggregate;
 ELSIF TG_TABLE_NAME='consents' THEN
  IF TG_OP<>'UPDATE' OR row->>'purpose'<>'financial_data' OR row->>'revoked_at' IS NULL OR prior->>'revoked_at' IS NOT NULL THEN RETURN NEW;END IF;
  kind='consent';etype='consent.revoked';
 ELSIF TG_TABLE_NAME='sync_issues' THEN
  SELECT * INTO run FROM app.sync_runs WHERE tenant_id=(row->>'tenant_id')::uuid AND id=(row->>'run_id')::uuid;
  ws=run.workspace_id;aggregate=run.id;
  SELECT connection_id INTO conn FROM app.provider_source_bindings WHERE tenant_id=run.tenant_id AND id=run.binding_id;
  kind='sync';etype='data_quality.issue_detected';
 ELSIF TG_TABLE_NAME='sync_runs' THEN
  IF TG_OP<>'UPDATE' OR row->>'status' IS NOT DISTINCT FROM prior->>'status' OR row->>'status' NOT IN ('complete','failed') THEN RETURN NEW;END IF;
  SELECT connection_id INTO conn FROM app.provider_source_bindings WHERE tenant_id=(row->>'tenant_id')::uuid AND id=(row->>'binding_id')::uuid;
  kind='sync';etype=CASE row->>'status' WHEN 'complete' THEN 'sync.completed' ELSE 'sync.failed' END;
 ELSE
  IF TG_TABLE_NAME='transactions' THEN
   IF TG_OP='UPDATE' THEN
    tx=NEW;
    IF row->>'source_revision' IS DISTINCT FROM prior->>'source_revision' THEN
     SELECT * INTO bank FROM app.transaction_versions WHERE tenant_id=tx.tenant_id AND transaction_id=tx.id AND revision=tx.source_revision;
     etype=CASE WHEN bank.status='removed' THEN 'transaction.removed' ELSE 'transaction.updated' END;
    ELSIF row->>'classification_revision' IS DISTINCT FROM prior->>'classification_revision' THEN etype='transaction.classified';
    ELSIF row->>'allocation_revision' IS DISTINCT FROM prior->>'allocation_revision' OR row->>'allocation_state' IS DISTINCT FROM prior->>'allocation_state' THEN etype='transaction.allocated';
    ELSE RETURN NEW;END IF;
   ELSE tx=OLD;etype='financial_data.deleted';END IF;
  ELSE
   aggregate=(row->>'transaction_id')::uuid;
   SELECT * INTO tx FROM app.transactions WHERE tenant_id=(row->>'tenant_id')::uuid AND id=aggregate;
   IF TG_TABLE_NAME='transaction_versions' THEN
    -- Existing writers insert history before switching the head. Initial
    -- history matches the default head; corrections emit at the head update.
    IF (row->>'revision')::integer<>tx.source_revision THEN RETURN NEW;END IF;
    bank=NEW;
    etype=CASE WHEN row->>'status'='removed' THEN 'transaction.removed' WHEN (row->>'revision')::integer=1 THEN 'transaction.created' ELSE 'transaction.updated' END;
   ELSIF TG_TABLE_NAME='transaction_enrichments' THEN etype='transaction.enriched';
   ELSIF TG_TABLE_NAME IN ('purpose_reviews','category_decisions') THEN etype='transaction.classified';
   ELSE etype='transaction.review_requested'; END IF;
  END IF;
  aggregate=tx.id;ws=tx.source_workspace_id;kind='transaction';
  SELECT connection_id INTO conn FROM app.accounts WHERE tenant_id=tx.tenant_id AND id=tx.account_id;
 END IF;
 IF ws IS NOT NULL AND aggregate IS NOT NULL THEN
  PERFORM app.event_emit((row->>'tenant_id')::uuid,ws,conn,kind,aggregate,etype,NULL);
  IF bank.status='posted' AND EXISTS(
   SELECT 1 FROM app.transaction_versions WHERE tenant_id=tx.tenant_id AND transaction_id=tx.id AND revision=bank.revision-1 AND status='pending') THEN
   PERFORM app.event_emit(tx.tenant_id,ws,conn,kind,aggregate,'transaction.posted',NULL);
  END IF;
  IF TG_TABLE_NAME='transactions' AND TG_OP='UPDATE' THEN
   IF etype<>'transaction.allocated' AND (row->>'allocation_revision' IS DISTINCT FROM prior->>'allocation_revision' OR row->>'allocation_state' IS DISTINCT FROM prior->>'allocation_state') THEN
    PERFORM app.event_emit(tx.tenant_id,ws,conn,kind,aggregate,'transaction.allocated',NULL);
   END IF;
   IF row->>'allocation_state'='needs_review' AND prior->>'allocation_state' IS DISTINCT FROM 'needs_review' THEN
    PERFORM app.event_emit(tx.tenant_id,ws,conn,kind,aggregate,'transaction.review_requested',NULL);
   END IF;
  END IF;
 END IF;
 IF TG_OP='DELETE' THEN RETURN OLD;END IF;RETURN NEW;
END $$;
CREATE TRIGGER domain_event AFTER INSERT OR UPDATE OR DELETE ON app.connections FOR EACH ROW EXECUTE FUNCTION app.event_capture();
CREATE TRIGGER domain_event AFTER INSERT OR UPDATE ON app.connection_lifecycle FOR EACH ROW EXECUTE FUNCTION app.event_capture();
CREATE TRIGGER domain_event AFTER INSERT OR UPDATE ON app.accounts FOR EACH ROW EXECUTE FUNCTION app.event_capture();
CREATE TRIGGER domain_event AFTER INSERT ON app.transaction_versions FOR EACH ROW EXECUTE FUNCTION app.event_capture();
CREATE TRIGGER domain_event AFTER UPDATE ON app.transactions FOR EACH ROW EXECUTE FUNCTION app.event_capture();
CREATE TRIGGER domain_event AFTER INSERT ON app.balance_snapshots FOR EACH ROW EXECUTE FUNCTION app.event_capture();
CREATE TRIGGER domain_event AFTER INSERT ON app.transaction_enrichments FOR EACH ROW EXECUTE FUNCTION app.event_capture();
CREATE TRIGGER domain_event AFTER INSERT ON app.category_decisions FOR EACH ROW EXECUTE FUNCTION app.event_capture();
CREATE TRIGGER domain_event AFTER INSERT ON app.purpose_reviews FOR EACH ROW EXECUTE FUNCTION app.event_capture();
CREATE TRIGGER domain_event AFTER UPDATE ON app.consents FOR EACH ROW EXECUTE FUNCTION app.event_capture();
CREATE TRIGGER domain_event AFTER UPDATE ON app.sync_runs FOR EACH ROW EXECUTE FUNCTION app.event_capture();
CREATE TRIGGER domain_event AFTER INSERT ON app.sync_issues FOR EACH ROW EXECUTE FUNCTION app.event_capture();

-- Capture exact removed identities once per statement. Deleted rows have no
-- current financial proof. Per-row proof queries broke the maximum reset budget.
CREATE FUNCTION app.event_deleted() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 WITH streams AS (
  INSERT INTO app.event_streams AS s(tenant_id,aggregate_type,aggregate_id,revision)
   SELECT tenant_id,'transaction',id,1 FROM removed WHERE true
   ON CONFLICT(tenant_id,aggregate_type,aggregate_id) DO UPDATE SET revision=s.revision+1
   RETURNING tenant_id,aggregate_id,revision
 ), entries AS (
  SELECT gen_random_uuid() AS eid,t.tenant_id,t.source_workspace_id,t.id,a.connection_id,s.revision
  FROM removed t JOIN streams s ON s.tenant_id=t.tenant_id AND s.aggregate_id=t.id
   LEFT JOIN app.accounts a ON a.tenant_id=t.tenant_id AND a.source_workspace_id=t.source_workspace_id AND a.id=t.account_id
 ), events AS (
  INSERT INTO app.event_outbox(id,tenant_id,event_type,idempotency_key,event_version,workspace_id,connection_id,
    aggregate_type,aggregate_id,aggregate_revision,correlation_id,purpose,authorization_proof)
   SELECT eid,tenant_id,'financial_data.deleted',eid,1,source_workspace_id,connection_id,
    'transaction',id,revision,eid,'financial_data',NULL FROM entries
   RETURNING tenant_id,id,workspace_id
 )
 INSERT INTO app.event_deliveries(tenant_id,subscription_id,event_id,subscription_generation,principal_generation,state,completed_at)
  SELECT e.tenant_id,s.id,e.id,s.generation,p.event_generation,'suppressed',clock_timestamp()
  FROM events e JOIN app.event_subscriptions s ON s.tenant_id=e.tenant_id AND s.workspace_id=e.workspace_id
   JOIN worker.principals p ON p.tenant_id=s.tenant_id AND p.id=s.principal_id
  WHERE s.enabled AND p.status='active';
 RETURN NULL;
END $$;
CREATE TRIGGER domain_deletions AFTER DELETE ON app.transactions REFERENCING OLD TABLE AS removed
 FOR EACH STATEMENT EXECUTE FUNCTION app.event_deleted();
"""


DELIVERY = r"""
CREATE FUNCTION app.event_subscription_guard() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
 IF ROW(NEW.id,NEW.tenant_id,NEW.workspace_id,NEW.principal_id,NEW.purpose,NEW.consumer)
  IS DISTINCT FROM ROW(OLD.id,OLD.tenant_id,OLD.workspace_id,OLD.principal_id,OLD.purpose,OLD.consumer)
  OR NEW.generation<>OLD.generation+1 THEN RAISE EXCEPTION 'Event subscription denied' USING ERRCODE='23514';END IF;
 RETURN NEW;END $$;
CREATE TRIGGER identity_guard BEFORE UPDATE ON app.event_subscriptions FOR EACH ROW EXECUTE FUNCTION app.event_subscription_guard();

CREATE FUNCTION app.event_principal(p_tenant uuid,p_principal uuid) RETURNS bigint LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE gen bigint;BEGIN
 SELECT event_generation INTO gen FROM worker.principals WHERE tenant_id=p_tenant AND id=p_principal AND status='active' AND db_role='fincopilot_worker' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Event principal denied' USING ERRCODE='42501';END IF;RETURN gen;
END $$;

CREATE FUNCTION app.event_claim(p_subscription uuid,p_tenant uuid,p_generation integer)
 RETURNS TABLE(tenant_id uuid,subscription_id uuid,event_id uuid,claim_id uuid)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE s app.event_subscriptions;d app.event_deliveries;e app.event_outbox;proof jsonb;gen bigint;token uuid;latest bigint;
BEGIN
 SELECT * INTO s FROM app.event_subscriptions WHERE id=p_subscription AND app.event_subscriptions.tenant_id=p_tenant AND generation=p_generation AND enabled FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Event subscription denied' USING ERRCODE='42501';END IF;
 gen=app.event_principal(p_tenant,s.principal_id);
 FOR d IN SELECT * FROM app.event_deliveries v WHERE v.subscription_id=s.id AND v.tenant_id=p_tenant
  AND (v.state='pending' OR (v.state IN ('claimed','published') AND v.lease_until<=clock_timestamp()))
  ORDER BY v.event_id LIMIT 20 FOR UPDATE SKIP LOCKED LOOP
  SELECT * INTO e FROM app.event_outbox WHERE id=d.event_id AND app.event_outbox.tenant_id=p_tenant;
  proof=app.event_proof(p_tenant,e.workspace_id,e.connection_id,e.aggregate_type,e.aggregate_id);
  SELECT revision INTO latest FROM app.event_streams WHERE app.event_streams.tenant_id=p_tenant AND aggregate_type=e.aggregate_type AND aggregate_id=e.aggregate_id;
  IF proof IS NULL OR proof IS DISTINCT FROM e.authorization_proof OR d.subscription_generation<>s.generation OR d.principal_generation<>gen OR e.workspace_id<>s.workspace_id THEN
   UPDATE app.event_deliveries SET state='suppressed',completed_at=clock_timestamp() WHERE app.event_deliveries.subscription_id=s.id AND app.event_deliveries.event_id=d.event_id;
  ELSIF latest IS DISTINCT FROM e.aggregate_revision THEN
   UPDATE app.event_deliveries SET state='superseded',completed_at=clock_timestamp() WHERE app.event_deliveries.subscription_id=s.id AND app.event_deliveries.event_id=d.event_id;
  ELSIF d.attempts>=10 THEN
   UPDATE app.event_deliveries SET state='dead_letter',completed_at=clock_timestamp() WHERE app.event_deliveries.subscription_id=s.id AND app.event_deliveries.event_id=d.event_id;
  ELSE
   token=gen_random_uuid();
   UPDATE app.event_deliveries SET state='claimed',attempts=attempts+1,claim_id=token,lease_until=clock_timestamp()+interval '60 seconds'
    WHERE app.event_deliveries.subscription_id=s.id AND app.event_deliveries.event_id=d.event_id;
   tenant_id=p_tenant;subscription_id=s.id;event_id=d.event_id;claim_id=token;RETURN NEXT;
  END IF;
 END LOOP;
END $$;

CREATE FUNCTION app.event_published(p_subscription uuid,p_tenant uuid,p_event uuid,p_claim uuid)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 UPDATE app.event_deliveries SET state='published' WHERE tenant_id=p_tenant AND subscription_id=p_subscription AND event_id=p_event
  AND claim_id=p_claim AND state='claimed' AND lease_until>clock_timestamp();
END $$;

CREATE FUNCTION worker.event_consume(p_principal uuid,p_tenant uuid,p_subscription uuid,p_event uuid,p_claim uuid)
 RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE s app.event_subscriptions;d app.event_deliveries;e app.event_outbox;proof jsonb;gen bigint;latest bigint;
BEGIN
 IF session_user<>'fincopilot_worker' OR NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=session_user
  AND NOT rolsuper AND NOT rolbypassrls AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication) THEN
  RAISE EXCEPTION 'Event worker denied' USING ERRCODE='42501';END IF;
 SELECT * INTO s FROM app.event_subscriptions WHERE tenant_id=p_tenant AND id=p_subscription AND principal_id=p_principal AND enabled FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Event worker denied' USING ERRCODE='42501';END IF;
 gen=app.event_principal(p_tenant,p_principal);
 SELECT * INTO d FROM app.event_deliveries WHERE tenant_id=p_tenant AND subscription_id=s.id AND event_id=p_event AND claim_id=p_claim FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Event claim denied' USING ERRCODE='42501';END IF;
 IF d.state IN ('suppressed','superseded') THEN RETURN d.state;END IF;
 IF d.state NOT IN ('claimed','published','completed') THEN RAISE EXCEPTION 'Event claim denied' USING ERRCODE='42501';END IF;
 SELECT * INTO e FROM app.event_outbox WHERE tenant_id=p_tenant AND id=p_event;
 proof=app.event_proof(p_tenant,e.workspace_id,e.connection_id,e.aggregate_type,e.aggregate_id);
 IF proof IS NULL OR proof IS DISTINCT FROM e.authorization_proof OR d.subscription_generation<>s.generation OR d.principal_generation<>gen OR e.workspace_id<>s.workspace_id THEN
  UPDATE app.event_deliveries SET state='suppressed',completed_at=clock_timestamp() WHERE subscription_id=s.id AND event_id=p_event;RETURN 'suppressed';END IF;
 SELECT revision INTO latest FROM app.event_streams WHERE tenant_id=p_tenant AND aggregate_type=e.aggregate_type AND aggregate_id=e.aggregate_id FOR SHARE;
 IF latest IS DISTINCT FROM e.aggregate_revision THEN
  UPDATE app.event_deliveries SET state='superseded',completed_at=clock_timestamp() WHERE subscription_id=s.id AND event_id=p_event;RETURN 'superseded';END IF;
 IF d.state='completed' THEN RETURN 'duplicate';END IF;
 IF d.lease_until<=clock_timestamp() THEN RAISE EXCEPTION 'Event lease denied' USING ERRCODE='42501';END IF;
 INSERT INTO app.event_receipts(tenant_id,subscription_id,event_id,aggregate_type,aggregate_id,aggregate_revision)
  VALUES(p_tenant,s.id,p_event,e.aggregate_type,e.aggregate_id,e.aggregate_revision) ON CONFLICT DO NOTHING;
 UPDATE app.event_deliveries SET state='completed',completed_at=clock_timestamp() WHERE subscription_id=s.id AND event_id=p_event;
 RETURN 'completed';
END $$;
"""
