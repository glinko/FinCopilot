"""Independent purpose reviews, uncertain transfer reviews and explicit expense disclosure."""

from alembic import op

revision = "p117_0025"
down_revision = "p116_0024"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(FUNCTIONS)
    op.execute(DISCLOSURE)
    for table in (
        "attribution_source_versions",
        "purpose_reviews",
        "transfer_reviews",
        "business_projections",
        "projection_revocations",
    ):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(
            f"CREATE TRIGGER append_only BEFORE UPDATE ON app.{table} FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update()"
        )
    public = (
        "attribution_snapshot(uuid)",
        "attribution_review(uuid,text,integer,text,text,uuid,jsonb)",
        "attribution_history(uuid,integer,integer)",
        "transfer_context(uuid[],integer)",
        "transfer_review(uuid,uuid,text,text,integer,text,uuid)",
        "business_projection_grant(uuid,text,uuid,uuid,uuid)",
        "business_projection_read(uuid)",
        "business_projection_list(uuid,integer,integer)",
        "business_projection_revoke(uuid)",
        "reconciliation_apply(uuid,uuid,uuid,integer,text,uuid)",
    )
    for signature in public + (
        "attribution_lock(uuid)",
        "attribution_raw(uuid)",
        "business_projection_value(uuid)",
        "membership_disclosure_version()",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
    for signature in public:
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Attribution history requires reviewed forward repair or protected restore")


SCHEMA = r"""
ALTER TABLE app.memberships ADD COLUMN disclosure_version integer NOT NULL DEFAULT 1 CHECK(disclosure_version>0);
ALTER TABLE app.memberships ADD CONSTRAINT membership_disclosure_identity UNIQUE(tenant_id,workspace_id,user_id,id);
CREATE FUNCTION app.membership_disclosure_version() RETURNS trigger LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 IF NEW IS DISTINCT FROM OLD THEN NEW.disclosure_version=OLD.disclosure_version+1; END IF;
 RETURN NEW; END $$;
CREATE TRIGGER disclosure_generation BEFORE UPDATE ON app.memberships FOR EACH ROW EXECUTE FUNCTION app.membership_disclosure_version();
-- One indexed bank-version parent for all derivatives, including empty histories.
CREATE TABLE app.attribution_source_versions(
 tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,transaction_id uuid NOT NULL,source_revision integer NOT NULL,
 PRIMARY KEY(tenant_id,workspace_id,transaction_id,source_revision),
 FOREIGN KEY(tenant_id,workspace_id,transaction_id,source_revision) REFERENCES app.transaction_versions(tenant_id,source_workspace_id,transaction_id,revision) ON DELETE CASCADE
);
CREATE TABLE app.purpose_reviews(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,transaction_id uuid NOT NULL,
 source_revision integer NOT NULL,allocation_revision integer NOT NULL,revision integer NOT NULL CHECK(revision>0),
 purpose text NOT NULL CHECK(purpose IN ('personal','business','mixed','transfer','unknown')),
 state text NOT NULL CHECK(state IN ('confirmed','rejected')),legacy_digest text NOT NULL,input_token text NOT NULL,
 request_id uuid NOT NULL,request_digest text NOT NULL,actor_id uuid NOT NULL,recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,id),UNIQUE(tenant_id,transaction_id,revision),UNIQUE(tenant_id,request_id),
 FOREIGN KEY(tenant_id,workspace_id,transaction_id,source_revision) REFERENCES app.attribution_source_versions(tenant_id,workspace_id,transaction_id,source_revision) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,actor_id) REFERENCES app.tenant_memberships(tenant_id,user_id)
);
CREATE TABLE app.transfer_reviews(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,left_id uuid NOT NULL,right_id uuid,
 left_workspace uuid NOT NULL,right_workspace uuid,left_source integer NOT NULL,right_source integer,
 left_token text NOT NULL,right_token text,pair_key text NOT NULL,revision integer NOT NULL CHECK(revision>0),
 state text NOT NULL CHECK(state IN ('confirmed','rejected')),request_id uuid NOT NULL,actor_id uuid NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 CHECK((right_id IS NULL)=(right_token IS NULL) AND (right_id IS NULL)=(right_workspace IS NULL) AND (right_id IS NULL)=(right_source IS NULL)),
 CHECK(right_id IS NULL OR left_id<right_id),UNIQUE(tenant_id,pair_key,revision),UNIQUE(tenant_id,request_id),
 FOREIGN KEY(tenant_id,left_workspace,left_id,left_source) REFERENCES app.attribution_source_versions(tenant_id,workspace_id,transaction_id,source_revision) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,right_workspace,right_id,right_source) REFERENCES app.attribution_source_versions(tenant_id,workspace_id,transaction_id,source_revision) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,actor_id) REFERENCES app.tenant_memberships(tenant_id,user_id)
);
CREATE TABLE app.business_projections(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,transaction_id uuid NOT NULL,
 source_revision integer NOT NULL,input_token text NOT NULL,business_id uuid NOT NULL,recipient_id uuid NOT NULL,
 membership_id uuid NOT NULL,membership_version integer NOT NULL,grantor_id uuid NOT NULL,grantor_version integer NOT NULL,
 recipient_version integer NOT NULL,tenant_version integer NOT NULL,consent_id uuid NOT NULL,consent_revision integer NOT NULL,
 projection jsonb NOT NULL,request_id uuid NOT NULL,recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,id),UNIQUE(tenant_id,request_id),
 FOREIGN KEY(tenant_id,workspace_id,transaction_id,source_revision) REFERENCES app.attribution_source_versions(tenant_id,workspace_id,transaction_id,source_revision) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,business_id,recipient_id,membership_id) REFERENCES app.memberships(tenant_id,workspace_id,user_id,id),
 FOREIGN KEY(tenant_id,grantor_id) REFERENCES app.tenant_memberships(tenant_id,user_id),
 FOREIGN KEY(tenant_id,consent_id) REFERENCES app.consents(tenant_id,id)
);
CREATE INDEX business_projection_recipient ON app.business_projections(tenant_id,business_id,recipient_id,id);
CREATE INDEX purpose_source_version ON app.purpose_reviews(tenant_id,workspace_id,transaction_id,source_revision);
CREATE INDEX transfer_left_version ON app.transfer_reviews(tenant_id,left_workspace,left_id,left_source);
CREATE INDEX transfer_right_version ON app.transfer_reviews(tenant_id,right_workspace,right_id,right_source);
CREATE INDEX projection_source_version ON app.business_projections(tenant_id,workspace_id,transaction_id,source_revision);
CREATE TABLE app.projection_revocations(
 tenant_id uuid NOT NULL,projection_id uuid PRIMARY KEY,actor_id uuid NOT NULL,recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,projection_id) REFERENCES app.business_projections(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,actor_id) REFERENCES app.tenant_memberships(tenant_id,user_id)
);
"""

FUNCTIONS = r"""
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

CREATE FUNCTION app.attribution_review(p_target uuid,p_token text,p_expected integer,p_purpose text,p_state text,p_key uuid,p_parts jsonb) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE input jsonb;t app.transactions;old app.purpose_reviews;digest text;result uuid;business_count integer;personal_count integer;bad boolean;
BEGIN
 PERFORM app.attribution_lock(p_target);input=app.attribution_raw(p_target);
 IF p_key IS NULL OR p_expected IS NULL OR p_expected<0 OR p_expected>=2147483647 OR p_purpose IS NULL OR p_purpose NOT IN ('personal','business','mixed','transfer','unknown')
  OR p_state IS NULL OR p_state NOT IN ('confirmed','rejected') OR (p_state='rejected' AND p_parts IS NOT NULL) THEN RAISE EXCEPTION 'Invalid purpose review' USING ERRCODE='23514'; END IF;
 digest=encode(sha256(convert_to(jsonb_build_array(p_target,p_token,p_expected,p_purpose,p_state,p_parts)::text,'UTF8')),'hex');
 SELECT * INTO old FROM app.purpose_reviews WHERE tenant_id=app.current_tenant_id() AND request_id=p_key;
 IF FOUND THEN
  IF old.actor_id<>app.tenant_actor_id() OR old.request_digest<>digest THEN RAISE EXCEPTION 'Purpose replay conflict' USING ERRCODE='40001'; END IF;
  IF old.source_revision<>(input->>'source_revision')::integer OR old.allocation_revision<>(input->>'allocation_revision')::integer OR old.legacy_digest<>input->>'legacy_digest' THEN RAISE EXCEPTION 'Stale purpose replay' USING ERRCODE='40001'; END IF;
  RETURN old.id;
 END IF;
 IF p_token IS DISTINCT FROM input->>'input_token' OR p_expected<>(input->>'review_revision')::integer THEN RAISE EXCEPTION 'Purpose revision conflict' USING ERRCODE='40001'; END IF;
 IF p_parts IS NOT NULL THEN PERFORM app.finance_finalize((input->>'workspace_id')::uuid,p_target,(input->>'source_revision')::integer,(input->>'allocation_revision')::integer,p_parts); END IF;
 SELECT * INTO t FROM app.transactions WHERE tenant_id=app.current_tenant_id() AND id=p_target;
 IF p_state='confirmed' AND p_purpose IN ('business','mixed','personal') THEN
  SELECT count(*) FILTER(WHERE x.purpose='business'),count(*) FILTER(WHERE x.purpose='personal'),
   COALESCE(bool_or(x.purpose='unknown' OR (x.purpose='business' AND w.type<>'business')),false)
   INTO business_count,personal_count,bad FROM app.transaction_allocations x JOIN app.workspaces w ON w.tenant_id=x.tenant_id AND w.id=x.workspace_id
   WHERE x.tenant_id=t.tenant_id AND x.set_id=t.active_allocation_set_id;
  IF bad OR (p_purpose IN ('business','mixed') AND (t.allocation_state<>'finalized' OR business_count=0))
   OR (p_purpose='business' AND personal_count>0) OR (p_purpose='mixed' AND personal_count=0) OR (p_purpose='personal' AND business_count>0)
   THEN RAISE EXCEPTION 'Purpose requires matching explicit allocations' USING ERRCODE='23514'; END IF;
 END IF;
 INSERT INTO app.attribution_source_versions VALUES(t.tenant_id,t.source_workspace_id,t.id,t.source_revision) ON CONFLICT DO NOTHING;
 INSERT INTO app.purpose_reviews(tenant_id,workspace_id,transaction_id,source_revision,allocation_revision,revision,purpose,state,legacy_digest,input_token,request_id,request_digest,actor_id)
 VALUES(t.tenant_id,t.source_workspace_id,t.id,t.source_revision,t.allocation_revision,p_expected+1,p_purpose,p_state,input->>'legacy_digest',p_token,p_key,digest,app.tenant_actor_id()) RETURNING id INTO result;
 RETURN result;
END $$;

CREATE FUNCTION app.attribution_history(p_target uuid,p_limit integer,p_offset integer) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE result jsonb;BEGIN
 PERFORM app.attribution_lock(p_target);
 IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 100 OR p_offset IS NULL OR p_offset NOT BETWEEN 0 AND 10000 THEN RAISE EXCEPTION 'Invalid history bounds' USING ERRCODE='23514'; END IF;
 SELECT COALESCE(jsonb_agg(to_jsonb(r) ORDER BY revision DESC),'[]') INTO result FROM(
  SELECT id,revision,source_revision,allocation_revision,purpose,state,actor_id,recorded_at FROM app.purpose_reviews
  WHERE tenant_id=app.current_tenant_id() AND transaction_id=p_target ORDER BY revision DESC LIMIT p_limit OFFSET p_offset) r;
 RETURN result;
END $$;

CREATE FUNCTION app.transfer_context(p_workspaces uuid[],p_limit integer) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE ws uuid;target uuid;rows jsonb='[]';reviews jsonb;ids uuid[];BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 100 OR cardinality(p_workspaces) IS NULL OR cardinality(p_workspaces) NOT BETWEEN 1 AND 100 THEN RAISE EXCEPTION 'Invalid transfer window' USING ERRCODE='23514'; END IF;
 FOR ws IN SELECT DISTINCT unnest(p_workspaces) ORDER BY 1 LOOP PERFORM app.finance_require_owner(ws);PERFORM app.privacy_require_consent(ws,'financial_data');END LOOP;
 FOR target IN SELECT t.id FROM app.transactions t JOIN app.transaction_versions v ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision
  WHERE t.tenant_id=app.current_tenant_id() AND t.source_workspace_id=ANY(p_workspaces) AND app.reconciliation_current(t.tenant_id,t.id,'transaction')
  ORDER BY v.transaction_date DESC,t.id LIMIT p_limit+1 LOOP
  PERFORM app.attribution_lock(target);rows=rows||jsonb_build_array(app.attribution_raw(target));
 END LOOP;
 SELECT array_agg((value->>'id')::uuid) INTO ids FROM jsonb_array_elements(rows);
 SELECT COALESCE(jsonb_agg(to_jsonb(r)),'[]') INTO reviews FROM(
  SELECT DISTINCT ON (pair_key) left_id,right_id,left_token,right_token,revision,state FROM app.transfer_reviews
  WHERE tenant_id=app.current_tenant_id() AND left_id=ANY(ids) AND (right_id IS NULL OR right_id=ANY(ids)) ORDER BY pair_key,revision DESC) r;
 RETURN jsonb_build_object('rows',rows,'reviews',reviews,'incomplete',jsonb_array_length(rows)>p_limit);
END $$;

CREATE FUNCTION app.transfer_review(p_left uuid,p_right uuid,p_left_token text,p_right_token text,p_expected integer,p_state text,p_key uuid) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a jsonb;b jsonb;old app.transfer_reviews;pair text;current_revision integer;result uuid;eligible boolean;
BEGIN
 PERFORM app.attribution_lock(p_left);a=app.attribution_raw(p_left);
 IF p_right IS NOT NULL THEN PERFORM app.attribution_lock(p_right);b=app.attribution_raw(p_right);END IF;
 IF p_key IS NULL OR p_expected IS NULL OR p_expected<0 OR p_expected>=2147483647 OR p_state IS NULL OR p_state NOT IN ('confirmed','rejected')
  OR (p_right IS NOT NULL AND p_left>=p_right) OR (p_right IS NULL AND p_right_token IS NOT NULL) THEN RAISE EXCEPTION 'Invalid transfer review' USING ERRCODE='23514'; END IF;
 IF p_left_token IS DISTINCT FROM a->>'input_token' OR p_right_token IS DISTINCT FROM b->>'input_token' THEN RAISE EXCEPTION 'Transfer source conflict' USING ERRCODE='40001'; END IF;
 pair=p_left::text||':'||COALESCE(p_right::text,'');
 SELECT * INTO old FROM app.transfer_reviews WHERE tenant_id=app.current_tenant_id() AND request_id=p_key;
 IF FOUND THEN
  IF ROW(old.pair_key,old.left_token,old.right_token,old.revision,old.state,old.actor_id) IS DISTINCT FROM ROW(pair,p_left_token,p_right_token,p_expected+1,p_state,app.tenant_actor_id()) THEN RAISE EXCEPTION 'Transfer replay conflict' USING ERRCODE='40001'; END IF;
  RETURN old.id;
 END IF;
 SELECT COALESCE(max(revision),0) INTO current_revision FROM app.transfer_reviews WHERE tenant_id=app.current_tenant_id() AND pair_key=pair;
 IF current_revision<>p_expected THEN RAISE EXCEPTION 'Transfer decision conflict' USING ERRCODE='40001'; END IF;
 eligible=a->>'status'<>'removed' AND (a->>'amount_minor')::numeric<>0;
 IF p_right IS NOT NULL THEN eligible=eligible AND b->>'status'<>'removed' AND a->>'account_id'<>b->>'account_id'
  AND a->>'currency'=b->>'currency' AND a->>'currency_exponent'=b->>'currency_exponent'
  AND (a->>'amount_minor')::numeric=-(b->>'amount_minor')::numeric AND abs((a->>'date')::date-(b->>'date')::date)<=3;
 ELSE eligible=eligible AND (
  (a->'decision'->>'purpose'='transfer' AND a->'decision'->>'source_revision'=a->>'source_revision' AND a->'decision'->>'allocation_revision'=a->>'allocation_revision' AND a->'decision'->>'legacy_digest'=a->>'legacy_digest')
  OR (a->'legacy'->>'provenance' IN ('user_confirmed','accountant_reviewed') AND a->'legacy'->>'source_revision'=a->>'source_revision' AND a->'legacy'->>'economic_type' IN ('transfer','credit_card_repayment','owner_related')));
 END IF;
 IF p_state='confirmed' AND eligible IS DISTINCT FROM true THEN RAISE EXCEPTION 'Transfer evidence no longer qualifies' USING ERRCODE='23514'; END IF;
 INSERT INTO app.attribution_source_versions VALUES(app.current_tenant_id(),(a->>'workspace_id')::uuid,p_left,(a->>'source_revision')::integer) ON CONFLICT DO NOTHING;
 IF p_right IS NOT NULL THEN INSERT INTO app.attribution_source_versions VALUES(app.current_tenant_id(),(b->>'workspace_id')::uuid,p_right,(b->>'source_revision')::integer) ON CONFLICT DO NOTHING;END IF;
 INSERT INTO app.transfer_reviews(tenant_id,left_id,right_id,left_workspace,right_workspace,left_source,right_source,left_token,right_token,pair_key,revision,state,request_id,actor_id)
 VALUES(app.current_tenant_id(),p_left,p_right,(a->>'workspace_id')::uuid,(b->>'workspace_id')::uuid,(a->>'source_revision')::integer,(b->>'source_revision')::integer,p_left_token,p_right_token,pair,p_expected+1,p_state,p_key,app.tenant_actor_id()) RETURNING id INTO result;
 RETURN result;
END $$;

ALTER FUNCTION app.reconciliation_apply(uuid,uuid,uuid,integer,text,uuid) RENAME TO reconciliation_apply_pre_attribution;
REVOKE ALL ON FUNCTION app.reconciliation_apply_pre_attribution(uuid,uuid,uuid,integer,text,uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.reconciliation_apply(p_observation uuid,p_canonical_binding uuid,p_transaction uuid,p_expected integer,p_operation text,p_key uuid) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE result uuid;shadow uuid;BEGIN
 result=app.reconciliation_apply_pre_attribution(p_observation,p_canonical_binding,p_transaction,p_expected,p_operation,p_key);
 SELECT transaction_id INTO shadow FROM app.reconciliation_observations WHERE tenant_id=app.current_tenant_id() AND id=p_observation;
 IF p_operation IN ('same_transaction','pending_posted') AND shadow IS DISTINCT FROM p_transaction AND (
  EXISTS(SELECT 1 FROM app.purpose_reviews WHERE tenant_id=app.current_tenant_id() AND transaction_id=shadow)
  OR EXISTS(SELECT 1 FROM app.transfer_reviews WHERE tenant_id=app.current_tenant_id() AND (left_id=shadow OR right_id=shadow))
  OR EXISTS(SELECT 1 FROM app.business_projections WHERE tenant_id=app.current_tenant_id() AND transaction_id=shadow)) THEN
  RAISE EXCEPTION 'Attribution history needs explicit resolution' USING ERRCODE='40001';END IF;
 RETURN result;
END $$;
"""

DISCLOSURE = r"""
CREATE FUNCTION app.business_projection_grant(p_target uuid,p_token text,p_business uuid,p_recipient uuid,p_key uuid) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE input jsonb;t app.transactions;m app.memberships;c app.consents;g app.business_projections;
 grantor_version integer;recipient_version integer;tv integer;amount bigint;result uuid;
BEGIN
 PERFORM app.attribution_lock(p_target);input=app.attribution_raw(p_target);
 PERFORM app.finance_require_owner(p_business);
 IF NOT EXISTS(SELECT 1 FROM infra.environment_guard WHERE singleton AND data_mode='synthetic') THEN RAISE EXCEPTION 'Sandbox disclosure only' USING ERRCODE='42501';END IF;
 SELECT * INTO m FROM app.memberships WHERE tenant_id=app.current_tenant_id() AND workspace_id=p_business AND user_id=p_recipient AND role='Accountant' FOR SHARE;
 IF NOT FOUND OR NOT EXISTS(SELECT 1 FROM app.workspaces WHERE tenant_id=m.tenant_id AND id=p_business AND type='business') THEN RAISE EXCEPTION 'Projection recipient denied' USING ERRCODE='42501';END IF;
 SELECT version INTO recipient_version FROM app.tenant_memberships WHERE tenant_id=m.tenant_id AND user_id=p_recipient AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Projection recipient denied' USING ERRCODE='42501';END IF;
 SELECT version INTO grantor_version FROM app.tenant_memberships WHERE tenant_id=m.tenant_id AND user_id=app.tenant_actor_id() AND status='active' FOR SHARE;
 SELECT version INTO tv FROM app.tenants WHERE id=m.tenant_id AND status='active' FOR SHARE;
 IF p_key IS NULL THEN RAISE EXCEPTION 'Invalid projection key' USING ERRCODE='23514';END IF;
 IF p_token IS DISTINCT FROM input->>'input_token' THEN RAISE EXCEPTION 'Projection source conflict' USING ERRCODE='40001';END IF;
 SELECT * INTO g FROM app.business_projections WHERE tenant_id=m.tenant_id AND request_id=p_key;
 IF FOUND THEN
  IF ROW(g.transaction_id,g.input_token,g.business_id,g.recipient_id,g.grantor_id) IS DISTINCT FROM ROW(p_target,p_token,p_business,p_recipient,app.tenant_actor_id()) THEN RAISE EXCEPTION 'Projection replay conflict' USING ERRCODE='40001';END IF;
  IF EXISTS(SELECT 1 FROM app.projection_revocations WHERE tenant_id=g.tenant_id AND projection_id=g.id) OR g.membership_version<>m.disclosure_version
   OR g.grantor_version<>grantor_version OR g.recipient_version<>recipient_version OR g.tenant_version<>tv
   OR NOT EXISTS(SELECT 1 FROM app.consents WHERE tenant_id=g.tenant_id AND id=g.consent_id AND revision=g.consent_revision AND revoked_at IS NULL) THEN RAISE EXCEPTION 'Stale projection replay' USING ERRCODE='42501';END IF;
  RETURN g.id;
 END IF;
 SELECT * INTO t FROM app.transactions WHERE tenant_id=m.tenant_id AND id=p_target;
 IF input->>'status'<>'posted' OR (input->>'amount_minor')::bigint>=0 OR input->>'allocation_state'<>'finalized'
  OR input->'decision'->>'purpose' NOT IN ('business','mixed') OR input->'decision' IS NULL OR input->'decision'='null'::jsonb
  OR input->'decision'->>'source_revision' IS DISTINCT FROM input->>'source_revision'
  OR input->'decision'->>'allocation_revision' IS DISTINCT FROM input->>'allocation_revision'
  OR input->'decision'->>'legacy_digest' IS DISTINCT FROM input->>'legacy_digest'
  OR input->'legacy'->>'economic_type' IS DISTINCT FROM 'expense' OR input->'legacy'->>'source_revision' IS DISTINCT FROM input->>'source_revision'
  OR input->'legacy'->>'provenance' NOT IN ('user_confirmed','accountant_reviewed') THEN RAISE EXCEPTION 'Confirmed business expense required' USING ERRCODE='23514';END IF;
 SELECT sum(amount_minor)::bigint INTO amount FROM app.transaction_allocations WHERE tenant_id=t.tenant_id AND set_id=t.active_allocation_set_id AND workspace_id=p_business AND purpose='business';
 IF amount IS NULL OR amount>=0 THEN RAISE EXCEPTION 'Confirmed business allocation required' USING ERRCODE='23514';END IF;
 SELECT * INTO c FROM app.consents WHERE tenant_id=t.tenant_id AND grantor_user_id=app.tenant_actor_id() AND workspace_id=t.source_workspace_id AND purpose='financial_data' AND revoked_at IS NULL FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Projection consent denied' USING ERRCODE='42501';END IF;
 INSERT INTO app.attribution_source_versions VALUES(t.tenant_id,t.source_workspace_id,t.id,t.source_revision) ON CONFLICT DO NOTHING;
 INSERT INTO app.business_projections(tenant_id,workspace_id,transaction_id,source_revision,input_token,business_id,recipient_id,membership_id,membership_version,grantor_id,grantor_version,recipient_version,tenant_version,consent_id,consent_revision,projection,request_id)
 VALUES(t.tenant_id,t.source_workspace_id,t.id,t.source_revision,p_token,p_business,p_recipient,m.id,m.disclosure_version,app.tenant_actor_id(),grantor_version,recipient_version,tv,c.id,c.revision,
 jsonb_build_object('business_id',p_business,'amount_minor',amount::text,'currency',input->>'currency','currency_exponent',(input->>'currency_exponent')::integer,'date',input->>'date','merchant',input->'merchant','purpose','business'),p_key) RETURNING id INTO result;
 RETURN result;
END $$;

CREATE FUNCTION app.business_projection_value(p_id uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE g app.business_projections;token text;BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 IF NOT EXISTS(SELECT 1 FROM infra.environment_guard WHERE singleton AND data_mode='synthetic') THEN RETURN NULL;END IF;
 SELECT * INTO g FROM app.business_projections WHERE tenant_id=app.current_tenant_id() AND id=p_id AND recipient_id=app.tenant_actor_id();
 IF NOT FOUND OR EXISTS(SELECT 1 FROM app.projection_revocations WHERE tenant_id=g.tenant_id AND projection_id=g.id) THEN RETURN NULL;END IF;
 PERFORM 1 FROM app.memberships WHERE tenant_id=g.tenant_id AND workspace_id=g.business_id AND user_id=g.recipient_id AND id=g.membership_id AND disclosure_version=g.membership_version AND role='Accountant' FOR SHARE;
 IF NOT FOUND THEN RETURN NULL;END IF;
 PERFORM 1 FROM app.tenant_memberships WHERE tenant_id=g.tenant_id AND user_id=g.grantor_id AND status='active' AND version=g.grantor_version FOR SHARE;
 IF NOT FOUND THEN RETURN NULL;END IF;
 PERFORM 1 FROM app.tenant_memberships WHERE tenant_id=g.tenant_id AND user_id=g.recipient_id AND status='active' AND version=g.recipient_version FOR SHARE;
 IF NOT FOUND THEN RETURN NULL;END IF;
 PERFORM 1 FROM app.tenants WHERE id=g.tenant_id AND status='active' AND version=g.tenant_version FOR SHARE;
 IF NOT FOUND THEN RETURN NULL;END IF;
 PERFORM 1 FROM app.workspaces w JOIN app.memberships m ON m.tenant_id=w.tenant_id AND m.workspace_id=w.id AND m.user_id=w.owner_user_id
  WHERE w.tenant_id=g.tenant_id AND w.id IN (g.workspace_id,g.business_id) AND w.owner_user_id=g.grantor_id AND m.role='Owner' FOR SHARE OF w,m;
 -- Check both roots independently even when they are different workspaces.
 IF (SELECT count(*) FROM app.workspaces w JOIN app.memberships m ON m.tenant_id=w.tenant_id AND m.workspace_id=w.id AND m.user_id=w.owner_user_id
  WHERE w.tenant_id=g.tenant_id AND w.id IN (g.workspace_id,g.business_id) AND w.owner_user_id=g.grantor_id AND m.role='Owner')<>(CASE WHEN g.workspace_id=g.business_id THEN 1 ELSE 2 END) THEN RETURN NULL;END IF;
 PERFORM 1 FROM app.consents WHERE tenant_id=g.tenant_id AND id=g.consent_id AND revision=g.consent_revision AND workspace_id=g.workspace_id AND grantor_user_id=g.grantor_id AND purpose='financial_data' AND revoked_at IS NULL FOR SHARE;
 IF NOT FOUND THEN RETURN NULL;END IF;
 PERFORM 1 FROM app.transactions WHERE tenant_id=g.tenant_id AND id=g.transaction_id FOR SHARE;
 -- Source ownership was checked against the grantor above. The recipient remains
 -- the actual actor: never reuse an Owner-only predicate or impersonate that Owner.
 IF EXISTS(SELECT 1 FROM app.reconciliation_transaction_links WHERE tenant_id=g.tenant_id AND transaction_id=g.transaction_id) THEN RETURN NULL;END IF;
 token=app.attribution_raw(g.transaction_id)->>'input_token';
 IF token IS DISTINCT FROM g.input_token THEN RETURN NULL;END IF;
 RETURN g.projection||jsonb_build_object('id',g.id);
END $$;

CREATE FUNCTION app.business_projection_read(p_id uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE result jsonb;BEGIN result=app.business_projection_value(p_id);IF result IS NULL THEN RAISE EXCEPTION 'Projection access denied' USING ERRCODE='42501';END IF;RETURN result;END $$;

CREATE FUNCTION app.business_projection_list(p_business uuid,p_limit integer,p_offset integer) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE result jsonb;BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 100 OR p_offset IS NULL OR p_offset NOT BETWEEN 0 AND 10000 THEN RAISE EXCEPTION 'Invalid projection bounds' USING ERRCODE='23514';END IF;
 PERFORM 1 FROM app.memberships m JOIN app.workspaces w ON w.tenant_id=m.tenant_id AND w.id=m.workspace_id
  WHERE m.tenant_id=app.current_tenant_id() AND m.workspace_id=p_business AND m.user_id=app.tenant_actor_id() AND m.role='Accountant' AND w.type='business' FOR SHARE OF m,w;
 IF NOT FOUND THEN RAISE EXCEPTION 'Projection access denied' USING ERRCODE='42501';END IF;
 SELECT COALESCE(jsonb_agg(value ORDER BY id),'[]') INTO result FROM(
  SELECT g.id,app.business_projection_value(g.id) AS value FROM app.business_projections g
  WHERE g.tenant_id=app.current_tenant_id() AND g.business_id=p_business AND g.recipient_id=app.tenant_actor_id()
   AND app.business_projection_value(g.id) IS NOT NULL ORDER BY g.id LIMIT p_limit OFFSET p_offset) visible;
 RETURN result;
END $$;

CREATE FUNCTION app.business_projection_revoke(p_id uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE g app.business_projections;BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT * INTO g FROM app.business_projections WHERE tenant_id=app.current_tenant_id() AND id=p_id AND grantor_id=app.tenant_actor_id();
 IF NOT FOUND THEN RAISE EXCEPTION 'Projection access denied' USING ERRCODE='42501';END IF;
 PERFORM app.finance_require_owner(g.workspace_id);
 INSERT INTO app.projection_revocations(tenant_id,projection_id,actor_id) VALUES(g.tenant_id,g.id,app.tenant_actor_id()) ON CONFLICT DO NOTHING;
END $$;
"""
