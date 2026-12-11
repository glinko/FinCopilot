"""Closed job-bound canonical readers and protected automatic derivations."""

import re

from alembic import op

revision = "p221_0049"
down_revision = "p221_0048"
branch_labels = None
depends_on = None

FUNCTION_PATTERN = re.compile(
    r"CREATE (?:OR REPLACE )?FUNCTION app\.([a-z_]+)\(([^)]*)\)(.*?)\$\$(.*?)\$\$;",
    re.DOTALL,
)
SCOPED_BOOLEAN_HELPERS = frozenset(
    {"tenant_is_member", "privacy_has_consent", "reconciliation_current"}
)


def _arguments(arguments: str) -> tuple[tuple[str, str], ...]:
    return tuple(
        (part.strip().split()[0], part.strip().split()[1])
        for part in arguments.split(",")
        if part.strip()
    )


def _adapt(definition: re.Match[str]) -> str:
    name, arguments, header, body = definition.groups()
    pairs = _arguments(arguments)
    values = ",".join(f"'{key}',{key}" for key, _ in pairs)
    captured = name in {
        "reconciliation_excluded",
        "insight_scope",
        "insight_scope_pre_liquidity",
        "insight_put",
        "insight_finish",
        "recurring_put",
    }
    guard = (
        "\n IF session_user='fincopilot_analytics' THEN "
        + ("_job_scope=" if captured else "PERFORM ")
        + f"worker.analytics_job_guard('function.{name}',jsonb_build_object({values})); END IF;\n"
    )
    for old, new in (
        ("app.current_tenant_id(", "app.analytics_tenant_id("),
        ("app.tenant_actor_id(", "app.analytics_subject_id("),
        ("app.verify_tenant(", "app.analytics_verify_tenant("),
        ("app.tenant_is_member(", "app.analytics_tenant_is_member("),
        ("app.privacy_has_consent(", "app.analytics_privacy_has_consent("),
        ("app.reconciliation_current(", "app.analytics_reconciliation_current("),
    ):
        body = body.replace(old, new)
    if captured:
        if re.search(r"\bDECLARE\b", body):
            body = re.sub(r"\bDECLARE\b", "DECLARE _job_scope jsonb;", body, count=1)
        else:
            body = re.sub(r"\bBEGIN\b", "DECLARE _job_scope jsonb; BEGIN", body, count=1)
    if name == "reconciliation_excluded":
        body = body.replace(
            "WHERE l.tenant_id=p_tenant AND l.transaction_id IS NOT NULL;",
            "WHERE l.tenant_id=p_tenant AND l.transaction_id IS NOT NULL AND "
            "(session_user<>'fincopilot_analytics' OR EXISTS(SELECT 1 FROM app.transactions bounded "
            "WHERE bounded.tenant_id=p_tenant AND bounded.id=l.transaction_id "
            "AND (_job_scope->'account_ids') ? bounded.account_id::text));",
        ).replace(
            "WHERE l.tenant_id=p_tenant;",
            "WHERE l.tenant_id=p_tenant AND(session_user<>'fincopilot_analytics' OR "
            "(_job_scope->'account_ids') ? l.account_id::text);",
        )
    if name in {"insight_scope", "insight_scope_pre_liquidity"}:
        body = body.replace(
            "AND p.account_ids<@p_accounts",
            "AND p.account_ids<@p_accounts AND(session_user<>'fincopilot_analytics' OR "
            "(_job_scope->'policy_bounds'->'plan_ids') ? p.id::text)",
        )
    if name == "insight_finish":
        body = body.replace(
            "AND state='active' AND NOT key=ANY(p_keys)",
            "AND(session_user<>'fincopilot_analytics' OR (period_start=p_start "
            "AND period_end_exclusive=p_end AND " + _plan_row("insights") + ")) "
            "AND state='active' AND NOT key=ANY(p_keys)",
        )
    if name == "insight_put":
        # Supporting plans may participate in the canonical evidence proof,
        # while publication is limited to the one explicitly evaluated plan.
        # Fence new keys too, before even hydrating their financial evidence.
        guard += (
            "\n IF session_user='fincopilot_analytics' THEN "
            "IF p_content->>'rule_id'='potential_cash_shortfall' AND "
            "(_job_scope->>'evaluated_plan_id' IS NULL OR "
            "p_content#>>'{facts,plan_id}' IS DISTINCT FROM _job_scope->>'evaluated_plan_id') "
            "THEN RAISE EXCEPTION 'Automatic evaluated plan denied' USING ERRCODE='42501'; "
            "ELSIF p_content->>'rule_id'='upcoming_confirmed_commitment' AND NOT EXISTS("
            "SELECT 1 FROM app.planning_occurrences bounded "
            "WHERE bounded.tenant_id=app.analytics_tenant_id() "
            "AND bounded.id::text=p_content#>>'{facts,occurrence_id}' "
            "AND _job_scope->>'evaluated_plan_id' IS NOT NULL "
            "AND bounded.plan_id::text=_job_scope->>'evaluated_plan_id') "
            "THEN RAISE EXCEPTION 'Automatic evaluated plan denied' USING ERRCODE='42501'; "
            "END IF; END IF;\n"
        )
        marker = "SELECT * INTO r FROM app.insights WHERE tenant_id=app.analytics_tenant_id() AND key=p_content->>'key' FOR UPDATE;"
        permitted = (
            "existing.scope_key=p_scope AND existing.workspace_ids=p_ids AND existing.account_ids=p_accounts "
            "AND existing.period_start=p_start AND existing.period_end_exclusive=p_end AND "
            + _plan_row("existing")
        )
        preflight = (
            "IF session_user='fincopilot_analytics' AND EXISTS(SELECT 1 FROM app.insights existing "
            "WHERE existing.tenant_id=app.analytics_tenant_id() AND existing.key=p_content->>'key' "
            "AND NOT("
            + permitted
            + ")) THEN RAISE EXCEPTION 'Automatic insight scope denied' USING ERRCODE='42501';END IF;\n "
        )
        if marker not in body:
            raise RuntimeError("Insight writer scope boundary changed")
        body = body.replace(
            marker,
            preflight
            + marker.replace(
                " FOR UPDATE;",
                " AND(session_user<>'fincopilot_analytics' OR (period_start=p_start AND period_end_exclusive=p_end AND "
                + _plan_row("insights")
                + ")) FOR UPDATE;",
            ),
        )
    if name == "recurring_put":
        marker = "SELECT * INTO r FROM app.recurring_series WHERE tenant_id=app.analytics_tenant_id() AND recurring_series.key=p_candidate->>'key' FOR UPDATE;"
        preflight = (
            "IF session_user='fincopilot_analytics' AND EXISTS(SELECT 1 FROM app.recurring_series existing "
            "WHERE existing.tenant_id=app.analytics_tenant_id() AND existing.key=p_candidate->>'key' "
            "AND(existing.account_id<>p_account OR NOT existing.workspace_id=ANY(p_ids))) "
            "THEN RAISE EXCEPTION 'Automatic recurring scope denied' USING ERRCODE='42501';END IF;\n "
        )
        if marker not in body:
            raise RuntimeError("Recurring writer scope boundary changed")
        body = body.replace(
            marker,
            preflight
            + marker.replace(
                " FOR UPDATE;",
                " AND(session_user<>'fincopilot_analytics' OR(account_id=p_account AND workspace_id=ANY(p_ids))) FOR UPDATE;",
            ),
        )
    if re.search(r"\bLANGUAGE\s+sql\b", header, re.IGNORECASE):
        # The guarded service branch locks current roots. Do not advertise the
        # old unguarded boolean helper as a stable expression for that branch.
        header = re.sub(
            r"\bLANGUAGE\s+sql\s+STABLE\b", "LANGUAGE plpgsql VOLATILE", header, flags=re.IGNORECASE
        )
        if name not in SCOPED_BOOLEAN_HELPERS:
            raise RuntimeError("Unexpected stable canonical SQL helper")
        actual_args = ",".join(key for key, _ in pairs)
        human = f"\n IF session_user<>'fincopilot_analytics' THEN RETURN app.{name}({actual_args}); END IF;\n"
        body = "\nBEGIN" + human + guard + " RETURN (" + body.strip().rstrip(";") + ");\nEND "
    else:
        body, count = re.subn(r"\bBEGIN\b", lambda match: match[0] + guard, body, count=1)
        if count != 1:
            raise RuntimeError("Canonical reader lacks fixed entry point")
    deployed_name = "analytics_" + name if name in SCOPED_BOOLEAN_HELPERS else name
    return f"CREATE OR REPLACE FUNCTION app.{deployed_name}({arguments}){header}$$" + body + "$$;"


def _plan_row(alias: str) -> str:
    evaluated = "(_job_scope->>'evaluated_plan_id')"
    return (
        f"({alias}.rule_id NOT IN('potential_cash_shortfall','upcoming_confirmed_commitment') OR "
        f"({alias}.rule_id='potential_cash_shortfall' AND {evaluated} IS NOT NULL AND {evaluated}=({alias}.content#>>'{{facts,plan_id}}')) OR "
        f"({alias}.rule_id='upcoming_confirmed_commitment' AND EXISTS(SELECT 1 FROM app.planning_occurrences bounded "
        f"WHERE bounded.tenant_id=app.analytics_tenant_id() AND bounded.id::text={alias}.content#>>'{{facts,occurrence_id}}' "
        f"AND {evaluated} IS NOT NULL AND {evaluated}=bounded.plan_id::text)))"
    )


# Exact pre-job fixed readers; installed bodies below change only verified
# subject getters and add independently guarded service argument boundaries.
BASE_FUNCTIONS_SQL = r"""
CREATE OR REPLACE FUNCTION app.analytics_owner_authority(p_ids uuid[]) RETURNS text
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE tenant uuid=app.current_tenant_id();actor uuid=app.tenant_actor_id();
 scope jsonb;proof jsonb='[]';selected uuid;owner app.memberships;workspace app.workspaces;consent app.consents;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||tenant::text,0));
 SELECT to_jsonb(v) INTO scope FROM app.verify_tenant(tenant) v;
 IF p_ids IS NULL OR cardinality(p_ids) NOT BETWEEN 1 AND 100 OR array_ndims(p_ids)<>1
  OR EXISTS(SELECT 1 FROM unnest(p_ids) x(id) WHERE id IS NULL) THEN
  RAISE EXCEPTION 'Invalid analytics selection' USING ERRCODE='23514';END IF;
 FOR selected IN SELECT DISTINCT id FROM unnest(p_ids) x(id) ORDER BY id LOOP
  -- These explicit locks cover the same Owner and current consent predicates
  -- as the old nested helpers. The tenant roots are already verified and held.
  SELECT * INTO workspace FROM app.workspaces WHERE tenant_id=tenant AND id=selected AND owner_user_id=actor FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics access denied' USING ERRCODE='42501';END IF;
  SELECT * INTO owner FROM app.memberships WHERE tenant_id=tenant AND workspace_id=selected AND user_id=actor AND role='Owner' FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics access denied' USING ERRCODE='42501';END IF;
  SELECT * INTO consent FROM app.consents WHERE tenant_id=tenant AND workspace_id=selected AND grantor_user_id=actor
   AND purpose='financial_data' AND policy_version='phase0-synthetic-v1' AND revoked_at IS NULL FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics access denied' USING ERRCODE='42501';END IF;
  proof=proof||jsonb_build_array(jsonb_build_array(selected,workspace.version,workspace.event_generation,
   owner.id,owner.disclosure_version,consent.id,consent.revision));
 END LOOP;
 RETURN encode(sha256(convert_to(jsonb_build_array(actor,scope,proof)::text,'UTF8')),'hex');
END $$;

CREATE OR REPLACE FUNCTION app.finance_require_owner(p_workspace uuid) RETURNS void
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    BEGIN
      PERFORM * FROM app.verify_tenant(app.current_tenant_id());
      PERFORM 1 FROM app.workspaces w JOIN app.memberships m
        ON (m.tenant_id,m.workspace_id)=(w.tenant_id,w.id)
        WHERE w.tenant_id=app.current_tenant_id() AND w.id=p_workspace
        AND w.owner_user_id=app.tenant_actor_id() AND m.user_id=app.tenant_actor_id()
        AND m.role='Owner' FOR SHARE OF w,m;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
    END $$;

CREATE FUNCTION app.privacy_require_consent(p_workspace uuid,p_purpose text) RETURNS void
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
      PERFORM * FROM app.verify_tenant(app.current_tenant_id());
      PERFORM 1 FROM app.consents c WHERE c.tenant_id=app.current_tenant_id()
        AND c.workspace_id=p_workspace AND c.grantor_user_id=app.tenant_actor_id()
        AND c.purpose=p_purpose AND c.policy_version='phase0-synthetic-v1' AND c.revoked_at IS NULL
        FOR SHARE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Processing consent denied' USING ERRCODE='42501'; END IF;
    END $$;

CREATE FUNCTION app.privacy_has_consent(p_workspace uuid,p_purpose text) RETURNS boolean
      LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
      SELECT EXISTS(SELECT 1 FROM app.consents c WHERE c.tenant_id=app.current_tenant_id()
        AND app.tenant_is_member(c.tenant_id)
        AND c.workspace_id=p_workspace AND c.grantor_user_id=app.tenant_actor_id()
        AND c.purpose=p_purpose AND c.policy_version='phase0-synthetic-v1' AND c.revoked_at IS NULL)
    $$;

CREATE FUNCTION app.tenant_is_member(p_tenant uuid) RETURNS boolean LANGUAGE sql STABLE
      SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
      SELECT EXISTS(SELECT 1 FROM app.tenants t JOIN app.tenant_memberships m ON m.tenant_id=t.id
        WHERE t.id=p_tenant AND t.status='active' AND m.user_id=app.tenant_actor_id() AND m.status='active')
    $$;

CREATE FUNCTION app.quality_lock(p_accounts uuid[]) RETURNS void LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.accounts;c app.connections;found_count integer=0;
BEGIN
 IF p_accounts IS NULL OR cardinality(p_accounts) NOT BETWEEN 1 AND 25
  OR array_ndims(p_accounts)<>1 OR array_position(p_accounts,NULL) IS NOT NULL
  OR (SELECT count(DISTINCT x) FROM unnest(p_accounts) x)<>cardinality(p_accounts) THEN
  RAISE EXCEPTION 'Quality scope unavailable' USING ERRCODE='42501'; END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 FOR a IN SELECT * FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=ANY(p_accounts) ORDER BY id LOOP
  PERFORM app.finance_require_owner(a.source_workspace_id);
  PERFORM app.privacy_require_consent(a.source_workspace_id,'financial_data');
  SELECT * INTO c FROM app.connections WHERE tenant_id=a.tenant_id AND id=a.connection_id
   AND workspace_id=a.source_workspace_id FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Quality scope unavailable' USING ERRCODE='42501'; END IF;
  PERFORM 1 FROM app.provider_namespaces WHERE tenant_id=a.tenant_id AND id=c.provider_namespace_id
   AND provider=c.provider AND status='active' FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Quality scope unavailable' USING ERRCODE='42501'; END IF;
  PERFORM 1 FROM app.accounts WHERE tenant_id=a.tenant_id AND id=a.id AND source_workspace_id=a.source_workspace_id FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Quality scope unavailable' USING ERRCODE='42501'; END IF;
  found_count=found_count+1;
 END LOOP;
 IF found_count<>cardinality(p_accounts) THEN RAISE EXCEPTION 'Quality scope unavailable' USING ERRCODE='42501'; END IF;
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

CREATE FUNCTION app.finance_lock_transaction(p_workspace uuid,p_transaction uuid) RETURNS app.transactions
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.transactions; BEGIN
 t=app.finance_lock_transaction_pre_reconciliation(p_workspace,p_transaction);
 IF EXISTS(SELECT 1 FROM app.reconciliation_transaction_links WHERE tenant_id=t.tenant_id AND transaction_id=t.id) THEN
  RAISE EXCEPTION 'Historical identity alias is read only' USING ERRCODE='40001'; END IF;
 RETURN t; END $$;

CREATE OR REPLACE FUNCTION app.finance_lock_transaction_pre_reconciliation(p_workspace uuid,p_id uuid) RETURNS app.transactions
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE t app.transactions;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
      PERFORM app.privacy_require_consent(p_workspace,'financial_data');
      SELECT * INTO t FROM app.transactions WHERE tenant_id=app.current_tenant_id() AND id=p_id AND source_workspace_id=p_workspace FOR UPDATE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
      RETURN t;
    END $$;

CREATE FUNCTION app.attribution_lock(p_target uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE ws uuid; BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT source_workspace_id INTO ws FROM app.transactions WHERE tenant_id=app.current_tenant_id() AND id=p_target;
 IF ws IS NULL THEN RAISE EXCEPTION 'Attribution access denied' USING ERRCODE='42501'; END IF;
 PERFORM app.finance_lock_transaction(ws,p_target);
END $$;

CREATE FUNCTION app.attribution_raw(p_target uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.transactions;v app.transaction_versions;a app.accounts;c app.classifications;d app.purpose_reviews;r app.purpose_reviews;digest text;result jsonb;
BEGIN
 SELECT * INTO t FROM app.transactions WHERE tenant_id=app.current_tenant_id() AND id=p_target;
 IF NOT FOUND THEN RETURN NULL; END IF;
 SELECT * INTO v FROM app.transaction_versions WHERE tenant_id=t.tenant_id AND transaction_id=t.id AND revision=t.source_revision;
 SELECT * INTO a FROM app.accounts WHERE tenant_id=t.tenant_id AND id=t.account_id;
 SELECT * INTO c FROM app.classifications WHERE tenant_id=t.tenant_id AND id=t.effective_classification_id;
 SELECT * INTO d FROM app.purpose_reviews WHERE tenant_id=t.tenant_id AND transaction_id=t.id AND state='confirmed' ORDER BY revision DESC LIMIT 1;
 SELECT * INTO r FROM app.purpose_reviews WHERE tenant_id=t.tenant_id AND transaction_id=t.id ORDER BY revision DESC LIMIT 1;
 digest=encode(sha256(convert_to(CASE WHEN c.provenance IN ('user_confirmed','accountant_reviewed') THEN jsonb_build_array(c.id,c.provenance,c.purpose)::text ELSE 'null' END,'UTF8')),'hex');
 result=jsonb_build_object('id',t.id,'workspace_id',t.source_workspace_id,'account_id',t.account_id,
  'source_revision',t.source_revision,'classification_revision',t.classification_revision,'allocation_revision',t.allocation_revision,
  'allocation_state',t.allocation_state,'allocation_set_id',t.active_allocation_set_id,'usage',a.usage,'account_type',a.account_type,
  'amount_minor',v.amount_minor::text,'currency',v.currency,'currency_exponent',v.currency_exponent,'status',v.status,
  'date',v.transaction_date,'merchant',v.merchant_name,'legacy_digest',digest,'review_revision',COALESCE(r.revision,0),
  'legacy',CASE WHEN c.id IS NULL THEN NULL ELSE jsonb_build_object('id',c.id,'purpose',c.purpose,'economic_type',c.economic_type,'provenance',c.provenance,'source_revision',c.source_revision) END,
  'decision',CASE WHEN d.id IS NULL THEN NULL ELSE jsonb_build_object('id',d.id,'purpose',d.purpose,'state',d.state,'source_revision',d.source_revision,'allocation_revision',d.allocation_revision,'legacy_digest',d.legacy_digest) END,
  'review',CASE WHEN r.id IS NULL THEN NULL ELSE jsonb_build_object('id',r.id,'state',r.state,'source_revision',r.source_revision,'allocation_revision',r.allocation_revision,'legacy_digest',r.legacy_digest) END);
 RETURN result||jsonb_build_object('input_token',encode(sha256(convert_to(jsonb_build_array(t.id,t.source_revision,t.allocation_revision,t.classification_revision,r.revision)::text,'UTF8')),'hex'));
END $$;

CREATE FUNCTION app.attribution_snapshot(p_target uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN PERFORM app.attribution_lock(p_target);RETURN app.attribution_raw(p_target);END $$;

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

CREATE FUNCTION app.enrichment_history(p_target uuid,p_limit integer,p_offset integer) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.transactions; result jsonb; source_binding uuid;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM pg_advisory_xact_lock(hashtextextended('enrichment-route:'||app.current_tenant_id()::text,0));
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT * INTO t FROM app.transactions WHERE tenant_id=app.current_tenant_id() AND id=p_target;
 IF NOT FOUND OR p_limit IS NULL OR p_limit<1 OR p_limit>100 OR p_offset IS NULL OR p_offset<0 OR p_offset>10000
  OR NOT app.reconciliation_current(t.tenant_id,t.id,'transaction') THEN
  RAISE EXCEPTION 'Enrichment history denied' USING ERRCODE='42501'; END IF;
 PERFORM app.finance_require_owner(t.source_workspace_id);PERFORM app.privacy_require_consent(t.source_workspace_id,'financial_data');
 -- Canonical ownership never grants authority over another provider source.
 FOR source_binding IN SELECT DISTINCT e.binding_id FROM app.transaction_enrichments e
  WHERE e.tenant_id=t.tenant_id AND e.workspace_id=t.source_workspace_id
   AND COALESCE(e.canonical_transaction_id,e.transaction_id)=p_target ORDER BY e.binding_id LOOP
  PERFORM app.sync_source_lock(t.tenant_id,source_binding);
 END LOOP;
 SELECT COALESCE(jsonb_agg(value ORDER BY recorded_at DESC,id),'[]') INTO result FROM (
  SELECT e.id,e.recorded_at,jsonb_build_object('id',e.id,'transaction_id',p_target,'source_transaction_id',e.transaction_id,
   'source_revision',e.source_revision,'canonical_revision',COALESCE(e.canonical_revision,e.source_revision),
   'route_revision',e.route_revision,'result_revision',e.result_revision,'binding_id',e.binding_id,'provider',e.integration_ref,
   'schema_version',e.schema_version,'model_version',e.model_version,'status',e.status,'category',e.category,
   'merchant_name',e.merchant_name,'confidence',e.confidence,'recurring',e.recurring,'tags',e.tags,
   'observed_at',e.observed_at,'retrieved_at',e.retrieved_at,'recorded_at',e.recorded_at,'reason',e.failure_code,
   'matches_current_revision',COALESCE(e.canonical_revision,e.source_revision)=t.source_revision,
   'selected_route',e.route_revision=(SELECT max(revision) FROM app.provider_route_revisions WHERE tenant_id=e.tenant_id AND account_id=e.account_id),
   'source_alignment','unknown','completeness_scope','selected_fields') AS value
  FROM app.transaction_enrichments e WHERE e.tenant_id=t.tenant_id AND e.workspace_id=t.source_workspace_id
   AND COALESCE(e.canonical_transaction_id,e.transaction_id)=p_target ORDER BY e.recorded_at DESC,e.id LIMIT p_limit OFFSET p_offset
 ) rows;
 RETURN result;
END $$;

CREATE FUNCTION app.enrichment_prepare(p_binding uuid,p_target uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE proof jsonb; canonical_proof jsonb; b app.provider_source_bindings; cfg app.provider_configurations;
 p app.provider_profiles; f app.transaction_external_refs; t app.transactions; source app.transactions;
 v app.transaction_versions; sv app.transaction_versions; route app.provider_route_revisions;
 link app.reconciliation_transaction_links; account_link app.reconciliation_account_links; bank jsonb; result jsonb;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM pg_advisory_xact_lock(hashtextextended('enrichment-route:'||app.current_tenant_id()::text,0));
 proof=app.sync_source_lock(app.current_tenant_id(),p_binding);
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=app.current_tenant_id() AND id=p_binding;
 SELECT * INTO t FROM app.transactions WHERE tenant_id=b.tenant_id AND id=p_target AND source_workspace_id=b.workspace_id FOR SHARE;
 IF NOT FOUND OR NOT app.reconciliation_current(b.tenant_id,t.id,'transaction') THEN
  RAISE EXCEPTION 'Enrichment target denied' USING ERRCODE='42501'; END IF;
 IF (SELECT count(*) FROM app.reconciliation_transaction_links WHERE tenant_id=b.tenant_id AND binding_id=b.id AND canonical_transaction_id=t.id)>1 THEN
  RAISE EXCEPTION 'Ambiguous enrichment identity' USING ERRCODE='42501'; END IF;
 SELECT * INTO link FROM app.reconciliation_transaction_links WHERE tenant_id=b.tenant_id AND binding_id=b.id AND canonical_transaction_id=t.id;
 IF (SELECT count(*) FROM app.transaction_external_refs refs WHERE refs.tenant_id=b.tenant_id AND refs.binding_id=b.id
  AND (refs.transaction_id=t.id OR refs.transaction_id=link.transaction_id))<>1 THEN
  RAISE EXCEPTION 'Ambiguous enrichment source' USING ERRCODE='42501'; END IF;
 SELECT * INTO f FROM app.transaction_external_refs refs WHERE refs.tenant_id=b.tenant_id AND refs.binding_id=b.id
  AND (refs.transaction_id=t.id OR refs.transaction_id=link.transaction_id);
 SELECT * INTO source FROM app.transactions WHERE tenant_id=b.tenant_id AND id=f.transaction_id AND source_workspace_id=b.workspace_id FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Enrichment source denied' USING ERRCODE='42501'; END IF;
 canonical_proof=proof;
 IF source.id<>t.id THEN
  SELECT * INTO account_link FROM app.reconciliation_account_links WHERE tenant_id=b.tenant_id AND binding_id=b.id
   AND account_id=source.account_id AND canonical_account_id=t.account_id;
  IF NOT FOUND THEN RAISE EXCEPTION 'Enrichment identity denied' USING ERRCODE='42501'; END IF;
  canonical_proof=app.sync_source_lock(b.tenant_id,account_link.canonical_binding_id);
  IF account_link.source_proof IS DISTINCT FROM proof OR account_link.canonical_proof IS DISTINCT FROM canonical_proof THEN
   RAISE EXCEPTION 'Stale enrichment identity proof' USING ERRCODE='42501'; END IF;
 END IF;
 SELECT * INTO v FROM app.transaction_versions WHERE tenant_id=b.tenant_id AND transaction_id=t.id AND revision=t.source_revision;
 SELECT * INTO sv FROM app.transaction_versions WHERE tenant_id=b.tenant_id AND transaction_id=source.id AND revision=source.source_revision;
 IF v.revision IS NULL OR sv.revision IS NULL OR ROW(v.amount_minor,v.currency,v.currency_exponent,v.transaction_date,v.status)
  IS DISTINCT FROM ROW(sv.amount_minor,sv.currency,sv.currency_exponent,sv.transaction_date,sv.status) THEN
  RAISE EXCEPTION 'Enrichment bank versions differ' USING ERRCODE='40001'; END IF;
 SELECT * INTO route FROM app.provider_route_revisions WHERE tenant_id=b.tenant_id AND account_id=f.account_id ORDER BY revision DESC LIMIT 1;
 IF route.id IS NULL OR route.enrichment_mode<>'embedded' OR route.enrichment_binding_id IS DISTINCT FROM b.id
  OR route.enrichment_configuration_id IS DISTINCT FROM b.configuration_id THEN
  RAISE EXCEPTION 'Enrichment route disabled' USING ERRCODE='42501'; END IF;
 SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=b.tenant_id AND id=b.configuration_id;
 SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=b.tenant_id AND id=b.profile_id;
 bank=jsonb_build_object('amount_minor',v.amount_minor::text,'currency',v.currency,'currency_exponent',v.currency_exponent,
  'transaction_date',v.transaction_date,'status',v.status);
 result=jsonb_build_object('tenant',b.tenant_id,'binding',b.id,'adapter',cfg.adapter,'environment',cfg.environment,
  'configuration_ref',cfg.configuration_ref,'profile_id',p.external_id,'external_id',f.external_id,
  'external_account_id',(SELECT external_id FROM app.account_external_refs WHERE tenant_id=b.tenant_id AND binding_id=b.id AND account_id=f.account_id),
  'transaction',source.id,'canonical',t.id,'source_revision',source.source_revision,'canonical_revision',t.source_revision,
  'route_revision',route.revision,'facts',bank,
  'inventory',(SELECT jsonb_agg(jsonb_build_object('connection',z.external_connection_id,'account',refs.external_id) ORDER BY z.id,refs.account_id)
   FROM app.provider_source_bindings z JOIN app.account_external_refs refs ON refs.tenant_id=z.tenant_id AND refs.binding_id=z.id
   WHERE z.tenant_id=b.tenant_id AND z.profile_id=b.profile_id),
  'proof',jsonb_build_object('source',proof,'canonical_source',canonical_proof,'route',route.id,'mapping',link.id,
   'source_transaction',source.id,'canonical_transaction',t.id,'source_revision',source.source_revision,'canonical_revision',t.source_revision,
   'bank',encode(sha256(convert_to(bank::text,'UTF8')),'hex')));
 RETURN result;
END $$;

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

CREATE FUNCTION app.lifecycle_require_acquisition(p_id uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.connections;BEGIN
 c=app.lifecycle_source(p_id);
 IF c.provider='manual' THEN PERFORM app.finance_require_owner(c.workspace_id);PERFORM app.privacy_require_consent(c.workspace_id,'financial_data');RETURN;END IF;
 PERFORM app.lifecycle_require_acquisition_pre_manual(p_id);
END $$;

CREATE FUNCTION app.lifecycle_require_acquisition_pre_manual(p_id uuid) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.connections; l app.connection_lifecycle;
BEGIN
 c=app.lifecycle_source(p_id);
 PERFORM pg_advisory_xact_lock(hashtextextended('connection-lifecycle:'||c.id::text,0));
 SELECT * INTO l FROM app.connection_lifecycle WHERE connection_id=c.id FOR SHARE;
 -- Preserve the existing explicitly authorized legacy Mock port until observed.
 IF NOT FOUND AND c.provider='mock' THEN RETURN; END IF;
 IF l.connection_id IS NULL OR l.control<>'enabled' OR l.pending_attempt IS NOT NULL
   OR l.source_authorization IN ('expired','revoked') OR l.connectivity NOT IN ('initializing','syncing','active') THEN
   RAISE EXCEPTION 'Acquisition paused' USING ERRCODE='42501'; END IF;
END $$;

CREATE FUNCTION app.lifecycle_source(p_id uuid,p_consent boolean DEFAULT true) RETURNS app.connections
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.connections;
BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT * INTO c FROM app.connections WHERE tenant_id=app.current_tenant_id() AND id=p_id;
 IF NOT FOUND THEN RAISE EXCEPTION 'Source denied' USING ERRCODE='42501'; END IF;
 PERFORM app.finance_require_owner(c.workspace_id);
 IF p_consent THEN PERFORM app.privacy_require_consent(c.workspace_id,'financial_data'); END IF;
 -- Do not hold a namespace row lock across a gateway network call: an
 -- in-flight namespace revocation must be visible to the post-call check.
 -- Original protected financial writers still lock/recheck at persistence.
 PERFORM 1 FROM app.provider_namespaces WHERE tenant_id=c.tenant_id
   AND id=c.provider_namespace_id AND status='active';
 IF NOT FOUND THEN RAISE EXCEPTION 'Source denied' USING ERRCODE='42501'; END IF;
 RETURN c;
END $$;

CREATE FUNCTION app.analytics_history_evidence(p_account uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE tenant uuid=app.current_tenant_id();a app.accounts;binding uuid;h app.analytics_history_heads;proof jsonb;
 state text='unknown';reason text='no_acquisition';revision text;BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||tenant::text,0));
 SELECT * INTO a FROM app.accounts WHERE tenant_id=tenant AND id=p_account;
 IF NOT FOUND THEN RAISE EXCEPTION 'History access denied' USING ERRCODE='42501';END IF;
 PERFORM app.analytics_owner_authority(ARRAY[a.source_workspace_id]);
 IF EXISTS(SELECT 1 FROM app.reconciliation_excluded(tenant,ARRAY[a.source_workspace_id],'account') excluded WHERE excluded=p_account) THEN
  RAISE EXCEPTION 'History account is not canonical' USING ERRCODE='42501';END IF;
 SELECT choice.binding_id INTO binding FROM app.reconciliation_source_choices choice WHERE choice.tenant_id=tenant AND choice.account_id=p_account ORDER BY choice.revision DESC LIMIT 1;
 IF NOT FOUND THEN
  SELECT route.transactions_binding_id INTO binding FROM app.provider_route_revisions route WHERE route.tenant_id=tenant AND route.account_id=p_account ORDER BY route.revision DESC LIMIT 1;
 END IF;
 IF binding IS NULL THEN
  SELECT CASE WHEN count(*)=1 THEN min(binding_id::text)::uuid ELSE NULL END INTO binding FROM app.account_external_refs WHERE tenant_id=tenant AND account_id=p_account;
 END IF;
 IF binding IS NOT NULL THEN
  BEGIN proof=app.sync_source_lock(tenant,binding);EXCEPTION WHEN insufficient_privilege THEN proof=NULL;END;
  SELECT * INTO h FROM app.analytics_history_heads WHERE tenant_id=tenant AND binding_id=binding FOR SHARE;
  IF FOUND THEN
   reason='source_changed';
   IF proof IS NOT NULL AND proof=h.source_proof AND p_account=ANY(h.account_ids) THEN
    state=h.state;reason=h.reason;
    IF NOT h.consistent THEN state='unknown';END IF;
    IF state='complete' AND NOT EXISTS(SELECT 1 FROM app.sync_runs WHERE tenant_id=tenant AND id=h.run_id AND status='complete') THEN
     state='unknown';reason='new_acquisition';END IF;
   END IF;
  END IF;
 END IF;
 revision=encode(sha256(convert_to(jsonb_build_array(p_account,binding,h.generation,h.run_id,h.source_proof,proof,state,reason)::text,'UTF8')),'hex');
 RETURN jsonb_build_object('state',state,'reason',reason,'generation',COALESCE(h.generation,0),'revision',revision,
  'origin',CASE WHEN state IN ('partial','complete') THEN h.attestation->'origin' ELSE NULL END,
  'start',CASE WHEN state IN ('partial','complete') THEN h.attestation->'start' ELSE NULL END,
  'end_exclusive',CASE WHEN state IN ('partial','complete') THEN h.attestation->'end_exclusive' ELSE NULL END,
  'observed_at',CASE WHEN state IN ('partial','complete') THEN h.attestation->'observed_at' ELSE NULL END);
END $$;

CREATE FUNCTION app.transfer_guard(p_ids uuid[],p_accounts uuid[],p_start date,p_end date,p_currency text)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_tenant uuid=app.current_tenant_id();v_count integer;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||v_tenant::text,0));
 PERFORM app.analytics_owner_authority(p_ids);
 IF p_accounts IS NULL OR cardinality(p_accounts) NOT BETWEEN 1 AND 100 OR array_ndims(p_accounts) IS DISTINCT FROM 1
  OR array_position(p_accounts,NULL) IS NOT NULL OR (SELECT count(DISTINCT x) FROM unnest(p_accounts) x)<>cardinality(p_accounts)
  OR p_start IS NULL OR p_end IS NULL OR p_end-p_start NOT BETWEEN 1 AND 3660 OR (p_currency IS NOT NULL AND p_currency NOT IN('USD','EUR'))
 THEN RAISE EXCEPTION 'Invalid matching selection' USING ERRCODE='23514';END IF;
 SELECT count(*) INTO v_count FROM app.accounts a WHERE a.tenant_id=v_tenant AND a.id=ANY(p_accounts)
  AND a.source_workspace_id=ANY(p_ids) AND app.reconciliation_current(v_tenant,a.id,'account');
 IF v_count<>cardinality(p_accounts) THEN RAISE EXCEPTION 'Matching access denied' USING ERRCODE='42501';END IF;
END $$;

CREATE OR REPLACE FUNCTION app.contribution_source(p_ids uuid[],p_accounts uuid[],p_id uuid,p_currency text)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_value jsonb;v_workspace uuid;v_account uuid;
BEGIN
 -- Preserve the original invalid-source validation order without hydrating an
 -- unselected financial record, including under an invalid current tenant.
 IF p_id IS NULL THEN
  PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
  PERFORM * FROM app.verify_tenant(app.current_tenant_id());
  RAISE EXCEPTION 'Invalid relationship selection' USING ERRCODE='23514';
 END IF;
 -- Public parents retain transfer_guard. This private helper independently
 -- locks their complete current Owner/consent roots before source hydration.
 PERFORM app.analytics_owner_authority(p_ids);
 SELECT t.source_workspace_id,t.account_id INTO v_workspace,v_account FROM app.transactions t
  WHERE t.tenant_id=app.current_tenant_id() AND t.id=p_id
   AND t.source_workspace_id=ANY(p_ids) AND t.account_id=ANY(p_accounts) FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Contribution access denied' USING ERRCODE='42501';END IF;
 -- Keep the actual financial/source locking path, including current Owner,
 -- policy consent and canonical-alias refusal. No new raw-read authority.
 v_value=app.attribution_snapshot(p_id);
 IF v_value IS NULL OR(v_value->>'id')::uuid IS DISTINCT FROM p_id
  OR(v_value->>'workspace_id')::uuid IS DISTINCT FROM v_workspace
  OR(v_value->>'account_id')::uuid IS DISTINCT FROM v_account
  OR NOT((v_value->>'account_id')::uuid=ANY(p_accounts))
  OR(p_currency IS NOT NULL AND v_value->>'currency'<>p_currency)
 THEN RAISE EXCEPTION 'Contribution access denied' USING ERRCODE='42501';END IF;
 IF EXISTS(SELECT 1 FROM app.reconciliation_transaction_links
  WHERE tenant_id=app.current_tenant_id() AND transaction_id=p_id)
 THEN RAISE EXCEPTION 'Contribution source changed' USING ERRCODE='40001';END IF;
 RETURN v_value;
END $$;

CREATE FUNCTION app.contribution_inputs(p_ids uuid[],p_accounts uuid[],p_transactions uuid[],p_start date,p_end date,p_currency text)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_id uuid;v_value jsonb;v_r app.economic_relationships;v_a jsonb;v_b jsonb;v_links jsonb;v_items jsonb='[]';v_count integer;
BEGIN
 PERFORM app.transfer_guard(p_ids,p_accounts,p_start,p_end,p_currency);
 IF p_transactions IS NULL OR cardinality(p_transactions) NOT BETWEEN 1 AND 100 OR array_ndims(p_transactions) IS DISTINCT FROM 1
  OR array_position(p_transactions,NULL) IS NOT NULL OR(SELECT count(DISTINCT x) FROM unnest(p_transactions) x)<>cardinality(p_transactions)
 THEN RAISE EXCEPTION 'Invalid contribution selection' USING ERRCODE='23514';END IF;
 FOREACH v_id IN ARRAY p_transactions LOOP
  v_value=app.contribution_source(p_ids,p_accounts,v_id,p_currency);
  IF(v_value->>'date')::date<p_start OR(v_value->>'date')::date>=p_end
  THEN RAISE EXCEPTION 'Contribution access denied' USING ERRCODE='42501';END IF;
  v_links='[]';v_count=0;
  FOR v_r IN
   SELECT r.* FROM app.economic_relationships r
   JOIN app.transactions a ON a.tenant_id=r.tenant_id AND a.id=r.source_id
   JOIN app.transaction_versions av ON av.tenant_id=a.tenant_id AND av.transaction_id=a.id AND av.revision=a.source_revision
   LEFT JOIN app.transactions b ON b.tenant_id=r.tenant_id AND b.id=r.target_id
   LEFT JOIN app.transaction_versions bv ON bv.tenant_id=b.tenant_id AND bv.transaction_id=b.id AND bv.revision=b.source_revision
   WHERE r.tenant_id=app.current_tenant_id() AND(r.source_id=v_id OR r.target_id=v_id)
    AND a.source_workspace_id=ANY(p_ids) AND a.account_id=ANY(p_accounts)
    AND av.currency=v_value->>'currency' AND av.currency_exponent=(v_value->>'currency_exponent')::integer
    AND app.reconciliation_current(r.tenant_id,a.id,'transaction')
    AND(r.target_id IS NULL OR(b.source_workspace_id=ANY(p_ids) AND b.account_id=ANY(p_accounts)
     AND bv.currency=av.currency AND bv.currency_exponent=av.currency_exponent AND app.reconciliation_current(r.tenant_id,b.id,'transaction')))
    AND(r.kind='refund' OR(r.source_id=ANY(p_transactions) AND(r.target_id IS NULL OR r.target_id=ANY(p_transactions))))
   ORDER BY r.id LIMIT 101
  LOOP
   v_count=v_count+1;
   IF v_count>100 THEN RAISE EXCEPTION 'Contribution proof bound exceeded' USING ERRCODE='23514';END IF;
   v_a=app.contribution_source(p_ids,p_accounts,v_r.source_id,p_currency);v_b=NULL;
   IF v_r.target_id IS NOT NULL THEN v_b=app.contribution_source(p_ids,p_accounts,v_r.target_id,p_currency);END IF;
   v_links=v_links||jsonb_build_array(jsonb_build_object('link',app.economic_value(p_ids,v_r.id),'source',v_a,'target',v_b));
  END LOOP;
  v_items=v_items||jsonb_build_array(jsonb_build_object('posting',v_value,'relationships',v_links));
 END LOOP;
 RETURN v_items;
END $$;

CREATE FUNCTION app.contribution_batch_inputs(p_ids uuid[],p_accounts uuid[],p_selected uuid[],p_output uuid[],p_start date,p_end date,p_currency text)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_id uuid;v_value jsonb;v_r app.economic_relationships;v_a jsonb;v_b jsonb;v_links jsonb;v_items jsonb='[]';v_count integer;
BEGIN
 PERFORM app.transfer_guard(p_ids,p_accounts,p_start,p_end,p_currency);
 IF p_selected IS NULL OR cardinality(p_selected) NOT BETWEEN 1 AND 100 OR array_ndims(p_selected) IS DISTINCT FROM 1
  OR array_position(p_selected,NULL) IS NOT NULL OR(SELECT count(DISTINCT x) FROM unnest(p_selected) x)<>cardinality(p_selected)
  OR p_output IS NULL OR cardinality(p_output) NOT BETWEEN 1 AND 25 OR array_ndims(p_output) IS DISTINCT FROM 1
  OR array_position(p_output,NULL) IS NOT NULL OR(SELECT count(DISTINCT x) FROM unnest(p_output) x)<>cardinality(p_output)
  OR EXISTS(SELECT 1 FROM unnest(p_output) x(id) WHERE NOT id=ANY(p_selected))
 THEN RAISE EXCEPTION 'Invalid contribution batch selection' USING ERRCODE='23514';END IF;
 -- Current Owner and consent roots are already locked by transfer_guard. Lock
 -- the complete source window in a stable order; no intermediate commit occurs.
 PERFORM t.id FROM app.transactions t WHERE t.tenant_id=app.current_tenant_id() AND t.id=ANY(p_selected)
  AND t.source_workspace_id=ANY(p_ids) AND t.account_id=ANY(p_accounts)
  ORDER BY t.id FOR UPDATE;
 GET DIAGNOSTICS v_count=ROW_COUNT;
 IF v_count<>cardinality(p_selected) OR EXISTS(SELECT 1 FROM app.transactions t
  WHERE t.tenant_id=app.current_tenant_id() AND t.id=ANY(p_selected)
   AND(NOT t.source_workspace_id=ANY(p_ids) OR NOT t.account_id=ANY(p_accounts)))
 THEN RAISE EXCEPTION 'Contribution access denied' USING ERRCODE='42501';END IF;
 IF EXISTS(SELECT 1 FROM app.reconciliation_transaction_links l
  WHERE l.tenant_id=app.current_tenant_id() AND l.transaction_id=ANY(p_selected))
 THEN RAISE EXCEPTION 'Contribution source changed' USING ERRCODE='40001';END IF;
 -- Equivalent header/period/currency validation for every selected source,
 -- including sources outside this output batch. Avoid rehydrating all100
 -- attribution snapshots on each statement. Output and related proof below
 -- still pass through the original current-source functions unchanged.
 SELECT count(*) INTO v_count FROM app.transactions t JOIN app.transaction_versions v
  ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision
   AND v.source_workspace_id=t.source_workspace_id
  WHERE t.tenant_id=app.current_tenant_id() AND t.id=ANY(p_selected)
   AND v.transaction_date>=p_start AND v.transaction_date<p_end
   AND(p_currency IS NULL OR v.currency=p_currency);
 IF v_count<>cardinality(p_selected) THEN RAISE EXCEPTION 'Contribution access denied' USING ERRCODE='42501';END IF;
 FOREACH v_id IN ARRAY p_output LOOP
  v_value=app.contribution_source(p_ids,p_accounts,v_id,p_currency);
  IF(v_value->>'date')::date<p_start OR(v_value->>'date')::date>=p_end
  THEN RAISE EXCEPTION 'Contribution access denied' USING ERRCODE='42501';END IF;
  v_links='[]';v_count=0;
  FOR v_r IN
   SELECT r.* FROM app.economic_relationships r
   JOIN app.transactions a ON a.tenant_id=r.tenant_id AND a.id=r.source_id
   JOIN app.transaction_versions av ON av.tenant_id=a.tenant_id AND av.transaction_id=a.id AND av.revision=a.source_revision
   LEFT JOIN app.transactions b ON b.tenant_id=r.tenant_id AND b.id=r.target_id
   LEFT JOIN app.transaction_versions bv ON bv.tenant_id=b.tenant_id AND bv.transaction_id=b.id AND bv.revision=b.source_revision
   WHERE r.tenant_id=app.current_tenant_id() AND(r.source_id=v_id OR r.target_id=v_id)
    AND a.source_workspace_id=ANY(p_ids) AND a.account_id=ANY(p_accounts)
    AND av.currency=v_value->>'currency' AND av.currency_exponent=(v_value->>'currency_exponent')::integer
    AND app.reconciliation_current(r.tenant_id,a.id,'transaction')
    AND(r.target_id IS NULL OR(b.source_workspace_id=ANY(p_ids) AND b.account_id=ANY(p_accounts)
     AND bv.currency=av.currency AND bv.currency_exponent=av.currency_exponent AND app.reconciliation_current(r.tenant_id,b.id,'transaction')))
    AND(r.kind='refund' OR(r.source_id=ANY(p_selected) AND(r.target_id IS NULL OR r.target_id=ANY(p_selected))))
   ORDER BY r.id LIMIT 101
  LOOP
   v_count=v_count+1;
   IF v_count>100 THEN RAISE EXCEPTION 'Contribution proof bound exceeded' USING ERRCODE='23514';END IF;
   v_a=app.contribution_source(p_ids,p_accounts,v_r.source_id,p_currency);v_b=NULL;
   IF v_r.target_id IS NOT NULL THEN v_b=app.contribution_source(p_ids,p_accounts,v_r.target_id,p_currency);END IF;
   v_links=v_links||jsonb_build_array(jsonb_build_object('link',app.economic_value(p_ids,v_r.id),'source',v_a,'target',v_b));
  END LOOP;
  v_items=v_items||jsonb_build_array(jsonb_build_object('posting',v_value,'relationships',v_links));
 END LOOP;
 RETURN v_items;
END $$;

CREATE FUNCTION app.economic_snapshot(p_ids uuid[],p_source uuid,p_target uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE tenant uuid=app.current_tenant_id();ws uuid;other uuid;selected uuid;a jsonb;b jsonb;proof text;current_a boolean;current_b boolean;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||tenant::text,0));
 PERFORM * FROM app.verify_tenant(tenant);
 IF p_ids IS NULL OR cardinality(p_ids) NOT BETWEEN 1 AND 100 OR array_ndims(p_ids)<>1 OR p_source IS NULL
  OR EXISTS(SELECT 1 FROM unnest(p_ids) x(id) WHERE id IS NULL) OR p_source=p_target THEN RAISE EXCEPTION 'Invalid relationship selection' USING ERRCODE='23514';END IF;
 FOR selected IN SELECT DISTINCT id FROM unnest(p_ids) x(id) ORDER BY id LOOP PERFORM app.finance_require_owner(selected);END LOOP;
 SELECT source_workspace_id INTO ws FROM app.transactions WHERE tenant_id=tenant AND id=p_source;
 IF NOT FOUND OR NOT ws=ANY(p_ids) THEN RAISE EXCEPTION 'Relationship access denied' USING ERRCODE='42501';END IF;
 IF p_target IS NOT NULL THEN
  SELECT source_workspace_id INTO other FROM app.transactions WHERE tenant_id=tenant AND id=p_target;
  IF NOT FOUND OR NOT other=ANY(p_ids) THEN RAISE EXCEPTION 'Relationship access denied' USING ERRCODE='42501';END IF;
 END IF;
 proof=app.analytics_owner_authority(CASE WHEN other IS NULL OR other=ws THEN ARRAY[ws] ELSE ARRAY[ws,other] END);
 FOR selected IN SELECT id FROM unnest(ARRAY[p_source,p_target]) x(id) WHERE id IS NOT NULL ORDER BY id LOOP PERFORM app.attribution_lock(selected);END LOOP;
 a=app.attribution_raw(p_source);IF p_target IS NOT NULL THEN b=app.attribution_raw(p_target);END IF;
 current_a=NOT EXISTS(SELECT 1 FROM app.reconciliation_transaction_links WHERE tenant_id=tenant AND transaction_id=p_source);
 current_b=p_target IS NULL OR NOT EXISTS(SELECT 1 FROM app.reconciliation_transaction_links WHERE tenant_id=tenant AND transaction_id=p_target);
 RETURN jsonb_build_object('source',a,'target',b,'authority_revision',proof,'source_current',current_a,'target_current',current_b,
  'evidence_revision',encode(sha256(convert_to(jsonb_build_array(a,b,proof,current_a,current_b)::text,'UTF8')),'hex'));
END $$;

CREATE FUNCTION app.economic_value(p_ids uuid[],p_id uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.economic_relationships;s jsonb;state text;BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 SELECT * INTO r FROM app.economic_relationships WHERE tenant_id=app.current_tenant_id() AND id=p_id;
 IF NOT FOUND THEN RAISE EXCEPTION 'Relationship access denied' USING ERRCODE='42501';END IF;
 s=app.economic_snapshot(p_ids,r.source_id,r.target_id);state=r.state;
 IF s->>'evidence_revision' IS DISTINCT FROM r.evidence_revision THEN
  IF r.state IN('confirmed','invalidated') THEN state='invalidated';
  ELSIF r.state<>'rejected' OR r.source_token IS DISTINCT FROM s->'source'->>'input_token' OR r.target_token IS DISTINCT FROM s->'target'->>'input_token' THEN state='needs_review';END IF;
 END IF;
 RETURN jsonb_build_object('id',r.id,'tenant_id',r.tenant_id,'kind',r.kind,'state',state,'revision',r.revision,
  'source_id',r.source_id,'target_id',r.target_id,'workspace_id',r.workspace_id,'target_workspace_id',r.target_workspace_id,
  'source_revision',r.source_revision,'target_revision',r.target_revision,'matched_amount_minor',r.matched_amount_minor::text,
  'currency',r.currency,'currency_exponent',r.currency_exponent,'evidence_revision',r.evidence_revision,
  'current_evidence_revision',s->>'evidence_revision','evidence_codes',r.evidence_codes,'method_version',r.method_version,
  'auto_confirm_eligible',false,'auto_confirm_reason','no_verified_source_link','confirmed_by',r.confirmed_by,
  'confirmed_at',r.confirmed_at,'created_at',r.created_at,'updated_at',r.updated_at);
END $$;

CREATE FUNCTION app.economic_read(p_ids uuid[],p_id uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN RETURN app.economic_value(p_ids,p_id);END $$;

CREATE FUNCTION app.recurring_hint(p_target uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE e app.transaction_enrichments;t app.transactions;scope jsonb;BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 SELECT * INTO t FROM app.transactions WHERE tenant_id=app.current_tenant_id() AND id=p_target;
 IF NOT FOUND THEN RAISE EXCEPTION 'Recurring access denied' USING ERRCODE='42501';END IF;
 PERFORM app.analytics_owner_authority(ARRAY[t.source_workspace_id]);
 IF NOT app.reconciliation_current(t.tenant_id,t.id,'transaction') THEN RAISE EXCEPTION 'Recurring source changed' USING ERRCODE='40001';END IF;
 SELECT * INTO e FROM app.transaction_enrichments WHERE tenant_id=t.tenant_id
  AND coalesce(canonical_transaction_id,transaction_id)=p_target ORDER BY recorded_at DESC,id DESC LIMIT 1;
 IF NOT FOUND OR e.recurring IS DISTINCT FROM true OR e.status NOT IN('complete','partial')
  OR e.canonical_revision IS DISTINCT FROM t.source_revision THEN RETURN NULL;END IF;
 BEGIN scope=app.enrichment_prepare(e.binding_id,p_target);
 EXCEPTION WHEN insufficient_privilege OR serialization_failure THEN RETURN NULL;END;
 IF e.scope_proof IS DISTINCT FROM scope->'proof' OR e.route_revision IS DISTINCT FROM(scope->>'route_revision')::integer
 THEN RETURN NULL;END IF;
 RETURN jsonb_build_object('transaction_id',p_target,'source_revision',t.source_revision,'provider',e.integration_ref,
  'rule_version','p115-recurring-hint-v1','reference_revision',encode(sha256(convert_to(jsonb_build_array(e.id,e.record_digest,e.scope_proof)::text,'UTF8')),'hex'));
END $$;

CREATE FUNCTION app.recurring_snapshot(p_ids uuid[],p_account uuid,p_transactions uuid[]) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE account app.accounts;selected uuid;s jsonb;raw jsonb;taxonomy jsonb='[]';first_date date;last_date date;
 authority text;source text;proof text;inventory jsonb;history jsonb;hints jsonb='[]';
BEGIN
 authority=app.analytics_owner_authority(p_ids);
 PERFORM app.quality_lock(ARRAY[p_account]);
 SELECT * INTO account FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=p_account
  AND source_workspace_id=ANY(p_ids) AND app.reconciliation_current(app.current_tenant_id(),id,'account');
 IF NOT FOUND THEN RAISE EXCEPTION 'Recurring access denied' USING ERRCODE='42501';END IF;
 IF p_transactions IS NULL OR cardinality(p_transactions) NOT BETWEEN 1 AND 100
  OR array_ndims(p_transactions) IS DISTINCT FROM 1 OR array_position(p_transactions,NULL) IS NOT NULL
  OR(SELECT count(DISTINCT x) FROM unnest(p_transactions) x)<>cardinality(p_transactions)
 THEN RAISE EXCEPTION 'Invalid recurring evidence' USING ERRCODE='23514';END IF;
 FOR selected IN SELECT id FROM unnest(p_transactions) x(id) ORDER BY id LOOP
  s=app.economic_snapshot(p_ids,selected,NULL);
  IF (s->'source'->>'account_id')::uuid<>p_account OR s->'source'->>'status'<>'posted'
   OR (s->>'source_current')::boolean IS DISTINCT FROM true
  THEN RAISE EXCEPTION 'Recurring evidence changed' USING ERRCODE='40001';END IF;
  first_date=least(first_date,(s->'source'->>'date')::date);
  last_date=greatest(last_date,(s->'source'->>'date')::date);
  taxonomy=taxonomy||jsonb_build_array(app.taxonomy_snapshot(selected));
  hints=hints||jsonb_build_array(app.recurring_hint(selected));
 END LOOP;
 raw=app.contribution_inputs(p_ids,ARRAY[p_account],
  ARRAY(SELECT id FROM unnest(p_transactions) x(id) ORDER BY id),first_date,last_date+1,account.currency::text);
 source=encode(sha256(convert_to(jsonb_build_array(raw,taxonomy,hints)::text,'UTF8')),'hex');
 SELECT coalesce(jsonb_agg(value ORDER BY id),'[]') INTO inventory FROM(
  SELECT t.id,jsonb_build_array(t.id,t.source_revision,t.classification_revision,t.allocation_revision) AS value
  FROM app.transactions t WHERE t.tenant_id=app.current_tenant_id() AND t.account_id=p_account
   AND app.reconciliation_current(t.tenant_id,t.id,'transaction') ORDER BY t.id LIMIT 101) page;
 history=app.analytics_history_evidence(p_account);
 proof=encode(sha256(convert_to(jsonb_build_array(authority,source,inventory,history)::text,'UTF8')),'hex');
 RETURN jsonb_build_object('source_revision',source,'evidence_revision',proof,'records',raw,
  'workspace_id',account.source_workspace_id,'currency',account.currency,'currency_exponent',account.currency_exponent);
END $$;

CREATE FUNCTION app.recurring_read(p_ids uuid[],p_id uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.recurring_series;s jsonb;effective text;compatible boolean=true;display jsonb;
BEGIN
 PERFORM app.analytics_owner_authority(p_ids);
 SELECT * INTO r FROM app.recurring_series WHERE tenant_id=app.current_tenant_id() AND id=p_id;
 IF NOT FOUND OR NOT r.workspace_id=ANY(p_ids) THEN RAISE EXCEPTION 'Recurring access denied' USING ERRCODE='42501';END IF;
 BEGIN s=app.recurring_snapshot(p_ids,r.account_id,r.transaction_ids);
 EXCEPTION WHEN serialization_failure THEN
  -- Only source incompatibility is qualified. Owner/consent/provider denials
  -- remain errors. No old source fields are returned through this path.
  PERFORM app.quality_lock(ARRAY[r.account_id]);
  PERFORM 1 FROM app.accounts WHERE tenant_id=r.tenant_id AND id=r.account_id AND source_workspace_id=ANY(p_ids)
   AND app.reconciliation_current(r.tenant_id,id,'account');
  IF NOT FOUND THEN RAISE EXCEPTION 'Recurring access denied' USING ERRCODE='42501';END IF;
  compatible=false;
  s=jsonb_build_object('evidence_revision',encode(sha256(convert_to(jsonb_build_array(r.id,r.revision,
   app.analytics_owner_authority(p_ids),'incompatible')::text,'UTF8')),'hex'));
 END;
 effective=r.state;
 IF r.state NOT IN('dismissed','ended','paused') AND(r.review_required OR r.evidence_revision<>s->>'evidence_revision'
  OR r.state IN('inferred','possibly_inactive')) THEN effective='needs_review';END IF;
 display=CASE WHEN compatible THEN r.candidate||jsonb_build_object('delivery','captured_requires_refresh')
  ELSE jsonb_build_object('evidence_status','incompatible','requires_refresh',true) END;
 RETURN(to_jsonb(r)-'source_revision'-'transaction_ids'-'review_required')||jsonb_build_object(
  'effective_state',effective,'candidate',display,'current_evidence_revision',s->>'evidence_revision');
END $$;

CREATE FUNCTION app.recurring_put(p_ids uuid[],p_account uuid,p_transactions uuid[],p_candidate jsonb,p_evidence text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE s jsonb;old_s jsonb;r app.recurring_series;unit jsonb;incompatible boolean=false;key text;manual boolean;
BEGIN
 s=app.recurring_snapshot(p_ids,p_account,p_transactions);
 IF p_evidence IS DISTINCT FROM s->>'evidence_revision' THEN RAISE EXCEPTION 'Recurring evidence changed' USING ERRCODE='40001';END IF;
 key=p_candidate->>'key';
 IF jsonb_typeof(p_candidate) IS DISTINCT FROM 'object' OR key IS NULL OR key!~'^[a-f0-9]{64}$'
  OR NOT(p_candidate ?& ARRAY['method_version','account_id','workspace_id','kind','direction','cadence','status','evidence_level','merchant','transaction_ids','typical_amount','min_amount','max_amount'])
  OR EXISTS(SELECT 1 FROM unnest(ARRAY['kind','direction','cadence','status','evidence_level','merchant']) x(field) WHERE jsonb_typeof(p_candidate->field) IS DISTINCT FROM 'string')
  OR p_candidate->>'method_version' IS DISTINCT FROM 'recurring-series-v1'
  OR p_candidate->>'account_id' IS DISTINCT FROM p_account::text OR p_candidate->>'workspace_id' IS DISTINCT FROM s->>'workspace_id'
  OR p_candidate->>'kind' NOT IN('expense','income','transfer','card_repayment','financing')
  OR p_candidate->>'direction' NOT IN('inflow','outflow')
  OR p_candidate->>'cadence' NOT IN('weekly','biweekly','semimonthly','monthly','quarterly','annual','ambiguous')
  OR p_candidate->>'status' NOT IN('inferred','needs_review','possibly_inactive')
  OR p_candidate->>'evidence_level' NOT IN('low','moderate')
  OR length(p_candidate->>'merchant') NOT BETWEEN 1 AND 200
  OR jsonb_array_length(p_candidate->'transaction_ids')<>cardinality(p_transactions)
  OR(SELECT count(DISTINCT x) FROM jsonb_array_elements_text(p_candidate->'transaction_ids') x)<>cardinality(p_transactions)
  OR EXISTS(SELECT 1 FROM jsonb_array_elements_text(p_candidate->'transaction_ids') x(id) WHERE NOT id::uuid=ANY(p_transactions))
 THEN RAISE EXCEPTION 'Invalid recurring candidate' USING ERRCODE='23514';END IF;
 IF cardinality(p_transactions)=1 AND(app.recurring_hint(p_transactions[1]) IS NULL
  OR p_candidate->>'status'<>'needs_review' OR p_candidate->>'cadence'<>'ambiguous' OR p_candidate->>'evidence_level'<>'low'
  OR p_candidate->'next_expected' IS DISTINCT FROM 'null'::jsonb)
 THEN RAISE EXCEPTION 'Single observation needs current low evidence hint' USING ERRCODE='23514';END IF;
 FOREACH key IN ARRAY ARRAY['typical_amount','min_amount','max_amount'] LOOP
  unit=p_candidate->key;
  IF unit->>'amount_minor' IS NULL OR unit->>'amount_minor'!~'^[1-9][0-9]{0,18}$'
   OR(unit->>'amount_minor')::numeric>9223372036854775807
   OR unit->>'currency' IS DISTINCT FROM s->>'currency' OR unit->>'currency_exponent' IS DISTINCT FROM s->>'currency_exponent'
  THEN RAISE EXCEPTION 'Invalid recurring amount' USING ERRCODE='23514';END IF;
 END LOOP;
 IF(p_candidate->'min_amount'->>'amount_minor')::numeric>(p_candidate->'typical_amount'->>'amount_minor')::numeric
  OR(p_candidate->'typical_amount'->>'amount_minor')::numeric>(p_candidate->'max_amount'->>'amount_minor')::numeric
 THEN RAISE EXCEPTION 'Invalid recurring range' USING ERRCODE='23514';END IF;
 SELECT * INTO r FROM app.recurring_series WHERE tenant_id=app.current_tenant_id() AND recurring_series.key=p_candidate->>'key' FOR UPDATE;
 IF FOUND THEN
  IF r.account_id<>p_account OR r.workspace_id<>(s->>'workspace_id')::uuid THEN RAISE EXCEPTION 'Recurring identity conflict' USING ERRCODE='40001';END IF;
  IF r.candidate=p_candidate AND r.evidence_revision=p_evidence THEN RETURN app.recurring_read(p_ids,r.id);END IF;
  manual=r.state IN('confirmed','paused','dismissed','ended');
  BEGIN old_s=app.recurring_snapshot(p_ids,r.account_id,r.transaction_ids);
  EXCEPTION WHEN serialization_failure THEN old_s=jsonb_build_object('source_revision','incompatible');END;
  incompatible=r.review_required OR r.source_revision<>old_s->>'source_revision'
   OR r.candidate->>'cadence' IS DISTINCT FROM p_candidate->>'cadence'
   OR r.candidate->>'kind' IS DISTINCT FROM p_candidate->>'kind';
  UPDATE app.recurring_series SET candidate=p_candidate,transaction_ids=p_transactions,source_revision=s->>'source_revision',evidence_revision=p_evidence,
   state=CASE WHEN manual THEN r.state ELSE p_candidate->>'status' END,
   review_required=CASE WHEN manual THEN incompatible ELSE false END,revision=revision+1,updated_at=clock_timestamp() WHERE id=r.id;
  PERFORM app.recurring_record(r.id,'reevaluated');
 ELSE
  IF(SELECT count(*) FROM app.recurring_series WHERE tenant_id=app.current_tenant_id() AND account_id=p_account)>=100
  THEN RAISE EXCEPTION 'Recurring candidate bound exceeded' USING ERRCODE='23514';END IF;
  INSERT INTO app.recurring_series(tenant_id,workspace_id,account_id,key,revision,transaction_ids,source_revision,evidence_revision,candidate,state)
  VALUES(app.current_tenant_id(),(s->>'workspace_id')::uuid,p_account,p_candidate->>'key',1,p_transactions,s->>'source_revision',p_evidence,p_candidate,p_candidate->>'status') RETURNING * INTO r;
  PERFORM app.recurring_record(r.id,'detected');
 END IF;
 RETURN app.recurring_read(p_ids,r.id);
END $$;

CREATE FUNCTION app.planning_scope(p_workspace uuid,p_accounts uuid[],p_currency text) RETURNS text
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE authority text;selected uuid;a app.accounts;proof jsonb='[]';choices jsonb;
BEGIN
 authority=app.analytics_owner_authority(ARRAY[p_workspace]);
 IF p_accounts IS NULL OR cardinality(p_accounts) NOT BETWEEN 1 AND 25 OR array_ndims(p_accounts) IS DISTINCT FROM 1
  OR array_position(p_accounts,NULL) IS NOT NULL OR(SELECT count(DISTINCT x) FROM unnest(p_accounts) x)<>cardinality(p_accounts)
  OR p_currency IS NULL OR p_currency NOT IN('USD','EUR') THEN RAISE EXCEPTION 'Invalid planning account scope' USING ERRCODE='23514';END IF;
 PERFORM app.quality_lock(p_accounts);
 FOR selected IN SELECT id FROM unnest(p_accounts) x(id) ORDER BY id LOOP
  SELECT * INTO a FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=selected AND source_workspace_id=p_workspace
   AND account_type IN('checking','savings') AND currency::text=p_currency AND currency_exponent=2 FOR SHARE;
  IF NOT FOUND OR NOT app.reconciliation_current(app.current_tenant_id(),selected,'account') THEN RAISE EXCEPTION 'Planning account denied' USING ERRCODE='42501';END IF;
  SELECT coalesce(jsonb_agg(to_jsonb(s) ORDER BY s.id),'[]') INTO choices FROM app.reconciliation_source_choices s WHERE s.tenant_id=a.tenant_id AND s.account_id=a.id;
  proof=proof||jsonb_build_array(jsonb_build_array(to_jsonb(a),choices));
 END LOOP;
 RETURN encode(sha256(convert_to(jsonb_build_array(authority,proof)::text,'UTF8')),'hex');
END $$;

CREATE FUNCTION app.planning_source(p_workspace uuid,p_accounts uuid[],p_id uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE canonical uuid;s jsonb;BEGIN
 SELECT canonical_transaction_id INTO canonical FROM app.reconciliation_transaction_links WHERE tenant_id=app.current_tenant_id() AND transaction_id=p_id;
 canonical=coalesce(canonical,p_id);s=app.economic_snapshot(ARRAY[p_workspace],canonical,NULL);
 IF NOT(s->'source'->>'account_id')::uuid=ANY(p_accounts) THEN RAISE EXCEPTION 'Planning source outside eligible accounts' USING ERRCODE='42501';END IF;
 IF(s->>'source_current')::boolean IS DISTINCT FROM true OR s->'source'->>'status' NOT IN('posted','pending') THEN RAISE EXCEPTION 'Planning source changed' USING ERRCODE='40001';END IF;
 RETURN jsonb_build_object('canonical_id',canonical,'account_id',s->'source'->'account_id','source_revision',s->'source'->'source_revision','status',s->'source'->'status','amount_minor',s->'source'->'amount_minor','currency',s->'source'->'currency','currency_exponent',s->'source'->'currency_exponent','date',s->'source'->'date');
END $$;

CREATE FUNCTION app.planning_plan_read(p_workspace uuid,p_id uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.planning_plans;proof text;BEGIN
 PERFORM app.analytics_owner_authority(ARRAY[p_workspace]);
 SELECT * INTO r FROM app.planning_plans WHERE tenant_id=app.current_tenant_id() AND id=p_id AND workspace_id=p_workspace AND owner_id=app.tenant_actor_id();
 IF NOT FOUND THEN RAISE EXCEPTION 'Planning access denied' USING ERRCODE='42501';END IF;
 proof=app.planning_scope(p_workspace,r.account_ids,r.currency);
 RETURN(to_jsonb(r)-'scope_revision')||jsonb_build_object('effective_state',CASE WHEN proof=r.scope_revision THEN 'confirmed' ELSE 'needs_review' END,'current_evidence_revision',proof);
END $$;

CREATE FUNCTION app.planning_occurrence_read(p_workspace uuid,p_id uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE o app.planning_occurrences;p app.planning_plans;plan jsonb;s jsonb;r jsonb;effective text;reason text=NULL;valid boolean=true;amount numeric;BEGIN
 PERFORM app.analytics_owner_authority(ARRAY[p_workspace]);SELECT * INTO o FROM app.planning_occurrences WHERE tenant_id=app.current_tenant_id() AND workspace_id=p_workspace AND id=p_id;
 IF NOT FOUND THEN RAISE EXCEPTION 'Planning occurrence denied' USING ERRCODE='42501';END IF;
 plan=app.planning_plan_read(p_workspace,o.plan_id);SELECT * INTO p FROM app.planning_plans WHERE id=o.plan_id;
 effective=o.payload->>'state';IF plan->>'effective_state'<>'confirmed' THEN effective='needs_review';reason='planning_scope_changed';END IF;
 IF o.series_id IS NOT NULL THEN
  r=app.recurring_read(ARRAY[p_workspace],o.series_id);
  IF r->>'state'<>'confirmed' OR r->>'effective_state'<>'confirmed' OR(r->>'revision')::integer<>o.series_revision OR r->>'current_evidence_revision' IS DISTINCT FROM o.series_evidence THEN effective='needs_review';reason='recurring_evidence_changed';END IF;
 END IF;
 IF o.settlement_id IS NOT NULL THEN
  BEGIN s=app.planning_source(p_workspace,p.account_ids,o.settlement_id);EXCEPTION WHEN serialization_failure THEN valid=false;END;
  IF valid THEN
   amount=abs((s->>'amount_minor')::numeric);
   valid=s->>'account_id'=o.account_id::text AND s->>'currency'=p.currency AND o.payload->'amount'<>'null'::jsonb
    AND amount BETWEEN(o.payload->'amount'->'minimum'->>'amount_minor')::numeric AND(o.payload->'amount'->'maximum'->>'amount_minor')::numeric
    AND(s->>'amount_minor')::numeric*(CASE WHEN o.payload->>'kind'='expected_income' THEN 1 ELSE -1 END)>0
    AND o.payload->'due'<>'null'::jsonb AND(s->>'date')::date BETWEEN(o.payload->'due'->>'start')::date AND(o.payload->'due'->>'end')::date
    AND(s->>'source_revision'=o.settlement_source->>'source_revision' OR(o.settlement_source->>'status'='pending' AND s->>'status'='posted' AND s->>'amount_minor'=o.settlement_source->>'amount_minor' AND s->>'date'=o.settlement_source->>'date'));
  END IF;
  IF valid AND EXISTS(SELECT 1 FROM app.planning_occurrences x LEFT JOIN app.reconciliation_transaction_links l ON l.tenant_id=x.tenant_id AND l.transaction_id=x.settlement_id
   WHERE x.tenant_id=p.tenant_id AND x.workspace_id=p_workspace AND x.id<>o.id AND x.payload->>'state'<>'dismissed'
    AND coalesce(l.canonical_transaction_id,x.settlement_id)=(s->>'canonical_id')::uuid) THEN valid=false;reason='settlement_family_conflict';END IF;
  IF valid AND effective NOT IN('needs_review','dismissed') THEN effective=CASE WHEN s->>'status'='posted' THEN 'settled' ELSE 'matched_pending' END;reason='cash_reflection_unverified';
  ELSIF effective<>'dismissed' THEN effective='needs_review';reason=coalesce(reason,'settlement_source_changed');END IF;
 END IF;
 RETURN(to_jsonb(o)-'payload'-'settlement_source'-'series_evidence')||o.payload||jsonb_build_object('effective_state',effective,'reason',reason,
  'settlement',CASE WHEN o.settlement_id IS NOT NULL AND valid THEN jsonb_build_object('transaction_id',s->'canonical_id','source_revision',s->'source_revision','status',s->'status','cash_reflection','unverified') ELSE NULL END,'current_evidence_revision',plan->>'current_evidence_revision');
END $$;

CREATE FUNCTION app.planning_list(p_workspace uuid,p_plan uuid,p_limit integer,p_cursor uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE items jsonb='[]';row record;last_id uuid;more boolean=false;BEGIN
 PERFORM app.planning_plan_read(p_workspace,p_plan);IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 25 THEN RAISE EXCEPTION 'Invalid planning page' USING ERRCODE='23514';END IF;
 FOR row IN SELECT id FROM app.planning_occurrences WHERE tenant_id=app.current_tenant_id() AND plan_id=p_plan AND(p_cursor IS NULL OR id>p_cursor) ORDER BY id LIMIT p_limit+1 LOOP
  IF jsonb_array_length(items)=p_limit THEN more=true;EXIT;END IF;items=items||jsonb_build_array(app.planning_occurrence_read(p_workspace,row.id));last_id=row.id;END LOOP;
 RETURN jsonb_build_object('items',items,'next_cursor',CASE WHEN more THEN last_id ELSE NULL END);END $$;

CREATE FUNCTION app.insight_scope(p_ids uuid[],p_accounts uuid[],p_start date,p_end date) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE s jsonb;v_balances jsonb='[]';v_balance_ids jsonb='[]';v_plan_ids jsonb;v_account uuid;v_value jsonb;
BEGIN
 s=app.insight_scope_pre_liquidity(p_ids,p_accounts,p_start,p_end);
 FOREACH v_account IN ARRAY p_accounts LOOP
  SELECT to_jsonb(x) INTO v_value FROM(
   SELECT b.*,source.provider AS selected_provider,source.ownership AS selected_ownership,
    source.source_workspace_id AS selected_workspace,n.environment AS source_environment,
    l.control,l.source_authorization,l.connectivity
   FROM app.balance_history b JOIN app.accounts source ON(source.tenant_id,source.id)=(b.tenant_id,b.account_id)
   JOIN app.connections c ON(c.tenant_id,c.id)=(source.tenant_id,source.connection_id)
   JOIN app.provider_namespaces n ON(n.tenant_id,n.id)=(c.tenant_id,c.provider_namespace_id)
   LEFT JOIN app.connection_lifecycle l ON(l.tenant_id,l.connection_id)=(source.tenant_id,source.connection_id)
   WHERE b.tenant_id=app.current_tenant_id() AND b.display_account_id=v_account AND b.source_current
   ORDER BY b.observed_at DESC NULLS LAST,b.recorded_at DESC,b.id DESC LIMIT 1) x;
  v_balances=v_balances||jsonb_build_array(jsonb_build_array(v_account,v_value));
  IF v_value IS NOT NULL THEN v_balance_ids=v_balance_ids||jsonb_build_array(v_value->>'id');END IF;
 END LOOP;
 SELECT coalesce(jsonb_agg(id::text ORDER BY id),'[]') INTO v_plan_ids FROM(
  SELECT p.id FROM app.planning_plans p WHERE p.tenant_id=app.current_tenant_id()
  AND p.owner_id=app.tenant_actor_id() AND p.workspace_id=ANY(p_ids) AND p.account_ids<@p_accounts
  ORDER BY p.id LIMIT 101) bounded;
 IF jsonb_array_length(v_plan_ids)>100 THEN RAISE EXCEPTION 'Insight planning bound exceeded' USING ERRCODE='23514';END IF;
 RETURN s||jsonb_build_object(
  'evidence_revision',encode(sha256(convert_to(jsonb_build_array(s->>'evidence_revision',v_balances)::text,'UTF8')),'hex'),
  'balance_ids',v_balance_ids,'plan_ids',v_plan_ids,
  'liquidity_ids',v_balance_ids||v_plan_ids||(s->'occurrence_ids'));
END $$;

CREATE FUNCTION app.insight_scope_pre_liquidity(p_ids uuid[],p_accounts uuid[],p_start date,p_end date) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_authority text;v_accounts jsonb='[]';v_records jsonb='[]';v_series jsonb;v_account app.accounts;
 v_row record;v_source jsonb;v_ids jsonb='[]';v_count integer=0;v_history jsonb='[]';
 v_planning jsonb='[]';v_occurrences jsonb='[]';v_relationships jsonb='[]';v_unresolved jsonb='[]';v_unresolved_evidence jsonb='[]';v_view jsonb;v_plan_count integer=0;
BEGIN
 v_authority=app.analytics_owner_authority(p_ids);
 IF p_accounts IS NULL OR cardinality(p_accounts) NOT BETWEEN 1 AND 25 OR array_ndims(p_accounts) IS DISTINCT FROM 1
  OR array_position(p_accounts,NULL) IS NOT NULL OR(SELECT count(DISTINCT id) FROM unnest(p_accounts) x(id))<>cardinality(p_accounts)
  OR p_start IS NULL OR p_end IS NULL OR p_end-p_start NOT BETWEEN 1 AND 7320
 THEN RAISE EXCEPTION 'Invalid bounded insight scope' USING ERRCODE='23514';END IF;
 PERFORM app.quality_lock(p_accounts);
 FOR v_account IN SELECT * FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=ANY(p_accounts) ORDER BY id LOOP
  IF NOT v_account.source_workspace_id=ANY(p_ids) OR NOT app.reconciliation_current(v_account.tenant_id,v_account.id,'account')
  THEN RAISE EXCEPTION 'Insight access denied' USING ERRCODE='42501';END IF;
  v_count=v_count+1;v_accounts=v_accounts||jsonb_build_array(to_jsonb(v_account));
  v_history=v_history||jsonb_build_array(app.analytics_history_evidence(v_account.id));
 END LOOP;
 IF v_count<>cardinality(p_accounts) THEN RAISE EXCEPTION 'Insight access denied' USING ERRCODE='42501';END IF;
 FOR v_row IN SELECT t.id FROM app.transactions t JOIN app.transaction_versions v
  ON(v.tenant_id,v.transaction_id,v.revision)=(t.tenant_id,t.id,t.source_revision)
  WHERE t.tenant_id=app.current_tenant_id() AND t.account_id=ANY(p_accounts)
  AND v.transaction_date>=p_start AND v.transaction_date<p_end AND app.reconciliation_current(t.tenant_id,t.id,'transaction')
  ORDER BY t.id LIMIT 101 LOOP
  v_source=app.economic_snapshot(p_ids,v_row.id,NULL);
  v_records=v_records||jsonb_build_array(jsonb_build_array(v_source,app.taxonomy_snapshot(v_row.id),app.attribution_snapshot(v_row.id)));
  v_ids=v_ids||jsonb_build_array(v_row.id);
 END LOOP;
 SELECT coalesce(jsonb_agg(value ORDER BY id),'[]') INTO v_series FROM(
  SELECT r.id,jsonb_build_array(r.id,r.revision,r.key,r.state,r.override,r.evidence_revision) AS value
  FROM app.recurring_series r WHERE r.tenant_id=app.current_tenant_id() AND r.account_id=ANY(p_accounts)
  ORDER BY r.id LIMIT 2501) page;
 IF jsonb_array_length(v_series)>2500 THEN RAISE EXCEPTION 'Insight recurring scope bound exceeded' USING ERRCODE='23514';END IF;
 FOR v_row IN SELECT r.id FROM app.economic_relationships r WHERE r.tenant_id=app.current_tenant_id()
  AND v_ids ? r.source_id::text AND r.workspace_id=ANY(p_ids)
  AND(r.target_id IS NULL OR(v_ids ? r.target_id::text AND r.target_workspace_id=ANY(p_ids))) ORDER BY r.id LIMIT 2501 LOOP
  v_view=app.economic_read(p_ids,v_row.id);v_relationships=v_relationships||jsonb_build_array(v_view);
  IF v_view->>'state' IN('candidate','needs_review') AND v_view->>'evidence_revision'=v_view->>'current_evidence_revision' AND NOT v_unresolved ?(v_view->>'source_id')
   THEN v_unresolved=v_unresolved||jsonb_build_array(v_view->>'source_id');END IF;
  IF v_view->>'state' IN('candidate','needs_review') AND v_view->>'evidence_revision'=v_view->>'current_evidence_revision' THEN
   v_unresolved_evidence=v_unresolved_evidence||jsonb_build_array(CASE WHEN v_view->>'target_id' IS NULL THEN jsonb_build_array(v_view->>'source_id') ELSE jsonb_build_array(v_view->>'source_id',v_view->>'target_id') END);
   IF jsonb_array_length(v_unresolved_evidence)>100 THEN RAISE EXCEPTION 'Insight unresolved evidence bound exceeded' USING ERRCODE='23514';END IF;
  END IF;
 END LOOP;
 IF jsonb_array_length(v_relationships)>2500 THEN RAISE EXCEPTION 'Insight relationship bound exceeded' USING ERRCODE='23514';END IF;
 FOR v_row IN SELECT p.id,p.workspace_id FROM app.planning_plans p WHERE p.tenant_id=app.current_tenant_id() AND p.owner_id=app.tenant_actor_id()
  AND p.workspace_id=ANY(p_ids) AND p.account_ids<@p_accounts ORDER BY p.id LIMIT 101 LOOP
  v_plan_count=v_plan_count+1;IF v_plan_count>100 THEN RAISE EXCEPTION 'Insight planning bound exceeded' USING ERRCODE='23514';END IF;
  v_planning=v_planning||jsonb_build_array(app.planning_plan_read(v_row.workspace_id,v_row.id));
  FOR v_source IN SELECT app.planning_occurrence_read(o.workspace_id,o.id) FROM app.planning_occurrences o
   WHERE o.tenant_id=app.current_tenant_id() AND o.plan_id=v_row.id ORDER BY o.id LIMIT 101 LOOP
   v_planning=v_planning||jsonb_build_array(v_source);v_occurrences=v_occurrences||jsonb_build_array(v_source->>'id');
   IF jsonb_array_length(v_occurrences)>100 THEN RAISE EXCEPTION 'Insight planning bound exceeded' USING ERRCODE='23514';END IF;
  END LOOP;
 END LOOP;
 IF jsonb_array_length(v_planning)>200 OR jsonb_array_length(v_occurrences)>100 THEN RAISE EXCEPTION 'Insight planning bound exceeded' USING ERRCODE='23514';END IF;
 RETURN jsonb_build_object('evidence_revision',encode(sha256(convert_to(jsonb_build_array(v_authority,p_start,p_end,v_accounts,v_records,v_history,v_series,v_relationships,v_planning)::text,'UTF8')),'hex'),
  'source_ids',v_ids||v_occurrences,'occurrence_ids',v_occurrences,'unresolved_ids',v_unresolved,'unresolved_evidence',v_unresolved_evidence,'truncated',jsonb_array_length(v_records)>100);
END $$;

CREATE FUNCTION app.insight_read(p_ids uuid[],p_accounts uuid[],p_id uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.insights;s jsonb;valid boolean;BEGIN
 PERFORM app.analytics_owner_authority(p_ids);
 SELECT * INTO r FROM app.insights WHERE tenant_id=app.current_tenant_id() AND id=p_id;
 IF NOT FOUND OR NOT r.workspace_ids<@p_ids OR NOT r.account_ids<@p_accounts THEN RAISE EXCEPTION 'Insight access denied' USING ERRCODE='42501';END IF;
 s=app.insight_scope(r.workspace_ids,r.account_ids,r.period_start,r.period_end_exclusive);
 valid=r.evidence_revision=s->>'evidence_revision';
 RETURN to_jsonb(r)||jsonb_build_object('effective_state',CASE WHEN valid THEN r.state ELSE 'invalidated' END,
  'content',CASE WHEN valid THEN r.content ELSE '{}'::jsonb END,'current_evidence_revision',s->>'evidence_revision');
END $$;

CREATE OR REPLACE FUNCTION app.insight_put(p_ids uuid[],p_accounts uuid[],p_start date,p_end date,p_scope text,p_content jsonb,p_evidence text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE s jsonb;r app.insights;v_rule text;v_refs jsonb;v_field text;v_facts jsonb;v_changed boolean;v_fields text[];
BEGIN
 s=app.insight_scope(p_ids,p_accounts,p_start,p_end);
 IF p_evidence IS DISTINCT FROM s->>'evidence_revision' THEN RAISE EXCEPTION 'Insight evidence changed' USING ERRCODE='40001';END IF;
 v_rule=p_content->>'rule_id';v_refs=p_content->'evidence_refs';v_facts=p_content->'facts';
 IF p_scope IS NULL OR p_scope!~'^[a-f0-9]{64}$' OR jsonb_typeof(p_content) IS DISTINCT FROM 'object'
  OR p_content->>'key' IS NULL OR p_content->>'key'!~'^[a-f0-9]{64}$'
  OR p_content->>'facts_revision' IS NULL OR p_content->>'facts_revision'!~'^[a-f0-9]{64}$'
  OR v_rule IS NULL OR v_rule NOT IN('recurring_price_increase','recurring_payment_discovered','category_spend_increase','data_quality_issue','upcoming_confirmed_commitment','unusual_transaction','income_pattern_changed','unresolved_money_movement','account_usage_mismatch','potential_cash_shortfall')
  OR p_content->>'rule_version' IS DISTINCT FROM 'insight-rules-v1'
  OR p_content->>'title_key' IS DISTINCT FROM v_rule||'.title' OR p_content->>'body_key' IS DISTINCT FROM v_rule||'.body'
  OR p_content->>'priority' IS DISTINCT FROM(CASE WHEN v_rule='data_quality_issue' THEN 'data_integrity' WHEN v_rule='potential_cash_shortfall' THEN 'cash_shortfall' ELSE 'informational' END)
  OR jsonb_typeof(v_facts) IS DISTINCT FROM 'object' OR jsonb_typeof(v_refs) IS DISTINCT FROM 'array'
  OR jsonb_array_length(v_refs)>100 OR length(p_content::text)>16000
  OR p_content->>'evaluated_at' IS NULL OR p_content->>'evaluated_at'!~'(Z|[+-][0-9]{2}:[0-9]{2})$'
  OR EXISTS(SELECT 1 FROM jsonb_object_keys(p_content) x(k) WHERE k<>ALL(ARRAY['key','rule_id','rule_version','title_key','body_key','priority','facts','evidence_refs','facts_revision','profile_revision','policy_revision','evaluated_at']))
  OR EXISTS(SELECT 1 FROM jsonb_each(v_facts) x(k,v) WHERE jsonb_typeof(v)<>'string' OR length(v#>>'{}') NOT BETWEEN 1 AND 600)
 THEN RAISE EXCEPTION 'Invalid closed insight content' USING ERRCODE='23514';END IF;
 v_fields=CASE v_rule
  WHEN 'potential_cash_shortfall' THEN ARRAY['plan_id','metric_id','currency','currency_exponent','reserve_shortfall_minor','nominal_cash_shortfall_minor','minimum_cash_minor','minimum_headroom_date','horizon_start','horizon_end_exclusive']
  WHEN 'data_quality_issue' THEN ARRAY['metric_id','status','reasons','currency']
  WHEN 'category_spend_increase' THEN ARRAY['category','currency','currency_exponent','old_amount_minor','new_amount_minor','change_minor','previous_start','previous_end_exclusive','current_start','current_end_exclusive']
  WHEN 'recurring_price_increase' THEN ARRAY['merchant','cadence','currency','currency_exponent','series_key','old_amount_minor','new_amount_minor','change_minor','previous_date','observed_date']
  WHEN 'upcoming_confirmed_commitment' THEN ARRAY['occurrence_id','kind','minimum_minor','maximum_minor','currency','currency_exponent','due_start','due_end']
  WHEN 'unusual_transaction' THEN ARRAY['category','amount_minor','baseline_numerator','baseline_denominator','mad_numerator','mad_denominator','currency','currency_exponent']
  WHEN 'income_pattern_changed' THEN ARRAY['source_key','last_date','expected_date','interval_days','currency','currency_exponent']
  WHEN 'unresolved_money_movement' THEN ARRAY['reason']
  WHEN 'account_usage_mismatch' THEN ARRAY['reason','purpose']
  ELSE ARRAY['merchant','cadence','currency','currency_exponent','series_key'] END;
 IF NOT v_facts ?& v_fields OR(SELECT count(*) FROM jsonb_object_keys(v_facts))<>cardinality(v_fields)
  OR EXISTS(SELECT 1 FROM unnest(ARRAY['profile_revision','policy_revision']) x(k)
   WHERE p_content->k IS NOT NULL AND p_content->k<>'null'::jsonb AND(jsonb_typeof(p_content->k)<>'string' OR p_content->>k!~'^[a-f0-9]{64}$'))
 THEN RAISE EXCEPTION 'Invalid insight template facts' USING ERRCODE='23514';END IF;
 PERFORM(p_content->>'evaluated_at')::timestamptz;
 IF(SELECT count(DISTINCT id) FROM jsonb_array_elements_text(v_refs) x(id))<>jsonb_array_length(v_refs)
  OR EXISTS(SELECT 1 FROM jsonb_array_elements_text(v_refs) x(id) WHERE NOT(s->(CASE WHEN v_rule='potential_cash_shortfall' THEN 'liquidity_ids' ELSE 'source_ids' END)) ? id)
  OR(v_rule='data_quality_issue' AND jsonb_array_length(v_refs)<>0)
  OR(v_rule<>'data_quality_issue' AND jsonb_array_length(v_refs)=0)
  OR(v_rule='upcoming_confirmed_commitment' AND(jsonb_array_length(v_refs)<>1 OR NOT(s->'occurrence_ids') ?(v_facts->>'occurrence_id') OR v_refs->>0 IS DISTINCT FROM v_facts->>'occurrence_id'))
  OR(v_rule NOT IN('data_quality_issue','upcoming_confirmed_commitment','potential_cash_shortfall') AND EXISTS(SELECT 1 FROM jsonb_array_elements_text(v_refs) x(id) WHERE(s->'occurrence_ids') ? id))
 THEN RAISE EXCEPTION 'Insight references outside source scope' USING ERRCODE='23514';END IF;
 IF v_rule='data_quality_issue' AND(v_facts->>'status' NOT IN('unknown','not_ready') OR v_facts->>'metric_id'!~'^[a-z][a-z0-9_]{0,79}$'
  OR length(v_facts->>'reasons') NOT BETWEEN 1 AND 600 OR v_facts->>'reasons'!~'^[a-z0-9_,]+$'
  OR v_facts->>'currency' NOT IN('USD','EUR','unavailable'))
 THEN RAISE EXCEPTION 'Invalid insight quality facts' USING ERRCODE='23514';END IF;
 IF v_rule IN('recurring_price_increase','recurring_payment_discovered') AND(v_facts->>'series_key'!~'^[a-f0-9]{64}$'
  OR length(v_facts->>'merchant')>200 OR v_facts->>'cadence' NOT IN('weekly','biweekly','semimonthly','monthly','quarterly','annual')
  OR v_facts->>'currency' NOT IN('USD','EUR') OR v_facts->>'currency_exponent'<>'2' OR jsonb_array_length(v_refs)<3)
 THEN RAISE EXCEPTION 'Invalid recurring insight facts' USING ERRCODE='23514';END IF;
 IF v_rule IN('recurring_price_increase','category_spend_increase') THEN
  IF v_facts->>'currency' NOT IN('USD','EUR') OR v_facts->>'currency_exponent' IS DISTINCT FROM '2'
   OR p_content->>'profile_revision' IS NULL OR p_content->>'policy_revision' IS NULL
  THEN RAISE EXCEPTION 'Invalid insight currency' USING ERRCODE='23514';END IF;
  FOREACH v_field IN ARRAY ARRAY['old_amount_minor','new_amount_minor','change_minor'] LOOP
   IF v_facts->>v_field IS NULL OR v_facts->>v_field!~'^[1-9][0-9]{0,18}$' OR(v_facts->>v_field)::numeric>9223372036854775807
   THEN RAISE EXCEPTION 'Invalid exact insight amount' USING ERRCODE='23514';END IF;
  END LOOP;
  IF(v_facts->>'new_amount_minor')::numeric-(v_facts->>'old_amount_minor')::numeric<>(v_facts->>'change_minor')::numeric
  THEN RAISE EXCEPTION 'Insight amount mismatch' USING ERRCODE='23514';END IF;
 END IF;
 IF v_rule='recurring_price_increase' AND(v_facts->>'previous_date')::date>=(v_facts->>'observed_date')::date
 THEN RAISE EXCEPTION 'Invalid insight payment dates' USING ERRCODE='23514';END IF;
 IF v_rule='category_spend_increase' AND NOT((v_facts->>'previous_start')::date<(v_facts->>'previous_end_exclusive')::date
  AND(v_facts->>'previous_end_exclusive')::date<=(v_facts->>'current_start')::date AND(v_facts->>'current_start')::date<(v_facts->>'current_end_exclusive')::date)
 THEN RAISE EXCEPTION 'Invalid insight comparison dates' USING ERRCODE='23514';END IF;
 IF v_rule IN('upcoming_confirmed_commitment','unusual_transaction','income_pattern_changed') AND(v_facts->>'currency' NOT IN('USD','EUR') OR v_facts->>'currency_exponent'<>'2') THEN RAISE EXCEPTION 'Invalid insight currency' USING ERRCODE='23514';END IF;
 IF v_rule='upcoming_confirmed_commitment' THEN
  FOREACH v_field IN ARRAY ARRAY['minimum_minor','maximum_minor'] LOOP
   IF v_facts->>v_field!~'^[1-9][0-9]{0,18}$' OR(v_facts->>v_field)::numeric>9223372036854775807 THEN RAISE EXCEPTION 'Invalid exact commitment amount' USING ERRCODE='23514';END IF;
  END LOOP;
  IF(v_facts->>'minimum_minor')::numeric>(v_facts->>'maximum_minor')::numeric OR(v_facts->>'due_start')::date>(v_facts->>'due_end')::date OR v_facts->>'kind' NOT IN('bill','essential_spending','debt_payment') THEN RAISE EXCEPTION 'Invalid commitment facts' USING ERRCODE='23514';END IF;
 END IF;
 IF v_rule='unusual_transaction' THEN
  FOREACH v_field IN ARRAY ARRAY['amount_minor','baseline_numerator','baseline_denominator','mad_numerator','mad_denominator'] LOOP
   IF v_facts->>v_field!~'^(0|[1-9][0-9]{0,19})$' THEN RAISE EXCEPTION 'Invalid exact baseline' USING ERRCODE='23514';END IF;
  END LOOP;
  IF(v_facts->>'amount_minor')::numeric NOT BETWEEN 1 AND 9223372036854775807 OR(v_facts->>'baseline_denominator')::numeric NOT BETWEEN 1 AND 2 OR(v_facts->>'mad_denominator')::numeric NOT BETWEEN 1 AND 2 OR p_content->>'profile_revision' IS NULL OR p_content->>'policy_revision' IS NULL THEN RAISE EXCEPTION 'Invalid robust policy facts' USING ERRCODE='23514';END IF;
 END IF;
 IF v_rule='income_pattern_changed' AND(v_facts->>'source_key'!~'^[a-f0-9]{64}$' OR v_facts->>'interval_days'!~'^[1-9][0-9]{0,2}$' OR(v_facts->>'interval_days')::integer>366 OR(v_facts->>'last_date')::date>=(v_facts->>'expected_date')::date OR p_content->>'profile_revision' IS NULL OR p_content->>'policy_revision' IS NULL) THEN RAISE EXCEPTION 'Invalid income observation facts' USING ERRCODE='23514';END IF;
 IF v_rule='unresolved_money_movement' AND v_facts->>'reason' NOT IN('unresolved_relationship','ambiguous_economic_flow') THEN RAISE EXCEPTION 'Invalid movement review facts' USING ERRCODE='23514';END IF;
 IF v_rule='account_usage_mismatch' AND(v_facts->>'reason' NOT IN('business_on_personal','personal_on_business','possible_business_use','possible_personal_use') OR v_facts->>'purpose' NOT IN('personal','business','mixed','unknown')) THEN RAISE EXCEPTION 'Invalid usage review facts' USING ERRCODE='23514';END IF;

 IF v_rule='potential_cash_shortfall' THEN
  IF v_facts->>'currency' NOT IN('USD','EUR') OR v_facts->>'currency_exponent' IS DISTINCT FROM '2'
   OR v_facts->>'metric_id' NOT IN('safe_to_spend_estimate','business_unallocated_cash')
   OR p_content->>'profile_revision' IS NULL
   OR NOT(s->'plan_ids') ? (v_facts->>'plan_id') OR NOT v_refs ? (v_facts->>'plan_id')
   OR NOT EXISTS(SELECT 1 FROM jsonb_array_elements_text(v_refs) x(id) WHERE (s->'balance_ids') ? id)
  THEN RAISE EXCEPTION 'Invalid current liquidity references' USING ERRCODE='23514';END IF;
  FOREACH v_field IN ARRAY ARRAY['reserve_shortfall_minor','nominal_cash_shortfall_minor','minimum_cash_minor'] LOOP
   IF v_facts->>v_field!~'^-?(0|[1-9][0-9]{0,18})$' OR(v_facts->>v_field)::numeric NOT BETWEEN -9223372036854775808 AND 9223372036854775807
   THEN RAISE EXCEPTION 'Invalid exact liquidity amount' USING ERRCODE='23514';END IF;
  END LOOP;
  IF(v_facts->>'reserve_shortfall_minor')::numeric<=0
   OR(v_facts->>'nominal_cash_shortfall_minor')::numeric<>greatest(0,-(v_facts->>'minimum_cash_minor')::numeric)
   OR NOT((v_facts->>'horizon_start')::date<=(v_facts->>'minimum_headroom_date')::date
    AND(v_facts->>'minimum_headroom_date')::date<(v_facts->>'horizon_end_exclusive')::date
    AND(v_facts->>'horizon_end_exclusive')::date-(v_facts->>'horizon_start')::date BETWEEN 1 AND 30)
   OR NOT EXISTS(SELECT 1 FROM app.planning_plans p WHERE p.tenant_id=app.current_tenant_id()
    AND p.id=(v_facts->>'plan_id')::uuid AND p.owner_id=app.tenant_actor_id()
    AND p.currency=v_facts->>'currency' AND NOT EXISTS(
     SELECT 1 FROM jsonb_array_elements_text(v_refs) x(id) WHERE id<>p.id::text
      AND NOT EXISTS(SELECT 1 FROM app.planning_occurrences o WHERE o.tenant_id=p.tenant_id AND o.plan_id=p.id AND o.id::text=x.id)
      AND NOT EXISTS(SELECT 1 FROM app.balance_history b WHERE b.tenant_id=p.tenant_id AND b.id::text=x.id AND b.display_account_id=ANY(p.account_ids) AND b.source_current)))
  THEN RAISE EXCEPTION 'Invalid verified liquidity facts' USING ERRCODE='23514';END IF;
 END IF;
 SELECT * INTO r FROM app.insights WHERE tenant_id=app.current_tenant_id() AND key=p_content->>'key' FOR UPDATE;
 IF FOUND THEN
  IF r.scope_key<>p_scope OR r.workspace_ids<>p_ids OR r.account_ids<>p_accounts OR r.rule_id<>v_rule
   THEN RAISE EXCEPTION 'Insight identity conflict' USING ERRCODE='40001';END IF;
  IF r.content=p_content AND r.evidence_revision=p_evidence AND r.state<>'resolved' THEN RETURN app.insight_read(p_ids,p_accounts,r.id);END IF;
  v_changed=r.content->'facts' IS DISTINCT FROM v_facts OR CASE WHEN v_rule='potential_cash_shortfall' THEN
   (SELECT jsonb_agg(id ORDER BY id) FROM jsonb_array_elements_text(r.content->'evidence_refs') x(id)
    WHERE NOT EXISTS(SELECT 1 FROM app.balance_history b WHERE b.tenant_id=app.current_tenant_id() AND b.id::text=x.id))
   IS DISTINCT FROM
   (SELECT jsonb_agg(id ORDER BY id) FROM jsonb_array_elements_text(v_refs) x(id)
    WHERE NOT EXISTS(SELECT 1 FROM app.balance_history b WHERE b.tenant_id=app.current_tenant_id() AND b.id::text=x.id))
   ELSE r.content->'evidence_refs' IS DISTINCT FROM v_refs END;
  UPDATE app.insights SET content=p_content,facts_revision=p_content->>'facts_revision',evidence_revision=p_evidence,
   period_start=p_start,period_end_exclusive=p_end,
   state=CASE WHEN r.state='dismissed' AND NOT v_changed THEN 'dismissed' ELSE 'active' END,
   feedback=CASE WHEN v_changed THEN NULL ELSE r.feedback END,reviewed=CASE WHEN v_changed THEN false ELSE r.reviewed END,
   revision=revision+1,updated_at=clock_timestamp() WHERE id=r.id;
  PERFORM app.insight_record(r.id,'refreshed');
 ELSE
  IF(SELECT count(*) FROM app.insights WHERE tenant_id=app.current_tenant_id() AND scope_key=p_scope)>=100
  THEN RAISE EXCEPTION 'Insight lifecycle bound exceeded' USING ERRCODE='23514';END IF;
  INSERT INTO app.insights(tenant_id,workspace_ids,account_ids,scope_key,key,rule_id,revision,state,facts_revision,evidence_revision,period_start,period_end_exclusive,content)
  VALUES(app.current_tenant_id(),p_ids,p_accounts,p_scope,p_content->>'key',v_rule,1,'active',p_content->>'facts_revision',p_evidence,p_start,p_end,p_content) RETURNING * INTO r;
  PERFORM app.insight_record(r.id,'generated');
 END IF;
 RETURN app.insight_read(p_ids,p_accounts,r.id);
END $$;

CREATE FUNCTION app.insight_finish(p_ids uuid[],p_accounts uuid[],p_scope text,p_keys text[],p_start date,p_end date,p_evidence text) RETURNS integer
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE s jsonb;r record;v_count integer=0;BEGIN
 s=app.insight_scope(p_ids,p_accounts,p_start,p_end);
 IF p_evidence IS DISTINCT FROM s->>'evidence_revision' THEN RAISE EXCEPTION 'Insight evidence changed' USING ERRCODE='40001';END IF;
 IF p_keys IS NULL OR cardinality(p_keys)>100 OR array_position(p_keys,NULL) IS NOT NULL OR EXISTS(SELECT 1 FROM unnest(p_keys) x(k) WHERE k!~'^[a-f0-9]{64}$')
 THEN RAISE EXCEPTION 'Invalid insight reconciliation' USING ERRCODE='23514';END IF;
 FOR r IN SELECT id FROM app.insights WHERE tenant_id=app.current_tenant_id() AND scope_key=p_scope AND workspace_ids=p_ids AND account_ids=p_accounts
  AND state='active' AND NOT key=ANY(p_keys) ORDER BY id LIMIT 100 FOR UPDATE LOOP
  UPDATE app.insights SET state='resolved',revision=revision+1,updated_at=clock_timestamp() WHERE id=r.id;
  PERFORM app.insight_record(r.id,'resolved');v_count=v_count+1;
 END LOOP;
 RETURN v_count;
END $$;
"""


# Automatic provenance is private history metadata. It never pretends that the
# grant authorizer manually reviewed an automatic recalculation.
PROVENANCE_SQL = r"""
ALTER TABLE app.recurring_history ADD COLUMN executor_job_id uuid,ADD COLUMN executor_principal_id uuid,ADD COLUMN executor_claim_id uuid;
ALTER TABLE app.insight_history ADD COLUMN executor_job_id uuid,ADD COLUMN executor_principal_id uuid,ADD COLUMN executor_claim_id uuid;
ALTER TABLE app.recurring_history ADD CONSTRAINT recurring_executor_pair CHECK((executor_job_id IS NULL)=(executor_principal_id IS NULL) AND(executor_job_id IS NULL)=(executor_claim_id IS NULL)),
 ADD CONSTRAINT recurring_executor_actor CHECK(executor_job_id IS NULL OR actor_id IS NULL);
ALTER TABLE app.insight_history ADD CONSTRAINT insight_executor_pair CHECK((executor_job_id IS NULL)=(executor_principal_id IS NULL) AND(executor_job_id IS NULL)=(executor_claim_id IS NULL)),
 ADD CONSTRAINT insight_executor_actor CHECK(executor_job_id IS NULL OR actor_id IS NULL);
"""

AUTOMATIC_RECORD_SQL = r"""
CREATE OR REPLACE FUNCTION app.recurring_record(p_id uuid,p_reason text) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.recurring_series;executor jsonb;
BEGIN
 SELECT * INTO r FROM app.recurring_series WHERE id=p_id;
 IF session_user='fincopilot_analytics' THEN
  executor=worker.analytics_job_guard('automatic.recurring_record',jsonb_build_object('p_id',p_id,'p_reason',p_reason));
  IF executor->>'job_id' IS NULL OR executor->>'principal_id' IS NULL OR executor->>'claim_id' IS NULL THEN RAISE EXCEPTION 'Automatic executor denied' USING ERRCODE='42501';END IF;
 END IF;
 INSERT INTO app.recurring_history(tenant_id,series_id,workspace_id,revision,record,reason,actor_id,executor_job_id,executor_principal_id,executor_claim_id)
 VALUES(r.tenant_id,r.id,r.workspace_id,r.revision,to_jsonb(r)-'source_revision'-'evidence_revision'-'transaction_ids',p_reason,
  app.tenant_actor_id(),(executor->>'job_id')::uuid,(executor->>'principal_id')::uuid,(executor->>'claim_id')::uuid);
END $$;
CREATE OR REPLACE FUNCTION app.insight_record(p_id uuid,p_reason text) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.insights;executor jsonb;
BEGIN
 SELECT * INTO r FROM app.insights WHERE id=p_id;
 IF session_user='fincopilot_analytics' THEN
  executor=worker.analytics_job_guard('automatic.insight_record',jsonb_build_object('p_id',p_id,'p_reason',p_reason));
  IF executor->>'job_id' IS NULL OR executor->>'principal_id' IS NULL OR executor->>'claim_id' IS NULL THEN RAISE EXCEPTION 'Automatic executor denied' USING ERRCODE='42501';END IF;
 END IF;
 INSERT INTO app.insight_history(tenant_id,insight_id,workspace_ids,revision,record,reason,actor_id,executor_job_id,executor_principal_id,executor_claim_id)
 VALUES(r.tenant_id,r.id,r.workspace_ids,r.revision,to_jsonb(r)-'evidence_revision',p_reason,
  app.tenant_actor_id(),(executor->>'job_id')::uuid,(executor->>'principal_id')::uuid,(executor->>'claim_id')::uuid);
END $$;
"""

AUTOMATIC_COMMIT_SQL = r"""
CREATE OR REPLACE FUNCTION app.analytics_automatic_commit() RETURNS trigger
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF NEW.executor_job_id IS NOT NULL THEN
  PERFORM worker.analytics_job_commit_guard(NEW.executor_job_id,NEW.executor_principal_id,NEW.executor_claim_id);
 END IF;
 RETURN NEW;
END $$;
"""

_DEFINITIONS = tuple(FUNCTION_PATTERN.finditer(BASE_FUNCTIONS_SQL))
if len(_DEFINITIONS) != 42:
    raise RuntimeError("Incomplete fixed canonical analytics dependency inventory")
PREDECESSOR_SIGNATURES = tuple(
    item[1] + "(" + ",".join(kind for _, kind in _arguments(item[2])) + ")" for item in _DEFINITIONS
)
CANONICAL_SIGNATURES = tuple(
    ("analytics_" if item[1] in SCOPED_BOOLEAN_HELPERS else "")
    + item[1]
    + "("
    + ",".join(kind for _, kind in _arguments(item[2]))
    + ")"
    for item in _DEFINITIONS
)
CANONICAL_ARGUMENTS = {
    item[1]: tuple(key for key, _ in _arguments(item[2])) for item in _DEFINITIONS
}
CANONICAL_FUNCTION_SQL = "\n\n".join(_adapt(item) for item in _DEFINITIONS)
RESTORE_ANALYTICS_AUTHORITY_SQL = next(
    _adapt(item) for item in _DEFINITIONS if item[1] == "analytics_owner_authority"
)
RESTORE_CONTRIBUTION_SOURCE_SQL = next(
    _adapt(item) for item in _DEFINITIONS if item[1] == "contribution_source"
)
RESTORE_TRANSFER_SQL = next(_adapt(item) for item in _DEFINITIONS if item[1] == "transfer_guard")
RESTORE_ALL_FUNCTION_SQL = (
    CANONICAL_FUNCTION_SQL + "\n" + AUTOMATIC_RECORD_SQL + "\n" + AUTOMATIC_COMMIT_SQL
)

# Only functions directly invoked by the canonical automatic producer. Other
# transformed dependencies remain private or retain only their existing human
# caller ACL; SECURITY DEFINER calls resolve through the same fixed chain.
SERVICE_ENTRIES = frozenset(
    {
        "analytics_owner_authority",
        "attribution_snapshot",
        "taxonomy_snapshot",
        "analytics_history_evidence",
        "quality_lock",
        "contribution_batch_inputs",
        "recurring_hint",
        "recurring_snapshot",
        "recurring_put",
        "insight_scope",
        "insight_put",
        "insight_finish",
        "planning_plan_read",
        "planning_list",
    }
)


def _optional_role_sql(role: str, statement: str) -> str:
    if role not in {"fincopilot_analytics", "fincopilot_worker"}:
        raise RuntimeError("Unexpected optional analytics role")
    return (
        "DO $optional$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='"
        + role
        + "') THEN "
        + statement
        + " END IF;END $optional$;"
    )


RESTORE_ACL_SQL = (
    _optional_role_sql(
        "fincopilot_analytics", "GRANT USAGE ON SCHEMA app,worker TO fincopilot_analytics;"
    )
    + "\n"
    + "\n".join(
        f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC;"
        + (
            f"REVOKE ALL ON FUNCTION app.{signature} FROM fincopilot_app;"
            + _optional_role_sql(
                "fincopilot_worker",
                f"REVOKE ALL ON FUNCTION app.{signature} FROM fincopilot_worker;",
            )
            if signature.split("(", 1)[0]
            in {"analytics_" + name for name in SCOPED_BOOLEAN_HELPERS}
            else ""
        )
        + _optional_role_sql(
            "fincopilot_analytics",
            f"REVOKE ALL ON FUNCTION app.{signature} FROM fincopilot_analytics;"
            + (
                f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_analytics;"
                if signature.split("(", 1)[0] in SERVICE_ENTRIES
                else ""
            ),
        )
        for signature in CANONICAL_SIGNATURES
    )
)


def upgrade() -> None:
    # Every changed canonical function must already exist; no incomplete schema
    # may accidentally create a new default-PUBLIC entry point.
    for signature in (
        *PREDECESSOR_SIGNATURES,
        "recurring_record(uuid,text)",
        "insight_record(uuid,text)",
    ):
        op.execute("SELECT 'app." + signature + "'::regprocedure")
    for signature in (
        "analytics_job_guard(text,jsonb)",
        "analytics_job_commit_guard(uuid,uuid,uuid)",
    ):
        op.execute("SELECT 'worker." + signature + "'::regprocedure")
    op.execute(PROVENANCE_SQL)
    op.execute(RESTORE_ALL_FUNCTION_SQL)
    for table in ("recurring_history", "insight_history"):
        op.execute(
            f"CREATE CONSTRAINT TRIGGER analytics_automatic_commit AFTER INSERT ON app.{table} DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION app.analytics_automatic_commit()"
        )
    op.execute(RESTORE_ACL_SQL)
    op.execute(COLLECTOR_SQL)
    for signature in (
        *COLLECTOR_SIGNATURES,
        "analytics_job_validate_query(jsonb)",
        "analytics_job_reconciliation_current(uuid,uuid,text)",
        "analytics_job_contribution_inputs(uuid[],uuid[],uuid[],date,date,text)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION worker.{signature} FROM PUBLIC,fincopilot_app")
        op.execute(
            _optional_role_sql(
                "fincopilot_worker",
                f"REVOKE ALL ON FUNCTION worker.{signature} FROM fincopilot_worker;",
            )
        )
        op.execute(
            _optional_role_sql(
                "fincopilot_analytics",
                f"GRANT EXECUTE ON FUNCTION worker.{signature} TO fincopilot_analytics;",
            )
        )
    for signature in (
        "recurring_record(uuid,text)",
        "insight_record(uuid,text)",
        "analytics_automatic_commit()",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
        for role in ("fincopilot_worker", "fincopilot_analytics"):
            op.execute(
                _optional_role_sql(role, f"REVOKE ALL ON FUNCTION app.{signature} FROM {role};")
            )


def downgrade() -> None:
    raise RuntimeError(
        "Automatic execution provenance requires forward repair or protected restore"
    )


COLLECTOR_SIGNATURES = (
    "analytics_job_workspace_scope(uuid[])",
    "analytics_job_workspace_kinds(uuid[])",
    "analytics_job_accounts(uuid[],uuid[],text)",
    "analytics_job_transaction_detail(uuid[],uuid)",
    "analytics_job_owner_headers(uuid[],uuid[],uuid,integer)",
    "analytics_job_quality_accounts(uuid[],uuid[],text)",
    "analytics_job_quality_records(uuid[],uuid[])",
    "analytics_job_enrichment_metadata(uuid,integer)",
    "analytics_job_cash_accounts(uuid[])",
    "analytics_job_balance_observations(uuid,uuid,uuid,timestamptz,timestamptz,text)",
    "analytics_job_balance_choice(uuid)",
    "analytics_job_balance_route(uuid)",
    "analytics_job_balance_source_control(uuid)",
    "analytics_job_liquidity_accounts(uuid[])",
    "analytics_job_liquidity_observation_source(uuid,uuid)",
)

COLLECTOR_SQL = r"""
CREATE FUNCTION worker.analytics_job_workspace_scope(p_ids uuid[]) RETURNS TABLE(id uuid)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('workspace_scope',jsonb_build_object('ids',p_ids));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 
 RETURN QUERY SELECT w.id FROM app.workspaces w JOIN app.memberships m ON(m.tenant_id,m.workspace_id)=(w.tenant_id,w.id) WHERE w.tenant_id=v_tenant AND w.owner_user_id=v_subject AND m.user_id=v_subject AND m.role='Owner' AND w.id=ANY(p_ids) ORDER BY w.id LIMIT 101;
END $$;

CREATE FUNCTION worker.analytics_job_workspace_kinds(p_ids uuid[]) RETURNS TABLE(id uuid,type text)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('workspace_kinds',jsonb_build_object('ids',p_ids));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 
 RETURN QUERY SELECT w.id,w.type::text FROM app.workspaces w WHERE w.tenant_id=v_tenant AND w.id=ANY(p_ids) ORDER BY w.id;
END $$;

CREATE FUNCTION worker.analytics_job_accounts(p_ids uuid[],p_accounts uuid[],p_currency text) RETURNS TABLE(id uuid,connection_id uuid,source_workspace_id uuid,external_id text,name text,currency text,currency_exponent integer,account_type text,ownership text,usage text,provider text)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('accounts',jsonb_build_object('ids',p_ids,'accounts',p_accounts,'currency',p_currency));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 
 RETURN QUERY SELECT a.id,a.connection_id,a.source_workspace_id,a.external_id::text,a.name::text,a.currency::text,a.currency_exponent::integer,a.account_type::text,a.ownership::text,a.usage::text,a.provider::text FROM app.accounts a WHERE a.tenant_id=v_tenant AND a.source_workspace_id=ANY(p_ids) AND(v_scope->'account_ids') ? a.id::text AND(p_accounts IS NULL OR a.id=ANY(p_accounts)) AND(p_currency IS NULL OR a.currency=p_currency) AND a.id NOT IN(SELECT app.reconciliation_excluded(v_tenant,p_ids,'account')) ORDER BY a.id LIMIT 101;
END $$;

CREATE FUNCTION worker.analytics_job_transaction_detail(p_ids uuid[],p_id uuid) RETURNS TABLE(id uuid,tenant_id uuid,account_id uuid,source_workspace_id uuid,external_id text,source_revision integer,allocation_revision integer,classification_revision integer,allocation_state text,currency text,currency_exponent integer,source_amount_minor bigint,source_sign text,transaction_date date,status text,merchant_name text,provider_category text,classification_data jsonb,allocation_data jsonb)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('transaction_detail',jsonb_build_object('ids',p_ids,'id',p_id));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 
 RETURN QUERY SELECT t.id,t.tenant_id,t.account_id,t.source_workspace_id,t.external_id::text,t.source_revision,t.allocation_revision,t.classification_revision,t.allocation_state::text,t.currency::text,t.currency_exponent::integer,v.source_amount_minor,v.source_sign::text,v.transaction_date,v.status::text,v.merchant_name::text,v.provider_category::text,
  (SELECT jsonb_build_object('id',c.id,'revision',c.revision,'source_revision',c.source_revision,
    'purpose',c.purpose,'category',c.category,'economic_type',c.economic_type,'tax_review_status',c.tax_review_status,
    'provenance',c.provenance,'confidence',c.confidence::text,'model_version',c.model_version,'review_status',c.review_status)
   FROM app.classifications c WHERE c.tenant_id=t.tenant_id AND c.id=t.effective_classification_id) AS classification_data,
  (SELECT jsonb_build_object('id',s.id,'revision',s.revision,'source_revision',s.source_revision,'entries',
    (SELECT jsonb_agg(jsonb_build_object('workspace_id',p.workspace_id,'purpose',p.purpose,'amount',
      jsonb_build_object('amount_minor',p.amount_minor::text,'currency',p.currency,'currency_exponent',p.currency_exponent)) ORDER BY p.ordinal)
     FROM app.transaction_allocations p WHERE p.tenant_id=s.tenant_id AND p.set_id=s.id))
   FROM app.allocation_sets s WHERE s.tenant_id=t.tenant_id AND s.id=t.active_allocation_set_id) AS allocation_data
FROM app.transactions t JOIN app.transaction_versions v ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision
WHERE t.tenant_id=v_tenant AND t.id=p_id AND t.source_workspace_id=ANY(CAST(p_ids AS uuid[]));
END $$;

CREATE FUNCTION worker.analytics_job_owner_headers(p_workspaces uuid[],p_accounts uuid[],p_cursor uuid,p_limit integer) RETURNS TABLE(id uuid,tenant_id uuid,account_id uuid,source_workspace_id uuid,source_revision integer,classification_revision integer,allocation_revision integer,allocation_state text,current_version_id uuid,transaction_date date,status text,currency text,currency_exponent integer)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('owner_headers',jsonb_build_object('workspaces',p_workspaces,'accounts',p_accounts,'cursor',p_cursor,'limit',p_limit));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 
 RETURN QUERY WITH headers AS MATERIALIZED(
 SELECT t.id,t.tenant_id,t.account_id,t.source_workspace_id,t.source_revision,t.classification_revision,t.allocation_revision,t.allocation_state::text
 FROM app.transactions t WHERE t.tenant_id=v_tenant AND t.source_workspace_id=ANY(p_workspaces) AND t.account_id=ANY(p_accounts)
 AND(p_cursor IS NULL OR t.id>p_cursor) AND t.id NOT IN(SELECT app.reconciliation_excluded(v_tenant,p_workspaces,'transaction')) ORDER BY t.id LIMIT p_limit)
 SELECT h.*,v.transaction_id,v.transaction_date,v.status::text,v.currency::text,v.currency_exponent::integer FROM headers h LEFT JOIN LATERAL(
 SELECT x.transaction_id,x.transaction_date,x.status,x.currency,x.currency_exponent FROM app.transaction_versions x WHERE x.tenant_id=h.tenant_id AND x.transaction_id=h.id AND x.revision=h.source_revision AND x.source_workspace_id=h.source_workspace_id OFFSET 0) v ON true ORDER BY h.id;
END $$;

CREATE FUNCTION worker.analytics_job_quality_accounts(p_workspaces uuid[],p_selected_accounts uuid[],p_currency text) RETURNS TABLE(id uuid,provider text,currency text,currency_exponent integer,source_workspace_id uuid,account_type text,balance_present boolean,available_known boolean,observed_at timestamptz,binding_id uuid,timestamp_source text,timestamp_precision text,balance_observation_id uuid,connectivity text,control text,upstream_authorization text,sync_state text)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('quality_accounts',jsonb_build_object('workspaces',p_workspaces,'selected_accounts',p_selected_accounts,'currency',p_currency));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 
 RETURN QUERY SELECT a.id,a.provider::text,a.currency::text,a.currency_exponent::integer,a.source_workspace_id,a.account_type::text,
 b.current_minor IS NOT NULL AS balance_present,b.available_minor IS NOT NULL AS available_known,b.observed_at,b.binding_id,
 b.timestamp_source,b.timestamp_precision,b.id AS balance_observation_id,
 COALESCE(l.connectivity,'unknown') AS connectivity,COALESCE(l.control,'enabled') AS control,
 COALESCE(l.source_authorization,'unknown') AS upstream_authorization,
 r.status::text AS sync_state
FROM app.accounts a
LEFT JOIN LATERAL (
 SELECT h.id,h.current_minor,h.available_minor,h.observed_at,h.binding_id,h.timestamp_source,h.timestamp_precision
 FROM app.balance_history h WHERE h.tenant_id=a.tenant_id AND h.display_account_id=a.id
 AND h.source_workspace_id=a.source_workspace_id AND h.source_current
 ORDER BY h.observed_at DESC NULLS LAST,h.recorded_at DESC,h.id DESC LIMIT 1
) b ON true
LEFT JOIN app.connection_lifecycle l ON l.tenant_id=a.tenant_id AND l.connection_id=a.connection_id
LEFT JOIN LATERAL (
 SELECT s.status FROM app.sync_runs s JOIN app.provider_source_bindings x
 ON x.tenant_id=s.tenant_id AND x.id=s.binding_id
 WHERE s.tenant_id=a.tenant_id AND s.workspace_id=a.source_workspace_id AND x.connection_id=a.connection_id
 ORDER BY COALESCE(s.started_at,s.finished_at) DESC NULLS LAST,s.id DESC LIMIT 1
) r ON true
WHERE a.tenant_id=v_tenant AND a.source_workspace_id=ANY(CAST(p_workspaces AS uuid[]))
AND a.id NOT IN (SELECT app.reconciliation_excluded(v_tenant,CAST(p_workspaces AS uuid[]),'account'))
AND(v_scope->'account_ids') ? a.id::text AND(p_selected_accounts IS NULL OR a.id=ANY(p_selected_accounts)) AND(p_currency IS NULL OR a.currency=p_currency) ORDER BY a.id LIMIT 26;
END $$;

CREATE FUNCTION worker.analytics_job_quality_records(p_workspaces uuid[],p_accounts uuid[]) RETURNS TABLE(id uuid,account_id uuid,source_revision integer,classification_revision integer,allocation_revision integer,allocation_state text,transaction_date date,recorded_at timestamptz,status text)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('quality_records',jsonb_build_object('workspaces',p_workspaces,'accounts',p_accounts));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 
 RETURN QUERY WITH headers AS MATERIALIZED (
 SELECT t.id,t.tenant_id,t.account_id,t.source_workspace_id,t.source_revision,t.classification_revision,t.allocation_revision,t.allocation_state FROM app.transactions t
 WHERE t.tenant_id=v_tenant AND t.account_id=ANY(CAST(p_accounts AS uuid[]))
  AND t.source_workspace_id=ANY(CAST(p_workspaces AS uuid[]))
  AND t.id NOT IN (SELECT app.reconciliation_excluded(v_tenant,CAST(p_workspaces AS uuid[]),'transaction'))
 ORDER BY t.id LIMIT 101
)
SELECT t.id,t.account_id,t.source_revision,t.classification_revision,t.allocation_revision,
 t.allocation_state::text,v.transaction_date,v.recorded_at,v.status
FROM headers t JOIN LATERAL (
 SELECT v.transaction_date,v.recorded_at,v.status FROM app.transaction_versions v
 WHERE v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision
  AND v.source_workspace_id=t.source_workspace_id OFFSET 0
) v ON true ORDER BY t.id;
END $$;

CREATE FUNCTION worker.analytics_job_enrichment_metadata(p_target uuid,p_revision integer) RETURNS TABLE(status text,observed_at timestamptz,retrieved_at timestamptz)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('enrichment_metadata',jsonb_build_object('target',p_target,'revision',p_revision));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 PERFORM app.taxonomy_snapshot(p_target);
 RETURN QUERY SELECT o.status::text,o.observed_at,o.retrieved_at FROM app.transaction_enrichments o
WHERE o.tenant_id=v_tenant AND COALESCE(o.canonical_transaction_id,o.transaction_id)=p_target
 AND COALESCE(o.canonical_revision,o.source_revision)=p_revision
 AND o.route_revision=(SELECT max(r.revision) FROM app.provider_route_revisions r
  WHERE r.tenant_id=o.tenant_id AND r.account_id=o.account_id)
ORDER BY o.result_revision DESC,o.recorded_at DESC,o.id DESC LIMIT 1;
END $$;

CREATE FUNCTION worker.analytics_job_cash_accounts(p_ids uuid[]) RETURNS TABLE(id uuid)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('cash_accounts',jsonb_build_object('ids',p_ids));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 
 RETURN QUERY SELECT a.id FROM app.accounts a WHERE a.tenant_id=v_tenant AND a.id=ANY(p_ids) AND a.account_type IN('checking','savings') ORDER BY a.id;
END $$;

CREATE FUNCTION worker.analytics_job_balance_observations(p_account uuid,p_source uuid,p_binding uuid,p_start timestamptz,p_end timestamptz,p_mode text) RETURNS TABLE(id uuid,account_id uuid,binding_id uuid,source_workspace_id uuid,currency text,currency_exponent integer,account_type text,current_minor text,available_minor text,observed_at timestamptz,recorded_at timestamptz,timestamp_source text,timestamp_precision text,rule_version text)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('balance_observations',jsonb_build_object('account',p_account,'source',p_source,'binding',p_binding,'start',p_start,'end',p_end,'mode',p_mode));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 IF p_mode IS NULL OR p_mode NOT IN('latest','range','at_start','at_end') THEN RAISE EXCEPTION 'Invalid closed balance projection' USING ERRCODE='23514';END IF;
 RETURN QUERY SELECT b.id,b.account_id,b.binding_id,b.source_workspace_id,b.currency::text,b.currency_exponent::integer,b.account_type::text,b.current_minor::text,b.available_minor::text,b.observed_at,b.recorded_at,b.timestamp_source::text,b.timestamp_precision::text,
 CASE WHEN b.binding_id IS NOT NULL AND b.source_proof IS NOT NULL AND b.raw_values IS NOT NULL AND b.rule_version='balance-v1' THEN 'balance-v1' END
 FROM app.balance_history b WHERE b.tenant_id=v_tenant AND b.display_account_id=p_account AND b.source_current
 AND(p_mode='latest' OR(b.account_id=p_source AND b.binding_id IS NOT DISTINCT FROM p_binding AND((p_mode='range' AND b.observed_at>=p_start AND b.observed_at<p_end) OR(p_mode='at_start' AND b.observed_at<=p_start) OR(p_mode='at_end' AND b.observed_at<=p_end))))
 ORDER BY b.observed_at DESC NULLS LAST,b.recorded_at DESC,b.id DESC LIMIT CASE WHEN p_mode='range' THEN 101 ELSE 1 END;
END $$;

CREATE FUNCTION worker.analytics_job_balance_choice(p_account uuid) RETURNS TABLE(id uuid,revision integer,source_account_id uuid,binding_id uuid)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('balance_choice',jsonb_build_object('account',p_account));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 
 RETURN QUERY SELECT b.id,b.revision,b.source_account_id,b.binding_id FROM app.balance_source_choices b WHERE b.tenant_id=v_tenant AND b.account_id=p_account ORDER BY b.revision DESC LIMIT 1;
END $$;

CREATE FUNCTION worker.analytics_job_balance_route(p_account uuid) RETURNS TABLE(revision integer,balances_binding_id uuid)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('balance_route',jsonb_build_object('account',p_account));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 
 RETURN QUERY SELECT r.revision,r.balances_binding_id FROM app.provider_route_revisions r WHERE r.tenant_id=v_tenant AND r.account_id=p_account ORDER BY r.revision DESC LIMIT 1;
END $$;

CREATE FUNCTION worker.analytics_job_balance_source_control(p_source uuid) RETURNS TABLE(control text,authorization text,connectivity text)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('balance_source_control',jsonb_build_object('source',p_source));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 
 RETURN QUERY SELECT COALESCE(l.control,'enabled')::text,COALESCE(l.source_authorization,'unknown')::text,COALESCE(l.connectivity,'unknown')::text FROM app.accounts a LEFT JOIN app.connection_lifecycle l ON l.tenant_id=a.tenant_id AND l.connection_id=a.connection_id WHERE a.tenant_id=v_tenant AND a.id=p_source;
END $$;

CREATE FUNCTION worker.analytics_job_liquidity_accounts(p_accounts uuid[]) RETURNS TABLE(id uuid,connection_id uuid,source_workspace_id uuid,external_id text,name text,currency text,currency_exponent integer,account_type text,ownership text,usage text,provider text,context_kind text,source_environment text)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('liquidity_accounts',jsonb_build_object('accounts',p_accounts));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 
 RETURN QUERY SELECT a.id,a.connection_id,a.source_workspace_id,a.external_id::text,a.name::text,a.currency::text,a.currency_exponent::integer,a.account_type::text,a.ownership::text,a.usage::text,a.provider::text,w.type::text,n.environment::text FROM app.accounts a JOIN app.workspaces w ON(w.tenant_id,w.id)=(a.tenant_id,a.source_workspace_id) JOIN app.connections c ON(c.tenant_id,c.id)=(a.tenant_id,a.connection_id) JOIN app.provider_namespaces n ON(n.tenant_id,n.id)=(c.tenant_id,c.provider_namespace_id) WHERE a.tenant_id=v_tenant AND a.id=ANY(p_accounts) ORDER BY a.id LIMIT 26;
END $$;

CREATE FUNCTION worker.analytics_job_liquidity_observation_source(p_id uuid,p_account uuid) RETURNS TABLE(account_id uuid,binding_id uuid,provider text,environment text)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_scope jsonb;v_tenant uuid;v_subject uuid;
BEGIN
 v_scope=worker.analytics_job_guard('liquidity_observation_source',jsonb_build_object('id',p_id,'account',p_account));
 v_tenant=(v_scope->>'tenant_id')::uuid;v_subject=(v_scope->>'subject_id')::uuid;
 
 RETURN QUERY SELECT b.account_id,b.binding_id,a.provider::text,n.environment::text FROM app.balance_history b JOIN app.accounts a ON(a.tenant_id,a.id)=(b.tenant_id,b.account_id) JOIN app.connections c ON(c.tenant_id,c.id)=(a.tenant_id,a.connection_id) JOIN app.provider_namespaces n ON(n.tenant_id,n.id)=(c.tenant_id,c.provider_namespace_id) WHERE b.tenant_id=v_tenant AND b.id=p_id AND b.display_account_id=p_account AND b.source_current LIMIT 1;
END $$;

CREATE FUNCTION worker.analytics_job_validate_query(p_query jsonb) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN PERFORM worker.analytics_job_guard('selection',jsonb_build_object('query',p_query));END $$;
"""

COLLECTOR_SQL += r"""
CREATE FUNCTION worker.analytics_job_reconciliation_current(p_tenant uuid,p_id uuid,p_kind text) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 PERFORM worker.analytics_job_guard('function.reconciliation_current',jsonb_build_object('p_tenant',p_tenant,'p_id',p_id,'p_kind',p_kind));
 RETURN app.analytics_reconciliation_current(p_tenant,p_id,p_kind);
END $$;
CREATE FUNCTION worker.analytics_job_contribution_inputs(p_ids uuid[],p_accounts uuid[],p_transactions uuid[],p_start date,p_end date,p_currency text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 PERFORM worker.analytics_job_guard('direct.contribution_inputs',jsonb_build_object('p_ids',p_ids,'p_accounts',p_accounts,'p_transactions',p_transactions,'p_start',p_start,'p_end',p_end,'p_currency',p_currency));
 RETURN app.contribution_inputs(p_ids,p_accounts,p_transactions,p_start,p_end,p_currency);
END $$;
"""
