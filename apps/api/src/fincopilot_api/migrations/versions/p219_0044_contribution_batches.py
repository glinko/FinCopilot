"""Bounded contribution output with the unchanged complete relationship window."""

from alembic import op

revision = "p219_0044"
down_revision = "p216_0043"
branch_labels = None
depends_on = None

SIGNATURE = "contribution_batch_inputs(uuid[],uuid[],uuid[],uuid[],date,date,text)"


def upgrade() -> None:
    op.execute(FUNCTIONS)
    op.execute("REVOKE ALL ON FUNCTION app." + SIGNATURE + " FROM PUBLIC,fincopilot_app")
    op.execute(
        "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') "
        "THEN REVOKE ALL ON FUNCTION app." + SIGNATURE + " FROM fincopilot_worker; END IF;END $$"
    )
    op.execute("GRANT EXECUTE ON FUNCTION app." + SIGNATURE + " TO fincopilot_app")


def downgrade() -> None:
    # Only a read helper is added. No source, derivative or decision is removed.
    op.execute("DROP FUNCTION app." + SIGNATURE)


FUNCTIONS = r"""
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
"""
