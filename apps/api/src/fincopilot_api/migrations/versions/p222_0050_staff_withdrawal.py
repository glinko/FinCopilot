"""Withdraw recorded staff authority without recapturing a growing bank inventory."""

from alembic import op

revision = "p222_0050"
down_revision = "p221_0049"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # CREATE OR REPLACE preserves the existing function OID and restricted ACL.
    op.execute(STAFF_AGREEMENT)


def downgrade() -> None:
    raise RuntimeError("Preserve staff withdrawal history: use forward repair or protected restore")


STAFF_AGREEMENT = r"""
CREATE OR REPLACE FUNCTION app.staff_agreement(p jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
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
 IF act='withdraw' AND r.customer_id IS NOT NULL THEN
  -- Withdrawal changes only the existing recorded authority. New accounts, lost
  -- processing consent or changed source generations cannot prevent withdrawal,
  -- and cannot be captured as a broader replacement grant during this action.
  IF ids IS DISTINCT FROM r.workspace_ids OR fs IS DISTINCT FROM r.fields
   OR (p->>'start')::date IS DISTINCT FROM r.start
   OR (p->>'end_exclusive')::date IS DISTINCT FROM r.end_exclusive
   OR (p->>'later_sources')::boolean IS DISTINCT FROM r.later_sources
  THEN RAISE EXCEPTION 'Recorded agreement scope required' USING ERRCODE='23514';END IF;
  UPDATE app.staff_analysis_agreements SET state='withdrawn',revision=revision+1,recorded_at=clock_timestamp()
   WHERE tenant_id=app.current_tenant_id() AND customer_id=app.tenant_actor_id() RETURNING * INTO r;
  INSERT INTO app.staff_analysis_audit(tenant_id,actor_id,customer_id,workspace_ids,action,outcome,revision)
   VALUES(r.tenant_id,r.customer_id,r.customer_id,r.workspace_ids,'agreement.withdraw','allowed',r.revision);
  RETURN app.staff_receipt('agreement',(p->>'request_id')::uuid,p,r.revision,to_jsonb(r)-ARRAY['tenant_id','authority']);
 END IF;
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
"""
