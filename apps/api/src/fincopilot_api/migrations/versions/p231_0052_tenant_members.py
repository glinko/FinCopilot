"""Bounded tenant member management without financial or identity grants."""

from alembic import op

revision = "p231_0052"
down_revision = "p222_0051"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(CONTEXT)
    op.execute(READERS)
    op.execute(WRITER)
    op.execute("ALTER TABLE app.tenant_member_changes ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE app.tenant_member_changes FORCE ROW LEVEL SECURITY")
    op.execute("REVOKE ALL ON app.tenant_member_changes FROM PUBLIC,fincopilot_app")
    op.execute(
        "CREATE POLICY migration_maintenance ON app.tenant_member_changes "
        "TO fincopilot_migrator USING(true) WITH CHECK(true)"
    )
    for name in ("tenant_members_context", "tenant_members_item"):
        argument = "jsonb" if name.endswith("context") else "app.tenant_memberships"
        op.execute(f"REVOKE ALL ON FUNCTION app.{name}({argument}) FROM PUBLIC,fincopilot_app")
    for name in (
        "tenant_members_write_lock",
        "tenant_members_read",
        "tenant_members_audit",
        "tenant_members_change",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{name}(jsonb) FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{name}(jsonb) TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError(
        "Preserve member identity and audit: use forward repair or protected restore"
    )


SCHEMA = r"""
CREATE TABLE app.tenant_member_changes(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 tenant_id uuid NOT NULL REFERENCES app.tenants(id),
 actor_id uuid NOT NULL REFERENCES app.users(id),
 user_id uuid NOT NULL REFERENCES app.users(id),
 idempotency_key uuid NOT NULL,
 payload_digest text NOT NULL CHECK(payload_digest~'^[a-f0-9]{64}$'),
 previous_role text NOT NULL CHECK(previous_role IN('tenant_user','tenant_admin')),
 role text NOT NULL CHECK(role IN('tenant_user','tenant_admin')),
 previous_active boolean NOT NULL,active boolean NOT NULL,
 previous_version integer NOT NULL CHECK(previous_version>0),
 version integer NOT NULL CHECK(version>=previous_version),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(tenant_id,actor_id,idempotency_key),
 FOREIGN KEY(tenant_id,user_id) REFERENCES app.tenant_memberships(tenant_id,user_id)
);
CREATE INDEX tenant_member_changes_page ON app.tenant_member_changes(tenant_id,recorded_at,id);
"""


CONTEXT = r"""
CREATE FUNCTION app.tenant_members_context(p jsonb) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE actual record;
BEGIN
 IF session_user<>'fincopilot_app' OR app.tenant_actor_id() IS NULL OR app.current_tenant_id() IS NULL
  OR NOT EXISTS(SELECT 1 FROM infra.environment_guard WHERE singleton AND data_mode='synthetic')
 THEN RAISE EXCEPTION 'Tenant member access denied' USING ERRCODE='42501';END IF;
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR length(p::text)>4096
  OR jsonb_typeof(p->'tenant_version') IS DISTINCT FROM 'number'
  OR jsonb_typeof(p->'membership_version') IS DISTINCT FROM 'number'
  OR p->>'tenant_version'!~'^[1-9][0-9]{0,9}$'
  OR p->>'membership_version'!~'^[1-9][0-9]{0,9}$'
 THEN RAISE EXCEPTION 'Invalid member context' USING ERRCODE='23514';END IF;
 IF (p->>'tenant_version')::bigint>2147483647 OR (p->>'membership_version')::bigint>2147483647
 THEN RAISE EXCEPTION 'Invalid member context' USING ERRCODE='23514';END IF;
 SELECT * INTO actual FROM app.verify_tenant(app.current_tenant_id());
 IF actual.role IS DISTINCT FROM 'tenant_admin'
 THEN RAISE EXCEPTION 'Tenant member access denied' USING ERRCODE='42501';END IF;
 IF actual.tenant_version IS DISTINCT FROM (p->>'tenant_version')::integer
  OR actual.membership_version IS DISTINCT FROM (p->>'membership_version')::integer
 THEN RAISE EXCEPTION 'Tenant member context changed' USING ERRCODE='40001';END IF;
END $$;

CREATE FUNCTION app.tenant_members_item(m app.tenant_memberships) RETURNS jsonb
 LANGUAGE sql IMMUTABLE SECURITY INVOKER SET search_path=pg_catalog AS $$
 SELECT jsonb_build_object('tenant_id',(m).tenant_id,'user_id',(m).user_id,'role',(m).role,
  'active',(m).status='active','version',(m).version)
$$;

CREATE FUNCTION app.tenant_members_write_lock(p jsonb) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE tenant uuid;locked_tenant app.tenants;actor app.tenant_memberships;
BEGIN
 -- Call before browser revalidation obtains FOR SHARE. The browser already
 -- holds its opaque-session lock and validates selected tenant/generation/CSRF.
 -- No UPDATE privilege on the tenant table is granted to the application role.
 IF session_user<>'fincopilot_app' OR app.tenant_actor_id() IS NULL
  OR NOT EXISTS(SELECT 1 FROM infra.environment_guard WHERE singleton AND data_mode='synthetic')
 THEN RAISE EXCEPTION 'Tenant member access denied' USING ERRCODE='42501';END IF;
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR length(p::text)>4096
  OR p-'tenant_id'-'tenant_version'-'membership_version'<>'{}'::jsonb
  OR jsonb_typeof(p->'tenant_id') IS DISTINCT FROM 'string'
  OR jsonb_typeof(p->'tenant_version') IS DISTINCT FROM 'number'
  OR jsonb_typeof(p->'membership_version') IS DISTINCT FROM 'number'
  OR p->>'tenant_version'!~'^[1-9][0-9]{0,9}$'
  OR p->>'membership_version'!~'^[1-9][0-9]{0,9}$'
 THEN RAISE EXCEPTION 'Invalid member context' USING ERRCODE='23514';END IF;
 IF (p->>'tenant_version')::bigint>2147483647 OR (p->>'membership_version')::bigint>2147483647
 THEN RAISE EXCEPTION 'Invalid member context' USING ERRCODE='23514';END IF;
 tenant=(p->>'tenant_id')::uuid;
 -- Authorization before waiting avoids a foreign/non-admin caller locking a
 -- tenant it cannot manage. Repeat after acquiring the serialization lock.
 IF NOT EXISTS(SELECT 1 FROM app.tenants t JOIN app.tenant_memberships m ON m.tenant_id=t.id
  WHERE t.id=tenant AND t.status='active' AND m.user_id=app.tenant_actor_id()
   AND m.status='active' AND m.role='tenant_admin')
 THEN RAISE EXCEPTION 'Tenant member access denied' USING ERRCODE='42501';END IF;
 SELECT * INTO locked_tenant FROM app.tenants WHERE id=tenant AND status='active' FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Tenant member access denied' USING ERRCODE='42501';END IF;
 SELECT * INTO actor FROM app.tenant_memberships WHERE tenant_id=tenant AND user_id=app.tenant_actor_id()
  AND status='active' AND role='tenant_admin' FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Tenant member access denied' USING ERRCODE='42501';END IF;
 IF locked_tenant.version IS DISTINCT FROM (p->>'tenant_version')::integer
  OR actor.version IS DISTINCT FROM (p->>'membership_version')::integer
 THEN RAISE EXCEPTION 'Tenant member context changed' USING ERRCODE='40001';END IF;
END $$;
"""


READERS = r"""
CREATE FUNCTION app.tenant_members_read(p jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE member_row app.tenant_memberships;items jsonb;page_size integer;page_offset integer;more boolean;
BEGIN
 PERFORM app.tenant_members_context(p);
 IF p ? 'user_id' THEN
  IF p-'tenant_version'-'membership_version'-'user_id'<>'{}'::jsonb
   OR jsonb_typeof(p->'user_id') IS DISTINCT FROM 'string'
  THEN RAISE EXCEPTION 'Invalid member query' USING ERRCODE='23514';END IF;
  SELECT * INTO member_row FROM app.tenant_memberships WHERE tenant_id=app.current_tenant_id() AND user_id=(p->>'user_id')::uuid;
  IF NOT FOUND THEN RAISE EXCEPTION 'Tenant member access denied' USING ERRCODE='42501';END IF;
  RETURN app.tenant_members_item(member_row);
 END IF;
 IF p-'tenant_version'-'membership_version'-'limit'-'offset'<>'{}'::jsonb
  OR jsonb_typeof(p->'limit') IS DISTINCT FROM 'number' OR jsonb_typeof(p->'offset') IS DISTINCT FROM 'number'
  OR p->>'limit'!~'^[0-9]{1,2}$' OR p->>'offset'!~'^[0-9]{1,5}$'
 THEN RAISE EXCEPTION 'Invalid member page' USING ERRCODE='23514';END IF;
 page_size=(p->>'limit')::integer;page_offset=(p->>'offset')::integer;
 IF page_size NOT BETWEEN 1 AND 25 OR page_offset NOT BETWEEN 0 AND 10000
 THEN RAISE EXCEPTION 'Invalid member page' USING ERRCODE='23514';END IF;
 SELECT coalesce(jsonb_agg(item ORDER BY user_id) FILTER(WHERE n<=page_size),'[]'::jsonb),coalesce(bool_or(n>page_size),false)
  INTO items,more FROM(
   SELECT app.tenant_members_item(page_member.member) item,(page_member.member).user_id,row_number() OVER(ORDER BY (page_member.member).user_id) n
    FROM(SELECT tm AS member FROM app.tenant_memberships tm WHERE tm.tenant_id=app.current_tenant_id()
     ORDER BY tm.user_id LIMIT page_size+1 OFFSET page_offset) page_member
  ) page_rows;
 RETURN jsonb_build_object('tenant_id',app.current_tenant_id(),'items',items,'limit',page_size,'offset',page_offset,'has_more',more);
END $$;

CREATE FUNCTION app.tenant_members_audit(p jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE items jsonb;page_size integer;page_offset integer;more boolean;
BEGIN
 PERFORM app.tenant_members_context(p);
 IF p-'tenant_version'-'membership_version'-'limit'-'offset'<>'{}'::jsonb
  OR jsonb_typeof(p->'limit') IS DISTINCT FROM 'number' OR jsonb_typeof(p->'offset') IS DISTINCT FROM 'number'
  OR p->>'limit'!~'^[0-9]{1,2}$' OR p->>'offset'!~'^[0-9]{1,5}$'
 THEN RAISE EXCEPTION 'Invalid member audit page' USING ERRCODE='23514';END IF;
 page_size=(p->>'limit')::integer;page_offset=(p->>'offset')::integer;
 IF page_size NOT BETWEEN 1 AND 25 OR page_offset NOT BETWEEN 0 AND 10000
 THEN RAISE EXCEPTION 'Invalid member audit page' USING ERRCODE='23514';END IF;
 SELECT coalesce(jsonb_agg(item ORDER BY recorded_at DESC,id DESC) FILTER(WHERE n<=page_size),'[]'::jsonb),coalesce(bool_or(n>page_size),false)
  INTO items,more FROM(
   SELECT jsonb_build_object('id',c.id,'actor_id',c.actor_id,'user_id',c.user_id,
    'previous_role',c.previous_role,'role',c.role,'previous_active',c.previous_active,'active',c.active,
    'previous_version',c.previous_version,'version',c.version,'recorded_at',c.recorded_at) item,
    c.recorded_at,c.id,row_number() OVER(ORDER BY c.recorded_at DESC,c.id DESC) n
   FROM(SELECT * FROM app.tenant_member_changes WHERE tenant_id=app.current_tenant_id()
    ORDER BY recorded_at DESC,id DESC LIMIT page_size+1 OFFSET page_offset) c
  ) page_rows;
 RETURN jsonb_build_object('tenant_id',app.current_tenant_id(),'items',items,'limit',page_size,'offset',page_offset,'has_more',more);
END $$;
"""


WRITER = r"""
CREATE FUNCTION app.tenant_members_change(p jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE m app.tenant_memberships;previous_member app.tenant_memberships;r app.tenant_member_changes;request uuid;target uuid;payload text;enabled boolean;
BEGIN
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR length(p::text)>4096
  OR p-'tenant_version'-'membership_version'-'user_id'-'expected_version'-'role'-'active'-'idempotency_key'<>'{}'::jsonb
  OR jsonb_typeof(p->'user_id') IS DISTINCT FROM 'string'
  OR jsonb_typeof(p->'idempotency_key') IS DISTINCT FROM 'string'
  OR jsonb_typeof(p->'expected_version') IS DISTINCT FROM 'number'
  OR p->>'expected_version'!~'^[1-9][0-9]{0,9}$'
  OR jsonb_typeof(p->'active') IS DISTINCT FROM 'boolean'
  OR jsonb_typeof(p->'role') IS DISTINCT FROM 'string'
  OR p->>'role' NOT IN('tenant_user','tenant_admin')
 THEN RAISE EXCEPTION 'Invalid member change' USING ERRCODE='23514';END IF;
 IF (p->>'expected_version')::bigint>2147483647
 THEN RAISE EXCEPTION 'Invalid member change' USING ERRCODE='23514';END IF;
 -- The API pre-acquires this before its normal tenant context; direct callers
 -- use the same lock order. Do not add reconciliation advisory locks here:
 -- existing staff functions take those before obtaining their tenant read lock.
 PERFORM app.tenant_members_write_lock(jsonb_build_object('tenant_id',app.current_tenant_id(),
  'tenant_version',p->'tenant_version','membership_version',p->'membership_version'));
 PERFORM app.tenant_members_context(p);
 target=(p->>'user_id')::uuid;request=(p->>'idempotency_key')::uuid;enabled=(p->>'active')::boolean;
 SELECT * INTO m FROM app.tenant_memberships WHERE tenant_id=app.current_tenant_id() AND user_id=target FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Tenant member access denied' USING ERRCODE='42501';END IF;
 -- Context versions are checked above but are not part of semantic request
 -- identity: a refreshed browser may retry the exact same target decision.
 payload=encode(sha256(convert_to((p-'tenant_version'-'membership_version')::text,'UTF8')),'hex');
 SELECT * INTO r FROM app.tenant_member_changes WHERE tenant_id=m.tenant_id
  AND actor_id=app.tenant_actor_id() AND idempotency_key=request;
 IF FOUND THEN
  IF r.payload_digest<>payload OR r.user_id<>target OR r.version<>m.version
  THEN RAISE EXCEPTION 'Member decision changed' USING ERRCODE='40001';END IF;
  RETURN app.tenant_members_item(m);
 END IF;
 IF m.version IS DISTINCT FROM (p->>'expected_version')::integer
 THEN RAISE EXCEPTION 'Member revision changed' USING ERRCODE='40001';END IF;
 IF m.role='tenant_admin' AND m.status='active' AND(p->>'role'<>'tenant_admin' OR NOT enabled)
  AND NOT EXISTS(SELECT 1 FROM app.tenant_memberships other WHERE other.tenant_id=m.tenant_id
   AND other.user_id<>m.user_id AND other.role='tenant_admin' AND other.status='active')
 THEN RAISE EXCEPTION 'Last active administrator required' USING ERRCODE='23514';END IF;
 previous_member=m;
 IF m.role IS DISTINCT FROM p->>'role' OR(m.status='active') IS DISTINCT FROM enabled THEN
  UPDATE app.tenant_memberships SET role=p->>'role',status=CASE WHEN enabled THEN 'active' ELSE 'revoked' END
   WHERE tenant_id=m.tenant_id AND user_id=m.user_id RETURNING * INTO m;
 END IF;
 INSERT INTO app.tenant_member_changes(tenant_id,actor_id,user_id,idempotency_key,payload_digest,
  previous_role,role,previous_active,active,previous_version,version)
 VALUES(m.tenant_id,app.tenant_actor_id(),m.user_id,request,payload,previous_member.role,m.role,
  previous_member.status='active',m.status='active',previous_member.version,m.version);
 RETURN app.tenant_members_item(m);
END $$;
"""
