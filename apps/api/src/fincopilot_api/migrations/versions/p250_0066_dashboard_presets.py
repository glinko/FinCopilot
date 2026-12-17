"""Scoped presentation metadata without customer data or role changes."""

from alembic import op

revision = "p250_0066"
down_revision = "p249_0065"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    for table in ("dashboard_journal", "dashboard_navigation", "dashboard_recovery"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(
            f"CREATE POLICY dashboard_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
    op.execute(VALIDATION)
    op.execute(NAVIGATION)
    op.execute(PRESETS)
    for signature in (
        "dashboard_contract(boolean,jsonb)",
        "dashboard_validate(jsonb)",
        "dashboard_groups(uuid,uuid,boolean,text,jsonb)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
    op.execute("GRANT EXECUTE ON FUNCTION app.dashboard_contract(boolean,jsonb) TO fincopilot_app")
    op.execute(RECOVERY)


def downgrade() -> None:
    raise RuntimeError("Use protected recovery or forward repair to preserve dashboard history")


SCHEMA = r"""
CREATE TABLE app.dashboard_recovery(
 singleton boolean PRIMARY KEY CHECK(singleton),generation uuid NOT NULL DEFAULT gen_random_uuid()
);
INSERT INTO app.dashboard_recovery(singleton) VALUES(true);
CREATE TABLE app.dashboard_journal(
 tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,
 draft_revision integer NOT NULL CHECK(draft_revision>0),revision integer NOT NULL CHECK(revision>=0),
 actor_id uuid NOT NULL,membership_version integer NOT NULL,request_id uuid NOT NULL,
 action text NOT NULL CHECK(action IN('save','publish','restore')),source_revision integer,
 catalog_version integer NOT NULL CHECK(catalog_version>0),generation text NOT NULL,
 preset jsonb NOT NULL,digest bytea NOT NULL,created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,draft_revision),UNIQUE(tenant_id,request_id)
);
CREATE UNIQUE INDEX dashboard_published ON app.dashboard_journal(tenant_id,revision) WHERE action<>'save';
CREATE TRIGGER dashboard_immutable BEFORE UPDATE ON app.dashboard_journal
 FOR EACH ROW EXECUTE FUNCTION app.public_brand_immutable();
CREATE TABLE app.dashboard_navigation(
 tenant_id uuid NOT NULL,user_id uuid NOT NULL,schema_version integer NOT NULL CHECK(schema_version>0),
 revision integer NOT NULL CHECK(revision>0),scope_stamp text NOT NULL,expanded jsonb NOT NULL,active_tool text,
 request_id uuid NOT NULL,digest bytea NOT NULL,PRIMARY KEY(tenant_id,user_id,schema_version),
 FOREIGN KEY(tenant_id,user_id) REFERENCES app.tenant_memberships(tenant_id,user_id) ON DELETE CASCADE
);
"""

VALIDATION = r"""
CREATE FUNCTION app.dashboard_validate(p jsonb) RETURNS void LANGUAGE plpgsql IMMUTABLE
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE w jsonb; keys text[]='{}'; flags boolean[]='{}';
BEGIN
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR p-'density'-'template'-'widgets'<>'{}'::jsonb
   OR NOT (p ?& ARRAY['template','density','widgets'])
   OR p->>'template' IS NULL OR p->>'template' NOT IN('overview','cash_focus','review_focus','custom')
   OR p->>'density' IS NULL OR p->>'density' NOT IN('standard','compact')
   OR jsonb_typeof(p->'widgets') IS DISTINCT FROM 'array' OR jsonb_array_length(p->'widgets')<>3
 THEN RAISE EXCEPTION 'Unknown preset' USING ERRCODE='23514';END IF;
 FOR w IN SELECT value FROM jsonb_array_elements(p->'widgets') LOOP
  IF jsonb_typeof(w) IS DISTINCT FROM 'object' OR w-'key'-'visible'<>'{}'::jsonb
   OR jsonb_typeof(w->'visible') IS DISTINCT FROM 'boolean'
   OR w->>'key' IS NULL OR w->>'key' NOT IN('financial_metrics','safe_to_spend','insights')
   OR (w->>'key')=ANY(keys)
  THEN RAISE EXCEPTION 'Unknown widget' USING ERRCODE='23514';END IF;
  keys=array_append(keys,w->>'key');flags=array_append(flags,(w->>'visible')::boolean);
 END LOOP;
 IF NOT(true=ANY(flags)) OR (p->>'template'<>'custom' AND (
   keys<>ARRAY['financial_metrics','safe_to_spend','insights']
   OR flags<>ARRAY[true,p->>'template'<>'review_focus',p->>'template'<>'cash_focus']))
 THEN RAISE EXCEPTION 'Invalid layout' USING ERRCODE='23514';END IF;
END $$;
"""

NAVIGATION = r"""
CREATE FUNCTION app.dashboard_groups(target uuid,actor uuid,is_admin boolean,binding text,p jsonb)
 RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE tools jsonb='[]'; permitted text[]='{}'; pref app.dashboard_navigation; profile_name text;
 candidate record; authority text=''; previous integer; tag text; digest_value bytea; item jsonb;
 allowed text[]='{}'; selected jsonb='[]'; current_tool text; req uuid;
BEGIN
 IF is_admin THEN
  permitted=ARRAY['tenant_admin','statistics_analyst','account_reviewer','transaction_analyst'];
  allowed=ARRAY['members','dashboard_presets'];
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
  tools=tools||jsonb_build_array(jsonb_build_object('profile',profile_name,'key',
    CASE profile_name WHEN 'tenant_admin' THEN 'admin_dashboard' WHEN 'statistics_analyst' THEN 'statistics_dashboard'
    WHEN 'account_reviewer' THEN 'account_dashboard' ELSE 'transaction_dashboard' END,'available',false));
  IF profile_name='tenant_admin' THEN
   tools=tools||jsonb_build_array(jsonb_build_object('profile',profile_name,'key','members','available',true),
    jsonb_build_object('profile',profile_name,'key','dashboard_presets','available',true));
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

PRESETS = r"""
CREATE FUNCTION app.dashboard_contract(navigation boolean,p jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp SET timezone='UTC' AS $$
DECLARE target uuid=app.current_tenant_id(); actor uuid=app.tenant_actor_id();
 member app.tenant_memberships; tenant_version integer; admin_role boolean; enabled boolean;
 generation_stamp text; personal text; tag text; receipt app.dashboard_journal;
 latest app.dashboard_journal; published app.dashboard_journal; draft jsonb; history jsonb='[]';
 seq integer; head integer; candidate jsonb; action_name text=p->>'action'; req uuid;
 digest_value bytea; source_rev integer; extra jsonb; fallback boolean=false;
BEGIN
 IF session_user<>'fincopilot_app' OR target IS NULL OR actor IS NULL OR navigation IS NULL
 THEN RAISE EXCEPTION 'Dashboard unavailable' USING ERRCODE='42501';END IF;
 PERFORM app.operations_environment();
 SELECT t.version INTO tenant_version FROM app.tenants t WHERE t.id=target AND t.status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Dashboard unavailable' USING ERRCODE='42501';END IF;
 SELECT * INTO member FROM app.tenant_memberships m WHERE m.tenant_id=target AND m.user_id=actor AND m.status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Dashboard unavailable' USING ERRCODE='42501';END IF;
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR octet_length(p::text)>4096
 THEN RAISE EXCEPTION 'Invalid dashboard command' USING ERRCODE='23514';END IF;
 admin_role=member.role='tenant_admin';
 enabled=app.tenant_dashboard_enabled();
 SELECT encode(sha256(convert_to(concat_ws('|','dashboard-v1',target,tenant_version,enabled,r.generation,
    COALESCE((SELECT h.revision FROM app.public_brand_heads h WHERE h.tenant_id=target),0),
    COALESCE((SELECT c.revision FROM app.configuration_ceiling c WHERE c.tenant_id=target),0)),'UTF8')),'hex')
    INTO generation_stamp FROM app.dashboard_recovery r WHERE singleton FOR SHARE;
 IF generation_stamp IS NULL THEN RAISE EXCEPTION 'Recovery state unavailable' USING ERRCODE='42501';END IF;
 personal=concat_ws('|',generation_stamp,actor,member.version,member.role);
 IF navigation THEN RETURN app.dashboard_groups(target,actor,admin_role,personal,p); END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('dashboard-preset:'||target::text,0));
 SELECT * INTO latest FROM app.dashboard_journal j WHERE j.tenant_id=target ORDER BY j.draft_revision DESC LIMIT 1;
 SELECT * INTO published FROM app.dashboard_journal j WHERE j.tenant_id=target AND j.action<>'save' ORDER BY j.revision DESC LIMIT 1;
 seq=COALESCE(latest.draft_revision,0);head=COALESCE(published.revision,0);
 tag=encode(sha256(convert_to(concat_ws('|',personal,seq,head),'UTF8')),'hex');
 IF enabled AND admin_role THEN
  IF latest.action='save' AND latest.catalog_version=1 AND latest.generation=generation_stamp
    AND latest.actor_id=actor AND latest.membership_version=member.version
  THEN draft=latest.preset;END IF;
 END IF;
 IF p='{}'::jsonb THEN
  IF enabled THEN
   IF published.catalog_version=1 AND published.generation=generation_stamp THEN
    candidate=published.preset;
   ELSE
    fallback=head>0;
    candidate='{"template":"overview","density":"standard","widgets":[{"key":"financial_metrics","visible": true},{"key":"safe_to_spend","visible": true},{"key":"insights","visible": true}]}';
   END IF;
   PERFORM app.dashboard_validate(candidate);
   IF admin_role THEN
    SELECT COALESCE(jsonb_agg(jsonb_build_object('revision',h.revision,'preset',h.preset,'at',h.created_at)
     ORDER BY h.revision DESC),'[]'::jsonb) INTO history
    FROM (SELECT j.revision,j.preset,j.created_at FROM app.dashboard_journal j
     WHERE j.tenant_id=target AND j.action<>'save' AND j.catalog_version=1 AND j.generation=generation_stamp
     ORDER BY j.revision DESC LIMIT 25) h;
   END IF;
  ELSE fallback=true;END IF;
  RETURN jsonb_build_object('tenant_id',target,'revision',head,'draft_revision',CASE WHEN admin_role THEN seq ELSE 0 END,
    'proof',CASE WHEN admin_role THEN tag ELSE encode(sha256(convert_to(concat_ws('|',personal,head),'UTF8')),'hex') END,
    'catalog_version',1,'can_edit',enabled AND admin_role,'analytics_enabled',enabled,'fallback',fallback,
    'effective',candidate,'draft',draft,'history',history);
 END IF;
 IF NOT enabled OR NOT admin_role THEN RAISE EXCEPTION 'Dashboard editor unavailable' USING ERRCODE='42501';END IF;
 extra=CASE WHEN action_name IN ('preview','save') THEN jsonb_build_object('preset',p->'preset')
    WHEN action_name='restore' THEN jsonb_build_object('restore_revision',p->'restore_revision') ELSE '{}'::jsonb END;
 IF p-ARRAY['action','request_id','expected_revision','draft_revision','proof']<>extra
    OR action_name IS NULL OR action_name NOT IN ('preview','save','publish','restore')
    OR jsonb_typeof(p->'request_id') IS DISTINCT FROM 'string'
    OR (action_name='restore' AND (jsonb_typeof(p->'restore_revision') IS DISTINCT FROM 'number'
       OR p->>'restore_revision'!~'^[1-9][0-9]{0,9}$'))
 THEN RAISE EXCEPTION 'Invalid preset request' USING ERRCODE='23514';END IF;
 req=(p->>'request_id')::uuid;digest_value=sha256(convert_to(p::text,'UTF8'));
 SELECT * INTO receipt FROM app.dashboard_journal j WHERE j.tenant_id=target AND j.request_id=req;
 IF FOUND THEN
  IF receipt.actor_id<>actor OR receipt.membership_version<>member.version OR receipt.generation<>generation_stamp
     OR receipt.digest<>digest_value
  THEN RAISE EXCEPTION 'Receipt unavailable' USING ERRCODE='40001';END IF;
  RETURN jsonb_build_object('revision',receipt.revision,'draft_revision',receipt.draft_revision,'preview',NULL,'expires_at',NULL);
 END IF;
 IF p->>'proof' IS DISTINCT FROM tag OR p->'expected_revision' IS DISTINCT FROM to_jsonb(head)
    OR p->'draft_revision' IS DISTINCT FROM to_jsonb(seq)
 THEN RAISE EXCEPTION 'Preset changed' USING ERRCODE='40001';END IF;
 IF action_name='publish' THEN
  IF draft IS NULL THEN RAISE EXCEPTION 'Draft unavailable' USING ERRCODE='40001';END IF;
  candidate=draft;
 ELSIF action_name='restore' THEN
  source_rev=(p->>'restore_revision')::integer;
  SELECT j.preset INTO candidate FROM app.dashboard_journal j
   WHERE j.tenant_id=target AND j.revision=source_rev AND j.action<>'save' AND j.catalog_version=1 AND j.generation=generation_stamp;
  IF NOT FOUND THEN RAISE EXCEPTION 'Revision unavailable' USING ERRCODE='42501';END IF;
 ELSE candidate=p->'preset'; END IF;
 PERFORM app.dashboard_validate(candidate);
 IF action_name='preview' THEN
  RETURN jsonb_build_object('revision',head,'draft_revision',seq,'preview',candidate,'expires_at',clock_timestamp()+interval '5 minutes');
 END IF;
 IF action_name<>'save' THEN head=head+1;END IF;
 INSERT INTO app.dashboard_journal(tenant_id,draft_revision,revision,actor_id,membership_version,request_id,
   action,source_revision,catalog_version,generation,preset,digest)
  VALUES(target,seq+1,head,actor,member.version,req,action_name,source_rev,1,generation_stamp,candidate,digest_value);
 RETURN jsonb_build_object('revision',head,'draft_revision',seq+1,'preview',NULL,'expires_at',NULL);
EXCEPTION WHEN invalid_text_representation OR numeric_value_out_of_range OR invalid_parameter_value
 THEN RAISE EXCEPTION 'Invalid dashboard parameter' USING ERRCODE='23514';
END $$;
"""

RECOVERY = r"""
-- Keep the existing private P2-49 recovery implementation and original grants.
ALTER FUNCTION app.platform_management_restore_quarantine() RENAME TO dashboard_prior_quarantine;
REVOKE ALL ON FUNCTION app.dashboard_prior_quarantine() FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.platform_management_restore_quarantine() RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 PERFORM app.dashboard_prior_quarantine();
 UPDATE app.dashboard_recovery SET generation=gen_random_uuid() WHERE singleton;
END $$;
REVOKE ALL ON FUNCTION app.platform_management_restore_quarantine() FROM PUBLIC,fincopilot_app;
GRANT EXECUTE ON FUNCTION app.platform_management_restore_quarantine() TO fincopilot_migrator;
DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_admin') THEN
 REVOKE ALL ON FUNCTION app.dashboard_prior_quarantine() FROM fincopilot_admin;
 GRANT EXECUTE ON FUNCTION app.platform_management_restore_quarantine() TO fincopilot_admin;
END IF; END $$;
"""
