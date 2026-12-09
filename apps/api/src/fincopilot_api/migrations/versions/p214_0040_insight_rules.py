"""Scoped insight lifecycle; canonical facts and protected decisions stay separate."""

from alembic import op

revision = "p214_0040"
down_revision = "p211_0039"
branch_labels = None
depends_on = None

PRIVATE = ("insight_record(uuid,text)", "insight_source_delete()")
PUBLIC = (
    "insight_scope(uuid[],uuid[],date,date)",
    "insight_put(uuid[],uuid[],date,date,text,jsonb,text)",
    "insight_finish(uuid[],uuid[],text,text[],date,date,text)",
    "insight_read(uuid[],uuid[],uuid)",
    "insight_dismiss(uuid[],uuid[],uuid,jsonb)",
    "insight_feedback(uuid[],uuid[],uuid,jsonb)",
    "insight_list(uuid[],uuid[],text,integer,uuid)",
    "insight_history(uuid[],uuid[],uuid,integer,integer)",
)


def upgrade() -> None:
    op.execute(SCHEMA)
    for table in ("insights", "insight_history", "insight_requests"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
    op.execute(FUNCTIONS)
    op.execute(PRIVACY)
    op.execute(RESET)
    for signature in PRIVATE + PUBLIC:
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
        op.execute(
            "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN "
            + f"REVOKE ALL ON FUNCTION app.{signature} FROM fincopilot_worker; END IF;END $$"
        )
    for signature in PUBLIC:
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Insight suppression history requires forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.insights(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,
 workspace_ids uuid[] NOT NULL CHECK(cardinality(workspace_ids) BETWEEN 1 AND 100),
 account_ids uuid[] NOT NULL CHECK(cardinality(account_ids) BETWEEN 1 AND 25),
 scope_key text NOT NULL CHECK(scope_key ~ '^[a-f0-9]{64}$'),key text NOT NULL CHECK(key ~ '^[a-f0-9]{64}$'),
 rule_id text NOT NULL CHECK(rule_id IN('recurring_price_increase','recurring_payment_discovered','category_spend_increase','data_quality_issue','upcoming_confirmed_commitment','unusual_transaction','income_pattern_changed','unresolved_money_movement','account_usage_mismatch')),
 revision integer NOT NULL CHECK(revision BETWEEN 1 AND 2147483646),
 state text NOT NULL CHECK(state IN('active','dismissed','resolved')),
 feedback text CHECK(feedback IN('helpful','not_helpful')),reviewed boolean NOT NULL DEFAULT false,
 facts_revision text NOT NULL CHECK(facts_revision ~ '^[a-f0-9]{64}$'),
 evidence_revision text NOT NULL CHECK(evidence_revision ~ '^[a-f0-9]{64}$'),
 period_start date NOT NULL,period_end_exclusive date NOT NULL CHECK(period_end_exclusive>period_start AND period_end_exclusive-period_start<=7320),
 content jsonb NOT NULL CHECK(jsonb_typeof(content)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,id),UNIQUE(tenant_id,key),
 FOREIGN KEY(tenant_id) REFERENCES app.tenants(id) ON DELETE CASCADE
);
CREATE INDEX insight_scope_page ON app.insights(tenant_id,scope_key,id);
CREATE INDEX insight_workspace ON app.insights USING gin(workspace_ids);
CREATE INDEX insight_account ON app.insights USING gin(account_ids);
CREATE TABLE app.insight_history(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,insight_id uuid NOT NULL,
 workspace_ids uuid[] NOT NULL,revision integer NOT NULL,record jsonb NOT NULL,
 reason text NOT NULL CHECK(reason IN('generated','refreshed','dismissed','resolved','feedback')),
 actor_id uuid,recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),UNIQUE(tenant_id,insight_id,revision),
 FOREIGN KEY(tenant_id,insight_id) REFERENCES app.insights(tenant_id,id) ON DELETE CASCADE
);
CREATE INDEX insight_history_parent ON app.insight_history(tenant_id,insight_id,revision);
CREATE INDEX insight_history_workspace ON app.insight_history USING gin(workspace_ids);
CREATE TABLE app.insight_requests(
 tenant_id uuid NOT NULL,request_id uuid NOT NULL,insight_id uuid NOT NULL,workspace_ids uuid[] NOT NULL,
 actor_id uuid NOT NULL,digest text NOT NULL,PRIMARY KEY(tenant_id,request_id),
 FOREIGN KEY(tenant_id,insight_id) REFERENCES app.insights(tenant_id,id) ON DELETE CASCADE
);
CREATE INDEX insight_requests_parent ON app.insight_requests(tenant_id,insight_id,request_id);
CREATE INDEX insight_requests_workspace ON app.insight_requests USING gin(workspace_ids);
CREATE TRIGGER insight_history_immutable BEFORE UPDATE ON app.insight_history FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();
CREATE TRIGGER insight_requests_immutable BEFORE UPDATE ON app.insight_requests FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();
"""

FUNCTIONS = r"""
CREATE FUNCTION app.insight_source_delete() RETURNS trigger
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF TG_TABLE_NAME='accounts' THEN DELETE FROM app.insights WHERE tenant_id=OLD.tenant_id AND OLD.id=ANY(account_ids);
 ELSIF TG_TABLE_NAME='workspaces' THEN DELETE FROM app.insights WHERE tenant_id=OLD.tenant_id AND OLD.id=ANY(workspace_ids);
 ELSE RAISE EXCEPTION 'Invalid insight source trigger' USING ERRCODE='42501';END IF;
 RETURN OLD;
END $$;
CREATE TRIGGER insight_account_delete BEFORE DELETE ON app.accounts FOR EACH ROW EXECUTE FUNCTION app.insight_source_delete();
CREATE TRIGGER insight_workspace_delete BEFORE DELETE ON app.workspaces FOR EACH ROW EXECUTE FUNCTION app.insight_source_delete();

CREATE FUNCTION app.insight_scope(p_ids uuid[],p_accounts uuid[],p_start date,p_end date) RETURNS jsonb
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

CREATE FUNCTION app.insight_record(p_id uuid,p_reason text) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.insights;BEGIN
 SELECT * INTO r FROM app.insights WHERE id=p_id;
 INSERT INTO app.insight_history(tenant_id,insight_id,workspace_ids,revision,record,reason,actor_id)
 VALUES(r.tenant_id,r.id,r.workspace_ids,r.revision,to_jsonb(r)-'evidence_revision',p_reason,app.tenant_actor_id());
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

CREATE FUNCTION app.insight_put(p_ids uuid[],p_accounts uuid[],p_start date,p_end date,p_scope text,p_content jsonb,p_evidence text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE s jsonb;r app.insights;v_rule text;v_refs jsonb;v_field text;v_facts jsonb;v_changed boolean;v_fields text[];
BEGIN
 s=app.insight_scope(p_ids,p_accounts,p_start,p_end);
 IF p_evidence IS DISTINCT FROM s->>'evidence_revision' THEN RAISE EXCEPTION 'Insight evidence changed' USING ERRCODE='40001';END IF;
 v_rule=p_content->>'rule_id';v_refs=p_content->'evidence_refs';v_facts=p_content->'facts';
 IF p_scope IS NULL OR p_scope!~'^[a-f0-9]{64}$' OR jsonb_typeof(p_content) IS DISTINCT FROM 'object'
  OR p_content->>'key' IS NULL OR p_content->>'key'!~'^[a-f0-9]{64}$'
  OR p_content->>'facts_revision' IS NULL OR p_content->>'facts_revision'!~'^[a-f0-9]{64}$'
  OR v_rule IS NULL OR v_rule NOT IN('recurring_price_increase','recurring_payment_discovered','category_spend_increase','data_quality_issue','upcoming_confirmed_commitment','unusual_transaction','income_pattern_changed','unresolved_money_movement','account_usage_mismatch')
  OR p_content->>'rule_version' IS DISTINCT FROM 'insight-rules-v1'
  OR p_content->>'title_key' IS DISTINCT FROM v_rule||'.title' OR p_content->>'body_key' IS DISTINCT FROM v_rule||'.body'
  OR p_content->>'priority' IS DISTINCT FROM(CASE WHEN v_rule='data_quality_issue' THEN 'data_integrity' ELSE 'informational' END)
  OR jsonb_typeof(v_facts) IS DISTINCT FROM 'object' OR jsonb_typeof(v_refs) IS DISTINCT FROM 'array'
  OR jsonb_array_length(v_refs)>100 OR length(p_content::text)>16000
  OR p_content->>'evaluated_at' IS NULL OR p_content->>'evaluated_at'!~'(Z|[+-][0-9]{2}:[0-9]{2})$'
  OR EXISTS(SELECT 1 FROM jsonb_object_keys(p_content) x(k) WHERE k<>ALL(ARRAY['key','rule_id','rule_version','title_key','body_key','priority','facts','evidence_refs','facts_revision','profile_revision','policy_revision','evaluated_at']))
  OR EXISTS(SELECT 1 FROM jsonb_each(v_facts) x(k,v) WHERE jsonb_typeof(v)<>'string' OR length(v#>>'{}') NOT BETWEEN 1 AND 600)
 THEN RAISE EXCEPTION 'Invalid closed insight content' USING ERRCODE='23514';END IF;
 v_fields=CASE v_rule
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
  OR EXISTS(SELECT 1 FROM jsonb_array_elements_text(v_refs) x(id) WHERE NOT(s->'source_ids') ? id)
  OR(v_rule='data_quality_issue' AND jsonb_array_length(v_refs)<>0)
  OR(v_rule<>'data_quality_issue' AND jsonb_array_length(v_refs)=0)
  OR(v_rule='upcoming_confirmed_commitment' AND(jsonb_array_length(v_refs)<>1 OR NOT(s->'occurrence_ids') ?(v_facts->>'occurrence_id') OR v_refs->>0 IS DISTINCT FROM v_facts->>'occurrence_id'))
  OR(v_rule NOT IN('data_quality_issue','upcoming_confirmed_commitment') AND EXISTS(SELECT 1 FROM jsonb_array_elements_text(v_refs) x(id) WHERE(s->'occurrence_ids') ? id))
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
 SELECT * INTO r FROM app.insights WHERE tenant_id=app.current_tenant_id() AND key=p_content->>'key' FOR UPDATE;
 IF FOUND THEN
  IF r.scope_key<>p_scope OR r.workspace_ids<>p_ids OR r.account_ids<>p_accounts OR r.rule_id<>v_rule
   THEN RAISE EXCEPTION 'Insight identity conflict' USING ERRCODE='40001';END IF;
  IF r.content=p_content AND r.evidence_revision=p_evidence AND r.state<>'resolved' THEN RETURN app.insight_read(p_ids,p_accounts,r.id);END IF;
  v_changed=r.content->'facts' IS DISTINCT FROM v_facts OR r.content->'evidence_refs' IS DISTINCT FROM v_refs;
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

CREATE FUNCTION app.insight_dismiss(p_ids uuid[],p_accounts uuid[],p_id uuid,p_decision jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_view jsonb;r app.insights;receipt app.insight_requests;v_request uuid;v_digest text;BEGIN
 v_view=app.insight_read(p_ids,p_accounts,p_id);
 IF jsonb_typeof(p_decision) IS DISTINCT FROM 'object' OR p_decision->>'confirmed' IS DISTINCT FROM 'true'
  OR p_decision->>'expected_revision' IS NULL OR p_decision->>'expected_revision'!~'^[1-9][0-9]{0,9}$'
  OR p_decision->>'evidence_revision' IS DISTINCT FROM v_view->>'current_evidence_revision'
 THEN RAISE EXCEPTION 'Insight review changed or invalid' USING ERRCODE='40001';END IF;
 v_request=(p_decision->>'request_id')::uuid;IF v_request IS NULL THEN RAISE EXCEPTION 'Request identity required' USING ERRCODE='23514';END IF;
 v_digest=encode(sha256(convert_to(jsonb_build_array(p_id,p_decision,app.tenant_actor_id())::text,'UTF8')),'hex');
 SELECT * INTO receipt FROM app.insight_requests WHERE tenant_id=app.current_tenant_id() AND request_id=v_request;
 IF FOUND THEN
  IF receipt.insight_id<>p_id OR receipt.actor_id<>app.tenant_actor_id() OR receipt.digest<>v_digest THEN RAISE EXCEPTION 'Insight request conflict' USING ERRCODE='40001';END IF;
  RETURN app.insight_read(p_ids,p_accounts,p_id);
 END IF;
 SELECT * INTO r FROM app.insights WHERE tenant_id=app.current_tenant_id() AND id=p_id FOR UPDATE;
 IF r.revision<>(p_decision->>'expected_revision')::bigint THEN RAISE EXCEPTION 'Insight revision changed' USING ERRCODE='40001';END IF;
 IF r.state<>'dismissed' THEN
  UPDATE app.insights SET state='dismissed',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;
  PERFORM app.insight_record(p_id,'dismissed');
 END IF;
 INSERT INTO app.insight_requests VALUES(r.tenant_id,v_request,r.id,r.workspace_ids,app.tenant_actor_id(),v_digest);
 RETURN app.insight_read(p_ids,p_accounts,p_id);
END $$;

CREATE FUNCTION app.insight_feedback(p_ids uuid[],p_accounts uuid[],p_id uuid,p_decision jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_feedback_view jsonb;r app.insights;receipt app.insight_requests;request uuid;signature text;action text;
BEGIN
 v_feedback_view=app.insight_read(p_ids,p_accounts,p_id);action=p_decision->>'action';
 IF jsonb_typeof(p_decision) IS DISTINCT FROM 'object' OR p_decision->>'confirmed' IS DISTINCT FROM 'true'
  OR action IS NULL OR action NOT IN('helpful','not_helpful','reviewed')
  OR p_decision->>'expected_revision' IS NULL OR p_decision->>'expected_revision'!~'^[1-9][0-9]{0,9}$'
  OR p_decision->>'evidence_revision' IS DISTINCT FROM v_feedback_view->>'current_evidence_revision'
  OR EXISTS(SELECT 1 FROM jsonb_object_keys(p_decision) x(k) WHERE k<>ALL(ARRAY['action','confirmed','expected_revision','evidence_revision','request_id']))
 THEN RAISE EXCEPTION 'Insight feedback changed or invalid' USING ERRCODE='40001';END IF;
 request=(p_decision->>'request_id')::uuid;IF request IS NULL THEN RAISE EXCEPTION 'Request identity required' USING ERRCODE='23514';END IF;
 signature=encode(sha256(convert_to(jsonb_build_array('feedback',p_id,p_decision,app.tenant_actor_id())::text,'UTF8')),'hex');
 SELECT * INTO receipt FROM app.insight_requests WHERE tenant_id=app.current_tenant_id() AND request_id=request;
 IF FOUND THEN
  IF receipt.insight_id<>p_id OR receipt.actor_id<>app.tenant_actor_id() OR receipt.digest<>signature THEN RAISE EXCEPTION 'Insight request conflict' USING ERRCODE='40001';END IF;
  RETURN app.insight_read(p_ids,p_accounts,p_id);
 END IF;
 SELECT * INTO r FROM app.insights WHERE tenant_id=app.current_tenant_id() AND id=p_id FOR UPDATE;
 IF r.revision<>(p_decision->>'expected_revision')::bigint THEN RAISE EXCEPTION 'Insight revision changed' USING ERRCODE='40001';END IF;
 UPDATE app.insights SET feedback=CASE WHEN action='reviewed' THEN feedback ELSE action END,
  reviewed=reviewed OR action='reviewed',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;
 PERFORM app.insight_record(p_id,'feedback');
 INSERT INTO app.insight_requests VALUES(r.tenant_id,request,r.id,r.workspace_ids,app.tenant_actor_id(),signature);
 RETURN app.insight_read(p_ids,p_accounts,p_id);
END $$;

CREATE FUNCTION app.insight_list(p_ids uuid[],p_accounts uuid[],p_scope text,p_limit integer,p_cursor uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r record;items jsonb='[]';last_id uuid;more boolean=false;BEGIN
 PERFORM app.analytics_owner_authority(p_ids);
 IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 25 THEN RAISE EXCEPTION 'Invalid insight page' USING ERRCODE='23514';END IF;
 FOR r IN SELECT id FROM app.insights WHERE tenant_id=app.current_tenant_id() AND scope_key=p_scope AND workspace_ids<@p_ids AND account_ids<@p_accounts
  AND(p_cursor IS NULL OR id>p_cursor) ORDER BY id LIMIT p_limit+1 LOOP
  IF jsonb_array_length(items)=p_limit THEN more=true;EXIT;END IF;
  items=items||jsonb_build_array(app.insight_read(p_ids,p_accounts,r.id));last_id=r.id;
 END LOOP;
 RETURN jsonb_build_object('items',items,'next_cursor',CASE WHEN more THEN last_id ELSE NULL END);
END $$;

CREATE FUNCTION app.insight_history(p_ids uuid[],p_accounts uuid[],p_id uuid,p_after integer,p_limit integer) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_view jsonb;items jsonb;last_revision integer;more boolean;BEGIN
 v_view=app.insight_read(p_ids,p_accounts,p_id);
 IF p_after IS NULL OR p_after<0 OR p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 25 THEN RAISE EXCEPTION 'Invalid insight history page' USING ERRCODE='23514';END IF;
 IF v_view->>'effective_state'='invalidated' THEN RETURN jsonb_build_object('items','[]'::jsonb,'next_revision',NULL,'coverage','source_incompatible');END IF;
 SELECT coalesce(jsonb_agg(record ORDER BY revision),'[]'),max(revision) INTO items,last_revision FROM(
  SELECT h.record,h.revision FROM app.insight_history h WHERE h.tenant_id=app.current_tenant_id() AND h.insight_id=p_id AND h.revision>p_after ORDER BY h.revision LIMIT p_limit) page;
 SELECT EXISTS(SELECT 1 FROM app.insight_history WHERE tenant_id=app.current_tenant_id() AND insight_id=p_id AND revision>last_revision) INTO more;
 RETURN jsonb_build_object('items',items,'next_revision',CASE WHEN more THEN last_revision ELSE NULL END,'coverage','current_authorized');
END $$;
"""

PRIVACY = r"""
ALTER FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) RENAME TO privacy_export_rows_pre_insights;
REVOKE ALL ON FUNCTION app.privacy_export_rows_pre_insights(uuid,uuid,uuid,integer,text) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.privacy_export_rows(p_tenant uuid,p_actor uuid,p_workspace uuid,p_section integer,p_cursor text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE base jsonb;extra jsonb;result jsonb;BEGIN
 base=app.privacy_export_rows_pre_insights(p_tenant,p_actor,p_workspace,p_section,p_cursor);
 IF p_section<>9 THEN RETURN base;END IF;
 SELECT coalesce(jsonb_agg(value ORDER BY key),'[]') INTO extra FROM(
  SELECT 'insight:'||h.id::text AS key,jsonb_build_object('key','insight:'||h.id::text,'value',
   CASE WHEN cardinality(h.workspace_ids)=1 THEN h.record ELSE jsonb_build_object('id',h.insight_id,'state',h.record->'state','content_withheld','cross_scope') END
   ||jsonb_build_object('record_type','insight_revision','history_id',h.id,'revision',h.revision,'reason',h.reason,'recorded_at',h.recorded_at)) AS value
  FROM app.insight_history h WHERE h.tenant_id=p_tenant AND p_workspace=ANY(h.workspace_ids)
   AND(p_cursor IS NULL OR 'insight:'||h.id::text>p_cursor) ORDER BY h.id LIMIT 25) page;
 SELECT coalesce(jsonb_agg(value ORDER BY value->>'key'),'[]') INTO result FROM(
  SELECT value FROM jsonb_array_elements(base||extra) x(value) WHERE p_cursor IS NULL OR value->>'key'>p_cursor ORDER BY value->>'key' LIMIT 25) page;
 RETURN result;
END $$;
REVOKE ALL ON FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) FROM PUBLIC,fincopilot_app;
ALTER FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) RENAME TO privacy_erase_pre_insights;
REVOKE ALL ON FUNCTION worker.privacy_erase_pre_insights(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION worker.privacy_erase(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE claim jsonb;j app.privacy_jobs;removed integer;BEGIN
 claim=worker.privacy_claim(p_principal,p_tenant,p_id,p_claim);IF claim ? 'terminal' THEN RETURN claim;END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=p_tenant AND id=p_id FOR UPDATE;
 IF j.kind<>'delete' THEN RAISE EXCEPTION 'Privacy operation denied' USING ERRCODE='42501';END IF;
 IF NOT app.privacy_cross_scope(p_tenant,j.workspace_id) THEN
  DELETE FROM app.insight_requests WHERE ctid IN(SELECT ctid FROM app.insight_requests WHERE tenant_id=p_tenant AND j.workspace_id=ANY(workspace_ids) LIMIT 128);
  GET DIAGNOSTICS removed=ROW_COUNT;
  IF removed=0 THEN DELETE FROM app.insight_history WHERE ctid IN(SELECT ctid FROM app.insight_history WHERE tenant_id=p_tenant AND j.workspace_id=ANY(workspace_ids) LIMIT 128);GET DIAGNOSTICS removed=ROW_COUNT;END IF;
  IF removed=0 THEN DELETE FROM app.insights WHERE ctid IN(SELECT ctid FROM app.insights WHERE tenant_id=p_tenant AND j.workspace_id=ANY(workspace_ids) LIMIT 128);GET DIAGNOSTICS removed=ROW_COUNT;END IF;
  IF removed>0 THEN UPDATE app.privacy_jobs SET local_state='running',reason='working',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;RETURN jsonb_build_object('continue',true);END IF;
 END IF;
 RETURN worker.privacy_erase_pre_insights(p_principal,p_tenant,p_id,p_claim);
END $$;
REVOKE ALL ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;
DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN
 REVOKE ALL ON FUNCTION worker.privacy_erase_pre_insights(uuid,uuid,uuid,uuid) FROM fincopilot_worker;
 GRANT EXECUTE ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) TO fincopilot_worker;
END IF;END $$;
"""

RESET = r"""
ALTER FUNCTION app.demo_reset_batch(uuid,text) RENAME TO demo_reset_batch_pre_insights;
REVOKE ALL ON FUNCTION app.demo_reset_batch_pre_insights(uuid,text) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.demo_reset_batch(p_id uuid,p_instance text) RETURNS integer
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE d app.demo_datasets;r record;v_accounts uuid[];selected uuid[];removed integer;BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM app.demo_require_environment(p_instance);
 SELECT * INTO d FROM app.demo_datasets WHERE tenant_id=app.current_tenant_id() AND owner_user_id=app.tenant_actor_id() AND id=p_id AND instance_id=p_instance FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Demo access denied' USING ERRCODE='42501';END IF;
 FOR r IN SELECT * FROM app.demo_resources WHERE tenant_id=d.tenant_id AND dataset_id=d.id ORDER BY connection_id FOR UPDATE LOOP
  PERFORM app.finance_require_owner(r.workspace_id);
  PERFORM 1 FROM app.connections c WHERE c.tenant_id=d.tenant_id AND c.id=r.connection_id AND c.workspace_id=r.workspace_id
   AND c.provider_namespace_id=d.namespace_id AND c.namespace=d.owner_user_id AND c.provider='mock' FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Demo provenance denied' USING ERRCODE='42501';END IF;
 END LOOP;
 IF EXISTS(SELECT 1 FROM app.connections c WHERE c.tenant_id=d.tenant_id AND c.provider_namespace_id=d.namespace_id
  AND NOT EXISTS(SELECT 1 FROM app.demo_resources x WHERE x.tenant_id=d.tenant_id AND x.dataset_id=d.id AND x.connection_id=c.id))
 THEN RAISE EXCEPTION 'Unregistered source retained' USING ERRCODE='42501';END IF;
 SELECT array_agg(a.id ORDER BY a.id) INTO v_accounts FROM app.accounts a WHERE a.tenant_id=d.tenant_id AND EXISTS(
  SELECT 1 FROM app.demo_resources x WHERE x.tenant_id=d.tenant_id AND x.dataset_id=d.id AND x.connection_id=a.connection_id);
 PERFORM 1 FROM app.accounts WHERE tenant_id=d.tenant_id AND id=ANY(v_accounts) ORDER BY id FOR UPDATE;
 IF EXISTS(SELECT 1 FROM app.planning_plans p WHERE p.tenant_id=d.tenant_id AND p.account_ids&&v_accounts AND NOT p.account_ids<@v_accounts)
 THEN RAISE EXCEPTION 'Mixed planning scope requires explicit revision before reset' USING ERRCODE='23514';END IF;
 SELECT array_agg(id ORDER BY id) INTO selected FROM(SELECT id FROM app.insights WHERE tenant_id=d.tenant_id AND account_ids&&v_accounts ORDER BY id LIMIT 128 FOR UPDATE) page;
 IF cardinality(selected)>0 THEN
  INSERT INTO app.demo_reset_batches VALUES(d.tenant_id,d.id) ON CONFLICT DO NOTHING;
  DELETE FROM app.insight_requests WHERE ctid IN(SELECT ctid FROM app.insight_requests WHERE tenant_id=d.tenant_id AND insight_id=ANY(selected) LIMIT 128);GET DIAGNOSTICS removed=ROW_COUNT;
  IF removed=0 THEN DELETE FROM app.insight_history WHERE ctid IN(SELECT ctid FROM app.insight_history WHERE tenant_id=d.tenant_id AND insight_id=ANY(selected) LIMIT 128);GET DIAGNOSTICS removed=ROW_COUNT;END IF;
  IF removed=0 THEN DELETE FROM app.insights WHERE tenant_id=d.tenant_id AND id=ANY(selected);GET DIAGNOSTICS removed=ROW_COUNT;END IF;
  IF removed>0 THEN RETURN removed;END IF;
 END IF;
 RETURN app.demo_reset_batch_pre_insights(p_id,p_instance);
END $$;
REVOKE ALL ON FUNCTION app.demo_reset_batch(uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.demo_reset_batch(uuid,text) TO fincopilot_app;
"""
