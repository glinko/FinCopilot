"""Derived recurring candidates and protected Owner decisions, with scoped privacy."""

from alembic import op

revision = "p210_0038"
down_revision = "p206_0037"
branch_labels = None
depends_on = None

PRIVATE = ("recurring_record(uuid,text)",)
PUBLIC = (
    "recurring_hint(uuid)",
    "recurring_snapshot(uuid[],uuid,uuid[])",
    "recurring_read(uuid[],uuid)",
    "recurring_put(uuid[],uuid,uuid[],jsonb,text)",
    "recurring_review(uuid[],uuid,jsonb)",
    "recurring_history(uuid[],uuid,integer,integer)",
    "recurring_list(uuid[],uuid[],integer,uuid)",
)


def upgrade() -> None:
    op.execute(SCHEMA)
    for table in ("recurring_series", "recurring_history", "recurring_requests"):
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
            f"REVOKE ALL ON FUNCTION app.{signature} FROM fincopilot_worker; END IF;END $$"
        )
    for signature in PUBLIC:
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Recurring review history requires forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.recurring_series(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,account_id uuid NOT NULL,
 key text NOT NULL CHECK(key ~ '^[a-f0-9]{64}$'),revision integer NOT NULL CHECK(revision BETWEEN 1 AND 2147483646),
 transaction_ids uuid[] NOT NULL CHECK(cardinality(transaction_ids) BETWEEN 1 AND 100),
 source_revision text NOT NULL,evidence_revision text NOT NULL,candidate jsonb NOT NULL CHECK(jsonb_typeof(candidate)='object'),
 state text NOT NULL CHECK(state IN('inferred','needs_review','possibly_inactive','confirmed','paused','dismissed','ended')),
 review_required boolean NOT NULL DEFAULT false,override jsonb NOT NULL DEFAULT '{}' CHECK(jsonb_typeof(override)='object'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,id),UNIQUE(tenant_id,key),
 FOREIGN KEY(tenant_id,workspace_id) REFERENCES app.workspaces(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,account_id) REFERENCES app.accounts(tenant_id,id) ON DELETE CASCADE
);
CREATE INDEX recurring_account ON app.recurring_series(tenant_id,account_id,id);
CREATE INDEX recurring_workspace ON app.recurring_series(tenant_id,workspace_id,id);
CREATE TABLE app.recurring_history(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,series_id uuid NOT NULL,workspace_id uuid NOT NULL,
 revision integer NOT NULL,record jsonb NOT NULL,reason text NOT NULL CHECK(reason IN('detected','reevaluated','reviewed')),
 actor_id uuid,recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),UNIQUE(tenant_id,series_id,revision),
 FOREIGN KEY(tenant_id,series_id) REFERENCES app.recurring_series(tenant_id,id) ON DELETE CASCADE
);
CREATE INDEX recurring_history_workspace ON app.recurring_history(tenant_id,workspace_id,id);
CREATE TABLE app.recurring_requests(
 tenant_id uuid NOT NULL,request_id uuid NOT NULL,series_id uuid NOT NULL,workspace_id uuid NOT NULL,actor_id uuid NOT NULL,
 digest text NOT NULL,PRIMARY KEY(tenant_id,request_id),
 FOREIGN KEY(tenant_id,series_id) REFERENCES app.recurring_series(tenant_id,id) ON DELETE CASCADE
);
CREATE INDEX recurring_requests_workspace ON app.recurring_requests(tenant_id,workspace_id,request_id);
CREATE INDEX recurring_requests_series ON app.recurring_requests(tenant_id,series_id,request_id);
CREATE TRIGGER recurring_history_immutable BEFORE UPDATE ON app.recurring_history FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();
CREATE TRIGGER recurring_requests_immutable BEFORE UPDATE ON app.recurring_requests FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();
"""

FUNCTIONS = r"""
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

CREATE FUNCTION app.recurring_record(p_id uuid,p_reason text) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.recurring_series;BEGIN
 SELECT * INTO r FROM app.recurring_series WHERE id=p_id;
 INSERT INTO app.recurring_history(tenant_id,series_id,workspace_id,revision,record,reason,actor_id)
 VALUES(r.tenant_id,r.id,r.workspace_id,r.revision,to_jsonb(r)-'source_revision'-'evidence_revision'-'transaction_ids',p_reason,app.tenant_actor_id());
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

CREATE FUNCTION app.recurring_review(p_ids uuid[],p_id uuid,p_decision jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.recurring_series;view jsonb;old app.recurring_requests;request uuid;signature text;patch jsonb;requested_state text;
BEGIN
 view=app.recurring_read(p_ids,p_id);
 request=(p_decision->>'request_id')::uuid;requested_state=p_decision->>'state';patch=coalesce(p_decision->'override','{}');
 IF request IS NULL OR p_decision->'confirmed' IS DISTINCT FROM 'true'::jsonb OR requested_state IS NULL OR requested_state NOT IN('confirmed','paused','dismissed','ended')
  OR jsonb_typeof(patch)<>'object' OR EXISTS(SELECT 1 FROM jsonb_object_keys(patch) x(key) WHERE key NOT IN('cadence','amount_minor','expected_start','expected_end'))
  OR(patch ? 'cadence' AND patch->>'cadence' NOT IN('weekly','biweekly','semimonthly','monthly','quarterly','annual'))
  OR(patch ? 'amount_minor' AND(coalesce(patch->>'amount_minor','')!~'^[1-9][0-9]{0,18}$' OR(patch->>'amount_minor')::numeric>9223372036854775807))
  OR((patch ? 'expected_start')<>(patch ? 'expected_end'))
 THEN RAISE EXCEPTION 'Explicit valid recurring review required' USING ERRCODE='23514';END IF;
 IF patch ? 'expected_start' AND((patch->>'expected_start')::date IS NULL OR(patch->>'expected_end')::date IS NULL
  OR(patch->>'expected_start')::date>(patch->>'expected_end')::date)
 THEN RAISE EXCEPTION 'Invalid expected date range' USING ERRCODE='23514';END IF;
 signature=encode(sha256(convert_to(jsonb_build_array(p_id,p_decision)::text,'UTF8')),'hex');
 SELECT * INTO old FROM app.recurring_requests WHERE tenant_id=app.current_tenant_id() AND request_id=request;
 IF FOUND THEN
  IF old.actor_id<>app.tenant_actor_id() OR old.series_id<>p_id OR old.digest<>signature THEN RAISE EXCEPTION 'Recurring request conflict' USING ERRCODE='40001';END IF;
  RETURN view;
 END IF;
 SELECT * INTO r FROM app.recurring_series WHERE tenant_id=app.current_tenant_id() AND id=p_id FOR UPDATE;
 IF r.revision IS DISTINCT FROM(p_decision->>'expected_revision')::integer OR view->>'current_evidence_revision' IS DISTINCT FROM p_decision->>'evidence_revision'
 THEN RAISE EXCEPTION 'Recurring review conflict' USING ERRCODE='40001';END IF;
 IF requested_state='confirmed' AND r.source_revision IS DISTINCT FROM app.recurring_snapshot(p_ids,r.account_id,r.transaction_ids)->>'source_revision'
 THEN RAISE EXCEPTION 'Refresh changed recurring evidence before confirmation' USING ERRCODE='40001';END IF;
 UPDATE app.recurring_series SET state=requested_state,override=r.override||patch,review_required=false,evidence_revision=view->>'current_evidence_revision',
  revision=revision+1,updated_at=clock_timestamp() WHERE id=r.id;
 INSERT INTO app.recurring_requests VALUES(r.tenant_id,request,r.id,r.workspace_id,app.tenant_actor_id(),signature);
 PERFORM app.recurring_record(r.id,'reviewed');
 RETURN app.recurring_read(p_ids,r.id);
END $$;

CREATE FUNCTION app.recurring_history(p_ids uuid[],p_id uuid,p_after integer,p_limit integer) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE result jsonb;BEGIN
 IF app.recurring_read(p_ids,p_id)->'candidate'->>'evidence_status'='incompatible'
 THEN RETURN jsonb_build_object('items','[]'::jsonb,'next_revision',NULL,'coverage','source_incompatible');END IF;
 IF p_after IS NULL OR p_after<0 OR p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 25 THEN RAISE EXCEPTION 'Invalid recurring history window' USING ERRCODE='23514';END IF;
 SELECT coalesce(jsonb_agg(record||jsonb_build_object('reason',reason,'actor_id',actor_id,'recorded_at',recorded_at) ORDER BY revision),'[]') INTO result
 FROM(SELECT * FROM app.recurring_history WHERE tenant_id=app.current_tenant_id() AND series_id=p_id AND revision>p_after ORDER BY revision LIMIT p_limit+1) page;
 RETURN jsonb_build_object('items',CASE WHEN jsonb_array_length(result)>p_limit THEN result- p_limit ELSE result END,
  'next_revision',CASE WHEN jsonb_array_length(result)>p_limit THEN(result->(p_limit-1)->>'revision')::integer ELSE NULL END);
END $$;

CREATE FUNCTION app.recurring_list(p_ids uuid[],p_accounts uuid[],p_limit integer,p_cursor uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r record;value jsonb;items jsonb='[]';last_id uuid;more boolean=false;
BEGIN
 PERFORM app.analytics_owner_authority(p_ids);
 IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 25 OR p_accounts IS NULL OR cardinality(p_accounts) NOT BETWEEN 1 AND 25 THEN RAISE EXCEPTION 'Invalid recurring window' USING ERRCODE='23514';END IF;
 PERFORM app.quality_lock(p_accounts);
 FOR r IN SELECT id FROM app.recurring_series WHERE tenant_id=app.current_tenant_id() AND workspace_id=ANY(p_ids) AND account_id=ANY(p_accounts)
  AND(p_cursor IS NULL OR id>p_cursor) ORDER BY id LIMIT p_limit+1 LOOP
  IF jsonb_array_length(items)=p_limit THEN more=true;EXIT;END IF;
  value=app.recurring_read(p_ids,r.id);items=items||jsonb_build_array(value);last_id=r.id;
 END LOOP;
 RETURN jsonb_build_object('items',items,'next_cursor',CASE WHEN more THEN last_id ELSE NULL END);
END $$;
"""

PRIVACY = r"""
ALTER FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) RENAME TO privacy_export_rows_pre_recurring;
REVOKE ALL ON FUNCTION app.privacy_export_rows_pre_recurring(uuid,uuid,uuid,integer,text) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.privacy_export_rows(p_tenant uuid,p_actor uuid,p_workspace uuid,p_section integer,p_cursor text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE base jsonb;extra jsonb;result jsonb;BEGIN
 base=app.privacy_export_rows_pre_recurring(p_tenant,p_actor,p_workspace,p_section,p_cursor);
 IF p_section<>7 THEN RETURN base;END IF;
 SELECT coalesce(jsonb_agg(value ORDER BY key),'[]') INTO extra FROM(
  SELECT 'recurring:'||h.id::text AS key,jsonb_build_object('key','recurring:'||h.id::text,'value',h.record||jsonb_build_object(
   'record_type','recurring_series_revision','id',h.id,'series_id',h.series_id,'reason',h.reason,'actor_id',h.actor_id,'recorded_at',h.recorded_at)) AS value
  FROM app.recurring_history h WHERE h.tenant_id=p_tenant AND h.workspace_id=p_workspace
   AND(p_cursor IS NULL OR 'recurring:'||h.id::text>p_cursor) ORDER BY h.id LIMIT 25) page;
 SELECT coalesce(jsonb_agg(value ORDER BY value->>'key'),'[]') INTO result FROM(
  SELECT value FROM jsonb_array_elements(base||extra) x(value) WHERE p_cursor IS NULL OR value->>'key'>p_cursor ORDER BY value->>'key' LIMIT 25) page;
 RETURN result;END $$;
REVOKE ALL ON FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) FROM PUBLIC,fincopilot_app;
ALTER FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) RENAME TO privacy_erase_pre_recurring;
REVOKE ALL ON FUNCTION worker.privacy_erase_pre_recurring(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION worker.privacy_erase(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE claim jsonb;j app.privacy_jobs;removed integer;BEGIN
 claim=worker.privacy_claim(p_principal,p_tenant,p_id,p_claim);IF claim ? 'terminal' THEN RETURN claim;END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=p_tenant AND id=p_id FOR UPDATE;
 IF j.kind<>'delete' THEN RAISE EXCEPTION 'Privacy operation denied' USING ERRCODE='42501';END IF;
 IF NOT app.privacy_cross_scope(p_tenant,j.workspace_id) THEN
  DELETE FROM app.recurring_requests WHERE ctid IN(SELECT ctid FROM app.recurring_requests WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
  GET DIAGNOSTICS removed=ROW_COUNT;
  IF removed=0 THEN
   DELETE FROM app.recurring_history WHERE ctid IN(SELECT ctid FROM app.recurring_history WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   GET DIAGNOSTICS removed=ROW_COUNT;
  END IF;
  IF removed=0 THEN
   DELETE FROM app.recurring_series WHERE ctid IN(SELECT ctid FROM app.recurring_series WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);
   GET DIAGNOSTICS removed=ROW_COUNT;
  END IF;
  IF removed>0 THEN UPDATE app.privacy_jobs SET local_state='running',reason='working',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;
   RETURN jsonb_build_object('continue',true);END IF;
 END IF;
 RETURN worker.privacy_erase_pre_recurring(p_principal,p_tenant,p_id,p_claim);
END $$;
REVOKE ALL ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;
DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN
 REVOKE ALL ON FUNCTION worker.privacy_erase_pre_recurring(uuid,uuid,uuid,uuid) FROM fincopilot_worker;
 GRANT EXECUTE ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) TO fincopilot_worker;
END IF;END $$;
"""

RESET = r"""
ALTER FUNCTION app.demo_reset_batch(uuid,text) RENAME TO demo_reset_batch_pre_recurring;
REVOKE ALL ON FUNCTION app.demo_reset_batch_pre_recurring(uuid,text) FROM PUBLIC,fincopilot_app;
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
 SELECT array_agg(id ORDER BY id) INTO selected FROM(SELECT id FROM app.recurring_series WHERE tenant_id=d.tenant_id AND account_id=ANY(v_accounts) ORDER BY id LIMIT 128 FOR UPDATE) page;
 IF cardinality(selected)>0 THEN
  INSERT INTO app.demo_reset_batches VALUES(d.tenant_id,d.id) ON CONFLICT DO NOTHING;
  DELETE FROM app.recurring_requests WHERE ctid IN(SELECT ctid FROM app.recurring_requests WHERE tenant_id=d.tenant_id AND series_id=ANY(selected) LIMIT 128);
  GET DIAGNOSTICS removed=ROW_COUNT;
  IF removed=0 THEN DELETE FROM app.recurring_history WHERE ctid IN(SELECT ctid FROM app.recurring_history WHERE tenant_id=d.tenant_id AND series_id=ANY(selected) LIMIT 128);GET DIAGNOSTICS removed=ROW_COUNT;END IF;
  IF removed=0 THEN DELETE FROM app.recurring_series WHERE tenant_id=d.tenant_id AND id=ANY(selected);GET DIAGNOSTICS removed=ROW_COUNT;END IF;
  IF removed>0 THEN RETURN removed;END IF;
 END IF;
 RETURN app.demo_reset_batch_pre_recurring(p_id,p_instance);
END $$;
REVOKE ALL ON FUNCTION app.demo_reset_batch(uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.demo_reset_batch(uuid,text) TO fincopilot_app;
"""
