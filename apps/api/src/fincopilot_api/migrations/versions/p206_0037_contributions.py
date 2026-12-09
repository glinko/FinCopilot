"""Scoped refund candidates and current contribution proof, without new stored facts."""

from alembic import op

revision = "p206_0037"
down_revision = "p205_0036"
branch_labels = None
depends_on = None

SIGNATURES = (
    "contribution_source(uuid[],uuid[],uuid,text)",
    "contribution_inputs(uuid[],uuid[],uuid[],date,date,text)",
    "refund_pair(uuid[],uuid[],uuid,uuid,date,date,text,integer)",
    "refund_candidates(uuid[],uuid[],uuid,date,date,text,integer,uuid,integer)",
)


def upgrade() -> None:
    op.execute(
        "CREATE INDEX refund_posted_date_amount ON app.transaction_versions "
        "(tenant_id,source_workspace_id,currency,currency_exponent,transaction_date,amount_minor,transaction_id,revision) "
        "WHERE status='posted' AND amount_minor<0"
    )
    op.execute(FUNCTIONS)
    for signature in SIGNATURES:
        op.execute("REVOKE ALL ON FUNCTION app." + signature + " FROM PUBLIC,fincopilot_app")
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
    op.execute("DROP INDEX app.refund_posted_date_amount")


FUNCTIONS = r"""
CREATE FUNCTION app.contribution_source(p_ids uuid[],p_accounts uuid[],p_id uuid,p_currency text)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_snapshot jsonb;v_value jsonb;
BEGIN
 -- Called only after transfer_guard by the fixed entry points below. The
 -- underlying snapshot repeats current Owner, consent and source locking.
 v_snapshot=app.economic_snapshot(p_ids,p_id,NULL);v_value=v_snapshot->'source';
 IF NOT((v_value->>'account_id')::uuid=ANY(p_accounts))
  OR(p_currency IS NOT NULL AND v_value->>'currency'<>p_currency)
 THEN RAISE EXCEPTION 'Contribution access denied' USING ERRCODE='42501';END IF;
 IF(v_snapshot->>'source_current')::boolean IS DISTINCT FROM true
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
    AND(r.kind NOT IN('internal_transfer','credit_card_payment') OR(r.source_id=ANY(p_transactions) AND(r.target_id IS NULL OR r.target_id=ANY(p_transactions))))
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

CREATE FUNCTION app.refund_pair(p_ids uuid[],p_accounts uuid[],p_purchase uuid,p_refund uuid,p_start date,p_end date,p_currency text,p_days integer)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_purchase jsonb;v_refund jsonb;v_snapshot jsonb;v_relation jsonb;v_r app.economic_relationships;
BEGIN
 IF p_days IS NULL OR p_days NOT BETWEEN 0 AND 3660 OR p_purchase=p_refund
 THEN RAISE EXCEPTION 'Invalid refund policy' USING ERRCODE='23514';END IF;
 PERFORM app.transfer_guard(p_ids,p_accounts,p_start,p_end,p_currency);
 v_refund=app.transfer_posting(p_ids,p_accounts,p_refund,p_start,p_end,p_currency);
 v_purchase=app.contribution_source(p_ids,p_accounts,p_purchase,p_currency);
 IF v_purchase->>'status'<>'posted' OR v_refund->>'status'<>'posted'
  OR(v_purchase->>'amount_minor')::numeric>=0 OR(v_refund->>'amount_minor')::numeric<=0
  OR(v_refund->>'amount_minor')::numeric>-(v_purchase->>'amount_minor')::numeric
  OR v_purchase->>'currency'<>v_refund->>'currency' OR v_purchase->>'currency_exponent'<>v_refund->>'currency_exponent'
  OR(v_refund->>'date')::date-(v_purchase->>'date')::date NOT BETWEEN 0 AND p_days
 THEN RAISE EXCEPTION 'Incompatible refund evidence' USING ERRCODE='23514';END IF;
 SELECT * INTO v_r FROM app.economic_relationships WHERE tenant_id=app.current_tenant_id() AND source_id=p_purchase AND target_id=p_refund AND kind='refund';
 IF FOUND THEN v_relation=app.economic_value(p_ids,v_r.id);END IF;
 v_snapshot=app.economic_snapshot(p_ids,p_purchase,p_refund);
 RETURN jsonb_build_object('purchase',v_purchase,'refund',v_refund,'relationship',v_relation,'evidence_revision',v_snapshot->>'evidence_revision');
END $$;

CREATE FUNCTION app.refund_candidates(p_ids uuid[],p_accounts uuid[],p_refund uuid,p_start date,p_end date,p_currency text,p_days integer,p_cursor uuid,p_limit integer)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_refund jsonb;v_ids uuid[];v_id uuid;v_pair jsonb;v_items jsonb='[]';v_next uuid;v_count integer=0;
BEGIN
 IF p_days IS NULL OR p_days NOT BETWEEN 0 AND 3660 OR p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 25
 THEN RAISE EXCEPTION 'Invalid refund page' USING ERRCODE='23514';END IF;
 v_refund=app.transfer_posting(p_ids,p_accounts,p_refund,p_start,p_end,p_currency);
 IF v_refund->>'status'<>'posted' OR(v_refund->>'amount_minor')::numeric<=0
 THEN RETURN jsonb_build_object('anchor',v_refund,'items',v_items,'next_cursor',NULL);END IF;
 SELECT array_agg(q.id ORDER BY q.id) INTO v_ids FROM(
  SELECT t.id FROM app.transaction_versions v
  JOIN app.transactions t ON t.tenant_id=v.tenant_id AND t.id=v.transaction_id AND t.source_revision=v.revision
  WHERE v.tenant_id=app.current_tenant_id() AND v.source_workspace_id=ANY(p_ids) AND v.currency=v_refund->>'currency'
   AND v.currency_exponent=(v_refund->>'currency_exponent')::integer AND v.status='posted' AND v.amount_minor<0
   AND v.amount_minor<=-(v_refund->>'amount_minor')::bigint
   AND v.transaction_date BETWEEN(v_refund->>'date')::date-p_days AND(v_refund->>'date')::date
   AND t.account_id=ANY(p_accounts) AND t.source_workspace_id=ANY(p_ids) AND(p_cursor IS NULL OR t.id>p_cursor)
   AND app.reconciliation_current(t.tenant_id,t.id,'transaction')
  ORDER BY t.id LIMIT p_limit+1
 )q;
 FOREACH v_id IN ARRAY COALESCE(v_ids,ARRAY[]::uuid[]) LOOP
  v_count=v_count+1;IF v_count>p_limit THEN EXIT;END IF;
  v_pair=app.refund_pair(p_ids,p_accounts,v_id,p_refund,p_start,p_end,p_currency,p_days);
  IF COALESCE(v_pair->'relationship'->>'state','') NOT IN('rejected','confirmed')
  THEN v_items=v_items||jsonb_build_array(v_pair);END IF;
  v_next=v_id;
 END LOOP;
 IF COALESCE(cardinality(v_ids),0)<=p_limit THEN v_next=NULL;END IF;
 RETURN jsonb_build_object('anchor',v_refund,'items',v_items,'next_cursor',v_next);
END $$;
"""
