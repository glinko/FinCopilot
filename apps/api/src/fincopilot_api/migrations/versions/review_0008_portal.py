"""Independent project collaboration; no financial permission grants."""
from alembic import op

revision = "review_0008"
down_revision = "p0cr_0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE app.projects (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL REFERENCES app.tenants(id),
      name text NOT NULL CHECK(length(name) BETWEEN 1 AND 120),
      status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','closed')),
      created_at timestamptz NOT NULL DEFAULT now(), UNIQUE(tenant_id,id)
    );
    CREATE TABLE app.project_memberships (
      tenant_id uuid NOT NULL, project_id uuid NOT NULL, user_id uuid NOT NULL REFERENCES app.users(id),
      role text NOT NULL CHECK(role IN ('administrator','developer','owner','reviewer','viewer')),
      status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','revoked')),
      version integer NOT NULL DEFAULT 1 CHECK(version>0),
      PRIMARY KEY(project_id,user_id),
      FOREIGN KEY(tenant_id,project_id) REFERENCES app.projects(tenant_id,id)
    );
    CREATE TABLE app.feedback_notes (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL, project_id uuid NOT NULL,
      author_id uuid NOT NULL REFERENCES app.users(id), target text NOT NULL CHECK(length(target) BETWEEN 1 AND 100),
      kind text NOT NULL CHECK(kind IN ('general_note','customer_feedback','feature_request','question',
        'bug_report','design_suggestion','implementation_note','decision_proposal')),
      title text NOT NULL CHECK(length(title) BETWEEN 1 AND 160),
      body text NOT NULL CHECK(length(body) BETWEEN 1 AND 20000),
      visibility text NOT NULL DEFAULT 'customer' CHECK(visibility IN ('customer','internal')),
      status text NOT NULL DEFAULT 'new' CHECK(status IN ('new','under_review','accepted_for_planning','rejected','resolved','archived')),
      redacted boolean NOT NULL DEFAULT false,
      parent_id uuid, version integer NOT NULL DEFAULT 1 CHECK(version>0),
      created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
      UNIQUE(tenant_id,project_id,id),
      FOREIGN KEY(tenant_id,project_id) REFERENCES app.projects(tenant_id,id),
      FOREIGN KEY(tenant_id,project_id,parent_id) REFERENCES app.feedback_notes(tenant_id,project_id,id)
    );
    CREATE INDEX feedback_target ON app.feedback_notes(project_id,target,created_at,id);
    CREATE TABLE app.portal_attachments (
      id uuid PRIMARY KEY, tenant_id uuid NOT NULL, project_id uuid NOT NULL, note_id uuid NOT NULL,
      author_id uuid NOT NULL REFERENCES app.users(id), name text NOT NULL CHECK(length(name) BETWEEN 1 AND 160),
      media_type text NOT NULL CHECK(media_type IN ('image/png','image/jpeg','image/webp','application/pdf','text/plain')),
      size integer NOT NULL CHECK(size>0 AND size<=20000000),
      sha256 text NOT NULL CHECK(sha256 ~ '^[0-9a-f]{64}$'),
      state text NOT NULL DEFAULT 'quarantined' CHECK(state IN ('quarantined','clean','rejected','deleted')),
      scanner_version text, version integer NOT NULL DEFAULT 1,
      created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
      FOREIGN KEY(tenant_id,project_id,note_id) REFERENCES app.feedback_notes(tenant_id,project_id,id)
    );
    CREATE INDEX portal_attachment_quota ON app.portal_attachments(project_id,author_id,state);
    CREATE TABLE app.portal_events (
      id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
      tenant_id uuid NOT NULL, project_id uuid NOT NULL, note_id uuid,
      actor_id uuid, entity_id uuid NOT NULL, entity_type text NOT NULL,
      action text NOT NULL, before_value jsonb, after_value jsonb,
      created_at timestamptz NOT NULL DEFAULT now(),
      FOREIGN KEY(tenant_id,project_id,note_id) REFERENCES app.feedback_notes(tenant_id,project_id,id)
    );
    CREATE FUNCTION app.portal_project_id() RETURNS uuid LANGUAGE sql STABLE
      SECURITY INVOKER SET search_path=pg_catalog AS $$
      SELECT CASE WHEN current_setting('fincopilot.project_id',true) ~*
       '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
       THEN current_setting('fincopilot.project_id',true)::uuid END $$;
    CREATE FUNCTION app.portal_role(p_project uuid) RETURNS text LANGUAGE sql STABLE
      SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
      SELECT m.role FROM app.project_memberships m JOIN app.projects p ON p.id=m.project_id
       JOIN app.tenants t ON t.id=p.tenant_id WHERE m.project_id=p_project
        AND m.user_id=app.tenant_actor_id() AND m.status='active' AND p.status='active' AND t.status='active' $$;
    CREATE FUNCTION app.portal_verify(p_project uuid) RETURNS TABLE(tenant_id uuid,role text)
      LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
      SELECT p.tenant_id,m.role FROM app.project_memberships m JOIN app.projects p ON p.id=m.project_id
       JOIN app.tenants t ON t.id=p.tenant_id WHERE m.project_id=p_project AND m.user_id=app.tenant_actor_id()
       AND m.status='active' AND p.status='active' AND t.status='active' FOR SHARE OF p,m,t $$;
    """)
    op.execute("""
    CREATE FUNCTION app.portal_upload_allowed(p_project uuid,p_size integer,p_user_cap bigint,p_project_cap bigint)
      RETURNS boolean LANGUAGE sql VOLATILE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
      SELECT p_project=app.portal_project_id() AND app.portal_role(p_project) IN ('administrator','developer','owner','reviewer')
       AND p_size>0 AND p_size<=20000000
       AND (SELECT count(*) FROM app.portal_attachments WHERE project_id=p_project)<2000
       AND (SELECT count(*) FROM app.portal_attachments WHERE project_id=p_project AND author_id=app.tenant_actor_id())<200
       AND COALESCE((SELECT sum(size) FROM app.portal_attachments WHERE project_id=p_project),0)+p_size<=LEAST(p_project_cap,500000000)
       AND COALESCE((SELECT sum(size) FROM app.portal_attachments WHERE project_id=p_project AND author_id=app.tenant_actor_id()),0)+p_size<=LEAST(p_user_cap,100000000) $$;
    CREATE FUNCTION app.portal_attachment_insert_guard() RETURNS trigger LANGUAGE plpgsql
      SECURITY INVOKER SET search_path=pg_catalog AS $$
    BEGIN
      IF current_user='fincopilot_migrator' THEN RETURN NEW; END IF;
      PERFORM pg_advisory_xact_lock(hashtextextended(NEW.project_id::text,8193));
      IF app.portal_upload_allowed(NEW.project_id,NEW.size,100000000,500000000) IS DISTINCT FROM true THEN
        RAISE EXCEPTION 'Storage quota exceeded' USING ERRCODE='23514'; END IF;
      PERFORM id FROM app.feedback_notes WHERE id=NEW.note_id AND project_id=NEW.project_id AND NOT redacted FOR SHARE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Unavailable note' USING ERRCODE='42501'; END IF;
      NEW.created_at:=now(); NEW.updated_at:=now(); NEW.version:=1;
      RETURN NEW;
    END $$;
    CREATE TRIGGER portal_attachment_insert_guard BEFORE INSERT ON app.portal_attachments
      FOR EACH ROW EXECUTE FUNCTION app.portal_attachment_insert_guard();
    REVOKE ALL ON FUNCTION app.portal_upload_allowed(uuid,integer,bigint,bigint),app.portal_attachment_insert_guard() FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION app.portal_upload_allowed(uuid,integer,bigint,bigint) TO fincopilot_app;
    """)
    for table in ["projects", "project_memberships", "feedback_notes", "portal_attachments", "portal_events"]:
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY migration_maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)")
        op.execute(f"REVOKE ALL ON app.{table} FROM fincopilot_app")
        op.execute(f"GRANT SELECT ON app.{table} TO fincopilot_app")
    op.execute("""
    CREATE POLICY portal_project_read ON app.projects FOR SELECT TO fincopilot_app
      USING(app.portal_role(id) IS NOT NULL);
    CREATE POLICY portal_member_read ON app.project_memberships FOR SELECT TO fincopilot_app
      USING((user_id=app.tenant_actor_id() OR app.portal_role(project_id)='administrator') AND app.portal_role(project_id) IS NOT NULL);
    CREATE POLICY portal_note_read ON app.feedback_notes FOR SELECT TO fincopilot_app
      USING(project_id=app.portal_project_id() AND app.portal_role(project_id) IS NOT NULL AND
       (visibility='customer' OR app.portal_role(project_id) IN ('administrator','developer','owner')));
    CREATE POLICY portal_note_add ON app.feedback_notes FOR INSERT TO fincopilot_app
      WITH CHECK(project_id=app.portal_project_id() AND author_id=app.tenant_actor_id() AND
       app.portal_role(project_id) IN ('administrator','developer','owner','reviewer') AND
       (visibility='customer' OR app.portal_role(project_id) IN ('administrator','developer','owner')));
    CREATE POLICY portal_note_edit ON app.feedback_notes FOR UPDATE TO fincopilot_app
      USING(project_id=app.portal_project_id() AND (author_id=app.tenant_actor_id() AND
        app.portal_role(project_id) IN ('administrator','developer','owner','reviewer') OR
        app.portal_role(project_id) IN ('administrator','developer','owner')) AND (visibility='customer' OR app.portal_role(project_id) IN ('administrator','developer','owner')))
      WITH CHECK(project_id=app.portal_project_id() AND app.portal_role(project_id) IN ('administrator','developer','owner','reviewer') AND (visibility='customer' OR app.portal_role(project_id) IN ('administrator','developer','owner')));
    CREATE POLICY portal_attachment_read ON app.portal_attachments FOR SELECT TO fincopilot_app
      USING(project_id=app.portal_project_id() AND app.portal_role(project_id) IS NOT NULL AND
        EXISTS(SELECT 1 FROM app.feedback_notes n WHERE n.id=note_id AND (NOT n.redacted OR app.portal_role(project_id)='administrator')) AND
        (state='clean' OR author_id=app.tenant_actor_id() OR app.portal_role(project_id)='administrator'));
    CREATE POLICY portal_attachment_add ON app.portal_attachments FOR INSERT TO fincopilot_app
      WITH CHECK(project_id=app.portal_project_id() AND author_id=app.tenant_actor_id() AND
       state='quarantined' AND app.portal_role(project_id) IN ('administrator','developer','owner','reviewer')
       AND EXISTS(SELECT 1 FROM app.feedback_notes n WHERE n.id=note_id));
    CREATE POLICY portal_attachment_delete ON app.portal_attachments FOR UPDATE TO fincopilot_app
      USING(project_id=app.portal_project_id() AND EXISTS(SELECT 1 FROM app.feedback_notes n WHERE n.id=note_id) AND (author_id=app.tenant_actor_id() OR app.portal_role(project_id)='administrator'))
      WITH CHECK(project_id=app.portal_project_id() AND state='deleted' AND EXISTS(SELECT 1 FROM app.feedback_notes n WHERE n.id=note_id));
    CREATE POLICY portal_history_read ON app.portal_events FOR SELECT TO fincopilot_app
      USING(project_id=app.portal_project_id() AND (EXISTS(SELECT 1 FROM app.feedback_notes n WHERE n.id=note_id AND (NOT n.redacted OR app.portal_role(project_id)='administrator')) OR (note_id IS NULL AND app.portal_role(project_id)='administrator')) AND (entity_type<>'portal_attachments' OR EXISTS(SELECT 1 FROM app.portal_attachments a WHERE a.id=entity_id)));
    GRANT INSERT,UPDATE ON app.feedback_notes,app.portal_attachments TO fincopilot_app;

    CREATE FUNCTION app.portal_note_guard() RETURNS trigger LANGUAGE plpgsql
      SECURITY INVOKER SET search_path=pg_catalog AS $$
    DECLARE p app.feedback_notes; r text;
    BEGIN
      IF current_user='fincopilot_migrator' THEN RETURN NEW; END IF;
      r:=app.portal_role(NEW.project_id);
      IF TG_OP='INSERT' THEN
        IF NEW.status<>'new' OR NEW.version<>1 OR NEW.redacted THEN RAISE EXCEPTION 'Invalid note' USING ERRCODE='42501'; END IF;
        IF NEW.parent_id IS NOT NULL THEN
          SELECT * INTO p FROM app.feedback_notes WHERE id=NEW.parent_id;
          IF NOT FOUND OR p.redacted OR p.target<>NEW.target OR p.visibility<>NEW.visibility THEN
            RAISE EXCEPTION 'Invalid reply' USING ERRCODE='42501'; END IF;
        END IF;
        NEW.created_at:=now(); NEW.updated_at:=now();
      ELSE
        IF OLD.redacted THEN RAISE EXCEPTION 'Deleted note' USING ERRCODE='42501'; END IF;
        IF ROW(NEW.id,NEW.tenant_id,NEW.project_id,NEW.author_id,NEW.target,NEW.kind,NEW.visibility,NEW.parent_id,NEW.created_at,NEW.redacted)
          IS DISTINCT FROM ROW(OLD.id,OLD.tenant_id,OLD.project_id,OLD.author_id,OLD.target,OLD.kind,OLD.visibility,OLD.parent_id,OLD.created_at,OLD.redacted) THEN
          RAISE EXCEPTION 'Immutable note root' USING ERRCODE='23514'; END IF;
        IF ROW(NEW.title,NEW.body) IS DISTINCT FROM ROW(OLD.title,OLD.body) AND OLD.author_id<>app.tenant_actor_id() THEN
          RAISE EXCEPTION 'Only author edits text' USING ERRCODE='42501'; END IF;
        IF NEW.status<>OLD.status AND r NOT IN ('administrator','developer','owner') AND NEW.status<>'archived' THEN
          RAISE EXCEPTION 'Triage denied' USING ERRCODE='42501'; END IF;
        NEW.version:=OLD.version+1; NEW.updated_at:=now();
      END IF;
      RETURN NEW;
    END $$;
    CREATE TRIGGER portal_note_guard BEFORE INSERT OR UPDATE ON app.feedback_notes
      FOR EACH ROW EXECUTE FUNCTION app.portal_note_guard();
    CREATE FUNCTION app.portal_attachment_guard() RETURNS trigger LANGUAGE plpgsql
      SECURITY INVOKER SET search_path=pg_catalog AS $$
    BEGIN
      IF current_user='fincopilot_migrator' THEN RETURN NEW; END IF;
      IF ROW(NEW.id,NEW.tenant_id,NEW.project_id,NEW.note_id,NEW.author_id,NEW.name,NEW.media_type,NEW.size,NEW.sha256,NEW.created_at)
        IS DISTINCT FROM ROW(OLD.id,OLD.tenant_id,OLD.project_id,OLD.note_id,OLD.author_id,OLD.name,OLD.media_type,OLD.size,OLD.sha256,OLD.created_at)
        OR NEW.state<>'deleted' OR NEW.scanner_version IS DISTINCT FROM OLD.scanner_version THEN
        RAISE EXCEPTION 'Immutable attachment' USING ERRCODE='23514'; END IF;
      NEW.version:=OLD.version+1; NEW.updated_at:=now(); RETURN NEW;
    END $$;
    CREATE TRIGGER portal_attachment_guard BEFORE UPDATE ON app.portal_attachments
      FOR EACH ROW EXECUTE FUNCTION app.portal_attachment_guard();
    CREATE FUNCTION app.portal_audit() RETURNS trigger LANGUAGE plpgsql
      SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE n uuid;
    BEGIN
      n:=COALESCE((to_jsonb(NEW)->>'note_id')::uuid,NEW.id);
      INSERT INTO app.portal_events(tenant_id,project_id,note_id,actor_id,entity_id,entity_type,action,before_value,after_value)
       VALUES(NEW.tenant_id,NEW.project_id,n,app.tenant_actor_id(),NEW.id,TG_TABLE_NAME,TG_OP,
         CASE WHEN TG_OP='UPDATE' THEN to_jsonb(OLD) ELSE NULL END,to_jsonb(NEW)); RETURN NEW;
    END $$;
    CREATE TRIGGER portal_note_audit AFTER INSERT OR UPDATE ON app.feedback_notes
      FOR EACH ROW EXECUTE FUNCTION app.portal_audit();
    CREATE TRIGGER portal_attachment_audit AFTER INSERT OR UPDATE ON app.portal_attachments
      FOR EACH ROW EXECUTE FUNCTION app.portal_audit();
    """)
    op.execute("""
    CREATE FUNCTION app.portal_membership_change(p_project uuid,p_user uuid,p_role text,p_status text)
      RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE t uuid; previous jsonb;
    BEGIN
      IF p_project IS DISTINCT FROM app.portal_project_id() OR app.portal_role(p_project) IS DISTINCT FROM 'administrator' THEN
        RAISE EXCEPTION 'Denied' USING ERRCODE='42501'; END IF;
      SELECT tenant_id INTO t FROM app.projects WHERE id=p_project FOR UPDATE;
      SELECT to_jsonb(m) INTO previous FROM app.project_memberships m WHERE project_id=p_project AND user_id=p_user;
      IF previous->>'role'='administrator' AND (p_role<>'administrator' OR p_status<>'active') AND
        (SELECT count(*) FROM app.project_memberships WHERE project_id=p_project AND role='administrator' AND status='active')<=1 THEN
        RAISE EXCEPTION 'Last administrator' USING ERRCODE='23514'; END IF;
      INSERT INTO app.project_memberships(tenant_id,project_id,user_id,role,status) VALUES(t,p_project,p_user,p_role,p_status)
        ON CONFLICT(project_id,user_id) DO UPDATE SET role=EXCLUDED.role,status=EXCLUDED.status,version=app.project_memberships.version+1;
      INSERT INTO app.portal_events(tenant_id,project_id,actor_id,entity_id,entity_type,action,before_value,after_value)
        VALUES(t,p_project,app.tenant_actor_id(),p_user,'project_membership','CHANGE',previous,
          jsonb_build_object('role',p_role,'status',p_status));
    END $$;
    CREATE FUNCTION app.portal_redact(p_project uuid,p_note uuid,p_version integer) RETURNS boolean
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    BEGIN
      IF p_project IS DISTINCT FROM app.portal_project_id() OR app.portal_role(p_project) IS DISTINCT FROM 'administrator' THEN
        RAISE EXCEPTION 'Denied' USING ERRCODE='42501'; END IF;
      UPDATE app.feedback_notes SET title='Deleted note',body='Content removed by project administrator.',
        status='archived',redacted=true,version=version+1,updated_at=now() WHERE project_id=p_project AND id=p_note AND version=p_version;
      IF NOT FOUND THEN RETURN false; END IF;
      UPDATE app.portal_attachments SET state='deleted',version=version+1,updated_at=now() WHERE project_id=p_project AND note_id=p_note;
      RETURN true;
    END $$;
    REVOKE ALL ON FUNCTION app.portal_membership_change(uuid,uuid,text,text),app.portal_redact(uuid,uuid,integer) FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION app.portal_membership_change(uuid,uuid,text,text),app.portal_redact(uuid,uuid,integer) TO fincopilot_app;
    """)
    op.execute("""
    CREATE FUNCTION app.portal_root_guard() RETURNS trigger LANGUAGE plpgsql
      SECURITY INVOKER SET search_path=pg_catalog AS $$
    BEGIN
      IF NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR
        (TG_TABLE_NAME='projects' AND (to_jsonb(NEW)->>'id') IS DISTINCT FROM (to_jsonb(OLD)->>'id')) OR
        (TG_TABLE_NAME='project_memberships' AND ROW(to_jsonb(NEW)->>'project_id',to_jsonb(NEW)->>'user_id') IS DISTINCT FROM ROW(to_jsonb(OLD)->>'project_id',to_jsonb(OLD)->>'user_id')) THEN
        RAISE EXCEPTION 'Immutable project root' USING ERRCODE='23514'; END IF;
      RETURN NEW;
    END $$;
    CREATE TRIGGER portal_project_root BEFORE UPDATE ON app.projects FOR EACH ROW EXECUTE FUNCTION app.portal_root_guard();
    CREATE TRIGGER portal_membership_root BEFORE UPDATE ON app.project_memberships FOR EACH ROW EXECUTE FUNCTION app.portal_root_guard();
    REVOKE ALL ON FUNCTION app.portal_root_guard() FROM PUBLIC;
    """)
    for name, args in [("portal_project_id", ""), ("portal_role", "uuid"), ("portal_verify", "uuid"),
                       ("portal_note_guard", ""), ("portal_attachment_guard", ""), ("portal_audit", "")]:
        op.execute(f"REVOKE ALL ON FUNCTION app.{name}({args}) FROM PUBLIC")
        if name in {"portal_project_id", "portal_role", "portal_verify"}:
            op.execute(f"GRANT EXECUTE ON FUNCTION app.{name}({args}) TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Portal histories and attachments require approved forward repair or consistent restore")
