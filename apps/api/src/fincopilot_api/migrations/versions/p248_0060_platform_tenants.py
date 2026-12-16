"""P2-48 synthetic platform registry, lifecycle and verified first-administrator acceptance.

A draft is a closed tenant created here with no later terminal command. Historical
closed rows never qualify for first-admin bootstrap. Acceptance opens a tenant
without publishing it. No operation provisions a workspace or changes a bank
grant, consent, privacy record, credential, global session or worker principal.

Suspend/archive advance tenant.version (the existing tenant_version trigger),
fence tenant-bound requests, jobs and authentication attempts, withdraw published
entry by appending a new revision and invalidate pending admission. Reactivation
requires explicit platform authority and an active admin; old attempts, sessions,
invitations and publications do not come back. Full privacy/restore controls
remain in force. The existing grant quarantine trigger path revokes outstanding
first-admin offers even when the privacy head is already current.
"""

from alembic import op

revision = "p248_0060"
down_revision = "p225_0059"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    for table in (
        "platform_tenant_commands",
        "platform_admin_bootstraps",
        "platform_registry_preferences",
    ):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} "
            "TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
    for sql in (HELPERS, PREFERENCES, REGISTRY, WRITER, API):
        op.execute(sql)
    for signature in (
        "platform_bootstrap_invalidate()",
        "platform_tenant_state(app.tenants)",
        "platform_tenant_item(app.tenants,boolean)",
        "platform_registry_filter(jsonb)",
        "platform_preferences(jsonb,uuid)",
        "platform_registry(jsonb,boolean)",
        "platform_tenant_write(jsonb,uuid,text)",
        "platform_tenants(jsonb)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC,fincopilot_app")
    op.execute("GRANT EXECUTE ON FUNCTION app.platform_tenants(jsonb) TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Preserve administrative history; use forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.platform_tenant_commands(
 actor_id uuid NOT NULL REFERENCES app.users(id), request_id uuid NOT NULL,
 action text NOT NULL CHECK(action IN('create','suspend','archive','reactivate','issue','revoke','accept','save_preferences')),
 tenant_id uuid REFERENCES app.tenants(id), grant_id uuid NOT NULL REFERENCES app.platform_management_grants(id),
 grant_revision integer NOT NULL CHECK(grant_revision>0),
 expected_revision integer NOT NULL CHECK(expected_revision>=0),
 result_revision integer NOT NULL CHECK(result_revision>0),
 intent_digest bytea NOT NULL CHECK(octet_length(intent_digest)=32),
 reason text CHECK(reason IN('security','maintenance','customer_request','recovery')),
 invitation_id uuid, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(actor_id,request_id),
 CHECK((action='save_preferences')=(tenant_id IS NULL)),
 CHECK((action IN('issue','revoke','accept'))=(invitation_id IS NOT NULL)),
 CHECK((action IN('suspend','archive','reactivate'))=(reason IS NOT NULL))
);
CREATE INDEX platform_tenant_history ON app.platform_tenant_commands(tenant_id,action);
CREATE TABLE app.platform_admin_bootstraps(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL REFERENCES app.tenants(id),
 tenant_revision integer NOT NULL CHECK(tenant_revision>0),
 actor_id uuid NOT NULL REFERENCES app.users(id), grant_id uuid NOT NULL REFERENCES app.platform_management_grants(id),
 grant_revision integer NOT NULL CHECK(grant_revision>0),
 recipient_id uuid NOT NULL REFERENCES app.users(id), oidc_issuer varchar(512) NOT NULL,
 oidc_subject varchar(255) NOT NULL, state text NOT NULL CHECK(state IN('pending','revoked','consumed')),
 issued_at timestamptz NOT NULL, expires_at timestamptz NOT NULL,
 CHECK(actor_id<>recipient_id), CHECK(expires_at=issued_at+interval '24 hours')
);
CREATE UNIQUE INDEX platform_bootstrap_pending ON app.platform_admin_bootstraps(tenant_id) WHERE state='pending';
CREATE INDEX platform_bootstrap_recipient ON app.platform_admin_bootstraps(recipient_id,issued_at) WHERE state='pending';
CREATE INDEX platform_bootstrap_grant ON app.platform_admin_bootstraps(grant_id) WHERE state='pending';
CREATE TABLE app.platform_registry_preferences(
 user_id uuid PRIMARY KEY REFERENCES app.users(id) ON DELETE CASCADE,
 revision integer NOT NULL CHECK(revision>0),
 pinned_tenant_ids uuid[] NOT NULL CHECK(cardinality(pinned_tenant_ids)<=20),
 pin_versions jsonb NOT NULL CHECK(jsonb_typeof(pin_versions)='object'),
 saved_views jsonb NOT NULL CHECK(jsonb_typeof(saved_views)='array' AND jsonb_array_length(saved_views)<=10)
);
"""


HELPERS = r"""
CREATE FUNCTION app.platform_bootstrap_invalidate() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 -- Re-enrollment, explicit revoke and protected restore all advance revision.
 UPDATE app.platform_admin_bootstraps SET state='revoked'
 WHERE grant_id=OLD.id AND state='pending';
 RETURN NEW;
END $$;
CREATE TRIGGER platform_bootstrap_grant_changed AFTER UPDATE ON app.platform_management_grants
 FOR EACH ROW WHEN(OLD.capability='first_admin_bootstrap')
 EXECUTE FUNCTION app.platform_bootstrap_invalidate();

CREATE FUNCTION app.platform_tenant_state(t app.tenants) RETURNS text LANGUAGE sql STABLE
 SET search_path=pg_catalog,pg_temp AS $$
 SELECT CASE WHEN t.status<>'closed' THEN t.status
  WHEN EXISTS(SELECT FROM app.platform_tenant_commands WHERE tenant_id=t.id AND action='create')
   AND NOT EXISTS(SELECT FROM app.platform_tenant_commands WHERE tenant_id=t.id AND action IN('archive','accept'))
  THEN 'draft' ELSE 'archived' END
$$;

CREATE FUNCTION app.platform_tenant_item(t app.tenants,show_invite boolean) RETURNS jsonb LANGUAGE sql STABLE
 SET search_path=pg_catalog,pg_temp AS $$
 SELECT jsonb_build_object('tenant_id',t.id,'slug',t.slug,'display_name',t.display_name,
   'status',app.platform_tenant_state(t),'revision',t.version,
   'has_admin',EXISTS(SELECT FROM app.tenant_memberships m WHERE m.tenant_id=t.id
       AND m.status='active' AND m.role='tenant_admin'),
   'bootstrap_id',b.id,'bootstrap_expires_at',b.expires_at)
 FROM (VALUES(1)) x(n) LEFT JOIN app.platform_admin_bootstraps b
   ON show_invite AND b.tenant_id=t.id AND b.tenant_revision=t.version
    AND b.state='pending' AND b.expires_at>clock_timestamp()
$$;

CREATE FUNCTION app.platform_registry_filter(v jsonb) RETURNS boolean LANGUAGE sql IMMUTABLE
 SET search_path=pg_catalog,pg_temp AS $$
 SELECT COALESCE(jsonb_typeof(v)='object' AND v ?& ARRAY['q','status','sort']
  AND jsonb_typeof(v->'q')='string' AND length(v->>'q')<=64 AND v->>'q'=btrim(v->>'q')
  AND v->>'q'!~'[<>[:cntrl:]]' AND v->>'status' IN('all','draft','active','suspended','archived')
  AND v->>'sort' IN('name','newest'),false)
$$;
"""


PREFERENCES = r"""
CREATE FUNCTION app.platform_preferences(p jsonb,actor uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE prefs app.platform_registry_preferences; pins uuid[]; versions jsonb; views jsonb; incompatible integer;
 old_command app.platform_tenant_commands; request uuid; digest bytea; v jsonb;
BEGIN
 IF p->>'action'='save_preferences' THEN
  request=(p->>'request_id')::uuid;
  digest=sha256(convert_to(p::text,'UTF8'));
  PERFORM pg_advisory_xact_lock(hashtextextended('registry-preferences:'||actor::text,0));
  SELECT * INTO old_command FROM app.platform_tenant_commands WHERE actor_id=actor AND request_id=request;
 END IF;
 SELECT * INTO prefs FROM app.platform_registry_preferences WHERE user_id=actor FOR SHARE;
 SELECT COALESCE(jsonb_agg(value ORDER BY ord) FILTER(WHERE valid),'[]'::jsonb),count(*) FILTER(WHERE NOT valid)
 INTO views,incompatible FROM (
   SELECT value,ord,CASE WHEN jsonb_typeof(value)='object' THEN
    COALESCE(value->'schema_version'='1'::jsonb AND value-ARRAY['q','status','sort','name','schema_version']='{}'::jsonb
     AND jsonb_typeof(value->'name')='string' AND length(value->>'name') BETWEEN 1 AND 40
     AND value->>'name'=btrim(value->>'name') AND value->>'name'!~'[<>[:cntrl:]]'
     AND app.platform_registry_filter(value),false) ELSE false END valid
   FROM jsonb_array_elements(prefs.saved_views) WITH ORDINALITY items(value,ord)
 ) checked;
 IF old_command.actor_id IS NOT NULL THEN
  IF old_command.intent_digest<>digest OR old_command.result_revision IS DISTINCT FROM prefs.revision
  THEN RAISE EXCEPTION 'Preference command changed' USING ERRCODE='40001';END IF;
 ELSIF request IS NOT NULL THEN
  IF incompatible<>0 OR COALESCE(prefs.revision,0)<>(p->>'expected_revision')::integer
  THEN RAISE EXCEPTION 'Preferences changed' USING ERRCODE='40001';END IF;
  IF jsonb_typeof(p->'pinned_tenant_ids') IS DISTINCT FROM 'array'
   OR jsonb_typeof(p->'saved_views') IS DISTINCT FROM 'array'
   OR jsonb_array_length(p->'pinned_tenant_ids')>20 OR jsonb_array_length(p->'saved_views')>10
  THEN RAISE EXCEPTION 'Invalid preferences' USING ERRCODE='23514';END IF;
  FOR v IN SELECT value FROM jsonb_array_elements(p->'saved_views') LOOP
   IF NOT app.platform_registry_filter(v) OR v->'schema_version' IS DISTINCT FROM '1'::jsonb
    OR v-ARRAY['q','status','sort','name','schema_version']<>'{}'::jsonb
    OR jsonb_typeof(v->'name') IS DISTINCT FROM 'string' OR length(v->>'name') NOT BETWEEN 1 AND 40
    OR v->>'name'<>btrim(v->>'name') OR v->>'name'~'[<>[:cntrl:]]'
   THEN RAISE EXCEPTION 'Invalid saved view' USING ERRCODE='23514';END IF;
  END LOOP;
  IF EXISTS(SELECT FROM jsonb_array_elements(p->'saved_views') GROUP BY lower(value->>'name') HAVING count(*)>1)
   OR EXISTS(SELECT FROM jsonb_array_elements_text(p->'pinned_tenant_ids')
     WHERE value IS NULL OR value!~*'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
  THEN RAISE EXCEPTION 'Invalid preferences' USING ERRCODE='23514';END IF;
  pins=ARRAY(SELECT value::uuid FROM jsonb_array_elements_text(p->'pinned_tenant_ids'));
  IF cardinality(pins)<>(SELECT count(DISTINCT x) FROM unnest(pins) x)
  THEN RAISE EXCEPTION 'Repeated tenant' USING ERRCODE='23514';END IF;
  SELECT COALESCE(jsonb_object_agg(id,version),'{}'::jsonb) INTO versions
   FROM (SELECT id,version FROM app.tenants WHERE id=ANY(pins) AND status='active' ORDER BY id FOR SHARE) a;
  IF NOT(versions ?& pins::text[]) THEN RAISE EXCEPTION 'Pin unavailable' USING ERRCODE='42501';END IF;
  views=p->'saved_views';
  INSERT INTO app.platform_registry_preferences(user_id,revision,pinned_tenant_ids,pin_versions,saved_views)
   VALUES(actor,COALESCE(prefs.revision,0)+1,pins,versions,views)
   ON CONFLICT(user_id) DO UPDATE SET revision=EXCLUDED.revision,pinned_tenant_ids=EXCLUDED.pinned_tenant_ids,
    pin_versions=EXCLUDED.pin_versions,saved_views=EXCLUDED.saved_views RETURNING * INTO prefs;
  INSERT INTO app.platform_tenant_commands(actor_id,request_id,action,grant_id,grant_revision,expected_revision,result_revision,intent_digest)
   VALUES(actor,request,'save_preferences',(p->>'grant_id')::uuid,(p->>'grant_revision')::integer,prefs.revision-1,prefs.revision,digest);
 END IF;
 SELECT ARRAY(SELECT t.id FROM unnest(prefs.pinned_tenant_ids) WITH ORDINALITY selected(id,ord)
    JOIN app.tenants t ON t.id=selected.id WHERE t.status='active' AND prefs.pin_versions->>t.id::text=t.version::text
    ORDER BY selected.ord FOR SHARE OF t) INTO pins;
 RETURN jsonb_build_object('revision',COALESCE(prefs.revision,0),'pinned_tenant_ids',pins,
  'saved_views',views,'incompatible_views',incompatible);
END $$;
"""


REGISTRY = r"""
CREATE FUNCTION app.platform_registry(p jsonb,show_invite boolean) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.tenants; rows_json jsonb='[]'; skip integer;
BEGIN
 IF p->>'action'='detail' THEN
  SELECT * INTO t FROM app.tenants WHERE id=(p->>'tenant_id')::uuid FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Tenant unavailable' USING ERRCODE='42501';END IF;
  RETURN app.platform_tenant_item(t,show_invite);
 END IF;
 IF NOT app.platform_registry_filter(p) OR jsonb_typeof(p->'offset') IS DISTINCT FROM 'number'
  OR p->>'offset'!~'^(0|[1-9][0-9]{0,4})$' OR (p->>'offset')::integer>10000
 THEN RAISE EXCEPTION 'Invalid registry query' USING ERRCODE='23514';END IF;
 skip=(p->>'offset')::integer;
 FOR t IN SELECT x.* FROM app.tenants x
  WHERE (p->>'status'='all' OR app.platform_tenant_state(x)=p->>'status')
    AND (strpos(lower(x.display_name),lower(p->>'q'))>0 OR strpos(x.slug,lower(p->>'q'))>0)
  ORDER BY CASE WHEN p->>'sort'='name' THEN lower(x.display_name) END,
    CASE WHEN p->>'sort'='newest' THEN x.created_at END DESC,x.id
  LIMIT 26 OFFSET skip FOR SHARE OF x
 LOOP
  IF jsonb_array_length(rows_json)=25 THEN
   RETURN jsonb_build_object('items',rows_json,'next_offset',CASE WHEN skip<=9975 THEN skip+25 END);
  END IF;
  rows_json=rows_json||jsonb_build_array(app.platform_tenant_item(t,show_invite));
 END LOOP;
 RETURN jsonb_build_object('items',rows_json,'next_offset',NULL);
END $$;
"""


WRITER = r"""
CREATE FUNCTION app.platform_tenant_write(p jsonb,actor uuid,issuer text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE act text=p->>'action'; request uuid=(p->>'request_id')::uuid;
 digest bytea=sha256(convert_to(p::text,'UTF8')); prior app.platform_tenant_commands;
 target uuid=(p->>'tenant_id')::uuid; t app.tenants; stage text; previous_tenant text;
 proof_id uuid=(p->>'grant_id')::uuid; proof_revision integer=(p->>'grant_revision')::integer;
 offer app.platform_admin_bootstraps; invite uuid=(p->>'invitation_id')::uuid;
 expected integer=(p->>'expected_revision')::integer; recipient uuid; issued timestamptz;
 brand app.public_brand_publications; guard_row infra.environment_guard;
BEGIN
 SELECT * INTO prior FROM app.platform_tenant_commands WHERE actor_id=actor AND request_id=request;
 IF prior.actor_id IS NOT NULL THEN
  IF prior.intent_digest<>digest THEN RAISE EXCEPTION 'Command changed' USING ERRCODE='40001';END IF;
  target=prior.tenant_id;
 ELSIF act='accept' THEN
  SELECT tenant_id INTO target FROM app.platform_admin_bootstraps
   WHERE id=invite AND recipient_id=actor AND state='pending';
  IF NOT FOUND THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
 ELSIF act='create' THEN
  IF jsonb_typeof(p->'slug') IS DISTINCT FROM 'string' OR p->>'slug'!~'^[a-z][a-z0-9-]{0,62}$'
   OR jsonb_typeof(p->'display_name') IS DISTINCT FROM 'string' OR length(p->>'display_name') NOT BETWEEN 1 AND 80
   OR p->>'display_name'<>btrim(p->>'display_name') OR p->>'display_name'~'[<>[:cntrl:]]'
  THEN RAISE EXCEPTION 'Invalid tenant' USING ERRCODE='23514';END IF;
  target=gen_random_uuid();expected=0;
 END IF;

 -- The tenant is also the serialization point for P2-31 member changes and
 -- P2-41 enrollment. Never upgrade a tenant membership reader's shared lock.
 IF act<>'create' OR prior.actor_id IS NOT NULL THEN
  SELECT * INTO t FROM app.tenants WHERE id=target FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Tenant unavailable' USING ERRCODE='42501';END IF;
  stage=app.platform_tenant_state(t);
 END IF;
 IF act='accept' THEN
  -- Recheck the ORIGINAL operator's live manual grant without impersonating
  -- them. Lock it before the offer, just like revocation/quarantine.
  guard_row=app.platform_management_environment();
  SELECT g.id,g.revision INTO proof_id,proof_revision
   FROM app.platform_admin_bootstraps b JOIN app.platform_management_grants g
    ON g.id=b.grant_id AND g.revision=b.grant_revision AND g.user_id=b.actor_id
   JOIN app.users manager ON manager.id=g.user_id AND manager.oidc_issuer=g.oidc_issuer
    AND manager.oidc_subject=g.oidc_subject
   JOIN app.users u ON u.id=b.recipient_id AND u.oidc_subject=b.oidc_subject AND u.oidc_issuer=b.oidc_issuer
   WHERE b.id=invite AND b.tenant_id=target AND u.id=actor AND b.actor_id<>actor
    AND b.oidc_issuer=issuer AND g.oidc_issuer=issuer AND g.status='active'
    AND g.environment=guard_row.environment AND g.instance_id=guard_row.instance_id
    AND g.capability='first_admin_bootstrap' AND g.scope_kind='platform' AND g.tenant_id IS NULL
   FOR SHARE OF g,manager,u;
  IF NOT FOUND THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
  SELECT * INTO offer FROM app.platform_admin_bootstraps WHERE id=invite AND recipient_id=actor FOR UPDATE;
  IF NOT FOUND OR offer.tenant_id<>target OR offer.grant_id<>proof_id OR offer.grant_revision<>proof_revision
  THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
  expected=offer.tenant_revision;
 END IF;

 -- Only an exact retry under current authority may recover a receipt. Never
 -- serve a stored tenant snapshot, reactivate an old grant or reissue a token.
 IF prior.actor_id IS NOT NULL THEN
  IF prior.result_revision<>t.version OR (act='accept' AND (offer.state<>'consumed'
    OR NOT EXISTS(SELECT FROM app.tenant_memberships WHERE tenant_id=target AND user_id=actor
       AND status='active' AND role='tenant_admin')))
   OR (act='issue' AND NOT EXISTS(SELECT FROM app.platform_admin_bootstraps WHERE id=prior.invitation_id
        AND state='pending' AND expires_at>clock_timestamp()))
  THEN RAISE EXCEPTION 'Command no longer current' USING ERRCODE='40001';END IF;
  RETURN app.platform_tenant_item(t,act IN('issue','revoke'));
 END IF;
 IF act='accept' AND (offer.state<>'pending' OR offer.expires_at<=clock_timestamp())
 THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
 IF act<>'create' AND t.version IS DISTINCT FROM expected
 THEN RAISE EXCEPTION 'Tenant changed' USING ERRCODE='40001';END IF;
 IF act IN('issue','accept','revoke') AND (stage<>'draft'
  OR EXISTS(SELECT FROM app.tenant_memberships WHERE tenant_id=target))
 THEN RAISE EXCEPTION 'Initial assignment unavailable' USING ERRCODE='42501';END IF;

 IF act='issue' THEN
  IF jsonb_typeof(p->'recipient_subject') IS DISTINCT FROM 'string'
    OR p->>'recipient_subject'!~'^[!-~]{1,255}$'
  THEN RAISE EXCEPTION 'Invalid recipient' USING ERRCODE='23514';END IF;
  SELECT id INTO recipient FROM app.users WHERE oidc_issuer=issuer AND oidc_subject=p->>'recipient_subject'
   AND id<>actor FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Recipient unavailable' USING ERRCODE='42501';END IF;
  issued=clock_timestamp();
  UPDATE app.platform_admin_bootstraps SET state='revoked'
   WHERE tenant_id=target AND state='pending' AND expires_at<=issued;
  INSERT INTO app.platform_admin_bootstraps(tenant_id,tenant_revision,actor_id,grant_id,grant_revision,
    recipient_id,oidc_issuer,oidc_subject,state,issued_at,expires_at)
   VALUES(target,t.version+1,actor,proof_id,proof_revision,recipient,issuer,p->>'recipient_subject',
    'pending',issued,issued+interval '24 hours') RETURNING id INTO invite;
 ELSIF act='revoke' THEN
  UPDATE app.platform_admin_bootstraps SET state='revoked'
   WHERE id=invite AND tenant_id=target AND state='pending' AND tenant_revision=t.version;
  IF NOT FOUND THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
 ELSIF act='accept' THEN
  UPDATE app.platform_admin_bootstraps SET state='consumed'
   WHERE id=invite AND state='pending' AND expires_at>clock_timestamp();
  IF NOT FOUND THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
 ELSIF act IN('suspend','archive','reactivate') THEN
  IF p->>'reason' IS NULL OR p->>'reason' NOT IN('security','maintenance','customer_request','recovery')
  THEN RAISE EXCEPTION 'Invalid reason' USING ERRCODE='23514';END IF;
  IF (act='suspend' AND stage<>'active') OR (act='archive' AND stage='archived')
   OR (act='reactivate' AND (stage NOT IN('suspended','archived')
    OR NOT EXISTS(SELECT FROM app.tenant_memberships WHERE tenant_id=target AND role='tenant_admin' AND status='active')))
  THEN RAISE EXCEPTION 'Lifecycle transition unavailable' USING ERRCODE='40001';END IF;
  -- Never revive admission proofs or a public head, including legacy inactive
  -- tenants that predate this lifecycle writer. Preserve historical payloads.
  UPDATE app.platform_admin_bootstraps SET state='revoked' WHERE tenant_id=target AND state='pending';
  UPDATE app.customer_invitations SET state=CASE WHEN state='pending' THEN 'revoked' ELSE state END,
    revision=revision+1,ciphertext=NULL WHERE tenant_id=target AND (state='pending' OR ciphertext IS NOT NULL);
  UPDATE app.customer_enrollments SET state='revoked',revision=revision+1
   WHERE tenant_id=target AND state IN('pending','approved');
  SELECT b.* INTO brand FROM app.public_brand_heads h JOIN app.public_brand_publications b
    ON b.tenant_id=h.tenant_id AND b.revision=h.revision WHERE h.tenant_id=target AND b.published FOR UPDATE OF h;
  IF FOUND THEN
   INSERT INTO app.public_brand_publications(tenant_id,revision,expected_revision,request_id,published,payload,
     actor_id,management_grant_id,management_revision)
    VALUES(target,brand.revision+1,brand.revision,gen_random_uuid(),false,brand.payload,actor,proof_id,proof_revision);
   UPDATE app.public_brand_heads SET revision=brand.revision+1 WHERE tenant_id=target;
  END IF;
 END IF;

 -- Existing privacy audit triggers require a matching transaction-local
 -- selector. Restore it before returning; no financial context is granted.
 previous_tenant=current_setting('fincopilot.tenant_id',true);
 PERFORM set_config('fincopilot.tenant_id',target::text,true);
 IF act IN('suspend','archive','reactivate') THEN
  -- worker.require_scope validates its own generation, not tenants.version.
  -- A second fence on reactivation also covers legacy inactive rows and work
  -- queued while unavailable. Leave consent, expiry and the principal intact.
  -- A worker may already hold a scope lock while waiting for the tenant.
  PERFORM 1 FROM worker.scopes WHERE tenant_id=target AND status='active' ORDER BY id FOR UPDATE NOWAIT;
  UPDATE worker.scopes SET version=version+1 WHERE tenant_id=target AND status='active';
 END IF;
 IF act='create' THEN
  INSERT INTO app.tenants(id,slug,display_name,status) VALUES(target,p->>'slug',p->>'display_name','closed')
   RETURNING * INTO t;
  INSERT INTO app.tenant_settings(tenant_id,display_name) VALUES(target,t.display_name);
 ELSE
  IF act='accept' THEN
   INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES(target,actor,'tenant_admin');
  END IF;
  UPDATE app.tenants SET status=CASE WHEN act='suspend' THEN 'suspended'
    WHEN act IN('accept','reactivate') THEN 'active' ELSE 'closed' END
   WHERE id=target RETURNING * INTO t;
 END IF;
 PERFORM set_config('fincopilot.tenant_id',COALESCE(previous_tenant,''),true);
 INSERT INTO app.platform_tenant_commands(actor_id,request_id,action,tenant_id,grant_id,grant_revision,
    expected_revision,result_revision,intent_digest,reason,invitation_id)
  VALUES(actor,request,act,target,proof_id,proof_revision,expected,t.version,digest,p->>'reason',invite);
 RETURN app.platform_tenant_item(t,act IN('issue','revoke'));
END $$;
"""


API = r"""
CREATE FUNCTION app.platform_tenants(p jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE actor uuid=app.tenant_actor_id(); act text=p->>'action'; cap text; proof jsonb; required text[];
 field text; issuer text; guard_row infra.environment_guard; show_invite boolean=false; result jsonb;
BEGIN
 IF session_user<>'fincopilot_app' OR actor IS NULL
 THEN RAISE EXCEPTION 'Platform access denied' USING ERRCODE='42501';END IF;
 guard_row=app.platform_management_environment();
 IF guard_row.environment IS DISTINCT FROM 'development' OR guard_row.data_mode IS DISTINCT FROM 'synthetic'
 THEN RAISE EXCEPTION 'Platform environment denied' USING ERRCODE='42501';END IF;
 issuer='http://localhost:18080/realms/fincopilot-dev';
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR octet_length(p::text)>16384 OR act IS NULL
 THEN RAISE EXCEPTION 'Invalid platform command' USING ERRCODE='23514';END IF;
 required=CASE act
  WHEN 'list' THEN ARRAY['q','status','sort','offset']
  WHEN 'detail' THEN ARRAY['tenant_id']
  WHEN 'preferences' THEN ARRAY[]::text[]
  WHEN 'save_preferences' THEN ARRAY['request_id','expected_revision','pinned_tenant_ids','saved_views']
  WHEN 'create' THEN ARRAY['request_id','slug','display_name']
  WHEN 'issue' THEN ARRAY['tenant_id','request_id','expected_revision','recipient_subject']
  WHEN 'revoke' THEN ARRAY['tenant_id','request_id','expected_revision','invitation_id']
  WHEN 'inbox' THEN ARRAY[]::text[]
  WHEN 'accept' THEN ARRAY['invitation_id','request_id','confirmed']
  ELSE CASE WHEN act IN('suspend','archive','reactivate') THEN
   ARRAY['tenant_id','request_id','expected_revision','confirmed','reason'] END END;
 IF required IS NULL THEN RAISE EXCEPTION 'Invalid platform action' USING ERRCODE='23514';END IF;
 IF act NOT IN('inbox','accept') THEN
  required=required||ARRAY['grant_id','grant_revision'];
  cap=CASE WHEN act IN('issue','revoke') THEN 'first_admin_bootstrap'
   WHEN act IN('create','suspend','archive','reactivate') THEN 'tenant_lifecycle' ELSE 'registry_read' END;
 END IF;
 IF NOT(p ?& required) OR (p-'action')-required<>'{}'::jsonb
  OR (p ? 'confirmed' AND p->'confirmed' IS DISTINCT FROM 'true'::jsonb)
 THEN RAISE EXCEPTION 'Invalid platform command' USING ERRCODE='23514';END IF;
 FOREACH field IN ARRAY ARRAY['request_id','invitation_id','grant_id','tenant_id'] LOOP
  IF p ? field AND (jsonb_typeof(p->field) IS DISTINCT FROM 'string'
    OR p->>field!~*'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')
  THEN RAISE EXCEPTION 'Invalid platform identifier' USING ERRCODE='23514';END IF;
 END LOOP;
 FOREACH field IN ARRAY ARRAY['grant_revision','expected_revision'] LOOP
  IF p ? field AND (jsonb_typeof(p->field) IS DISTINCT FROM 'number' OR p->>field!~'^(0|[1-9][0-9]{0,9})$'
    OR (p->>field)::bigint>2147483647 OR (p->>field='0' AND (field='grant_revision' OR act<>'save_preferences')))
  THEN RAISE EXCEPTION 'Invalid platform revision' USING ERRCODE='23514';END IF;
 END LOOP;
 IF cap IS NOT NULL THEN
  proof=app.platform_management_context(jsonb_build_object('scope_kind','platform','tenant_id',NULL,'capability',cap));
  IF (proof->>'grant_id')::uuid<>(p->>'grant_id')::uuid OR proof->'revision'<>p->'grant_revision'
  THEN RAISE EXCEPTION 'Platform authority changed' USING ERRCODE='42501';END IF;
 ELSE
  PERFORM 1 FROM app.users WHERE id=actor AND oidc_issuer=issuer AND length(btrim(oidc_subject))>0 FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
 END IF;
 IF act='inbox' THEN
  SELECT jsonb_build_object('items',COALESCE(jsonb_agg(item ORDER BY issued_at DESC,id),'[]'::jsonb)) INTO result
  FROM (SELECT b.id,b.issued_at,jsonb_build_object('tenant_id',b.tenant_id,'invitation_id',b.id,
      'display_name',t.display_name,'expires_at',b.expires_at) item
    FROM app.platform_admin_bootstraps b JOIN app.tenants t ON t.id=b.tenant_id AND t.version=b.tenant_revision
    JOIN app.users u ON u.id=b.recipient_id AND u.oidc_subject=b.oidc_subject AND u.oidc_issuer=b.oidc_issuer
    JOIN app.platform_management_grants g ON g.id=b.grant_id AND g.revision=b.grant_revision AND g.user_id=b.actor_id
    JOIN app.users manager ON manager.id=g.user_id AND manager.oidc_issuer=g.oidc_issuer AND manager.oidc_subject=g.oidc_subject
    WHERE b.recipient_id=actor AND b.state='pending' AND b.expires_at>clock_timestamp()
     AND g.status='active' AND g.scope_kind='platform' AND g.capability='first_admin_bootstrap'
     AND g.environment=guard_row.environment AND g.instance_id=guard_row.instance_id AND g.oidc_issuer=issuer
     AND app.platform_tenant_state(t)='draft' AND NOT EXISTS(SELECT FROM app.tenant_memberships WHERE tenant_id=t.id)
    ORDER BY b.issued_at DESC,b.id LIMIT 25 FOR SHARE OF t,g,manager) entries;
  RETURN result;
 END IF;
 IF act IN('list','detail') THEN
  PERFORM 1 FROM app.platform_management_grants g JOIN app.users u ON u.id=g.user_id
   WHERE g.user_id=actor AND g.status='active' AND g.capability='first_admin_bootstrap' AND g.scope_kind='platform'
    AND g.environment=guard_row.environment AND g.instance_id=guard_row.instance_id
    AND g.oidc_issuer=issuer AND g.oidc_subject=u.oidc_subject FOR SHARE OF g;
  show_invite=FOUND;
  RETURN app.platform_registry(p,show_invite);
 END IF;
 IF p ? 'request_id' THEN
  PERFORM pg_advisory_xact_lock(hashtextextended('platform-command:'||actor::text||':'||(p->>'request_id')::uuid::text,0));
 END IF;
 IF act IN('preferences','save_preferences') THEN RETURN app.platform_preferences(p,actor);END IF;
 RETURN app.platform_tenant_write(p,actor,issuer);
EXCEPTION
 WHEN unique_violation OR lock_not_available THEN RAISE EXCEPTION 'Platform command conflicted' USING ERRCODE='40001';
 WHEN invalid_text_representation OR numeric_value_out_of_range OR invalid_parameter_value
  THEN RAISE EXCEPTION 'Invalid platform command' USING ERRCODE='23514';
END $$;
"""
