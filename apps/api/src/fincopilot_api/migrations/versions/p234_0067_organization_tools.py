"""Expose reviewed destinations only under current tenant authority."""

from alembic import op
from fincopilot_api.migrations.versions.p250_0066_dashboard_presets import NAVIGATION

revision = "p234_0067"
down_revision = "p250_0066"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # CREATE OR REPLACE preserves the original private ACL and function identity.
    op.execute(ORGANIZATION_TOOLS)


def downgrade() -> None:
    op.execute(NAVIGATION.replace("CREATE FUNCTION", "CREATE OR REPLACE FUNCTION", 1))


ORGANIZATION_TOOLS = r"""
CREATE OR REPLACE FUNCTION app.dashboard_groups(target uuid,actor uuid,is_admin boolean,binding text,p jsonb)
 RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE tools jsonb='[]'; permitted text[]='{}'; pref app.dashboard_navigation; profile_name text;
 candidate record; authority text=''; previous integer; tag text; digest_value bytea; item jsonb;
 allowed text[]='{}'; selected jsonb='[]'; current_tool text; req uuid;
 stats_proof jsonb; destination text; enabled boolean; can_edit boolean;
BEGIN
 -- The active membership has already been checked by dashboard_contract.
 -- Only an independent, current, tenant-specific P2-35 grant enables statistics.
 BEGIN
  stats_proof=app.operations_context(jsonb_build_object(
    'capability','statistics_read','scope_kind','tenant','tenant_id',target));
 EXCEPTION WHEN insufficient_privilege THEN
  stats_proof=NULL;
 END;
 IF stats_proof IS NOT NULL THEN
  authority=stats_proof::text;
  permitted=ARRAY['statistics_analyst'];
 END IF;
 IF is_admin THEN
  permitted=ARRAY['tenant_admin','statistics_analyst','account_reviewer','transaction_analyst'];
  can_edit=app.tenant_dashboard_enabled();
 ELSE
  -- Reuse the same current agreement, source, grantor and delegation proof
  -- as the staff reader. Never send account IDs or grant metadata to the UI.
  FOR candidate IN
   SELECT d.* FROM app.staff_analysis_delegations d
   WHERE d.tenant_id=target AND d.recipient_id=actor AND d.active
   ORDER BY d.profile,d.customer_id LIMIT 32 FOR SHARE
  LOOP
   IF NOT(candidate.profile=ANY(permitted)) AND EXISTS(
    SELECT FROM unnest(candidate.account_ids) a(id) WHERE app.staff_eligible(a.id,
      CASE candidate.profile WHEN 'account_reviewer' THEN 'accounts'
        WHEN 'transaction_analyst' THEN 'transactions' ELSE 'statistics' END,
       candidate.start,candidate.end_exclusive,candidate.fields))
   THEN
    permitted=array_append(permitted,candidate.profile);
    authority=concat_ws('/',authority,candidate.revision,candidate.customer_id,candidate.authority::text);
   END IF;
  END LOOP;
 END IF;
 FOREACH profile_name IN ARRAY permitted LOOP
  destination=CASE profile_name
   WHEN 'tenant_admin' THEN 'admin_dashboard'
   WHEN 'statistics_analyst' THEN 'statistics_dashboard'
   WHEN 'account_reviewer' THEN 'account_dashboard'
   WHEN 'transaction_analyst' THEN 'transaction_dashboard'
  END;
  enabled=destination<>'statistics_dashboard' OR stats_proof IS NOT NULL;
  IF enabled THEN allowed=array_append(allowed,destination);END IF;
  tools=tools||jsonb_build_array(jsonb_build_object('profile',profile_name,'key',destination,'available',enabled));
  IF profile_name='tenant_admin' THEN
   allowed=array_append(allowed,'members');
   IF can_edit THEN allowed=array_append(allowed,'dashboard_presets');END IF;
   tools=tools||jsonb_build_array(jsonb_build_object('profile',profile_name,'key','members','available',true),
    jsonb_build_object('profile',profile_name,'key','dashboard_presets','available',can_edit));
  END IF;
 END LOOP;
 binding=encode(sha256(convert_to(concat_ws('|',binding,tools::text,authority),'UTF8')),'hex');
 PERFORM pg_advisory_xact_lock(hashtextextended('dashboard-nav:'||target::text||':'||actor::text,0));
 SELECT * INTO pref FROM app.dashboard_navigation n WHERE n.user_id=actor AND n.tenant_id=target AND n.schema_version=1;
 previous=COALESCE(pref.revision,0);
 tag=encode(sha256(convert_to(concat_ws('|',binding,previous),'UTF8')),'hex');
 IF p<>'{}'::jsonb THEN
  IF NOT(p ?& ARRAY['request_id','expected_revision','expanded','active_tool','proof','schema_version'])
   OR p-ARRAY['request_id','expected_revision','expanded','active_tool','proof','schema_version']<>'{}'::jsonb
   OR jsonb_typeof(p->'request_id') IS DISTINCT FROM 'string'
   OR p->'schema_version' IS DISTINCT FROM '1'::jsonb
   OR jsonb_typeof(p->'expanded') IS DISTINCT FROM 'array' OR jsonb_array_length(p->'expanded')>4
   OR (p->'active_tool'<>'null'::jsonb AND NOT((p->>'active_tool')=ANY(allowed)))
  THEN RAISE EXCEPTION 'Invalid navigation' USING ERRCODE='23514';END IF;
  FOR item IN SELECT value FROM jsonb_array_elements(p->'expanded') LOOP
   IF jsonb_typeof(item) IS DISTINCT FROM 'string' OR NOT ((item#>>'{}')=ANY(permitted))
     OR (SELECT count(*) FROM jsonb_array_elements(p->'expanded') WHERE value=item)<>1
   THEN RAISE EXCEPTION 'Unavailable profile' USING ERRCODE='23514';END IF;
  END LOOP;
  req=(p->>'request_id')::uuid;digest_value=sha256(convert_to(p::text,'UTF8'));
  IF pref.request_id=req THEN
   IF pref.digest<>digest_value OR pref.scope_stamp<>binding
   THEN RAISE EXCEPTION 'Navigation changed' USING ERRCODE='40001';END IF;
  ELSE
   IF p->>'proof' IS DISTINCT FROM tag OR p->'expected_revision' IS DISTINCT FROM to_jsonb(previous)
   THEN RAISE EXCEPTION 'Navigation changed' USING ERRCODE='40001';END IF;
   INSERT INTO app.dashboard_navigation(tenant_id,user_id,schema_version,revision,scope_stamp,expanded,active_tool,request_id,digest)
   VALUES(target,actor,1,previous+1,binding,p->'expanded',p->>'active_tool',req,digest_value)
   ON CONFLICT(tenant_id,user_id,schema_version) DO UPDATE SET revision=EXCLUDED.revision,
     scope_stamp=EXCLUDED.scope_stamp,expanded=EXCLUDED.expanded,active_tool=EXCLUDED.active_tool,
     request_id=EXCLUDED.request_id,digest=EXCLUDED.digest RETURNING * INTO pref;
   previous=pref.revision;
   tag=encode(sha256(convert_to(concat_ws('|',binding,previous),'UTF8')),'hex');
  END IF;
 END IF;
 IF pref.scope_stamp=binding THEN
  SELECT COALESCE(jsonb_agg(value ORDER BY ord),'[]'::jsonb) INTO selected FROM
   jsonb_array_elements(pref.expanded) WITH ORDINALITY choices(value,ord)
   WHERE (value#>>'{}')=ANY(permitted);
  IF pref.active_tool=ANY(allowed) THEN current_tool=pref.active_tool;END IF;
 ELSIF is_admin THEN selected='["tenant_admin"]';END IF;
 RETURN jsonb_build_object('tenant_id',target,'revision',previous,'proof',tag,'schema_version',1,
   'tools',tools,'expanded',selected,'active_tool',current_tool);
END $$;
"""
