"""Explicit synthetic customer enrollment; no bank, staff or management grants."""

from alembic import op

revision = "p241_0057"
down_revision = "p240_0056"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(FUNCTIONS)
    for table in (
        "customer_enrollment_contexts",
        "customer_enrollments",
        "customer_invitations",
        "customer_enrollment_commands",
    ):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(
            f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
    for name, argument in (
        ("context", ""),
        ("guard", ""),
        ("view", "app.customer_enrollments"),
        ("invitation_view", "app.customer_invitations"),
        ("documents", "jsonb"),
        ("admin_context", "jsonb"),
    ):
        op.execute(
            f"REVOKE ALL ON FUNCTION app.customer_enrollment_{name}({argument}) FROM PUBLIC,fincopilot_app"
        )
    for name in ("bind", "release", "status", "join", "complete", "admin"):
        op.execute(f"REVOKE ALL ON FUNCTION app.customer_enrollment_{name}(jsonb) FROM PUBLIC")
        op.execute(
            f"GRANT EXECUTE ON FUNCTION app.customer_enrollment_{name}(jsonb) TO fincopilot_app"
        )


def downgrade() -> None:
    raise RuntimeError(
        "Preserve enrollment and invitation receipts: forward repair or protected restore"
    )


SCHEMA = r"""
CREATE TABLE app.customer_enrollment_contexts(
 backend_id integer NOT NULL,transaction_id bigint NOT NULL,
 actor_id uuid NOT NULL REFERENCES app.users(id) ON DELETE CASCADE,
 tenant_id uuid NOT NULL REFERENCES app.tenants(id),contact_digest text NOT NULL CHECK(contact_digest~'^[a-f0-9]{64}$'),
 binding jsonb NOT NULL,expires_at timestamptz NOT NULL,PRIMARY KEY(backend_id,transaction_id)
);
CREATE TABLE app.customer_enrollments(
 tenant_id uuid NOT NULL REFERENCES app.tenants(id),user_id uuid NOT NULL REFERENCES app.users(id) ON DELETE CASCADE,
 request_id uuid NOT NULL,revision integer NOT NULL CHECK(revision>0),
 state text NOT NULL CHECK(state IN('pending','approved','rejected','joining','completed','revoked')),
 policy_revision integer NOT NULL CHECK(policy_revision>0),contact_digest text NOT NULL CHECK(contact_digest~'^[a-f0-9]{64}$'),
 terms jsonb NOT NULL,privacy jsonb NOT NULL,invitation_digest text,
 workspace_id uuid,expires_at timestamptz,created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(tenant_id,user_id),UNIQUE(tenant_id,request_id),
 CHECK((state='completed')=(workspace_id IS NOT NULL)),
 CHECK(invitation_digest IS NULL OR invitation_digest~'^[a-f0-9]{64}$')
);
CREATE INDEX customer_enrollments_queue ON app.customer_enrollments(tenant_id,state,created_at,user_id);
CREATE TABLE app.customer_invitations(
 id uuid PRIMARY KEY,tenant_id uuid NOT NULL REFERENCES app.tenants(id),
 actor_id uuid NOT NULL REFERENCES app.users(id) ON DELETE CASCADE,request_id uuid NOT NULL,
 contact_digest text NOT NULL CHECK(contact_digest~'^[a-f0-9]{64}$'),
 token_digest text NOT NULL UNIQUE CHECK(token_digest~'^[a-f0-9]{64}$'),
 policy_revision integer NOT NULL CHECK(policy_revision>0),revision integer NOT NULL DEFAULT 1 CHECK(revision>0),
 state text NOT NULL DEFAULT 'pending' CHECK(state IN('pending','consumed','revoked')),
 ciphertext text CHECK(length(ciphertext) BETWEEN 56 AND 8192 AND ciphertext~'^[a-f0-9]+$' AND length(ciphertext)%2=0),
 delivery_state text NOT NULL DEFAULT 'pending' CHECK(delivery_state IN('pending','sending','captured','rejected','rate_limited','unknown','unavailable')),
 issued_at timestamptz NOT NULL DEFAULT clock_timestamp(),expires_at timestamptz NOT NULL,
 UNIQUE(tenant_id,actor_id,request_id),CHECK(expires_at>issued_at AND expires_at<=issued_at+interval '10 minutes')
);
CREATE INDEX customer_invitations_contact ON app.customer_invitations(tenant_id,contact_digest,state);
CREATE TABLE app.customer_enrollment_commands(
 tenant_id uuid NOT NULL REFERENCES app.tenants(id),actor_id uuid NOT NULL REFERENCES app.users(id) ON DELETE CASCADE,
 request_id uuid NOT NULL,payload jsonb NOT NULL,receipt jsonb NOT NULL,
 PRIMARY KEY(tenant_id,actor_id,request_id)
);
"""


FUNCTIONS = r"""
CREATE FUNCTION app.customer_enrollment_guard() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF TG_TABLE_NAME='customer_enrollment_contexts' THEN
  IF EXISTS(SELECT 1 FROM app.customer_enrollment_contexts WHERE backend_id=NEW.backend_id AND transaction_id=NEW.transaction_id)
  THEN RAISE EXCEPTION 'Enrollment context not released' USING ERRCODE='23514';END IF;
 ELSE
  IF EXISTS(SELECT 1 FROM app.customer_enrollments WHERE tenant_id=NEW.tenant_id AND user_id=NEW.user_id AND state='joining')
  THEN RAISE EXCEPTION 'Enrollment provisioning incomplete' USING ERRCODE='23514';END IF;
 END IF;
 RETURN NULL;
END $$;
CREATE CONSTRAINT TRIGGER customer_context_complete AFTER INSERT OR UPDATE ON app.customer_enrollment_contexts
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION app.customer_enrollment_guard();
CREATE CONSTRAINT TRIGGER customer_provisioning_complete AFTER INSERT OR UPDATE ON app.customer_enrollments
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION app.customer_enrollment_guard();

CREATE FUNCTION app.customer_enrollment_bind(p jsonb) RETURNS void LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE b jsonb;actual jsonb;t uuid;expires timestamptz;
BEGIN
 PERFORM app.platform_management_environment();
 IF session_user<>'fincopilot_app' OR app.tenant_actor_id() IS NULL
  OR jsonb_typeof(p) IS DISTINCT FROM 'object' OR octet_length(p::text)>8192
  OR p-ARRAY['issuer','subject','contact_digest','expires_at','binding']<>'{}'::jsonb
  OR NOT(p ?& ARRAY['issuer','subject','contact_digest','expires_at','binding'])
  OR jsonb_typeof(p->'issuer') IS DISTINCT FROM 'string' OR jsonb_typeof(p->'subject') IS DISTINCT FROM 'string'
  OR jsonb_typeof(p->'contact_digest') IS DISTINCT FROM 'string' OR p->>'contact_digest'!~'^[a-f0-9]{64}$'
  OR jsonb_typeof(p->'expires_at') IS DISTINCT FROM 'number' OR p->>'expires_at'!~'^[0-9]{1,12}$'
  OR jsonb_typeof(p->'binding') IS DISTINCT FROM 'object'
 THEN RAISE EXCEPTION 'Enrollment identity unavailable' USING ERRCODE='42501';END IF;
 expires=to_timestamp((p->>'expires_at')::bigint);
 IF expires<=clock_timestamp() OR expires>clock_timestamp()+interval '315 seconds'
  OR NOT EXISTS(SELECT 1 FROM app.users WHERE id=app.tenant_actor_id() AND oidc_issuer=p->>'issuer' AND oidc_subject=p->>'subject')
 THEN RAISE EXCEPTION 'Enrollment identity unavailable' USING ERRCODE='42501';END IF;
 b=p->'binding';t=(b->>'tenant_id')::uuid;
 -- Tenant-first UPDATE precedes any publication SHARE lock. Serializes explicit
 -- join/admin changes without granting callers tenant-table UPDATE privileges.
 PERFORM 1 FROM app.tenants WHERE id=t AND status='active' FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Enrollment unavailable' USING ERRCODE='42501';END IF;
 actual=app.public_brand_auth_resolve(b->>'slug',b->>'method',b->>'purpose');
 IF actual IS DISTINCT FROM b THEN RAISE EXCEPTION 'Enrollment policy changed' USING ERRCODE='40001';END IF;
 INSERT INTO app.customer_enrollment_contexts(backend_id,transaction_id,actor_id,tenant_id,contact_digest,binding,expires_at)
  VALUES(pg_backend_pid(),txid_current(),app.tenant_actor_id(),t,p->>'contact_digest',b,expires);
END $$;

CREATE FUNCTION app.customer_enrollment_context() RETURNS app.customer_enrollment_contexts
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.customer_enrollment_contexts;actual jsonb;
BEGIN
 PERFORM app.platform_management_environment();
 SELECT * INTO c FROM app.customer_enrollment_contexts WHERE backend_id=pg_backend_pid() AND transaction_id=txid_current();
 IF session_user<>'fincopilot_app' OR NOT FOUND OR c.actor_id IS DISTINCT FROM app.tenant_actor_id() OR c.expires_at<=clock_timestamp()
 THEN RAISE EXCEPTION 'Enrollment identity unavailable' USING ERRCODE='42501';END IF;
 actual=app.public_brand_auth_resolve(c.binding->>'slug',c.binding->>'method',c.binding->>'purpose');
 IF actual IS DISTINCT FROM c.binding THEN RAISE EXCEPTION 'Enrollment policy changed' USING ERRCODE='40001';END IF;
 RETURN c;
END $$;

CREATE FUNCTION app.customer_enrollment_release(p jsonb) RETURNS void LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF p IS DISTINCT FROM '{}'::jsonb THEN RAISE EXCEPTION 'Invalid enrollment request' USING ERRCODE='23514';END IF;
 PERFORM app.customer_enrollment_context();
 DELETE FROM app.customer_enrollment_contexts WHERE backend_id=pg_backend_pid() AND transaction_id=txid_current();
END $$;

CREATE FUNCTION app.customer_enrollment_view(r app.customer_enrollments) RETURNS jsonb
 LANGUAGE sql STABLE SET search_path=pg_catalog,pg_temp AS $$
 SELECT jsonb_build_object('request_id',(r).request_id,'revision',(r).revision,'state',
  CASE WHEN(r).state IN('pending','approved') AND(r).expires_at<=clock_timestamp() THEN 'expired' ELSE(r).state END,
  'tenant_id',(r).tenant_id,'policy_revision',(r).policy_revision,'workspace_id',(r).workspace_id,'expires_at',(r).expires_at)
$$;

CREATE FUNCTION app.customer_enrollment_invitation_view(r app.customer_invitations) RETURNS jsonb
 LANGUAGE sql STABLE SET search_path=pg_catalog,pg_temp AS $$
 SELECT jsonb_build_object('invitation_id',(r).id,'revision',(r).revision,'state',
  CASE WHEN(r).state='pending' AND(r).expires_at<=clock_timestamp() THEN 'expired' ELSE(r).state END,
  'expires_at',(r).expires_at,'delivery_state',(r).delivery_state)
$$;

CREATE FUNCTION app.customer_enrollment_documents(p jsonb) RETURNS void LANGUAGE plpgsql IMMUTABLE
 SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF p->'confirmed' IS DISTINCT FROM 'true'::jsonb
  OR p->'terms'->>'version' IS DISTINCT FROM '1' OR p->'privacy'->>'version' IS DISTINCT FROM '1'
  OR p->'terms' IS DISTINCT FROM '{"kind":"terms","version": 1,"digest":"c10294bdf333b429ec438af972de10657f2af8c76251c697cec08511f45b6154"}'::jsonb
  OR p->'privacy' IS DISTINCT FROM '{"kind":"privacy","version": 1,"digest":"7b0ae6b2a50bff3e7fedb4e779b75bc8cdf0e19351a1da77aeb5e928c0fc02bf"}'::jsonb
 THEN RAISE EXCEPTION 'Enrollment confirmation changed' USING ERRCODE='23514';END IF;
END $$;

CREATE FUNCTION app.customer_enrollment_status(p jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.customer_enrollment_contexts;r app.customer_enrollments;
BEGIN
 c=app.customer_enrollment_context();
 IF p IS DISTINCT FROM '{}'::jsonb THEN RAISE EXCEPTION 'Invalid enrollment request' USING ERRCODE='23514';END IF;
 SELECT * INTO r FROM app.customer_enrollments WHERE tenant_id=c.tenant_id AND user_id=c.actor_id;
 IF NOT FOUND THEN RETURN NULL;END IF;
 RETURN app.customer_enrollment_view(r);
END $$;

CREATE FUNCTION app.customer_enrollment_join(p jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.customer_enrollment_contexts;r app.customer_enrollments;i app.customer_invitations;
 req uuid;expected integer;mode text;inv text;membership app.tenant_memberships;next_revision integer=1;
 previous_tenant text;
BEGIN
 c=app.customer_enrollment_context();mode=c.binding->>'enrollment_mode';
 IF mode='closed' THEN RAISE EXCEPTION 'Enrollment closed' USING ERRCODE='42501';END IF;
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR octet_length(p::text)>4096
  OR p-ARRAY['request_id','expected_revision','confirmed','terms','privacy','invitation_digest']<>'{}'::jsonb
  OR NOT(p ?& ARRAY['request_id','expected_revision','confirmed','terms','privacy','invitation_digest'])
  OR jsonb_typeof(p->'request_id') IS DISTINCT FROM 'string'
  OR jsonb_typeof(p->'expected_revision') IS DISTINCT FROM 'number' OR p->>'expected_revision'!~'^[0-9]{1,10}$'
  OR(p->>'expected_revision')::bigint>2147483646
 THEN RAISE EXCEPTION 'Invalid enrollment request' USING ERRCODE='23514';END IF;
 PERFORM app.customer_enrollment_documents(p);
 req=(p->>'request_id')::uuid;expected=(p->>'expected_revision')::integer;inv=p->>'invitation_digest';
 IF inv IS NOT NULL AND inv!~'^[a-f0-9]{64}$' THEN RAISE EXCEPTION 'Invalid invitation' USING ERRCODE='23514';END IF;
 SELECT * INTO r FROM app.customer_enrollments WHERE tenant_id=c.tenant_id AND user_id=c.actor_id FOR UPDATE;
 SELECT * INTO membership FROM app.tenant_memberships WHERE tenant_id=c.tenant_id AND user_id=c.actor_id FOR UPDATE;
 IF r.state='completed' THEN
  IF r.request_id<>req OR expected<>r.revision-2 OR r.contact_digest<>c.contact_digest OR r.policy_revision<>(c.binding->>'policy_revision')::integer
   OR r.invitation_digest IS DISTINCT FROM inv OR membership.status IS DISTINCT FROM 'active' OR membership.role IS DISTINCT FROM 'tenant_user'
  THEN RAISE EXCEPTION 'Enrollment cannot be replayed' USING ERRCODE='40001';END IF;
  RETURN app.customer_enrollment_view(r);
 END IF;
 IF membership.id IS NOT NULL THEN RAISE EXCEPTION 'Existing membership requires its own lifecycle' USING ERRCODE='42501';END IF;
 IF EXISTS(SELECT 1 FROM app.customer_enrollment_commands WHERE tenant_id=c.tenant_id AND actor_id=c.actor_id AND request_id=req)
 THEN RAISE EXCEPTION 'Enrollment attempt no longer current' USING ERRCODE='40001';END IF;
 IF r.user_id IS NOT NULL AND r.request_id<>req AND expected=r.revision AND r.state<>'revoked'
  AND(r.state='rejected' OR(r.state IN('pending','approved') AND(r.expires_at<=clock_timestamp() OR r.policy_revision<>(c.binding->>'policy_revision')::integer)))
 THEN
  -- Retain affirmative document/version evidence for the old attempt. A new
  -- request is explicit, CAS-bound and never revives the old request/capability.
  INSERT INTO app.customer_enrollment_commands(tenant_id,actor_id,request_id,payload,receipt)
   VALUES(c.tenant_id,c.actor_id,r.request_id,jsonb_build_object('action','archived_join','terms',r.terms,'privacy',r.privacy,'policy_revision',r.policy_revision),app.customer_enrollment_view(r));
  next_revision=r.revision+1;
  DELETE FROM app.customer_enrollments WHERE tenant_id=c.tenant_id AND user_id=c.actor_id;
  r=NULL;expected=0;
 END IF;
 IF r.user_id IS NULL THEN
  IF expected<>0 THEN RAISE EXCEPTION 'Enrollment revision changed' USING ERRCODE='40001';END IF;
 ELSE
  IF r.request_id<>req OR r.contact_digest<>c.contact_digest OR r.policy_revision<>(c.binding->>'policy_revision')::integer
   OR r.invitation_digest IS DISTINCT FROM inv
  THEN RAISE EXCEPTION 'Enrollment request changed' USING ERRCODE='40001';END IF;
  IF r.state='pending' AND expected IN(0,r.revision) AND r.expires_at>clock_timestamp() THEN RETURN app.customer_enrollment_view(r);END IF;
  IF r.state<>'approved' OR r.revision<>expected OR r.expires_at<=clock_timestamp()
  THEN RAISE EXCEPTION 'Enrollment approval unavailable' USING ERRCODE='40001';END IF;
 END IF;
 IF mode='invite_only' THEN
  SELECT * INTO i FROM app.customer_invitations WHERE tenant_id=c.tenant_id AND token_digest=inv FOR UPDATE;
  IF NOT FOUND OR i.state<>'pending' OR i.contact_digest<>c.contact_digest OR i.expires_at<=clock_timestamp()
   OR i.policy_revision<>(c.binding->>'policy_revision')::integer
  THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
 ELSIF inv IS NOT NULL THEN RAISE EXCEPTION 'Invitation purpose unavailable' USING ERRCODE='42501';END IF;
 IF r.user_id IS NULL AND mode='approval_required' THEN
  IF(SELECT count(*) FROM app.customer_enrollments WHERE tenant_id=c.tenant_id AND state IN('pending','approved') AND expires_at>clock_timestamp())>=32
  THEN RAISE EXCEPTION 'Enrollment queue unavailable' USING ERRCODE='55000';END IF;
  INSERT INTO app.customer_enrollments(tenant_id,user_id,request_id,revision,state,policy_revision,contact_digest,terms,privacy,invitation_digest,expires_at)
   VALUES(c.tenant_id,c.actor_id,req,next_revision,'pending',(c.binding->>'policy_revision')::integer,c.contact_digest,p->'terms',p->'privacy',inv,clock_timestamp()+interval '10 minutes') RETURNING * INTO r;
  RETURN app.customer_enrollment_view(r);
 END IF;
 IF mode='approval_required' AND r.state IS DISTINCT FROM 'approved'
 THEN RAISE EXCEPTION 'Approval required' USING ERRCODE='42501';END IF;
 IF r.user_id IS NULL THEN
  INSERT INTO app.customer_enrollments(tenant_id,user_id,request_id,revision,state,policy_revision,contact_digest,terms,privacy,invitation_digest)
   VALUES(c.tenant_id,c.actor_id,req,next_revision,'joining',(c.binding->>'policy_revision')::integer,c.contact_digest,p->'terms',p->'privacy',inv) RETURNING * INTO r;
 ELSE
  UPDATE app.customer_enrollments SET state='joining',revision=revision+1,expires_at=NULL WHERE tenant_id=c.tenant_id AND user_id=c.actor_id RETURNING * INTO r;
 END IF;
 -- The verified pre-membership context authorizes this exact customer insert.
 -- Preserve the ordinary privacy audit's real user/tenant check; setting the
 -- transaction-local selector alone never substitutes for membership or consent.
 previous_tenant=current_setting('fincopilot.tenant_id',true);
 PERFORM set_config('fincopilot.tenant_id',c.tenant_id::text,true);
 INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES(c.tenant_id,c.actor_id,'tenant_user');
 PERFORM set_config('fincopilot.tenant_id',COALESCE(previous_tenant,''),true);
 IF i.id IS NOT NULL THEN UPDATE app.customer_invitations SET state='consumed',revision=revision+1,ciphertext=NULL WHERE id=i.id;END IF;
 RETURN app.customer_enrollment_view(r);
END $$;

CREATE FUNCTION app.customer_enrollment_complete(p jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.customer_enrollment_contexts;r app.customer_enrollments;w uuid;
BEGIN
 c=app.customer_enrollment_context();
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR p-'workspace_id'<>'{}'::jsonb OR jsonb_typeof(p->'workspace_id') IS DISTINCT FROM 'string'
 THEN RAISE EXCEPTION 'Invalid enrollment completion' USING ERRCODE='23514';END IF;
 w=(p->>'workspace_id')::uuid;
 SELECT * INTO r FROM app.customer_enrollments WHERE tenant_id=c.tenant_id AND user_id=c.actor_id FOR UPDATE;
 IF NOT FOUND OR r.state<>'joining' OR NOT EXISTS(SELECT 1 FROM app.tenant_memberships WHERE tenant_id=c.tenant_id AND user_id=c.actor_id AND status='active' AND role='tenant_user')
  OR NOT EXISTS(SELECT 1 FROM app.workspaces x JOIN app.memberships m ON(m.tenant_id,m.workspace_id,m.user_id)=(x.tenant_id,x.id,x.owner_user_id)
   WHERE x.tenant_id=c.tenant_id AND x.id=w AND x.owner_user_id=c.actor_id AND x.type='personal' AND m.role='Owner')
  OR EXISTS(SELECT 1 FROM app.memberships WHERE tenant_id=c.tenant_id AND workspace_id=w AND user_id<>c.actor_id)
  OR EXISTS(SELECT 1 FROM app.accounts WHERE tenant_id=c.tenant_id AND source_workspace_id=w)
  OR EXISTS(SELECT 1 FROM app.connections WHERE tenant_id=c.tenant_id AND workspace_id=w)
 THEN RAISE EXCEPTION 'Enrollment provisioning incomplete' USING ERRCODE='23514';END IF;
 UPDATE app.customer_enrollments SET state='completed',workspace_id=w,revision=revision+1 WHERE tenant_id=c.tenant_id AND user_id=c.actor_id RETURNING * INTO r;
 RETURN app.customer_enrollment_view(r);
END $$;

CREATE FUNCTION app.customer_enrollment_admin_context(p jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE t app.tenants;publication app.public_brand_publications;
BEGIN
 PERFORM app.tenant_members_context(p);
 IF p->>'action'='list_requests' THEN
  -- This GET is a current-admin metadata read. No mutation or lock upgrade, and
  -- no Origin header is required from a normal same-origin browser GET.
  SELECT * INTO t FROM app.tenants WHERE id=app.current_tenant_id() AND status='active' FOR SHARE;
 ELSE
  SELECT * INTO t FROM app.tenants WHERE id=app.current_tenant_id() AND status='active' FOR UPDATE;
 END IF;
 IF NOT FOUND THEN RAISE EXCEPTION 'Enrollment administration unavailable' USING ERRCODE='42501';END IF;
 IF p->>'action'='dispose_expired' THEN
  -- Clearing expired secret material requires current admin authority, never a
  -- public entry. Unpublishing must not prevent bounded private disposal.
  RETURN '{}'::jsonb;
 END IF;
 SELECT publication_row.* INTO publication FROM app.public_brand_heads h JOIN app.public_brand_publications publication_row
  ON(publication_row.tenant_id,publication_row.revision)=(h.tenant_id,h.revision) WHERE h.tenant_id=t.id AND publication_row.published FOR SHARE OF h;
 IF NOT FOUND THEN RAISE EXCEPTION 'Enrollment publication unavailable' USING ERRCODE='42501';END IF;
 PERFORM app.public_brand_validate(publication.payload);
 RETURN jsonb_build_object('slug',t.slug,'revision',publication.revision,'mode',publication.payload->>'enrollment_mode');
END $$;

CREATE FUNCTION app.customer_enrollment_admin(p jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE descriptor jsonb;act text;tenant uuid;actor uuid;req uuid;prior app.customer_enrollment_commands;
 r app.customer_enrollments;i app.customer_invitations;receipt jsonb;disposed integer;page_offset integer;
BEGIN
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR octet_length(p::text)>16384 OR jsonb_typeof(p->'action') IS DISTINCT FROM 'string'
 THEN RAISE EXCEPTION 'Invalid enrollment administration' USING ERRCODE='23514';END IF;
 descriptor=app.customer_enrollment_admin_context(p);act=p->>'action';tenant=app.current_tenant_id();actor=app.tenant_actor_id();
 IF act='descriptor' THEN
  IF p-ARRAY['tenant_version','membership_version','action']<>'{}'::jsonb THEN RAISE EXCEPTION 'Invalid enrollment query' USING ERRCODE='23514';END IF;
  RETURN descriptor;
 ELSIF act='list_requests' THEN
  IF p-ARRAY['tenant_version','membership_version','action','offset']<>'{}'::jsonb
   OR jsonb_typeof(p->'offset') IS DISTINCT FROM 'number' OR p->>'offset'!~'^[0-9]{1,5}$'
  THEN RAISE EXCEPTION 'Invalid enrollment query' USING ERRCODE='23514';END IF;
  page_offset=(p->>'offset')::integer;
  IF page_offset NOT BETWEEN 0 AND 10000 THEN RAISE EXCEPTION 'Invalid enrollment page' USING ERRCODE='23514';END IF;
  SELECT jsonb_build_object('items',coalesce(jsonb_agg(item ORDER BY created_at,user_id) FILTER(WHERE ordinal<=25),'[]'::jsonb),'has_more',coalesce(bool_or(ordinal>25),false),'offset',page_offset,'limit',25) INTO receipt
   FROM(SELECT app.customer_enrollment_view(e)||jsonb_build_object('user_id',e.user_id) item,e.created_at,e.user_id,row_number() OVER(ORDER BY e.created_at,e.user_id) ordinal
    FROM(SELECT * FROM app.customer_enrollments WHERE tenant_id=tenant AND state IN('pending','approved') ORDER BY created_at,user_id LIMIT 26 OFFSET page_offset)e)q;
  RETURN receipt;
 ELSIF act='dispose_expired' THEN
  IF p-ARRAY['tenant_version','membership_version','action']<>'{}'::jsonb THEN RAISE EXCEPTION 'Invalid outbox disposal' USING ERRCODE='23514';END IF;
  UPDATE app.customer_invitations SET ciphertext=NULL,delivery_state=CASE WHEN delivery_state='sending' THEN 'unknown' ELSE 'unavailable' END
   WHERE id IN(SELECT id FROM app.customer_invitations WHERE tenant_id=tenant AND expires_at<=clock_timestamp() AND ciphertext IS NOT NULL ORDER BY expires_at,id LIMIT 32 FOR UPDATE);
  GET DIAGNOSTICS disposed=ROW_COUNT;
  RETURN jsonb_build_object('disposed',disposed);
 ELSIF act IN('delivery_claim','delivery_result') THEN
  IF p-ARRAY['tenant_version','membership_version','action','invitation_id','outcome']<>'{}'::jsonb OR jsonb_typeof(p->'invitation_id') IS DISTINCT FROM 'string'
  THEN RAISE EXCEPTION 'Invalid delivery request' USING ERRCODE='23514';END IF;
  SELECT * INTO i FROM app.customer_invitations WHERE id=(p->>'invitation_id')::uuid AND tenant_id=tenant AND actor_id=actor FOR UPDATE;
  IF NOT FOUND OR i.state<>'pending' OR i.expires_at<=clock_timestamp() OR i.policy_revision<>(descriptor->>'revision')::integer
  THEN RAISE EXCEPTION 'Invitation unavailable' USING ERRCODE='42501';END IF;
  IF act='delivery_claim' THEN
   IF p ? 'outcome' OR i.delivery_state<>'pending' OR i.ciphertext IS NULL THEN RAISE EXCEPTION 'Invitation already attempted' USING ERRCODE='40001';END IF;
   UPDATE app.customer_invitations SET delivery_state='sending' WHERE id=i.id;
   RETURN jsonb_build_object('ciphertext',i.ciphertext,'issued_at',i.issued_at,'expires_at',i.expires_at);
  END IF;
  IF jsonb_typeof(p->'outcome') IS DISTINCT FROM 'string' OR p->>'outcome' NOT IN('captured','rejected','rate_limited','unknown','unavailable') OR i.delivery_state<>'sending'
  THEN RAISE EXCEPTION 'Invalid delivery result' USING ERRCODE='23514';END IF;
  UPDATE app.customer_invitations SET delivery_state=p->>'outcome',ciphertext=NULL WHERE id=i.id RETURNING * INTO i;
  RETURN app.customer_enrollment_invitation_view(i);
 END IF;
 IF act NOT IN('issue','review','revoke_invitation') OR jsonb_typeof(p->'request_id') IS DISTINCT FROM 'string'
 THEN RAISE EXCEPTION 'Invalid enrollment administration' USING ERRCODE='23514';END IF;
 req=(p->>'request_id')::uuid;
 SELECT * INTO prior FROM app.customer_enrollment_commands WHERE tenant_id=tenant AND actor_id=actor AND request_id=req;
 IF FOUND THEN
  -- Issuance ciphertext/UUID/token are randomized server inputs. A replay keeps
  -- the original receipt, but cannot change its recipient or operation.
  IF(act='issue' AND prior.payload IS DISTINCT FROM(p-ARRAY['invitation_id','token_digest','ciphertext','tenant_version','membership_version']))
   OR(act<>'issue' AND prior.payload IS DISTINCT FROM(p-ARRAY['tenant_version','membership_version']))
  THEN RAISE EXCEPTION 'Enrollment command changed' USING ERRCODE='40001';END IF;
  RETURN prior.receipt;
 END IF;
 IF act='issue' THEN
  IF p-ARRAY['tenant_version','membership_version','action','request_id','invitation_id','contact_digest','token_digest','ciphertext']<>'{}'::jsonb
   OR descriptor->>'mode'<>'invite_only' OR jsonb_typeof(p->'invitation_id') IS DISTINCT FROM 'string'
   OR jsonb_typeof(p->'contact_digest') IS DISTINCT FROM 'string' OR p->>'contact_digest'!~'^[a-f0-9]{64}$'
   OR jsonb_typeof(p->'token_digest') IS DISTINCT FROM 'string' OR p->>'token_digest'!~'^[a-f0-9]{64}$'
   OR jsonb_typeof(p->'ciphertext') IS DISTINCT FROM 'string' OR p->>'ciphertext'!~'^[a-f0-9]+$'
   OR length(p->>'ciphertext') NOT BETWEEN 56 AND 8192 OR length(p->>'ciphertext')%2<>0
  THEN RAISE EXCEPTION 'Invalid invitation issue' USING ERRCODE='23514';END IF;
  IF(SELECT count(*) FROM app.customer_invitations WHERE tenant_id=tenant AND state='pending' AND expires_at>clock_timestamp())>=32
  THEN RAISE EXCEPTION 'Invitation capacity unavailable' USING ERRCODE='55000';END IF;
  UPDATE app.customer_invitations SET state='revoked',revision=revision+1,ciphertext=NULL WHERE tenant_id=tenant AND contact_digest=p->>'contact_digest' AND state='pending';
  INSERT INTO app.customer_invitations(id,tenant_id,actor_id,request_id,contact_digest,token_digest,policy_revision,ciphertext,issued_at,expires_at)
   VALUES((p->>'invitation_id')::uuid,tenant,actor,req,p->>'contact_digest',p->>'token_digest',(descriptor->>'revision')::integer,p->>'ciphertext',statement_timestamp(),statement_timestamp()+interval '10 minutes') RETURNING * INTO i;
  receipt=app.customer_enrollment_invitation_view(i);
 ELSIF act='review' THEN
  IF p-ARRAY['tenant_version','membership_version','action','request_id','user_id','expected_revision','decision']<>'{}'::jsonb
   OR jsonb_typeof(p->'user_id') IS DISTINCT FROM 'string' OR jsonb_typeof(p->'expected_revision') IS DISTINCT FROM 'number'
   OR p->>'expected_revision'!~'^[1-9][0-9]{0,9}$' OR(p->>'expected_revision')::bigint>2147483646
   OR jsonb_typeof(p->'decision') IS DISTINCT FROM 'string' OR p->>'decision' NOT IN('approve','reject','revoke')
  THEN RAISE EXCEPTION 'Invalid enrollment decision' USING ERRCODE='23514';END IF;
  SELECT * INTO r FROM app.customer_enrollments WHERE tenant_id=tenant AND user_id=(p->>'user_id')::uuid FOR UPDATE;
  IF NOT FOUND OR descriptor->>'mode'<>'approval_required' OR r.policy_revision<>(descriptor->>'revision')::integer
   OR r.revision<>(p->>'expected_revision')::integer OR r.expires_at<=clock_timestamp()
   OR r.state NOT IN('pending','approved') OR(r.state='approved' AND p->>'decision'<>'revoke')
  THEN RAISE EXCEPTION 'Enrollment decision changed' USING ERRCODE='40001';END IF;
  UPDATE app.customer_enrollments SET state=CASE p->>'decision' WHEN 'approve' THEN 'approved' WHEN 'reject' THEN 'rejected' ELSE 'revoked' END,revision=revision+1
   WHERE tenant_id=tenant AND user_id=r.user_id RETURNING * INTO r;
  receipt=app.customer_enrollment_view(r)||jsonb_build_object('user_id',r.user_id);
 ELSE
  IF p-ARRAY['tenant_version','membership_version','action','request_id','invitation_id','expected_revision']<>'{}'::jsonb
   OR jsonb_typeof(p->'invitation_id') IS DISTINCT FROM 'string' OR jsonb_typeof(p->'expected_revision') IS DISTINCT FROM 'number'
   OR p->>'expected_revision'!~'^[1-9][0-9]{0,9}$' OR(p->>'expected_revision')::bigint>2147483646
  THEN RAISE EXCEPTION 'Invalid invitation revocation' USING ERRCODE='23514';END IF;
  SELECT * INTO i FROM app.customer_invitations WHERE tenant_id=tenant AND id=(p->>'invitation_id')::uuid FOR UPDATE;
  IF NOT FOUND OR i.revision<>(p->>'expected_revision')::integer OR i.state<>'pending'
  THEN RAISE EXCEPTION 'Invitation changed' USING ERRCODE='40001';END IF;
  UPDATE app.customer_invitations SET state='revoked',revision=revision+1,ciphertext=NULL WHERE id=i.id RETURNING * INTO i;
  receipt=app.customer_enrollment_invitation_view(i);
 END IF;
 INSERT INTO app.customer_enrollment_commands(tenant_id,actor_id,request_id,payload,receipt)
  VALUES(tenant,actor,req,CASE WHEN act='issue' THEN p-ARRAY['invitation_id','token_digest','ciphertext','tenant_version','membership_version'] ELSE p-ARRAY['tenant_version','membership_version'] END,receipt);
 RETURN receipt;
END $$;
"""
