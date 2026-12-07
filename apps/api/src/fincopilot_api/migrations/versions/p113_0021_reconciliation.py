"""Observed bank revisions and explicit, scoped canonical identity decisions."""

from alembic import op

revision = "p113_0021"
down_revision = "p112_0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(FUNCTIONS)
    op.execute(PAGES)
    for table in (
        "reconciliation_observations",
        "reconciliation_decisions",
        "reconciliation_account_links",
        "reconciliation_transaction_links",
        "reconciliation_source_choices",
    ):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(f"ALTER TABLE app.{table} ADD FOREIGN KEY(tenant_id) REFERENCES app.tenants(id)")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator "
            "USING(true) WITH CHECK(true)"
        )
    for signature in (
        "reconciliation_candidates(uuid,integer,integer)",
        "reconciliation_link_accounts(uuid,uuid,uuid,uuid,uuid)",
        "reconciliation_choose_source(uuid,uuid,integer,uuid)",
        "reconciliation_apply(uuid,uuid,uuid,integer,text,uuid)",
        "reconciliation_current(uuid,uuid,text)",
        "reconciliation_excluded(uuid,uuid[],text)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")
    for signature in (
        "sync_commit_pre_reconciliation(uuid,uuid,uuid,uuid,integer,jsonb,bytea,text,text,boolean)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION worker.{signature} FROM PUBLIC,fincopilot_app")
        op.execute(
            "DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN "
            f"REVOKE ALL ON FUNCTION worker.{signature} FROM fincopilot_worker; END IF; END $$;"
        )
    op.execute(
        "DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN "
        "GRANT EXECUTE ON FUNCTION worker.sync_commit(uuid,uuid,uuid,uuid,integer,jsonb,bytea,text,text,boolean) "
        "TO fincopilot_worker; END IF; END $$;"
    )


def downgrade() -> None:
    raise RuntimeError("Reconciliation history requires forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.reconciliation_observations (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL,
 workspace_id uuid NOT NULL, binding_id uuid NOT NULL, run_id uuid NOT NULL,
 page_revision integer NOT NULL, position integer NOT NULL CHECK(position BETWEEN 0 AND 99),
 account_id uuid NOT NULL, external_id varchar(128) NOT NULL,
 transaction_id uuid, source_revision integer, canonical_transaction_id uuid, canonical_revision integer, facts jsonb NOT NULL,
 source_schema_version varchar(100) NOT NULL, rule_version varchar(100) NOT NULL,
 source_proof jsonb NOT NULL, observed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(run_id,page_revision,position),
 FOREIGN KEY(run_id,page_revision) REFERENCES app.sync_pages(run_id,revision) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,binding_id,run_id) REFERENCES app.sync_runs(tenant_id,binding_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,account_id) REFERENCES app.accounts(tenant_id,id),
 CHECK(jsonb_typeof(facts)='object' AND octet_length(facts::text)<=4096),
 CHECK((transaction_id IS NULL)=(source_revision IS NULL)),
 CHECK((canonical_transaction_id IS NULL)=(canonical_revision IS NULL))
);
CREATE INDEX reconciliation_binding_observations ON app.reconciliation_observations(tenant_id,binding_id,observed_at,id);
CREATE TABLE app.reconciliation_account_links (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL, workspace_id uuid NOT NULL,
 account_id uuid NOT NULL, canonical_account_id uuid NOT NULL,
 binding_id uuid NOT NULL, canonical_binding_id uuid NOT NULL,
 source_proof jsonb NOT NULL, canonical_proof jsonb NOT NULL,
 actor_id uuid NOT NULL, request_id uuid NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,account_id) REFERENCES app.accounts(tenant_id,id),
 FOREIGN KEY(tenant_id,canonical_account_id) REFERENCES app.accounts(tenant_id,id),
 FOREIGN KEY(tenant_id,binding_id) REFERENCES app.provider_source_bindings(tenant_id,id),
 FOREIGN KEY(tenant_id,canonical_binding_id) REFERENCES app.provider_source_bindings(tenant_id,id),
 UNIQUE(tenant_id,account_id), UNIQUE(tenant_id,request_id), CHECK(account_id<>canonical_account_id)
);
CREATE TABLE app.reconciliation_source_choices (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL, workspace_id uuid NOT NULL,
 account_id uuid NOT NULL, binding_id uuid NOT NULL, revision integer NOT NULL CHECK(revision>0),
 source_proof jsonb NOT NULL, actor_id uuid NOT NULL, request_id uuid NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,account_id) REFERENCES app.accounts(tenant_id,id),
 FOREIGN KEY(tenant_id,binding_id) REFERENCES app.provider_source_bindings(tenant_id,id),
 UNIQUE(tenant_id,account_id,revision), UNIQUE(tenant_id,request_id)
);
CREATE TABLE app.reconciliation_transaction_links (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL, workspace_id uuid NOT NULL,
 transaction_id uuid, canonical_transaction_id uuid NOT NULL,
 binding_id uuid NOT NULL, account_id uuid NOT NULL, external_id varchar(128) NOT NULL, observation_id uuid NOT NULL,
 kind text NOT NULL CHECK(kind IN ('pending_posted','same_transaction')),
 actor_id uuid NOT NULL, recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,transaction_id), UNIQUE(tenant_id,binding_id,account_id,external_id),
 CHECK(transaction_id IS NULL OR transaction_id<>canonical_transaction_id)
);
CREATE TABLE app.reconciliation_decisions (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL, binding_id uuid NOT NULL,
 observation_id uuid NOT NULL REFERENCES app.reconciliation_observations(id) ON DELETE CASCADE,
 canonical_binding_id uuid NOT NULL, transaction_id uuid NOT NULL,
 expected_revision integer NOT NULL, resulting_revision integer NOT NULL,
 operation text NOT NULL CHECK(operation IN ('revise','remove','pending_posted','same_transaction')),
 actor_id uuid NOT NULL, request_id uuid NOT NULL, source_proof jsonb NOT NULL,
 canonical_proof jsonb NOT NULL, recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,request_id), UNIQUE(observation_id)
);

CREATE INDEX reconciliation_observation_transaction ON app.reconciliation_observations(tenant_id,transaction_id);
CREATE INDEX reconciliation_observation_canonical ON app.reconciliation_observations(tenant_id,canonical_transaction_id);
CREATE INDEX reconciliation_link_canonical ON app.reconciliation_transaction_links(tenant_id,canonical_transaction_id);
CREATE INDEX reconciliation_decision_transaction ON app.reconciliation_decisions(tenant_id,transaction_id);
-- Enforce transaction references without one RI trigger per metadata FK on every
-- unrelated bulk demo deletion. Root tenant/id pairing is checked under key locks.
CREATE FUNCTION app.reconciliation_reference_guard() RETURNS trigger LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE ref uuid; data jsonb=to_jsonb(NEW); BEGIN
 FOREACH ref IN ARRAY ARRAY[(data->>'transaction_id')::uuid,(data->>'canonical_transaction_id')::uuid] LOOP
  IF ref IS NULL THEN CONTINUE; END IF;
  PERFORM 1 FROM app.transactions WHERE tenant_id=NEW.tenant_id AND id=ref FOR KEY SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Missing scoped transaction reference' USING ERRCODE='23503'; END IF;
 END LOOP;
 RETURN NEW; END $$;
REVOKE ALL ON FUNCTION app.reconciliation_reference_guard() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER reconciliation_observation_reference BEFORE INSERT ON app.reconciliation_observations
 FOR EACH ROW EXECUTE FUNCTION app.reconciliation_reference_guard();
CREATE TRIGGER reconciliation_link_reference BEFORE INSERT ON app.reconciliation_transaction_links
 FOR EACH ROW EXECUTE FUNCTION app.reconciliation_reference_guard();
CREATE TRIGGER reconciliation_decision_reference BEFORE INSERT ON app.reconciliation_decisions
 FOR EACH ROW EXECUTE FUNCTION app.reconciliation_reference_guard();
CREATE FUNCTION app.reconciliation_delete_guard() RETURNS trigger LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM removed_reconciliation_transactions) THEN RETURN NULL; END IF;
 IF EXISTS(WITH removed AS MATERIALIZED (SELECT tenant_id,id FROM removed_reconciliation_transactions)
  SELECT 1 FROM app.reconciliation_observations o JOIN removed d ON d.tenant_id=o.tenant_id
   AND (d.id=o.transaction_id OR d.id=o.canonical_transaction_id)
  UNION ALL SELECT 1 FROM app.reconciliation_transaction_links l JOIN removed d ON d.tenant_id=l.tenant_id
   AND (d.id=l.transaction_id OR d.id=l.canonical_transaction_id)
  UNION ALL SELECT 1 FROM app.reconciliation_decisions r JOIN removed d ON d.tenant_id=r.tenant_id AND d.id=r.transaction_id) THEN
  RAISE EXCEPTION 'Referenced transaction cannot be removed' USING ERRCODE='23503'; END IF;
 RETURN NULL; END $$;
REVOKE ALL ON FUNCTION app.reconciliation_delete_guard() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER reconciliation_preserve_referenced_transactions AFTER DELETE ON app.transactions
 REFERENCING OLD TABLE AS removed_reconciliation_transactions
 FOR EACH STATEMENT EXECUTE FUNCTION app.reconciliation_delete_guard();
CREATE FUNCTION app.reconciliation_id_guard() RETURNS trigger LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 IF NEW.id IS DISTINCT FROM OLD.id AND (EXISTS(SELECT 1 FROM app.reconciliation_observations
  WHERE tenant_id=OLD.tenant_id AND (transaction_id=OLD.id OR canonical_transaction_id=OLD.id))
  OR EXISTS(SELECT 1 FROM app.reconciliation_transaction_links WHERE tenant_id=OLD.tenant_id
   AND (transaction_id=OLD.id OR canonical_transaction_id=OLD.id))
  OR EXISTS(SELECT 1 FROM app.reconciliation_decisions WHERE tenant_id=OLD.tenant_id AND transaction_id=OLD.id)) THEN
  RAISE EXCEPTION 'Referenced transaction identity cannot change' USING ERRCODE='23503'; END IF;
 RETURN NEW; END $$;
REVOKE ALL ON FUNCTION app.reconciliation_id_guard() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER reconciliation_preserve_transaction_id BEFORE UPDATE OF id ON app.transactions
 FOR EACH ROW EXECUTE FUNCTION app.reconciliation_id_guard();
CREATE FUNCTION app.reconciliation_immutable() RETURNS trigger LANGUAGE plpgsql
 SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
 RAISE EXCEPTION 'Immutable reconciliation evidence' USING ERRCODE='23514'; END $$;
REVOKE ALL ON FUNCTION app.reconciliation_immutable() FROM PUBLIC,fincopilot_app;
CREATE TRIGGER reconciliation_observation_immutable BEFORE UPDATE ON app.reconciliation_observations
 FOR EACH ROW EXECUTE FUNCTION app.reconciliation_immutable();
CREATE TRIGGER reconciliation_decision_immutable BEFORE UPDATE ON app.reconciliation_decisions
 FOR EACH ROW EXECUTE FUNCTION app.reconciliation_immutable();
CREATE TRIGGER reconciliation_account_immutable BEFORE UPDATE ON app.reconciliation_account_links
 FOR EACH ROW EXECUTE FUNCTION app.reconciliation_immutable();
CREATE TRIGGER reconciliation_transaction_immutable BEFORE UPDATE ON app.reconciliation_transaction_links
 FOR EACH ROW EXECUTE FUNCTION app.reconciliation_immutable();
CREATE TRIGGER reconciliation_choice_immutable BEFORE UPDATE ON app.reconciliation_source_choices
 FOR EACH ROW EXECUTE FUNCTION app.reconciliation_immutable();
"""

FUNCTIONS = r"""
CREATE FUNCTION app.reconciliation_excluded(p_tenant uuid,p_workspaces uuid[],p_kind text) RETURNS SETOF uuid
 LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM * FROM app.verify_tenant(p_tenant);
 IF p_tenant IS DISTINCT FROM app.current_tenant_id() OR p_workspaces IS NULL OR
  cardinality(p_workspaces)>10000 OR p_kind IS NULL OR p_kind NOT IN ('account','transaction') THEN
  RAISE EXCEPTION 'Identity projection denied' USING ERRCODE='42501'; END IF;
 IF p_kind='transaction' THEN
  RETURN QUERY WITH allowed AS MATERIALIZED (SELECT w.id FROM app.workspaces w
   WHERE w.tenant_id=p_tenant AND w.id=ANY(p_workspaces) AND w.owner_user_id=app.tenant_actor_id()
   AND app.privacy_has_consent(w.id,'financial_data'))
  SELECT l.transaction_id FROM app.reconciliation_transaction_links l JOIN allowed w ON w.id=l.workspace_id
   WHERE l.tenant_id=p_tenant AND l.transaction_id IS NOT NULL;
 ELSE
  RETURN QUERY WITH allowed AS MATERIALIZED (SELECT w.id FROM app.workspaces w
   WHERE w.tenant_id=p_tenant AND w.id=ANY(p_workspaces) AND w.owner_user_id=app.tenant_actor_id()
   AND app.privacy_has_consent(w.id,'financial_data'))
  SELECT l.account_id FROM app.reconciliation_account_links l JOIN allowed w ON w.id=l.workspace_id
   WHERE l.tenant_id=p_tenant;
 END IF;
END $$;

CREATE FUNCTION app.reconciliation_current(p_tenant uuid,p_id uuid,p_kind text) RETURNS boolean
 LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 SELECT p_tenant=app.current_tenant_id() AND app.tenant_is_member(p_tenant) AND
 CASE WHEN p_kind='transaction' THEN EXISTS(SELECT 1 FROM app.transactions t JOIN app.workspaces w
  ON w.id=t.source_workspace_id AND w.tenant_id=t.tenant_id WHERE t.tenant_id=p_tenant AND t.id=p_id
  AND w.owner_user_id=app.tenant_actor_id()) AND NOT EXISTS(SELECT 1 FROM app.reconciliation_transaction_links
  WHERE tenant_id=p_tenant AND transaction_id=p_id)
 WHEN p_kind='account' THEN EXISTS(SELECT 1 FROM app.accounts a JOIN app.workspaces w
  ON w.id=a.source_workspace_id AND w.tenant_id=a.tenant_id WHERE a.tenant_id=p_tenant AND a.id=p_id
  AND w.owner_user_id=app.tenant_actor_id()) AND NOT EXISTS(SELECT 1 FROM app.reconciliation_account_links
  WHERE tenant_id=p_tenant AND account_id=p_id) ELSE false END $$;

CREATE FUNCTION app.reconciliation_candidates(p_binding uuid,p_limit integer,p_offset integer) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM app.sync_source_lock(app.current_tenant_id(),p_binding);
 IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 100 OR p_offset IS NULL OR p_offset NOT BETWEEN 0 AND 10000 THEN
  RAISE EXCEPTION 'Invalid reconciliation page' USING ERRCODE='23514'; END IF;
 RETURN COALESCE((SELECT jsonb_agg(to_jsonb(s)) FROM (SELECT o.id,o.transaction_id,o.source_revision,
  o.account_id,o.facts,o.observed_at,EXISTS(SELECT 1 FROM app.reconciliation_decisions d WHERE d.observation_id=o.id) AS resolved
  FROM app.reconciliation_observations o WHERE o.tenant_id=app.current_tenant_id() AND o.binding_id=p_binding
  ORDER BY o.observed_at,o.id LIMIT p_limit OFFSET p_offset) s),'[]'); END $$;

CREATE FUNCTION app.reconciliation_link_accounts(p_binding uuid,p_account uuid,p_canonical_binding uuid,
 p_canonical uuid,p_key uuid) RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb; canonical_proof jsonb; a app.accounts; c app.accounts; old app.reconciliation_account_links; result uuid;
BEGIN
 -- Shared ordering with page/source locks; no identity link confers source authority.
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 proof=app.sync_source_lock(app.current_tenant_id(),p_binding);
 canonical_proof=app.sync_source_lock(app.current_tenant_id(),p_canonical_binding);
 IF p_key IS NULL OR p_account IS NULL OR p_account=p_canonical THEN RAISE EXCEPTION 'Identity denied' USING ERRCODE='23514'; END IF;
 SELECT * INTO old FROM app.reconciliation_account_links WHERE tenant_id=app.current_tenant_id()
  AND (request_id=p_key OR account_id=p_account);
 IF FOUND THEN
  IF ROW(old.binding_id,old.account_id,old.canonical_binding_id,old.canonical_account_id,old.request_id)
   IS DISTINCT FROM ROW(p_binding,p_account,p_canonical_binding,p_canonical,p_key) THEN
   RAISE EXCEPTION 'Identity conflict' USING ERRCODE='40001'; END IF; RETURN old.id;
 END IF;
 SELECT a0.* INTO a FROM app.accounts a0 JOIN app.account_external_refs f
  ON f.tenant_id=a0.tenant_id AND f.account_id=a0.id WHERE a0.tenant_id=app.current_tenant_id() AND a0.id=p_account AND f.binding_id=p_binding;
 SELECT a0.* INTO c FROM app.accounts a0 JOIN app.account_external_refs f
  ON f.tenant_id=a0.tenant_id AND f.account_id=a0.id WHERE a0.tenant_id=app.current_tenant_id() AND a0.id=p_canonical AND f.binding_id=p_canonical_binding;
 IF a.id IS NULL OR c.id IS NULL OR a.source_workspace_id<>c.source_workspace_id OR
  a.currency IS NULL OR a.currency_exponent IS NULL OR c.currency IS NULL OR c.currency_exponent IS NULL OR
  ROW(a.currency,a.currency_exponent) IS DISTINCT FROM ROW(c.currency,c.currency_exponent) OR
  EXISTS(SELECT 1 FROM app.reconciliation_account_links WHERE tenant_id=app.current_tenant_id()
   AND (account_id=p_canonical OR canonical_account_id=p_account)) THEN
  RAISE EXCEPTION 'Identity denied' USING ERRCODE='42501'; END IF;
 INSERT INTO app.reconciliation_account_links(tenant_id,workspace_id,account_id,canonical_account_id,
  binding_id,canonical_binding_id,source_proof,canonical_proof,actor_id,request_id)
 VALUES(app.current_tenant_id(),a.source_workspace_id,p_account,p_canonical,p_binding,p_canonical_binding,
  proof,canonical_proof,app.tenant_actor_id(),p_key) RETURNING id INTO result; RETURN result;
END $$;

CREATE FUNCTION app.reconciliation_choose_source(p_binding uuid,p_account uuid,p_expected integer,p_key uuid)
 RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb; old app.reconciliation_source_choices; result uuid; current_revision integer; link app.reconciliation_account_links;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 proof=app.sync_source_lock(app.current_tenant_id(),p_binding);
 SELECT * INTO old FROM app.reconciliation_source_choices WHERE tenant_id=app.current_tenant_id() AND request_id=p_key;
 IF FOUND THEN
  IF ROW(old.binding_id,old.account_id,old.revision) IS DISTINCT FROM ROW(p_binding,p_account,p_expected+1) THEN
   RAISE EXCEPTION 'Source choice conflict' USING ERRCODE='40001'; END IF; RETURN old.id; END IF;
 IF p_key IS NULL OR p_expected IS NULL OR p_expected<0 OR p_expected>=2147483647 OR
  NOT app.reconciliation_current(app.current_tenant_id(),p_account,'account') THEN
  RAISE EXCEPTION 'Source choice denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO link FROM app.reconciliation_account_links WHERE tenant_id=app.current_tenant_id()
  AND canonical_account_id=p_account AND binding_id=p_binding;
 IF FOUND THEN
  IF proof IS DISTINCT FROM link.source_proof OR app.sync_source_lock(app.current_tenant_id(),link.canonical_binding_id)
   IS DISTINCT FROM link.canonical_proof THEN RAISE EXCEPTION 'Stale source identity' USING ERRCODE='42501'; END IF;
 ELSIF NOT EXISTS(SELECT 1 FROM app.account_external_refs WHERE tenant_id=app.current_tenant_id()
   AND binding_id=p_binding AND account_id=p_account) THEN RAISE EXCEPTION 'Source choice denied' USING ERRCODE='42501'; END IF;
 SELECT COALESCE(max(revision),0) INTO current_revision FROM app.reconciliation_source_choices
  WHERE tenant_id=app.current_tenant_id() AND account_id=p_account;
 IF current_revision<>p_expected THEN RAISE EXCEPTION 'Source choice conflict' USING ERRCODE='40001'; END IF;
 INSERT INTO app.reconciliation_source_choices(tenant_id,workspace_id,account_id,binding_id,revision,source_proof,actor_id,request_id)
 SELECT app.current_tenant_id(),source_workspace_id,p_account,p_binding,p_expected+1,proof,app.tenant_actor_id(),p_key
 FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=p_account RETURNING id INTO result; RETURN result;
END $$;

CREATE FUNCTION app.reconciliation_apply(p_observation uuid,p_canonical_binding uuid,p_transaction uuid,
 p_expected integer,p_operation text,p_key uuid) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE o app.reconciliation_observations; t app.transactions; shadow app.transactions;
 old app.reconciliation_decisions; v app.transaction_versions; proof jsonb; canonical_proof jsonb;
 mapped uuid; result uuid; target uuid; chosen uuid; resulting integer; link app.reconciliation_account_links;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 SELECT * INTO o FROM app.reconciliation_observations WHERE tenant_id=app.current_tenant_id() AND id=p_observation;
 IF NOT FOUND THEN RAISE EXCEPTION 'Reconciliation denied' USING ERRCODE='42501'; END IF;
 proof=app.sync_source_lock(o.tenant_id,o.binding_id);
 canonical_proof=app.sync_source_lock(o.tenant_id,p_canonical_binding);
 IF proof IS DISTINCT FROM o.source_proof THEN RAISE EXCEPTION 'Stale observation authority' USING ERRCODE='42501'; END IF;
 SELECT * INTO old FROM app.reconciliation_decisions WHERE tenant_id=o.tenant_id AND request_id=p_key;
 IF FOUND THEN
  IF ROW(old.observation_id,old.canonical_binding_id,old.transaction_id,old.expected_revision,old.operation)
   IS DISTINCT FROM ROW(p_observation,p_canonical_binding,p_transaction,p_expected,p_operation) THEN
   RAISE EXCEPTION 'Reconciliation conflict' USING ERRCODE='40001'; END IF; RETURN old.id; END IF;
 IF p_key IS NULL OR p_operation IS NULL OR p_operation NOT IN ('revise','remove','pending_posted','same_transaction')
  OR p_expected IS NULL OR p_expected<1 OR EXISTS(SELECT 1 FROM app.reconciliation_decisions WHERE observation_id=o.id) THEN
  RAISE EXCEPTION 'Reconciliation conflict' USING ERRCODE='40001'; END IF;
 SELECT * INTO t FROM app.transactions WHERE tenant_id=o.tenant_id AND id=p_transaction FOR UPDATE;
 IF NOT FOUND OR t.source_workspace_id<>o.workspace_id OR NOT EXISTS(SELECT 1 FROM app.account_external_refs
  WHERE tenant_id=o.tenant_id AND binding_id=p_canonical_binding AND account_id=t.account_id) OR
  NOT app.reconciliation_current(o.tenant_id,t.id,'transaction') THEN
  RAISE EXCEPTION 'Reconciliation denied' USING ERRCODE='42501'; END IF;
 IF t.source_revision<>p_expected THEN RAISE EXCEPTION 'Source revision conflict' USING ERRCODE='40001'; END IF;
 SELECT * INTO v FROM app.transaction_versions WHERE tenant_id=o.tenant_id AND transaction_id=t.id AND revision=t.source_revision;
 IF t.account_id<>o.account_id THEN
  SELECT * INTO link FROM app.reconciliation_account_links WHERE tenant_id=o.tenant_id AND account_id=o.account_id
   AND canonical_account_id=t.account_id AND binding_id=o.binding_id AND canonical_binding_id=p_canonical_binding;
  IF NOT FOUND OR link.source_proof IS DISTINCT FROM proof OR link.canonical_proof IS DISTINCT FROM canonical_proof THEN
   RAISE EXCEPTION 'Unproved account identity' USING ERRCODE='42501'; END IF;
 END IF;
 SELECT binding_id INTO chosen FROM app.reconciliation_source_choices WHERE tenant_id=o.tenant_id
  AND account_id=t.account_id ORDER BY revision DESC LIMIT 1;
 IF chosen IS NOT NULL AND chosen<>o.binding_id THEN RAISE EXCEPTION 'Source is not selected' USING ERRCODE='42501'; END IF;
 SELECT canonical_transaction_id INTO mapped FROM app.reconciliation_transaction_links WHERE tenant_id=o.tenant_id
  AND binding_id=o.binding_id AND account_id=o.account_id AND external_id=o.external_id;
 target=COALESCE(mapped,o.transaction_id);
 IF p_operation IN ('revise','remove') AND target IS DISTINCT FROM t.id THEN
  RAISE EXCEPTION 'Unproved transaction identity' USING ERRCODE='42501'; END IF;
 IF o.transaction_id<>t.id AND v.recorded_at>o.observed_at THEN
  RAISE EXCEPTION 'Observation predates canonical revision' USING ERRCODE='40001'; END IF;
 IF o.canonical_transaction_id=t.id AND o.canonical_revision IS DISTINCT FROM p_expected THEN
  RAISE EXCEPTION 'Stale canonical observation' USING ERRCODE='40001'; END IF;
 IF target=t.id THEN
  IF o.transaction_id=t.id AND o.source_revision<>p_expected THEN RAISE EXCEPTION 'Stale bank observation' USING ERRCODE='40001'; END IF;
 ELSE
  IF v.recorded_at>o.observed_at OR p_operation NOT IN ('pending_posted','same_transaction') THEN
   RAISE EXCEPTION 'Stale identity observation' USING ERRCODE='40001'; END IF;
 END IF;
 IF o.transaction_id IS NOT NULL AND o.transaction_id<>t.id THEN
  SELECT * INTO shadow FROM app.transactions WHERE tenant_id=o.tenant_id AND id=o.transaction_id FOR UPDATE;
  IF shadow.source_revision<>o.source_revision OR shadow.effective_classification_id IS NOT NULL OR shadow.active_allocation_set_id IS NOT NULL
   OR EXISTS(SELECT 1 FROM app.reconciliation_transaction_links WHERE tenant_id=o.tenant_id
    AND canonical_transaction_id=shadow.id) OR (mapped IS NOT NULL AND mapped<>t.id) THEN
   RAISE EXCEPTION 'Identity needs separate review' USING ERRCODE='40001'; END IF;
 END IF;
 IF p_operation='pending_posted' AND (v.status<>'pending' OR o.facts->>'status'<>'posted' OR target=t.id) THEN
  RAISE EXCEPTION 'Not one-to-one pending replacement' USING ERRCODE='23514'; END IF;
 IF p_operation='same_transaction' AND (v.status IS DISTINCT FROM o.facts->>'status' OR
  v.amount_minor IS DISTINCT FROM (o.facts->>'amount_minor')::bigint OR v.transaction_date IS DISTINCT FROM (o.facts->>'transaction_date')::date) THEN
  RAISE EXCEPTION 'Changed duplicates need source review' USING ERRCODE='23514'; END IF;
 IF p_operation='remove' AND (o.facts->>'status'<>'removed' OR NOT EXISTS(SELECT 1 FROM app.provider_source_bindings b
  JOIN app.provider_configurations c ON c.id=b.configuration_id WHERE b.id=o.binding_id AND c.adapter='mock')) THEN
  RAISE EXCEPTION 'No explicit removal evidence' USING ERRCODE='23514'; END IF;
 IF p_operation<>'remove' AND o.facts->>'status'='removed' THEN RAISE EXCEPTION 'Removal requires explicit operation' USING ERRCODE='23514'; END IF;
 IF v.status='removed' AND o.facts->>'status'<>'removed' THEN RAISE EXCEPTION 'Removed source cannot resurrect' USING ERRCODE='23514'; END IF;
 IF p_operation<>'same_transaction' THEN
  PERFORM app.finance_import_pre_lifecycle(o.workspace_id,t.account_id,t.external_id,p_expected,o.facts);
 END IF;
 IF mapped IS NULL AND (shadow.id IS NOT NULL OR target IS DISTINCT FROM t.id) THEN
  INSERT INTO app.reconciliation_transaction_links(tenant_id,workspace_id,transaction_id,canonical_transaction_id,
   binding_id,account_id,external_id,observation_id,kind,actor_id)
  VALUES(o.tenant_id,o.workspace_id,shadow.id,t.id,o.binding_id,o.account_id,o.external_id,o.id,p_operation,app.tenant_actor_id());
 END IF;
 SELECT source_revision INTO resulting FROM app.transactions WHERE tenant_id=o.tenant_id AND id=t.id;
 INSERT INTO app.reconciliation_decisions(tenant_id,binding_id,observation_id,canonical_binding_id,transaction_id,
  expected_revision,resulting_revision,operation,actor_id,request_id,source_proof,canonical_proof)
 VALUES(o.tenant_id,o.binding_id,o.id,p_canonical_binding,t.id,p_expected,resulting,p_operation,app.tenant_actor_id(),p_key,proof,canonical_proof)
 RETURNING id INTO result;
 INSERT INTO app.event_outbox(tenant_id,binding_id,run_id,event_type,idempotency_key)
 VALUES(o.tenant_id,o.binding_id,o.run_id,'source.reconciled.v1',result);
 RETURN result;
END $$;
ALTER FUNCTION app.finance_lock_transaction(uuid,uuid) RENAME TO finance_lock_transaction_pre_reconciliation;
REVOKE ALL ON FUNCTION app.finance_lock_transaction_pre_reconciliation(uuid,uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.finance_lock_transaction(p_workspace uuid,p_transaction uuid) RETURNS app.transactions
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.transactions; BEGIN
 t=app.finance_lock_transaction_pre_reconciliation(p_workspace,p_transaction);
 IF EXISTS(SELECT 1 FROM app.reconciliation_transaction_links WHERE tenant_id=t.tenant_id AND transaction_id=t.id) THEN
  RAISE EXCEPTION 'Historical identity alias is read only' USING ERRCODE='40001'; END IF;
 RETURN t; END $$;
REVOKE ALL ON FUNCTION app.finance_lock_transaction(uuid,uuid) FROM PUBLIC,fincopilot_app;
"""

PAGES = r"""
ALTER FUNCTION worker.sync_commit(uuid,uuid,uuid,uuid,integer,jsonb,bytea,text,text,boolean)
 RENAME TO sync_commit_pre_reconciliation;
CREATE FUNCTION worker.sync_commit(p_principal uuid,p_tenant uuid,p_run uuid,p_lease uuid,p_revision integer,
 p_page jsonb,p_cursor bytea,p_request_digest text,p_next_digest text,p_exhausted boolean) RETURNS text
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE w app.sync_work; item jsonb; filtered jsonb='[]'; extra jsonb='[]'; result text;
 account uuid; tx uuid; rev integer; canonical_tx uuid; canonical_rev integer;
 chosen uuid; canonical_account uuid; observations jsonb='[]';
BEGIN
 w=worker.sync_access(p_principal,p_tenant,p_run);
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 -- Original writer still verifies lease/source/positions/bounds and commits the checkpoint.
 IF jsonb_typeof(p_page->'accepted') IS DISTINCT FROM 'array' OR jsonb_typeof(p_page->'issues') IS DISTINCT FROM 'array'
  OR octet_length(p_page::text)>524288 OR jsonb_array_length(p_page->'accepted')+jsonb_array_length(p_page->'issues')>100
  THEN RAISE EXCEPTION 'Invalid bank observations' USING ERRCODE='23514'; END IF;
 FOR item IN SELECT value FROM jsonb_array_elements(p_page->'accepted') LOOP
  SELECT f.account_id INTO account FROM app.account_external_refs f WHERE f.tenant_id=p_tenant
   AND f.binding_id=w.binding_id AND f.external_id=item->>'account';
  IF NOT FOUND THEN RAISE EXCEPTION 'Unmapped bank observation' USING ERRCODE='42501'; END IF;
  SELECT f.transaction_id,t.source_revision INTO tx,rev FROM app.transaction_external_refs f JOIN app.transactions t
   ON t.tenant_id=f.tenant_id AND t.id=f.transaction_id WHERE f.tenant_id=p_tenant AND f.binding_id=w.binding_id
   AND f.account_id=account AND f.external_id=item->>'external_id';
  IF NOT FOUND THEN
   SELECT id,source_revision INTO tx,rev FROM app.transactions WHERE tenant_id=p_tenant AND account_id=account
    AND external_id=item->>'external_id';
  END IF;
  SELECT t.id,t.source_revision INTO canonical_tx,canonical_rev FROM app.reconciliation_transaction_links l
   JOIN app.transactions t ON t.tenant_id=l.tenant_id AND t.id=l.canonical_transaction_id
   WHERE l.tenant_id=p_tenant AND l.binding_id=w.binding_id AND l.account_id=account AND l.external_id=item->>'external_id';
  IF NOT FOUND THEN canonical_tx=tx;canonical_rev=rev; END IF;
  observations=observations||jsonb_build_array(jsonb_build_object('item',item,'account',account,'transaction',tx,'revision',rev,
   'canonical',canonical_tx,'canonical_revision',canonical_rev));
  SELECT canonical_account_id INTO canonical_account FROM app.reconciliation_account_links WHERE tenant_id=p_tenant AND account_id=account;
  SELECT binding_id INTO chosen FROM app.reconciliation_source_choices WHERE tenant_id=p_tenant
   AND account_id=COALESCE(canonical_account,account) ORDER BY revision DESC LIMIT 1;
  IF item->'facts'->>'status'='removed' OR (chosen IS NOT NULL AND chosen<>w.binding_id)
   OR EXISTS(SELECT 1 FROM app.reconciliation_transaction_links WHERE tenant_id=p_tenant
    AND binding_id=w.binding_id AND account_id=account AND external_id=item->>'external_id') THEN
   extra=extra||jsonb_build_array(jsonb_build_object('position',item->'position','reason','source_revision_requires_reconciliation'));
  ELSE filtered=filtered||jsonb_build_array(item); END IF;
 END LOOP;
 result=worker.sync_commit_pre_reconciliation(p_principal,p_tenant,p_run,p_lease,p_revision,
  jsonb_build_object('accepted',filtered,'issues',(p_page->'issues')||extra),p_cursor,p_request_digest,p_next_digest,p_exhausted);
 FOR item IN SELECT value FROM jsonb_array_elements(observations) LOOP
  tx=(item->>'transaction')::uuid; rev=(item->>'revision')::integer;
  IF tx IS NULL THEN
   SELECT f.transaction_id,t.source_revision INTO tx,rev FROM app.transaction_external_refs f JOIN app.transactions t
    ON t.tenant_id=f.tenant_id AND t.id=f.transaction_id WHERE f.tenant_id=p_tenant AND f.binding_id=w.binding_id
    AND f.account_id=(item->>'account')::uuid AND f.external_id=item->'item'->>'external_id';
  END IF;
  INSERT INTO app.reconciliation_observations(tenant_id,workspace_id,binding_id,run_id,page_revision,position,
   account_id,external_id,transaction_id,source_revision,canonical_transaction_id,canonical_revision,
   facts,source_schema_version,rule_version,source_proof)
  SELECT p_tenant,b.workspace_id,w.binding_id,w.run_id,p_revision+1,(item->'item'->>'position')::integer,
   (item->>'account')::uuid,item->'item'->>'external_id',tx,rev,
   COALESCE((item->>'canonical')::uuid,tx),COALESCE((item->>'canonical_revision')::integer,rev),item->'item'->'facts',
   item->'item'->>'schema',item->'item'->>'rule',w.source_proof
   FROM app.provider_source_bindings b WHERE b.id=w.binding_id;
 END LOOP;
 RETURN result;
END $$;
REVOKE ALL ON FUNCTION worker.sync_commit(uuid,uuid,uuid,uuid,integer,jsonb,bytea,text,text,boolean) FROM PUBLIC,fincopilot_app;
"""
