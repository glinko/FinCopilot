"""Opt-in Quiltt Sandbox attempts and encrypted revocation-only session escrow."""

from alembic import op

revision = "p105_0015"
down_revision = "p105_0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(SCHEMA)
    op.execute(FUNCTIONS)
    for table in (
        "sandbox_connector_attempts",
        "sandbox_connector_accounts",
        "sandbox_connector_events",
        "sandbox_connector_sessions",
        "sandbox_connector_controls",
    ):
        op.execute(f"ALTER TABLE app.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE app.{table} FORCE ROW LEVEL SECURITY")
        op.execute(f"REVOKE ALL ON app.{table} FROM PUBLIC,fincopilot_app")
        op.execute(
            f"CREATE POLICY maintenance ON app.{table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
        if table not in {"sandbox_connector_sessions", "sandbox_connector_controls"}:
            op.execute(f"GRANT SELECT ON app.{table} TO fincopilot_app")
            target = "id" if table == "sandbox_connector_attempts" else "attempt_id"
            op.execute(
                f"CREATE POLICY own_source ON app.{table} FOR SELECT TO fincopilot_app USING ("
                f"app.sandbox_connector_visible(tenant_id,{target}))"
            )
    for signature in (
        "sandbox_connector_reserve(uuid,uuid,uuid,text,text,text)",
        "sandbox_connector_require(uuid,text,text)",
        "sandbox_connector_data(uuid,text,text)",
        "sandbox_connector_claim(uuid,text,text)",
        "sandbox_connector_capture(uuid,uuid,text,timestamptz)",
        "sandbox_connector_failed(uuid,uuid,text)",
        "sandbox_connector_ready(uuid,text,text)",
        "sandbox_connector_finish(uuid,text,text,text,jsonb)",
        "sandbox_connector_cancel(uuid,text,text)",
        "sandbox_connector_withdraw_browser(text)",
        "sandbox_connector_cleanup(uuid,uuid,text)",
        "sandbox_connector_cleared(uuid,uuid,text)",
    ):
        op.execute(f"REVOKE ALL ON FUNCTION app.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{signature} TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError(
        "Preserve Connector authorization history; use forward repair or protected restore"
    )


SCHEMA = r"""
CREATE TABLE app.sandbox_connector_controls (
 tenant_id uuid NOT NULL, configuration_id uuid NOT NULL,
 capability_digest text NOT NULL CHECK(capability_digest ~ '^[a-f0-9]{64}$'),
 PRIMARY KEY(tenant_id,configuration_id),
 FOREIGN KEY(tenant_id,configuration_id) REFERENCES app.provider_configurations(tenant_id,id)
);
CREATE TABLE app.sandbox_connector_attempts (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL,
 actor_user_id uuid NOT NULL, workspace_id uuid NOT NULL, context_id uuid NOT NULL,
 configuration_id uuid NOT NULL, request_id uuid NOT NULL,
 tenant_version integer NOT NULL CHECK(tenant_version>0), membership_version integer NOT NULL CHECK(membership_version>0),
 workspace_version integer NOT NULL CHECK(workspace_version>0), owner_membership_id uuid NOT NULL,
 connector_id text NOT NULL CHECK(connector_id ~ '^[a-z0-9]{6,30}$'),
 nonce_digest text NOT NULL CHECK(nonce_digest ~ '^[a-f0-9]{64}$'),
 browser_digest text NOT NULL CHECK(browser_digest ~ '^[a-f0-9]{64}$'),
 policy_version text NOT NULL DEFAULT 'sandbox-connect-v1' CHECK(policy_version='sandbox-connect-v1'),
 state text NOT NULL DEFAULT 'reserved' CHECK(state IN ('reserved','issuing','issued','verified','cancelled')),
 context_generation integer, profile_generation integer, configuration_generation integer NOT NULL,
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(), expires_at timestamptz NOT NULL,
 empty_verified_at timestamptz, external_connection_id varchar(128),
 UNIQUE(tenant_id,id), UNIQUE(context_id), UNIQUE(tenant_id,actor_user_id,request_id),
 FOREIGN KEY(tenant_id,context_id,actor_user_id) REFERENCES app.provider_profile_contexts(tenant_id,id,actor_user_id),
 FOREIGN KEY(tenant_id,context_id,workspace_id) REFERENCES app.provider_profile_scopes(tenant_id,context_id,workspace_id),
 FOREIGN KEY(tenant_id,configuration_id) REFERENCES app.provider_configurations(tenant_id,id),
 CHECK(expires_at>created_at AND expires_at<=created_at+interval '5 minutes')
);
CREATE TABLE app.sandbox_connector_sessions (
 attempt_id uuid PRIMARY KEY REFERENCES app.sandbox_connector_attempts(id),
 issue_claim uuid NOT NULL UNIQUE, issued_at timestamptz NOT NULL,
 uncertainty_until timestamptz NOT NULL, ciphertext text CHECK(length(ciphertext) BETWEEN 32 AND 32768),
 provider_expires_at timestamptz, cleanup_claim uuid, cleanup_claimed_at timestamptz,
 cleanup_outcome text CHECK(cleanup_outcome IN ('revoked','invalidated','provider_expired')),
 CHECK(provider_expires_at IS NULL OR provider_expires_at<=uncertainty_until)
);
CREATE TABLE app.sandbox_connector_accounts (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL, attempt_id uuid NOT NULL,
 external_id varchar(128) NOT NULL, kind varchar(64) NOT NULL, currency text,
 UNIQUE(tenant_id,attempt_id,external_id),
 FOREIGN KEY(tenant_id,attempt_id) REFERENCES app.sandbox_connector_attempts(tenant_id,id),
 CHECK(external_id ~ '^acct_[A-Za-z0-9]+$'), CHECK(kind ~ '^[A-Z_]{1,64}$'),
 CHECK(currency IS NULL OR currency ~ '^[A-Z]{3}$')
);
CREATE TABLE app.sandbox_connector_events (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL, attempt_id uuid NOT NULL,
 actor_kind text NOT NULL CHECK(actor_kind IN ('user','cleanup')),
 action text NOT NULL CHECK(action IN ('reserved','issuing','captured','ready','verified','cancelled',
   'revoked','invalidated','provider_expired')),
 occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(tenant_id,attempt_id) REFERENCES app.sandbox_connector_attempts(tenant_id,id)
);
CREATE INDEX sandbox_connector_actor ON app.sandbox_connector_attempts(tenant_id,actor_user_id,request_id);
"""


FUNCTIONS = r"""
CREATE FUNCTION app.sandbox_connector_event(p_id uuid,p_action text,p_actor text) RETURNS void
 LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 INSERT INTO app.sandbox_connector_events(tenant_id,attempt_id,actor_kind,action)
 SELECT tenant_id,id,p_actor,p_action FROM app.sandbox_connector_attempts WHERE id=p_id
$$;
REVOKE ALL ON FUNCTION app.sandbox_connector_event(uuid,text,text) FROM PUBLIC,fincopilot_app;

-- Maintenance uses this boolean only to revoke capabilities, never to grant access.
CREATE FUNCTION app.sandbox_connector_valid(p_id uuid) RETURNS boolean LANGUAGE sql STABLE
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 SELECT EXISTS(SELECT 1 FROM app.sandbox_connector_attempts a
 JOIN app.tenants t ON t.id=a.tenant_id AND t.status='active' AND t.version=a.tenant_version
 JOIN app.tenant_memberships tm ON tm.tenant_id=a.tenant_id AND tm.user_id=a.actor_user_id AND tm.status='active' AND tm.version=a.membership_version
 JOIN app.workspaces w ON w.tenant_id=a.tenant_id AND w.id=a.workspace_id AND w.owner_user_id=a.actor_user_id AND w.version=a.workspace_version
 JOIN app.memberships m ON m.tenant_id=w.tenant_id AND m.workspace_id=w.id AND m.user_id=a.actor_user_id AND m.role='Owner' AND m.id=a.owner_membership_id
 JOIN app.provider_profile_contexts c ON c.tenant_id=a.tenant_id AND c.id=a.context_id
 JOIN app.provider_configurations cfg ON cfg.tenant_id=a.tenant_id AND cfg.id=a.configuration_id
 JOIN app.provider_profiles p ON p.tenant_id=c.tenant_id AND p.id=c.profile_id
 JOIN app.provider_profile_scopes s ON s.tenant_id=a.tenant_id AND s.context_id=a.context_id AND s.workspace_id=a.workspace_id
 JOIN app.consents x ON x.tenant_id=s.tenant_id AND x.id=s.consent_id
 WHERE a.id=p_id AND a.expires_at>clock_timestamp() AND c.state='active' AND p.status='active'
 AND cfg.status='active' AND cfg.adapter='quiltt' AND cfg.environment='sandbox'
 AND cfg.generation=a.configuration_generation AND p.generation=a.profile_generation AND c.generation=a.context_generation
 AND x.revoked_at IS NULL AND x.grantor_user_id=a.actor_user_id AND x.revision=s.consent_revision
 AND x.purpose='financial_data' AND x.policy_version='phase0-synthetic-v1'
 AND (SELECT count(*) FROM app.provider_profile_scopes z WHERE z.context_id=c.id)=1
 AND NOT EXISTS(SELECT 1 FROM app.provider_profile_leases l WHERE l.context_id=c.id)
 AND NOT EXISTS(SELECT 1 FROM app.provider_source_bindings b WHERE b.profile_id=c.profile_id))
$$;
REVOKE ALL ON FUNCTION app.sandbox_connector_valid(uuid) FROM PUBLIC,fincopilot_app;

CREATE FUNCTION app.sandbox_connector_visible(p_tenant uuid,p_id uuid) RETURNS boolean LANGUAGE sql STABLE
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
 SELECT EXISTS(SELECT 1 FROM app.sandbox_connector_attempts a WHERE a.id=p_id AND a.tenant_id=p_tenant
 AND p_tenant=app.current_tenant_id() AND a.actor_user_id=app.tenant_actor_id()
 AND app.profile_scope_visible(p_tenant,a.context_id,a.workspace_id))
$$;
REVOKE ALL ON FUNCTION app.sandbox_connector_visible(uuid,uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.sandbox_connector_visible(uuid,uuid) TO fincopilot_app;

CREATE FUNCTION app.sandbox_connector_require(p_id uuid,p_nonce text,p_browser text)
 RETURNS app.sandbox_connector_attempts LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts; auth record;
BEGIN
 SELECT * INTO auth FROM app.verify_tenant(app.current_tenant_id());
 SELECT * INTO a FROM app.sandbox_connector_attempts WHERE id=p_id AND tenant_id=app.current_tenant_id()
   AND actor_user_id=app.tenant_actor_id();
 IF NOT FOUND OR a.nonce_digest IS DISTINCT FROM p_nonce OR a.browser_digest IS DISTINCT FROM p_browser THEN
   RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
 PERFORM app.profile_require(a.context_id,a.workspace_id);
 SELECT * INTO a FROM app.sandbox_connector_attempts WHERE id=p_id FOR UPDATE;
 IF a.expires_at<=clock_timestamp() OR a.state='cancelled' OR a.tenant_version<>auth.tenant_version OR a.membership_version<>auth.membership_version THEN
   RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
 IF a.state IN ('issued','verified') AND NOT app.sandbox_connector_valid(a.id) THEN
   RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
 RETURN a;
END $$;

CREATE FUNCTION app.sandbox_connector_reserve(p_cfg uuid,p_workspace uuid,p_request uuid,
 p_nonce text,p_browser text,p_connector text) RETURNS uuid LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts; cfg app.provider_configurations; ctx uuid; c app.provider_profile_contexts;
 stamp timestamptz; auth record; ws_version integer; owner_membership uuid;
BEGIN
 PERFORM app.finance_require_owner(p_workspace); PERFORM app.privacy_require_consent(p_workspace,'financial_data');
 PERFORM pg_advisory_xact_lock(hashtextextended('sandbox-connector:'||p_cfg::text,0));
 SELECT * INTO a FROM app.sandbox_connector_attempts WHERE tenant_id=app.current_tenant_id()
   AND actor_user_id=app.tenant_actor_id() AND request_id=p_request;
 IF FOUND THEN
   a=app.sandbox_connector_require(a.id,p_nonce,p_browser);
   IF a.workspace_id<>p_workspace OR a.configuration_id<>p_cfg OR a.connector_id<>p_connector THEN
     RAISE EXCEPTION 'Connector conflict' USING ERRCODE='40001'; END IF;
   RETURN a.id;
 END IF;
 SELECT * INTO cfg FROM app.provider_configurations WHERE id=p_cfg AND tenant_id=app.current_tenant_id()
   AND adapter='quiltt' AND environment='sandbox' AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
 IF EXISTS(SELECT 1 FROM app.sandbox_connector_sessions v JOIN app.sandbox_connector_attempts q ON q.id=v.attempt_id
   WHERE q.configuration_id=p_cfg AND q.tenant_id=cfg.tenant_id AND v.cleanup_outcome IS NULL
   AND (q.state IN ('issuing','verified','cancelled') OR q.expires_at<=clock_timestamp()
        OR (q.state='issued' AND NOT app.sandbox_connector_valid(q.id)))) THEN
   RAISE EXCEPTION 'Connector cleanup pending' USING ERRCODE='40001'; END IF;
 ctx=app.profile_reserve(p_cfg,p_workspace,p_request); c=app.profile_require(ctx,p_workspace);
 IF c.state<>'reserved' OR c.profile_id IS NOT NULL THEN
   RAISE EXCEPTION 'Fresh Profile required' USING ERRCODE='42501'; END IF;
 SELECT * INTO auth FROM app.verify_tenant(app.current_tenant_id());
 SELECT w.version,m.id INTO ws_version,owner_membership FROM app.workspaces w JOIN app.memberships m
 ON m.tenant_id=w.tenant_id AND m.workspace_id=w.id AND m.user_id=w.owner_user_id AND m.role='Owner'
 WHERE w.tenant_id=cfg.tenant_id AND w.id=p_workspace;
 stamp=clock_timestamp();
 INSERT INTO app.sandbox_connector_attempts(tenant_id,actor_user_id,workspace_id,configuration_id,context_id,
 request_id,nonce_digest,browser_digest,connector_id,configuration_generation,created_at,expires_at,tenant_version,membership_version,workspace_version,owner_membership_id)
 VALUES(cfg.tenant_id,app.tenant_actor_id(),p_workspace,p_cfg,ctx,p_request,p_nonce,p_browser,p_connector,
 cfg.generation,stamp,stamp+interval '5 minutes',auth.tenant_version,auth.membership_version,ws_version,owner_membership) RETURNING * INTO a;
 PERFORM app.sandbox_connector_event(a.id,'reserved','user'); RETURN a.id;
END $$;

CREATE FUNCTION app.sandbox_connector_data(p_id uuid,p_nonce text,p_browser text) RETURNS jsonb LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts; value jsonb;
BEGIN
 a=app.sandbox_connector_require(p_id,p_nonce,p_browser);
 value=app.profile_resolve(a.context_id,a.workspace_id);
 RETURN to_jsonb(a)||jsonb_build_object('source',value,'ciphertext',
   (SELECT ciphertext FROM app.sandbox_connector_sessions WHERE attempt_id=a.id AND cleanup_outcome IS NULL));
END $$;

CREATE FUNCTION app.sandbox_connector_claim(p_id uuid,p_nonce text,p_browser text) RETURNS uuid LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts; c app.provider_profile_contexts; p app.provider_profiles; claim uuid;
BEGIN
 SELECT * INTO a FROM app.sandbox_connector_attempts WHERE id=p_id AND tenant_id=app.current_tenant_id()
   AND actor_user_id=app.tenant_actor_id();
 IF NOT FOUND THEN RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
 PERFORM app.finance_require_owner(a.workspace_id);
 PERFORM app.privacy_require_consent(a.workspace_id,'financial_data');
 PERFORM pg_advisory_xact_lock(hashtextextended('sandbox-connector:'||a.configuration_id::text,0));
 a=app.sandbox_connector_require(p_id,p_nonce,p_browser);
 IF a.state<>'reserved' THEN RAISE EXCEPTION 'Issuance already claimed' USING ERRCODE='40001'; END IF;
 IF EXISTS(SELECT 1 FROM app.sandbox_connector_sessions v JOIN app.sandbox_connector_attempts q ON q.id=v.attempt_id
   WHERE q.configuration_id=a.configuration_id AND q.tenant_id=a.tenant_id AND v.cleanup_outcome IS NULL
   AND (q.state IN ('issuing','verified','cancelled') OR q.expires_at<=clock_timestamp()
        OR (q.state='issued' AND NOT app.sandbox_connector_valid(q.id)))) THEN
   RAISE EXCEPTION 'Connector cleanup pending' USING ERRCODE='40001'; END IF;
 c=app.profile_require(a.context_id,a.workspace_id);
 SELECT * INTO p FROM app.provider_profiles WHERE tenant_id=c.tenant_id AND id=c.profile_id FOR SHARE;
 IF c.state<>'active' OR p.id IS NULL THEN RAISE EXCEPTION 'Profile unavailable' USING ERRCODE='42501'; END IF;
 UPDATE app.sandbox_connector_attempts SET context_generation=c.generation,profile_generation=p.generation
 WHERE id=a.id;
 IF NOT app.sandbox_connector_valid(a.id) THEN RAISE EXCEPTION 'Exclusive Profile required' USING ERRCODE='42501'; END IF;
 claim=gen_random_uuid();
 INSERT INTO app.sandbox_connector_sessions(attempt_id,issue_claim,issued_at,uncertainty_until)
 VALUES(a.id,claim,clock_timestamp(),clock_timestamp()+interval '90060 seconds');
 UPDATE app.sandbox_connector_attempts SET state='issuing' WHERE id=a.id;
 PERFORM app.sandbox_connector_event(a.id,'issuing','user'); RETURN claim;
END $$;

-- Receipt capture must remain possible after consent/member loss, for revocation only.
CREATE FUNCTION app.sandbox_connector_capture(p_id uuid,p_claim uuid,p_cipher text,p_expires timestamptz)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF p_cipher IS NULL OR p_cipher !~ '^[-A-Za-z0-9_=]+$' OR length(p_cipher) NOT BETWEEN 32 AND 32768 THEN
   RAISE EXCEPTION 'Invalid sealed receipt' USING ERRCODE='23514'; END IF;
 UPDATE app.sandbox_connector_sessions SET ciphertext=p_cipher,provider_expires_at=p_expires
 WHERE attempt_id=p_id AND issue_claim=p_claim AND ciphertext IS NULL AND cleanup_outcome IS NULL
 AND p_expires>issued_at AND p_expires<=uncertainty_until;
 IF NOT FOUND THEN RAISE EXCEPTION 'Session capture conflict' USING ERRCODE='40001'; END IF;
 UPDATE app.sandbox_connector_attempts SET state='issued' WHERE id=p_id AND state='issuing';
 PERFORM app.sandbox_connector_event(p_id,'captured','cleanup');
END $$;

CREATE FUNCTION app.sandbox_connector_ready(p_id uuid,p_nonce text,p_browser text) RETURNS void LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts;
BEGIN
 a=app.sandbox_connector_require(p_id,p_nonce,p_browser);
 IF a.state<>'issued' OR NOT EXISTS(SELECT 1 FROM app.sandbox_connector_sessions WHERE attempt_id=p_id
   AND ciphertext IS NOT NULL AND cleanup_outcome IS NULL AND provider_expires_at>clock_timestamp()) THEN
   RAISE EXCEPTION 'Session unavailable' USING ERRCODE='42501'; END IF;
 UPDATE app.sandbox_connector_attempts SET empty_verified_at=clock_timestamp() WHERE id=p_id AND empty_verified_at IS NULL;
 PERFORM app.sandbox_connector_event(p_id,'ready','user');
END $$;

CREATE FUNCTION app.sandbox_connector_failed(p_id uuid,p_claim uuid,p_outcome text) RETURNS void LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 PERFORM 1 FROM app.sandbox_connector_sessions WHERE attempt_id=p_id AND issue_claim=p_claim FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Issue claim denied' USING ERRCODE='42501'; END IF;
 UPDATE app.sandbox_connector_attempts SET state='cancelled' WHERE id=p_id AND state IN ('issuing','issued');
 IF p_outcome IS NOT NULL THEN
   IF p_outcome NOT IN ('revoked','invalidated') THEN RAISE EXCEPTION 'Invalid cleanup proof' USING ERRCODE='23514'; END IF;
   UPDATE app.sandbox_connector_sessions SET ciphertext=NULL,cleanup_outcome=p_outcome WHERE attempt_id=p_id;
   PERFORM app.sandbox_connector_event(p_id,p_outcome,'cleanup');
 END IF;
 PERFORM app.sandbox_connector_event(p_id,'cancelled','cleanup');
END $$;

CREATE FUNCTION app.sandbox_connector_finish(p_id uuid,p_nonce text,p_browser text,p_connection text,p_accounts jsonb)
 RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts; row jsonb;
BEGIN
 a=app.sandbox_connector_require(p_id,p_nonce,p_browser);
 IF a.state<>'issued' OR a.empty_verified_at IS NULL THEN RAISE EXCEPTION 'Connector conflict' USING ERRCODE='40001'; END IF;
 IF p_connection !~ '^conn_[A-Za-z0-9]{1,120}$' OR jsonb_typeof(p_accounts)<>'array'
   OR jsonb_array_length(p_accounts) NOT BETWEEN 1 AND 100 THEN
   RAISE EXCEPTION 'Invalid receipt' USING ERRCODE='23514'; END IF;
 FOR row IN SELECT value FROM jsonb_array_elements(p_accounts) LOOP
   IF jsonb_typeof(row)<>'object' OR (row-'id'-'kind'-'currency')<>'{}'::jsonb OR NOT(row ?& ARRAY['id','kind','currency']) THEN
     RAISE EXCEPTION 'Invalid receipt' USING ERRCODE='23514'; END IF;
   INSERT INTO app.sandbox_connector_accounts(tenant_id,attempt_id,external_id,kind,currency)
   VALUES(a.tenant_id,a.id,row->>'id',row->>'kind',row->>'currency');
 END LOOP;
 UPDATE app.sandbox_connector_attempts SET state='verified',external_connection_id=p_connection WHERE id=a.id;
 PERFORM app.sandbox_connector_event(a.id,'verified','user');
END $$;

CREATE FUNCTION app.sandbox_connector_cancel(p_id uuid,p_nonce text,p_browser text) RETURNS void LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.sandbox_connector_attempts;
BEGIN
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 SELECT * INTO a FROM app.sandbox_connector_attempts WHERE id=p_id AND tenant_id=app.current_tenant_id()
 AND actor_user_id=app.tenant_actor_id();
 IF NOT FOUND OR a.nonce_digest IS DISTINCT FROM p_nonce OR a.browser_digest IS DISTINCT FROM p_browser THEN
   RAISE EXCEPTION 'Connector denied' USING ERRCODE='42501'; END IF;
 PERFORM 1 FROM app.provider_profile_contexts WHERE id=a.context_id FOR UPDATE;
 SELECT * INTO a FROM app.sandbox_connector_attempts WHERE id=p_id FOR UPDATE;
 IF a.state='cancelled' THEN RETURN; END IF;
 IF a.state='verified' THEN RAISE EXCEPTION 'Connector finished' USING ERRCODE='40001'; END IF;
 PERFORM app.profile_revoke(a.context_id);
 UPDATE app.sandbox_connector_attempts SET state='cancelled' WHERE id=a.id;
 PERFORM app.sandbox_connector_event(a.id,'cancelled','user');
END $$;

-- Browser rotation/logout can withdraw only the unguessable server generation capability.
CREATE FUNCTION app.sandbox_connector_withdraw_browser(p_browser text) RETURNS void LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE item uuid;
BEGIN
 FOR item IN UPDATE app.sandbox_connector_attempts SET state='cancelled'
   WHERE browser_digest=p_browser AND state IN ('reserved','issuing','issued') RETURNING id LOOP
   PERFORM app.sandbox_connector_event(item,'cancelled','cleanup');
 END LOOP;
END $$;

CREATE FUNCTION app.sandbox_connector_cleanup(p_tenant uuid,p_cfg uuid,p_capability text) RETURNS jsonb LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v app.sandbox_connector_sessions; a app.sandbox_connector_attempts; claim uuid;
BEGIN
 IF NOT EXISTS(SELECT 1 FROM app.sandbox_connector_controls WHERE tenant_id=p_tenant AND configuration_id=p_cfg
   AND capability_digest=encode(sha256(convert_to(p_capability,'UTF8')),'hex')) THEN
   RAISE EXCEPTION 'Cleanup capability denied' USING ERRCODE='42501'; END IF;
 SELECT s.* INTO v FROM app.sandbox_connector_sessions s JOIN app.sandbox_connector_attempts q ON q.id=s.attempt_id
 WHERE q.tenant_id=p_tenant AND q.configuration_id=p_cfg AND s.cleanup_outcome IS NULL
 AND s.ciphertext IS NOT NULL
 AND (s.cleanup_claimed_at IS NULL OR s.cleanup_claimed_at<clock_timestamp()-interval '30 seconds')
 AND (q.state IN ('verified','cancelled') OR q.expires_at<=clock_timestamp() OR NOT app.sandbox_connector_valid(q.id))
 ORDER BY s.issued_at LIMIT 1 FOR UPDATE OF s SKIP LOCKED;
 IF NOT FOUND THEN RETURN NULL; END IF;
 SELECT * INTO a FROM app.sandbox_connector_attempts WHERE id=v.attempt_id;
 claim=gen_random_uuid();
 UPDATE app.sandbox_connector_sessions SET cleanup_claim=claim,cleanup_claimed_at=clock_timestamp() WHERE attempt_id=a.id;
 RETURN jsonb_build_object('id',a.id,'claim',claim,'ciphertext',v.ciphertext,
 'expires_at',v.provider_expires_at,'known',v.provider_expires_at IS NOT NULL);
END $$;

CREATE FUNCTION app.sandbox_connector_cleared(p_id uuid,p_claim uuid,p_outcome text) RETURNS void LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF p_outcome NOT IN ('revoked','invalidated','provider_expired') THEN
   RAISE EXCEPTION 'Invalid cleanup outcome' USING ERRCODE='23514'; END IF;
 UPDATE app.sandbox_connector_sessions SET ciphertext=NULL,cleanup_outcome=p_outcome,
 cleanup_claim=NULL,cleanup_claimed_at=NULL WHERE attempt_id=p_id AND cleanup_claim=p_claim AND cleanup_outcome IS NULL
 AND (p_outcome IN ('revoked','invalidated') OR (p_outcome='provider_expired' AND provider_expires_at<=clock_timestamp()));
 IF NOT FOUND THEN RAISE EXCEPTION 'Cleanup conflict' USING ERRCODE='40001'; END IF;
 PERFORM app.sandbox_connector_event(p_id,p_outcome,'cleanup');
END $$;
"""
