"""Explicit Owner planning decisions and source-qualified settlement."""

from alembic import op

revision = "p211_0039"
down_revision = "p210_0038"
branch_labels = None
depends_on = None

PRIVATE = (
    "planning_record(uuid,uuid,text)",
    "planning_validate(jsonb)",
    "planning_source(uuid,uuid[],uuid)",
)
PUBLIC = (
    "planning_scope(uuid,uuid[],text)",
    "planning_plan_read(uuid,uuid)",
    "planning_plan_put(uuid,jsonb,jsonb)",
    "planning_occurrence_read(uuid,uuid)",
    "planning_occurrence_put(uuid,uuid,jsonb,jsonb)",
    "planning_settle(uuid,uuid,jsonb)",
    "planning_list(uuid,uuid,integer,uuid)",
    "planning_history(uuid,uuid,integer,integer)",
)


def upgrade() -> None:
    op.execute(SCHEMA)
    for table in (
        "planning_plans",
        "planning_occurrences",
        "planning_revisions",
        "planning_requests",
    ):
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
    raise RuntimeError("Planning history requires forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.planning_plans(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,workspace_id uuid NOT NULL,owner_id uuid NOT NULL REFERENCES app.users(id),
 account_ids uuid[] NOT NULL CHECK(cardinality(account_ids) BETWEEN 1 AND 25),currency text NOT NULL CHECK(currency IN('USD','EUR')),
 inputs jsonb NOT NULL CHECK(jsonb_typeof(inputs)='object' AND octet_length(inputs::text)<=20000),
 revision integer NOT NULL CHECK(revision BETWEEN 1 AND 2147483646),scope_revision text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,id),FOREIGN KEY(tenant_id,workspace_id) REFERENCES app.workspaces(tenant_id,id) ON DELETE CASCADE
);
CREATE INDEX planning_workspace ON app.planning_plans(tenant_id,workspace_id,id);
CREATE TABLE app.planning_occurrences(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL,plan_id uuid NOT NULL,workspace_id uuid NOT NULL,account_id uuid NOT NULL,
 payload jsonb NOT NULL CHECK(jsonb_typeof(payload)='object' AND octet_length(payload::text)<=4096),
 revision integer NOT NULL CHECK(revision BETWEEN 1 AND 2147483646),series_id uuid,series_revision integer,series_evidence text,
 settlement_id uuid,settlement_source jsonb,created_at timestamptz NOT NULL DEFAULT clock_timestamp(),updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,id),FOREIGN KEY(tenant_id,plan_id) REFERENCES app.planning_plans(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,account_id) REFERENCES app.accounts(tenant_id,id) ON DELETE CASCADE
);
CREATE INDEX planning_occurrences_plan ON app.planning_occurrences(tenant_id,plan_id,id);
CREATE INDEX planning_occurrences_account ON app.planning_occurrences(tenant_id,account_id,id);
CREATE INDEX planning_settlement ON app.planning_occurrences(tenant_id,settlement_id) WHERE settlement_id IS NOT NULL;
CREATE TABLE app.planning_revisions(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,plan_id uuid NOT NULL,workspace_id uuid NOT NULL,
 resource_id uuid NOT NULL,revision integer NOT NULL,record jsonb NOT NULL,reason text NOT NULL,
 actor_id uuid NOT NULL,recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,resource_id,revision),FOREIGN KEY(tenant_id,plan_id) REFERENCES app.planning_plans(tenant_id,id) ON DELETE CASCADE
);
CREATE INDEX planning_revisions_scope ON app.planning_revisions(tenant_id,workspace_id,id);
CREATE INDEX planning_revisions_plan ON app.planning_revisions(tenant_id,plan_id,id);
CREATE TABLE app.planning_requests(
 tenant_id uuid NOT NULL,request_id uuid NOT NULL,plan_id uuid NOT NULL,workspace_id uuid NOT NULL,
 resource_id uuid NOT NULL,actor_id uuid NOT NULL,digest text NOT NULL,PRIMARY KEY(tenant_id,request_id),
 FOREIGN KEY(tenant_id,plan_id) REFERENCES app.planning_plans(tenant_id,id) ON DELETE CASCADE
);
CREATE INDEX planning_requests_plan ON app.planning_requests(tenant_id,plan_id,request_id);
CREATE INDEX planning_requests_scope ON app.planning_requests(tenant_id,workspace_id,request_id);
CREATE TRIGGER planning_revisions_immutable BEFORE UPDATE ON app.planning_revisions FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();
CREATE TRIGGER planning_requests_immutable BEFORE UPDATE ON app.planning_requests FOR EACH ROW EXECUTE FUNCTION app.provider_reject_update();
"""


FUNCTIONS = r"""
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

CREATE FUNCTION app.planning_validate(p_data jsonb) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r jsonb;seen uuid[]='{}';identity uuid;floor_count integer=0;BEGIN
 IF jsonb_typeof(p_data) IS DISTINCT FROM 'object' OR octet_length(p_data::text)>20000
  OR NOT(p_data ?& ARRAY['workspace_id','account_ids','currency','currency_exponent','start','end_exclusive','reserves','coverage'])
  OR EXISTS(SELECT 1 FROM jsonb_object_keys(p_data) x(k) WHERE k NOT IN('workspace_id','account_ids','currency','currency_exponent','start','end_exclusive','reserves','coverage'))
  OR p_data->>'currency' IS NULL OR p_data->>'currency' NOT IN('USD','EUR') OR p_data->'currency_exponent' IS DISTINCT FROM '2'::jsonb
  OR (p_data->>'workspace_id')::uuid IS NULL OR jsonb_typeof(p_data->'account_ids') IS DISTINCT FROM 'array'
  OR jsonb_array_length(p_data->'account_ids') NOT BETWEEN 1 AND 25
  OR coalesce(p_data->>'start','')!~'^[0-9]{4}-[0-9]{2}-[0-9]{2}$' OR coalesce(p_data->>'end_exclusive','')!~'^[0-9]{4}-[0-9]{2}-[0-9]{2}$' OR (p_data->>'start')::date IS NULL OR(p_data->>'end_exclusive')::date IS NULL
  OR (p_data->>'end_exclusive')::date-(p_data->>'start')::date NOT BETWEEN 1 AND 30
  OR jsonb_typeof(p_data->'coverage') IS DISTINCT FROM 'object' OR NOT(p_data->'coverage' ?& ARRAY['accounts','obligations','essential_spending'])
  OR EXISTS(SELECT 1 FROM jsonb_object_keys(p_data->'coverage') x(k) WHERE k NOT IN('accounts','obligations','essential_spending'))
  OR EXISTS(SELECT 1 FROM jsonb_each(p_data->'coverage') x(k,v) WHERE jsonb_typeof(v) NOT IN('boolean','null'))
  OR jsonb_typeof(p_data->'reserves') NOT IN('array','null') THEN RAISE EXCEPTION 'Invalid explicit planning inputs' USING ERRCODE='23514';END IF;
 IF jsonb_typeof(p_data->'reserves')='array' THEN
  IF jsonb_array_length(p_data->'reserves')>25 THEN RAISE EXCEPTION 'Reserve bound exceeded' USING ERRCODE='23514';END IF;
  FOR r IN SELECT value FROM jsonb_array_elements(p_data->'reserves') x(value) LOOP
   IF jsonb_typeof(r) IS DISTINCT FROM 'object' OR NOT(r ?& ARRAY['id','amount','mode','covers','purpose'])
    OR EXISTS(SELECT 1 FROM jsonb_object_keys(r) x(k) WHERE k NOT IN('id','amount','mode','covers','purpose'))
    OR r->>'purpose' IS NULL OR r->>'purpose' NOT IN('emergency','operating','tax','goal','other')
    OR r->>'mode' IS NULL OR r->>'mode' NOT IN('minimum_floor','incremental','already_excluded') OR(r->>'id')::uuid IS NULL
    OR jsonb_typeof(r->'amount') IS DISTINCT FROM 'object' OR EXISTS(SELECT 1 FROM jsonb_object_keys(r->'amount') x(k) WHERE k NOT IN('amount_minor','currency','currency_exponent')) OR jsonb_typeof(r->'amount'->'amount_minor') IS DISTINCT FROM 'string' OR coalesce(r->'amount'->>'amount_minor','')!~'^(0|[1-9][0-9]{0,18})$'
    OR(r->'amount'->>'amount_minor')::numeric>9223372036854775807 OR r->'amount'->>'currency' IS DISTINCT FROM p_data->>'currency' OR r->'amount'->'currency_exponent' IS DISTINCT FROM '2'::jsonb
    OR jsonb_typeof(r->'covers') IS DISTINCT FROM 'array' OR jsonb_array_length(r->'covers')>100
    OR(r->>'mode'<>'incremental' AND jsonb_array_length(r->'covers')<>0) THEN RAISE EXCEPTION 'Invalid reserve semantics' USING ERRCODE='23514';END IF;
   identity=(r->>'id')::uuid;IF identity=ANY(seen) THEN RAISE EXCEPTION 'Duplicate reserve' USING ERRCODE='23514';END IF;
   seen=array_append(seen,identity);floor_count=floor_count+(r->>'mode'='minimum_floor')::integer;
   IF floor_count>1 OR(SELECT count(DISTINCT value) FROM jsonb_array_elements_text(r->'covers') x(value))<>jsonb_array_length(r->'covers') THEN RAISE EXCEPTION 'Conflicting reserve' USING ERRCODE='23514';END IF;
   PERFORM value::uuid FROM jsonb_array_elements_text(r->'covers') x(value);
  END LOOP;
 END IF;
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

CREATE FUNCTION app.planning_record(p_plan uuid,p_resource uuid,p_reason text) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE p app.planning_plans;value jsonb;version integer;BEGIN
 SELECT * INTO p FROM app.planning_plans WHERE tenant_id=app.current_tenant_id() AND id=p_plan;
 IF p_resource=p_plan THEN value=to_jsonb(p)-'scope_revision';version=p.revision;
 ELSE SELECT to_jsonb(o)-'settlement_source'-'series_evidence',o.revision INTO value,version FROM app.planning_occurrences o WHERE o.tenant_id=p.tenant_id AND o.id=p_resource;END IF;
 INSERT INTO app.planning_revisions(tenant_id,plan_id,workspace_id,resource_id,revision,record,reason,actor_id) VALUES(p.tenant_id,p.id,p.workspace_id,p_resource,version,value,p_reason,app.tenant_actor_id());
END $$;

CREATE FUNCTION app.planning_plan_put(p_workspace uuid,p_data jsonb,p_decision jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE p app.planning_plans;old app.planning_requests;ids uuid[];proof text;identity uuid;request uuid;signature text;BEGIN
 PERFORM app.planning_validate(p_data);ids=ARRAY(SELECT value::uuid FROM jsonb_array_elements_text(p_data->'account_ids') x(value) ORDER BY value);
 IF p_data->>'workspace_id' IS DISTINCT FROM p_workspace::text THEN RAISE EXCEPTION 'Planning context mismatch' USING ERRCODE='23514';END IF;
 proof=app.planning_scope(p_workspace,ids,p_data->>'currency');identity=(p_decision->>'id')::uuid;request=(p_decision->>'request_id')::uuid;
 IF identity IS NULL OR request IS NULL OR p_decision->'confirmed' IS DISTINCT FROM 'true'::jsonb OR p_decision->>'expected_revision' IS NULL OR(p_decision->>'expected_revision')::integer NOT BETWEEN 0 AND 2147483645 THEN RAISE EXCEPTION 'Explicit planning confirmation required' USING ERRCODE='23514';END IF;
 signature=encode(sha256(convert_to(jsonb_build_array('plan',p_workspace,p_data,p_decision)::text,'UTF8')),'hex');
 SELECT * INTO old FROM app.planning_requests WHERE tenant_id=app.current_tenant_id() AND request_id=request;
 IF FOUND THEN IF old.actor_id<>app.tenant_actor_id() OR old.resource_id<>identity OR old.digest<>signature THEN RAISE EXCEPTION 'Planning request conflict' USING ERRCODE='40001';END IF;RETURN app.planning_plan_read(p_workspace,identity);END IF;
 IF p_decision->>'evidence_revision' IS DISTINCT FROM proof THEN RAISE EXCEPTION 'Planning scope changed' USING ERRCODE='40001';END IF;
 SELECT * INTO p FROM app.planning_plans WHERE tenant_id=app.current_tenant_id() AND id=identity FOR UPDATE;
 IF FOUND THEN
  PERFORM app.planning_plan_read(p_workspace,identity);
  IF p.revision<>(p_decision->>'expected_revision')::integer THEN RAISE EXCEPTION 'Planning revision conflict' USING ERRCODE='40001';END IF;
  IF p.currency<>p_data->>'currency' OR EXISTS(SELECT 1 FROM app.planning_occurrences o WHERE o.tenant_id=p.tenant_id AND o.plan_id=p.id AND NOT o.account_id=ANY(ids)) THEN RAISE EXCEPTION 'Retain occurrence account/currency scope' USING ERRCODE='23514';END IF;
  UPDATE app.planning_plans SET inputs=p_data,account_ids=ids,scope_revision=proof,revision=revision+1,updated_at=clock_timestamp() WHERE id=p.id;
 ELSE
  IF(p_decision->>'expected_revision')::integer<>0 THEN RAISE EXCEPTION 'Planning revision conflict' USING ERRCODE='40001';END IF;
  IF(SELECT count(*) FROM app.planning_plans WHERE tenant_id=app.current_tenant_id() AND workspace_id=p_workspace)>=25 THEN RAISE EXCEPTION 'Planning context bound exceeded' USING ERRCODE='23514';END IF;
  INSERT INTO app.planning_plans(id,tenant_id,workspace_id,owner_id,account_ids,currency,inputs,revision,scope_revision) VALUES(identity,app.current_tenant_id(),p_workspace,app.tenant_actor_id(),ids,p_data->>'currency',p_data,1,proof);
 END IF;
 INSERT INTO app.planning_requests VALUES(app.current_tenant_id(),request,identity,p_workspace,identity,app.tenant_actor_id(),signature);PERFORM app.planning_record(identity,identity,'confirmed');RETURN app.planning_plan_read(p_workspace,identity);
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

CREATE FUNCTION app.planning_occurrence_put(p_workspace uuid,p_plan uuid,p_data jsonb,p_decision jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE p app.planning_plans;o app.planning_occurrences;old app.planning_requests;plan jsonb;series jsonb;identity uuid;request uuid;account uuid;signature text;unit jsonb;field text;BEGIN
 plan=app.planning_plan_read(p_workspace,p_plan);SELECT * INTO p FROM app.planning_plans WHERE id=p_plan;identity=(p_data->>'id')::uuid;account=(p_data->>'account_id')::uuid;request=(p_decision->>'request_id')::uuid;
 IF jsonb_typeof(p_data) IS DISTINCT FROM 'object' OR NOT(p_data ?& ARRAY['id','account_id','kind','amount','due','state','origin','series_id'])
  OR EXISTS(SELECT 1 FROM jsonb_object_keys(p_data) x(k) WHERE k NOT IN('id','account_id','kind','amount','due','state','origin','series_id'))
  OR identity IS NULL OR identity=p_plan OR request IS NULL OR account IS NULL OR NOT account=ANY(p.account_ids)
  OR p_data->>'kind' IS NULL OR p_data->>'kind' NOT IN('bill','essential_spending','debt_payment','expected_income') OR p_data->>'state' IS NULL OR p_data->>'state' NOT IN('confirmed','dismissed')
  OR p_data->>'origin' IS NULL OR p_data->>'origin' NOT IN('manual','recurring') OR((p_data->>'origin'='recurring')<>((p_data->>'series_id') IS NOT NULL))
  OR p_decision->'confirmed' IS DISTINCT FROM 'true'::jsonb OR p_decision->>'expected_revision' IS NULL OR(p_decision->>'expected_revision')::integer NOT BETWEEN 0 AND 2147483645
  OR jsonb_typeof(p_data->'amount') NOT IN('object','null') OR jsonb_typeof(p_data->'due') NOT IN('object','null') THEN RAISE EXCEPTION 'Invalid explicit occurrence confirmation' USING ERRCODE='23514';END IF;
 IF p_data->'amount'<>'null'::jsonb THEN
  IF EXISTS(SELECT 1 FROM jsonb_object_keys(p_data->'amount') x(k) WHERE k NOT IN('minimum','maximum')) THEN RAISE EXCEPTION 'Invalid occurrence amount shape' USING ERRCODE='23514';END IF;
  FOREACH field IN ARRAY ARRAY['minimum','maximum'] LOOP unit=p_data->'amount'->field;
   IF jsonb_typeof(unit) IS DISTINCT FROM 'object' OR EXISTS(SELECT 1 FROM jsonb_object_keys(unit) x(k) WHERE k NOT IN('amount_minor','currency','currency_exponent')) OR jsonb_typeof(unit->'amount_minor') IS DISTINCT FROM 'string' OR coalesce(unit->>'amount_minor','')!~'^[1-9][0-9]{0,18}$' OR(unit->>'amount_minor')::numeric>9223372036854775807 OR unit->>'currency' IS DISTINCT FROM p.currency OR unit->'currency_exponent' IS DISTINCT FROM '2'::jsonb THEN RAISE EXCEPTION 'Invalid occurrence amount' USING ERRCODE='23514';END IF;END LOOP;
  IF(p_data->'amount'->'minimum'->>'amount_minor')::numeric>(p_data->'amount'->'maximum'->>'amount_minor')::numeric THEN RAISE EXCEPTION 'Invalid occurrence amount range' USING ERRCODE='23514';END IF;
 END IF;
 IF p_data->'due'<>'null'::jsonb AND(EXISTS(SELECT 1 FROM jsonb_object_keys(p_data->'due') x(k) WHERE k NOT IN('start','end')) OR coalesce(p_data->'due'->>'start','')!~'^[0-9]{4}-[0-9]{2}-[0-9]{2}$' OR coalesce(p_data->'due'->>'end','')!~'^[0-9]{4}-[0-9]{2}-[0-9]{2}$' OR (p_data->'due'->>'start')::date IS NULL OR(p_data->'due'->>'end')::date IS NULL OR(p_data->'due'->>'start')::date>(p_data->'due'->>'end')::date) THEN RAISE EXCEPTION 'Invalid occurrence dates' USING ERRCODE='23514';END IF;
 IF p_data->>'origin'='recurring' THEN
  series=app.recurring_read(ARRAY[p_workspace],(p_data->>'series_id')::uuid);
  IF series->>'state'<>'confirmed' OR series->>'effective_state'<>'confirmed' OR series->>'account_id'<>account::text OR p_data->'amount'='null'::jsonb OR p_data->'due'='null'::jsonb THEN RAISE EXCEPTION 'Confirm current series and explicit occurrence amount/date' USING ERRCODE='23514';END IF;
 END IF;
 signature=encode(sha256(convert_to(jsonb_build_array('occurrence',p_plan,p_data,p_decision)::text,'UTF8')),'hex');SELECT * INTO old FROM app.planning_requests WHERE tenant_id=p.tenant_id AND request_id=request;
 IF FOUND THEN IF old.actor_id<>app.tenant_actor_id() OR old.resource_id<>identity OR old.digest<>signature THEN RAISE EXCEPTION 'Planning request conflict' USING ERRCODE='40001';END IF;RETURN app.planning_occurrence_read(p_workspace,identity);END IF;
 IF plan->>'effective_state'<>'confirmed' OR p_decision->>'evidence_revision' IS DISTINCT FROM plan->>'current_evidence_revision' THEN RAISE EXCEPTION 'Planning scope changed' USING ERRCODE='40001';END IF;
 SELECT * INTO o FROM app.planning_occurrences WHERE tenant_id=p.tenant_id AND id=identity FOR UPDATE;
 IF FOUND THEN
  IF o.plan_id<>p_plan OR o.revision<>(p_decision->>'expected_revision')::integer THEN RAISE EXCEPTION 'Occurrence revision conflict' USING ERRCODE='40001';END IF;
  UPDATE app.planning_occurrences SET payload=p_data,account_id=account,series_id=(p_data->>'series_id')::uuid,series_revision=(series->>'revision')::integer,series_evidence=series->>'current_evidence_revision',settlement_id=NULL,settlement_source=NULL,revision=revision+1,updated_at=clock_timestamp() WHERE id=identity;
 ELSE
  IF(p_decision->>'expected_revision')::integer<>0 THEN RAISE EXCEPTION 'Occurrence revision conflict' USING ERRCODE='40001';END IF;
  IF(SELECT count(*) FROM app.planning_occurrences WHERE tenant_id=p.tenant_id AND plan_id=p_plan)>=100 THEN RAISE EXCEPTION 'Occurrence bound exceeded' USING ERRCODE='23514';END IF;
  INSERT INTO app.planning_occurrences(id,tenant_id,plan_id,workspace_id,account_id,payload,revision,series_id,series_revision,series_evidence) VALUES(identity,p.tenant_id,p_plan,p_workspace,account,p_data,1,(p_data->>'series_id')::uuid,(series->>'revision')::integer,series->>'current_evidence_revision');
 END IF;
 INSERT INTO app.planning_requests VALUES(p.tenant_id,request,p_plan,p_workspace,identity,app.tenant_actor_id(),signature);PERFORM app.planning_record(p_plan,identity,'confirmed');RETURN app.planning_occurrence_read(p_workspace,identity);
END $$;

CREATE FUNCTION app.planning_settle(p_workspace uuid,p_id uuid,p_decision jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE o app.planning_occurrences;p app.planning_plans;old app.planning_requests;view jsonb;s jsonb;request uuid;signature text;v_transaction uuid;BEGIN
 view=app.planning_occurrence_read(p_workspace,p_id);SELECT * INTO o FROM app.planning_occurrences WHERE tenant_id=app.current_tenant_id() AND id=p_id FOR UPDATE;SELECT * INTO p FROM app.planning_plans WHERE id=o.plan_id;
 request=(p_decision->>'request_id')::uuid;v_transaction=(p_decision->>'transaction_id')::uuid;
 IF request IS NULL OR p_decision->'confirmed' IS DISTINCT FROM 'true'::jsonb OR p_decision->>'expected_revision' IS NULL THEN RAISE EXCEPTION 'Explicit settlement review required' USING ERRCODE='23514';END IF;
 signature=encode(sha256(convert_to(jsonb_build_array('settlement',p_id,p_decision)::text,'UTF8')),'hex');SELECT * INTO old FROM app.planning_requests WHERE tenant_id=p.tenant_id AND request_id=request;
 IF FOUND THEN IF old.actor_id<>app.tenant_actor_id() OR old.resource_id<>p_id OR old.digest<>signature THEN RAISE EXCEPTION 'Settlement request conflict' USING ERRCODE='40001';END IF;RETURN view;END IF;
 IF o.revision<>(p_decision->>'expected_revision')::integer OR p_decision->>'evidence_revision' IS DISTINCT FROM view->>'current_evidence_revision' THEN RAISE EXCEPTION 'Settlement revision conflict' USING ERRCODE='40001';END IF;
 IF v_transaction IS NOT NULL THEN
  IF o.payload->>'state'='dismissed' THEN RAISE EXCEPTION 'Restore an explicitly dismissed occurrence before matching' USING ERRCODE='23514';END IF;
  s=app.planning_source(p_workspace,p.account_ids,v_transaction);
  IF s->>'account_id'<>o.account_id::text OR s->>'currency'<>p.currency OR s->>'source_revision' IS DISTINCT FROM p_decision->>'source_revision' THEN RAISE EXCEPTION 'Settlement source changed' USING ERRCODE='40001';END IF;
  IF EXISTS(SELECT 1 FROM app.planning_occurrences x LEFT JOIN app.reconciliation_transaction_links l ON l.tenant_id=x.tenant_id AND l.transaction_id=x.settlement_id WHERE x.tenant_id=p.tenant_id AND x.workspace_id=p_workspace AND x.id<>p_id AND x.payload->>'state'<>'dismissed' AND coalesce(l.canonical_transaction_id,x.settlement_id)=(s->>'canonical_id')::uuid) THEN RAISE EXCEPTION 'Bank posting already matches an occurrence' USING ERRCODE='23514';END IF;
 END IF;
 UPDATE app.planning_occurrences SET settlement_id=CASE WHEN v_transaction IS NULL THEN NULL ELSE(s->>'canonical_id')::uuid END,settlement_source=s,revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;
 INSERT INTO app.planning_requests VALUES(p.tenant_id,request,p.id,p_workspace,p_id,app.tenant_actor_id(),signature);PERFORM app.planning_record(p.id,p_id,CASE WHEN v_transaction IS NULL THEN 'unmatched' ELSE 'matched' END);RETURN app.planning_occurrence_read(p_workspace,p_id);
END $$;

CREATE FUNCTION app.planning_list(p_workspace uuid,p_plan uuid,p_limit integer,p_cursor uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE items jsonb='[]';row record;last_id uuid;more boolean=false;BEGIN
 PERFORM app.planning_plan_read(p_workspace,p_plan);IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 25 THEN RAISE EXCEPTION 'Invalid planning page' USING ERRCODE='23514';END IF;
 FOR row IN SELECT id FROM app.planning_occurrences WHERE tenant_id=app.current_tenant_id() AND plan_id=p_plan AND(p_cursor IS NULL OR id>p_cursor) ORDER BY id LIMIT p_limit+1 LOOP
  IF jsonb_array_length(items)=p_limit THEN more=true;EXIT;END IF;items=items||jsonb_build_array(app.planning_occurrence_read(p_workspace,row.id));last_id=row.id;END LOOP;
 RETURN jsonb_build_object('items',items,'next_cursor',CASE WHEN more THEN last_id ELSE NULL END);END $$;

CREATE FUNCTION app.planning_history(p_workspace uuid,p_plan uuid,p_after integer,p_limit integer) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE items jsonb;more boolean;BEGIN
 PERFORM app.planning_plan_read(p_workspace,p_plan);IF p_after IS NULL OR p_after<0 OR p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 25 THEN RAISE EXCEPTION 'Invalid planning history window' USING ERRCODE='23514';END IF;
 SELECT coalesce(jsonb_agg(to_jsonb(x) ORDER BY revision),'[]') INTO items FROM(SELECT resource_id,revision,record,reason,actor_id,recorded_at FROM app.planning_revisions WHERE tenant_id=app.current_tenant_id() AND plan_id=p_plan AND resource_id=p_plan AND revision>p_after ORDER BY revision LIMIT p_limit+1) x;
 more=jsonb_array_length(items)>p_limit;IF more THEN items=items-(-1);END IF;RETURN jsonb_build_object('items',items,'next_revision',CASE WHEN more THEN(items->-1->>'revision')::integer ELSE NULL END);END $$;
"""


PRIVACY = r"""
ALTER FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) RENAME TO privacy_export_rows_pre_planning;
REVOKE ALL ON FUNCTION app.privacy_export_rows_pre_planning(uuid,uuid,uuid,integer,text) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.privacy_export_rows(p_tenant uuid,p_actor uuid,p_workspace uuid,p_section integer,p_cursor text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE base jsonb;extra jsonb;result jsonb;BEGIN
 base=app.privacy_export_rows_pre_planning(p_tenant,p_actor,p_workspace,p_section,p_cursor);IF p_section<>8 THEN RETURN base;END IF;
 SELECT coalesce(jsonb_agg(value ORDER BY key),'[]') INTO extra FROM(SELECT 'planning:'||h.id::text AS key,jsonb_build_object('key','planning:'||h.id::text,'value',h.record||jsonb_build_object('record_type','planning_revision','id',h.id,'resource_id',h.resource_id,'reason',h.reason,'actor_id',h.actor_id,'recorded_at',h.recorded_at)) AS value FROM app.planning_revisions h WHERE h.tenant_id=p_tenant AND h.workspace_id=p_workspace AND(p_cursor IS NULL OR 'planning:'||h.id::text>p_cursor) ORDER BY h.id LIMIT 25) page;
 SELECT coalesce(jsonb_agg(value ORDER BY value->>'key'),'[]') INTO result FROM(SELECT value FROM jsonb_array_elements(base||extra) x(value) WHERE p_cursor IS NULL OR value->>'key'>p_cursor ORDER BY value->>'key' LIMIT 25) page;RETURN result;END $$;
REVOKE ALL ON FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) FROM PUBLIC,fincopilot_app;
ALTER FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) RENAME TO privacy_erase_pre_planning;
REVOKE ALL ON FUNCTION worker.privacy_erase_pre_planning(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION worker.privacy_erase(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE claim jsonb;j app.privacy_jobs;removed integer;BEGIN
 claim=worker.privacy_claim(p_principal,p_tenant,p_id,p_claim);IF claim ? 'terminal' THEN RETURN claim;END IF;PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=p_tenant AND id=p_id FOR UPDATE;IF j.kind<>'delete' THEN RAISE EXCEPTION 'Privacy operation denied' USING ERRCODE='42501';END IF;
 IF NOT app.privacy_cross_scope(p_tenant,j.workspace_id) THEN
  DELETE FROM app.planning_requests WHERE ctid IN(SELECT ctid FROM app.planning_requests WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);GET DIAGNOSTICS removed=ROW_COUNT;
  IF removed=0 THEN DELETE FROM app.planning_revisions WHERE ctid IN(SELECT ctid FROM app.planning_revisions WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);GET DIAGNOSTICS removed=ROW_COUNT;END IF;
  IF removed=0 THEN DELETE FROM app.planning_occurrences WHERE ctid IN(SELECT ctid FROM app.planning_occurrences WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);GET DIAGNOSTICS removed=ROW_COUNT;END IF;
  IF removed=0 THEN DELETE FROM app.planning_plans WHERE ctid IN(SELECT ctid FROM app.planning_plans WHERE tenant_id=p_tenant AND workspace_id=j.workspace_id LIMIT 128);GET DIAGNOSTICS removed=ROW_COUNT;END IF;
  IF removed>0 THEN UPDATE app.privacy_jobs SET local_state='running',reason='working',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;RETURN jsonb_build_object('continue',true);END IF;
 END IF;RETURN worker.privacy_erase_pre_planning(p_principal,p_tenant,p_id,p_claim);END $$;
REVOKE ALL ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;
DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN REVOKE ALL ON FUNCTION worker.privacy_erase_pre_planning(uuid,uuid,uuid,uuid) FROM fincopilot_worker;GRANT EXECUTE ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) TO fincopilot_worker;END IF;END $$;
"""


RESET = r"""
ALTER FUNCTION app.demo_reset_batch(uuid,text) RENAME TO demo_reset_batch_pre_planning;
REVOKE ALL ON FUNCTION app.demo_reset_batch_pre_planning(uuid,text) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.demo_reset_batch(p_id uuid,p_instance text) RETURNS integer
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE d app.demo_datasets;r record;v_accounts uuid[];selected uuid[];removed integer;BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));PERFORM app.demo_require_environment(p_instance);
 SELECT * INTO d FROM app.demo_datasets WHERE tenant_id=app.current_tenant_id() AND owner_user_id=app.tenant_actor_id() AND id=p_id AND instance_id=p_instance FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Demo access denied' USING ERRCODE='42501';END IF;
 FOR r IN SELECT * FROM app.demo_resources WHERE tenant_id=d.tenant_id AND dataset_id=d.id ORDER BY connection_id FOR UPDATE LOOP
  PERFORM app.finance_require_owner(r.workspace_id);PERFORM 1 FROM app.connections c WHERE c.tenant_id=d.tenant_id AND c.id=r.connection_id AND c.workspace_id=r.workspace_id AND c.provider_namespace_id=d.namespace_id AND c.namespace=d.owner_user_id AND c.provider='mock' FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Demo provenance denied' USING ERRCODE='42501';END IF;END LOOP;
 IF EXISTS(SELECT 1 FROM app.connections c WHERE c.tenant_id=d.tenant_id AND c.provider_namespace_id=d.namespace_id AND NOT EXISTS(SELECT 1 FROM app.demo_resources x WHERE x.tenant_id=d.tenant_id AND x.dataset_id=d.id AND x.connection_id=c.id)) THEN RAISE EXCEPTION 'Unregistered source retained' USING ERRCODE='42501';END IF;
 SELECT array_agg(a.id ORDER BY a.id) INTO v_accounts FROM app.accounts a WHERE a.tenant_id=d.tenant_id AND EXISTS(SELECT 1 FROM app.demo_resources x WHERE x.tenant_id=d.tenant_id AND x.dataset_id=d.id AND x.connection_id=a.connection_id);
 PERFORM 1 FROM app.accounts WHERE tenant_id=d.tenant_id AND id=ANY(v_accounts) ORDER BY id FOR UPDATE;
 IF EXISTS(SELECT 1 FROM app.planning_plans p WHERE p.tenant_id=d.tenant_id AND p.account_ids&&v_accounts AND NOT p.account_ids<@v_accounts) THEN RAISE EXCEPTION 'Revise mixed demo/manual planning context before reset' USING ERRCODE='23514';END IF;
 SELECT array_agg(id ORDER BY id) INTO selected FROM(SELECT id FROM app.planning_plans WHERE tenant_id=d.tenant_id AND account_ids&&v_accounts ORDER BY id LIMIT 128 FOR UPDATE) page;
 IF cardinality(selected)>0 THEN
  INSERT INTO app.demo_reset_batches VALUES(d.tenant_id,d.id) ON CONFLICT DO NOTHING;
  DELETE FROM app.planning_requests WHERE ctid IN(SELECT ctid FROM app.planning_requests WHERE tenant_id=d.tenant_id AND plan_id=ANY(selected) LIMIT 128);GET DIAGNOSTICS removed=ROW_COUNT;
  IF removed=0 THEN DELETE FROM app.planning_revisions WHERE ctid IN(SELECT ctid FROM app.planning_revisions WHERE tenant_id=d.tenant_id AND plan_id=ANY(selected) LIMIT 128);GET DIAGNOSTICS removed=ROW_COUNT;END IF;
  IF removed=0 THEN DELETE FROM app.planning_occurrences WHERE ctid IN(SELECT ctid FROM app.planning_occurrences WHERE tenant_id=d.tenant_id AND plan_id=ANY(selected) LIMIT 128);GET DIAGNOSTICS removed=ROW_COUNT;END IF;
  IF removed=0 THEN DELETE FROM app.planning_plans WHERE tenant_id=d.tenant_id AND id=ANY(selected);GET DIAGNOSTICS removed=ROW_COUNT;END IF;
  IF removed>0 THEN RETURN removed;END IF;
 END IF;RETURN app.demo_reset_batch_pre_planning(p_id,p_instance);END $$;
REVOKE ALL ON FUNCTION app.demo_reset_batch(uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.demo_reset_batch(uuid,text) TO fincopilot_app;
"""
