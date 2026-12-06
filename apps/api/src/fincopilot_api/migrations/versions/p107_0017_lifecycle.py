"""Durable source lifecycle, acquisition gates and bounded existing-Profile repair."""

from alembic import op

revision = "p107_0017"
down_revision = "p106_0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(FUNCTIONS)
    op.execute(REPAIR)
    for table in ("connection_lifecycle", "connection_actions", "connection_repairs"):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(f"GRANT SELECT ON app.{table} TO fincopilot_app")
        op.execute(
            f"CREATE POLICY maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
        if table == "connection_repairs":
            predicate = "EXISTS(SELECT 1 FROM app.connection_lifecycle l WHERE l.tenant_id=connection_repairs.tenant_id AND l.connection_id=connection_repairs.connection_id)"
        else:
            predicate = f"EXISTS(SELECT 1 FROM app.connections c WHERE c.tenant_id={table}.tenant_id AND c.id={table}.connection_id)"
        op.execute(
            f"CREATE POLICY source_read ON app.{table} FOR SELECT TO fincopilot_app USING({predicate})"
        )
    for signature in (
        "lifecycle_view(uuid)",
        "lifecycle_disconnect(uuid,integer,uuid)",
        "lifecycle_refresh(uuid,integer,uuid)",
        "lifecycle_mock_check(uuid)",
        "lifecycle_mock_start(uuid,integer,uuid,text,text)",
        "lifecycle_mock_finish(uuid,uuid,text,text,boolean)",
        "lifecycle_observe(uuid,integer,integer,text,timestamptz)",
        "lifecycle_require_acquisition(uuid)",
        "sandbox_repair_reserve(uuid,uuid,integer,uuid,text,text,text)",
        "sandbox_repair_finish(uuid,text,text,text,text,timestamptz)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")
    op.execute(GATES)


def downgrade() -> None:
    raise RuntimeError("Lifecycle and source history require forward repair or protected restore")


SCHEMA = r"""
CREATE TABLE app.connection_lifecycle (
 tenant_id uuid NOT NULL, workspace_id uuid NOT NULL, connection_id uuid PRIMARY KEY,
 revision integer NOT NULL DEFAULT 0 CHECK(revision>=0), generation integer NOT NULL DEFAULT 1 CHECK(generation>0),
 control text NOT NULL DEFAULT 'enabled' CHECK(control IN ('enabled','disconnected')),
 source_authorization text NOT NULL DEFAULT 'unknown' CHECK(source_authorization IN ('unknown','authorized','expired','revoked')),
 connectivity text NOT NULL DEFAULT 'unknown' CHECK(connectivity IN ('unknown','initializing','syncing','active','needs_repair','degraded','disconnecting','disconnected')),
 coverage text NOT NULL DEFAULT 'unknown' CHECK(coverage IN ('unknown','initial','partial','complete')),
 enrichment text NOT NULL DEFAULT 'unknown' CHECK(enrichment IN ('unknown','pending','partial','complete','failed')),
 raw_status varchar(64), provider_observed_at timestamptz, checked_at timestamptz,
 mock_status text NOT NULL DEFAULT 'SYNCED', next_action_at timestamptz, pending_attempt uuid,
 UNIQUE(tenant_id,connection_id), UNIQUE(tenant_id,workspace_id,connection_id),
 FOREIGN KEY(tenant_id,workspace_id,connection_id) REFERENCES app.connections(tenant_id,workspace_id,id) ON DELETE CASCADE
);
CREATE TABLE app.connection_actions (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL, workspace_id uuid NOT NULL,
 connection_id uuid NOT NULL, actor_user_id uuid NOT NULL, request_id uuid NOT NULL,
 action text NOT NULL CHECK(action IN ('disconnect','refresh','repair')),
 input_revision integer NOT NULL CHECK(input_revision>=0), generation integer NOT NULL CHECK(generation>0),
 state text NOT NULL CHECK(state IN ('open','verified','cancelled','unsupported')),
 nonce_digest text, browser_digest text, consent_id uuid, consent_revision integer,
 tenant_version integer NOT NULL, membership_version integer NOT NULL,
 workspace_version integer NOT NULL, owner_membership_id uuid NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), expires_at timestamptz NOT NULL DEFAULT clock_timestamp()+interval '5 minutes',
 UNIQUE(tenant_id,actor_user_id,request_id),
 FOREIGN KEY(tenant_id,workspace_id,connection_id) REFERENCES app.connection_lifecycle(tenant_id,workspace_id,connection_id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,actor_user_id) REFERENCES app.tenant_memberships(tenant_id,user_id),
 CHECK(action<>'repair' OR (nonce_digest ~ '^[a-f0-9]{64}$' AND browser_digest ~ '^[a-f0-9]{64}$' AND consent_id IS NOT NULL AND consent_revision>0))
);
CREATE UNIQUE INDEX one_mock_repair ON app.connection_actions(tenant_id,connection_id) WHERE action='repair' AND state='open';
ALTER TABLE app.sandbox_connector_attempts ADD COLUMN purpose text NOT NULL DEFAULT 'connect' CHECK(purpose IN ('connect','repair'));
ALTER TABLE app.sandbox_connector_attempts DROP CONSTRAINT sandbox_connector_attempts_context_id_key;
CREATE UNIQUE INDEX one_initial_connector ON app.sandbox_connector_attempts(context_id) WHERE purpose='connect';
CREATE UNIQUE INDEX one_live_repair ON app.sandbox_connector_attempts(context_id) WHERE purpose='repair' AND state IN ('reserved','issuing','issued');
ALTER TABLE app.sandbox_connector_attempts DROP CONSTRAINT sandbox_connector_attempts_policy_version_check;
ALTER TABLE app.sandbox_connector_attempts ADD CHECK((purpose='connect' AND policy_version='sandbox-connect-v1') OR (purpose='repair' AND policy_version='sandbox-repair-v1'));
ALTER TABLE app.provider_source_bindings ADD UNIQUE(tenant_id,connection_id,id);
ALTER TABLE app.provider_namespaces ADD UNIQUE(tenant_id,id);
CREATE TABLE app.connection_repairs (
 attempt_id uuid PRIMARY KEY,
 tenant_id uuid NOT NULL, connection_id uuid NOT NULL, binding_id uuid NOT NULL, namespace_id uuid NOT NULL,
 input_revision integer NOT NULL CHECK(input_revision>=0),
 generation integer NOT NULL, binding_generation integer NOT NULL, profile_generation integer NOT NULL,
 context_generation integer NOT NULL, configuration_generation integer NOT NULL,
 account_ids text[] NOT NULL CHECK(cardinality(account_ids) BETWEEN 1 AND 100),
 FOREIGN KEY(tenant_id,connection_id) REFERENCES app.connection_lifecycle(tenant_id,connection_id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,attempt_id) REFERENCES app.sandbox_connector_attempts(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(tenant_id,namespace_id) REFERENCES app.provider_namespaces(tenant_id,id),
 FOREIGN KEY(tenant_id,connection_id,binding_id) REFERENCES app.provider_source_bindings(tenant_id,connection_id,id) ON DELETE CASCADE
);
"""


FUNCTIONS = r"""
CREATE FUNCTION app.lifecycle_source(p_id uuid,p_consent boolean DEFAULT true) RETURNS app.connections
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.connections;
BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT * INTO c FROM app.connections WHERE tenant_id=app.current_tenant_id() AND id=p_id;
 IF NOT FOUND THEN RAISE EXCEPTION 'Source denied' USING ERRCODE='42501'; END IF;
 PERFORM app.finance_require_owner(c.workspace_id);
 IF p_consent THEN PERFORM app.privacy_require_consent(c.workspace_id,'financial_data'); END IF;
 -- Do not hold a namespace row lock across a gateway network call: an
 -- in-flight namespace revocation must be visible to the post-call check.
 -- Original protected financial writers still lock/recheck at persistence.
 PERFORM 1 FROM app.provider_namespaces WHERE tenant_id=c.tenant_id
   AND id=c.provider_namespace_id AND status='active';
 IF NOT FOUND THEN RAISE EXCEPTION 'Source denied' USING ERRCODE='42501'; END IF;
 RETURN c;
END $$;
REVOKE ALL ON FUNCTION app.lifecycle_source(uuid,boolean) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.lifecycle_ensure(p_id uuid) RETURNS app.connection_lifecycle
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.connections; l app.connection_lifecycle;
BEGIN
 c=app.lifecycle_source(p_id);
 PERFORM pg_advisory_xact_lock(hashtextextended('connection-lifecycle:'||c.id::text,0));
 INSERT INTO app.connection_lifecycle(tenant_id,workspace_id,connection_id) VALUES(c.tenant_id,c.workspace_id,c.id) ON CONFLICT DO NOTHING;
 SELECT * INTO l FROM app.connection_lifecycle WHERE connection_id=c.id FOR UPDATE;
 RETURN l;
END $$;
REVOKE ALL ON FUNCTION app.lifecycle_ensure(uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.lifecycle_require_acquisition(p_id uuid) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.connections; l app.connection_lifecycle;
BEGIN
 c=app.lifecycle_source(p_id);
 PERFORM pg_advisory_xact_lock(hashtextextended('connection-lifecycle:'||c.id::text,0));
 SELECT * INTO l FROM app.connection_lifecycle WHERE connection_id=c.id FOR SHARE;
 -- Preserve the existing explicitly authorized legacy Mock port until observed.
 IF NOT FOUND AND c.provider='mock' THEN RETURN; END IF;
 IF l.connection_id IS NULL OR l.control<>'enabled' OR l.pending_attempt IS NOT NULL
   OR l.source_authorization IN ('expired','revoked') OR l.connectivity NOT IN ('initializing','syncing','active') THEN
   RAISE EXCEPTION 'Acquisition paused' USING ERRCODE='42501'; END IF;
END $$;
CREATE FUNCTION app.lifecycle_view(p_id uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.connections; l app.connection_lifecycle; allowed boolean;
BEGIN
 c=app.lifecycle_source(p_id);
 SELECT * INTO l FROM app.connection_lifecycle WHERE connection_id=c.id;
 allowed=CASE WHEN l.connection_id IS NULL THEN c.provider='mock' ELSE
   l.control='enabled' AND l.pending_attempt IS NULL AND l.source_authorization NOT IN ('expired','revoked')
   AND l.connectivity IN ('initializing','syncing','active') END;
 RETURN jsonb_build_object('id',c.id,'tenant_id',c.tenant_id,'workspace_id',c.workspace_id,'provider',c.provider,
   'environment',CASE c.provider WHEN 'mock' THEN 'synthetic' ELSE 'sandbox' END,
   'revision',COALESCE(l.revision,0),'generation',COALESCE(l.generation,1),'control',COALESCE(l.control,'enabled'),
   'authorization',COALESCE(l.source_authorization,'unknown'),'connectivity',COALESCE(l.connectivity,'unknown'),
   'coverage',COALESCE(l.coverage,'unknown'),'enrichment',COALESCE(l.enrichment,'unknown'),
   'provider_observed_at',l.provider_observed_at,'acquisition_enabled',allowed,'next_action_at',l.next_action_at);
END $$;
CREATE FUNCTION app.lifecycle_observe(p_id uuid,p_generation integer,p_revision integer,p_raw text,p_at timestamptz)
 RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE l app.connection_lifecycle; mapped text;
BEGIN
 l=app.lifecycle_ensure(p_id);
 IF l.generation IS DISTINCT FROM p_generation OR l.revision IS DISTINCT FROM p_revision OR l.control='disconnected'
   OR l.pending_attempt IS NOT NULL OR l.source_authorization IN ('expired','revoked') THEN RETURN false; END IF;
 IF p_raw IS NULL OR p_raw !~ '^[A-Z_]{1,64}$' THEN RAISE EXCEPTION 'Invalid status' USING ERRCODE='23514'; END IF;
 IF l.provider_observed_at IS NOT NULL AND (p_at IS NULL OR p_at<l.provider_observed_at) THEN RETURN false; END IF;
 mapped=CASE p_raw WHEN 'INITIALIZING' THEN 'initializing' WHEN 'SYNCING' THEN 'syncing'
   WHEN 'SYNCED' THEN 'active' WHEN 'ERROR_REPAIRABLE' THEN 'needs_repair'
   WHEN 'ERROR_INSTITUTION' THEN 'degraded' WHEN 'ERROR_PROVIDER' THEN 'degraded' WHEN 'ERROR_SERVICE' THEN 'degraded'
   WHEN 'DISCONNECTING' THEN 'disconnecting' WHEN 'DISCONNECTED' THEN 'disconnected' ELSE 'unknown' END;
 UPDATE app.connection_lifecycle SET connectivity=mapped,raw_status=p_raw,provider_observed_at=p_at,
   checked_at=clock_timestamp(),revision=revision+1 WHERE connection_id=p_id;
 RETURN true;
END $$;
CREATE FUNCTION app.lifecycle_mock_check(p_id uuid) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.connections; l app.connection_lifecycle;
BEGIN
 c=app.lifecycle_source(p_id); l=app.lifecycle_ensure(p_id);
 IF c.provider<>'mock' THEN RAISE EXCEPTION 'Unsupported status check' USING ERRCODE='23514'; END IF;
 PERFORM app.lifecycle_observe(p_id,l.generation,l.revision,l.mock_status,NULL);
END $$;
CREATE FUNCTION app.lifecycle_action(p_id uuid,p_revision integer,p_request uuid,p_action text,p_nonce text DEFAULT NULL,p_browser text DEFAULT NULL)
 RETURNS app.connection_actions LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.connections; l app.connection_lifecycle; a app.connection_actions; auth record;
 consent app.consents; ws app.workspaces; member uuid;
BEGIN
 SELECT * INTO auth FROM app.verify_tenant(app.current_tenant_id());
 c=app.lifecycle_source(p_id,p_action<>'disconnect');
 PERFORM pg_advisory_xact_lock(hashtextextended('connection-lifecycle:'||c.id::text,0));
 INSERT INTO app.connection_lifecycle(tenant_id,workspace_id,connection_id) VALUES(c.tenant_id,c.workspace_id,c.id) ON CONFLICT DO NOTHING;
 SELECT * INTO l FROM app.connection_lifecycle WHERE connection_id=c.id FOR UPDATE;
 SELECT * INTO a FROM app.connection_actions WHERE tenant_id=c.tenant_id AND actor_user_id=app.tenant_actor_id() AND request_id=p_request;
 IF FOUND THEN
   IF a.connection_id<>p_id OR a.action<>p_action OR a.input_revision<>p_revision
     OR a.nonce_digest IS DISTINCT FROM p_nonce OR a.browser_digest IS DISTINCT FROM p_browser THEN
     RAISE EXCEPTION 'Intent conflict' USING ERRCODE='40001'; END IF;
   RETURN a;
 END IF;
 IF l.revision IS DISTINCT FROM p_revision THEN RAISE EXCEPTION 'Stale lifecycle revision' USING ERRCODE='40001'; END IF;
 IF p_action<>'disconnect' AND l.next_action_at>clock_timestamp() THEN RAISE EXCEPTION 'Cooldown' USING ERRCODE='P0003'; END IF;
 IF p_action='repair' AND c.provider<>'mock' THEN RAISE EXCEPTION 'Unsupported repair' USING ERRCODE='23514'; END IF;
 IF p_action='repair' THEN
   UPDATE app.connection_actions SET state='cancelled' WHERE tenant_id=c.tenant_id AND connection_id=c.id AND state='open' AND expires_at<=clock_timestamp();
   IF EXISTS(SELECT 1 FROM app.connection_actions WHERE connection_id=c.id AND state='open') THEN
     RAISE EXCEPTION 'Repair already pending' USING ERRCODE='40001'; END IF;
 END IF;
 SELECT * INTO ws FROM app.workspaces WHERE tenant_id=c.tenant_id AND id=c.workspace_id;
 SELECT id INTO member FROM app.memberships WHERE tenant_id=c.tenant_id AND workspace_id=c.workspace_id AND user_id=app.tenant_actor_id() AND role='Owner';
 SELECT * INTO consent FROM app.consents WHERE tenant_id=c.tenant_id AND workspace_id=c.workspace_id
   AND grantor_user_id=app.tenant_actor_id() AND purpose='financial_data' AND revoked_at IS NULL;
 INSERT INTO app.connection_actions(tenant_id,workspace_id,connection_id,actor_user_id,request_id,action,input_revision,generation,state,
   nonce_digest,browser_digest,consent_id,consent_revision,tenant_version,membership_version,workspace_version,owner_membership_id)
 VALUES(c.tenant_id,c.workspace_id,c.id,app.tenant_actor_id(),p_request,p_action,p_revision,l.generation+CASE WHEN p_action IN ('disconnect','repair') THEN 1 ELSE 0 END,
   CASE p_action WHEN 'disconnect' THEN 'verified' WHEN 'refresh' THEN 'unsupported' ELSE 'open' END,
   p_nonce,p_browser,consent.id,consent.revision,auth.tenant_version,auth.membership_version,ws.version,member) RETURNING * INTO a;
 IF p_action='disconnect' THEN
   UPDATE app.connection_lifecycle SET control='disconnected',generation=a.generation,revision=revision+1,pending_attempt=NULL WHERE connection_id=c.id;
   UPDATE app.connection_actions SET state='cancelled' WHERE connection_id=c.id AND state='open';
   UPDATE app.sandbox_connector_attempts SET state='cancelled' WHERE id IN (SELECT attempt_id FROM app.connection_repairs WHERE connection_id=c.id) AND state IN ('reserved','issuing','issued');
 ELSE
   UPDATE app.connection_lifecycle SET revision=revision+1,next_action_at=clock_timestamp()+interval '30 seconds',
     generation=a.generation,pending_attempt=CASE WHEN p_action='repair' THEN a.id ELSE pending_attempt END WHERE connection_id=c.id;
 END IF;
 RETURN a;
END $$;
REVOKE ALL ON FUNCTION app.lifecycle_action(uuid,integer,uuid,text,text,text) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.lifecycle_disconnect(p_id uuid,p_revision integer,p_request uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.connection_actions;
BEGIN
 a=app.lifecycle_action(p_id,p_revision,p_request,'disconnect');
 RETURN jsonb_build_object('connection_id',p_id,'local_disconnected',true,'upstream_authorization','unconfirmed');
END $$;
CREATE FUNCTION app.lifecycle_refresh(p_id uuid,p_revision integer,p_request uuid) RETURNS timestamptz
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.connection_actions;
BEGIN
 a=app.lifecycle_action(p_id,p_revision,p_request,'refresh');
 RETURN (SELECT next_action_at FROM app.connection_lifecycle WHERE connection_id=p_id);
END $$;
CREATE FUNCTION app.lifecycle_mock_start(p_id uuid,p_revision integer,p_request uuid,p_nonce text,p_browser text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.connection_actions;
BEGIN
 a=app.lifecycle_action(p_id,p_revision,p_request,'repair',p_nonce,p_browser);
 RETURN jsonb_build_object('id',a.id,'connection_id',p_id,'state',a.state,'expires_at',a.expires_at);
END $$;
CREATE FUNCTION app.lifecycle_mock_finish(p_id uuid,p_attempt uuid,p_nonce text,p_browser text,p_cancel boolean) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE l app.connection_lifecycle; a app.connection_actions; auth record; ws app.workspaces; member uuid;
BEGIN
 SELECT * INTO auth FROM app.verify_tenant(app.current_tenant_id());
 l=app.lifecycle_ensure(p_id);
 SELECT * INTO a FROM app.connection_actions WHERE tenant_id=l.tenant_id AND id=p_attempt AND actor_user_id=app.tenant_actor_id() FOR UPDATE;
 IF p_cancel AND a.connection_id=p_id AND a.action='repair' AND a.nonce_digest=p_nonce
   AND a.browser_digest=p_browser AND a.state IN ('open','cancelled') THEN
   UPDATE app.connection_actions SET state='cancelled' WHERE id=a.id RETURNING * INTO a;
   UPDATE app.connection_lifecycle SET pending_attempt=NULL,revision=revision+1 WHERE connection_id=p_id AND pending_attempt=a.id;
   RETURN jsonb_build_object('id',a.id,'connection_id',p_id,'state',a.state,'expires_at',a.expires_at);
 END IF;
 SELECT * INTO ws FROM app.workspaces WHERE tenant_id=l.tenant_id AND id=l.workspace_id;
 SELECT id INTO member FROM app.memberships WHERE tenant_id=l.tenant_id AND workspace_id=l.workspace_id AND user_id=app.tenant_actor_id() AND role='Owner';
 IF NOT FOUND OR a.connection_id IS DISTINCT FROM p_id OR a.action<>'repair' OR a.state<>'open'
   OR a.nonce_digest IS DISTINCT FROM p_nonce OR a.browser_digest IS DISTINCT FROM p_browser
   OR a.expires_at<=clock_timestamp() OR a.generation<>l.generation OR l.pending_attempt IS DISTINCT FROM a.id
   OR a.tenant_version<>auth.tenant_version OR a.membership_version<>auth.membership_version
   OR a.workspace_version<>ws.version OR a.owner_membership_id IS DISTINCT FROM member
   OR NOT EXISTS(SELECT 1 FROM app.consents WHERE id=a.consent_id AND revision=a.consent_revision AND revoked_at IS NULL) THEN
   RAISE EXCEPTION 'Repair denied' USING ERRCODE='42501'; END IF;
 UPDATE app.connection_actions SET state=CASE WHEN p_cancel THEN 'cancelled' ELSE 'verified' END WHERE id=a.id RETURNING * INTO a;
 UPDATE app.connection_lifecycle SET pending_attempt=NULL,revision=revision+1,
   control=CASE WHEN p_cancel THEN control ELSE 'enabled' END,
   mock_status=CASE WHEN p_cancel THEN mock_status ELSE 'SYNCING' END,
   connectivity=CASE WHEN p_cancel THEN connectivity ELSE 'syncing' END,
   source_authorization=CASE WHEN p_cancel THEN source_authorization ELSE 'unknown' END WHERE connection_id=p_id;
 RETURN jsonb_build_object('id',a.id,'connection_id',p_id,'state',a.state,'expires_at',a.expires_at);
END $$;
"""


REPAIR = r"""
-- The original empty-Profile predicate is retained byte-for-byte behind a wrapper.
ALTER FUNCTION app.sandbox_connector_valid(uuid) RENAME TO sandbox_connect_valid;
REVOKE ALL ON FUNCTION app.sandbox_connect_valid(uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.sandbox_connector_valid(p_id uuid) RETURNS boolean LANGUAGE plpgsql STABLE
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts; r app.connection_repairs; l app.connection_lifecycle;
 b app.provider_source_bindings; c app.provider_profile_contexts; p app.provider_profiles; cfg app.provider_configurations;
BEGIN
 SELECT * INTO a FROM app.sandbox_connector_attempts WHERE id=p_id;
 IF NOT FOUND THEN RETURN false; END IF;
 -- Dispatch before planning the populated-Profile checks. A shared SQL CASE
 -- planned both large RLS predicates even for initial connect and timed out.
 IF a.purpose='connect' THEN RETURN app.sandbox_connect_valid(a.id); END IF;
 SELECT * INTO r FROM app.connection_repairs WHERE tenant_id=a.tenant_id AND attempt_id=a.id;
 SELECT * INTO l FROM app.connection_lifecycle WHERE tenant_id=a.tenant_id AND connection_id=r.connection_id;
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=a.tenant_id AND id=r.binding_id;
 SELECT * INTO c FROM app.provider_profile_contexts WHERE tenant_id=a.tenant_id AND id=a.context_id;
 SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=a.tenant_id AND id=c.profile_id;
 SELECT * INTO cfg FROM app.provider_configurations WHERE tenant_id=a.tenant_id AND id=p.configuration_id;
 IF NOT COALESCE(r.attempt_id IS NOT NULL AND l.connection_id IS NOT NULL AND b.id IS NOT NULL
 AND c.id IS NOT NULL AND p.id IS NOT NULL AND cfg.id IS NOT NULL
 AND l.generation=r.generation AND l.pending_attempt=a.id
 AND b.status='verified' AND b.generation=r.binding_generation AND b.connection_id=l.connection_id
 AND b.workspace_id=a.workspace_id AND b.profile_id=p.id AND b.configuration_id=cfg.id
 AND c.state='active' AND c.generation=r.context_generation AND c.actor_user_id=a.actor_user_id
 AND p.status='active' AND p.generation=r.profile_generation AND p.authorized_user_id=a.actor_user_id
 AND cfg.status='active' AND cfg.adapter='quiltt' AND cfg.environment='sandbox' AND cfg.generation=r.configuration_generation
 AND a.configuration_id=cfg.id
 AND a.expires_at>clock_timestamp(),false) THEN RETURN false; END IF;
 -- Keep each protected lookup separate, including namespace availability.
 -- A combined expression can plan every RLS subquery on each new session.
 PERFORM 1 FROM app.provider_namespaces ns
   WHERE ns.tenant_id=a.tenant_id AND ns.id=r.namespace_id AND ns.status='active';
 IF NOT FOUND THEN RETURN false; END IF;
 PERFORM 1 FROM app.tenants t WHERE t.id=a.tenant_id AND t.status='active' AND t.version=a.tenant_version;
 IF NOT FOUND THEN RETURN false; END IF;
 PERFORM 1 FROM app.tenant_memberships tm WHERE tm.tenant_id=a.tenant_id AND tm.user_id=a.actor_user_id
   AND tm.status='active' AND tm.version=a.membership_version;
 IF NOT FOUND THEN RETURN false; END IF;
 PERFORM 1 FROM app.workspaces w WHERE w.tenant_id=a.tenant_id AND w.id=a.workspace_id
   AND w.version=a.workspace_version AND w.owner_user_id=a.actor_user_id;
 IF NOT FOUND THEN RETURN false; END IF;
 PERFORM 1 FROM app.memberships m WHERE m.tenant_id=a.tenant_id AND m.workspace_id=a.workspace_id
   AND m.user_id=a.actor_user_id AND m.role='Owner' AND m.id=a.owner_membership_id;
 IF NOT FOUND THEN RETURN false; END IF;
 PERFORM 1 FROM app.provider_profile_scopes s
   JOIN app.consents x ON x.tenant_id=s.tenant_id AND x.id=s.consent_id
   WHERE s.tenant_id=a.tenant_id AND s.context_id=c.id AND s.workspace_id=a.workspace_id
   AND x.revoked_at IS NULL AND x.grantor_user_id=a.actor_user_id AND x.revision=s.consent_revision
   AND x.purpose='financial_data' AND x.policy_version='phase0-synthetic-v1';
 IF NOT FOUND THEN RETURN false; END IF;
 IF (SELECT count(*) FROM app.provider_profile_scopes WHERE context_id=c.id)<>1 THEN RETURN false; END IF;
 IF (SELECT count(*) FROM app.provider_source_bindings WHERE profile_id=p.id)<>1 THEN RETURN false; END IF;
 IF EXISTS(SELECT 1 FROM app.provider_profile_leases WHERE context_id=c.id) THEN RETURN false; END IF;
 IF r.account_ids IS DISTINCT FROM ARRAY(SELECT external_id::text FROM app.account_external_refs
   WHERE tenant_id=r.tenant_id AND binding_id=b.id ORDER BY external_id) THEN RETURN false; END IF;
 RETURN true;
END
$$;
REVOKE ALL ON FUNCTION app.sandbox_connector_valid(uuid) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.sandbox_repair_reserve(p_cfg uuid,p_connection uuid,p_revision integer,p_request uuid,p_nonce text,p_browser text,p_connector text)
 RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE l app.connection_lifecycle; c app.connections; b app.provider_source_bindings;
 ctx app.provider_profile_contexts; p app.provider_profiles; cfg app.provider_configurations; a app.sandbox_connector_attempts;
 auth record; ws app.workspaces; member uuid; ids text[]; identity uuid; stamp timestamptz;
BEGIN
 SELECT * INTO auth FROM app.verify_tenant(app.current_tenant_id());
 c=app.lifecycle_source(p_connection); l=app.lifecycle_ensure(c.id);
 SELECT * INTO a FROM app.sandbox_connector_attempts WHERE tenant_id=c.tenant_id AND actor_user_id=app.tenant_actor_id() AND request_id=p_request;
 IF FOUND THEN
   IF a.purpose<>'repair' OR a.nonce_digest IS DISTINCT FROM p_nonce OR a.browser_digest IS DISTINCT FROM p_browser
      OR NOT EXISTS(SELECT 1 FROM app.connection_repairs WHERE attempt_id=a.id AND connection_id=c.id AND input_revision=p_revision) THEN
     RAISE EXCEPTION 'Repair intent conflict' USING ERRCODE='40001'; END IF;
   PERFORM app.sandbox_connector_require(a.id,p_nonce,p_browser); RETURN a.id;
 END IF;
 IF l.revision IS DISTINCT FROM p_revision THEN RAISE EXCEPTION 'Stale lifecycle revision' USING ERRCODE='40001'; END IF;
 IF l.next_action_at>clock_timestamp() THEN RAISE EXCEPTION 'Cooldown' USING ERRCODE='P0003'; END IF;
 SELECT * INTO b FROM app.provider_source_bindings WHERE tenant_id=c.tenant_id AND connection_id=c.id AND status='verified';
 IF NOT FOUND OR b.configuration_id<>p_cfg OR c.provider<>'quiltt' THEN RAISE EXCEPTION 'Repair denied' USING ERRCODE='42501'; END IF;
 SELECT * INTO ctx FROM app.provider_profile_contexts WHERE tenant_id=c.tenant_id AND profile_id=b.profile_id AND actor_user_id=app.tenant_actor_id();
 ctx=app.profile_require(ctx.id,c.workspace_id);
 SELECT * INTO p FROM app.provider_profiles WHERE id=b.profile_id AND tenant_id=c.tenant_id FOR SHARE;
 SELECT * INTO cfg FROM app.provider_configurations WHERE id=p_cfg AND tenant_id=c.tenant_id FOR SHARE;
 SELECT * INTO ws FROM app.workspaces WHERE tenant_id=c.tenant_id AND id=c.workspace_id;
 SELECT id INTO member FROM app.memberships WHERE tenant_id=c.tenant_id AND workspace_id=c.workspace_id AND user_id=app.tenant_actor_id() AND role='Owner';
 ids=ARRAY(SELECT external_id::text FROM app.account_external_refs WHERE tenant_id=c.tenant_id AND binding_id=b.id ORDER BY external_id);
 IF cardinality(ids) NOT BETWEEN 1 AND 100 OR ctx.state<>'active' THEN RAISE EXCEPTION 'Whole source required' USING ERRCODE='42501'; END IF;
 UPDATE app.sandbox_connector_attempts SET state='cancelled' WHERE context_id=ctx.id AND purpose='repair' AND state IN ('reserved','issuing','issued') AND expires_at<=clock_timestamp();
 stamp=clock_timestamp();
 INSERT INTO app.sandbox_connector_attempts(tenant_id,actor_user_id,workspace_id,context_id,configuration_id,request_id,
   tenant_version,membership_version,workspace_version,owner_membership_id,connector_id,nonce_digest,browser_digest,
   policy_version,purpose,context_generation,profile_generation,configuration_generation,created_at,expires_at,external_connection_id)
 VALUES(c.tenant_id,app.tenant_actor_id(),c.workspace_id,ctx.id,p_cfg,p_request,auth.tenant_version,auth.membership_version,
   ws.version,member,p_connector,p_nonce,p_browser,'sandbox-repair-v1','repair',ctx.generation,p.generation,cfg.generation,
   stamp,stamp+interval '5 minutes',b.external_connection_id) RETURNING id INTO identity;
 UPDATE app.connection_lifecycle SET generation=generation+1,revision=revision+1,pending_attempt=identity,
   next_action_at=clock_timestamp()+interval '30 seconds' WHERE connection_id=c.id RETURNING * INTO l;
 INSERT INTO app.connection_repairs(attempt_id,tenant_id,connection_id,binding_id,namespace_id,input_revision,generation,binding_generation,
   profile_generation,context_generation,configuration_generation,account_ids)
 VALUES(identity,c.tenant_id,c.id,b.id,c.provider_namespace_id,p_revision,l.generation,b.generation,p.generation,ctx.generation,cfg.generation,ids);
 IF NOT app.sandbox_connector_valid(identity) THEN RAISE EXCEPTION 'Whole source denied' USING ERRCODE='42501'; END IF;
 PERFORM app.sandbox_connector_event(identity,'reserved','user'); RETURN identity;
END $$;
CREATE FUNCTION app.sandbox_repair_finish(p_id uuid,p_nonce text,p_browser text,p_connection text,p_status text,p_at timestamptz)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts; r app.connection_repairs; l app.connection_lifecycle;
BEGIN
 SELECT * INTO r FROM app.connection_repairs WHERE tenant_id=app.current_tenant_id() AND attempt_id=p_id;
 PERFORM pg_advisory_xact_lock(hashtextextended('connection-lifecycle:'||r.connection_id::text,0));
 PERFORM 1 FROM app.connection_lifecycle WHERE connection_id=r.connection_id FOR UPDATE;
 a=app.sandbox_connector_require(p_id,p_nonce,p_browser);
 SELECT * INTO r FROM app.connection_repairs WHERE attempt_id=a.id;
 IF a.purpose<>'repair' OR a.state<>'issued' OR a.empty_verified_at IS NULL
   OR p_connection IS DISTINCT FROM a.external_connection_id OR p_status NOT IN ('SYNCED','SYNCING') THEN
   RAISE EXCEPTION 'Repair unconfirmed' USING ERRCODE='40001'; END IF;
 SELECT * INTO l FROM app.connection_lifecycle WHERE connection_id=r.connection_id FOR UPDATE;
 IF l.generation<>r.generation OR l.pending_attempt IS DISTINCT FROM a.id THEN RAISE EXCEPTION 'Repair stale' USING ERRCODE='42501'; END IF;
 UPDATE app.sandbox_connector_attempts SET state='verified' WHERE id=a.id;
 UPDATE app.connection_lifecycle SET pending_attempt=NULL,control='enabled',source_authorization='unknown',revision=revision+1,
   connectivity=CASE p_status WHEN 'SYNCED' THEN 'active' ELSE 'syncing' END,
   raw_status=p_status,provider_observed_at=p_at,checked_at=clock_timestamp() WHERE connection_id=r.connection_id;
 PERFORM app.sandbox_connector_event(a.id,'verified','user');
END $$;
ALTER FUNCTION app.sandbox_connector_cancel(uuid,text,text) RENAME TO sandbox_connect_cancel;
REVOKE ALL ON FUNCTION app.sandbox_connect_cancel(uuid,text,text) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.sandbox_connector_cancel(p_id uuid,p_nonce text,p_browser text) RETURNS void LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts; r app.connection_repairs;
BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT * INTO a FROM app.sandbox_connector_attempts WHERE id=p_id AND tenant_id=app.current_tenant_id() AND actor_user_id=app.tenant_actor_id();
 IF NOT FOUND OR a.nonce_digest IS DISTINCT FROM p_nonce OR a.browser_digest IS DISTINCT FROM p_browser THEN RAISE EXCEPTION 'Repair denied' USING ERRCODE='42501'; END IF;
 IF a.purpose='connect' THEN PERFORM app.sandbox_connect_cancel(p_id,p_nonce,p_browser); RETURN; END IF;
 SELECT * INTO r FROM app.connection_repairs WHERE attempt_id=a.id;
 PERFORM 1 FROM app.connection_lifecycle WHERE connection_id=r.connection_id FOR UPDATE;
 SELECT * INTO a FROM app.sandbox_connector_attempts WHERE id=p_id FOR UPDATE;
 IF a.state='cancelled' THEN RETURN; END IF;
 IF a.state='verified' THEN RAISE EXCEPTION 'Repair finished' USING ERRCODE='40001'; END IF;
 UPDATE app.sandbox_connector_attempts SET state='cancelled' WHERE id=p_id;
 UPDATE app.connection_lifecycle SET pending_attempt=NULL,revision=revision+1 WHERE connection_id=r.connection_id AND pending_attempt=a.id;
 PERFORM app.sandbox_connector_event(a.id,'cancelled','user');
END $$;
REVOKE ALL ON FUNCTION app.sandbox_connector_cancel(uuid,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.sandbox_connector_cancel(uuid,text,text) TO fincopilot_app;
"""


GATES = r"""
ALTER FUNCTION app.finance_account(uuid,uuid,jsonb) RENAME TO finance_account_pre_lifecycle;
REVOKE ALL ON FUNCTION app.finance_account_pre_lifecycle(uuid,uuid,jsonb) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.finance_account(p_workspace uuid,p_connection uuid,p_data jsonb) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM app.lifecycle_require_acquisition(p_connection);
 RETURN app.finance_account_pre_lifecycle(p_workspace,p_connection,p_data); END $$;
ALTER FUNCTION app.finance_balance(uuid,uuid,text,jsonb) RENAME TO finance_balance_pre_lifecycle;
REVOKE ALL ON FUNCTION app.finance_balance_pre_lifecycle(uuid,uuid,text,jsonb) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.finance_balance(p_workspace uuid,p_account uuid,p_ref text,p_data jsonb) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM app.lifecycle_require_acquisition((SELECT connection_id FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=p_account));
 RETURN app.finance_balance_pre_lifecycle(p_workspace,p_account,p_ref,p_data); END $$;
ALTER FUNCTION app.finance_import(uuid,uuid,text,integer,jsonb) RENAME TO finance_import_pre_lifecycle;
REVOKE ALL ON FUNCTION app.finance_import_pre_lifecycle(uuid,uuid,text,integer,jsonb) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.finance_import(p_workspace uuid,p_account uuid,p_external text,p_expected integer,p_data jsonb) RETURNS uuid
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
 PERFORM app.lifecycle_require_acquisition((SELECT connection_id FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=p_account));
 RETURN app.finance_import_pre_lifecycle(p_workspace,p_account,p_external,p_expected,p_data); END $$;
REVOKE ALL ON FUNCTION app.finance_account(uuid,uuid,jsonb),app.finance_balance(uuid,uuid,text,jsonb),app.finance_import(uuid,uuid,text,integer,jsonb) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.finance_account(uuid,uuid,jsonb),app.finance_balance(uuid,uuid,text,jsonb),app.finance_import(uuid,uuid,text,integer,jsonb) TO fincopilot_app;
ALTER FUNCTION app.account_discover(text,uuid,text,text) RENAME TO account_discover_pre_lifecycle;
REVOKE ALL ON FUNCTION app.account_discover_pre_lifecycle(text,uuid,text,text) FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.account_discover(p_issuer text,p_id uuid,p_nonce text,p_browser text)
 RETURNS TABLE(stage_id uuid,account_id uuid,state text) LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE inventory jsonb; source uuid;
BEGIN
 SELECT b.connection_id INTO source FROM app.provider_source_bindings b
 JOIN app.provider_profile_contexts ctx ON ctx.tenant_id=b.tenant_id AND ctx.profile_id=b.profile_id
 WHERE b.tenant_id=app.current_tenant_id() AND ctx.actor_user_id=app.tenant_actor_id()
 AND (EXISTS(SELECT 1 FROM app.connector_attempts a WHERE p_issuer='mock' AND a.id=p_id AND a.context_id=ctx.id)
   OR EXISTS(SELECT 1 FROM app.sandbox_connector_attempts a WHERE p_issuer='quiltt' AND a.id=p_id AND a.context_id=ctx.id));
 IF source IS NOT NULL THEN
   PERFORM app.lifecycle_source(source);
   PERFORM pg_advisory_xact_lock(hashtextextended('connection-lifecycle:'||source::text,0));
 END IF;
 inventory=app.account_inventory(p_issuer,p_id,p_nonce,p_browser);
 PERFORM 1 FROM app.connection_lifecycle WHERE connection_id=source AND control='disconnected' FOR SHARE;
 IF FOUND THEN RAISE EXCEPTION 'Acquisition paused' USING ERRCODE='42501'; END IF;
 -- Already verified inventory metadata, not a new provider read or financial sync.
 RETURN QUERY SELECT * FROM app.account_discover_pre_lifecycle(p_issuer,p_id,p_nonce,p_browser);
END $$;
REVOKE ALL ON FUNCTION app.account_discover(text,uuid,text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.account_discover(text,uuid,text,text) TO fincopilot_app;
"""
