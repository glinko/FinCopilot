"""Bounded incident evidence, no financial projection or command execution.

The disposable instance retains enum-only history until destruction.
Personal due times are private, invalidated by grant and source changes.
"""

from alembic import op

revision = "p236_0064"
down_revision = "p235_0063"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    for name in ("incident_history", "incident_due"):
        op.execute(f"ALTER TABLE app.{name} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{name} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{name} FROM PUBLIC, fincopilot_app")
        op.execute(
            f"CREATE POLICY incident_maintenance ON app.{name} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
    op.execute(HELPERS)
    op.execute(QUEUE)
    for signature in (
        "incident_responders(uuid,text)",
        "incident_invalidate()",
        "incident_queue(jsonb)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC, fincopilot_app")
    op.execute("GRANT EXECUTE ON FUNCTION app.incident_queue(jsonb) TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Preserve incident evidence via forward repair or protected recovery")


SCHEMA = r"""
CREATE TABLE app.incident_history(
 instance_id text NOT NULL, issue text NOT NULL, revision integer NOT NULL CHECK(revision>0),
 actor_grant uuid NOT NULL, actor_revision integer NOT NULL, actor_id uuid NOT NULL,
 at timestamptz NOT NULL DEFAULT clock_timestamp(),
 action text NOT NULL CHECK(action IN ('acknowledge','start','assign','unassign','note','resolve','reopen')),
 state text NOT NULL CHECK(state IN ('open','acknowledged','in_progress','resolved')),
 note text CHECK(note IN ('investigating','waiting','reviewed')),
 assignee_id uuid, source_epoch text NOT NULL,
 source text NOT NULL CHECK(source IN ('healthy','failing')),
 PRIMARY KEY(instance_id,issue,revision)
);
CREATE TABLE app.incident_due(
 instance_id text NOT NULL, issue text NOT NULL, actor uuid NOT NULL,
 handle uuid NOT NULL, due_at timestamptz NOT NULL, source_epoch text NOT NULL,
 nonce uuid NOT NULL DEFAULT gen_random_uuid(),
 PRIMARY KEY(instance_id,issue,actor)
);
CREATE INDEX incident_due_actor ON app.incident_due(actor);
"""

HELPERS = r"""
CREATE FUNCTION app.incident_invalidate() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF TG_TABLE_NAME='tenants' THEN
  DELETE FROM app.incident_due WHERE issue=NEW.id::text;
 ELSE
  DELETE FROM app.incident_due WHERE actor=OLD.user_id AND instance_id=OLD.instance_id
    AND CASE WHEN TG_TABLE_NAME='platform_management_grants' THEN issue<>'restore_review'
      ELSE issue=COALESCE(OLD.tenant_id::text,'restore_review') END;
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER incident_scope_changed AFTER UPDATE ON app.operations_grants
 FOR EACH ROW WHEN(OLD.capability IN ('finding_read','finding_write','incident_read','incident_write'))
 EXECUTE FUNCTION app.incident_invalidate();
CREATE TRIGGER incident_registry_changed AFTER UPDATE ON app.platform_management_grants
 FOR EACH ROW WHEN(OLD.capability='registry_read' AND OLD.scope_kind='platform')
 EXECUTE FUNCTION app.incident_invalidate();
CREATE TRIGGER incident_target_changed AFTER UPDATE ON app.tenants FOR EACH ROW
 EXECUTE FUNCTION app.incident_invalidate();

-- The public handle changes upon any grant rotation. It is neither a subject
-- nor a grant ID. A responder needs both current grants and, for a tenant
-- finding, the independent registry permission on the same verified identity.
CREATE FUNCTION app.incident_responders(target uuid,inst text)
 RETURNS TABLE(handle uuid,uid uuid,gid uuid,rev integer)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE rec record; reg app.platform_management_grants; stamp text;
BEGIN
 FOR rec IN
  SELECT w.user_id, w.id, w.revision, r.id AS rid,r.revision AS rrev,w.oidc_issuer,w.oidc_subject
  FROM app.operations_grants w JOIN app.operations_grants r ON w.user_id=r.user_id
  JOIN app.users u ON u.id=w.user_id AND u.oidc_subject=w.oidc_subject AND u.oidc_issuer=w.oidc_issuer
  WHERE w.environment='development' AND r.environment='development'
   AND w.instance_id=inst AND r.instance_id=inst AND w.status='active' AND r.status='active'
   AND w.tenant_id IS NOT DISTINCT FROM target AND r.tenant_id IS NOT DISTINCT FROM target
   AND w.capability=CASE WHEN target IS NULL THEN 'incident_write' ELSE 'finding_write' END
   AND r.capability=CASE WHEN target IS NULL THEN 'incident_read' ELSE 'finding_read' END
   AND r.oidc_issuer=u.oidc_issuer AND r.oidc_subject=u.oidc_subject
   AND u.oidc_issuer='http://localhost:18080/realms/fincopilot-dev'
  ORDER BY w.id LIMIT 101 FOR SHARE OF w,r,u
 LOOP
  stamp=concat_ws('/',rec.id,rec.revision,rec.rid,rec.rrev);
  IF target IS NOT NULL THEN
   SELECT * INTO reg FROM app.platform_management_grants g WHERE g.user_id=rec.user_id
    AND g.environment='development' AND g.instance_id=inst AND g.status='active'
    AND g.oidc_issuer=rec.oidc_issuer AND g.oidc_subject=rec.oidc_subject
    AND g.capability='registry_read' AND g.scope_kind='platform' FOR SHARE;
   IF NOT FOUND THEN CONTINUE; END IF;
   stamp=concat_ws('/',stamp,reg.id,reg.revision);
  END IF;
  handle=substr(encode(sha256(convert_to(stamp,'UTF8')),'hex'),1,32)::uuid;
  uid=rec.user_id;gid=rec.id;rev=rec.revision;
  RETURN NEXT;
 END LOOP;
END $$;
"""

QUEUE = r"""
CREATE FUNCTION app.incident_queue(p jsonb) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp SET timezone='UTC' AS $$
DECLARE
 v_actor uuid=app.tenant_actor_id(); target uuid; env infra.environment_guard; inst text;
 k text; code text; act text=p->>'action'; cap text; proof jsonb; extra text;
 t app.tenants; src text; epoch text; severity text; reader jsonb; previous app.incident_history;
 responders jsonb='[]'; rec record; me uuid; writer uuid; writer_revision integer;
 current_revision integer; work text; assigned uuid; missing boolean=false;
 moment timestamptz; alarm app.incident_due; deadline timestamptz; history jsonb; tag text;
BEGIN
 IF session_user<>'fincopilot_app' OR v_actor IS NULL
 THEN RAISE EXCEPTION 'Incident access denied' USING ERRCODE='42501';END IF;
 env=app.operations_environment();inst=env.instance_id;
 IF jsonb_typeof(p) IS DISTINCT FROM 'object' OR length(p::text)>2048 OR NOT(p ? 'tenant_id')
  OR jsonb_typeof(p->'tenant_id') NOT IN ('string','null')
 THEN RAISE EXCEPTION 'Invalid incident' USING ERRCODE='23514';END IF;
 target=(p->>'tenant_id')::uuid;
 k=COALESCE(target::text,'restore_review');
 code=CASE WHEN target IS NULL THEN 'restore_review' ELSE 'tenant_availability' END;
 cap=CASE WHEN target IS NULL THEN 'incident_read' ELSE 'finding_read' END;
 proof=jsonb_build_object('scope_kind',CASE WHEN target IS NULL THEN 'platform' ELSE 'tenant' END,
   'capability',cap,'tenant_id',target);
 reader=app.operations_context(proof);
 IF target IS NOT NULL THEN
   PERFORM app.platform_management_context(jsonb_build_object('capability','registry_read','scope_kind','platform','tenant_id',NULL));
 END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('incident/'||inst||'/'||k,0));
 IF target IS NOT NULL THEN
  SELECT * INTO t FROM app.tenants WHERE id=target FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Missing target' USING ERRCODE='42501';END IF;
  src=CASE WHEN t.status='active' THEN 'healthy' ELSE 'failing' END;
  severity=CASE WHEN app.platform_tenant_state(t) IN ('suspended','archived') THEN 'critical' ELSE 'warning' END;
  epoch=t.version::text;
 ELSE
  -- Restore quarantine remains unresolved until the owner independently
  -- reviews the protected grants. Expose neither a roster nor a count.
  SELECT encode(sha256(convert_to(string_agg(id::text||'/'||revision::text,',' ORDER BY id),'UTF8')),'hex')
   INTO epoch FROM (SELECT g.id,g.revision FROM app.platform_management_grants g
     WHERE g.status='quarantined' AND g.environment='development' AND g.instance_id=inst
     ORDER BY g.id LIMIT 101 FOR SHARE) q;
  src=CASE WHEN epoch IS NULL THEN 'healthy' ELSE 'failing' END;
  severity='critical';epoch=COALESCE(epoch,'clear');
 END IF;
 FOR rec IN SELECT * FROM app.incident_responders(target,inst) LOOP
  IF jsonb_array_length(responders)>=100 THEN RAISE EXCEPTION 'Roster unavailable' USING ERRCODE='54000';END IF;
  IF v_actor=rec.uid THEN me=rec.handle;writer=rec.gid;writer_revision=rec.rev; END IF;
  responders=responders||jsonb_build_array(jsonb_build_object('id',rec.handle,'me',v_actor=rec.uid));
 END LOOP;
 SELECT * INTO previous FROM app.incident_history h WHERE h.instance_id=inst AND h.issue=k
  ORDER BY h.revision DESC LIMIT 1;
 current_revision=COALESCE(previous.revision,0);
 moment=clock_timestamp();
 IF me IS NULL THEN responders='[]'; END IF;
 IF act IS NULL AND p-'tenant_id'<>'{}'::jsonb THEN RAISE EXCEPTION 'Invalid read' USING ERRCODE='23514';END IF;
 IF current_revision=0 AND src='healthy' THEN
  IF act IS NOT NULL THEN RAISE EXCEPTION 'No finding' USING ERRCODE='40001';END IF;
  RETURN jsonb_build_object('server_now',moment,'items','[]'::jsonb,'can_write',me IS NOT NULL,'responders',responders);
 END IF;
 assigned=previous.assignee_id;work=COALESCE(previous.state,'open');
 IF assigned IS NOT NULL AND NOT(responders @> jsonb_build_array(jsonb_build_object('id',assigned))) THEN
  -- A reader cannot enumerate a roster, but the shared assignment must still
  -- distinguish a genuinely unavailable responder from an eligible one.
  IF me IS NOT NULL OR NOT EXISTS(SELECT FROM app.incident_responders(target,inst) e WHERE e.handle=assigned)
  THEN missing=true;assigned=NULL; IF work='in_progress' THEN work='acknowledged';END IF; END IF;
 END IF;
 IF src='failing' AND previous.source_epoch IS DISTINCT FROM epoch THEN work='open'; END IF;
 SELECT * INTO alarm FROM app.incident_due d WHERE d.instance_id=inst AND d.issue=k
   AND d.actor=v_actor AND d.handle=me AND d.source_epoch=epoch AND d.due_at>moment AND work<>'resolved';
 tag=encode(sha256(convert_to(concat_ws('|',inst,k,reader::text,me,current_revision,epoch,assigned,alarm.nonce),'UTF8')),'hex');
 IF act IS NOT NULL THEN
  IF me IS NULL THEN RAISE EXCEPTION 'Responder required' USING ERRCODE='42501';END IF;
  PERFORM app.operations_context(proof||jsonb_build_object('capability',
    CASE WHEN target IS NULL THEN 'incident_write' ELSE 'finding_write' END));
  extra=CASE act WHEN 'note' THEN 'note' WHEN 'assign' THEN 'assignee_id' WHEN 'remind' THEN 'due_at' END;
  IF p->>'code' IS DISTINCT FROM code OR act NOT IN ('assign','unassign','acknowledge','note','start','resolve','reopen','remind','cancel')
   OR (p-ARRAY['tenant_id','code','expected_revision','proof','action']) IS DISTINCT FROM
     (CASE WHEN extra IS NULL THEN '{}'::jsonb ELSE jsonb_build_object(extra,p->extra) END)
   OR (extra IS NOT NULL AND jsonb_typeof(p->extra) IS DISTINCT FROM 'string')
   OR (act='note' AND p->>'note' NOT IN ('investigating','waiting','reviewed'))
   OR (act='remind' AND p->>'due_at'!~'^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}([.][0-9]{1,6})?(Z|[+-][0-9]{2}:[0-9]{2})$')
  THEN RAISE EXCEPTION 'Invalid incident change' USING ERRCODE='23514';END IF;
  IF p->>'proof' IS DISTINCT FROM tag OR p->'expected_revision' IS DISTINCT FROM to_jsonb(current_revision)
   OR (work='resolved' AND act<>'reopen')
   OR (act='acknowledge' AND work<>'open')
   OR (act='start' AND (work NOT IN ('acknowledged','open') OR assigned IS DISTINCT FROM me))
   OR (act='resolve' AND src<>'healthy')
   OR (act='reopen' AND (previous.state IS DISTINCT FROM 'resolved' OR src<>'failing'))
   OR (act='cancel' AND alarm.nonce IS NULL)
   OR (act='unassign' AND previous.assignee_id IS NULL)
  THEN RAISE EXCEPTION 'Incident changed' USING ERRCODE='40001';END IF;
  IF act='remind' THEN
   deadline=(p->>'due_at')::timestamptz;
   IF deadline<=moment OR deadline>moment+interval '365 days' THEN RAISE EXCEPTION 'Invalid reminder' USING ERRCODE='23514';END IF;
   INSERT INTO app.incident_due(instance_id,issue,actor,handle,due_at,source_epoch)
    VALUES(inst,k,v_actor,me,deadline,epoch)
    ON CONFLICT ON CONSTRAINT incident_due_pkey DO UPDATE SET handle=EXCLUDED.handle,due_at=EXCLUDED.due_at,
      source_epoch=EXCLUDED.source_epoch,nonce=EXCLUDED.nonce;
  ELSIF act='cancel' THEN
   DELETE FROM app.incident_due d WHERE d.nonce=alarm.nonce AND d.actor=v_actor AND d.instance_id=inst AND d.issue=k;
  ELSE
   IF act='assign' THEN
    assigned=(p->>'assignee_id')::uuid;
    IF NOT(responders @> jsonb_build_array(jsonb_build_object('id',assigned)))
    THEN RAISE EXCEPTION 'Ineligible responder' USING ERRCODE='42501';END IF;
   ELSIF act='unassign' THEN assigned=NULL;
   END IF;
   work=CASE WHEN act='acknowledge' THEN 'acknowledged' WHEN act='start' THEN 'in_progress'
      WHEN act='resolve' THEN 'resolved' WHEN act='reopen' THEN 'open'
      WHEN act IN ('assign','unassign') AND work='in_progress' THEN 'acknowledged' ELSE work END;
   INSERT INTO app.incident_history(instance_id,issue,revision,actor_grant,actor_revision,actor_id,at,action,state,note,
      assignee_id,source_epoch,source)
    VALUES(inst,k,current_revision+1,writer,writer_revision,me,moment,act,work,p->>'note',assigned,epoch,src);
   IF act='resolve' THEN DELETE FROM app.incident_due d WHERE d.instance_id=inst AND d.issue=k; END IF;
  END IF;
  RETURN app.incident_queue(jsonb_build_object('tenant_id',target));
 END IF;
 SELECT COALESCE(jsonb_agg(jsonb_build_object('actor_id',h.actor_id,'at',h.at,'revision',h.revision,'action',h.action,
   'assignee_id',h.assignee_id,'note',h.note) ORDER BY h.revision DESC),'[]'::jsonb) INTO history
 FROM (SELECT * FROM app.incident_history i WHERE i.instance_id=inst AND i.issue=k ORDER BY i.revision DESC LIMIT 20) h;
 RETURN jsonb_build_object('server_now',moment,'responders',responders,'can_write',me IS NOT NULL,
  'items',jsonb_build_array(jsonb_build_object('code',code,'state',work,'severity',severity,'source',src,
  'revision',current_revision,'proof',tag,'assignee_id',assigned,'reassign',missing,'due_at',alarm.due_at,'history',history)));
EXCEPTION WHEN invalid_text_representation OR invalid_datetime_format OR datetime_field_overflow
 THEN RAISE EXCEPTION 'Invalid incident input' USING ERRCODE='23514';
END $$;
"""
