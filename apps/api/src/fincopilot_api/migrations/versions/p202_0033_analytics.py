"""Fixed current Owner authority and selected recipient expense contributions."""

from alembic import op

revision = "p202_0033"
down_revision = "p123_0032"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(FUNCTIONS)
    for signature in (
        "analytics_owner_authority(uuid[])",
        "analytics_recipient_selected(uuid,uuid[])",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    op.execute("DROP FUNCTION app.analytics_recipient_selected(uuid,uuid[])")
    op.execute("DROP FUNCTION app.analytics_owner_authority(uuid[])")


FUNCTIONS = r"""
CREATE FUNCTION app.analytics_owner_authority(p_ids uuid[]) RETURNS text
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
  PERFORM app.finance_require_owner(selected);
  PERFORM app.privacy_require_consent(selected,'financial_data');
  SELECT * INTO workspace FROM app.workspaces WHERE tenant_id=tenant AND id=selected AND owner_user_id=actor FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics access denied' USING ERRCODE='42501';END IF;
  SELECT * INTO owner FROM app.memberships WHERE tenant_id=tenant AND workspace_id=selected AND user_id=actor AND role='Owner' FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics access denied' USING ERRCODE='42501';END IF;
  SELECT * INTO consent FROM app.consents WHERE tenant_id=tenant AND workspace_id=selected AND grantor_user_id=actor
   AND purpose='financial_data' AND revoked_at IS NULL FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics access denied' USING ERRCODE='42501';END IF;
  proof=proof||jsonb_build_array(jsonb_build_array(selected,workspace.version,workspace.event_generation,
   owner.id,owner.disclosure_version,consent.id,consent.revision));
 END LOOP;
 RETURN encode(sha256(convert_to(jsonb_build_array(actor,scope,proof)::text,'UTF8')),'hex');
END $$;

CREATE FUNCTION app.analytics_recipient_selected(p_business uuid,p_ids uuid[]) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE tenant uuid=app.current_tenant_id();actor uuid=app.tenant_actor_id();scope jsonb;
 selected uuid;g app.business_projections;t app.transactions;value jsonb;permitted jsonb;key text;
 seen jsonb='{}';items jsonb='[]';proof jsonb='[]';totals jsonb='[]';groups jsonb='[]';
 reason text=NULL;verified boolean;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||tenant::text,0));
 SELECT to_jsonb(v) INTO scope FROM app.verify_tenant(tenant) v;
 IF p_business IS NULL OR p_ids IS NULL OR cardinality(p_ids) NOT BETWEEN 1 AND 100 OR array_ndims(p_ids)<>1
  OR EXISTS(SELECT 1 FROM unnest(p_ids) x(id) WHERE id IS NULL) THEN
  RAISE EXCEPTION 'Invalid analytics selection' USING ERRCODE='23514';END IF;
 PERFORM 1 FROM app.memberships m JOIN app.workspaces w ON(w.tenant_id,w.id)=(m.tenant_id,m.workspace_id)
  WHERE m.tenant_id=tenant AND m.workspace_id=p_business AND m.user_id=actor AND m.role='Accountant'
   AND w.type='business' FOR SHARE OF m,w;
 IF NOT FOUND THEN RAISE EXCEPTION 'Analytics access denied' USING ERRCODE='42501';END IF;
 FOR selected IN SELECT DISTINCT id FROM unnest(p_ids) x(id) ORDER BY id LOOP
  -- The established helper checks and holds actual-recipient tenant/member,
  -- grantor Owner roots, consent/source revisions and transaction locks. Never
  -- substitute the grantor actor or expose its source identity to the recipient.
  value=app.business_projection_value(selected);
  IF value IS NULL OR value->>'business_id' IS DISTINCT FROM p_business::text THEN
   RAISE EXCEPTION 'Analytics access denied' USING ERRCODE='42501';END IF;
  SELECT * INTO g FROM app.business_projections WHERE tenant_id=tenant AND id=selected
   AND recipient_id=actor AND business_id=p_business;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics access denied' USING ERRCODE='42501';END IF;
  permitted=jsonb_build_object('business_id',value->'business_id','amount_minor',value->'amount_minor',
   'currency',value->'currency','currency_exponent',value->'currency_exponent','date',value->'date',
   'merchant',value->'merchant','purpose',value->'purpose');
  SELECT * INTO t FROM app.transactions WHERE tenant_id=tenant AND id=g.transaction_id
   AND source_workspace_id=g.workspace_id AND source_revision=g.source_revision FOR SHARE;
  verified=FOUND AND t.active_allocation_set_id IS NOT NULL AND t.allocation_state='finalized'
   AND EXISTS(SELECT 1 FROM app.attribution_source_versions s WHERE s.tenant_id=tenant AND s.workspace_id=g.workspace_id
    AND s.transaction_id=g.transaction_id AND s.source_revision=g.source_revision);
  -- Attribution's current canonical source and allocation proof also covers
  -- legacy/Manual facts. Optional reconciliation-observation roots are not a gate.
  proof=proof||jsonb_build_array(jsonb_build_array(g.id,g.transaction_id,g.source_revision,g.input_token,
   t.active_allocation_set_id,t.allocation_revision,g.membership_id,g.membership_version,g.grantor_id,
   g.grantor_version,g.recipient_version,g.tenant_version,g.consent_id,g.consent_revision,permitted));
  IF permitted->>'purpose' IS DISTINCT FROM 'business' OR permitted->>'amount_minor' IS NULL
   OR permitted->>'amount_minor'!~'^-[0-9]+$' THEN verified=false;
  ELSIF (permitted->>'amount_minor')::numeric>=0 THEN verified=false;END IF;
  IF NOT verified THEN
   IF reason IS NULL THEN reason='canonical_proof_unavailable';END IF;
   items=items||jsonb_build_array(permitted||jsonb_build_object('id',selected));
   CONTINUE;
  END IF;
  key=jsonb_build_array(tenant,p_business,g.transaction_id,g.source_revision,g.input_token,
   t.active_allocation_set_id,t.allocation_revision)::text;
  IF seen ? key THEN
   IF seen->key IS DISTINCT FROM permitted THEN
    reason='unproven_overlap';
    items=items||jsonb_build_array(permitted||jsonb_build_object('id',selected));
   END IF;
  ELSE
   seen=seen||jsonb_build_object(key,permitted);
   items=items||jsonb_build_array(permitted||jsonb_build_object('id',selected));
  END IF;
 END LOOP;
 IF reason IS NULL THEN
  SELECT coalesce(jsonb_agg(jsonb_build_object('business_id',p_business,'currency',currency,
   'currency_exponent',exponent,'amount_minor',amount::text,'count',n) ORDER BY currency,exponent),'[]') INTO totals
  FROM(SELECT item->>'currency' AS currency,(item->>'currency_exponent')::integer AS exponent,
   sum(-(item->>'amount_minor')::numeric) AS amount,count(*) AS n
   FROM jsonb_array_elements(items) x(item) GROUP BY item->>'currency',(item->>'currency_exponent')::integer) grouped;
  SELECT coalesce(jsonb_agg(jsonb_build_object('business_id',p_business,'currency',currency,
   'currency_exponent',exponent,'date',day,'merchant',merchant,'amount_minor',amount::text,'count',n)
   ORDER BY currency,exponent,day,merchant),'[]') INTO groups
  FROM(SELECT item->>'currency' AS currency,(item->>'currency_exponent')::integer AS exponent,
   item->>'date' AS day,item->'merchant' AS merchant,sum(-(item->>'amount_minor')::numeric) AS amount,count(*) AS n
   FROM jsonb_array_elements(items) x(item)
   GROUP BY item->>'currency',(item->>'currency_exponent')::integer,item->>'date',item->'merchant') grouped;
  IF EXISTS(SELECT 1 FROM jsonb_array_elements(totals||groups) x(item)
    WHERE (item->>'amount_minor')::numeric>9223372036854775807) THEN
   RAISE EXCEPTION 'Analytics amount exceeds bounds' USING ERRCODE='23514';END IF;
 END IF;
 RETURN jsonb_build_object('status',CASE WHEN reason IS NULL THEN 'ready' ELSE 'withheld' END,'reason',reason,
  'metric','granted_business_expenses_v1','coverage','selected_grants_only','items',items,'totals',totals,'groups',groups,
  'revision',encode(sha256(convert_to(jsonb_build_array(actor,scope,p_business,proof)::text,'UTF8')),'hex'));
END $$;
"""
