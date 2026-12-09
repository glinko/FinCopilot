"""Scoped economic intent, exact consumption, synchronous invalidation and privacy."""

from alembic import op

revision = "p204_0034"
down_revision = "p202_0033"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(FUNCTIONS)
    op.execute(PRIVACY)
    op.execute(DEMO_RESET)
    for table in (
        "economic_relationships",
        "economic_relationship_history",
        "economic_relationship_requests",
    ):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
    for signature in (
        "economic_snapshot(uuid[],uuid,uuid)",
        "economic_current(uuid)",
        "economic_value(uuid[],uuid)",
        "economic_record(uuid,uuid,text)",
        "economic_validate(text,numeric,text,integer,jsonb,boolean)",
        "economic_invalidate(uuid,text)",
        "economic_source_changed()",
        "economic_identity_changed()",
        "economic_read(uuid[],uuid)",
        "economic_list(uuid[],integer,uuid)",
        "economic_history(uuid[],uuid,integer,integer)",
        "economic_propose(uuid[],jsonb,uuid)",
        "economic_review(uuid[],uuid,jsonb)",
        "economic_auto_review(uuid[],uuid,integer,text,uuid)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
    for signature in (
        "economic_snapshot(uuid[],uuid,uuid)",
        "economic_read(uuid[],uuid)",
        "economic_list(uuid[],integer,uuid)",
        "economic_history(uuid[],uuid,integer,integer)",
        "economic_propose(uuid[],jsonb,uuid)",
        "economic_review(uuid[],uuid,jsonb)",
        "economic_auto_review(uuid[],uuid,integer,text,uuid)",
    ):
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Relationship review history requires forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.economic_relationships(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,
 target_workspace_id uuid,source_id uuid NOT NULL,target_id uuid,
 kind text NOT NULL CHECK(kind IN('internal_transfer','credit_card_payment','refund','reversal','financing','owner_transfer_candidate','reimbursement_candidate')),
 state text NOT NULL CHECK(state IN('candidate','confirmed','rejected','invalidated','needs_review')),
 revision integer NOT NULL CHECK(revision BETWEEN 1 AND 2147483646),source_revision integer NOT NULL,target_revision integer,
 source_token text NOT NULL,target_token text,authority_revision text NOT NULL,evidence_revision text NOT NULL,
 matched_amount_minor numeric(20,0) NOT NULL CHECK(matched_amount_minor>0 AND matched_amount_minor<=9223372036854775807),
 currency text NOT NULL CHECK(currency IN('USD','EUR')),currency_exponent integer NOT NULL CHECK(currency_exponent=2),
 evidence_codes text[] NOT NULL,method_version text NOT NULL DEFAULT 'economic_relationships_v1' CHECK(method_version='economic_relationships_v1'),
 confirmed_by uuid,confirmed_at timestamptz,created_at timestamptz NOT NULL DEFAULT clock_timestamp(),updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,id),UNIQUE NULLS NOT DISTINCT(tenant_id,source_id,target_id,kind),
 FOREIGN KEY(tenant_id,source_id) REFERENCES app.transactions(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,target_id) REFERENCES app.transactions(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,workspace_id) REFERENCES app.workspaces(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,target_workspace_id) REFERENCES app.workspaces(tenant_id,id) ON DELETE CASCADE,
 CHECK(source_id IS DISTINCT FROM target_id),CHECK((target_id IS NULL)=(target_workspace_id IS NULL)),
 CHECK((target_id IS NULL)=(target_revision IS NULL)),CHECK((target_id IS NULL)=(target_token IS NULL)),
 CHECK(state<>'confirmed' OR(confirmed_by IS NOT NULL AND confirmed_at IS NOT NULL))
);
CREATE INDEX economic_source ON app.economic_relationships(tenant_id,source_id,id);
CREATE INDEX economic_target ON app.economic_relationships(tenant_id,target_id,id);
CREATE INDEX economic_workspace ON app.economic_relationships(tenant_id,workspace_id,id);
CREATE INDEX economic_target_workspace ON app.economic_relationships(tenant_id,target_workspace_id,id);
CREATE TABLE app.economic_relationship_history(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,relationship_id uuid NOT NULL,
 workspace_id uuid NOT NULL,target_workspace_id uuid,revision integer NOT NULL,record jsonb NOT NULL,
 reason text NOT NULL CHECK(reason IN('proposed','manual_confirmed','manual_rejected','source_changed','identity_changed','no_verified_source_link')),
 actor_id uuid,recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),UNIQUE(tenant_id,relationship_id,revision),
 FOREIGN KEY(tenant_id,relationship_id) REFERENCES app.economic_relationships(tenant_id,id) ON DELETE CASCADE
);
CREATE INDEX economic_history_workspace ON app.economic_relationship_history(tenant_id,workspace_id,id);
CREATE INDEX economic_history_target_workspace ON app.economic_relationship_history(tenant_id,target_workspace_id,id);
CREATE TABLE app.economic_relationship_requests(
 tenant_id uuid NOT NULL,request_id uuid NOT NULL,relationship_id uuid NOT NULL,workspace_id uuid NOT NULL,target_workspace_id uuid,
 actor_id uuid NOT NULL,digest text NOT NULL,PRIMARY KEY(tenant_id,request_id),
 FOREIGN KEY(tenant_id,relationship_id) REFERENCES app.economic_relationships(tenant_id,id) ON DELETE CASCADE
);
CREATE INDEX economic_requests_workspace ON app.economic_relationship_requests(tenant_id,workspace_id,request_id);
CREATE INDEX economic_requests_target_workspace ON app.economic_relationship_requests(tenant_id,target_workspace_id,request_id);
CREATE INDEX economic_requests_relationship ON app.economic_relationship_requests(tenant_id,relationship_id,request_id);
CREATE TRIGGER economic_history_immutable BEFORE UPDATE ON app.economic_relationship_history FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();
CREATE TRIGGER economic_request_immutable BEFORE UPDATE ON app.economic_relationship_requests FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();
"""


FUNCTIONS = r"""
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
CREATE FUNCTION app.economic_current(p_id uuid) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.economic_relationships;s jsonb;BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 SELECT * INTO r FROM app.economic_relationships WHERE tenant_id=app.current_tenant_id() AND id=p_id;
 IF NOT FOUND OR r.state<>'confirmed' THEN RETURN false;END IF;
 BEGIN
  s=app.economic_snapshot(CASE WHEN r.target_workspace_id IS NULL OR r.target_workspace_id=r.workspace_id THEN ARRAY[r.workspace_id] ELSE ARRAY[r.workspace_id,r.target_workspace_id] END,r.source_id,r.target_id);
 EXCEPTION WHEN insufficient_privilege THEN RETURN false;END;
 RETURN s->>'evidence_revision'=r.evidence_revision AND(s->>'source_current')::boolean AND(s->>'target_current')::boolean;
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
CREATE FUNCTION app.economic_record(p_id uuid,p_actor uuid,p_reason text) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.economic_relationships;BEGIN
 SELECT * INTO r FROM app.economic_relationships WHERE id=p_id;
 INSERT INTO app.economic_relationship_history(tenant_id,relationship_id,workspace_id,target_workspace_id,revision,record,reason,actor_id)
 VALUES(r.tenant_id,r.id,r.workspace_id,r.target_workspace_id,r.revision,
  (to_jsonb(r)-'source_token'-'target_token'-'authority_revision')||jsonb_build_object('matched_amount_minor',r.matched_amount_minor::text),p_reason,p_actor);
END $$;
CREATE FUNCTION app.economic_validate(p_kind text,p_amount numeric,p_currency text,p_exponent integer,p_snapshot jsonb,p_confirm boolean) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a jsonb=p_snapshot->'source';b jsonb=p_snapshot->'target';left_amount numeric;right_amount numeric;classification text;
BEGIN
 IF p_kind IS NULL OR p_kind NOT IN('internal_transfer','credit_card_payment','refund','reversal','financing','owner_transfer_candidate','reimbursement_candidate')
  OR p_amount IS NULL OR p_amount<>trunc(p_amount) OR p_amount<=0 OR p_amount>9223372036854775807 OR p_currency IS NULL OR p_exponent IS DISTINCT FROM 2
  OR a IS NULL OR a='null'::jsonb OR a->>'currency' IS DISTINCT FROM p_currency OR(a->>'currency_exponent')::integer IS DISTINCT FROM p_exponent
  OR a->>'status'='removed' OR(p_snapshot->>'source_current')::boolean IS DISTINCT FROM true OR(p_snapshot->>'target_current')::boolean IS DISTINCT FROM true THEN
  RAISE EXCEPTION 'Invalid relationship evidence' USING ERRCODE='23514';END IF;
 left_amount=(a->>'amount_minor')::numeric;
 IF left_amount=0 OR p_amount>abs(left_amount) THEN RAISE EXCEPTION 'Invalid matched amount' USING ERRCODE='23514';END IF;
 IF b IS NOT NULL AND b<>'null'::jsonb THEN
  right_amount=(b->>'amount_minor')::numeric;
  IF b->>'currency' IS DISTINCT FROM p_currency OR(b->>'currency_exponent')::integer IS DISTINCT FROM p_exponent OR b->>'status'='removed'
   OR right_amount=0 OR p_amount>abs(right_amount) THEN RAISE EXCEPTION 'Incompatible relationship source' USING ERRCODE='23514';END IF;
 END IF;
 IF p_kind IN('refund','reversal') AND(right_amount IS NULL OR left_amount>=0 OR right_amount<=0) THEN RAISE EXCEPTION 'Refund needs observed purchase and return' USING ERRCODE='23514';END IF;
 IF NOT p_confirm THEN RETURN;END IF;
 IF a->>'status'<>'posted' OR(right_amount IS NOT NULL AND b->>'status'<>'posted') THEN RAISE EXCEPTION 'Posted evidence required' USING ERRCODE='23514';END IF;
 IF right_amount IS NOT NULL THEN
  IF sign(left_amount)=sign(right_amount) THEN RAISE EXCEPTION 'Opposite directions required' USING ERRCODE='23514';END IF;
  IF p_kind IN('internal_transfer','credit_card_payment','reversal') AND(abs(left_amount)<>p_amount OR abs(right_amount)<>p_amount) THEN
   RAISE EXCEPTION 'Complex settlement needs separate review' USING ERRCODE='23514';END IF;
  IF p_kind IN('internal_transfer','credit_card_payment') AND a->>'account_id'=b->>'account_id' THEN RAISE EXCEPTION 'Distinct settlement accounts required' USING ERRCODE='23514';END IF;
 ELSE
  classification=CASE p_kind WHEN 'internal_transfer' THEN 'transfer' WHEN 'credit_card_payment' THEN 'credit_card_repayment' WHEN 'financing' THEN 'financing' ELSE NULL END;
  IF classification IS NOT NULL AND(a->'legacy'->>'economic_type' IS DISTINCT FROM classification
   OR a->'legacy'->>'provenance' NOT IN('user_confirmed','accountant_reviewed') OR a->'legacy'->>'source_revision' IS DISTINCT FROM a->>'source_revision') THEN
   RAISE EXCEPTION 'One-sided classification needs confirmation' USING ERRCODE='23514';END IF;
 END IF;
END $$;
CREATE FUNCTION app.economic_read(p_ids uuid[],p_id uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN RETURN app.economic_value(p_ids,p_id);END $$;
CREATE FUNCTION app.economic_propose(p_ids uuid[],p_draft jsonb,p_request uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE s jsonb;r app.economic_relationships;old app.economic_relationship_requests;signature text;amount numeric;v_kind text;source uuid;target uuid;currency text;exponent integer;
BEGIN
 source=(p_draft->>'source_id')::uuid;target=(p_draft->>'target_id')::uuid;v_kind=p_draft->>'kind';currency=p_draft->>'currency';exponent=(p_draft->>'currency_exponent')::integer;amount=(p_draft->>'matched_amount_minor')::numeric;
 s=app.economic_snapshot(p_ids,source,target);
 IF p_request IS NULL THEN RAISE EXCEPTION 'Relationship request required' USING ERRCODE='23514';END IF;
 signature=encode(sha256(convert_to(jsonb_build_array('propose',p_draft)::text,'UTF8')),'hex');
 SELECT * INTO old FROM app.economic_relationship_requests WHERE tenant_id=app.current_tenant_id() AND request_id=p_request;
 IF FOUND THEN
  IF old.actor_id<>app.tenant_actor_id() OR old.digest<>signature THEN RAISE EXCEPTION 'Relationship request conflict' USING ERRCODE='40001';END IF;
  RETURN app.economic_value(p_ids,old.relationship_id);
 END IF;
 IF s->>'evidence_revision' IS DISTINCT FROM p_draft->>'evidence_revision' THEN RAISE EXCEPTION 'Relationship evidence changed' USING ERRCODE='40001';END IF;
 PERFORM app.economic_validate(v_kind,amount,currency,exponent,s,false);
 SELECT * INTO r FROM app.economic_relationships WHERE tenant_id=app.current_tenant_id() AND source_id=source AND target_id IS NOT DISTINCT FROM target AND kind=v_kind FOR UPDATE;
 IF FOUND THEN
  IF r.matched_amount_minor<>amount OR r.currency<>currency OR r.currency_exponent<>exponent THEN RAISE EXCEPTION 'Explicit relationship revision required' USING ERRCODE='40001';END IF;
 ELSE
  IF(SELECT count(*) FROM app.economic_relationships WHERE tenant_id=app.current_tenant_id() AND(source_id=source OR target_id=source))>=100
   OR(target IS NOT NULL AND(SELECT count(*) FROM app.economic_relationships WHERE tenant_id=app.current_tenant_id() AND(source_id=target OR target_id=target))>=100) THEN RAISE EXCEPTION 'Relationship source bound exceeded' USING ERRCODE='23514';END IF;
  INSERT INTO app.economic_relationships(tenant_id,workspace_id,target_workspace_id,source_id,target_id,kind,state,revision,
   source_revision,target_revision,source_token,target_token,authority_revision,evidence_revision,matched_amount_minor,currency,currency_exponent,evidence_codes)
  VALUES(app.current_tenant_id(),(s->'source'->>'workspace_id')::uuid,(s->'target'->>'workspace_id')::uuid,source,target,v_kind,'candidate',1,
   (s->'source'->>'source_revision')::integer,(s->'target'->>'source_revision')::integer,s->'source'->>'input_token',s->'target'->>'input_token',
   s->>'authority_revision',s->>'evidence_revision',amount,currency,exponent,ARRAY['manual_selection']) RETURNING * INTO r;
  PERFORM app.economic_record(r.id,app.tenant_actor_id(),'proposed');
 END IF;
 INSERT INTO app.economic_relationship_requests VALUES(r.tenant_id,p_request,r.id,r.workspace_id,r.target_workspace_id,app.tenant_actor_id(),signature);
 RETURN app.economic_value(p_ids,r.id);
END $$;
CREATE FUNCTION app.economic_review(p_ids uuid[],p_id uuid,p_decision jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.economic_relationships;s jsonb;old app.economic_relationship_requests;signature text;amount numeric;selected uuid;used numeric;capacity numeric;v_state text;request uuid;
BEGIN
 PERFORM app.economic_value(p_ids,p_id);
 SELECT * INTO r FROM app.economic_relationships WHERE tenant_id=app.current_tenant_id() AND id=p_id FOR UPDATE;
 s=app.economic_snapshot(p_ids,r.source_id,r.target_id);v_state=p_decision->>'state';request=(p_decision->>'request_id')::uuid;
 IF request IS NULL OR p_decision->'confirmed' IS DISTINCT FROM 'true'::jsonb OR v_state IS NULL OR v_state NOT IN('confirmed','rejected') THEN RAISE EXCEPTION 'Explicit relationship decision required' USING ERRCODE='23514';END IF;
 signature=encode(sha256(convert_to(jsonb_build_array('review',p_id,p_decision)::text,'UTF8')),'hex');
 SELECT * INTO old FROM app.economic_relationship_requests WHERE tenant_id=r.tenant_id AND request_id=request;
 IF FOUND THEN
  IF old.actor_id<>app.tenant_actor_id() OR old.digest<>signature THEN RAISE EXCEPTION 'Relationship request conflict' USING ERRCODE='40001';END IF;
  RETURN app.economic_value(p_ids,old.relationship_id);
 END IF;
 IF r.revision IS DISTINCT FROM(p_decision->>'expected_revision')::integer OR s->>'evidence_revision' IS DISTINCT FROM p_decision->>'evidence_revision' THEN RAISE EXCEPTION 'Relationship revision changed' USING ERRCODE='40001';END IF;
 amount=coalesce((p_decision->>'matched_amount_minor')::numeric,r.matched_amount_minor);
 IF v_state='confirmed' THEN
  PERFORM app.economic_validate(r.kind,amount,r.currency,r.currency_exponent,s,true);
  FOR selected IN SELECT id FROM unnest(ARRAY[r.source_id,r.target_id]) x(id) WHERE id IS NOT NULL LOOP
   capacity=abs((app.attribution_raw(selected)->>'amount_minor')::numeric);
   SELECT coalesce(sum(matched_amount_minor),0) INTO used FROM app.economic_relationships
    WHERE tenant_id=r.tenant_id AND id<>r.id AND(source_id=selected OR target_id=selected) AND state='confirmed' AND app.economic_current(id);
   IF used+amount>capacity THEN RAISE EXCEPTION 'Relationship amount already consumed' USING ERRCODE='23514';END IF;
  END LOOP;
 ELSIF amount<>r.matched_amount_minor THEN PERFORM app.economic_validate(r.kind,amount,r.currency,r.currency_exponent,s,false);END IF;
 UPDATE app.economic_relationships SET state=v_state,revision=revision+1,matched_amount_minor=amount,
  source_revision=(s->'source'->>'source_revision')::integer,target_revision=(s->'target'->>'source_revision')::integer,
  source_token=s->'source'->>'input_token',target_token=s->'target'->>'input_token',authority_revision=s->>'authority_revision',evidence_revision=s->>'evidence_revision',
  confirmed_by=CASE WHEN v_state='confirmed' THEN app.tenant_actor_id() ELSE NULL END,confirmed_at=CASE WHEN v_state='confirmed' THEN clock_timestamp() ELSE NULL END,
  evidence_codes=ARRAY[CASE WHEN v_state='confirmed' THEN 'owner_confirmed' ELSE 'owner_rejected' END],updated_at=clock_timestamp() WHERE id=r.id;
 PERFORM app.economic_record(r.id,app.tenant_actor_id(),CASE WHEN v_state='confirmed' THEN 'manual_confirmed' ELSE 'manual_rejected' END);
 INSERT INTO app.economic_relationship_requests VALUES(r.tenant_id,request,r.id,r.workspace_id,r.target_workspace_id,app.tenant_actor_id(),signature);
 RETURN app.economic_value(p_ids,r.id);
END $$;
CREATE FUNCTION app.economic_auto_review(p_ids uuid[],p_id uuid,p_revision integer,p_evidence text,p_request uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.economic_relationships;s jsonb;old app.economic_relationship_requests;signature text;BEGIN
 PERFORM app.economic_value(p_ids,p_id);SELECT * INTO r FROM app.economic_relationships WHERE tenant_id=app.current_tenant_id() AND id=p_id FOR UPDATE;
 s=app.economic_snapshot(p_ids,r.source_id,r.target_id);
 IF p_request IS NULL OR p_revision IS NULL OR p_revision NOT BETWEEN 1 AND 2147483646 THEN RAISE EXCEPTION 'Invalid automatic review request' USING ERRCODE='23514';END IF;
 signature=encode(sha256(convert_to(jsonb_build_array('auto',p_id,p_revision,p_evidence)::text,'UTF8')),'hex');
 SELECT * INTO old FROM app.economic_relationship_requests WHERE tenant_id=r.tenant_id AND request_id=p_request;
 IF FOUND THEN
  IF old.actor_id<>app.tenant_actor_id() OR old.digest<>signature THEN RAISE EXCEPTION 'Relationship request conflict' USING ERRCODE='40001';END IF;
  RETURN app.economic_value(p_ids,old.relationship_id);
 END IF;
 IF r.revision<>p_revision OR s->>'evidence_revision' IS DISTINCT FROM p_evidence THEN RAISE EXCEPTION 'Relationship evidence changed' USING ERRCODE='40001';END IF;
 -- No current provider adapter delivers an explicit verified economic link.
 -- Heuristics and an already confirmed canonical identity are not that proof.
 IF r.state NOT IN('confirmed','rejected') THEN
  UPDATE app.economic_relationships SET state='needs_review',revision=revision+1,evidence_codes=ARRAY['no_verified_source_link'],updated_at=clock_timestamp() WHERE id=r.id;
  PERFORM app.economic_record(r.id,NULL,'no_verified_source_link');
 END IF;
 INSERT INTO app.economic_relationship_requests VALUES(r.tenant_id,p_request,r.id,r.workspace_id,r.target_workspace_id,app.tenant_actor_id(),signature);
 RETURN app.economic_value(p_ids,r.id);
END $$;
CREATE FUNCTION app.economic_list(p_ids uuid[],p_limit integer,p_after uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE ids uuid[];selected uuid;items jsonb='[]';BEGIN
 PERFORM app.analytics_owner_authority(p_ids);
 IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 25 THEN RAISE EXCEPTION 'Invalid relationship page' USING ERRCODE='23514';END IF;
 SELECT array_agg(id ORDER BY id) INTO ids FROM(SELECT id FROM app.economic_relationships WHERE tenant_id=app.current_tenant_id()
  AND workspace_id=ANY(p_ids) AND(target_workspace_id IS NULL OR target_workspace_id=ANY(p_ids)) AND(p_after IS NULL OR id>p_after) ORDER BY id LIMIT p_limit+1) page;
 FOR selected IN SELECT id FROM unnest(ids[1:p_limit]) x(id) LOOP items=items||jsonb_build_array(app.economic_value(p_ids,selected));END LOOP;
 RETURN jsonb_build_object('items',items,'next_cursor',CASE WHEN cardinality(ids)>p_limit THEN ids[p_limit] ELSE NULL END,'coverage','bounded_local_window');
END $$;
CREATE FUNCTION app.economic_history(p_ids uuid[],p_id uuid,p_after integer,p_limit integer) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE rows jsonb;BEGIN
 PERFORM app.economic_value(p_ids,p_id);
 IF p_after IS NULL OR p_after<0 OR p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 25 THEN RAISE EXCEPTION 'Invalid relationship history page' USING ERRCODE='23514';END IF;
 SELECT coalesce(jsonb_agg(record||jsonb_build_object('id',id,'relationship_id',relationship_id,'reason',reason,'actor_id',actor_id,'recorded_at',recorded_at) ORDER BY revision),'[]') INTO rows
 FROM(SELECT * FROM app.economic_relationship_history WHERE tenant_id=app.current_tenant_id() AND relationship_id=p_id AND revision>p_after ORDER BY revision LIMIT p_limit+1) page;
 RETURN jsonb_build_object('items',CASE WHEN jsonb_array_length(rows)>p_limit THEN rows- p_limit ELSE rows END,
  'next_revision',CASE WHEN jsonb_array_length(rows)>p_limit THEN(rows->(p_limit-1)->>'revision')::integer ELSE NULL END);
END $$;
CREATE FUNCTION app.economic_invalidate(p_source uuid,p_reason text) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE selected uuid;r app.economic_relationships;BEGIN
 FOR selected IN SELECT id FROM app.economic_relationships WHERE source_id=p_source OR target_id=p_source ORDER BY id LOOP
  SELECT * INTO r FROM app.economic_relationships WHERE id=selected FOR UPDATE;
  IF r.state='invalidated' THEN CONTINUE;END IF;
  UPDATE app.economic_relationships SET state=CASE WHEN state='confirmed' THEN 'invalidated' ELSE 'needs_review' END,
   revision=revision+1,updated_at=clock_timestamp(),evidence_codes=ARRAY[p_reason] WHERE id=r.id;
  PERFORM app.economic_record(r.id,NULL,p_reason);
 END LOOP;
END $$;
CREATE FUNCTION app.economic_source_changed() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 IF ROW(NEW.source_revision,NEW.allocation_revision,NEW.classification_revision) IS DISTINCT FROM ROW(OLD.source_revision,OLD.allocation_revision,OLD.classification_revision) THEN
  PERFORM app.economic_invalidate(NEW.id,'source_changed');END IF;RETURN NEW;END $$;
CREATE TRIGGER economic_source_changed AFTER UPDATE OF source_revision,allocation_revision,classification_revision ON app.transactions FOR EACH ROW EXECUTE FUNCTION app.economic_source_changed();
CREATE FUNCTION app.economic_identity_changed() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 IF NEW.transaction_id IS NOT NULL THEN PERFORM app.economic_invalidate(NEW.transaction_id,'identity_changed');END IF;RETURN NEW;END $$;
CREATE TRIGGER economic_identity_changed AFTER INSERT ON app.reconciliation_transaction_links FOR EACH ROW EXECUTE FUNCTION app.economic_identity_changed();
"""


PRIVACY = r"""
ALTER FUNCTION app.privacy_scope_authority(uuid,uuid,text,jsonb) RENAME TO privacy_scope_authority_pre_economic;
REVOKE ALL ON FUNCTION app.privacy_scope_authority_pre_economic(uuid,uuid,text,jsonb) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.privacy_scope_authority(p_tenant uuid,p_actor uuid,p_kind text,p_scope jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE result jsonb;workspace uuid;selected uuid;proof jsonb;roots jsonb='[]';count integer=0;BEGIN
 IF p_kind='export' AND p_scope->>'kind'='workspace' THEN
  PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 END IF;
 result=app.privacy_scope_authority_pre_economic(p_tenant,p_actor,p_kind,p_scope);
 IF result IS NULL OR p_kind<>'export' OR p_scope->>'kind'<>'workspace' THEN RETURN result;END IF;
 workspace=(result->>'workspace_id')::uuid;
 FOR selected IN SELECT DISTINCT id FROM(
  SELECT target_workspace_id AS id FROM app.economic_relationships WHERE tenant_id=p_tenant AND workspace_id=workspace
  UNION SELECT workspace_id FROM app.economic_relationships WHERE tenant_id=p_tenant AND target_workspace_id=workspace
 ) related WHERE id IS NOT NULL AND id<>workspace ORDER BY id LIMIT 101 LOOP
  count=count+1;IF count>100 THEN RETURN NULL;END IF;
  proof=app.privacy_owner_proof(p_tenant,p_actor,selected,true);IF proof IS NULL THEN RETURN NULL;END IF;
  roots=roots||jsonb_build_array(jsonb_build_array(selected,proof));
 END LOOP;
 IF roots='[]'::jsonb THEN RETURN result;END IF;
 RETURN jsonb_set(result,'{proof}',result->'proof'||jsonb_build_object('economic_roots',roots));
END $$;
REVOKE ALL ON FUNCTION app.privacy_scope_authority(uuid,uuid,text,jsonb) FROM PUBLIC,fincopilot_app;
ALTER FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) RENAME TO privacy_export_rows_pre_economic;
REVOKE ALL ON FUNCTION app.privacy_export_rows_pre_economic(uuid,uuid,uuid,integer,text) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.privacy_export_rows(p_tenant uuid,p_actor uuid,p_workspace uuid,p_section integer,p_cursor text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE base jsonb;extra jsonb;result jsonb;BEGIN
 base=app.privacy_export_rows_pre_economic(p_tenant,p_actor,p_workspace,p_section,p_cursor);
 IF p_section<>7 THEN RETURN base;END IF;
 SELECT coalesce(jsonb_agg(value ORDER BY key),'[]') INTO extra FROM(
  SELECT 'economic:'||h.id::text AS key,jsonb_build_object('key','economic:'||h.id::text,
   'value',h.record||jsonb_build_object('record_type','economic_relationship_revision','id',h.id,'relationship_id',h.relationship_id,'reason',h.reason,'actor_id',h.actor_id,'recorded_at',h.recorded_at)) AS value
  FROM app.economic_relationship_history h WHERE h.tenant_id=p_tenant AND(h.workspace_id=p_workspace OR h.target_workspace_id=p_workspace)
   AND(p_cursor IS NULL OR 'economic:'||h.id::text>p_cursor)
  ORDER BY h.id LIMIT 25) page;
 SELECT coalesce(jsonb_agg(value ORDER BY value->>'key'),'[]') INTO result FROM(
  SELECT value FROM jsonb_array_elements(base||extra) x(value)
   WHERE p_cursor IS NULL OR value->>'key'>p_cursor ORDER BY value->>'key' LIMIT 25) page;
 RETURN result;
END $$;
REVOKE ALL ON FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) FROM PUBLIC,fincopilot_app;
ALTER FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) RENAME TO privacy_erase_pre_economic;
REVOKE ALL ON FUNCTION worker.privacy_erase_pre_economic(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION worker.privacy_erase(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE claim jsonb;j app.privacy_jobs;removed integer;BEGIN
 claim=worker.privacy_claim(p_principal,p_tenant,p_id,p_claim);IF claim ? 'terminal' THEN RETURN claim;END IF;
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=p_tenant AND id=p_id FOR UPDATE;
 IF j.kind<>'delete' THEN RAISE EXCEPTION 'Privacy operation denied' USING ERRCODE='42501';END IF;
 IF NOT app.privacy_cross_scope(p_tenant,j.workspace_id) THEN
  DELETE FROM app.economic_relationship_requests WHERE ctid IN(SELECT ctid FROM app.economic_relationship_requests WHERE tenant_id=p_tenant AND(workspace_id=j.workspace_id OR target_workspace_id=j.workspace_id) LIMIT 128);
  GET DIAGNOSTICS removed=ROW_COUNT;
  IF removed=0 THEN
   DELETE FROM app.economic_relationship_history WHERE ctid IN(SELECT ctid FROM app.economic_relationship_history WHERE tenant_id=p_tenant AND(workspace_id=j.workspace_id OR target_workspace_id=j.workspace_id) LIMIT 128);
   GET DIAGNOSTICS removed=ROW_COUNT;
  END IF;
  IF removed=0 THEN
   DELETE FROM app.economic_relationships WHERE ctid IN(SELECT ctid FROM app.economic_relationships WHERE tenant_id=p_tenant AND(workspace_id=j.workspace_id OR target_workspace_id=j.workspace_id) LIMIT 128);
   GET DIAGNOSTICS removed=ROW_COUNT;
  END IF;
  IF removed>0 THEN UPDATE app.privacy_jobs SET local_state='running',reason='working',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;RETURN jsonb_build_object('continue',true);END IF;
 END IF;
 RETURN worker.privacy_erase_pre_economic(p_principal,p_tenant,p_id,p_claim);
END $$;
REVOKE ALL ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;
DO $$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN
 REVOKE ALL ON FUNCTION worker.privacy_erase_pre_economic(uuid,uuid,uuid,uuid) FROM fincopilot_worker;
 GRANT EXECUTE ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) TO fincopilot_worker;
END IF;END $$;
"""


DEMO_RESET = r"""
ALTER FUNCTION app.demo_reset_batch(uuid,text) RENAME TO demo_reset_batch_pre_economic;
REVOKE ALL ON FUNCTION app.demo_reset_batch_pre_economic(uuid,text) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.demo_reset_batch(p_id uuid,p_instance text) RETURNS integer
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE d app.demo_datasets;resource record;connection_ids uuid[];selected uuid[];removed integer;
BEGIN
 -- Every relationship mutation uses this same mutex. Keep it through the
 -- original atomic reset loop so no new receipt can race a completed drain.
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM app.demo_require_environment(p_instance);
 SELECT * INTO d FROM app.demo_datasets WHERE tenant_id=app.current_tenant_id()
  AND owner_user_id=app.tenant_actor_id() AND id=p_id AND instance_id=p_instance FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Demo access denied' USING ERRCODE='42501';END IF;
 -- These are the unchanged0028 environment/dataset/Owner/provenance gates,
 -- repeated before any new child write rather than weakening the original port.
 FOR resource IN SELECT r.workspace_id,r.connection_id FROM app.demo_resources r
  WHERE r.tenant_id=d.tenant_id AND r.dataset_id=d.id ORDER BY r.connection_id FOR UPDATE LOOP
  PERFORM app.finance_require_owner(resource.workspace_id);
  PERFORM 1 FROM app.connections c WHERE c.tenant_id=d.tenant_id AND c.id=resource.connection_id
   AND c.workspace_id=resource.workspace_id AND c.provider_namespace_id=d.namespace_id
   AND c.namespace=d.owner_user_id AND c.provider='mock' FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Demo provenance denied' USING ERRCODE='42501';END IF;
 END LOOP;
 SELECT coalesce(array_agg(r.connection_id),'{}'::uuid[]) INTO connection_ids FROM app.demo_resources r
  WHERE r.tenant_id=d.tenant_id AND r.dataset_id=d.id;
 IF EXISTS(SELECT 1 FROM app.connections c WHERE c.tenant_id=d.tenant_id AND c.provider_namespace_id=d.namespace_id
  AND NOT(c.id=ANY(connection_ids))) THEN RAISE EXCEPTION 'Unregistered source retained' USING ERRCODE='42501';END IF;
 PERFORM a.id FROM app.accounts a WHERE a.tenant_id=d.tenant_id AND a.connection_id=ANY(connection_ids) ORDER BY a.id FOR UPDATE;
 SELECT array_agg(id ORDER BY id) INTO selected FROM(
  SELECT r.id FROM app.economic_relationships r WHERE r.tenant_id=d.tenant_id AND EXISTS(
   SELECT 1 FROM app.transactions t JOIN app.accounts a ON(a.tenant_id,a.id)=(t.tenant_id,t.account_id)
    WHERE t.tenant_id=d.tenant_id AND t.id IN(r.source_id,r.target_id) AND a.connection_id=ANY(connection_ids))
  ORDER BY r.id LIMIT 128 FOR UPDATE OF r) bounded;
 IF cardinality(selected)>0 THEN
  -- The existing deferred completion guard still forbids committing only child
  -- removal. Only the original finalizer can delete the dataset and its marker.
  INSERT INTO app.demo_reset_batches VALUES(d.tenant_id,d.id) ON CONFLICT DO NOTHING;
  DELETE FROM app.economic_relationship_requests WHERE ctid IN(SELECT ctid FROM app.economic_relationship_requests
   WHERE tenant_id=d.tenant_id AND relationship_id=ANY(selected) LIMIT 128);
  GET DIAGNOSTICS removed=ROW_COUNT;
  IF removed=0 THEN
   DELETE FROM app.economic_relationship_history WHERE ctid IN(SELECT ctid FROM app.economic_relationship_history
    WHERE tenant_id=d.tenant_id AND relationship_id=ANY(selected) LIMIT 128);
   GET DIAGNOSTICS removed=ROW_COUNT;
  END IF;
  IF removed=0 THEN
   DELETE FROM app.economic_relationships WHERE tenant_id=d.tenant_id AND id=ANY(selected);
   GET DIAGNOSTICS removed=ROW_COUNT;
  END IF;
  IF removed>0 THEN RETURN removed;END IF;
 END IF;
 RETURN app.demo_reset_batch_pre_economic(p_id,p_instance);
END $$;
REVOKE ALL ON FUNCTION app.demo_reset_batch(uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.demo_reset_batch(uuid,text) TO fincopilot_app;
"""
