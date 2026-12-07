"""Stable taxonomy, immutable scoped mappings and independent category confirmations."""

from alembic import op

revision = "p116_0024"
down_revision = "p115_0023"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(FUNCTIONS)
    for table in (
        "category_taxonomy",
        "category_mapping_releases",
        "category_mapping_entries",
        "category_decisions",
    ):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(
            f"CREATE TRIGGER provider_append_only BEFORE UPDATE ON app.{table} FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update()"
        )
    # Seed after DDL: the deferred catalogue FK queues trigger events until commit.
    op.execute(SEED)
    for signature in (
        "taxonomy_catalogue(integer)",
        "taxonomy_publish_mapping(uuid,text,integer,jsonb,uuid)",
        "taxonomy_confirm(uuid,integer,integer,integer,text,uuid)",
        "taxonomy_snapshot(uuid)",
        "taxonomy_history(uuid,integer,integer)",
        "reconciliation_apply(uuid,uuid,uuid,integer,text,uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Category history requires reviewed forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.category_taxonomy(
 version integer NOT NULL CHECK(version>0),code varchar(63) NOT NULL CHECK(code ~ '^[a-z][a-z0-9_.]{0,62}$'),
 parent_code varchar(63),label varchar(100) NOT NULL CHECK(btrim(label)<>''),
 PRIMARY KEY(version,code),FOREIGN KEY(version,parent_code) REFERENCES app.category_taxonomy(version,code) DEFERRABLE INITIALLY DEFERRED
);
CREATE TABLE app.category_mapping_releases(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,binding_id uuid NOT NULL,
 schema_version varchar(100) NOT NULL,revision integer NOT NULL CHECK(revision>0),taxonomy_version integer NOT NULL DEFAULT 1 CHECK(taxonomy_version=1),
 request_id uuid NOT NULL,digest text NOT NULL CHECK(digest ~ '^[a-f0-9]{64}$'),source_proof jsonb NOT NULL,
 actor_id uuid NOT NULL,recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,request_id),UNIQUE(tenant_id,binding_id,schema_version,revision),UNIQUE(tenant_id,binding_id,id,taxonomy_version),
 FOREIGN KEY(tenant_id,workspace_id,binding_id) REFERENCES app.provider_source_bindings(tenant_id,workspace_id,id),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES app.tenant_memberships(tenant_id,user_id)
);
CREATE TABLE app.category_mapping_entries(
 tenant_id uuid NOT NULL,binding_id uuid NOT NULL,release_id uuid NOT NULL,taxonomy_version integer NOT NULL,
 source_label varchar(255) NOT NULL,category_code varchar(63) NOT NULL CHECK(category_code<>'activity'),
 PRIMARY KEY(release_id,source_label),
 FOREIGN KEY(tenant_id,binding_id,release_id,taxonomy_version) REFERENCES app.category_mapping_releases(tenant_id,binding_id,id,taxonomy_version),
 FOREIGN KEY(taxonomy_version,category_code) REFERENCES app.category_taxonomy(version,code)
);
CREATE TABLE app.category_decisions(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,transaction_id uuid NOT NULL,
 source_revision integer NOT NULL,revision integer NOT NULL CHECK(revision>0),expected_classification_revision integer NOT NULL,
 taxonomy_version integer NOT NULL DEFAULT 1 CHECK(taxonomy_version=1),category_code varchar(63) NOT NULL CHECK(category_code<>'activity'),
 legacy_digest text NOT NULL CHECK(legacy_digest ~ '^[a-f0-9]{64}$'),request_id uuid NOT NULL,actor_id uuid NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,transaction_id,revision),UNIQUE(tenant_id,request_id),
 FOREIGN KEY(tenant_id,workspace_id,transaction_id,source_revision) REFERENCES app.transaction_versions(tenant_id,source_workspace_id,transaction_id,revision) ON DELETE CASCADE,
 FOREIGN KEY(taxonomy_version,category_code) REFERENCES app.category_taxonomy(version,code),
 FOREIGN KEY(tenant_id,actor_id) REFERENCES app.tenant_memberships(tenant_id,user_id)
);
CREATE INDEX category_current_decision ON app.category_decisions(tenant_id,transaction_id,revision DESC);
"""

SEED = 'INSERT INTO app.category_taxonomy(version,code,parent_code,label) SELECT 1,code,parent,label FROM jsonb_to_recordset(\'[{"code": "activity", "parent": null, "label": "Financial activity"}, {"code": "income", "parent": "activity", "label": "Income"}, {"code": "income.salary", "parent": "income", "label": "Salary"}, {"code": "income.contractor", "parent": "income", "label": "Contractor income"}, {"code": "income.business", "parent": "income", "label": "Business revenue"}, {"code": "income.interest", "parent": "income", "label": "Interest"}, {"code": "income.other", "parent": "income", "label": "Other income"}, {"code": "expenses", "parent": "activity", "label": "Expenses"}, {"code": "expenses.housing", "parent": "expenses", "label": "Housing"}, {"code": "expenses.food", "parent": "expenses", "label": "Food"}, {"code": "expenses.food.groceries", "parent": "expenses.food", "label": "Groceries"}, {"code": "expenses.food.dining", "parent": "expenses.food", "label": "Dining"}, {"code": "expenses.transportation", "parent": "expenses", "label": "Transportation"}, {"code": "expenses.utilities", "parent": "expenses", "label": "Utilities"}, {"code": "expenses.healthcare", "parent": "expenses", "label": "Healthcare"}, {"code": "expenses.shopping", "parent": "expenses", "label": "Shopping"}, {"code": "expenses.entertainment", "parent": "expenses", "label": "Entertainment"}, {"code": "expenses.insurance", "parent": "expenses", "label": "Insurance"}, {"code": "expenses.professional_services", "parent": "expenses", "label": "Professional services"}, {"code": "expenses.software", "parent": "expenses", "label": "Software and technology"}, {"code": "expenses.equipment", "parent": "expenses", "label": "Equipment"}, {"code": "expenses.marketing", "parent": "expenses", "label": "Marketing"}, {"code": "expenses.office", "parent": "expenses", "label": "Office expenses"}, {"code": "expenses.other", "parent": "expenses", "label": "Other expenses"}, {"code": "transfers", "parent": "activity", "label": "Transfers"}, {"code": "transfers.internal", "parent": "transfers", "label": "Internal account transfer"}, {"code": "transfers.card_payment", "parent": "transfers", "label": "Credit card payment"}, {"code": "transfers.owner_contribution", "parent": "transfers", "label": "Owner contribution"}, {"code": "transfers.owner_distribution", "parent": "transfers", "label": "Owner distribution"}, {"code": "transfers.other", "parent": "transfers", "label": "Other transfers"}, {"code": "financing", "parent": "activity", "label": "Financing"}, {"code": "financing.loan_proceeds", "parent": "financing", "label": "Loan proceeds"}, {"code": "financing.principal_repayment", "parent": "financing", "label": "Principal repayment"}, {"code": "financing.fees", "parent": "financing", "label": "Financing fees"}, {"code": "adjustments", "parent": "activity", "label": "Adjustments"}, {"code": "adjustments.refund", "parent": "adjustments", "label": "Refunds"}, {"code": "adjustments.reversal", "parent": "adjustments", "label": "Reversals"}, {"code": "adjustments.correction", "parent": "adjustments", "label": "Corrections"}, {"code": "uncategorized", "parent": "activity", "label": "Uncategorized"}]\'::jsonb) AS x(code text,parent text,label text);'

FUNCTIONS = r"""
CREATE FUNCTION app.taxonomy_catalogue(p_version integer) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE result jsonb;
BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 IF p_version IS DISTINCT FROM 1 THEN RAISE EXCEPTION 'Unknown taxonomy version' USING ERRCODE='23514'; END IF;
 SELECT jsonb_build_object('version',p_version,'categories',jsonb_agg(jsonb_build_object('code',code,'parent',parent_code,'label',label) ORDER BY code))
 INTO result FROM app.category_taxonomy WHERE version=p_version;
 RETURN result;
END $$;

CREATE FUNCTION app.taxonomy_publish_mapping(p_binding uuid,p_schema text,p_expected integer,p_entries jsonb,p_key uuid) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb;b app.provider_source_bindings;cfg app.provider_configurations;old app.category_mapping_releases;
 result uuid;digest text;current_revision integer;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('taxonomy-mapping:'||app.current_tenant_id()::text||':'||p_binding::text,0));
 proof=app.sync_source_lock(app.current_tenant_id(),p_binding);
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=app.current_tenant_id() AND id=p_binding;
 SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=b.tenant_id AND id=b.configuration_id;
 IF cfg.adapter NOT IN ('mock','quiltt') OR p_schema IS DISTINCT FROM (CASE WHEN cfg.adapter='quiltt' THEN 'quiltt/2026-04-01/fingoal-selected-v1' ELSE 'mock/enrichment-v1' END)
  OR p_expected IS NULL OR p_expected<0 OR p_expected>=2147483647 OR p_key IS NULL
  OR jsonb_typeof(p_entries) IS DISTINCT FROM 'object' OR octet_length(p_entries::text)>32768 THEN
  RAISE EXCEPTION 'Invalid category mapping' USING ERRCODE='23514'; END IF;
 IF (SELECT count(*) FROM jsonb_each(p_entries)) NOT BETWEEN 0 AND 100 OR EXISTS(
  SELECT 1 FROM jsonb_each(p_entries) e WHERE length(e.key)>255 OR btrim(e.key)='' OR e.key ~ '[[:cntrl:]]'
   OR jsonb_typeof(e.value)<>'string' OR e.value#>>'{}'='activity'
   OR NOT EXISTS(SELECT 1 FROM app.category_taxonomy c WHERE c.version=1 AND c.code=e.value#>>'{}')) THEN
  RAISE EXCEPTION 'Invalid category mapping entries' USING ERRCODE='23514'; END IF;
 digest=encode(sha256(convert_to(p_entries::text,'UTF8')),'hex');
 SELECT * INTO old FROM app.category_mapping_releases WHERE tenant_id=b.tenant_id AND request_id=p_key;
 IF FOUND THEN
  IF ROW(old.binding_id,old.schema_version,old.revision,old.digest,old.actor_id) IS DISTINCT FROM ROW(p_binding,p_schema,p_expected+1,digest,app.tenant_actor_id())
   THEN RAISE EXCEPTION 'Category mapping conflict' USING ERRCODE='40001'; END IF;
  IF old.source_proof IS DISTINCT FROM proof THEN RAISE EXCEPTION 'Stale mapping authority' USING ERRCODE='42501'; END IF;
  RETURN old.id;
 END IF;
 SELECT COALESCE(max(revision),0) INTO current_revision FROM app.category_mapping_releases WHERE tenant_id=b.tenant_id AND binding_id=b.id AND schema_version=p_schema;
 IF current_revision<>p_expected THEN RAISE EXCEPTION 'Category mapping revision conflict' USING ERRCODE='40001'; END IF;
 INSERT INTO app.category_mapping_releases(tenant_id,workspace_id,binding_id,schema_version,revision,request_id,digest,source_proof,actor_id)
 VALUES(b.tenant_id,b.workspace_id,b.id,p_schema,p_expected+1,p_key,digest,proof,app.tenant_actor_id()) RETURNING id INTO result;
 INSERT INTO app.category_mapping_entries(tenant_id,binding_id,release_id,taxonomy_version,source_label,category_code)
 SELECT b.tenant_id,b.id,result,1,key,value FROM jsonb_each_text(p_entries);
 RETURN result;
END $$;

CREATE FUNCTION app.taxonomy_confirm(p_target uuid,p_source integer,p_legacy integer,p_expected integer,p_code text,p_key uuid) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.transactions;legacy app.classifications;old app.category_decisions;current_revision integer;digest text;result uuid;ws uuid;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT source_workspace_id INTO ws FROM app.transactions WHERE tenant_id=app.current_tenant_id() AND id=p_target;
 IF ws IS NULL THEN RAISE EXCEPTION 'Category decision denied' USING ERRCODE='42501'; END IF;
 IF NOT app.reconciliation_current(app.current_tenant_id(),p_target,'transaction') THEN
  RAISE EXCEPTION 'Category target is not current' USING ERRCODE='42501'; END IF;
 t=app.finance_lock_transaction(ws,p_target);
 PERFORM app.privacy_require_consent(ws,'financial_data');
 IF p_source IS DISTINCT FROM t.source_revision THEN RAISE EXCEPTION 'Category source revision conflict' USING ERRCODE='40001'; END IF;
 IF p_key IS NULL OR p_expected IS NULL OR p_expected<0 OR p_expected>=2147483647 OR p_legacy IS NULL OR p_legacy<0
  OR p_code='activity' OR NOT EXISTS(SELECT 1 FROM app.category_taxonomy WHERE version=1 AND code=p_code) THEN
  RAISE EXCEPTION 'Invalid category decision' USING ERRCODE='23514'; END IF;
 SELECT * INTO old FROM app.category_decisions WHERE tenant_id=t.tenant_id AND request_id=p_key;
 IF FOUND THEN
  IF ROW(old.transaction_id,old.source_revision,old.revision,old.expected_classification_revision,old.category_code,old.actor_id)
   IS DISTINCT FROM ROW(p_target,p_source,p_expected+1,p_legacy,p_code,app.tenant_actor_id()) THEN
   RAISE EXCEPTION 'Category request conflict' USING ERRCODE='40001'; END IF;
  RETURN old.id;
 END IF;
 SELECT COALESCE(max(revision),0) INTO current_revision FROM app.category_decisions WHERE tenant_id=t.tenant_id AND transaction_id=t.id;
 IF current_revision<>p_expected OR t.classification_revision<>p_legacy THEN RAISE EXCEPTION 'Category revision conflict' USING ERRCODE='40001'; END IF;
 SELECT * INTO legacy FROM app.classifications WHERE tenant_id=t.tenant_id AND id=t.effective_classification_id;
 digest=encode(sha256(convert_to(CASE WHEN legacy.provenance IN ('user_confirmed','accountant_reviewed')
  THEN jsonb_build_array(legacy.id,legacy.provenance,legacy.category)::text ELSE 'null' END,'UTF8')),'hex');
 INSERT INTO app.category_decisions(tenant_id,workspace_id,transaction_id,source_revision,revision,expected_classification_revision,category_code,legacy_digest,request_id,actor_id)
 VALUES(t.tenant_id,t.source_workspace_id,t.id,p_source,p_expected+1,p_legacy,p_code,digest,p_key,app.tenant_actor_id()) RETURNING id INTO result;
 RETURN result;
END $$;

CREATE FUNCTION app.taxonomy_snapshot(p_target uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.transactions;legacy app.classifications;decision app.category_decisions;ws uuid;digest text;rows jsonb;bank_category text;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT source_workspace_id INTO ws FROM app.transactions WHERE tenant_id=app.current_tenant_id() AND id=p_target;
 IF ws IS NULL THEN RAISE EXCEPTION 'Category snapshot denied' USING ERRCODE='42501'; END IF;
 IF NOT app.reconciliation_current(app.current_tenant_id(),p_target,'transaction') THEN
  RAISE EXCEPTION 'Category target is not current' USING ERRCODE='42501'; END IF;
 t=app.finance_lock_transaction(ws,p_target);PERFORM app.privacy_require_consent(ws,'financial_data');
 -- Reuse exactly the accepted source-history authority boundary, not a new bypass.
 PERFORM app.enrichment_history(p_target,1,0);
 SELECT * INTO legacy FROM app.classifications WHERE tenant_id=t.tenant_id AND id=t.effective_classification_id;
 SELECT * INTO decision FROM app.category_decisions WHERE tenant_id=t.tenant_id AND transaction_id=t.id ORDER BY revision DESC LIMIT 1;
 SELECT provider_category INTO bank_category FROM app.transaction_versions WHERE tenant_id=t.tenant_id AND transaction_id=t.id AND revision=t.source_revision;
 digest=encode(sha256(convert_to(CASE WHEN legacy.provenance IN ('user_confirmed','accountant_reviewed')
  THEN jsonb_build_array(legacy.id,legacy.provenance,legacy.category)::text ELSE 'null' END,'UTF8')),'hex');
 WITH eligible AS (
  SELECT e.*,dense_rank() OVER(PARTITION BY e.binding_id,e.schema_version,e.route_revision ORDER BY e.observed_at DESC) AS rank
  FROM app.transaction_enrichments e JOIN app.transactions original ON original.tenant_id=e.tenant_id AND original.id=e.transaction_id
  WHERE e.tenant_id=t.tenant_id AND e.workspace_id=t.source_workspace_id AND COALESCE(e.canonical_transaction_id,e.transaction_id)=t.id
   AND COALESCE(e.canonical_revision,e.source_revision)=t.source_revision AND e.source_revision=original.source_revision
   AND e.status IN ('partial','complete') AND e.category IS NOT NULL AND e.observed_at IS NOT NULL
   AND EXISTS(SELECT 1 FROM app.provider_route_revisions r WHERE r.tenant_id=e.tenant_id AND r.account_id=e.account_id
    AND r.revision=e.route_revision AND r.enrichment_binding_id=e.binding_id AND r.enrichment_mode='embedded'
    AND r.revision=(SELECT max(revision) FROM app.provider_route_revisions WHERE tenant_id=e.tenant_id AND account_id=e.account_id))
 ),selected AS (SELECT * FROM eligible WHERE rank=1 ORDER BY binding_id,schema_version,id LIMIT 21)
 SELECT COALESCE(jsonb_agg(jsonb_build_object('id',e.id,'binding_id',e.binding_id,'schema_version',e.schema_version,
  'route_revision',e.route_revision,'provider',e.integration_ref,'category',e.category,'status',e.status,
  'observed_at',e.observed_at,'confidence',e.confidence::text,'mapped_code',entry.category_code,'mapping_revision',mapping.revision,'mapping_release_id',mapping.id)
  ORDER BY e.binding_id,e.schema_version,e.id),'[]') INTO rows FROM selected e
 LEFT JOIN LATERAL (SELECT * FROM app.category_mapping_releases m WHERE m.tenant_id=e.tenant_id AND m.binding_id=e.binding_id
  AND m.schema_version=e.schema_version ORDER BY revision DESC LIMIT 1) mapping ON true
 LEFT JOIN app.category_mapping_entries entry ON entry.tenant_id=e.tenant_id AND entry.binding_id=e.binding_id
  AND entry.release_id=mapping.id AND entry.source_label=e.category;
 RETURN jsonb_build_object('taxonomy_version',1,'source_revision',t.source_revision,'classification_revision',t.classification_revision,
  'category_revision',COALESCE(decision.revision,0),'legacy_digest',digest,'bank_category',bank_category,
  'legacy',CASE WHEN legacy.id IS NULL THEN NULL ELSE jsonb_build_object('id',legacy.id,'source_revision',legacy.source_revision,
   'provenance',legacy.provenance,'category',legacy.category) END,
  'decision',CASE WHEN decision.id IS NULL THEN NULL ELSE jsonb_build_object('id',decision.id,'source_revision',decision.source_revision,
   'category_code',decision.category_code,'taxonomy_version',decision.taxonomy_version,'legacy_digest',decision.legacy_digest) END,
  'candidates',rows,'candidates_overflow',jsonb_array_length(rows)>20);
END $$;

CREATE FUNCTION app.taxonomy_history(p_target uuid,p_limit integer,p_offset integer) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.transactions;ws uuid;result jsonb;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT source_workspace_id INTO ws FROM app.transactions WHERE tenant_id=app.current_tenant_id() AND id=p_target;
 IF ws IS NULL THEN RAISE EXCEPTION 'Category history denied' USING ERRCODE='42501'; END IF;
 t=app.finance_lock_transaction(ws,p_target);
 PERFORM app.privacy_require_consent(ws,'financial_data');
 IF p_limit IS NULL OR p_limit<1 OR p_limit>100 OR p_offset IS NULL OR p_offset<0 OR p_offset>10000 THEN
  RAISE EXCEPTION 'Invalid category history bounds' USING ERRCODE='23514'; END IF;
 SELECT COALESCE(jsonb_agg(value ORDER BY revision DESC),'[]') INTO result FROM(
  SELECT d.revision,jsonb_build_object('id',d.id,'revision',d.revision,'source_revision',d.source_revision,
   'taxonomy_version',d.taxonomy_version,'category_code',d.category_code,'actor_id',d.actor_id,'recorded_at',d.recorded_at,
   'needs_review',d.source_revision<>t.source_revision) AS value FROM app.category_decisions d
  WHERE d.tenant_id=t.tenant_id AND d.transaction_id=t.id ORDER BY revision DESC LIMIT p_limit OFFSET p_offset) history;
 RETURN result;
END $$;

ALTER FUNCTION app.reconciliation_apply(uuid,uuid,uuid,integer,text,uuid) RENAME TO reconciliation_apply_pre_taxonomy;
REVOKE ALL ON FUNCTION app.reconciliation_apply_pre_taxonomy(uuid,uuid,uuid,integer,text,uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.reconciliation_apply(p_observation uuid,p_canonical_binding uuid,p_transaction uuid,p_expected integer,p_operation text,p_key uuid)
 RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE result uuid;shadow_id uuid;
BEGIN
 result=app.reconciliation_apply_pre_taxonomy(p_observation,p_canonical_binding,p_transaction,p_expected,p_operation,p_key);
 SELECT transaction_id INTO shadow_id FROM app.reconciliation_observations WHERE tenant_id=app.current_tenant_id() AND id=p_observation;
 IF p_operation IN ('same_transaction','pending_posted') AND shadow_id IS DISTINCT FROM p_transaction
  AND EXISTS(SELECT 1 FROM app.category_decisions WHERE tenant_id=app.current_tenant_id() AND transaction_id=shadow_id) THEN
  RAISE EXCEPTION 'Confirmed shadow category needs explicit resolution' USING ERRCODE='40001'; END IF;
 RETURN result;
END $$;
"""
