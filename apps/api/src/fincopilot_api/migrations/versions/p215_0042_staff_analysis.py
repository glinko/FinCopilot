"""Explicit synthetic human-review agreements, source rights and staff readers."""

from alembic import op

revision = "p215_0042"
down_revision = "p214_0041"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(HELPERS)
    op.execute(WRITERS)
    op.execute(READERS)
    op.execute(PRIVACY)
    for table in (
        "agreements",
        "source_rights",
        "delegations",
        "audit",
        "requests",
    ):
        name = f"staff_analysis_{table}"
        op.execute(f"ALTER TABLE app.{name} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{name} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{name} FROM PUBLIC,fincopilot_app")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{name} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
    for signature in (
        "staff_context()",
        "staff_fields(text[],text)",
        "staff_owned(uuid[])",
        "staff_replay(text,uuid,jsonb,integer)",
        "staff_receipt(text,uuid,jsonb,integer,jsonb)",
        "staff_eligible(uuid,text,date,date,text[])",
        "staff_customer_proof(uuid,uuid)",
        "staff_clear_workspace(uuid,uuid,uuid[])",
        "staff_restore_quarantine()",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
        op.execute(
            "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN "
            + f"REVOKE ALL ON FUNCTION app.{signature} FROM fincopilot_worker; END IF;END $$"
        )
    for signature in (
        "staff_document()",
        "staff_state()",
        "staff_agreement(jsonb)",
        "staff_source_rights(jsonb)",
        "staff_delegate(jsonb)",
        "staff_read(jsonb)",
        "staff_audit(integer,integer)",
        "staff_denied(text)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(
            "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN "
            + f"REVOKE ALL ON FUNCTION app.{signature} FROM fincopilot_worker; END IF;END $$"
        )
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError(
        "Human-review agreement/audit history requires protected restore or forward repair"
    )


SCHEMA = r"""
CREATE TABLE app.staff_analysis_agreements(
 tenant_id uuid NOT NULL REFERENCES app.tenants(id), customer_id uuid NOT NULL REFERENCES app.users(id),
 revision integer NOT NULL CHECK(revision>0), state text NOT NULL CHECK(state IN('accepted','refused','withdrawn','quarantined')),
 workspace_ids uuid[] NOT NULL CHECK(cardinality(workspace_ids) BETWEEN 1 AND 100),
 account_ids uuid[] NOT NULL CHECK(cardinality(account_ids)<=100),
 fields text[] NOT NULL CHECK(cardinality(fields) BETWEEN 1 AND 12),
 start date NOT NULL,end_exclusive date NOT NULL CHECK(end_exclusive>start AND end_exclusive-start<=3660),
 later_sources boolean NOT NULL, authority jsonb NOT NULL,document_id text NOT NULL,document_version integer NOT NULL CHECK(document_version>0),
 document_digest text NOT NULL CHECK(document_digest~'^[a-f0-9]{64}$'),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(), PRIMARY KEY(tenant_id,customer_id));
CREATE TABLE app.staff_analysis_source_rights(
 tenant_id uuid NOT NULL REFERENCES app.tenants(id),customer_id uuid NOT NULL REFERENCES app.users(id),
 revision integer NOT NULL CHECK(revision>0),active boolean NOT NULL,
 workspace_ids uuid[] NOT NULL CHECK(cardinality(workspace_ids) BETWEEN 1 AND 100),
 start date NOT NULL,end_exclusive date NOT NULL CHECK(end_exclusive>start AND end_exclusive-start<=3660),
 purpose text NOT NULL CHECK(purpose='customer_financial_analysis'),provider text NOT NULL CHECK(provider='mock'),
 environment text NOT NULL CHECK(environment='synthetic'),authority jsonb NOT NULL,PRIMARY KEY(tenant_id,customer_id));
CREATE TABLE app.staff_analysis_delegations(
 tenant_id uuid NOT NULL REFERENCES app.tenants(id),recipient_id uuid NOT NULL REFERENCES app.users(id),
 customer_id uuid NOT NULL REFERENCES app.users(id),profile text NOT NULL CHECK(profile IN('statistics_analyst','account_reviewer','transaction_analyst')),
 grantor_id uuid NOT NULL REFERENCES app.users(id),grantor_version integer NOT NULL CHECK(grantor_version>0),
 recipient_version integer NOT NULL CHECK(recipient_version>0),
 revision integer NOT NULL CHECK(revision>0),active boolean NOT NULL,
 account_ids uuid[] NOT NULL CHECK(cardinality(account_ids) BETWEEN 1 AND 100),
 fields text[] NOT NULL CHECK(cardinality(fields) BETWEEN 1 AND 12),
 start date NOT NULL,end_exclusive date NOT NULL CHECK(end_exclusive>start AND end_exclusive-start<=3660),
 authority jsonb NOT NULL,
 PRIMARY KEY(tenant_id,recipient_id,customer_id,profile));
CREATE TABLE app.staff_analysis_audit(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL REFERENCES app.tenants(id),
 actor_id uuid NOT NULL REFERENCES app.users(id),customer_id uuid REFERENCES app.users(id),
 workspace_ids uuid[] NOT NULL DEFAULT '{}',
 action text NOT NULL CHECK(action IN('agreement.accept','agreement.refuse','agreement.withdraw','source_rights','delegation','read.accounts','read.transactions','read.statistics')),
 outcome text NOT NULL CHECK(outcome IN('allowed','denied')),revision integer,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE INDEX staff_audit_customer ON app.staff_analysis_audit(tenant_id,customer_id,recorded_at,id);
CREATE TABLE app.staff_analysis_requests(
 tenant_id uuid NOT NULL REFERENCES app.tenants(id),actor_id uuid NOT NULL REFERENCES app.users(id),
 request_id uuid NOT NULL,action text NOT NULL,payload_digest text NOT NULL CHECK(payload_digest~'^[a-f0-9]{64}$'),
 revision integer NOT NULL,result jsonb NOT NULL,workspace_ids uuid[] NOT NULL,PRIMARY KEY(tenant_id,actor_id,request_id));
"""

HELPERS = r"""
CREATE FUNCTION app.staff_context() RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
END $$;

CREATE FUNCTION app.staff_fields(p_fields text[],p_kind text) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE allowed text[];
BEGIN
 allowed=CASE p_kind WHEN 'accounts' THEN ARRAY['label','account_type','currency','currency_exponent','current','available','observed_at']
  WHEN 'transactions' THEN ARRAY['date','amount_minor','currency','currency_exponent','status','merchant']
  WHEN 'statistics' THEN ARRAY['amount_minor','currency','currency_exponent']
  WHEN 'all' THEN ARRAY['label','account_type','currency','currency_exponent','current','available','observed_at','date','amount_minor','status','merchant'] END;
 IF allowed IS NULL OR p_fields IS NULL OR cardinality(p_fields) NOT BETWEEN 1 AND 12
  OR array_ndims(p_fields)<>1 OR array_position(p_fields,NULL) IS NOT NULL OR NOT p_fields<@allowed
  OR (SELECT count(DISTINCT f) FROM unnest(p_fields) f)<>cardinality(p_fields)
 THEN RAISE EXCEPTION 'Invalid staff fields' USING ERRCODE='23514';END IF;
END $$;

CREATE FUNCTION app.staff_customer_proof(p_customer uuid,p_workspace uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.tenants;m app.tenant_memberships;w app.workspaces;owner app.memberships;c app.consents;
BEGIN
 IF NOT EXISTS(SELECT 1 FROM infra.environment_guard WHERE singleton AND data_mode='synthetic') THEN RETURN NULL;END IF;
 SELECT * INTO t FROM app.tenants WHERE id=app.current_tenant_id() AND status='active' FOR SHARE;IF NOT FOUND THEN RETURN NULL;END IF;
 SELECT * INTO m FROM app.tenant_memberships WHERE tenant_id=t.id AND user_id=p_customer AND status='active' FOR SHARE;IF NOT FOUND THEN RETURN NULL;END IF;
 SELECT * INTO w FROM app.workspaces WHERE tenant_id=t.id AND id=p_workspace AND owner_user_id=p_customer FOR SHARE;IF NOT FOUND THEN RETURN NULL;END IF;
 SELECT * INTO owner FROM app.memberships WHERE tenant_id=t.id AND workspace_id=w.id AND user_id=p_customer AND role='Owner' FOR SHARE;IF NOT FOUND THEN RETURN NULL;END IF;
 SELECT * INTO c FROM app.consents WHERE tenant_id=t.id AND workspace_id=w.id AND grantor_user_id=p_customer AND purpose='financial_data' AND policy_version='phase0-synthetic-v1' AND revoked_at IS NULL FOR SHARE;IF NOT FOUND THEN RETURN NULL;END IF;
 RETURN jsonb_build_array(t.version,m.version,w.version,w.event_generation,owner.id,owner.disclosure_version,c.id,c.revision);
END $$;

CREATE FUNCTION app.staff_owned(p_ids uuid[]) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE identity uuid;
BEGIN
 IF p_ids IS NULL OR cardinality(p_ids) NOT BETWEEN 1 AND 100 OR array_ndims(p_ids)<>1 OR array_position(p_ids,NULL) IS NOT NULL
  OR (SELECT count(DISTINCT id) FROM unnest(p_ids) id)<>cardinality(p_ids)
 THEN RAISE EXCEPTION 'Invalid staff resources' USING ERRCODE='23514';END IF;
 FOREACH identity IN ARRAY p_ids LOOP PERFORM app.finance_require_owner(identity);END LOOP;
END $$;

CREATE FUNCTION app.staff_replay(p_action text,p_request uuid,p_payload jsonb,p_revision integer) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.staff_analysis_requests;
BEGIN
 SELECT * INTO r FROM app.staff_analysis_requests WHERE tenant_id=app.current_tenant_id() AND actor_id=app.tenant_actor_id() AND request_id=p_request FOR SHARE;
 IF NOT FOUND THEN RETURN NULL;END IF;
 IF r.action<>p_action OR r.payload_digest<>encode(sha256(convert_to(p_payload::text,'UTF8')),'hex') OR r.revision<>p_revision
 THEN RAISE EXCEPTION 'Staff decision changed' USING ERRCODE='40001';END IF;
 RETURN r.result;
END $$;

CREATE FUNCTION app.staff_receipt(p_action text,p_request uuid,p_payload jsonb,p_revision integer,p_result jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 INSERT INTO app.staff_analysis_requests VALUES(app.current_tenant_id(),app.tenant_actor_id(),p_request,p_action,
  encode(sha256(convert_to(p_payload::text,'UTF8')),'hex'),p_revision,p_result,
  CASE WHEN p_result ? 'workspace_ids' THEN ARRAY(SELECT x::uuid FROM jsonb_array_elements_text(p_result->'workspace_ids') x)
  ELSE ARRAY(SELECT DISTINCT a.source_workspace_id FROM app.accounts a WHERE a.tenant_id=app.current_tenant_id() AND a.id IN(SELECT x::uuid FROM jsonb_array_elements_text(p_result->'account_ids') x)) END);
 RETURN p_result;
END $$;

CREATE FUNCTION app.staff_document() RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE content text='Sandbox human financial review v1. By your own affirmative acceptance you authorize identified human tenant administrators and their authorized Account Reviewers and Transaction Analysts to review only your explicitly selected workspaces/accounts, fields, purpose customer_financial_analysis and dates. This is confidential identified account and transaction data, not anonymous statistics. Statistics-only delegates cannot read identified accounts or transactions; protected statistical output is not activated by this Sandbox agreement. Later accounts are included only when you explicitly select later_sources=true, within the selected workspaces and dates; otherwise the acceptance binds the current account inventory. Banking OAuth, login, membership and financial_data consent do not grant this permission. You separately affirm synthetic Mock source human-review rights. Quiltt, Plaid and other provider human-review rights are not activated. Refusal or withdrawal prevents staff review while independently authorized Owner access remains. Withdraw either agreement or source rights; previously released information cannot be recalled. Financial disconnect, consent revocation, erasure and retention are separate operations. This is synthetic Sandbox policy, not a production legal or provider license.';
BEGIN
 PERFORM app.staff_context();
 RETURN jsonb_build_object('tenant_id',app.current_tenant_id(),'document_id','sandbox-human-review-v1','document_version',1,
  'document_digest',encode(sha256(convert_to(content,'UTF8')),'hex'),'purpose','customer_financial_analysis','content',content);
END $$;
"""

WRITERS = r"""
CREATE FUNCTION app.staff_agreement(p jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.staff_analysis_agreements;d jsonb;ids uuid[];fs text[];accounts uuid[];answer jsonb;current_rev integer;act text;roots jsonb='{}';selected uuid;proof jsonb;source record;
BEGIN
 PERFORM app.staff_context();d=app.staff_document();act=p->>'action';
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR length(p::text)>16000 OR EXISTS(SELECT 1 FROM jsonb_object_keys(p) x(k)
  WHERE k<>ALL(ARRAY['workspace_ids','expected_revision','action','document_id','document_version','document_digest','start','end_exclusive','fields','later_sources','request_id']))
  OR act IS NULL OR act NOT IN('accept','refuse','withdraw') OR p->>'document_id' IS DISTINCT FROM d->>'document_id'
  OR p->>'document_version' IS DISTINCT FROM d->>'document_version' OR p->>'document_digest' IS DISTINCT FROM d->>'document_digest'
  OR jsonb_typeof(p->'later_sources') IS DISTINCT FROM 'boolean' OR jsonb_typeof(p->'expected_revision') IS DISTINCT FROM 'number'
  OR (p->>'end_exclusive')::date<=(p->>'start')::date OR (p->>'end_exclusive')::date-(p->>'start')::date>3660
 THEN RAISE EXCEPTION 'Invalid agreement' USING ERRCODE='23514';END IF;
 ids=ARRAY(SELECT x::uuid FROM jsonb_array_elements_text(p->'workspace_ids') x ORDER BY x);
 fs=ARRAY(SELECT x FROM jsonb_array_elements_text(p->'fields') x ORDER BY x);
 PERFORM app.staff_owned(ids);PERFORM app.staff_fields(fs,'all');
 SELECT * INTO r FROM app.staff_analysis_agreements WHERE tenant_id=app.current_tenant_id() AND customer_id=app.tenant_actor_id() FOR UPDATE;
 current_rev=coalesce(r.revision,0);answer=app.staff_replay('agreement', (p->>'request_id')::uuid,p,current_rev);
 IF answer IS NOT NULL THEN RETURN answer;END IF;
 IF (p->>'expected_revision')::integer IS DISTINCT FROM current_rev THEN RAISE EXCEPTION 'Agreement revision changed' USING ERRCODE='40001';END IF;
 SELECT coalesce(array_agg(id ORDER BY id),'{}') INTO accounts FROM(SELECT id FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND source_workspace_id=ANY(ids) ORDER BY id LIMIT 101) x;
 IF cardinality(accounts)>100 THEN RAISE EXCEPTION 'Select a bounded agreement inventory' USING ERRCODE='23514';END IF;
 FOREACH selected IN ARRAY ids LOOP
  proof=app.staff_customer_proof(app.tenant_actor_id(),selected);
  IF act='accept' AND proof IS NULL THEN RAISE EXCEPTION 'Current financial authority required' USING ERRCODE='42501';END IF;
  roots=roots||jsonb_build_object(selected::text,proof);
 END LOOP;
 FOR source IN SELECT a.id,c.id connection_id,c.provider_namespace_id,n.event_generation namespace_generation,coalesce(l.generation,0) generation FROM app.accounts a JOIN app.connections c ON(c.tenant_id,c.id)=(a.tenant_id,a.connection_id)
  JOIN app.provider_namespaces n ON(n.tenant_id,n.id)=(c.tenant_id,c.provider_namespace_id)
  LEFT JOIN app.connection_lifecycle l ON(l.tenant_id,l.connection_id)=(c.tenant_id,c.id) WHERE a.tenant_id=app.current_tenant_id() AND a.id=ANY(accounts) LOOP
  roots=roots||jsonb_build_object('account:'||source.id::text,jsonb_build_array(source.connection_id,source.provider_namespace_id,source.namespace_generation,source.generation));
  roots=roots||jsonb_build_object('connection:'||source.connection_id::text,jsonb_build_array(source.provider_namespace_id,source.namespace_generation,source.generation));
 END LOOP;
 INSERT INTO app.staff_analysis_agreements VALUES(app.current_tenant_id(),app.tenant_actor_id(),current_rev+1,
  CASE act WHEN 'accept' THEN 'accepted' WHEN 'refuse' THEN 'refused' ELSE 'withdrawn' END,ids,accounts,fs,
  (p->>'start')::date,(p->>'end_exclusive')::date,(p->>'later_sources')::boolean,roots,p->>'document_id',(p->>'document_version')::integer,p->>'document_digest',clock_timestamp())
 ON CONFLICT(tenant_id,customer_id) DO UPDATE SET revision=excluded.revision,state=excluded.state,workspace_ids=excluded.workspace_ids,
  account_ids=excluded.account_ids,fields=excluded.fields,start=excluded.start,end_exclusive=excluded.end_exclusive,later_sources=excluded.later_sources,
  authority=excluded.authority,document_id=excluded.document_id,document_version=excluded.document_version,document_digest=excluded.document_digest,recorded_at=excluded.recorded_at RETURNING * INTO r;
 INSERT INTO app.staff_analysis_audit(tenant_id,actor_id,customer_id,workspace_ids,action,outcome,revision) VALUES(r.tenant_id,r.customer_id,r.customer_id,ids,'agreement.'||act,'allowed',r.revision);
 RETURN app.staff_receipt('agreement',(p->>'request_id')::uuid,p,r.revision,to_jsonb(r)-ARRAY['tenant_id','authority']);
END $$;

CREATE FUNCTION app.staff_source_rights(p jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.staff_analysis_source_rights;ids uuid[];current_rev integer;answer jsonb;roots jsonb='{}';selected uuid;proof jsonb;source record;
BEGIN
 PERFORM app.staff_context();
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR length(p::text)>10000 OR EXISTS(SELECT 1 FROM jsonb_object_keys(p) x(k)
  WHERE k<>ALL(ARRAY['workspace_ids','expected_revision','active','start','end_exclusive','request_id']))
  OR jsonb_typeof(p->'active') IS DISTINCT FROM 'boolean' OR jsonb_typeof(p->'expected_revision') IS DISTINCT FROM 'number'
  OR (p->>'end_exclusive')::date<=(p->>'start')::date OR (p->>'end_exclusive')::date-(p->>'start')::date>3660
 THEN RAISE EXCEPTION 'Invalid source rights' USING ERRCODE='23514';END IF;
 ids=ARRAY(SELECT x::uuid FROM jsonb_array_elements_text(p->'workspace_ids') x ORDER BY x);PERFORM app.staff_owned(ids);
 -- Separate explicit human-review grant. This never alters financial_data consent,
 -- source lifecycle or external provider permissions. Namespace is rechecked at read.
 SELECT * INTO r FROM app.staff_analysis_source_rights WHERE tenant_id=app.current_tenant_id() AND customer_id=app.tenant_actor_id() FOR UPDATE;
 current_rev=coalesce(r.revision,0);answer=app.staff_replay('source_rights',(p->>'request_id')::uuid,p,current_rev);
 IF answer IS NOT NULL THEN RETURN answer;END IF;
 IF (p->>'expected_revision')::integer IS DISTINCT FROM current_rev THEN RAISE EXCEPTION 'Source rights changed' USING ERRCODE='40001';END IF;
 FOREACH selected IN ARRAY ids LOOP
  proof=app.staff_customer_proof(app.tenant_actor_id(),selected);
  IF (p->>'active')::boolean AND proof IS NULL THEN RAISE EXCEPTION 'Current financial authority required' USING ERRCODE='42501';END IF;
  roots=roots||jsonb_build_object(selected::text,proof);
 END LOOP;
 FOR source IN SELECT DISTINCT n.id,n.event_generation FROM app.connections c JOIN app.provider_namespaces n ON(n.tenant_id,n.id)=(c.tenant_id,c.provider_namespace_id)
  WHERE c.tenant_id=app.current_tenant_id() AND c.workspace_id=ANY(ids) AND n.provider='mock' AND n.environment='synthetic' LOOP
  roots=roots||jsonb_build_object('namespace:'||source.id::text,source.event_generation);
 END LOOP;
 INSERT INTO app.staff_analysis_source_rights VALUES(app.current_tenant_id(),app.tenant_actor_id(),current_rev+1,(p->>'active')::boolean,ids,
  (p->>'start')::date,(p->>'end_exclusive')::date,'customer_financial_analysis','mock','synthetic',roots)
 ON CONFLICT(tenant_id,customer_id) DO UPDATE SET revision=excluded.revision,active=excluded.active,workspace_ids=excluded.workspace_ids,start=excluded.start,end_exclusive=excluded.end_exclusive,authority=excluded.authority RETURNING * INTO r;
 INSERT INTO app.staff_analysis_audit(tenant_id,actor_id,customer_id,workspace_ids,action,outcome,revision) VALUES(r.tenant_id,r.customer_id,r.customer_id,ids,'source_rights','allowed',r.revision);
 RETURN app.staff_receipt('source_rights',(p->>'request_id')::uuid,p,r.revision,to_jsonb(r)-ARRAY['tenant_id','authority']);
END $$;

CREATE FUNCTION app.staff_delegate(p jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r app.staff_analysis_delegations;ids uuid[];fs text[];current_rev integer;answer jsonb;grantor integer;recipient_generation integer;v_profile text;customer uuid;recipient uuid;selected uuid;
BEGIN
 PERFORM app.staff_context();
 SELECT version INTO grantor FROM app.tenant_memberships WHERE tenant_id=app.current_tenant_id() AND user_id=app.tenant_actor_id() AND status='active' AND role='tenant_admin' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Staff delegation denied' USING ERRCODE='42501';END IF;
 v_profile=p->>'profile';customer=(p->>'customer_id')::uuid;recipient=(p->>'recipient_id')::uuid;
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR length(p::text)>16000 OR EXISTS(SELECT 1 FROM jsonb_object_keys(p) x(k)
  WHERE k<>ALL(ARRAY['recipient_id','customer_id','profile','account_ids','fields','expected_revision','active','start','end_exclusive','request_id']))
  OR v_profile IS NULL OR v_profile NOT IN('statistics_analyst','account_reviewer','transaction_analyst')
  OR jsonb_typeof(p->'active') IS DISTINCT FROM 'boolean' OR jsonb_typeof(p->'expected_revision') IS DISTINCT FROM 'number'
  OR (p->>'end_exclusive')::date<=(p->>'start')::date OR (p->>'end_exclusive')::date-(p->>'start')::date>3660
 THEN RAISE EXCEPTION 'Invalid staff delegation' USING ERRCODE='23514';END IF;
 SELECT version INTO recipient_generation FROM app.tenant_memberships WHERE tenant_id=app.current_tenant_id() AND user_id=recipient AND (NOT (p->>'active')::boolean OR status='active') FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Staff recipient denied' USING ERRCODE='42501';END IF;
 ids=ARRAY(SELECT x::uuid FROM jsonb_array_elements_text(p->'account_ids') x ORDER BY x);
 fs=ARRAY(SELECT x FROM jsonb_array_elements_text(p->'fields') x ORDER BY x);
 IF cardinality(ids) NOT BETWEEN 1 AND 100 OR array_position(ids,NULL) IS NOT NULL OR (SELECT count(DISTINCT x) FROM unnest(ids) x)<>cardinality(ids)
 THEN RAISE EXCEPTION 'Invalid delegation accounts' USING ERRCODE='23514';END IF;
 PERFORM app.staff_fields(fs,CASE v_profile WHEN 'account_reviewer' THEN 'accounts' WHEN 'transaction_analyst' THEN 'transactions' ELSE 'statistics' END);
 IF EXISTS(SELECT 1 FROM unnest(ids) x(id) WHERE NOT EXISTS(SELECT 1 FROM app.accounts a JOIN app.workspaces w ON(w.tenant_id,w.id)=(a.tenant_id,a.source_workspace_id)
  WHERE a.tenant_id=app.current_tenant_id() AND a.id=x.id AND w.owner_user_id=customer))
 THEN RAISE EXCEPTION 'Delegation scope denied' USING ERRCODE='42501';END IF;
 IF (p->>'active')::boolean THEN
  FOREACH selected IN ARRAY ids LOOP
   IF NOT app.staff_eligible(selected,CASE v_profile WHEN 'account_reviewer' THEN 'accounts' WHEN 'transaction_analyst' THEN 'transactions' ELSE 'statistics' END,(p->>'start')::date,(p->>'end_exclusive')::date,fs)
   THEN RAISE EXCEPTION 'Grantor authority unavailable' USING ERRCODE='42501';END IF;
  END LOOP;
 END IF;
 SELECT * INTO r FROM app.staff_analysis_delegations WHERE tenant_id=app.current_tenant_id() AND recipient_id=recipient AND customer_id=customer AND profile=v_profile FOR UPDATE;
 current_rev=coalesce(r.revision,0);answer=app.staff_replay('delegation',(p->>'request_id')::uuid,p,current_rev);
 IF answer IS NOT NULL THEN RETURN answer;END IF;
 IF (p->>'expected_revision')::integer IS DISTINCT FROM current_rev THEN RAISE EXCEPTION 'Delegation changed' USING ERRCODE='40001';END IF;
 INSERT INTO app.staff_analysis_delegations VALUES(app.current_tenant_id(),recipient,customer,v_profile,app.tenant_actor_id(),grantor,recipient_generation,current_rev+1,(p->>'active')::boolean,ids,fs,(p->>'start')::date,(p->>'end_exclusive')::date,
  jsonb_build_array((SELECT revision FROM app.staff_analysis_agreements WHERE tenant_id=app.current_tenant_id() AND customer_id=customer),(SELECT revision FROM app.staff_analysis_source_rights WHERE tenant_id=app.current_tenant_id() AND customer_id=customer)))
 ON CONFLICT(tenant_id,recipient_id,customer_id,profile) DO UPDATE SET revision=excluded.revision,active=excluded.active,account_ids=excluded.account_ids,fields=excluded.fields,start=excluded.start,end_exclusive=excluded.end_exclusive,grantor_id=excluded.grantor_id,grantor_version=excluded.grantor_version,recipient_version=excluded.recipient_version,authority=excluded.authority RETURNING * INTO r;
 INSERT INTO app.staff_analysis_audit(tenant_id,actor_id,customer_id,workspace_ids,action,outcome,revision) VALUES(r.tenant_id,app.tenant_actor_id(),customer,ARRAY(SELECT DISTINCT source_workspace_id FROM app.accounts WHERE tenant_id=r.tenant_id AND id=ANY(ids)),'delegation','allowed',r.revision);
 RETURN app.staff_receipt('delegation',(p->>'request_id')::uuid,p,r.revision,to_jsonb(r)-ARRAY['tenant_id','grantor_id','grantor_version','recipient_version','authority']);
END $$;
"""

READERS = r"""
CREATE FUNCTION app.staff_state() RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE g app.staff_analysis_agreements;r app.staff_analysis_source_rights;agreement jsonb='null';rights jsonb='null';
BEGIN
 PERFORM app.staff_context();
 SELECT * INTO g FROM app.staff_analysis_agreements WHERE tenant_id=app.current_tenant_id() AND customer_id=app.tenant_actor_id() FOR SHARE;
 IF FOUND THEN agreement=to_jsonb(g)-ARRAY['tenant_id','authority'];END IF;
 SELECT * INTO r FROM app.staff_analysis_source_rights WHERE tenant_id=app.current_tenant_id() AND customer_id=app.tenant_actor_id() FOR SHARE;
 IF FOUND THEN rights=to_jsonb(r)-ARRAY['tenant_id','authority'];END IF;
 -- Self-only decision metadata, including an operator's quarantine/shrink CAS.
 -- No subject selector or financial source resolver is accepted or implied.
 RETURN jsonb_build_object('agreement',agreement,'source_rights',rights);
END $$;

CREATE FUNCTION app.staff_eligible(p_account uuid,p_kind text,p_start date,p_end date,p_fields text[]) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.accounts;w app.workspaces;c app.connections;n app.provider_namespaces;g app.staff_analysis_agreements;r app.staff_analysis_source_rights;
 actor_member app.tenant_memberships;delegate app.staff_analysis_delegations;consent app.consents;root jsonb;source_proof jsonb;lifecycle_generation integer;
BEGIN
 SELECT * INTO a FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=p_account FOR SHARE;
 IF NOT FOUND OR EXISTS(SELECT 1 FROM app.reconciliation_account_links WHERE tenant_id=a.tenant_id AND account_id=a.id) THEN RETURN false;END IF;
 -- This first Mock-only staff port withholds switched/merged source families;
 -- canonical identity alone cannot prove human-review rights of an alternate.
 IF EXISTS(SELECT 1 FROM app.reconciliation_source_choices WHERE tenant_id=a.tenant_id AND account_id=a.id)
  OR EXISTS(SELECT 1 FROM app.reconciliation_account_links WHERE tenant_id=a.tenant_id AND canonical_account_id=a.id)
 THEN RETURN false;END IF;
 SELECT * INTO w FROM app.workspaces WHERE tenant_id=a.tenant_id AND id=a.source_workspace_id FOR SHARE;
 IF NOT FOUND THEN RETURN false;END IF;
 PERFORM 1 FROM app.tenant_memberships WHERE tenant_id=a.tenant_id AND user_id=w.owner_user_id AND status='active' FOR SHARE;
 IF NOT FOUND THEN RETURN false;END IF;
 PERFORM 1 FROM app.memberships WHERE tenant_id=a.tenant_id AND workspace_id=w.id AND user_id=w.owner_user_id AND role='Owner' FOR SHARE;
 IF NOT FOUND THEN RETURN false;END IF;
 SELECT * INTO consent FROM app.consents WHERE tenant_id=a.tenant_id AND workspace_id=w.id AND grantor_user_id=w.owner_user_id AND purpose='financial_data' AND policy_version='phase0-synthetic-v1' AND revoked_at IS NULL FOR SHARE;
 IF NOT FOUND THEN RETURN false;END IF;
 SELECT * INTO c FROM app.connections WHERE tenant_id=a.tenant_id AND id=a.connection_id AND workspace_id=w.id FOR SHARE;
 IF NOT FOUND OR c.provider<>'mock' OR a.provider<>'mock' OR c.namespace<>w.owner_user_id THEN RETURN false;END IF;
 SELECT * INTO n FROM app.provider_namespaces WHERE tenant_id=a.tenant_id AND id=c.provider_namespace_id AND provider='mock' AND environment='synthetic' AND status='active' FOR SHARE;
 IF NOT FOUND THEN RETURN false;END IF;
 PERFORM 1 FROM app.connection_lifecycle WHERE tenant_id=a.tenant_id AND connection_id=c.id FOR SHARE;
 IF EXISTS(SELECT 1 FROM app.connection_lifecycle WHERE tenant_id=a.tenant_id AND connection_id=c.id AND (control<>'enabled' OR pending_attempt IS NOT NULL OR source_authorization IN('expired','revoked'))) THEN RETURN false;END IF;
 SELECT * INTO g FROM app.staff_analysis_agreements WHERE tenant_id=a.tenant_id AND customer_id=w.owner_user_id FOR SHARE;
 IF NOT FOUND OR g.state<>'accepted' OR NOT w.id=ANY(g.workspace_ids) OR (NOT g.later_sources AND NOT a.id=ANY(g.account_ids))
  OR p_start<g.start OR p_end>g.end_exclusive OR NOT p_fields<@g.fields THEN RETURN false;END IF;
 SELECT * INTO r FROM app.staff_analysis_source_rights WHERE tenant_id=a.tenant_id AND customer_id=w.owner_user_id FOR SHARE;
 IF NOT FOUND OR NOT r.active OR NOT w.id=ANY(r.workspace_ids) OR p_start<r.start OR p_end>r.end_exclusive THEN RETURN false;END IF;
 root=app.staff_customer_proof(w.owner_user_id,w.id);
 IF root IS NULL OR g.authority->w.id::text IS DISTINCT FROM root OR r.authority->w.id::text IS DISTINCT FROM root THEN RETURN false;END IF;
 IF r.authority ? ('namespace:'||n.id::text) THEN
  IF r.authority->('namespace:'||n.id::text) IS DISTINCT FROM to_jsonb(n.event_generation) THEN RETURN false;END IF;
 ELSIF NOT g.later_sources OR n.event_generation<>1 THEN RETURN false;END IF;
 lifecycle_generation=coalesce((SELECT generation FROM app.connection_lifecycle WHERE tenant_id=a.tenant_id AND connection_id=c.id),0);
 source_proof=jsonb_build_array(c.provider_namespace_id,n.event_generation,lifecycle_generation);
 IF g.authority ? ('connection:'||c.id::text) THEN
  IF g.authority->('connection:'||c.id::text) IS DISTINCT FROM source_proof THEN RETURN false;END IF;
 ELSIF NOT g.later_sources OR lifecycle_generation>1 THEN RETURN false;END IF;
 IF g.authority ? ('account:'||a.id::text) THEN
  source_proof=jsonb_build_array(c.id,c.provider_namespace_id,n.event_generation,lifecycle_generation);
  IF g.authority->('account:'||a.id::text) IS DISTINCT FROM source_proof THEN RETURN false;END IF;
 END IF;
 SELECT * INTO actor_member FROM app.tenant_memberships WHERE tenant_id=a.tenant_id AND user_id=app.tenant_actor_id() AND status='active' FOR SHARE;
 IF NOT FOUND THEN RETURN false;END IF;
 IF actor_member.role='tenant_admin' THEN RETURN true;END IF;
 SELECT * INTO delegate FROM app.staff_analysis_delegations d WHERE d.tenant_id=a.tenant_id AND d.recipient_id=app.tenant_actor_id() AND d.customer_id=w.owner_user_id AND d.active
  AND d.profile=CASE p_kind WHEN 'accounts' THEN 'account_reviewer' WHEN 'transactions' THEN 'transaction_analyst' ELSE 'statistics_analyst' END
  AND a.id=ANY(d.account_ids) AND p_fields<@d.fields AND p_start>=d.start AND p_end<=d.end_exclusive FOR SHARE;
 IF NOT FOUND OR delegate.recipient_version<>actor_member.version OR delegate.authority IS DISTINCT FROM jsonb_build_array(g.revision,r.revision) THEN RETURN false;END IF;
 PERFORM 1 FROM app.tenant_memberships WHERE tenant_id=a.tenant_id AND user_id=delegate.grantor_id AND status='active' AND role='tenant_admin' AND version=delegate.grantor_version FOR SHARE;
 RETURN FOUND;
END $$;

CREATE FUNCTION app.staff_read(p jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE kind text;fs text[];first date;last date;v_limit integer;v_offset integer;customer uuid;account uuid;identity uuid;needle text;
 a record;t record;balance record;value jsonb;field text;items jsonb='[]';page jsonb;n integer=0;scanned integer=0;actor_admin boolean;proof jsonb='[]';audit_customer uuid;
BEGIN
 PERFORM app.staff_context();kind=p->>'kind';first=(p->>'start')::date;last=(p->>'end_exclusive')::date;
 v_limit=(p->>'limit')::integer;v_offset=(p->>'offset')::integer;customer=(p->>'customer_id')::uuid;account=(p->>'account_id')::uuid;identity=(p->>'object_id')::uuid;needle=p->>'search';
 fs=ARRAY(SELECT x FROM jsonb_array_elements_text(p->'fields') x ORDER BY x);PERFORM app.staff_fields(fs,kind);
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR length(p::text)>10000 OR EXISTS(SELECT 1 FROM jsonb_object_keys(p) x(k)
  WHERE k<>ALL(ARRAY['kind','object_id','customer_id','account_id','start','end_exclusive','fields','search','limit','offset']))
  OR kind IS NULL OR kind NOT IN('accounts','transactions') OR first IS NULL OR last IS NULL OR last<=first OR last-first>3660 OR v_limit IS NULL OR v_limit NOT BETWEEN 1 AND 25 OR v_offset IS NULL OR v_offset NOT BETWEEN 0 AND 10000
  OR length(needle)>100 OR (needle IS NOT NULL AND NOT (CASE kind WHEN 'accounts' THEN 'label' ELSE 'merchant' END)=ANY(fs))
  OR ('amount_minor'=ANY(fs) AND NOT ARRAY['currency','currency_exponent']::text[]<@fs)
 THEN RAISE EXCEPTION 'Invalid staff query' USING ERRCODE='23514';END IF;
 SELECT role='tenant_admin' INTO actor_admin FROM app.tenant_memberships WHERE tenant_id=app.current_tenant_id() AND user_id=app.tenant_actor_id() AND status='active' FOR SHARE;
 IF NOT coalesce(actor_admin,false) AND NOT EXISTS(SELECT 1 FROM app.staff_analysis_delegations d WHERE d.tenant_id=app.current_tenant_id() AND d.recipient_id=app.tenant_actor_id() AND d.active
  AND d.profile=CASE kind WHEN 'accounts' THEN 'account_reviewer' WHEN 'transactions' THEN 'transaction_analyst' ELSE 'statistics_analyst' END)
 THEN RAISE EXCEPTION 'Staff read denied' USING ERRCODE='42501';END IF;
 FOR a IN SELECT x.*,w.owner_user_id AS customer FROM app.accounts x JOIN app.workspaces w ON(w.tenant_id,w.id)=(x.tenant_id,x.source_workspace_id)
  WHERE x.tenant_id=app.current_tenant_id() AND (customer IS NULL OR w.owner_user_id=customer) AND (account IS NULL OR x.id=account)
   AND (kind<>'accounts' OR identity IS NULL OR x.id=identity) ORDER BY x.id LIMIT 1001 LOOP
  scanned=scanned+1;IF scanned>1000 THEN RAISE EXCEPTION 'Narrow staff inventory' USING ERRCODE='23514';END IF;
  IF NOT app.staff_eligible(a.id,kind,first,last,fs) THEN CONTINUE;END IF;
  proof=proof||jsonb_build_array(jsonb_build_array(a.id,a.customer,
   (SELECT to_jsonb(g) FROM app.staff_analysis_agreements g WHERE g.tenant_id=a.tenant_id AND g.customer_id=a.customer),
   (SELECT to_jsonb(r) FROM app.staff_analysis_source_rights r WHERE r.tenant_id=a.tenant_id AND r.customer_id=a.customer),
   (SELECT jsonb_agg(to_jsonb(d)) FROM app.staff_analysis_delegations d WHERE d.tenant_id=a.tenant_id AND d.customer_id=a.customer AND d.recipient_id=app.tenant_actor_id()),
   (SELECT jsonb_agg(jsonb_build_array(m.id,m.version)) FROM app.tenant_memberships m WHERE m.tenant_id=a.tenant_id AND m.user_id IN(a.customer,app.tenant_actor_id()))));
  IF kind='accounts' THEN
   IF needle IS NOT NULL AND position(lower(needle) IN lower(a.name))=0 THEN CONTINUE;END IF;
   -- Do not fall back to a historic/nonselected source. An alternate account's
   -- balance is not implied by authority to this canonical account.
   SELECT * INTO balance FROM app.balance_history b WHERE b.tenant_id=a.tenant_id AND b.display_account_id=a.id AND b.account_id=a.id AND b.source_current
    AND b.binding_id IS NULL
    AND b.observed_at>=first::timestamp AT TIME ZONE 'UTC' AND b.observed_at<last::timestamp AT TIME ZONE 'UTC'
    ORDER BY b.observed_at DESC NULLS LAST,b.recorded_at DESC,b.id DESC LIMIT 1;
   value=jsonb_build_object('id',a.id,'customer_id',a.customer,'workspace_id',a.source_workspace_id);
   FOREACH field IN ARRAY fs LOOP
    value=value||jsonb_build_object(field,CASE field WHEN 'label' THEN to_jsonb(a.name) WHEN 'account_type' THEN to_jsonb(a.account_type)
     WHEN 'currency' THEN to_jsonb(a.currency) WHEN 'currency_exponent' THEN to_jsonb(a.currency_exponent)
     WHEN 'observed_at' THEN to_jsonb(balance.observed_at)
     WHEN 'current' THEN CASE WHEN balance.current_minor IS NULL THEN 'null'::jsonb ELSE jsonb_build_object('amount_minor',balance.current_minor::text,'currency',a.currency,'currency_exponent',a.currency_exponent) END
     WHEN 'available' THEN CASE WHEN balance.available_minor IS NULL THEN 'null'::jsonb ELSE jsonb_build_object('amount_minor',balance.available_minor::text,'currency',a.currency,'currency_exponent',a.currency_exponent) END END);
   END LOOP;
   items=items||jsonb_build_array(value);n=n+1;
  ELSE
   FOR t IN SELECT x.id,x.account_id,v.* FROM app.transactions x JOIN app.transaction_versions v ON(v.tenant_id,v.transaction_id,v.revision)=(x.tenant_id,x.id,x.source_revision)
    WHERE x.tenant_id=a.tenant_id AND x.account_id=a.id AND v.transaction_date>=first AND v.transaction_date<last
     AND NOT EXISTS(SELECT 1 FROM app.reconciliation_transaction_links l WHERE l.tenant_id=x.tenant_id AND l.transaction_id=x.id)
     AND NOT EXISTS(SELECT 1 FROM app.reconciliation_decisions d WHERE d.tenant_id=x.tenant_id AND d.transaction_id=x.id)
     AND (identity IS NULL OR x.id=identity) AND (needle IS NULL OR position(lower(needle) IN lower(coalesce(v.merchant_name,'')))>0)
    ORDER BY x.id LIMIT 1001 FOR SHARE OF x,v LOOP
    n=n+1;IF n>1000 THEN RAISE EXCEPTION 'Narrow staff transaction period' USING ERRCODE='23514';END IF;
    value=jsonb_build_object('id',t.transaction_id,'customer_id',a.customer,'workspace_id',a.source_workspace_id,'account_id',a.id);
    FOREACH field IN ARRAY fs LOOP
     value=value||jsonb_build_object(field,CASE field WHEN 'date' THEN to_jsonb(t.transaction_date) WHEN 'amount_minor' THEN to_jsonb(t.amount_minor::text)
      WHEN 'currency' THEN to_jsonb(t.currency) WHEN 'currency_exponent' THEN to_jsonb(t.currency_exponent) WHEN 'status' THEN to_jsonb(t.status) WHEN 'merchant' THEN to_jsonb(t.merchant_name) END);
    END LOOP;
    items=items||jsonb_build_array(value);
   END LOOP;
  END IF;
 END LOOP;
 IF n=0 AND (customer IS NOT NULL OR account IS NOT NULL OR identity IS NOT NULL OR NOT actor_admin) THEN
  RAISE EXCEPTION 'Staff selection denied or unavailable' USING ERRCODE='42501';END IF;
 SELECT coalesce(jsonb_agg(item ORDER BY ordinal),'[]') INTO page FROM jsonb_array_elements(items) WITH ORDINALITY x(item,ordinal) WHERE ordinal>v_offset AND ordinal<=v_offset+v_limit;
 FOR audit_customer IN SELECT DISTINCT (item->>'customer_id')::uuid FROM jsonb_array_elements(items) x(item) LOOP
  INSERT INTO app.staff_analysis_audit(tenant_id,actor_id,customer_id,workspace_ids,action,outcome,revision) VALUES(app.current_tenant_id(),app.tenant_actor_id(),audit_customer,
   ARRAY(SELECT DISTINCT (item->>'workspace_id')::uuid FROM jsonb_array_elements(items) x(item) WHERE item->>'customer_id'=audit_customer::text),'read.'||kind,'allowed',
   (SELECT g.revision FROM app.staff_analysis_agreements g WHERE g.tenant_id=app.current_tenant_id() AND g.customer_id=audit_customer));
 END LOOP;
 RETURN jsonb_build_object('items',page,'statistics','[]'::jsonb,'total_count',n,'next_offset',CASE WHEN v_offset+v_limit<n THEN v_offset+v_limit ELSE NULL END,
  'revision',encode(sha256(convert_to(jsonb_build_array(app.tenant_actor_id(),p,proof,items)::text,'UTF8')),'hex'),
  'coverage','authorized_selected_scope','purpose','customer_financial_analysis');
END $$;

CREATE FUNCTION app.staff_audit(p_limit integer,p_offset integer) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE items jsonb;n integer;
BEGIN
 PERFORM app.staff_context();IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 25 OR p_offset IS NULL OR p_offset NOT BETWEEN 0 AND 10000 THEN RAISE EXCEPTION 'Invalid audit bounds' USING ERRCODE='23514';END IF;
 SELECT coalesce(jsonb_agg(to_jsonb(x)-ARRAY['tenant_id','workspace_ids'] ORDER BY recorded_at,id),'[]') INTO items FROM(
  SELECT * FROM app.staff_analysis_audit WHERE tenant_id=app.current_tenant_id() AND (customer_id=app.tenant_actor_id() OR actor_id=app.tenant_actor_id()) ORDER BY recorded_at,id LIMIT p_limit+1 OFFSET p_offset) x;
 n=jsonb_array_length(items);IF n>p_limit THEN items=items-(n-1);END IF;
 RETURN jsonb_build_object('items',items,'next_offset',CASE WHEN n>p_limit THEN p_offset+p_limit ELSE NULL END);
END $$;

CREATE FUNCTION app.staff_denied(p_action text) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 PERFORM app.staff_context();
 IF p_action IS NULL OR p_action NOT IN('agreement.accept','agreement.refuse','agreement.withdraw','source_rights','delegation','read.accounts','read.transactions')
 THEN RAISE EXCEPTION 'Invalid staff audit action' USING ERRCODE='23514';END IF;
 -- The fresh BFF transaction supplies the actual current member. No object,
 -- customer selector, source fact, request body or guessed identifier is accepted.
 INSERT INTO app.staff_analysis_audit(tenant_id,actor_id,customer_id,action,outcome)
 VALUES(app.current_tenant_id(),app.tenant_actor_id(),NULL,p_action,'denied');
END $$;
"""

PRIVACY = r"""
CREATE FUNCTION app.staff_clear_workspace(p_tenant uuid,p_workspace uuid,p_accounts uuid[] DEFAULT NULL) RETURNS integer
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE removed integer=0;affected integer;ids uuid[];
BEGIN
 IF p_accounts IS NULL THEN
  SELECT coalesce(array_agg(id),'{}') INTO ids FROM app.accounts WHERE tenant_id=p_tenant AND source_workspace_id=p_workspace;
 ELSE ids=p_accounts;END IF;
 DELETE FROM app.staff_analysis_requests WHERE ctid IN(SELECT ctid FROM app.staff_analysis_requests WHERE tenant_id=p_tenant AND p_workspace=ANY(workspace_ids) LIMIT 128);
 GET DIAGNOSTICS removed=ROW_COUNT;IF removed>0 THEN RETURN removed;END IF;
 DELETE FROM app.staff_analysis_audit WHERE ctid IN(SELECT ctid FROM app.staff_analysis_audit WHERE tenant_id=p_tenant AND workspace_ids=ARRAY[p_workspace] LIMIT 128);
 GET DIAGNOSTICS removed=ROW_COUNT;IF removed>0 THEN RETURN removed;END IF;
 UPDATE app.staff_analysis_audit SET workspace_ids=array_remove(workspace_ids,p_workspace) WHERE ctid IN(SELECT ctid FROM app.staff_analysis_audit WHERE tenant_id=p_tenant AND p_workspace=ANY(workspace_ids) LIMIT 128);
 GET DIAGNOSTICS removed=ROW_COUNT;IF removed>0 THEN RETURN removed;END IF;
 DELETE FROM app.staff_analysis_delegations WHERE tenant_id=p_tenant AND account_ids<@ids;
 GET DIAGNOSTICS affected=ROW_COUNT;removed=removed+affected;
 UPDATE app.staff_analysis_delegations SET account_ids=ARRAY(SELECT x FROM unnest(account_ids) x WHERE NOT x=ANY(ids)),active=false,revision=revision+1
  WHERE tenant_id=p_tenant AND account_ids&&ids;
 GET DIAGNOSTICS affected=ROW_COUNT;removed=removed+affected;
 DELETE FROM app.staff_analysis_agreements WHERE tenant_id=p_tenant AND workspace_ids=ARRAY[p_workspace];
 GET DIAGNOSTICS affected=ROW_COUNT;removed=removed+affected;
 UPDATE app.staff_analysis_agreements SET workspace_ids=array_remove(workspace_ids,p_workspace),account_ids=ARRAY(SELECT x FROM unnest(account_ids) x WHERE NOT x=ANY(ids)),
  authority=authority-p_workspace::text-ARRAY(SELECT 'account:'||x::text FROM unnest(ids) x),revision=revision+1
  WHERE tenant_id=p_tenant AND p_workspace=ANY(workspace_ids);
 GET DIAGNOSTICS affected=ROW_COUNT;removed=removed+affected;
 DELETE FROM app.staff_analysis_source_rights WHERE tenant_id=p_tenant AND workspace_ids=ARRAY[p_workspace];
 GET DIAGNOSTICS affected=ROW_COUNT;removed=removed+affected;
 UPDATE app.staff_analysis_source_rights SET workspace_ids=array_remove(workspace_ids,p_workspace),authority=authority-p_workspace::text,revision=revision+1
  WHERE tenant_id=p_tenant AND p_workspace=ANY(workspace_ids);
 GET DIAGNOSTICS affected=ROW_COUNT;RETURN removed+affected;
END $$;

ALTER FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) RENAME TO privacy_export_rows_pre_staff;
REVOKE ALL ON FUNCTION app.privacy_export_rows_pre_staff(uuid,uuid,uuid,integer,text) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.privacy_export_rows(p_tenant uuid,p_actor uuid,p_workspace uuid,p_section integer,p_cursor text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE base jsonb;extra jsonb;result jsonb;
BEGIN
 base=app.privacy_export_rows_pre_staff(p_tenant,p_actor,p_workspace,p_section,p_cursor);IF p_section<>9 THEN RETURN base;END IF;
 SELECT coalesce(jsonb_agg(value ORDER BY key),'[]') INTO extra FROM(SELECT key,value FROM(
  SELECT 'staff.agreement:'||g.customer_id::text key,jsonb_build_object('key','staff.agreement:'||g.customer_id::text,'value',
   to_jsonb(g)-ARRAY['tenant_id','authority','workspace_ids','account_ids']||jsonb_build_object('workspace_id',p_workspace,'record_type','staff_agreement')) value
   FROM app.staff_analysis_agreements g WHERE g.tenant_id=p_tenant AND g.customer_id=p_actor AND p_workspace=ANY(g.workspace_ids)
  UNION ALL SELECT 'staff.rights:'||r.customer_id::text,jsonb_build_object('key','staff.rights:'||r.customer_id::text,'value',
   to_jsonb(r)-ARRAY['tenant_id','authority','workspace_ids']||jsonb_build_object('workspace_id',p_workspace,'record_type','staff_source_rights'))
   FROM app.staff_analysis_source_rights r WHERE r.tenant_id=p_tenant AND r.customer_id=p_actor AND p_workspace=ANY(r.workspace_ids)
  UNION ALL SELECT 'staff.audit:'||a.id::text,jsonb_build_object('key','staff.audit:'||a.id::text,'value',
   to_jsonb(a)-ARRAY['tenant_id','workspace_ids']||jsonb_build_object('record_type','staff_access_audit'))
   FROM app.staff_analysis_audit a WHERE a.tenant_id=p_tenant AND a.customer_id=p_actor AND p_workspace=ANY(a.workspace_ids)
  UNION ALL SELECT 'staff.delegation:'||d.recipient_id::text||':'||d.profile,jsonb_build_object('key','staff.delegation:'||d.recipient_id::text||':'||d.profile,'value',
   to_jsonb(d)-ARRAY['tenant_id','authority','account_ids']||jsonb_build_object('workspace_id',p_workspace,'record_type','staff_delegation'))
   FROM app.staff_analysis_delegations d WHERE d.tenant_id=p_tenant AND d.customer_id=p_actor
    AND EXISTS(SELECT 1 FROM app.accounts a WHERE a.tenant_id=p_tenant AND a.source_workspace_id=p_workspace AND a.id=ANY(d.account_ids))
 ) x WHERE p_cursor IS NULL OR key>p_cursor ORDER BY key LIMIT 25) bounded;
 SELECT coalesce(jsonb_agg(value ORDER BY value->>'key'),'[]') INTO result FROM(
  SELECT value FROM jsonb_array_elements(base||extra) x(value) WHERE p_cursor IS NULL OR value->>'key'>p_cursor ORDER BY value->>'key' LIMIT 25) page;
 RETURN result;
END $$;
REVOKE ALL ON FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) FROM PUBLIC,fincopilot_app;

ALTER FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) RENAME TO privacy_erase_pre_staff;
REVOKE ALL ON FUNCTION worker.privacy_erase_pre_staff(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION worker.privacy_erase(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE claim jsonb;j app.privacy_jobs;removed integer;
BEGIN
 claim=worker.privacy_claim(p_principal,p_tenant,p_id,p_claim);IF claim ? 'terminal' THEN RETURN claim;END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=p_tenant AND id=p_id FOR UPDATE;
 IF j.kind<>'delete' THEN RAISE EXCEPTION 'Privacy operation denied' USING ERRCODE='42501';END IF;
 IF NOT app.privacy_cross_scope(p_tenant,j.workspace_id) THEN
  removed=app.staff_clear_workspace(p_tenant,j.workspace_id);
  IF removed>0 THEN UPDATE app.privacy_jobs SET local_state='running',reason='working',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;RETURN jsonb_build_object('continue',true);END IF;
 END IF;
 RETURN worker.privacy_erase_pre_staff(p_principal,p_tenant,p_id,p_claim);
END $$;
REVOKE ALL ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app;
DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN
 REVOKE ALL ON FUNCTION worker.privacy_erase_pre_staff(uuid,uuid,uuid,uuid) FROM fincopilot_worker;
 GRANT EXECUTE ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) TO fincopilot_worker;
END IF;END $$;

ALTER FUNCTION app.demo_reset_batch(uuid,text) RENAME TO demo_reset_batch_pre_staff;
REVOKE ALL ON FUNCTION app.demo_reset_batch_pre_staff(uuid,text) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.demo_reset_batch(p_id uuid,p_instance text) RETURNS integer
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE d app.demo_datasets;removed integer;staff_removed integer=0;base integer;workspaces uuid[];selected uuid;captured jsonb;captured_ids uuid[];
BEGIN
 PERFORM app.staff_context();PERFORM app.demo_require_environment(p_instance);
 SELECT * INTO d FROM app.demo_datasets WHERE tenant_id=app.current_tenant_id() AND id=p_id AND instance_id=p_instance AND owner_user_id=app.tenant_actor_id() FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Demo scope denied' USING ERRCODE='42501';END IF;
 SELECT coalesce(array_agg(DISTINCT workspace_id),'{}') INTO workspaces FROM app.demo_resources WHERE tenant_id=d.tenant_id AND dataset_id=d.id;
 FOREACH selected IN ARRAY workspaces LOOP PERFORM app.finance_require_owner(selected);END LOOP;
 SELECT coalesce(jsonb_object_agg(workspace,accounts),'{}') INTO captured FROM(
  SELECT source_workspace_id::text workspace,jsonb_agg(id ORDER BY id) accounts FROM app.accounts
  WHERE tenant_id=d.tenant_id AND source_workspace_id=ANY(workspaces) GROUP BY source_workspace_id) x;
 -- Preserve every predecessor environment/provenance/finalization check and the
 -- transaction-wide completion marker, even when only staff metadata remains.
 base=app.demo_reset_batch_pre_staff(p_id,p_instance);
 FOREACH selected IN ARRAY workspaces LOOP
  captured_ids=ARRAY(SELECT x::uuid FROM jsonb_array_elements_text(coalesce(captured->selected::text,'[]')) x);
  removed=app.staff_clear_workspace(d.tenant_id,selected,captured_ids);
  staff_removed=staff_removed+removed;
 END LOOP;
 IF staff_removed>0 THEN INSERT INTO app.demo_reset_batches VALUES(d.tenant_id,d.id) ON CONFLICT DO NOTHING;END IF;
 RETURN base+staff_removed;
END $$;
REVOKE ALL ON FUNCTION app.demo_reset_batch(uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.demo_reset_batch(uuid,text) TO fincopilot_app;

CREATE FUNCTION app.staff_restore_quarantine() RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 -- Protected restore runs this before application exposure. Historical audit is
 -- retained under the existing policy; restored capabilities never auto-reactivate.
 UPDATE app.staff_analysis_agreements SET state='quarantined',revision=revision+1;
 UPDATE app.staff_analysis_source_rights SET active=false,revision=revision+1;
 UPDATE app.staff_analysis_delegations SET active=false,revision=revision+1;
 DELETE FROM app.staff_analysis_requests;
END $$;
"""
