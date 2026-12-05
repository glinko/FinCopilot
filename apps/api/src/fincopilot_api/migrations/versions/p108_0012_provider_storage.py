"""Add scoped provider metadata without activating a Sandbox writer."""

from alembic import op

revision = "p108_0012"
down_revision = "p011_0011"
branch_labels = None
depends_on = None

TABLES = (
    "provider_configurations",
    "provider_profiles",
    "provider_source_bindings",
    "account_external_refs",
    "transaction_external_refs",
    "provider_route_revisions",
    "sync_runs",
    "sync_checkpoints",
    "webhook_events",
    "event_outbox",
    "transaction_enrichments",
    "source_readiness",
)


def upgrade() -> None:
    op.execute(SCHEMA)
    for table in TABLES:
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator "
            "USING(true) WITH CHECK(true)"
        )
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
    op.execute(GUARDS)
    # A profile can contain other owners' accounts: never expose its metadata or
    # tokens through a tenant-membership policy. Consumers resolve it server-side.
    for table in TABLES[2:]:
        binding = "id" if table == "provider_source_bindings" else "binding_id"
        extra = ""
        if table == "provider_route_revisions":
            extra = (
                " AND app.provider_source_visible(tenant_id,accounts_binding_id)"
                " AND app.provider_source_visible(tenant_id,balances_binding_id)"
                " AND app.provider_source_visible(tenant_id,transactions_binding_id)"
                " AND (enrichment_binding_id IS NULL OR "
                "app.provider_source_visible(tenant_id,enrichment_binding_id))"
                " AND (enrichment_configuration_id IS NULL OR "
                "app.provider_enrichment_visible(tenant_id,binding_id,enrichment_configuration_id))"
            )
        op.execute(
            f"CREATE POLICY source_read ON app.{table} FOR SELECT TO fincopilot_app "
            f"USING(app.provider_source_visible(tenant_id,{binding}){extra})"
        )
        op.execute(f"GRANT SELECT ON app.{table} TO fincopilot_app")
    for table in (
        "account_external_refs",
        "transaction_external_refs",
        "provider_route_revisions",
        "transaction_enrichments",
        "webhook_events",
        "event_outbox",
    ):
        op.execute(
            f"CREATE TRIGGER provider_append_only BEFORE UPDATE ON app.{table} "
            "FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update()"
        )


def downgrade() -> None:
    raise RuntimeError("Provider history requires reviewed forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.provider_configurations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL REFERENCES app.tenants(id),
  adapter varchar(63) NOT NULL CHECK(adapter ~ '^[a-z][a-z0-9_-]{0,62}$'),
  environment text NOT NULL CHECK(environment IN ('synthetic','sandbox')),
  configuration_ref varchar(63) NOT NULL CHECK(configuration_ref ~ '^[a-z][a-z0-9_-]{0,62}$'),
  status text NOT NULL DEFAULT 'disabled' CHECK(status IN ('disabled','active','revoked')),
  generation integer NOT NULL DEFAULT 1 CHECK(generation>0),
  UNIQUE(tenant_id,id), UNIQUE(tenant_id,adapter,environment,configuration_ref),
  CHECK((adapter='mock')=(environment='synthetic'))
);
CREATE TABLE app.provider_profiles (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL,
  configuration_id uuid NOT NULL, authorized_user_id uuid NOT NULL,
  external_id varchar(255) NOT NULL CHECK(length(external_id)>0),
  status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','revoked')),
  generation integer NOT NULL DEFAULT 1 CHECK(generation>0),
  UNIQUE(tenant_id,id), UNIQUE(tenant_id,configuration_id,external_id),
  UNIQUE(tenant_id,id,configuration_id),
  FOREIGN KEY(tenant_id,configuration_id) REFERENCES app.provider_configurations(tenant_id,id),
  FOREIGN KEY(tenant_id,authorized_user_id) REFERENCES app.tenant_memberships(tenant_id,user_id)
);
ALTER TABLE app.connections ADD CONSTRAINT provider_connection_source
  UNIQUE(tenant_id,workspace_id,id);
ALTER TABLE app.accounts ADD CONSTRAINT provider_account_source
  UNIQUE(tenant_id,source_workspace_id,connection_id,id);
ALTER TABLE app.transactions ADD CONSTRAINT provider_transaction_source
  UNIQUE(tenant_id,source_workspace_id,account_id,id);
ALTER TABLE app.transaction_versions ADD CONSTRAINT provider_version_source
  UNIQUE(tenant_id,source_workspace_id,transaction_id,revision);
ALTER TABLE app.consents ADD CONSTRAINT provider_consent_source
  UNIQUE(tenant_id,workspace_id,id);
CREATE TABLE app.provider_source_bindings (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL,
  workspace_id uuid NOT NULL, connection_id uuid NOT NULL, profile_id uuid NOT NULL,
  configuration_id uuid NOT NULL,
  external_connection_id varchar(255) NOT NULL CHECK(length(external_connection_id)>0),
  connectivity_origin varchar(63),
  status text NOT NULL DEFAULT 'staged' CHECK(status IN ('staged','verified','revoked')),
  generation integer NOT NULL DEFAULT 1 CHECK(generation>0),
  proof_digest text CHECK(proof_digest ~ '^[0-9a-f]{64}$'),
  UNIQUE(tenant_id,id), UNIQUE(tenant_id,workspace_id,id),
  UNIQUE(tenant_id,workspace_id,connection_id,id),
  UNIQUE(tenant_id,id,configuration_id),
  UNIQUE(tenant_id,profile_id,external_connection_id),
  FOREIGN KEY(tenant_id,workspace_id,connection_id)
    REFERENCES app.connections(tenant_id,workspace_id,id),
  FOREIGN KEY(tenant_id,profile_id,configuration_id)
    REFERENCES app.provider_profiles(tenant_id,id,configuration_id),
  CHECK(status<>'verified' OR proof_digest IS NOT NULL)
);
CREATE TABLE app.account_external_refs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL,
  workspace_id uuid NOT NULL, connection_id uuid NOT NULL, binding_id uuid NOT NULL,
  account_id uuid NOT NULL, external_id varchar(255) NOT NULL CHECK(length(external_id)>0),
  proof_digest text NOT NULL CHECK(proof_digest ~ '^[0-9a-f]{64}$'),
  UNIQUE(tenant_id,binding_id,external_id), UNIQUE(tenant_id,binding_id,account_id),
  FOREIGN KEY(tenant_id,workspace_id,connection_id,binding_id)
    REFERENCES app.provider_source_bindings(tenant_id,workspace_id,connection_id,id),
  FOREIGN KEY(tenant_id,workspace_id,connection_id,account_id)
    REFERENCES app.accounts(tenant_id,source_workspace_id,connection_id,id),
  UNIQUE(tenant_id,workspace_id,binding_id,account_id)
);
CREATE TABLE app.transaction_external_refs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL,
  workspace_id uuid NOT NULL, binding_id uuid NOT NULL, account_id uuid NOT NULL,
  transaction_id uuid NOT NULL, external_id varchar(255) NOT NULL CHECK(length(external_id)>0),
  proof_digest text NOT NULL CHECK(proof_digest ~ '^[0-9a-f]{64}$'),
  UNIQUE(tenant_id,binding_id,account_id,external_id),
  FOREIGN KEY(tenant_id,workspace_id,binding_id,account_id)
    REFERENCES app.account_external_refs(tenant_id,workspace_id,binding_id,account_id),
  FOREIGN KEY(tenant_id,workspace_id,account_id,transaction_id)
    REFERENCES app.transactions(tenant_id,source_workspace_id,account_id,id)
);
CREATE TABLE app.provider_route_revisions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL,
  workspace_id uuid NOT NULL, binding_id uuid NOT NULL, account_id uuid NOT NULL,
  revision integer NOT NULL CHECK(revision>0),
  accounts_binding_id uuid NOT NULL, balances_binding_id uuid NOT NULL,
  transactions_binding_id uuid NOT NULL, enrichment_binding_id uuid,
  enrichment_configuration_id uuid,
  enrichment_mode text NOT NULL CHECK(enrichment_mode IN ('none','embedded','external')),
  external_processing_approved boolean NOT NULL DEFAULT false,
  upstream_enrichment_enabled boolean,
  recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE(tenant_id,account_id,revision),
  UNIQUE(tenant_id,account_id,revision,binding_id,enrichment_configuration_id),
  FOREIGN KEY(tenant_id,workspace_id,binding_id,account_id)
    REFERENCES app.account_external_refs(tenant_id,workspace_id,binding_id,account_id),
  FOREIGN KEY(tenant_id,workspace_id,accounts_binding_id,account_id)
    REFERENCES app.account_external_refs(tenant_id,workspace_id,binding_id,account_id),
  FOREIGN KEY(tenant_id,workspace_id,balances_binding_id,account_id)
    REFERENCES app.account_external_refs(tenant_id,workspace_id,binding_id,account_id),
  FOREIGN KEY(tenant_id,workspace_id,transactions_binding_id,account_id)
    REFERENCES app.account_external_refs(tenant_id,workspace_id,binding_id,account_id),
  FOREIGN KEY(tenant_id,workspace_id,enrichment_binding_id)
    REFERENCES app.provider_source_bindings(tenant_id,workspace_id,id),
  FOREIGN KEY(tenant_id,enrichment_configuration_id)
    REFERENCES app.provider_configurations(tenant_id,id),
  FOREIGN KEY(tenant_id,enrichment_binding_id,enrichment_configuration_id)
    REFERENCES app.provider_source_bindings(tenant_id,id,configuration_id),
  CHECK((enrichment_mode='none')=(enrichment_configuration_id IS NULL)),
  CHECK(enrichment_mode<>'none' OR enrichment_binding_id IS NULL),
  CHECK(enrichment_mode<>'embedded' OR
    (enrichment_binding_id IS NOT NULL AND enrichment_binding_id=transactions_binding_id)),
  CHECK(enrichment_mode<>'external' OR
    (external_processing_approved AND upstream_enrichment_enabled IS FALSE))
);
CREATE TABLE app.sync_runs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL,
  workspace_id uuid NOT NULL, binding_id uuid NOT NULL,
  binding_generation integer NOT NULL CHECK(binding_generation>0),
  profile_generation integer NOT NULL CHECK(profile_generation>0),
  configuration_generation integer NOT NULL CHECK(configuration_generation>0),
  consent_id uuid NOT NULL, consent_revision integer NOT NULL CHECK(consent_revision>0),
  kind text NOT NULL CHECK(kind IN ('initial','historical','incremental','balances')),
  status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','running','complete','failed','cancelled')),
  idempotency_key uuid NOT NULL, started_at timestamptz, finished_at timestamptz,
  UNIQUE(tenant_id,id), UNIQUE(tenant_id,binding_id,id),
  UNIQUE(tenant_id,binding_id,idempotency_key),
  UNIQUE(tenant_id,binding_id,id,binding_generation,profile_generation,configuration_generation,consent_id,consent_revision),
  FOREIGN KEY(tenant_id,workspace_id,binding_id)
    REFERENCES app.provider_source_bindings(tenant_id,workspace_id,id),
  FOREIGN KEY(tenant_id,workspace_id,consent_id) REFERENCES app.consents(tenant_id,workspace_id,id),
  CHECK(finished_at IS NULL OR (started_at IS NOT NULL AND finished_at>=started_at))
);
CREATE TABLE app.sync_checkpoints (
  tenant_id uuid NOT NULL, binding_id uuid NOT NULL, stream varchar(63) NOT NULL,
  revision integer NOT NULL CHECK(revision>0), run_id uuid NOT NULL,
  binding_generation integer NOT NULL, consent_id uuid NOT NULL, consent_revision integer NOT NULL,
  profile_generation integer NOT NULL, configuration_generation integer NOT NULL,
  sealed_cursor bytea NOT NULL CHECK(octet_length(sealed_cursor) BETWEEN 1 AND 65536),
  PRIMARY KEY(tenant_id,binding_id,stream), CHECK(stream ~ '^[a-z][a-z0-9_-]{0,62}$'),
  FOREIGN KEY(tenant_id,binding_id,run_id,binding_generation,profile_generation,configuration_generation,consent_id,consent_revision)
    REFERENCES app.sync_runs(tenant_id,binding_id,id,binding_generation,profile_generation,configuration_generation,consent_id,consent_revision)
);
CREATE TABLE app.webhook_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL, binding_id uuid NOT NULL,
  external_event_id varchar(255) NOT NULL CHECK(length(external_event_id)>0),
  event_type varchar(100) NOT NULL CHECK(length(event_type)>0),
  verification_digest text NOT NULL CHECK(verification_digest ~ '^[0-9a-f]{64}$'),
  verified_at timestamptz NOT NULL, received_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE(tenant_id,binding_id,external_event_id),
  FOREIGN KEY(tenant_id,binding_id) REFERENCES app.provider_source_bindings(tenant_id,id)
);
CREATE TABLE app.event_outbox (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL, binding_id uuid NOT NULL,
  run_id uuid NOT NULL, event_type varchar(100) NOT NULL CHECK(length(event_type)>0),
  idempotency_key uuid NOT NULL, recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE(tenant_id,binding_id,idempotency_key),
  FOREIGN KEY(tenant_id,binding_id) REFERENCES app.provider_source_bindings(tenant_id,id),
  FOREIGN KEY(tenant_id,binding_id,run_id) REFERENCES app.sync_runs(tenant_id,binding_id,id)
);
CREATE TABLE app.transaction_enrichments (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL, workspace_id uuid NOT NULL,
  binding_id uuid NOT NULL, account_id uuid NOT NULL,
  configuration_id uuid NOT NULL, integration_ref varchar(63),
  transaction_id uuid NOT NULL, source_revision integer NOT NULL,
  route_revision integer NOT NULL CHECK(route_revision>0),
  result_revision integer NOT NULL CHECK(result_revision>0),
  schema_version varchar(100), model_version varchar(100),
  status text NOT NULL CHECK(status IN ('pending','partial','complete','not_applicable','failed')),
  category varchar(255), merchant_name varchar(255),
  confidence numeric CHECK(confidence BETWEEN 0 AND 1),
  observed_at timestamptz, recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE(tenant_id,binding_id,transaction_id,source_revision,route_revision,result_revision),
  FOREIGN KEY(tenant_id,workspace_id,account_id,transaction_id)
    REFERENCES app.transactions(tenant_id,source_workspace_id,account_id,id),
  FOREIGN KEY(tenant_id,account_id,route_revision,binding_id,configuration_id)
    REFERENCES app.provider_route_revisions(tenant_id,account_id,revision,binding_id,enrichment_configuration_id),
  FOREIGN KEY(tenant_id,workspace_id,transaction_id,source_revision)
    REFERENCES app.transaction_versions(tenant_id,source_workspace_id,transaction_id,revision)
);
CREATE TABLE app.source_readiness (
  tenant_id uuid NOT NULL, binding_id uuid NOT NULL,
  revision integer NOT NULL CHECK(revision>0),
  history_start date, history_end date, last_observed_at timestamptz,
  completeness text NOT NULL DEFAULT 'unknown' CHECK(completeness IN ('unknown','partial','complete')),
  reason_code varchar(63) NOT NULL CHECK(reason_code ~ '^[a-z][a-z0-9_-]{0,62}$'),
  PRIMARY KEY(tenant_id,binding_id),
  FOREIGN KEY(tenant_id,binding_id) REFERENCES app.provider_source_bindings(tenant_id,id),
  CHECK(history_start IS NULL OR history_end IS NULL OR history_start<=history_end),
  CHECK(completeness<>'complete' OR (history_start IS NOT NULL AND history_end IS NOT NULL))
);
CREATE INDEX provider_binding_source ON app.provider_source_bindings(tenant_id,workspace_id,connection_id);
CREATE INDEX provider_sync_pending ON app.sync_runs(tenant_id,binding_id,status,id);
CREATE INDEX provider_inbox_time ON app.webhook_events(tenant_id,binding_id,received_at,id);
CREATE INDEX provider_outbox_time ON app.event_outbox(tenant_id,binding_id,recorded_at,id);
CREATE INDEX provider_enrichment_source ON app.transaction_enrichments(tenant_id,transaction_id,source_revision);
"""

GUARDS = r"""
ALTER TABLE app.security_audit_events DROP CONSTRAINT security_audit_events_action_check;
ALTER TABLE app.security_audit_events ADD CONSTRAINT security_audit_events_action_check
  CHECK(action IN ('consent_granted','consent_revoked','tenant_changed',
    'tenant_membership_changed','workspace_owner_changed','workspace_membership_changed',
    'provider_namespace_changed','worker_principal_changed','worker_scope_changed',
    'provider_configuration_changed','provider_profile_changed','provider_binding_changed'));
CREATE FUNCTION app.provider_lifecycle_audit() RETURNS trigger LANGUAGE plpgsql
  SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_tenant uuid; v_id uuid; v_action text;
BEGIN
  IF TG_OP='DELETE' THEN v_tenant=OLD.tenant_id; v_id=OLD.id;
  ELSE v_tenant=NEW.tenant_id; v_id=NEW.id; END IF;
  v_action=CASE TG_TABLE_NAME
    WHEN 'provider_configurations' THEN 'provider_configuration_changed'
    WHEN 'provider_profiles' THEN 'provider_profile_changed'
    WHEN 'provider_source_bindings' THEN 'provider_binding_changed' END;
  IF v_action IS NULL THEN RAISE EXCEPTION 'Unsupported provider audit target'; END IF;
  PERFORM app.privacy_record_event(v_tenant,v_action,v_id);
  IF TG_OP='DELETE' THEN RETURN OLD; END IF;
  RETURN NEW;
END $$;
REVOKE ALL ON FUNCTION app.provider_lifecycle_audit() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER provider_config_audit AFTER INSERT OR UPDATE OR DELETE ON app.provider_configurations
  FOR EACH ROW EXECUTE FUNCTION app.provider_lifecycle_audit();
CREATE TRIGGER provider_profile_audit AFTER INSERT OR UPDATE OR DELETE ON app.provider_profiles
  FOR EACH ROW EXECUTE FUNCTION app.provider_lifecycle_audit();
CREATE TRIGGER provider_binding_audit AFTER INSERT OR UPDATE OR DELETE ON app.provider_source_bindings
  FOR EACH ROW EXECUTE FUNCTION app.provider_lifecycle_audit();

CREATE FUNCTION app.provider_reject_update() RETURNS trigger LANGUAGE plpgsql
  SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
  RAISE EXCEPTION 'Immutable provider history' USING ERRCODE='23514'; END $$;
REVOKE ALL ON FUNCTION app.provider_reject_update() FROM PUBLIC,fincopilot_app;

CREATE FUNCTION app.provider_identity_guard() RETURNS trigger LANGUAGE plpgsql
  SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
  IF (to_jsonb(NEW)-'status'-'generation'-'proof_digest') IS DISTINCT FROM
     (to_jsonb(OLD)-'status'-'generation'-'proof_digest') OR NEW.generation<>OLD.generation+1
     OR OLD.status='revoked' THEN
    RAISE EXCEPTION 'Immutable provider identity or stale generation' USING ERRCODE='23514';
  END IF;
  IF TG_TABLE_NAME='provider_source_bindings' AND
    (to_jsonb(NEW)->'proof_digest') IS DISTINCT FROM (to_jsonb(OLD)->'proof_digest') AND
    NOT ((to_jsonb(OLD)->>'proof_digest') IS NULL AND NEW.status='verified') THEN
    RAISE EXCEPTION 'Immutable source proof' USING ERRCODE='23514';
  END IF;
  RETURN NEW; END $$;
REVOKE ALL ON FUNCTION app.provider_identity_guard() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER provider_config_identity BEFORE UPDATE ON app.provider_configurations
  FOR EACH ROW EXECUTE FUNCTION app.provider_identity_guard();
CREATE TRIGGER provider_profile_identity BEFORE UPDATE ON app.provider_profiles
  FOR EACH ROW EXECUTE FUNCTION app.provider_identity_guard();
CREATE TRIGGER provider_binding_identity BEFORE UPDATE ON app.provider_source_bindings
  FOR EACH ROW EXECUTE FUNCTION app.provider_identity_guard();

CREATE FUNCTION app.provider_projection_guard() RETURNS trigger LANGUAGE plpgsql
  SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
  IF ROW(NEW.tenant_id,NEW.binding_id) IS DISTINCT FROM ROW(OLD.tenant_id,OLD.binding_id)
     OR NEW.revision<>OLD.revision+1 OR
     (TG_TABLE_NAME='sync_checkpoints' AND
       (to_jsonb(NEW)->'stream') IS DISTINCT FROM (to_jsonb(OLD)->'stream')) THEN
    RAISE EXCEPTION 'Stale provider projection or changed source' USING ERRCODE='23514';
  END IF;
  RETURN NEW; END $$;
REVOKE ALL ON FUNCTION app.provider_projection_guard() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER provider_checkpoint_revision BEFORE UPDATE ON app.sync_checkpoints
  FOR EACH ROW EXECUTE FUNCTION app.provider_projection_guard();
CREATE TRIGGER provider_readiness_revision BEFORE UPDATE ON app.source_readiness
  FOR EACH ROW EXECUTE FUNCTION app.provider_projection_guard();

CREATE FUNCTION app.provider_run_identity_guard() RETURNS trigger LANGUAGE plpgsql
  SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
  IF (to_jsonb(NEW)-'status'-'started_at'-'finished_at') IS DISTINCT FROM
     (to_jsonb(OLD)-'status'-'started_at'-'finished_at') THEN
    RAISE EXCEPTION 'Immutable sync authorization snapshot' USING ERRCODE='23514';
  END IF;
  RETURN NEW; END $$;
REVOKE ALL ON FUNCTION app.provider_run_identity_guard() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER provider_run_identity BEFORE UPDATE ON app.sync_runs
  FOR EACH ROW EXECUTE FUNCTION app.provider_run_identity_guard();

CREATE FUNCTION app.provider_source_visible(p_tenant uuid,p_binding uuid) RETURNS boolean
  LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
  SELECT p_tenant=app.current_tenant_id() AND app.tenant_is_member(p_tenant) AND EXISTS(
    SELECT 1 FROM app.provider_source_bindings b
    JOIN app.provider_profiles p ON (p.tenant_id,p.id)=(b.tenant_id,b.profile_id)
    JOIN app.provider_configurations cfg ON (cfg.tenant_id,cfg.id)=(p.tenant_id,p.configuration_id)
    JOIN app.connections c ON (c.tenant_id,c.workspace_id,c.id)=(b.tenant_id,b.workspace_id,b.connection_id)
    JOIN app.provider_namespaces n ON (n.tenant_id,n.id)=(c.tenant_id,c.provider_namespace_id)
    JOIN app.workspaces w ON (w.tenant_id,w.id)=(b.tenant_id,b.workspace_id)
    JOIN app.memberships m ON (m.tenant_id,m.workspace_id)=(w.tenant_id,w.id)
    WHERE b.tenant_id=p_tenant AND b.id=p_binding AND b.status='verified'
      AND p.status='active' AND cfg.status='active' AND c.status='synthetic' AND n.status='active'
      AND p.authorized_user_id=app.tenant_actor_id() AND w.owner_user_id=app.tenant_actor_id()
      AND m.user_id=app.tenant_actor_id() AND m.role='Owner'
      AND app.privacy_has_consent(w.id,'financial_data'))
  $$;
REVOKE ALL ON FUNCTION app.provider_source_visible(uuid,uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.provider_source_visible(uuid,uuid) TO fincopilot_app;

CREATE FUNCTION app.provider_enrichment_visible(p_tenant uuid,p_binding uuid,p_config uuid)
  RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
  SELECT app.provider_source_visible(p_tenant,p_binding) AND EXISTS(
    SELECT 1 FROM app.provider_configurations
    WHERE tenant_id=p_tenant AND id=p_config AND status='active')
  $$;
REVOKE ALL ON FUNCTION app.provider_enrichment_visible(uuid,uuid,uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.provider_enrichment_visible(uuid,uuid,uuid) TO fincopilot_app;

-- This lock gate supports existing synthetic work only. Phase 1 consent and
-- lifecycle writers must be reviewed before any Sandbox persistence is enabled.
CREATE FUNCTION app.provider_lock_source(p_binding uuid,p_generation integer,
  p_profile_generation integer,p_configuration_generation integer) RETURNS void
  LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE b app.provider_source_bindings; p app.provider_profiles; cfg app.provider_configurations;
BEGIN
  PERFORM * FROM app.verify_tenant(app.current_tenant_id());
  SELECT * INTO b FROM app.provider_source_bindings
    WHERE tenant_id=app.current_tenant_id() AND id=p_binding;
  IF NOT FOUND THEN RAISE EXCEPTION 'Provider source denied' USING ERRCODE='42501'; END IF;
  PERFORM app.finance_require_owner(b.workspace_id);
  PERFORM app.privacy_require_consent(b.workspace_id,'financial_data');
  PERFORM app.finance_require_namespace((SELECT provider_namespace_id FROM app.connections
    WHERE tenant_id=b.tenant_id AND id=b.connection_id));
  PERFORM 1 FROM app.connections WHERE tenant_id=b.tenant_id AND id=b.connection_id
    AND status='synthetic' FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Provider source denied' USING ERRCODE='42501'; END IF;
  SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=b.tenant_id AND id=b.profile_id FOR SHARE;
  SELECT * INTO cfg FROM app.provider_configurations
    WHERE tenant_id=b.tenant_id AND id=p.configuration_id FOR SHARE;
  SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=b.tenant_id AND id=p_binding FOR SHARE;
  IF b.status<>'verified' OR b.generation IS DISTINCT FROM p_generation OR p.status<>'active'
     OR p.generation IS DISTINCT FROM p_profile_generation
     OR cfg.generation IS DISTINCT FROM p_configuration_generation
     OR p.authorized_user_id IS DISTINCT FROM app.tenant_actor_id() OR cfg.status<>'active'
     OR cfg.adapter<>'mock' OR cfg.environment<>'synthetic' THEN
    RAISE EXCEPTION 'Provider source denied' USING ERRCODE='42501';
  END IF;
END $$;
REVOKE ALL ON FUNCTION app.provider_lock_source(uuid,integer,integer,integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.provider_lock_source(uuid,integer,integer,integer) TO fincopilot_app;
"""
