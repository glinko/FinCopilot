"""Opaque current-scope invalidation and replay-safe rebuild completion metadata."""

from alembic import op

revision = "p221_0045"
down_revision = "p219_0044"
branch_labels = None
depends_on = None

TABLES = (
    "analytics_invalidation_configuration",
    "analytics_invalidation_workspaces",
    "analytics_invalidation_completions",
    "analytics_invalidation_notices",
)
PRIVATE_FUNCTIONS = (
    "analytics_invalidation_mark(uuid,uuid[])",
    "analytics_invalidation_config_mark(uuid)",
    "analytics_invalidation_capture()",
    "analytics_restore_quarantine()",
    "privacy_export_rows_pre_invalidation(uuid,uuid,uuid,integer,text)",
    "privacy_export_rows(uuid,uuid,uuid,integer,text)",
)
OWNER_FUNCTIONS = (
    "analytics_invalidation_owner(uuid[])",
    "analytics_invalidation_checkpoint(uuid[],text,text,uuid)",
    "analytics_invalidation_complete(uuid[],text,text,text,uuid)",
)

# Only actual producer/control tables. Automatic recurring/insight output writes
# and immutable histories/read audits are deliberately not input changes. Their
# explicit command receipts below are inserted only by the manual decision path.
SCOPE_TABLES = (
    "accounts",
    "connections",
    "transaction_versions",
    "balance_snapshots",
    "balance_source_choices",
    "classifications",
    "allocation_sets",
    "transaction_allocations",
    "transaction_enrichments",
    "category_decisions",
    "purpose_reviews",
    "transfer_reviews",
    "economic_relationships",
    "planning_plans",
    "planning_occurrences",
    "analytics_history_heads",
    "sync_runs",
    "sync_issues",
    "source_readiness",
    "provider_namespaces",
    "provider_configurations",
    "provider_profiles",
    "provider_profile_contexts",
    "provider_profile_scopes",
    "provider_source_bindings",
    "provider_route_revisions",
    "account_external_refs",
    "reconciliation_account_links",
    "reconciliation_source_choices",
    "reconciliation_transaction_links",
    "reconciliation_decisions",
    "connection_lifecycle",
    "consents",
    "memberships",
    "tenant_memberships",
    "business_projections",
    "projection_revocations",
    "staff_analysis_agreements",
    "staff_analysis_source_rights",
    "staff_analysis_delegations",
    "event_subscriptions",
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
        op.execute(
            "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') "
            f"THEN REVOKE ALL ON app.{table} FROM fincopilot_worker; END IF;END $$"
        )
    op.execute(FUNCTIONS)
    op.execute(PRIVACY)
    for signature in (*PRIVATE_FUNCTIONS, *OWNER_FUNCTIONS):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
        op.execute(
            "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') "
            f"THEN REVOKE ALL ON FUNCTION app.{signature} FROM fincopilot_worker; END IF;END $$"
        )
    for signature in OWNER_FUNCTIONS:
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")
    op.execute(
        "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_admin') "
        "THEN GRANT EXECUTE ON FUNCTION app.analytics_restore_quarantine() TO fincopilot_admin; END IF;END $$"
    )
    op.execute(
        "REVOKE ALL ON FUNCTION worker.analytics_invalidation_consume(uuid,uuid,uuid,uuid,uuid) "
        "FROM PUBLIC,fincopilot_app"
    )
    op.execute(
        "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN "
        "GRANT EXECUTE ON FUNCTION worker.analytics_invalidation_consume(uuid,uuid,uuid,uuid,uuid) "
        "TO fincopilot_worker; END IF;END $$"
    )
    op.execute(
        "REVOKE ALL ON FUNCTION worker.privacy_erase_pre_invalidation(uuid,uuid,uuid,uuid),"
        "worker.privacy_erase(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app"
    )
    op.execute(
        "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN "
        "REVOKE ALL ON FUNCTION worker.privacy_erase_pre_invalidation(uuid,uuid,uuid,uuid) FROM fincopilot_worker; "
        "GRANT EXECUTE ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) TO fincopilot_worker; END IF;END $$"
    )
    for table in SCOPE_TABLES:
        op.execute(
            f"CREATE TRIGGER analytics_invalidation AFTER INSERT OR UPDATE OR DELETE ON app.{table} "
            "FOR EACH ROW EXECUTE FUNCTION app.analytics_invalidation_capture()"
        )
    for table in ("transactions", "workspaces"):
        op.execute(
            f"CREATE TRIGGER analytics_invalidation AFTER INSERT OR UPDATE ON app.{table} "
            "FOR EACH ROW EXECUTE FUNCTION app.analytics_invalidation_capture()"
        )
        op.execute(
            f"CREATE TRIGGER analytics_invalidation_delete BEFORE DELETE ON app.{table} "
            "FOR EACH ROW EXECUTE FUNCTION app.analytics_invalidation_capture()"
        )
    for table in ("recurring_requests", "insight_requests"):
        op.execute(
            f"CREATE TRIGGER analytics_invalidation AFTER INSERT ON app.{table} "
            "FOR EACH ROW EXECUTE FUNCTION app.analytics_invalidation_capture()"
        )
    for table in ("tenants", "tenant_settings", "presentation_rollout"):
        op.execute(
            f"CREATE TRIGGER analytics_invalidation AFTER INSERT OR UPDATE OR DELETE ON app.{table} "
            "FOR EACH ROW EXECUTE FUNCTION app.analytics_invalidation_capture()"
        )
    op.execute(
        "CREATE TRIGGER analytics_invalidation AFTER UPDATE OR DELETE ON worker.principals "
        "FOR EACH ROW EXECUTE FUNCTION app.analytics_invalidation_capture()"
    )


def downgrade() -> None:
    raise RuntimeError(
        "Rebuild request identities and restore fences require forward repair or protected restore"
    )


SCHEMA = r"""
CREATE TABLE app.analytics_invalidation_configuration(
 tenant_id uuid PRIMARY KEY REFERENCES app.tenants(id) ON DELETE CASCADE,
 revision bigint NOT NULL DEFAULT 0 CHECK(revision>=0),
 restore_epoch uuid NOT NULL DEFAULT gen_random_uuid(),restored_at timestamptz
);
CREATE TABLE app.analytics_invalidation_workspaces(
 tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,revision bigint NOT NULL DEFAULT 0 CHECK(revision>=0),
 PRIMARY KEY(tenant_id,workspace_id),
 FOREIGN KEY(tenant_id,workspace_id) REFERENCES app.workspaces(tenant_id,id) ON DELETE CASCADE
);
CREATE TABLE app.analytics_invalidation_completions(
 tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,
 actor_id uuid NOT NULL REFERENCES app.users(id) ON DELETE CASCADE,request_id uuid NOT NULL,
 workspace_ids uuid[] NOT NULL CHECK(cardinality(workspace_ids) BETWEEN 1 AND 100),
 query_key text NOT NULL CHECK(query_key~'^[a-f0-9]{64}$'),
 generation text NOT NULL CHECK(generation~'^[a-f0-9]{64}$'),
 revision text NOT NULL CHECK(revision~'^[a-f0-9]{64}$'),
 completed_at timestamptz NOT NULL DEFAULT clock_timestamp(),PRIMARY KEY(tenant_id,actor_id,request_id)
);
CREATE INDEX analytics_completion_workspace ON app.analytics_invalidation_completions USING gin(workspace_ids);
CREATE TABLE app.analytics_invalidation_notices(
 tenant_id uuid NOT NULL,subscription_id uuid NOT NULL,event_id uuid NOT NULL,workspace_id uuid NOT NULL,
 configuration_revision bigint NOT NULL CHECK(configuration_revision>=0),
 workspace_revision bigint NOT NULL CHECK(workspace_revision>=0),restore_epoch uuid NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),PRIMARY KEY(tenant_id,subscription_id,event_id),
 FOREIGN KEY(tenant_id,subscription_id,event_id) REFERENCES app.event_deliveries(tenant_id,subscription_id,event_id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,workspace_id) REFERENCES app.workspaces(tenant_id,id) ON DELETE CASCADE
);
CREATE INDEX analytics_notice_workspace ON app.analytics_invalidation_notices(tenant_id,workspace_id);
INSERT INTO app.analytics_invalidation_configuration(tenant_id) SELECT id FROM app.tenants;
INSERT INTO app.analytics_invalidation_workspaces(tenant_id,workspace_id) SELECT tenant_id,id FROM app.workspaces;
"""

FUNCTIONS = r"""
CREATE FUNCTION app.analytics_invalidation_mark(p_tenant uuid,p_ids uuid[]) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE selected uuid;
BEGIN
 -- No source-row lookup or grants are exposed by this private trigger helper.
 -- During a parent tenant/workspace cascade its metadata may already be gone.
 IF NOT EXISTS(SELECT 1 FROM app.analytics_invalidation_configuration WHERE tenant_id=p_tenant) THEN RETURN;END IF;
 FOR selected IN SELECT DISTINCT w.id FROM app.workspaces w
  WHERE w.tenant_id=p_tenant AND w.id=ANY(p_ids) ORDER BY w.id LOOP
  INSERT INTO app.analytics_invalidation_workspaces(tenant_id,workspace_id,revision)
   VALUES(p_tenant,selected,1) ON CONFLICT(tenant_id,workspace_id)
   DO UPDATE SET revision=app.analytics_invalidation_workspaces.revision+1;
 END LOOP;
END $$;

CREATE FUNCTION app.analytics_invalidation_config_mark(p_tenant uuid) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 UPDATE app.analytics_invalidation_configuration SET revision=revision+1 WHERE tenant_id=p_tenant;
END $$;

CREATE FUNCTION app.analytics_invalidation_capture() RETURNS trigger
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE data jsonb;rows jsonb;tenant uuid;row_tenant uuid;ids uuid[]='{}';extra uuid[];v_accounts uuid[];v_transactions uuid[];selected uuid;
BEGIN
 IF TG_OP='UPDATE' AND to_jsonb(OLD)=to_jsonb(NEW) THEN RETURN NEW;END IF;
 IF TG_TABLE_NAME='presentation_rollout' THEN
  UPDATE app.analytics_invalidation_configuration SET revision=revision+1;
  IF TG_OP='DELETE' THEN RETURN OLD;ELSE RETURN NEW;END IF;
 END IF;
 IF TG_TABLE_NAME='tenants' THEN
  IF TG_OP='INSERT' THEN INSERT INTO app.analytics_invalidation_configuration(tenant_id) VALUES(NEW.id) ON CONFLICT DO NOTHING;
  ELSIF TG_OP='UPDATE' THEN PERFORM app.analytics_invalidation_config_mark(NEW.id);END IF;
  IF TG_OP='DELETE' THEN RETURN OLD;ELSE RETURN NEW;END IF;
 END IF;
 IF TG_TABLE_NAME='tenant_settings' THEN
  IF TG_OP='DELETE' THEN PERFORM app.analytics_invalidation_config_mark(OLD.tenant_id);RETURN OLD;
  ELSE PERFORM app.analytics_invalidation_config_mark(NEW.tenant_id);RETURN NEW;END IF;
 END IF;
 rows=CASE WHEN TG_OP='UPDATE' THEN jsonb_build_array(to_jsonb(OLD),to_jsonb(NEW))
  WHEN TG_OP='DELETE' THEN jsonb_build_array(to_jsonb(OLD)) ELSE jsonb_build_array(to_jsonb(NEW)) END;
 FOR data IN SELECT value FROM jsonb_array_elements(rows) LOOP
  row_tenant=(data->>'tenant_id')::uuid;
  IF tenant IS NOT NULL AND row_tenant IS DISTINCT FROM tenant THEN RAISE EXCEPTION 'Immutable invalidation tenant' USING ERRCODE='23514';END IF;
  tenant=row_tenant;
  IF tenant IS NULL THEN RAISE EXCEPTION 'Invalid invalidation scope' USING ERRCODE='23514';END IF;
  -- Allocation targets are attribution, not financial access. Only the source
  -- workspace is dirtied; explicit projection grants have their own hooks.
  SELECT coalesce(array_agg(DISTINCT value::uuid),'{}') INTO extra FROM(
   SELECT data->>key AS value FROM unnest(CASE WHEN TG_TABLE_NAME='transaction_allocations'
    THEN ARRAY['source_workspace_id'] ELSE ARRAY['source_workspace_id','workspace_id','target_workspace_id','left_workspace','right_workspace','business_id'] END) x(key)
   UNION ALL SELECT value FROM jsonb_array_elements_text(coalesce(data->'workspace_ids','[]'))
  ) x WHERE value IS NOT NULL;
  ids=ids||extra;
  IF TG_TABLE_NAME='workspaces' THEN ids=ids||ARRAY[(data->>'id')::uuid];END IF;
  SELECT coalesce(array_agg(DISTINCT value::uuid),'{}') INTO v_accounts FROM(
   SELECT data->>key AS value FROM unnest(ARRAY['account_id','canonical_account_id','source_account_id']) x(key)
   UNION ALL SELECT value FROM jsonb_array_elements_text(coalesce(data->'account_ids','[]'))
  ) x WHERE value IS NOT NULL;
  SELECT coalesce(array_agg(DISTINCT source_workspace_id),'{}') INTO extra FROM app.accounts
   WHERE tenant_id=tenant AND id=ANY(v_accounts);ids=ids||extra;
  SELECT coalesce(array_agg(DISTINCT (data->>key)::uuid),'{}') INTO v_transactions
   FROM unnest(ARRAY['transaction_id','canonical_transaction_id','source_id','target_id','left_id','right_id','settlement_id']) x(key)
   WHERE data->>key IS NOT NULL;
  SELECT coalesce(array_agg(DISTINCT source_workspace_id),'{}') INTO extra FROM app.transactions
   WHERE tenant_id=tenant AND id=ANY(v_transactions);ids=ids||extra;
  IF data->>'binding_id' IS NOT NULL THEN
   SELECT coalesce(array_agg(DISTINCT workspace_id),'{}') INTO extra FROM app.provider_source_bindings
    WHERE tenant_id=tenant AND id=(data->>'binding_id')::uuid;ids=ids||extra;
  END IF;
  IF data->>'run_id' IS NOT NULL THEN
   SELECT coalesce(array_agg(DISTINCT workspace_id),'{}') INTO extra FROM app.sync_runs
    WHERE tenant_id=tenant AND id=(data->>'run_id')::uuid;ids=ids||extra;
  END IF;
  IF data->>'connection_id' IS NOT NULL THEN
   SELECT coalesce(array_agg(DISTINCT workspace_id),'{}') INTO extra FROM app.connections
    WHERE tenant_id=tenant AND id=(data->>'connection_id')::uuid;ids=ids||extra;
  END IF;
  IF data->>'projection_id' IS NOT NULL THEN
   SELECT coalesce(array_agg(DISTINCT id),'{}') INTO extra FROM(
    SELECT workspace_id AS id FROM app.business_projections WHERE tenant_id=tenant AND id=(data->>'projection_id')::uuid
    UNION SELECT business_id FROM app.business_projections WHERE tenant_id=tenant AND id=(data->>'projection_id')::uuid
   ) x;ids=ids||extra;
  END IF;
  IF TG_TABLE_NAME='provider_namespaces' THEN
   SELECT coalesce(array_agg(DISTINCT workspace_id),'{}') INTO extra FROM app.connections WHERE tenant_id=tenant AND provider_namespace_id=(data->>'id')::uuid;ids=ids||extra;
  ELSIF TG_TABLE_NAME='provider_configurations' THEN
   SELECT coalesce(array_agg(DISTINCT workspace_id),'{}') INTO extra FROM app.provider_source_bindings WHERE tenant_id=tenant AND configuration_id=(data->>'id')::uuid;ids=ids||extra;
  ELSIF TG_TABLE_NAME='provider_profiles' THEN
   SELECT coalesce(array_agg(DISTINCT workspace_id),'{}') INTO extra FROM app.provider_source_bindings WHERE tenant_id=tenant AND profile_id=(data->>'id')::uuid;ids=ids||extra;
  ELSIF TG_TABLE_NAME='provider_profile_contexts' THEN
   SELECT coalesce(array_agg(DISTINCT workspace_id),'{}') INTO extra FROM app.provider_source_bindings WHERE tenant_id=tenant AND profile_id=(data->>'profile_id')::uuid;ids=ids||extra;
  ELSIF TG_TABLE_NAME='tenant_memberships' THEN
   SELECT coalesce(array_agg(DISTINCT id),'{}') INTO extra FROM(
    SELECT id FROM app.workspaces WHERE tenant_id=tenant AND owner_user_id=(data->>'user_id')::uuid
    UNION SELECT workspace_id FROM app.business_projections WHERE tenant_id=tenant AND (recipient_id=(data->>'user_id')::uuid OR grantor_id=(data->>'user_id')::uuid)
    UNION SELECT business_id FROM app.business_projections WHERE tenant_id=tenant AND (recipient_id=(data->>'user_id')::uuid OR grantor_id=(data->>'user_id')::uuid)
    UNION SELECT a.source_workspace_id FROM app.staff_analysis_delegations d JOIN app.accounts a ON a.tenant_id=d.tenant_id AND a.id=ANY(d.account_ids)
     WHERE d.tenant_id=tenant AND (d.recipient_id=(data->>'user_id')::uuid OR d.grantor_id=(data->>'user_id')::uuid)
    UNION SELECT unnest(g.workspace_ids) FROM app.staff_analysis_agreements g WHERE g.tenant_id=tenant AND data->>'role'='tenant_admin'
   ) x;ids=ids||extra;
  ELSIF TG_TABLE_SCHEMA='worker' AND TG_TABLE_NAME='principals' THEN
   SELECT coalesce(array_agg(DISTINCT workspace_id),'{}') INTO extra FROM app.event_subscriptions WHERE tenant_id=tenant AND principal_id=(data->>'id')::uuid;ids=ids||extra;
  END IF;
 END LOOP;
 IF TG_OP='DELETE' AND TG_TABLE_NAME IN('transactions','workspaces') THEN
  -- Explicit source erasure/reset and workspace removal also erase this new
  -- opaque derivative. Ordinary source updates retain idempotency identities.
  DELETE FROM app.analytics_invalidation_completions WHERE tenant_id=tenant AND workspace_ids && ids;
  DELETE FROM app.analytics_invalidation_notices WHERE tenant_id=tenant AND workspace_id=ANY(ids);
 END IF;
 PERFORM app.analytics_invalidation_mark(tenant,ids);
 IF TG_OP='DELETE' THEN RETURN OLD;ELSE RETURN NEW;END IF;
END $$;

CREATE FUNCTION app.analytics_invalidation_owner(p_ids uuid[]) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE authority text;configuration app.analytics_invalidation_configuration;items jsonb;value jsonb;
BEGIN
 IF p_ids IS NULL OR cardinality(p_ids) NOT BETWEEN 1 AND 100 OR array_ndims(p_ids) IS DISTINCT FROM 1
  OR array_position(p_ids,NULL) IS NOT NULL OR(SELECT count(DISTINCT id) FROM unnest(p_ids) x(id))<>cardinality(p_ids)
 THEN RAISE EXCEPTION 'Invalid invalidation selection' USING ERRCODE='23514';END IF;
 authority=app.analytics_owner_authority(p_ids);
 SELECT * INTO configuration FROM app.analytics_invalidation_configuration WHERE tenant_id=app.current_tenant_id() FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Invalidation unavailable' USING ERRCODE='40001';END IF;
 SELECT jsonb_agg(jsonb_build_object('workspace_id',selected.id,'revision',coalesce(epoch.revision,0)) ORDER BY selected.id)
  INTO items FROM unnest(p_ids) selected(id) LEFT JOIN app.analytics_invalidation_workspaces epoch
   ON epoch.tenant_id=configuration.tenant_id AND epoch.workspace_id=selected.id;
 value=jsonb_build_object('tenant_id',configuration.tenant_id,'actor_id',app.tenant_actor_id(),
  'authority_revision',authority,'configuration_revision',configuration.revision,'restore_epoch',configuration.restore_epoch,'workspaces',items);
 RETURN value||jsonb_build_object('revision',encode(sha256(convert_to(value::text,'UTF8')),'hex'));
END $$;

CREATE FUNCTION app.analytics_invalidation_checkpoint(p_ids uuid[],p_query text,p_expected text,p_request uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE snapshot jsonb;receipt app.analytics_invalidation_completions;ids uuid[];
BEGIN
 IF p_query IS NULL OR p_query!~'^[a-f0-9]{64}$' OR p_expected IS NULL OR p_expected!~'^[a-f0-9]{64}$' OR p_request IS NULL
 THEN RAISE EXCEPTION 'Invalid rebuild identity' USING ERRCODE='23514';END IF;
 snapshot=app.analytics_invalidation_owner(p_ids);
 IF snapshot->>'revision' IS DISTINCT FROM p_expected THEN RAISE EXCEPTION 'Rebuild generation changed' USING ERRCODE='40001';END IF;
 ids=ARRAY(SELECT id FROM unnest(p_ids) x(id) ORDER BY id);
 SELECT * INTO receipt FROM app.analytics_invalidation_completions WHERE tenant_id=app.current_tenant_id()
  AND actor_id=app.tenant_actor_id() AND request_id=p_request;
 IF NOT FOUND THEN RETURN NULL;END IF;
 IF receipt.workspace_ids IS DISTINCT FROM ids OR receipt.query_key<>p_query OR receipt.generation<>p_expected
 THEN RAISE EXCEPTION 'Rebuild request changed' USING ERRCODE='40001';END IF;
 RETURN jsonb_build_object('tenant_id',receipt.tenant_id,'actor_id',receipt.actor_id,'request_id',receipt.request_id,
  'query_key',receipt.query_key,'generation',receipt.generation,'revision',receipt.revision,'status','duplicate','completed_at',receipt.completed_at);
END $$;

CREATE FUNCTION app.analytics_invalidation_complete(p_ids uuid[],p_query text,p_expected text,p_revision text,p_request uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE previous jsonb;receipt app.analytics_invalidation_completions;snapshot jsonb;locked_count bigint;
BEGIN
 IF p_revision IS NULL OR p_revision!~'^[a-f0-9]{64}$' THEN RAISE EXCEPTION 'Invalid rebuild revision' USING ERRCODE='23514';END IF;
 previous=app.analytics_invalidation_checkpoint(p_ids,p_query,p_expected,p_request);
 IF previous IS NOT NULL THEN
  IF previous->>'revision' IS DISTINCT FROM p_revision THEN RAISE EXCEPTION 'Rebuild request changed' USING ERRCODE='40001';END IF;
  RETURN previous;
 END IF;
 -- Only lock validated current Owner scopes, at the final completion boundary.
 -- Producer epoch updates then either precede this recheck or dirty the scope
 -- after our receipt commits. No financial writes follow these metadata locks.
 PERFORM epoch.workspace_id FROM app.analytics_invalidation_workspaces epoch
  WHERE epoch.tenant_id=app.current_tenant_id() AND epoch.workspace_id=ANY(p_ids)
  ORDER BY epoch.workspace_id FOR SHARE;
 GET DIAGNOSTICS locked_count=ROW_COUNT;
 IF locked_count<>cardinality(p_ids) THEN RAISE EXCEPTION 'Invalidation unavailable' USING ERRCODE='40001';END IF;
 snapshot=app.analytics_invalidation_owner(p_ids);
 IF snapshot->>'revision' IS DISTINCT FROM p_expected THEN RAISE EXCEPTION 'Rebuild generation changed' USING ERRCODE='40001';END IF;
 INSERT INTO app.analytics_invalidation_completions(tenant_id,actor_id,request_id,workspace_ids,query_key,generation,revision)
  VALUES(app.current_tenant_id(),app.tenant_actor_id(),p_request,ARRAY(SELECT id FROM unnest(p_ids) x(id) ORDER BY id),p_query,p_expected,p_revision)
  RETURNING * INTO receipt;
 RETURN jsonb_build_object('tenant_id',receipt.tenant_id,'actor_id',receipt.actor_id,'request_id',receipt.request_id,
  'query_key',receipt.query_key,'generation',receipt.generation,'revision',receipt.revision,'status','completed','completed_at',receipt.completed_at);
END $$;

CREATE FUNCTION app.analytics_restore_quarantine() RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF session_user NOT IN('fincopilot_migrator','fincopilot_admin','postgres') THEN RAISE EXCEPTION 'Restore authority required' USING ERRCODE='42501';END IF;
 UPDATE app.analytics_invalidation_configuration SET revision=revision+1,restore_epoch=gen_random_uuid(),restored_at=clock_timestamp();
 DELETE FROM app.analytics_invalidation_completions;
 DELETE FROM app.analytics_invalidation_notices;
END $$;

CREATE FUNCTION worker.analytics_invalidation_consume(p_principal uuid,p_tenant uuid,p_subscription uuid,p_event uuid,p_claim uuid) RETURNS text
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE status text;event app.event_outbox;configuration app.analytics_invalidation_configuration;workspace_revision bigint;
BEGIN
 -- Original fixed consumer is unchanged and owns all principal, subscription,
 -- proof/latest-stream, lease, claim, duplicate and receipt checks and locks.
 status=worker.event_consume(p_principal,p_tenant,p_subscription,p_event,p_claim);
 IF status NOT IN('completed','duplicate') THEN RETURN status;END IF;
 SELECT * INTO event FROM app.event_outbox WHERE tenant_id=p_tenant AND id=p_event;
 SELECT * INTO configuration FROM app.analytics_invalidation_configuration WHERE tenant_id=p_tenant FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Invalidation unavailable' USING ERRCODE='40001';END IF;
 IF configuration.restored_at IS NOT NULL AND event.recorded_at<configuration.restored_at THEN RETURN 'suppressed';END IF;
 SELECT revision INTO workspace_revision FROM app.analytics_invalidation_workspaces WHERE tenant_id=p_tenant AND workspace_id=event.workspace_id;
 INSERT INTO app.analytics_invalidation_notices(tenant_id,subscription_id,event_id,workspace_id,configuration_revision,workspace_revision,restore_epoch)
  VALUES(p_tenant,p_subscription,p_event,event.workspace_id,configuration.revision,coalesce(workspace_revision,0),configuration.restore_epoch)
  ON CONFLICT(tenant_id,subscription_id,event_id) DO NOTHING;
 RETURN status;
END $$;
"""


PRIVACY = r"""
ALTER FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) RENAME TO privacy_export_rows_pre_invalidation;
CREATE FUNCTION app.privacy_export_rows(p_tenant uuid,p_actor uuid,p_workspace uuid,p_section integer,p_cursor text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE base jsonb;extra jsonb;result jsonb;
BEGIN
 base=app.privacy_export_rows_pre_invalidation(p_tenant,p_actor,p_workspace,p_section,p_cursor);
 IF p_section<>9 THEN RETURN base;END IF;
 -- Export only the requester's own receipt and this selected workspace. Opaque
 -- engine/query/authority proofs and other workspace inventories are internal.
 SELECT coalesce(jsonb_agg(value ORDER BY key),'[]') INTO extra FROM(
  SELECT 'analytics.completion:'||r.request_id::text AS key,
   jsonb_build_object('key','analytics.completion:'||r.request_id::text,'value',
    jsonb_build_object('record_type','analytics_rebuild_completion','request_id',r.request_id,
     'workspace_id',p_workspace,'completed_at',r.completed_at)) AS value
  FROM app.analytics_invalidation_completions r WHERE r.tenant_id=p_tenant AND r.actor_id=p_actor
   AND r.workspace_ids @> ARRAY[p_workspace]
   AND(p_cursor IS NULL OR 'analytics.completion:'||r.request_id::text>p_cursor)
  ORDER BY key LIMIT 25
 ) page;
 SELECT coalesce(jsonb_agg(value ORDER BY value->>'key'),'[]') INTO result FROM(
  SELECT value FROM jsonb_array_elements(base||extra) x(value)
   WHERE p_cursor IS NULL OR value->>'key'>p_cursor ORDER BY value->>'key' LIMIT 25
 ) page;
 RETURN result;
END $$;

ALTER FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) RENAME TO privacy_erase_pre_invalidation;
CREATE FUNCTION worker.privacy_erase(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE claim jsonb;j app.privacy_jobs;removed integer;
BEGIN
 claim=worker.privacy_claim(p_principal,p_tenant,p_id,p_claim);
 IF claim ? 'terminal' THEN RETURN claim;END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=p_tenant AND id=p_id FOR UPDATE;
 IF j.kind<>'delete' THEN RAISE EXCEPTION 'Privacy operation denied' USING ERRCODE='42501';END IF;
 IF NOT app.privacy_cross_scope(p_tenant,j.workspace_id) THEN
  DELETE FROM app.analytics_invalidation_completions WHERE ctid IN(
   SELECT ctid FROM app.analytics_invalidation_completions
    WHERE tenant_id=p_tenant AND workspace_ids @> ARRAY[j.workspace_id] LIMIT 128);
  GET DIAGNOSTICS removed=ROW_COUNT;
  IF removed=0 THEN
   DELETE FROM app.analytics_invalidation_notices WHERE ctid IN(
    SELECT ctid FROM app.analytics_invalidation_notices
     WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   GET DIAGNOSTICS removed=ROW_COUNT;
  END IF;
  IF removed>0 THEN
   UPDATE app.privacy_jobs SET local_state='running',reason='working',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;
   RETURN jsonb_build_object('continue',true);
  END IF;
 END IF;
 RETURN worker.privacy_erase_pre_invalidation(p_principal,p_tenant,p_id,p_claim);
END $$;
"""
