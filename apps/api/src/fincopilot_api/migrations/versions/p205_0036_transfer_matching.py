"""Indexed current-Owner transfer candidates; reuse existing relationship lifecycle."""

from alembic import op

revision = "p205_0036"
down_revision = "p213_0035"
branch_labels = None
depends_on = None

SIGNATURES = (
    "transfer_guard(uuid[],uuid[],date,date,text)",
    "transfer_posting(uuid[],uuid[],uuid,date,date,text)",
    "transfer_pair(uuid[],uuid[],uuid,uuid,date,date,text,integer)",
    "transfer_candidates(uuid[],uuid[],uuid,date,date,text,integer,uuid,integer)",
    "transfer_effect_inputs(uuid[],uuid[],uuid[],date,date,text)",
)


def upgrade() -> None:
    op.execute(
        "CREATE INDEX transfer_posted_amount_date ON app.transaction_versions "
        "(tenant_id,source_workspace_id,currency,currency_exponent,amount_minor,transaction_date,transaction_id,revision) "
        "WHERE status='posted'"
    )
    op.execute(FUNCTIONS)
    for signature in SIGNATURES:
        op.execute("REVOKE ALL ON FUNCTION app." + signature + " FROM PUBLIC,fincopilot_app")
        # Worker is optional on a clean database. Do not provision a role merely
        # to revoke a privilege; PUBLIC remains denied before any later grant.
        op.execute(
            "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') "
            "THEN EXECUTE 'REVOKE ALL ON FUNCTION app."
            + signature
            + " FROM fincopilot_worker'; END IF; END $$"
        )
    for signature in SIGNATURES[1:]:
        op.execute("GRANT EXECUTE ON FUNCTION app." + signature + " TO fincopilot_app")


def downgrade() -> None:
    for signature in reversed(SIGNATURES):
        op.execute("DROP FUNCTION app." + signature)
    op.execute("DROP INDEX app.transfer_posted_amount_date")


FUNCTIONS = r"""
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

CREATE FUNCTION app.transfer_posting(p_ids uuid[],p_accounts uuid[],p_id uuid,p_start date,p_end date,p_currency text)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_snapshot jsonb;v_value jsonb;
BEGIN
 PERFORM app.transfer_guard(p_ids,p_accounts,p_start,p_end,p_currency);
 v_snapshot=app.economic_snapshot(p_ids,p_id,NULL);v_value=v_snapshot->'source';
 IF NOT((v_value->>'account_id')::uuid=ANY(p_accounts)) OR (v_value->>'date')::date<p_start
  OR (v_value->>'date')::date>=p_end OR (p_currency IS NOT NULL AND v_value->>'currency'<>p_currency)
 THEN RAISE EXCEPTION 'Matching access denied' USING ERRCODE='42501';END IF;
 IF (v_snapshot->>'source_current')::boolean IS DISTINCT FROM true
 THEN RAISE EXCEPTION 'Matching source changed' USING ERRCODE='40001';END IF;
 RETURN v_value;
END $$;

CREATE FUNCTION app.transfer_pair(p_ids uuid[],p_accounts uuid[],p_anchor uuid,p_other uuid,p_start date,p_end date,p_currency text,p_days integer)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_a jsonb;v_b jsonb;v_negative jsonb;v_positive jsonb;v_kind text;v_amount numeric;v_view jsonb;v_chosen jsonb;
 v_r app.economic_relationships;v_source uuid;v_target uuid;v_snapshot jsonb;
BEGIN
 IF p_days IS NULL OR p_days NOT BETWEEN 0 AND 31 OR p_anchor=p_other
 THEN RAISE EXCEPTION 'Invalid matching window' USING ERRCODE='23514';END IF;
 v_a=app.transfer_posting(p_ids,p_accounts,p_anchor,p_start,p_end,p_currency);
 v_b=app.transfer_posting(p_ids,p_accounts,p_other,p_start,p_end,p_currency);
 v_amount=(v_a->>'amount_minor')::numeric;
 IF v_a->>'status'<>'posted' OR v_b->>'status'<>'posted' OR v_amount=0 OR abs(v_amount)>9223372036854775807
  OR v_amount<>-(v_b->>'amount_minor')::numeric OR v_a->>'currency'<>v_b->>'currency'
  OR v_a->>'currency_exponent'<>v_b->>'currency_exponent' OR v_a->>'account_id'=v_b->>'account_id'
  OR abs((v_a->>'date')::date-(v_b->>'date')::date)>p_days
 THEN RAISE EXCEPTION 'Incompatible matching evidence' USING ERRCODE='23514';END IF;
 IF v_amount<0 THEN v_negative=v_a;v_positive=v_b;ELSE v_negative=v_b;v_positive=v_a;END IF;
 IF v_negative->>'account_type' IN('checking','savings') AND v_positive->>'account_type' IN('checking','savings')
 THEN v_kind='internal_transfer';
 ELSIF v_negative->>'account_type' IN('checking','savings') AND v_positive->>'account_type'='credit_card'
 THEN v_kind='credit_card_payment';
 ELSE RAISE EXCEPTION 'Unsupported matching account semantics' USING ERRCODE='23514';END IF;
 -- Legacy headers may use either orientation; never bypass their rejection by
 -- looking up only the new canonical negative-to-positive ordering.
 FOR v_r IN SELECT r.* FROM app.economic_relationships r WHERE r.tenant_id=app.current_tenant_id() AND r.kind=v_kind
  AND((r.source_id=p_anchor AND r.target_id=p_other) OR(r.source_id=p_other AND r.target_id=p_anchor))
  ORDER BY r.created_at,r.id LOOP
  v_view=app.economic_value(p_ids,v_r.id);
  IF v_chosen IS NULL OR v_view->>'state'='rejected'
   OR(v_view->>'state'='confirmed' AND v_chosen->>'state'<>'rejected') THEN v_chosen=v_view;END IF;
  IF v_chosen->>'state'='rejected' THEN EXIT;END IF;
 END LOOP;
 v_source=COALESCE((v_chosen->>'source_id')::uuid,(v_negative->>'id')::uuid);
 v_target=COALESCE((v_chosen->>'target_id')::uuid,(v_positive->>'id')::uuid);
 v_snapshot=app.economic_snapshot(p_ids,v_source,v_target);
 RETURN jsonb_build_object('negative',v_negative,'positive',v_positive,'kind',v_kind,'relationship',v_chosen,
  'header_source_id',v_source,'header_target_id',v_target,'evidence_revision',v_snapshot->>'evidence_revision');
END $$;

CREATE FUNCTION app.transfer_candidates(p_ids uuid[],p_accounts uuid[],p_anchor uuid,p_start date,p_end date,p_currency text,p_days integer,p_cursor uuid,p_limit integer)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_a jsonb;v_opposite numeric;v_ids uuid[];v_selected uuid;v_pair jsonb;v_items jsonb='[]';v_next uuid;
 v_tenant uuid=app.current_tenant_id();v_count integer=0;
BEGIN
 IF p_days IS NULL OR p_days NOT BETWEEN 0 AND 31 OR p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 25
 THEN RAISE EXCEPTION 'Invalid matching page' USING ERRCODE='23514';END IF;
 v_a=app.transfer_posting(p_ids,p_accounts,p_anchor,p_start,p_end,p_currency);
 v_opposite=-(v_a->>'amount_minor')::numeric;
 IF v_a->>'status'<>'posted' OR v_opposite=0 OR abs(v_opposite)>9223372036854775807
 THEN RETURN jsonb_build_object('anchor',v_a,'items',v_items,'next_cursor',NULL,'truncated',false);END IF;
 SELECT array_agg(q.id ORDER BY q.id) INTO v_ids FROM(
  SELECT t.id FROM app.transaction_versions v
  JOIN app.transactions t ON t.tenant_id=v.tenant_id AND t.id=v.transaction_id AND t.source_revision=v.revision
  JOIN app.accounts a ON a.tenant_id=t.tenant_id AND a.id=t.account_id
  WHERE v.tenant_id=v_tenant AND v.source_workspace_id=ANY(p_ids) AND v.currency=v_a->>'currency' AND v.currency_exponent=(v_a->>'currency_exponent')::integer
   AND v.status='posted' AND v.amount_minor=v_opposite::bigint
   AND v.transaction_date BETWEEN greatest(p_start,(v_a->>'date')::date-p_days) AND least(p_end-1,(v_a->>'date')::date+p_days)
   AND t.id<>p_anchor AND(p_cursor IS NULL OR t.id>p_cursor) AND t.account_id=ANY(p_accounts)
   AND t.source_workspace_id=ANY(p_ids) AND t.account_id<>(v_a->>'account_id')::uuid
   AND((v_opposite>0 AND v_a->>'account_type' IN('checking','savings') AND a.account_type IN('checking','savings','credit_card'))
    OR(v_opposite<0 AND a.account_type IN('checking','savings') AND v_a->>'account_type' IN('checking','savings','credit_card')))
   AND app.reconciliation_current(v_tenant,t.id,'transaction')
  ORDER BY t.id LIMIT p_limit+1
 ) q;
 FOREACH v_selected IN ARRAY COALESCE(v_ids,ARRAY[]::uuid[]) LOOP
  v_count=v_count+1;IF v_count>p_limit THEN EXIT;END IF;
  v_pair=app.transfer_pair(p_ids,p_accounts,p_anchor,v_selected,p_start,p_end,p_currency,p_days);
  IF COALESCE(v_pair->'relationship'->>'state','') NOT IN('rejected','confirmed')
  THEN v_items=v_items||jsonb_build_array(v_pair);END IF;
  v_next=v_selected;
 END LOOP;
 IF COALESCE(cardinality(v_ids),0)<=p_limit THEN v_next=NULL;END IF;
 RETURN jsonb_build_object('anchor',v_a,'items',v_items,'next_cursor',v_next,'truncated',v_next IS NOT NULL);
END $$;

CREATE FUNCTION app.transfer_effect_inputs(p_ids uuid[],p_accounts uuid[],p_transactions uuid[],p_start date,p_end date,p_currency text)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_id uuid;v_value jsonb;v_r app.economic_relationships;v_relation jsonb;v_a jsonb;v_b jsonb;v_items jsonb='[]';
BEGIN
 PERFORM app.transfer_guard(p_ids,p_accounts,p_start,p_end,p_currency);
 IF p_transactions IS NULL OR cardinality(p_transactions) NOT BETWEEN 1 AND 25 OR array_ndims(p_transactions) IS DISTINCT FROM 1
  OR array_position(p_transactions,NULL) IS NOT NULL OR (SELECT count(DISTINCT x) FROM unnest(p_transactions) x)<>cardinality(p_transactions)
 THEN RAISE EXCEPTION 'Invalid effect selection' USING ERRCODE='23514';END IF;
 FOREACH v_id IN ARRAY p_transactions LOOP
  v_value=app.transfer_posting(p_ids,p_accounts,v_id,p_start,p_end,p_currency);
  v_relation=NULL;v_a=NULL;v_b=NULL;
  -- Only requested visible legs may supply paired financial evidence. Hidden or
  -- unselected endpoints influence neither metadata nor the result fingerprint.
  SELECT r.* INTO v_r FROM app.economic_relationships r WHERE r.tenant_id=app.current_tenant_id()
   AND r.kind IN('internal_transfer','credit_card_payment') AND(r.source_id=v_id OR r.target_id=v_id)
   AND r.source_id=ANY(p_transactions) AND(r.target_id IS NULL OR r.target_id=ANY(p_transactions))
   ORDER BY CASE r.state WHEN 'confirmed' THEN 0 WHEN 'rejected' THEN 1 ELSE 2 END,r.updated_at DESC,r.id LIMIT 1;
  IF FOUND THEN
   -- Validate every selected endpoint using the exact same accounts/period/
   -- currency selection, before returning even a relationship ID.
   v_a=app.transfer_posting(p_ids,p_accounts,v_r.source_id,p_start,p_end,p_currency);
   IF v_r.target_id IS NOT NULL THEN v_b=app.transfer_posting(p_ids,p_accounts,v_r.target_id,p_start,p_end,p_currency);END IF;
   v_relation=app.economic_value(p_ids,v_r.id);
  END IF;
  v_items=v_items||jsonb_build_array(jsonb_build_object('posting',v_value,'relationship',v_relation,'source',v_a,'target',v_b));
 END LOOP;
 RETURN v_items;
END $$;
"""
