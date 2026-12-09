"""Complete shortfall insights with current planning/balance evidence; no new store."""

from alembic import op

revision = "p214_0041"
down_revision = "p214_0040"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(SCOPE)
    op.execute(PUT)
    op.execute(
        "REVOKE ALL ON FUNCTION app.insight_scope_pre_liquidity(uuid[],uuid[],date,date) FROM PUBLIC,fincopilot_app"
    )
    for signature in (
        "insight_scope(uuid[],uuid[],date,date)",
        "insight_put(uuid[],uuid[],date,date,text,jsonb,text)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(
            "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN "
            + f"REVOKE ALL ON FUNCTION app.{signature} FROM fincopilot_worker; END IF;END $$"
        )
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Liquidity insight history requires forward repair or protected restore")


SCHEMA = r"""
ALTER TABLE app.insights DROP CONSTRAINT insights_rule_id_check;
ALTER TABLE app.insights ADD CONSTRAINT insights_rule_id_check CHECK(rule_id IN(
 'recurring_price_increase','recurring_payment_discovered','category_spend_increase','data_quality_issue',
 'upcoming_confirmed_commitment','unusual_transaction','income_pattern_changed',
 'unresolved_money_movement','account_usage_mismatch','potential_cash_shortfall'));
ALTER FUNCTION app.insight_scope(uuid[],uuid[],date,date) RENAME TO insight_scope_pre_liquidity;
"""

SCOPE = r"""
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
"""

PUT = r"""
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

"""
