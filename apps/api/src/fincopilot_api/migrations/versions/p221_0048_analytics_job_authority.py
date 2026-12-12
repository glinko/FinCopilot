"""Default-disabled synthetic analytics grants, attempts and service lifetimes."""

from alembic import op

revision = "p221_0048"
down_revision = "p221_0047"
branch_labels = None
depends_on = None

TABLES = (
    "worker.analytics_principals",
    "app.analytics_job_grants",
    "app.analytics_jobs",
    "worker.analytics_job_contexts",
    "worker.analytics_job_discovery",
)
APP_FUNCTIONS = (
    "app.analytics_job_authorize(uuid,jsonb,date,date,text,uuid)",
    "app.analytics_job_revoke(uuid,uuid)",
)
SERVICE_FUNCTIONS = (
    "worker.analytics_job_schedule(uuid,uuid,uuid,text,date)",
    "worker.analytics_job_claim(uuid,uuid,uuid)",
    "worker.analytics_job_candidates(uuid,integer)",
    "worker.analytics_job_pending(uuid,integer)",
    "worker.analytics_job_open(uuid,uuid,uuid,uuid)",
    "worker.analytics_job_close()",
    "worker.analytics_job_complete(text)",
    "worker.analytics_job_fail(uuid,uuid,uuid,uuid,text)",
)
PRIVATE_FUNCTIONS = (
    "worker.analytics_principal_version()",
    "worker.analytics_job_grant_immutable()",
    "worker.analytics_job_attempt_immutable()",
    "worker.analytics_job_ids(jsonb)",
    "worker.analytics_job_check_workspaces(jsonb,uuid[])",
    "worker.analytics_job_check_accounts(jsonb,uuid[])",
    "worker.analytics_job_check_transactions(jsonb,uuid[])",
    "worker.analytics_job_check_period(jsonb,date,date)",
    "worker.analytics_job_check_balances(jsonb,jsonb)",
    "worker.analytics_job_environment()",
    "worker.analytics_service_principal(uuid)",
    "worker.analytics_job_rights(uuid,uuid,uuid[],uuid[],uuid)",
    "worker.analytics_job_generation(uuid)",
    "worker.analytics_job_grant_current(uuid,uuid)",
    "worker.analytics_job_current()",
    "worker.analytics_job_commit_guard(uuid,uuid,uuid)",
    "worker.analytics_job_guard(text,jsonb)",
    "worker.analytics_job_subject_id()",
    "worker.analytics_job_tenant_id()",
    "app.analytics_subject_id()",
    "app.analytics_tenant_id()",
    "app.analytics_verify_tenant(uuid)",
    "app.analytics_job_clear_workspace(uuid,uuid)",
    "app.analytics_jobs_restore_quarantine()",
    "app.analytics_restore_quarantine_pre_jobs()",
    "app.privacy_export_rows_pre_jobs(uuid,uuid,uuid,integer,text)",
    "app.privacy_export_rows(uuid,uuid,uuid,integer,text)",
    "app.demo_reset_batch_pre_jobs(uuid,text)",
)


def upgrade() -> None:
    op.execute(SCHEMA)
    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY migration_maintenance ON {table} TO fincopilot_migrator USING(true) WITH CHECK(true)"
        )
        op.execute(f"REVOKE ALL ON {table} FROM PUBLIC,fincopilot_app")
        for role in ("fincopilot_worker", "fincopilot_analytics"):
            op.execute(
                "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='"
                + role
                + "') THEN "
                + f"REVOKE ALL ON {table} FROM {role}; END IF;END $$"
            )
    op.execute(AUTHORITY_SQL)
    op.execute(BALANCE_GUARD_SQL)
    op.execute(GUARD_SQL)
    op.execute(JOBS_SQL)
    op.execute(
        "SELECT 'app.tenant_actor_id()'::regprocedure,'app.current_tenant_id()'::regprocedure,'app.authenticated_user_id()'::regprocedure"
    )
    op.execute(SUBJECT_SQL)
    op.execute(PRIVACY_SQL)
    for signature in (*APP_FUNCTIONS, *SERVICE_FUNCTIONS, *PRIVATE_FUNCTIONS):
        op.execute(f"REVOKE ALL ON FUNCTION {signature} FROM PUBLIC,fincopilot_app")
        for role in ("fincopilot_worker", "fincopilot_analytics"):
            op.execute(
                "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='"
                + role
                + "') THEN "
                + f"REVOKE ALL ON FUNCTION {signature} FROM {role}; END IF;END $$"
            )
    for signature in APP_FUNCTIONS:
        op.execute(f"GRANT EXECUTE ON FUNCTION {signature} TO fincopilot_app")
    for signature in SERVICE_FUNCTIONS:
        op.execute(
            "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_analytics') THEN "
            + f"GRANT EXECUTE ON FUNCTION {signature} TO fincopilot_analytics; END IF;END $$"
        )
    # No LOGIN, principal registration, default enrollment or financial SELECT.
    op.execute(
        "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_analytics') THEN GRANT USAGE ON SCHEMA worker,app TO fincopilot_analytics;GRANT EXECUTE ON FUNCTION app.tenant_actor_id(),app.current_tenant_id(),app.authenticated_user_id() TO fincopilot_analytics; END IF;END $$"
    )
    op.execute(
        "REVOKE ALL ON FUNCTION app.analytics_restore_quarantine(),worker.privacy_erase(uuid,uuid,uuid,uuid),worker.privacy_erase_pre_jobs(uuid,uuid,uuid,uuid) FROM PUBLIC,fincopilot_app"
    )
    op.execute(
        "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN REVOKE ALL ON FUNCTION worker.privacy_erase_pre_jobs(uuid,uuid,uuid,uuid) FROM fincopilot_worker;GRANT EXECUTE ON FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) TO fincopilot_worker;END IF;IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_admin') THEN REVOKE ALL ON FUNCTION app.analytics_restore_quarantine_pre_jobs() FROM fincopilot_admin;GRANT EXECUTE ON FUNCTION app.analytics_restore_quarantine() TO fincopilot_admin;END IF;END $$"
    )


def downgrade() -> None:
    raise RuntimeError(
        "Service grants and revoked claims require forward repair or protected restore"
    )


SCHEMA = r"""
CREATE TABLE worker.analytics_principals(
 id uuid PRIMARY KEY,db_role name NOT NULL UNIQUE CHECK(db_role='fincopilot_analytics'),
 status text NOT NULL DEFAULT 'active' CHECK(status IN('active','revoked')),
 generation bigint NOT NULL DEFAULT 1 CHECK(generation>0)
);
CREATE TABLE app.analytics_job_grants(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,
 authorizer_id uuid NOT NULL REFERENCES app.users(id) ON DELETE CASCADE,
 principal_id uuid NOT NULL REFERENCES worker.analytics_principals(id) ON DELETE CASCADE,request_id uuid NOT NULL,
 query jsonb NOT NULL CHECK(jsonb_typeof(query)='object'),dataset_ids uuid[] NOT NULL DEFAULT '{}',policy_bounds jsonb NOT NULL CHECK(jsonb_typeof(policy_bounds)='object'),
 workspace_ids uuid[] NOT NULL CHECK(cardinality(workspace_ids) BETWEEN 1 AND 100),
 account_ids uuid[] NOT NULL CHECK(cardinality(account_ids) BETWEEN 1 AND 25),
 reporting_start date NOT NULL,reporting_end date NOT NULL,history_start date NOT NULL,history_end date NOT NULL,
 currency text CHECK(currency IN('USD','EUR')),purpose text NOT NULL DEFAULT 'financial_data' CHECK(purpose='financial_data'),
 policy_key text NOT NULL CHECK(policy_key~'^[a-f0-9]{64}$'),
 rights_revision text NOT NULL CHECK(rights_revision~'^[a-f0-9]{64}$'),
 authority_revision text NOT NULL CHECK(authority_revision~'^[a-f0-9]{64}$'),
 status text NOT NULL DEFAULT 'active' CHECK(status IN('active','revoked')),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),revoked_at timestamptz,revoke_request_id uuid,
 CHECK((status='active')=(revoked_at IS NULL)),
 CHECK(reporting_end>reporting_start AND reporting_end-reporting_start<=3660),
 CHECK(history_start<=reporting_start AND history_end>=reporting_end AND history_end-history_start BETWEEN 1 AND 3660),
 UNIQUE(tenant_id,authorizer_id,request_id),UNIQUE(tenant_id,id)
);
CREATE INDEX analytics_job_grants_dataset ON app.analytics_job_grants USING gin(dataset_ids);
CREATE INDEX analytics_job_grants_workspace ON app.analytics_job_grants USING gin(workspace_ids);
CREATE INDEX analytics_job_grants_principal ON app.analytics_job_grants(principal_id,status,id);
CREATE TABLE app.analytics_jobs(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),tenant_id uuid NOT NULL,grant_id uuid NOT NULL,principal_id uuid NOT NULL,
 attempt_id uuid NOT NULL,policy_key text NOT NULL CHECK(policy_key~'^[a-f0-9]{64}$'),
 expected_generation text NOT NULL CHECK(expected_generation~'^[a-f0-9]{64}$'),
 evaluated_at timestamptz NOT NULL DEFAULT clock_timestamp(),reporting_date date,
 status text NOT NULL DEFAULT 'pending' CHECK(status IN('pending','running','completed','superseded')),
 claim_id uuid,lease_until timestamptz,revision text CHECK(revision~'^[a-f0-9]{64}$'),completed_at timestamptz,
 failure_code text CHECK(failure_code IN('scope_denied','retry_exhausted')),
 CHECK(failure_code IS NULL OR(status='superseded' AND revision IS NULL AND completed_at IS NULL AND claim_id IS NOT NULL)),
 CHECK(status<>'running' OR(claim_id IS NOT NULL AND lease_until IS NOT NULL)),
 FOREIGN KEY(tenant_id,grant_id) REFERENCES app.analytics_job_grants(tenant_id,id) ON DELETE CASCADE,
 FOREIGN KEY(principal_id) REFERENCES worker.analytics_principals(id) ON DELETE CASCADE,
 UNIQUE(grant_id,attempt_id),UNIQUE(tenant_id,id)
);
CREATE INDEX analytics_jobs_grant_generation ON app.analytics_jobs(grant_id,expected_generation,status,id);
CREATE TABLE worker.analytics_job_discovery(
 principal_id uuid NOT NULL REFERENCES worker.analytics_principals(id) ON DELETE CASCADE,
 channel text NOT NULL CHECK(channel IN('candidates','pending')),
 last_grant_id uuid REFERENCES app.analytics_job_grants(id) ON DELETE CASCADE,
 last_job_id uuid REFERENCES app.analytics_jobs(id) ON DELETE CASCADE,
 PRIMARY KEY(principal_id,channel),
 CHECK((channel='candidates' AND last_grant_id IS NOT NULL AND last_job_id IS NULL)
  OR(channel='pending' AND last_job_id IS NOT NULL AND last_grant_id IS NULL))
);
CREATE TABLE worker.analytics_job_contexts(
 backend_id integer NOT NULL,transaction_id bigint NOT NULL,job_id uuid NOT NULL REFERENCES app.analytics_jobs(id) ON DELETE CASCADE,
 claim_id uuid NOT NULL,descriptor jsonb NOT NULL,PRIMARY KEY(backend_id,transaction_id)
);
"""

AUTHORITY_SQL = r"""
CREATE FUNCTION worker.analytics_principal_version() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF ROW(NEW.id,NEW.db_role) IS DISTINCT FROM ROW(OLD.id,OLD.db_role) THEN RAISE EXCEPTION 'Immutable service principal' USING ERRCODE='23514';END IF;
 NEW.generation=OLD.generation+1;RETURN NEW;
END $$;
CREATE TRIGGER analytics_principal_version BEFORE UPDATE ON worker.analytics_principals FOR EACH ROW EXECUTE FUNCTION worker.analytics_principal_version();
CREATE FUNCTION worker.analytics_job_environment() RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF NOT EXISTS(SELECT 1 FROM infra.environment_guard WHERE singleton AND data_mode='synthetic' AND environment IN('development','review'))
 THEN RAISE EXCEPTION 'Synthetic analytics only' USING ERRCODE='42501';END IF;
END $$;
CREATE FUNCTION worker.analytics_service_principal(p_principal uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 PERFORM worker.analytics_job_environment();
 IF session_user<>'fincopilot_analytics' OR NOT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=session_user AND NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication AND NOT rolbypassrls AND NOT rolinherit)
  OR pg_has_role(session_user,'fincopilot_app','MEMBER') OR pg_has_role(session_user,'fincopilot_migrator','MEMBER')
 THEN RAISE EXCEPTION 'Analytics service authority required' USING ERRCODE='42501';END IF;
 PERFORM 1 FROM worker.analytics_principals WHERE id=p_principal AND db_role=session_user AND status='active';
 IF NOT FOUND THEN RAISE EXCEPTION 'Analytics principal denied' USING ERRCODE='42501';END IF;
END $$;

CREATE FUNCTION worker.analytics_job_rights(p_tenant uuid,p_owner uuid,p_workspaces uuid[],p_accounts uuid[],p_principal uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE t record;m record;w record;o record;c record;
 a record;connection record;namespace record;l record;
 principal worker.analytics_principals;configuration app.analytics_invalidation_configuration;
 selected uuid;rights_accounts uuid[];eligible_bindings uuid[];roots jsonb='[]';sources jsonb='[]';provider_roots jsonb;authority text;scope jsonb;value jsonb;
BEGIN
 PERFORM worker.analytics_job_environment();
 IF p_tenant IS NULL OR p_owner IS NULL OR p_principal IS NULL OR p_workspaces IS NULL
  OR cardinality(p_workspaces) NOT BETWEEN 1 AND 100 OR array_ndims(p_workspaces) IS DISTINCT FROM 1 OR array_position(p_workspaces,NULL) IS NOT NULL
  OR p_accounts IS NULL OR cardinality(p_accounts) NOT BETWEEN 1 AND 25 OR array_ndims(p_accounts) IS DISTINCT FROM 1 OR array_position(p_accounts,NULL) IS NOT NULL
  OR(SELECT count(DISTINCT x) FROM unnest(p_workspaces) x)<>cardinality(p_workspaces)
  OR(SELECT count(DISTINCT x) FROM unnest(p_accounts) x)<>cardinality(p_accounts)
 THEN RAISE EXCEPTION 'Invalid analytics grant scope' USING ERRCODE='23514';END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 SELECT * INTO principal FROM worker.analytics_principals WHERE id=p_principal AND status='active' AND db_role='fincopilot_analytics' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Analytics principal denied' USING ERRCODE='42501';END IF;
 SELECT id,version INTO t FROM app.tenants WHERE id=p_tenant AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Analytics tenant denied' USING ERRCODE='42501';END IF;
 SELECT version,role INTO m FROM app.tenant_memberships WHERE tenant_id=p_tenant AND user_id=p_owner AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Analytics authorizer denied' USING ERRCODE='42501';END IF;
 scope=jsonb_build_object('tenant_id',t.id,'tenant_version',t.version,'membership_version',m.version,'role',m.role);
 FOR selected IN SELECT x FROM unnest(p_workspaces) x ORDER BY x LOOP
  SELECT version,event_generation INTO w FROM app.workspaces WHERE tenant_id=p_tenant AND id=selected AND owner_user_id=p_owner FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics Owner denied' USING ERRCODE='42501';END IF;
  SELECT id,disclosure_version INTO o FROM app.memberships WHERE tenant_id=p_tenant AND workspace_id=selected AND user_id=p_owner AND role='Owner' FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics Owner denied' USING ERRCODE='42501';END IF;
  SELECT id,revision INTO c FROM app.consents WHERE tenant_id=p_tenant AND workspace_id=selected AND grantor_user_id=p_owner
   AND purpose='financial_data' AND policy_version='phase0-synthetic-v1' AND revoked_at IS NULL FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics consent denied' USING ERRCODE='42501';END IF;
  roots=roots||jsonb_build_array(jsonb_build_array(selected,w.version,w.event_generation,o.id,o.disclosure_version,c.id,c.revision));
 END LOOP;
 authority=encode(sha256(convert_to(jsonb_build_array(p_owner,scope,roots)::text,'UTF8')),'hex');
 IF EXISTS(SELECT 1 FROM app.balance_source_choices choice WHERE choice.tenant_id=p_tenant AND choice.account_id=ANY(p_accounts)
  AND choice.revision=(SELECT max(last.revision) FROM app.balance_source_choices last WHERE last.tenant_id=choice.tenant_id AND last.account_id=choice.account_id)
  AND choice.source_account_id<>choice.account_id AND NOT EXISTS(SELECT 1 FROM app.reconciliation_account_links link
   WHERE link.tenant_id=choice.tenant_id AND link.account_id=choice.source_account_id AND link.canonical_account_id=choice.account_id
    AND link.binding_id=choice.binding_id AND link.canonical_binding_id=choice.canonical_binding_id))
 THEN RAISE EXCEPTION 'Verified canonical balance source required' USING ERRCODE='42501';END IF;
 SELECT array_agg(DISTINCT id ORDER BY id) INTO rights_accounts FROM(
  SELECT unnest(p_accounts) AS id UNION SELECT choice.source_account_id FROM app.balance_source_choices choice
   WHERE choice.tenant_id=p_tenant AND choice.account_id=ANY(p_accounts)
    AND choice.revision=(SELECT max(last.revision) FROM app.balance_source_choices last WHERE last.tenant_id=choice.tenant_id AND last.account_id=choice.account_id)
    AND(choice.source_account_id=choice.account_id OR EXISTS(SELECT 1 FROM app.reconciliation_account_links link WHERE link.tenant_id=choice.tenant_id AND link.account_id=choice.source_account_id AND link.canonical_account_id=choice.account_id AND link.binding_id=choice.binding_id AND link.canonical_binding_id=choice.canonical_binding_id))
 ) bounded;
 FOR selected IN SELECT x FROM unnest(rights_accounts) x ORDER BY x LOOP
  SELECT id,created_at,connection_id,source_workspace_id INTO a FROM app.accounts WHERE tenant_id=p_tenant AND id=selected AND source_workspace_id=ANY(p_workspaces) FOR SHARE;
  IF NOT FOUND OR(a.id=ANY(p_accounts) AND EXISTS(SELECT 1 FROM app.reconciliation_account_links WHERE tenant_id=p_tenant AND account_id=a.id))
  THEN RAISE EXCEPTION 'Analytics account denied' USING ERRCODE='42501';END IF;
  SELECT id,created_at,provider_namespace_id,provider INTO connection FROM app.connections WHERE tenant_id=p_tenant AND id=a.connection_id AND workspace_id=a.source_workspace_id FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics source denied' USING ERRCODE='42501';END IF;
  SELECT id,event_generation INTO namespace FROM app.provider_namespaces WHERE tenant_id=p_tenant AND id=connection.provider_namespace_id AND status='active' AND environment IN('synthetic','sandbox') FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics source denied' USING ERRCODE='42501';END IF;
  SELECT generation,control,pending_attempt,source_authorization INTO l FROM app.connection_lifecycle WHERE tenant_id=p_tenant AND connection_id=connection.id FOR SHARE;
  IF FOUND AND(l.control<>'enabled' OR l.pending_attempt IS NOT NULL OR l.source_authorization IN('expired','revoked'))
  THEN RAISE EXCEPTION 'Analytics source unavailable' USING ERRCODE='42501';END IF;
  SELECT coalesce(array_agg(DISTINCT b.id ORDER BY b.id),'{}') INTO eligible_bindings FROM app.provider_source_bindings b
   WHERE b.tenant_id=p_tenant AND b.connection_id=connection.id AND(
    EXISTS(SELECT 1 FROM app.provider_route_revisions r WHERE r.tenant_id=p_tenant AND r.account_id=a.id
     AND r.revision=(SELECT max(last.revision) FROM app.provider_route_revisions last WHERE last.tenant_id=r.tenant_id AND last.account_id=r.account_id)
     AND b.id=ANY(ARRAY[r.binding_id,r.accounts_binding_id,r.balances_binding_id,r.transactions_binding_id,r.enrichment_binding_id]))
    OR(NOT EXISTS(SELECT 1 FROM app.provider_route_revisions r WHERE r.tenant_id=p_tenant AND r.account_id=a.id)
     AND b.status='verified' AND EXISTS(SELECT 1 FROM app.account_external_refs f WHERE f.tenant_id=p_tenant AND f.binding_id=b.id AND f.account_id=a.id)));
  IF cardinality(eligible_bindings)=0 AND(connection.provider NOT IN('mock','manual') OR EXISTS(SELECT 1 FROM app.account_external_refs WHERE tenant_id=p_tenant AND account_id=a.id))
  THEN RAISE EXCEPTION 'Analytics current source unavailable' USING ERRCODE='42501';END IF;
  PERFORM b.id FROM app.provider_source_bindings b WHERE b.tenant_id=p_tenant AND b.id=ANY(eligible_bindings) ORDER BY b.id FOR SHARE;
  PERFORM f.id FROM app.provider_profiles f WHERE f.tenant_id=p_tenant AND f.id IN(SELECT profile_id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=ANY(eligible_bindings)) ORDER BY f.id FOR SHARE;
  PERFORM f.id FROM app.provider_configurations f WHERE f.tenant_id=p_tenant AND f.id IN(SELECT configuration_id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=ANY(eligible_bindings)) ORDER BY f.id FOR SHARE;
  SELECT coalesce(jsonb_agg(jsonb_build_array(b.id,b.generation,b.status,f.id,f.generation,f.status,cfg.id,cfg.generation,cfg.status) ORDER BY b.id),'[]') INTO provider_roots
   FROM app.provider_source_bindings b JOIN app.provider_profiles f ON(f.tenant_id,f.id)=(b.tenant_id,b.profile_id)
   JOIN app.provider_configurations cfg ON(cfg.tenant_id,cfg.id)=(b.tenant_id,b.configuration_id)
   WHERE b.tenant_id=p_tenant AND b.id=ANY(eligible_bindings);
  IF EXISTS(SELECT 1 FROM app.provider_source_bindings b JOIN app.provider_profiles f ON(f.tenant_id,f.id)=(b.tenant_id,b.profile_id)
   JOIN app.provider_configurations cfg ON(cfg.tenant_id,cfg.id)=(b.tenant_id,b.configuration_id)
   WHERE b.tenant_id=p_tenant AND b.id=ANY(eligible_bindings) AND(b.status<>'verified' OR f.status<>'active' OR f.authorized_user_id<>p_owner OR cfg.status<>'active'))
  THEN RAISE EXCEPTION 'Analytics source authorization denied' USING ERRCODE='42501';END IF;
  PERFORM ctx.id FROM app.provider_profile_contexts ctx WHERE ctx.tenant_id=p_tenant AND ctx.profile_id IN(SELECT profile_id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=ANY(eligible_bindings)) ORDER BY ctx.id FOR SHARE;
  PERFORM sc.context_id FROM app.provider_profile_scopes sc WHERE sc.tenant_id=p_tenant AND sc.workspace_id=a.source_workspace_id
   AND sc.context_id IN(SELECT id FROM app.provider_profile_contexts WHERE tenant_id=p_tenant AND profile_id IN(SELECT profile_id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=ANY(eligible_bindings))) ORDER BY sc.context_id FOR SHARE;
  IF EXISTS(SELECT 1 FROM app.provider_profile_contexts ctx WHERE ctx.tenant_id=p_tenant AND ctx.profile_id IN(SELECT profile_id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=ANY(eligible_bindings))
   AND(ctx.state<>'active' OR ctx.actor_user_id<>p_owner OR NOT EXISTS(SELECT 1 FROM app.provider_profile_scopes sc JOIN app.consents consent ON(consent.tenant_id,consent.id)=(sc.tenant_id,sc.consent_id)
    WHERE sc.tenant_id=p_tenant AND sc.context_id=ctx.id AND sc.workspace_id=a.source_workspace_id AND sc.actor_user_id=p_owner AND consent.grantor_user_id=p_owner
     AND consent.purpose='financial_data' AND consent.policy_version='phase0-synthetic-v1' AND consent.revoked_at IS NULL AND consent.revision=sc.consent_revision)))
  THEN RAISE EXCEPTION 'Analytics source scope denied' USING ERRCODE='42501';END IF;
  provider_roots=provider_roots||jsonb_build_array((SELECT coalesce(jsonb_agg(jsonb_build_array(ctx.id,ctx.generation,ctx.state,sc.workspace_id,sc.consent_id,sc.consent_revision) ORDER BY ctx.id),'[]')
   FROM app.provider_profile_contexts ctx LEFT JOIN app.provider_profile_scopes sc ON sc.tenant_id=ctx.tenant_id AND sc.context_id=ctx.id AND sc.workspace_id=a.source_workspace_id
   WHERE ctx.tenant_id=p_tenant AND ctx.profile_id IN(SELECT profile_id FROM app.provider_source_bindings WHERE tenant_id=p_tenant AND id=ANY(eligible_bindings))),
   (SELECT jsonb_build_array(r.revision,r.binding_id,r.accounts_binding_id,r.balances_binding_id,r.transactions_binding_id,r.enrichment_binding_id,r.enrichment_configuration_id,r.enrichment_mode) FROM app.provider_route_revisions r WHERE r.tenant_id=p_tenant AND r.account_id=a.id ORDER BY r.revision DESC LIMIT 1));
  sources=sources||jsonb_build_array(jsonb_build_array(a.id,a.created_at,a.source_workspace_id,a.connection_id,connection.created_at,namespace.id,namespace.event_generation,coalesce(l.generation,0),provider_roots));
 END LOOP;
 SELECT * INTO configuration FROM app.analytics_invalidation_configuration WHERE tenant_id=p_tenant FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Analytics configuration denied' USING ERRCODE='42501';END IF;
 value=scope||jsonb_build_object('subject_id',p_owner,'authority_revision',authority,'configuration_revision',configuration.revision,'restore_epoch',configuration.restore_epoch);
 RETURN value||jsonb_build_object('rights_revision',encode(sha256(convert_to(jsonb_build_array(authority,sources,principal.id,principal.generation,configuration.revision,configuration.restore_epoch)::text,'UTF8')),'hex'));
END $$;

CREATE FUNCTION worker.analytics_job_grant_current(p_principal uuid,p_grant uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE g app.analytics_job_grants;rights jsonb;
BEGIN
 PERFORM worker.analytics_service_principal(p_principal);
 SELECT * INTO g FROM app.analytics_job_grants WHERE id=p_grant AND principal_id=p_principal AND status='active';
 IF NOT FOUND THEN RAISE EXCEPTION 'Analytics enrollment denied' USING ERRCODE='42501';END IF;
 rights=worker.analytics_job_rights(g.tenant_id,g.authorizer_id,g.workspace_ids,g.account_ids,g.principal_id);
 PERFORM 1 FROM app.analytics_job_grants WHERE id=g.id AND status='active' FOR SHARE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Analytics enrollment denied' USING ERRCODE='42501';END IF;
 IF rights->>'rights_revision' IS DISTINCT FROM g.rights_revision THEN RAISE EXCEPTION 'Analytics enrollment changed' USING ERRCODE='42501';END IF;
 RETURN rights||jsonb_build_object('grant_id',g.id,'principal_id',g.principal_id,'authorizer_id',g.authorizer_id,
  'workspace_ids',g.workspace_ids,'account_ids',g.account_ids,'query',g.query,'reporting_start',g.reporting_start,'reporting_end',g.reporting_end,
  'history_start',g.history_start,'history_end',g.history_end,'currency',g.currency,'policy_key',g.policy_key,'policy_bounds',g.policy_bounds,'evaluated_plan_id',g.policy_bounds->'evaluated_plan_id');
END $$;

CREATE FUNCTION worker.analytics_job_generation(p_grant uuid) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE g app.analytics_job_grants;c app.analytics_invalidation_configuration;items jsonb;value jsonb;
BEGIN
 SELECT * INTO g FROM app.analytics_job_grants WHERE id=p_grant;
 IF NOT FOUND THEN RAISE EXCEPTION 'Analytics enrollment unavailable' USING ERRCODE='42501';END IF;
 SELECT * INTO c FROM app.analytics_invalidation_configuration WHERE tenant_id=g.tenant_id;
 SELECT jsonb_agg(jsonb_build_object('workspace_id',w.id,'revision',e.revision) ORDER BY w.id) INTO items
  FROM unnest(g.workspace_ids) w(id) JOIN app.analytics_invalidation_workspaces e ON e.tenant_id=g.tenant_id AND e.workspace_id=w.id;
 IF jsonb_array_length(items) IS DISTINCT FROM cardinality(g.workspace_ids) THEN RETURN NULL;END IF;
 value=jsonb_build_object('tenant_id',g.tenant_id,'actor_id',g.authorizer_id,'authority_revision',g.authority_revision,
  'configuration_revision',c.revision,'restore_epoch',c.restore_epoch,'workspaces',items);
 RETURN encode(sha256(convert_to(value::text,'UTF8')),'hex');
END $$;
"""


GUARD_SQL = r"""
CREATE FUNCTION worker.analytics_job_grant_immutable() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 -- Terminal publication touches this existing private row as an MVCC fence.
 -- Only a byte-for-byte active enrollment no-op is allowed; no immutable
 -- identity, scope, policy or authorization field can be changed by it.
 IF OLD.status='active' AND NEW IS NOT DISTINCT FROM OLD THEN RETURN NEW;END IF;
 IF (to_jsonb(NEW)-ARRAY['status','revoked_at','revoke_request_id']) IS DISTINCT FROM (to_jsonb(OLD)-ARRAY['status','revoked_at','revoke_request_id'])
  OR OLD.status<>'active' OR NEW.status<>'revoked' OR NEW.revoked_at IS NULL
 THEN RAISE EXCEPTION 'Immutable analytics enrollment' USING ERRCODE='23514';END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER analytics_job_grant_immutable BEFORE UPDATE ON app.analytics_job_grants FOR EACH ROW EXECUTE FUNCTION worker.analytics_job_grant_immutable();
CREATE FUNCTION worker.analytics_job_attempt_immutable() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 IF (to_jsonb(NEW)-ARRAY['status','claim_id','lease_until','revision','completed_at','failure_code']) IS DISTINCT FROM (to_jsonb(OLD)-ARRAY['status','claim_id','lease_until','revision','completed_at','failure_code'])
  OR OLD.status IN('completed','superseded')
  OR(OLD.status='pending' AND NEW.status NOT IN('running','superseded'))
  OR(OLD.status='running' AND NEW.status NOT IN('running','completed','superseded'))
 THEN RAISE EXCEPTION 'Immutable analytics attempt' USING ERRCODE='23514';END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER analytics_job_attempt_immutable BEFORE UPDATE ON app.analytics_jobs FOR EACH ROW EXECUTE FUNCTION worker.analytics_job_attempt_immutable();

CREATE FUNCTION worker.analytics_job_current() RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE context worker.analytics_job_contexts;j app.analytics_jobs;g app.analytics_job_grants;value jsonb;
BEGIN
 IF current_setting('transaction_isolation')<>'repeatable read' THEN RAISE EXCEPTION 'Verified analytics snapshot required' USING ERRCODE='42501';END IF;
 SELECT * INTO context FROM worker.analytics_job_contexts WHERE backend_id=pg_backend_pid() AND transaction_id=txid_current();
 IF NOT FOUND THEN RAISE EXCEPTION 'Verified analytics job required' USING ERRCODE='42501';END IF;
 SELECT * INTO j FROM app.analytics_jobs WHERE id=context.job_id;
 IF NOT FOUND THEN RAISE EXCEPTION 'Analytics job denied' USING ERRCODE='42501';END IF;
 PERFORM worker.analytics_service_principal(j.principal_id);
 SELECT * INTO g FROM app.analytics_job_grants WHERE id=j.grant_id AND principal_id=j.principal_id AND tenant_id=j.tenant_id AND status='active';
 IF NOT FOUND OR j.status<>'running' OR j.claim_id IS DISTINCT FROM context.claim_id OR j.lease_until IS NULL OR j.lease_until<=clock_timestamp()
 THEN RAISE EXCEPTION 'Analytics claim denied' USING ERRCODE='42501';END IF;
 IF EXISTS(SELECT 1 FROM app.analytics_jobs terminal WHERE terminal.grant_id=j.grant_id AND terminal.principal_id=j.principal_id
  AND terminal.id<>j.id AND terminal.expected_generation=j.expected_generation
  AND(terminal.status='completed' OR(terminal.status='superseded' AND terminal.failure_code IS NOT NULL)))
 THEN RAISE EXCEPTION 'Analytics generation already closed' USING ERRCODE='42501';END IF;
 -- Open holds all immutable rights roots, enrollment/principal and job locks
 -- through this actual transaction. No authorizer/tenant setting is consulted.
 IF context.descriptor->>'rights_revision' IS DISTINCT FROM g.rights_revision
  OR context.descriptor->>'policy_key' IS DISTINCT FROM j.policy_key
 THEN RAISE EXCEPTION 'Analytics authority changed' USING ERRCODE='42501';END IF;
 IF worker.analytics_job_generation(g.id) IS DISTINCT FROM j.expected_generation
 THEN RAISE EXCEPTION 'Analytics generation changed' USING ERRCODE='40001';END IF;
 value=context.descriptor||jsonb_build_object('job_id',j.id,'claim_id',j.claim_id,'principal_id',j.principal_id,
  'expected_generation',j.expected_generation,'evaluated_at',j.evaluated_at,'reporting_date',j.reporting_date);
 RETURN value;
END $$;

CREATE FUNCTION worker.analytics_job_ids(p jsonb) RETURNS uuid[] LANGUAGE plpgsql IMMUTABLE SET search_path=pg_catalog AS $$
BEGIN
 IF p IS NULL OR p='null'::jsonb THEN RETURN NULL;END IF;
 IF jsonb_typeof(p)<>'array' OR jsonb_array_length(p)>100 THEN RAISE EXCEPTION 'Invalid analytics selection' USING ERRCODE='23514';END IF;
 RETURN ARRAY(SELECT value::uuid FROM jsonb_array_elements_text(p));
END $$;
CREATE FUNCTION worker.analytics_job_check_workspaces(p_context jsonb,p_ids uuid[]) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF p_ids IS NOT NULL AND(NOT p_ids<@worker.analytics_job_ids(p_context->'workspace_ids') OR array_position(p_ids,NULL) IS NOT NULL)
 THEN RAISE EXCEPTION 'Analytics workspace denied' USING ERRCODE='42501';END IF;
END $$;
CREATE FUNCTION worker.analytics_job_check_accounts(p_context jsonb,p_ids uuid[]) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF p_ids IS NOT NULL AND(NOT p_ids<@worker.analytics_job_ids(p_context->'account_ids') OR array_position(p_ids,NULL) IS NOT NULL)
 THEN RAISE EXCEPTION 'Analytics account denied' USING ERRCODE='42501';END IF;
END $$;
CREATE FUNCTION worker.analytics_job_check_transactions(p_context jsonb,p_ids uuid[]) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE n integer;
BEGIN
 IF p_ids IS NULL THEN RETURN;END IF;
 IF cardinality(p_ids)>100 OR array_position(p_ids,NULL) IS NOT NULL THEN RAISE EXCEPTION 'Invalid analytics source selection' USING ERRCODE='23514';END IF;
 SELECT count(DISTINCT t.id) INTO n FROM app.transactions t JOIN app.transaction_versions v
  ON(v.tenant_id,v.transaction_id,v.revision)=(t.tenant_id,t.id,t.source_revision)
  WHERE t.tenant_id=(p_context->>'tenant_id')::uuid AND t.id=ANY(p_ids)
   AND t.account_id=ANY(worker.analytics_job_ids(p_context->'account_ids'))
   AND t.source_workspace_id=ANY(worker.analytics_job_ids(p_context->'workspace_ids'))
   AND v.transaction_date>=(p_context->>'history_start')::date AND v.transaction_date<(p_context->>'history_end')::date
   AND(p_context->>'currency' IS NULL OR v.currency=p_context->>'currency');
 IF n<>(SELECT count(DISTINCT x) FROM unnest(p_ids) x) THEN RAISE EXCEPTION 'Analytics source denied' USING ERRCODE='42501';END IF;
END $$;
CREATE FUNCTION worker.analytics_job_check_period(p_context jsonb,p_start date,p_end date) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF p_start IS NULL OR p_end IS NULL OR NOT EXISTS(SELECT 1 FROM jsonb_array_elements(p_context->'policy_bounds'->'periods') x
  WHERE(x->>'start')::date<=p_start AND(x->>'end_exclusive')::date>=p_end AND p_end>p_start)
 THEN RAISE EXCEPTION 'Analytics reporting period denied' USING ERRCODE='42501';END IF;
END $$;

CREATE FUNCTION worker.analytics_job_guard(p_operation text,p_arguments jsonb) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c jsonb;arguments jsonb;name text;key text;ids uuid[];identity uuid;source uuid;account uuid;workspace uuid;
 q jsonb;first date;last date;allowed jsonb;keys text[];r record;series record;insight record;requested_workspaces uuid[];
BEGIN
 c=worker.analytics_job_current();
 IF p_operation IS NULL OR jsonb_typeof(p_arguments) IS DISTINCT FROM 'object' OR octet_length(p_arguments::text)>65536
 THEN RAISE EXCEPTION 'Invalid analytics operation' USING ERRCODE='23514';END IF;
 IF p_operation='selection' THEN
  IF(p_arguments-ARRAY['query'])<>'{}'::jsonb THEN RAISE EXCEPTION 'Invalid analytics selection' USING ERRCODE='23514';END IF;
  q=p_arguments->'query';
  IF jsonb_typeof(q) IS DISTINCT FROM 'object' OR(q-ARRAY['view','workspace_ids','account_ids','start','end_exclusive','basis','currency','include_pending'])<>'{}'::jsonb
   OR q->>'view' IS NULL OR q->>'view' NOT IN('personal','household','business','unified')
   OR(c->>'currency' IS NOT NULL AND q->>'currency' IS DISTINCT FROM c->>'currency')
   OR(q->>'currency' IS NOT NULL AND q->>'currency' NOT IN('USD','EUR'))
   OR NOT EXISTS(SELECT 1 FROM jsonb_array_elements_text(c->'policy_bounds'->'bases') x WHERE x=q->>'basis')
   OR coalesce((q->>'include_pending')::boolean,false) AND NOT coalesce((c->'query'->>'include_pending')::boolean,false)
  THEN RAISE EXCEPTION 'Analytics query denied' USING ERRCODE='42501';END IF;
  ids=worker.analytics_job_ids(q->'workspace_ids');
  IF ids IS NULL OR cardinality(ids)=0 THEN RAISE EXCEPTION 'Analytics workspace denied' USING ERRCODE='42501';END IF;
  PERFORM worker.analytics_job_check_workspaces(c,ids);
  requested_workspaces=ids;
  -- A unified enrollment may use the canonical one-workspace kind projection;
  -- changing kind or widening a specific-kind enrollment is never permitted.
  IF(q->>'view' IS DISTINCT FROM c->'query'->>'view' AND c->'query'->>'view'<>'unified')
   OR(q->>'view'<>'unified' AND(cardinality(requested_workspaces)<>1 OR NOT EXISTS(
    SELECT 1 FROM app.workspaces selected_workspace WHERE selected_workspace.tenant_id=(c->>'tenant_id')::uuid
     AND selected_workspace.id=requested_workspaces[1] AND selected_workspace.type::text=q->>'view')))
  THEN RAISE EXCEPTION 'Analytics workspace kind denied' USING ERRCODE='42501';END IF;
  ids=worker.analytics_job_ids(q->'account_ids');
  IF ids IS NULL OR cardinality(ids)=0 OR cardinality(ids)<>(SELECT count(DISTINCT selected_id) FROM unnest(ids) selected_id)
  THEN RAISE EXCEPTION 'Explicit analytics accounts required' USING ERRCODE='42501';END IF;
  PERFORM worker.analytics_job_check_accounts(c,ids);
  -- Validate every explicit account, rather than filtering mixed currencies or
  -- accounts from other selected workspaces out of the resulting projection.
  IF EXISTS(SELECT 1 FROM unnest(ids) requested(id) LEFT JOIN app.accounts selected_account
   ON selected_account.tenant_id=(c->>'tenant_id')::uuid AND selected_account.id=requested.id
   WHERE selected_account.id IS NULL OR NOT selected_account.source_workspace_id=ANY(requested_workspaces)
    OR(q->>'currency' IS NOT NULL AND selected_account.currency::text IS DISTINCT FROM q->>'currency'))
  THEN RAISE EXCEPTION 'Analytics account projection denied' USING ERRCODE='42501';END IF;
  IF NOT EXISTS(SELECT 1 FROM jsonb_array_elements(c->'policy_bounds'->'periods') x WHERE x->>'start'=q->>'start' AND x->>'end_exclusive'=q->>'end_exclusive') THEN RAISE EXCEPTION 'Analytics reporting period denied' USING ERRCODE='42501';END IF;
  RETURN c;
 END IF;
 IF p_operation='direct.contribution_inputs' THEN
  IF NOT EXISTS(SELECT 1 FROM jsonb_array_elements(c->'policy_bounds'->'periods') x WHERE x->>'start'=p_arguments->>'p_start' AND x->>'end_exclusive'=p_arguments->>'p_end') THEN RAISE EXCEPTION 'Analytics reporting period denied' USING ERRCODE='42501';END IF;
  p_operation='function.contribution_inputs';
 END IF;
 IF left(p_operation,9)='function.' THEN
  name=substr(p_operation,10);
  allowed=FUNCTION_ARGUMENTS;
  IF NOT allowed ? name THEN RAISE EXCEPTION 'Analytics function denied' USING ERRCODE='42501';END IF;
  keys=ARRAY(SELECT jsonb_array_elements_text(allowed->name));
  IF(p_arguments-keys)<>'{}'::jsonb OR(SELECT count(*) FROM jsonb_object_keys(p_arguments))<>cardinality(keys)
  THEN RAISE EXCEPTION 'Invalid analytics function arguments' USING ERRCODE='23514';END IF;
  arguments=p_arguments;
  IF arguments ? 'p_tenant' AND(arguments->>'p_tenant')::uuid IS DISTINCT FROM(c->>'tenant_id')::uuid THEN RAISE EXCEPTION 'Analytics tenant denied' USING ERRCODE='42501';END IF;
  FOREACH key IN ARRAY ARRAY['p_ids','p_workspaces'] LOOP
   IF arguments ? key THEN PERFORM worker.analytics_job_check_workspaces(c,worker.analytics_job_ids(arguments->key));END IF;
  END LOOP;
  IF arguments->>'p_workspace' IS NOT NULL THEN PERFORM worker.analytics_job_check_workspaces(c,ARRAY[(arguments->>'p_workspace')::uuid]);END IF;
  IF arguments ? 'p_accounts' THEN PERFORM worker.analytics_job_check_accounts(c,worker.analytics_job_ids(arguments->'p_accounts'));END IF;
  IF arguments->>'p_account' IS NOT NULL THEN PERFORM worker.analytics_job_check_accounts(c,ARRAY[(arguments->>'p_account')::uuid]);END IF;
  IF arguments ? 'p_purpose' AND arguments->>'p_purpose' IS DISTINCT FROM 'financial_data' THEN RAISE EXCEPTION 'Analytics purpose denied' USING ERRCODE='42501';END IF;
  IF arguments->>'p_currency' IS NOT NULL AND c->>'currency' IS NOT NULL AND arguments->>'p_currency' IS DISTINCT FROM c->>'currency' THEN RAISE EXCEPTION 'Analytics currency denied' USING ERRCODE='42501';END IF;
  IF arguments ? 'p_start' THEN
   IF name IN('contribution_inputs','transfer_guard') THEN
    IF(arguments->>'p_start')::date<(c->>'history_start')::date OR(arguments->>'p_end')::date>(c->>'history_end')::date OR(arguments->>'p_end')::date<=(arguments->>'p_start')::date THEN RAISE EXCEPTION 'Analytics supporting period denied' USING ERRCODE='42501';END IF;
   ELSE PERFORM worker.analytics_job_check_period(c,(arguments->>'p_start')::date,(arguments->>'p_end')::date);END IF;
  END IF;
  FOREACH key IN ARRAY ARRAY['p_transactions','p_selected','p_output'] LOOP
   IF arguments ? key THEN PERFORM worker.analytics_job_check_transactions(c,worker.analytics_job_ids(arguments->key));END IF;
  END LOOP;
  FOREACH key IN ARRAY ARRAY['p_target','p_transaction'] LOOP
   IF arguments->>key IS NOT NULL THEN PERFORM worker.analytics_job_check_transactions(c,ARRAY[(arguments->>key)::uuid]);END IF;
  END LOOP;
  IF name='economic_snapshot' THEN PERFORM worker.analytics_job_check_transactions(c,ARRAY[(arguments->>'p_source')::uuid]);END IF;
  IF arguments->>'p_binding' IS NOT NULL AND NOT EXISTS(SELECT 1 FROM app.provider_source_bindings b JOIN app.accounts a ON(a.tenant_id,a.connection_id)=(b.tenant_id,b.connection_id)
   WHERE b.tenant_id=(c->>'tenant_id')::uuid AND b.id=(arguments->>'p_binding')::uuid AND a.id=ANY(worker.analytics_job_ids(c->'account_ids')))
  THEN RAISE EXCEPTION 'Analytics binding denied' USING ERRCODE='42501';END IF;
  IF name IN('insight_scope','insight_scope_pre_liquidity') THEN
   FOREACH identity IN ARRAY worker.analytics_job_ids(arguments->'p_accounts') LOOP
    PERFORM worker.analytics_job_check_balances(c,jsonb_build_object('operation','balance_observations','account',identity,'mode','latest'));
   END LOOP;
  END IF;
  IF name IN('insight_scope','insight_scope_pre_liquidity') AND EXISTS(SELECT 1 FROM app.planning_plans plan
   WHERE plan.tenant_id=(c->>'tenant_id')::uuid AND plan.workspace_id=ANY(worker.analytics_job_ids(arguments->'p_ids'))
    AND plan.account_ids<@worker.analytics_job_ids(arguments->'p_accounts')
    AND NOT EXISTS(SELECT 1 FROM jsonb_array_elements_text(c->'policy_bounds'->'plan_ids') allowed_id WHERE allowed_id::uuid=plan.id))
  THEN RAISE EXCEPTION 'Explicit supporting analytics plans required' USING ERRCODE='42501';END IF;
  IF name IN('contribution_batch_inputs','insight_scope','insight_scope_pre_liquidity','insight_put','insight_finish') AND NOT EXISTS(SELECT 1 FROM jsonb_array_elements(c->'policy_bounds'->'periods') x
   WHERE x->>'start'=arguments->>'p_start' AND x->>'end_exclusive'=arguments->>'p_end')
  THEN RAISE EXCEPTION 'Analytics reporting period denied' USING ERRCODE='42501';END IF;
  IF name='recurring_put' THEN
   IF NOT EXISTS(SELECT 1 FROM jsonb_array_elements(c->'policy_bounds'->'periods') period
    WHERE period->>'start'=arguments->'p_candidate'->'period'->>'start' AND period->>'end_exclusive'=arguments->'p_candidate'->'period'->>'end_exclusive')
   THEN RAISE EXCEPTION 'Analytics recurring publication period denied' USING ERRCODE='42501';END IF;
   SELECT existing.account_id,existing.workspace_id,existing.transaction_ids,existing.candidate->'period' AS period INTO series FROM app.recurring_series existing WHERE existing.tenant_id=(c->>'tenant_id')::uuid AND existing.key=arguments->'p_candidate'->>'key';
   IF FOUND THEN
    PERFORM worker.analytics_job_check_accounts(c,ARRAY[series.account_id]);PERFORM worker.analytics_job_check_workspaces(c,ARRAY[series.workspace_id]);
    PERFORM worker.analytics_job_check_transactions(c,series.transaction_ids);
    IF series.period->>'start' IS NULL OR series.period->>'end_exclusive' IS NULL
     OR(series.period->>'start')::date<(c->>'history_start')::date OR(series.period->>'end_exclusive')::date>(c->>'history_end')::date
    THEN RAISE EXCEPTION 'Analytics captured series period denied' USING ERRCODE='42501';END IF;
   END IF;
  END IF;
  IF name IN('lifecycle_require_acquisition','lifecycle_require_acquisition_pre_manual','lifecycle_source') THEN
   IF NOT EXISTS(SELECT 1 FROM app.accounts WHERE tenant_id=(c->>'tenant_id')::uuid AND id=ANY(worker.analytics_job_ids(c->'account_ids')) AND connection_id=(arguments->>'p_id')::uuid)
   THEN RAISE EXCEPTION 'Analytics connection denied' USING ERRCODE='42501';END IF;
  ELSIF name='reconciliation_current' THEN
   IF arguments->>'p_kind'='account' THEN PERFORM worker.analytics_job_check_accounts(c,ARRAY[(arguments->>'p_id')::uuid]);
   ELSIF arguments->>'p_kind'='transaction' THEN PERFORM worker.analytics_job_check_transactions(c,ARRAY[(arguments->>'p_id')::uuid]);
   ELSE RAISE EXCEPTION 'Analytics source kind denied' USING ERRCODE='42501';END IF;
  ELSIF name IN('economic_value','economic_read') THEN
   SELECT source_id,target_id INTO r FROM app.economic_relationships WHERE tenant_id=(c->>'tenant_id')::uuid AND id=(arguments->>'p_id')::uuid;
   IF NOT FOUND THEN RAISE EXCEPTION 'Analytics relationship denied' USING ERRCODE='42501';END IF;
   PERFORM worker.analytics_job_check_transactions(c,array_remove(ARRAY[r.source_id,r.target_id],NULL));
  ELSIF name='recurring_read' THEN
   SELECT account_id,workspace_id,transaction_ids,candidate->'period' AS period INTO series FROM app.recurring_series WHERE tenant_id=(c->>'tenant_id')::uuid AND id=(arguments->>'p_id')::uuid;
   IF NOT FOUND THEN RAISE EXCEPTION 'Analytics recurring evidence denied' USING ERRCODE='42501';END IF;
   PERFORM worker.analytics_job_check_accounts(c,ARRAY[series.account_id]);
   PERFORM worker.analytics_job_check_transactions(c,series.transaction_ids);
   IF series.period->>'start' IS NULL OR series.period->>'end_exclusive' IS NULL OR(series.period->>'start')::date<(c->>'history_start')::date OR(series.period->>'end_exclusive')::date>(c->>'history_end')::date THEN RAISE EXCEPTION 'Analytics captured series period denied' USING ERRCODE='42501';END IF;
  ELSIF name='insight_read' THEN
   SELECT account_ids,workspace_ids,period_start,period_end_exclusive INTO insight FROM app.insights WHERE tenant_id=(c->>'tenant_id')::uuid AND id=(arguments->>'p_id')::uuid;
   IF NOT FOUND THEN RAISE EXCEPTION 'Analytics insight denied' USING ERRCODE='42501';END IF;
   PERFORM worker.analytics_job_check_accounts(c,insight.account_ids);PERFORM worker.analytics_job_check_workspaces(c,insight.workspace_ids);
   PERFORM worker.analytics_job_check_period(c,insight.period_start,insight.period_end_exclusive);
  ELSIF name IN('planning_plan_read','planning_occurrence_read','planning_list') THEN
   identity=coalesce((arguments->>'p_plan')::uuid,(arguments->>'p_id')::uuid);
   IF name='planning_occurrence_read' THEN SELECT plan_id INTO identity FROM app.planning_occurrences WHERE tenant_id=(c->>'tenant_id')::uuid AND id=identity;END IF;
   IF identity IS NULL OR NOT EXISTS(SELECT 1 FROM jsonb_array_elements_text(c->'policy_bounds'->'plan_ids') x WHERE x::uuid=identity)
   THEN RAISE EXCEPTION 'Analytics plan denied' USING ERRCODE='42501';END IF;
   SELECT account_ids INTO ids FROM app.planning_plans WHERE tenant_id=(c->>'tenant_id')::uuid AND id=identity;
   IF NOT FOUND THEN RAISE EXCEPTION 'Analytics plan denied' USING ERRCODE='42501';END IF;
   PERFORM worker.analytics_job_check_accounts(c,ids);
  ELSIF arguments ? 'p_id' THEN PERFORM worker.analytics_job_check_transactions(c,ARRAY[(arguments->>'p_id')::uuid]);END IF;
  RETURN c;
 END IF;
 IF p_operation IN('automatic.recurring_record','automatic.insight_record') THEN
  IF(p_arguments-ARRAY['p_id','p_reason'])<>'{}'::jsonb OR p_arguments->>'p_reason' IS NULL OR(p_operation='automatic.recurring_record' AND p_arguments->>'p_reason' NOT IN('detected','reevaluated')) OR(p_operation='automatic.insight_record' AND p_arguments->>'p_reason' NOT IN('refreshed','generated','resolved'))
  THEN RAISE EXCEPTION 'Automatic analytics mutation denied' USING ERRCODE='42501';END IF;
  IF p_operation='automatic.recurring_record' THEN
   SELECT account_id INTO account FROM app.recurring_series WHERE tenant_id=(c->>'tenant_id')::uuid AND id=(p_arguments->>'p_id')::uuid;
   IF NOT FOUND THEN RAISE EXCEPTION 'Analytics recurring evidence denied' USING ERRCODE='42501';END IF;
   PERFORM worker.analytics_job_check_accounts(c,ARRAY[account]);
  ELSE
   SELECT account_ids,workspace_ids,period_start,period_end_exclusive INTO insight FROM app.insights WHERE tenant_id=(c->>'tenant_id')::uuid AND id=(p_arguments->>'p_id')::uuid;
   IF NOT FOUND THEN RAISE EXCEPTION 'Analytics insight denied' USING ERRCODE='42501';END IF;
   PERFORM worker.analytics_job_check_accounts(c,insight.account_ids);PERFORM worker.analytics_job_check_workspaces(c,insight.workspace_ids);
   PERFORM worker.analytics_job_check_period(c,insight.period_start,insight.period_end_exclusive);
  END IF;
  RETURN c;
 END IF;
 name=p_operation;allowed=READER_ARGUMENTS;
 IF NOT allowed ? name THEN RAISE EXCEPTION 'Analytics reader denied' USING ERRCODE='42501';END IF;
 keys=ARRAY(SELECT jsonb_array_elements_text(allowed->name));
 IF(p_arguments-keys)<>'{}'::jsonb OR(SELECT count(*) FROM jsonb_object_keys(p_arguments))<>cardinality(keys)
 THEN RAISE EXCEPTION 'Invalid analytics reader arguments' USING ERRCODE='23514';END IF;
 FOREACH key IN ARRAY ARRAY['workspaces'] LOOP
  IF p_arguments ? key THEN PERFORM worker.analytics_job_check_workspaces(c,worker.analytics_job_ids(p_arguments->key));END IF;
 END LOOP;
 IF name IN('workspace_scope','workspace_kinds','accounts') THEN PERFORM worker.analytics_job_check_workspaces(c,worker.analytics_job_ids(p_arguments->'ids'));END IF;
 FOREACH key IN ARRAY ARRAY['accounts','selected_accounts'] LOOP
  IF p_arguments ? key THEN PERFORM worker.analytics_job_check_accounts(c,worker.analytics_job_ids(p_arguments->key));END IF;
 END LOOP;
 IF name='cash_accounts' THEN PERFORM worker.analytics_job_check_accounts(c,worker.analytics_job_ids(p_arguments->'ids'));END IF;
 IF p_arguments->>'currency' IS NOT NULL AND c->>'currency' IS NOT NULL AND p_arguments->>'currency' IS DISTINCT FROM c->>'currency' THEN RAISE EXCEPTION 'Analytics currency denied' USING ERRCODE='42501';END IF;
 IF p_arguments->>'account' IS NOT NULL THEN PERFORM worker.analytics_job_check_accounts(c,ARRAY[(p_arguments->>'account')::uuid]);END IF;
 IF name='transaction_detail' THEN
  PERFORM worker.analytics_job_check_workspaces(c,worker.analytics_job_ids(p_arguments->'ids'));
  PERFORM worker.analytics_job_check_transactions(c,ARRAY[(p_arguments->>'id')::uuid]);
 ELSIF name='enrichment_metadata' THEN
  PERFORM worker.analytics_job_check_transactions(c,ARRAY[(p_arguments->>'target')::uuid]);
  IF NOT EXISTS(SELECT 1 FROM app.transactions WHERE tenant_id=(c->>'tenant_id')::uuid AND id=(p_arguments->>'target')::uuid AND source_revision=(p_arguments->>'revision')::integer)
  THEN RAISE EXCEPTION 'Analytics source revision changed' USING ERRCODE='40001';END IF;
 ELSIF name='owner_headers' THEN
  IF(p_arguments->>'limit')::integer NOT BETWEEN 1 AND 26 THEN RAISE EXCEPTION 'Analytics header bound exceeded' USING ERRCODE='23514';END IF;
 ELSIF name='balance_source_control' THEN
  source=(p_arguments->>'source')::uuid;
  IF NOT source=ANY(worker.analytics_job_ids(c->'account_ids')) AND NOT EXISTS(SELECT 1 FROM app.balance_source_choices b
   WHERE b.tenant_id=(c->>'tenant_id')::uuid AND b.account_id=ANY(worker.analytics_job_ids(c->'account_ids')) AND b.source_account_id=source)
  THEN RAISE EXCEPTION 'Analytics balance source denied' USING ERRCODE='42501';END IF;
 ELSIF name='balance_observations' THEN
  account=(p_arguments->>'account')::uuid;source=(p_arguments->>'source')::uuid;
  IF p_arguments->>'mode' NOT IN('latest','range','at_start','at_end') THEN RAISE EXCEPTION 'Analytics balance mode denied' USING ERRCODE='42501';END IF;
  IF source IS NOT NULL AND source<>account AND NOT EXISTS(SELECT 1 FROM app.balance_source_choices b
   WHERE b.tenant_id=(c->>'tenant_id')::uuid AND b.account_id=account AND b.source_account_id=source AND b.binding_id IS NOT DISTINCT FROM(p_arguments->>'binding')::uuid)
  THEN RAISE EXCEPTION 'Analytics balance source denied' USING ERRCODE='42501';END IF;
  IF p_arguments->>'start' IS NOT NULL AND((p_arguments->>'start')::timestamptz<((c->>'history_start')::date::timestamp AT TIME ZONE 'UTC')
   OR(p_arguments->>'start')::timestamptz>((c->>'history_end')::date::timestamp AT TIME ZONE 'UTC'))
   OR p_arguments->>'end' IS NOT NULL AND((p_arguments->>'end')::timestamptz<((c->>'history_start')::date::timestamp AT TIME ZONE 'UTC')
   OR(p_arguments->>'end')::timestamptz>((c->>'history_end')::date::timestamp AT TIME ZONE 'UTC'))
  THEN RAISE EXCEPTION 'Analytics balance period denied' USING ERRCODE='42501';END IF;
 ELSIF name='liquidity_observation_source' THEN
  IF NOT EXISTS(SELECT 1 FROM app.balance_snapshots b WHERE b.tenant_id=(c->>'tenant_id')::uuid AND b.id=(p_arguments->>'id')::uuid
   AND(b.account_id=(p_arguments->>'account')::uuid OR EXISTS(SELECT 1 FROM app.balance_source_choices x WHERE x.tenant_id=b.tenant_id
    AND x.account_id=(p_arguments->>'account')::uuid AND x.source_account_id=b.account_id AND x.binding_id=b.binding_id)))
  THEN RAISE EXCEPTION 'Analytics balance observation denied' USING ERRCODE='42501';END IF;
 END IF;
 IF name='quality_accounts' THEN
  FOR identity IN SELECT a.id FROM app.accounts a WHERE a.tenant_id=(c->>'tenant_id')::uuid
   AND a.source_workspace_id=ANY(worker.analytics_job_ids(p_arguments->'workspaces'))
   AND a.id=ANY(worker.analytics_job_ids(c->'account_ids'))
   AND(p_arguments->>'selected_accounts' IS NULL OR a.id=ANY(worker.analytics_job_ids(p_arguments->'selected_accounts')))
   AND(p_arguments->>'currency' IS NULL OR a.currency=p_arguments->>'currency') ORDER BY a.id LIMIT 26 LOOP
   PERFORM worker.analytics_job_check_balances(c,jsonb_build_object('operation','balance_observations','account',identity,'mode','latest'));
  END LOOP;
 END IF;
 IF name IN('balance_observations','balance_choice','balance_route','balance_source_control','liquidity_observation_source') THEN PERFORM worker.analytics_job_check_balances(c,p_arguments||jsonb_build_object('operation',name));END IF;
 RETURN c;
END $$;
"""


JOBS_SQL = r"""
CREATE FUNCTION app.analytics_job_authorize(p_principal uuid,p_query jsonb,p_first date,p_last date,p_policy text,p_request uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE tenant uuid;owner uuid;query jsonb;bounds jsonb;rights jsonb;g app.analytics_job_grants;workspaces uuid[];accounts uuid[];period jsonb;
BEGIN
 PERFORM worker.analytics_job_environment();
 IF session_user<>'fincopilot_app' THEN RAISE EXCEPTION 'Current Owner required' USING ERRCODE='42501';END IF;
 tenant=app.current_tenant_id();owner=app.tenant_actor_id();
 query=coalesce(p_query->'query',p_query);bounds=p_query->'policy_bounds';
 IF jsonb_typeof(query) IS DISTINCT FROM 'object' OR NOT(query ?& ARRAY['view','workspace_ids','account_ids','start','end_exclusive','basis','currency','include_pending']) OR jsonb_typeof(query->'include_pending') IS DISTINCT FROM 'boolean' OR(query-ARRAY['view','workspace_ids','account_ids','start','end_exclusive','basis','currency','include_pending'])<>'{}'::jsonb
  OR query->>'basis' IS DISTINCT FROM 'account_activity' OR query->>'view' NOT IN('personal','household','business','unified')
  OR p_policy IS NULL OR p_policy!~'^[a-f0-9]{64}$' OR p_request IS NULL OR p_first IS NULL OR p_last IS NULL
  OR(query->>'end_exclusive')::date<=(query->>'start')::date OR(query->>'end_exclusive')::date-(query->>'start')::date>3660
  OR p_first>(query->>'start')::date OR p_last<(query->>'end_exclusive')::date OR p_last-p_first NOT BETWEEN 1 AND 3660
 THEN RAISE EXCEPTION 'Invalid analytics enrollment' USING ERRCODE='23514';END IF;
 workspaces=worker.analytics_job_ids(query->'workspace_ids');accounts=worker.analytics_job_ids(query->'account_ids');
 IF bounds IS NULL THEN bounds=jsonb_build_object('periods',jsonb_build_array(jsonb_build_object('start',query->>'start','end_exclusive',query->>'end_exclusive')),'plan_ids','[]'::jsonb,'bases',jsonb_build_array('account_activity'),'evaluated_plan_id',NULL);END IF;
 IF jsonb_typeof(bounds) IS DISTINCT FROM 'object' OR(bounds-ARRAY['periods','plan_ids','bases','evaluated_plan_id'])<>'{}'::jsonb
  OR jsonb_typeof(bounds->'periods') IS DISTINCT FROM 'array' OR jsonb_array_length(bounds->'periods') NOT BETWEEN 1 AND 3
  OR jsonb_typeof(bounds->'plan_ids') IS DISTINCT FROM 'array' OR jsonb_array_length(bounds->'plan_ids')>25
  OR jsonb_typeof(bounds->'bases') IS DISTINCT FROM 'array' OR jsonb_array_length(bounds->'bases') NOT BETWEEN 1 AND 2
  OR EXISTS(SELECT 1 FROM jsonb_array_elements_text(bounds->'bases') x WHERE x NOT IN('account_activity','cash_movement'))
  OR NOT(bounds->'bases' ? 'account_activity')
 THEN RAISE EXCEPTION 'Invalid analytics policy bounds' USING ERRCODE='23514';END IF;
 FOR period IN SELECT value FROM jsonb_array_elements(bounds->'periods') LOOP
  IF jsonb_typeof(period) IS DISTINCT FROM 'object' OR NOT(period ?& ARRAY['start','end_exclusive']) OR(period-ARRAY['start','end_exclusive'])<>'{}'::jsonb
   OR(period->>'start')::date<p_first OR(period->>'end_exclusive')::date>p_last
   OR(period->>'end_exclusive')::date<=(period->>'start')::date
  THEN RAISE EXCEPTION 'Invalid analytics policy period' USING ERRCODE='23514';END IF;
 END LOOP;
 IF NOT EXISTS(SELECT 1 FROM jsonb_array_elements(bounds->'periods') x WHERE x->>'start'=query->>'start' AND x->>'end_exclusive'=query->>'end_exclusive')
 THEN RAISE EXCEPTION 'Missing analytics reporting period' USING ERRCODE='23514';END IF;
 rights=worker.analytics_job_rights(tenant,owner,workspaces,accounts,p_principal);
 IF query->>'currency' IS NOT NULL AND(query->>'currency' NOT IN('USD','EUR') OR EXISTS(SELECT 1 FROM app.accounts enrolled_account WHERE enrolled_account.tenant_id=tenant AND enrolled_account.id=ANY(accounts) AND enrolled_account.currency<>query->>'currency'))
 THEN RAISE EXCEPTION 'Invalid analytics currency' USING ERRCODE='23514';END IF;
 IF query->>'view'<>'unified' AND(cardinality(workspaces)<>1 OR EXISTS(SELECT 1 FROM app.workspaces enrolled_workspace WHERE enrolled_workspace.tenant_id=tenant AND enrolled_workspace.id=ANY(workspaces) AND enrolled_workspace.type::text<>query->>'view'))
 THEN RAISE EXCEPTION 'Invalid analytics view' USING ERRCODE='23514';END IF;
 IF bounds->>'evaluated_plan_id' IS NOT NULL AND NOT EXISTS(SELECT 1 FROM jsonb_array_elements_text(bounds->'plan_ids') x WHERE x::uuid=(bounds->>'evaluated_plan_id')::uuid) THEN RAISE EXCEPTION 'Analytics evaluated plan denied' USING ERRCODE='42501';END IF;
 IF EXISTS(SELECT 1 FROM jsonb_array_elements_text(bounds->'plan_ids') x WHERE NOT EXISTS(SELECT 1 FROM app.planning_plans p
  WHERE p.tenant_id=tenant AND p.id=x::uuid AND p.workspace_id=ANY(workspaces) AND p.owner_id=owner AND p.account_ids<@accounts))
 THEN RAISE EXCEPTION 'Analytics plan denied' USING ERRCODE='42501';END IF;
 SELECT * INTO g FROM app.analytics_job_grants WHERE tenant_id=tenant AND authorizer_id=owner AND request_id=p_request;
 IF FOUND THEN
  IF g.principal_id<>p_principal OR g.query<>query OR g.policy_bounds<>bounds OR g.history_start<>p_first OR g.history_end<>p_last OR g.policy_key<>p_policy OR g.status<>'active' OR g.rights_revision<>rights->>'rights_revision'
  THEN RAISE EXCEPTION 'Analytics enrollment request changed' USING ERRCODE='40001';END IF;
 ELSE
  INSERT INTO app.analytics_job_grants(tenant_id,authorizer_id,principal_id,request_id,query,dataset_ids,policy_bounds,workspace_ids,account_ids,reporting_start,reporting_end,history_start,history_end,currency,policy_key,rights_revision,authority_revision)
   VALUES(tenant,owner,p_principal,p_request,query,ARRAY(SELECT DISTINCT r.dataset_id FROM app.demo_resources r JOIN app.accounts a ON(a.tenant_id,a.connection_id)=(r.tenant_id,r.connection_id) WHERE a.tenant_id=tenant AND a.id=ANY(accounts)),bounds,workspaces,accounts,(query->>'start')::date,(query->>'end_exclusive')::date,p_first,p_last,query->>'currency',p_policy,rights->>'rights_revision',rights->>'authority_revision') RETURNING * INTO g;
 END IF;
 RETURN jsonb_build_object('principal_id',g.principal_id,'grant_id',g.id,'tenant_id',g.tenant_id,'authorizer_id',g.authorizer_id,'query',g.query,
  'history_start',g.history_start,'history_end',g.history_end,'policy_key',g.policy_key,'rights_revision',g.rights_revision,'status',g.status);
END $$;

CREATE FUNCTION app.analytics_job_revoke(p_grant uuid,p_request uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE g app.analytics_job_grants;tenant uuid;
BEGIN
 IF session_user<>'fincopilot_app' OR p_request IS NULL THEN RAISE EXCEPTION 'Current Owner required' USING ERRCODE='42501';END IF;
 tenant=app.current_tenant_id();PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||tenant::text,0));
 PERFORM * FROM app.verify_tenant(tenant);
 SELECT * INTO g FROM app.analytics_job_grants WHERE id=p_grant AND tenant_id=tenant AND authorizer_id=app.tenant_actor_id() FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Analytics enrollment denied' USING ERRCODE='42501';END IF;
 IF g.status='active' THEN UPDATE app.analytics_job_grants SET status='revoked',revoked_at=clock_timestamp(),revoke_request_id=p_request WHERE id=g.id RETURNING * INTO g;
 ELSIF g.revoke_request_id IS DISTINCT FROM p_request THEN RAISE EXCEPTION 'Analytics revocation request changed' USING ERRCODE='40001';END IF;
 RETURN jsonb_build_object('principal_id',g.principal_id,'grant_id',g.id,'tenant_id',g.tenant_id,'authorizer_id',g.authorizer_id,'query',g.query,
  'history_start',g.history_start,'history_end',g.history_end,'policy_key',g.policy_key,'rights_revision',g.rights_revision,'status',g.status);
END $$;
"""


JOBS_SQL += r"""
CREATE FUNCTION worker.analytics_job_schedule(p_principal uuid,p_grant uuid,p_attempt uuid,p_policy text,p_reporting date) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE current jsonb;j app.analytics_jobs;terminal app.analytics_jobs;generation text;
BEGIN
 current=worker.analytics_job_grant_current(p_principal,p_grant);
 IF p_attempt IS NULL OR p_policy IS DISTINCT FROM current->>'policy_key' THEN RAISE EXCEPTION 'Analytics policy denied' USING ERRCODE='42501';END IF;
 generation=worker.analytics_job_generation(p_grant);
 IF generation IS NULL THEN RAISE EXCEPTION 'Analytics generation unavailable' USING ERRCODE='40001';END IF;
 -- Reporting date is a trusted policy anchor, not an expansion of bank-history
 -- authorization. It may equal/follow the observation window; retries retain it.
 SELECT * INTO j FROM app.analytics_jobs WHERE grant_id=p_grant AND attempt_id=p_attempt FOR UPDATE;
 IF FOUND THEN
  IF j.policy_key<>p_policy OR j.reporting_date IS DISTINCT FROM p_reporting OR j.principal_id<>p_principal THEN RAISE EXCEPTION 'Analytics attempt changed' USING ERRCODE='40001';END IF;
 ELSE
  generation=worker.analytics_job_generation(p_grant);
  IF generation IS NULL THEN RAISE EXCEPTION 'Analytics generation unavailable' USING ERRCODE='40001';END IF;
  -- A completed/terminal current generation is a scope checkpoint, not a
  -- caller-attempt checkpoint. A different retry UUID cannot reopen it.
  SELECT * INTO j FROM app.analytics_jobs WHERE grant_id=p_grant AND principal_id=p_principal
   AND expected_generation=generation AND(status='completed' OR(status='superseded' AND failure_code IS NOT NULL)) ORDER BY id LIMIT 1 FOR UPDATE;
  IF NOT FOUND THEN
   INSERT INTO app.analytics_jobs(tenant_id,grant_id,principal_id,attempt_id,policy_key,expected_generation,reporting_date)
    VALUES((current->>'tenant_id')::uuid,p_grant,p_principal,p_attempt,p_policy,generation,p_reporting) RETURNING * INTO j;
  END IF;
 END IF;
 IF j.status IN('pending','running') AND j.expected_generation=generation THEN
  SELECT * INTO terminal FROM app.analytics_jobs WHERE grant_id=p_grant AND principal_id=p_principal
   AND expected_generation=generation AND(status='completed' OR(status='superseded' AND failure_code IS NOT NULL)) ORDER BY id LIMIT 1 FOR UPDATE;
  IF FOUND THEN j=terminal;END IF;
 END IF;
 RETURN jsonb_build_object('principal_id',j.principal_id,'grant_id',j.grant_id,'job_id',j.id,'attempt_id',j.attempt_id,'policy_key',j.policy_key,
  'expected_generation',j.expected_generation,'evaluated_at',j.evaluated_at,'reporting_date',j.reporting_date,'status',j.status);
END $$;
"""


JOBS_SQL += r"""
CREATE FUNCTION worker.analytics_job_claim(p_principal uuid,p_grant uuid,p_job uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE current jsonb;j app.analytics_jobs;status text;
BEGIN
 current=worker.analytics_job_grant_current(p_principal,p_grant);
 SELECT * INTO j FROM app.analytics_jobs WHERE id=p_job AND grant_id=p_grant AND principal_id=p_principal FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Analytics job denied' USING ERRCODE='42501';END IF;
 IF j.expected_generation IS DISTINCT FROM worker.analytics_job_generation(p_grant) OR j.status='superseded'
  OR(j.status IN('pending','running') AND EXISTS(SELECT 1 FROM app.analytics_jobs terminal
   WHERE terminal.grant_id=p_grant AND terminal.principal_id=p_principal AND terminal.expected_generation=j.expected_generation
    AND(terminal.status='completed' OR(terminal.status='superseded' AND terminal.failure_code IS NOT NULL)))) THEN
  IF j.status IN('pending','running') THEN UPDATE app.analytics_jobs SET status='superseded',lease_until=NULL WHERE id=j.id RETURNING * INTO j;END IF;
  status='superseded';
 ELSIF j.status='completed' THEN status='duplicate';
 ELSE
  IF j.status='pending' OR j.lease_until IS NULL OR j.lease_until<=clock_timestamp() OR j.claim_id IS NULL THEN
   UPDATE app.analytics_jobs SET status='running',claim_id=gen_random_uuid(),lease_until=clock_timestamp()+interval '60 seconds' WHERE id=j.id RETURNING * INTO j;
  END IF;
  status='claimed';
 END IF;
 RETURN jsonb_build_object('principal_id',j.principal_id,'grant_id',j.grant_id,'job_id',j.id,'claim_id',coalesce(j.claim_id,j.id),
  'policy_key',j.policy_key,'expected_generation',j.expected_generation,'evaluated_at',j.evaluated_at,'reporting_date',j.reporting_date,'lease_until',j.lease_until,'status',status);
END $$;
"""


JOBS_SQL += r"""
CREATE FUNCTION worker.analytics_job_open(p_principal uuid,p_grant uuid,p_job uuid,p_claim uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE current jsonb;j app.analytics_jobs;descriptor jsonb;
BEGIN
 IF current_setting('transaction_isolation')<>'repeatable read' THEN RAISE EXCEPTION 'Verified analytics snapshot required' USING ERRCODE='42501';END IF;
 current=worker.analytics_job_grant_current(p_principal,p_grant);
 SELECT * INTO j FROM app.analytics_jobs WHERE id=p_job AND grant_id=p_grant AND principal_id=p_principal FOR UPDATE;
 IF NOT FOUND OR j.status<>'running' OR j.claim_id IS DISTINCT FROM p_claim OR j.lease_until IS NULL OR j.lease_until<=clock_timestamp()
 THEN RAISE EXCEPTION 'Analytics claim denied' USING ERRCODE='42501';END IF;
 IF EXISTS(SELECT 1 FROM app.analytics_jobs terminal WHERE terminal.grant_id=j.grant_id AND terminal.principal_id=j.principal_id
  AND terminal.id<>j.id AND terminal.expected_generation=j.expected_generation
  AND(terminal.status='completed' OR(terminal.status='superseded' AND terminal.failure_code IS NOT NULL)))
 THEN RAISE EXCEPTION 'Analytics generation already closed' USING ERRCODE='42501';END IF;
 IF j.expected_generation IS DISTINCT FROM worker.analytics_job_generation(p_grant)
 THEN RAISE EXCEPTION 'Analytics generation changed' USING ERRCODE='40001';END IF;
 -- A finite whole-account inventory cannot silently omit out-of-grant dates.
 IF EXISTS(SELECT 1 FROM app.transactions t JOIN app.transaction_versions v ON(v.tenant_id,v.transaction_id,v.revision)=(t.tenant_id,t.id,t.source_revision)
  WHERE t.tenant_id=j.tenant_id AND t.account_id=ANY(worker.analytics_job_ids(current->'account_ids'))
   AND(v.transaction_date<(current->>'history_start')::date OR v.transaction_date>=(current->>'history_end')::date))
 THEN RAISE EXCEPTION 'Explicit analytics supporting history required' USING ERRCODE='42501';END IF;
 descriptor=current||jsonb_build_object('job_id',j.id,'claim_id',j.claim_id,'principal_id',j.principal_id,
  'expected_generation',j.expected_generation,'evaluated_at',j.evaluated_at,'reporting_date',j.reporting_date);
 INSERT INTO worker.analytics_job_contexts(backend_id,transaction_id,job_id,claim_id,descriptor)
  VALUES(pg_backend_pid(),txid_current(),j.id,j.claim_id,descriptor);
 RETURN jsonb_build_object('tenant_id',current->'tenant_id','authorizer_id',current->'authorizer_id',
  'tenant_version',current->'tenant_version','membership_version',current->'membership_version','role',current->'role',
  'principal_id',j.principal_id,'grant_id',j.grant_id,'job_id',j.id,'claim_id',j.claim_id,
  'bounds',jsonb_build_object('query',current->'query','history_start',current->'history_start','history_end',current->'history_end',
   'policy_key',j.policy_key,'authority_revision',current->'authority_revision','expected_generation',j.expected_generation,'evaluated_at',j.evaluated_at,'reporting_date',j.reporting_date));
END $$;
CREATE FUNCTION worker.analytics_job_close() RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF session_user<>'fincopilot_analytics' THEN RAISE EXCEPTION 'Analytics service authority required' USING ERRCODE='42501';END IF;
 DELETE FROM worker.analytics_job_contexts WHERE backend_id=pg_backend_pid() AND transaction_id=txid_current();
END $$;
CREATE FUNCTION worker.analytics_job_complete(p_revision text) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE current jsonb;verified jsonb;j app.analytics_jobs;g app.analytics_job_grants;n integer;
BEGIN
 IF p_revision IS NULL OR p_revision!~'^[a-f0-9]{64}$' THEN RAISE EXCEPTION 'Invalid analytics rebuild revision' USING ERRCODE='23514';END IF;
 current=worker.analytics_job_current();
 verified=worker.analytics_job_grant_current((current->>'principal_id')::uuid,(current->>'grant_id')::uuid);
 SELECT * INTO g FROM app.analytics_job_grants WHERE id=(current->>'grant_id')::uuid;
 PERFORM workspace_id FROM app.analytics_invalidation_workspaces WHERE tenant_id=g.tenant_id AND workspace_id=ANY(g.workspace_ids) ORDER BY workspace_id FOR SHARE;
 GET DIAGNOSTICS n=ROW_COUNT;
 IF n<>cardinality(g.workspace_ids) OR worker.analytics_job_generation(g.id) IS DISTINCT FROM current->>'expected_generation'
 THEN RAISE EXCEPTION 'Analytics generation changed' USING ERRCODE='40001';END IF;
 -- Even a money-free rebuild closes this generation against a sibling RR
 -- snapshot acquired before the advisory-root wait. Its later FOR SHARE on
 -- this grant must serialize, rather than reuse a pre-terminal snapshot.
 UPDATE app.analytics_job_grants SET status=status WHERE id=g.id AND status='active';
 UPDATE app.analytics_jobs SET status='completed',revision=p_revision,completed_at=clock_timestamp(),lease_until=NULL
  WHERE id=(current->>'job_id')::uuid AND status='running' AND claim_id=(current->>'claim_id')::uuid AND lease_until>clock_timestamp() RETURNING * INTO j;
 IF NOT FOUND THEN RAISE EXCEPTION 'Analytics publication claim denied' USING ERRCODE='42501';END IF;
 RETURN jsonb_build_object('principal_id',j.principal_id,'grant_id',j.grant_id,'job_id',j.id,'claim_id',j.claim_id,
  'generation',j.expected_generation,'revision',j.revision,'status','completed','completed_at',j.completed_at);
END $$;
"""


JOBS_SQL += r"""
CREATE FUNCTION worker.analytics_job_candidates(p_principal uuid,p_limit integer) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE g app.analytics_job_grants;current jsonb;generation text;items jsonb='[]';after_id uuid;inspected uuid;page uuid[];selected_tenant uuid;
BEGIN
 PERFORM worker.analytics_service_principal(p_principal);
 IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 100 THEN RAISE EXCEPTION 'Invalid analytics scheduling bound' USING ERRCODE='23514';END IF;
 SELECT last_grant_id INTO after_id FROM worker.analytics_job_discovery WHERE principal_id=p_principal AND channel='candidates';
 -- Cyclic keyset advances every inspected grant, including unknown registry
 -- policies skipped by the trusted caller. No cursor lock precedes root locks.
 SELECT array_agg(id ORDER BY wrapped,id) INTO page FROM(
  SELECT selected.id,(selected.id<=coalesce(after_id,'00000000-0000-0000-0000-000000000000'::uuid)) AS wrapped
  FROM app.analytics_job_grants selected WHERE principal_id=p_principal AND status='active'
   AND NOT EXISTS(SELECT 1 FROM app.analytics_jobs j WHERE j.grant_id=selected.id
    AND(j.status='completed' OR(j.status='superseded' AND j.failure_code IS NOT NULL))
    AND j.expected_generation=worker.analytics_job_generation(selected.id))
  ORDER BY wrapped,selected.id LIMIT p_limit) bounded;
 -- Pages can wrap or span tenants. Acquire canonical roots in a stable order
 -- before inspecting them, never a cursor/registry update lock first.
 FOR selected_tenant IN SELECT DISTINCT tenant_id FROM app.analytics_job_grants WHERE id=ANY(page) ORDER BY tenant_id LOOP
  PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||selected_tenant::text,0));
 END LOOP;
 FOR g IN SELECT * FROM app.analytics_job_grants selected WHERE selected.id=ANY(page)
  ORDER BY(selected.id<=coalesce(after_id,'00000000-0000-0000-0000-000000000000'::uuid)),selected.id LOOP
  inspected=g.id;
  PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||g.tenant_id::text,0));
  BEGIN current=worker.analytics_job_grant_current(p_principal,g.id);
  EXCEPTION WHEN insufficient_privilege THEN
   UPDATE app.analytics_job_grants SET status='revoked',revoked_at=clock_timestamp() WHERE id=g.id AND status='active';CONTINUE;
  END;
  generation=worker.analytics_job_generation(g.id);
  IF generation IS NOT NULL THEN items=items||jsonb_build_array(jsonb_build_object('principal_id',p_principal,'grant_id',g.id,'policy_key',g.policy_key,'expected_generation',generation));END IF;
 END LOOP;
 IF inspected IS NOT NULL THEN
  INSERT INTO worker.analytics_job_discovery AS discovery(principal_id,channel,last_grant_id) VALUES(p_principal,'candidates',inspected)
   ON CONFLICT(principal_id,channel) DO UPDATE SET last_grant_id=EXCLUDED.last_grant_id WHERE discovery.last_grant_id IS NOT DISTINCT FROM after_id;
 END IF;
 RETURN items;
END $$;
CREATE FUNCTION worker.analytics_job_pending(p_principal uuid,p_limit integer) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE j app.analytics_jobs;items jsonb='[]';current jsonb;after_id uuid;inspected uuid;page uuid[];selected_tenant uuid;
BEGIN
 PERFORM worker.analytics_service_principal(p_principal);
 IF p_limit IS NULL OR p_limit NOT BETWEEN 1 AND 100 THEN RAISE EXCEPTION 'Invalid analytics scheduling bound' USING ERRCODE='23514';END IF;
 SELECT last_job_id INTO after_id FROM worker.analytics_job_discovery WHERE principal_id=p_principal AND channel='pending';
 -- Inactive grants and stale generations never consume the bounded page. Do
 -- not mutate/lock job rows before their canonical reconciliation roots.
 SELECT array_agg(id ORDER BY wrapped,id) INTO page FROM(
  SELECT selected.id,(selected.id<=coalesce(after_id,'00000000-0000-0000-0000-000000000000'::uuid)) AS wrapped
  FROM app.analytics_jobs selected JOIN app.analytics_job_grants g ON(g.tenant_id,g.id)=(selected.tenant_id,selected.grant_id)
  WHERE selected.principal_id=p_principal AND g.principal_id=p_principal AND g.status='active'
   AND(selected.status='pending' OR(selected.status='running' AND selected.lease_until<=clock_timestamp()))
   AND selected.expected_generation=worker.analytics_job_generation(g.id)
   AND NOT EXISTS(SELECT 1 FROM app.analytics_jobs terminal WHERE terminal.grant_id=selected.grant_id
    AND terminal.expected_generation=selected.expected_generation
    AND(terminal.status='completed' OR(terminal.status='superseded' AND terminal.failure_code IS NOT NULL)))
  ORDER BY wrapped,selected.id LIMIT p_limit) bounded;
 FOR selected_tenant IN SELECT DISTINCT tenant_id FROM app.analytics_jobs WHERE id=ANY(page) ORDER BY tenant_id LOOP
  PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||selected_tenant::text,0));
 END LOOP;
 FOR j IN SELECT * FROM app.analytics_jobs selected WHERE selected.id=ANY(page)
  ORDER BY(selected.id<=coalesce(after_id,'00000000-0000-0000-0000-000000000000'::uuid)),selected.id LOOP
  inspected=j.id;
  BEGIN current=worker.analytics_job_grant_current(p_principal,j.grant_id);
  EXCEPTION WHEN insufficient_privilege THEN
   UPDATE app.analytics_jobs SET status='superseded',lease_until=NULL WHERE id=j.id AND status IN('pending','running');CONTINUE;
  END;
  IF j.expected_generation IS DISTINCT FROM worker.analytics_job_generation(j.grant_id) THEN CONTINUE;END IF;
  items=items||jsonb_build_array(jsonb_build_object('principal_id',j.principal_id,'grant_id',j.grant_id,'job_id',j.id,'attempt_id',j.attempt_id,'policy_key',j.policy_key,
   'expected_generation',j.expected_generation,'evaluated_at',j.evaluated_at,'reporting_date',j.reporting_date,'status',j.status));
 END LOOP;
 IF inspected IS NOT NULL THEN
  INSERT INTO worker.analytics_job_discovery AS discovery(principal_id,channel,last_job_id) VALUES(p_principal,'pending',inspected)
   ON CONFLICT(principal_id,channel) DO UPDATE SET last_job_id=EXCLUDED.last_job_id WHERE discovery.last_job_id IS NOT DISTINCT FROM after_id;
 END IF;
 RETURN items;
END $$;
CREATE FUNCTION worker.analytics_job_fail(p_principal uuid,p_grant uuid,p_job uuid,p_claim uuid,p_code text) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE current jsonb;j app.analytics_jobs;generation text;
BEGIN
 current=worker.analytics_job_grant_current(p_principal,p_grant);
 IF p_code IS NULL OR p_code NOT IN('scope_denied','retry_exhausted') THEN RAISE EXCEPTION 'Invalid analytics failure reason' USING ERRCODE='23514';END IF;
 SELECT * INTO j FROM app.analytics_jobs WHERE id=p_job AND grant_id=p_grant AND principal_id=p_principal FOR UPDATE;
 IF NOT FOUND OR j.claim_id IS DISTINCT FROM p_claim OR p_claim IS NULL THEN RAISE EXCEPTION 'Analytics claim denied' USING ERRCODE='42501';END IF;
 generation=worker.analytics_job_generation(p_grant);
 IF j.expected_generation IS DISTINCT FROM generation THEN RAISE EXCEPTION 'Analytics generation changed' USING ERRCODE='40001';END IF;
 IF EXISTS(SELECT 1 FROM app.analytics_jobs terminal WHERE terminal.grant_id=j.grant_id AND terminal.principal_id=j.principal_id
  AND terminal.id<>j.id AND terminal.expected_generation=j.expected_generation
  AND(terminal.status='completed' OR(terminal.status='superseded' AND terminal.failure_code IS NOT NULL)))
 THEN RAISE EXCEPTION 'Analytics generation already closed' USING ERRCODE='42501';END IF;
 IF j.status='superseded' AND j.failure_code IS NOT NULL THEN
  IF j.failure_code<>p_code THEN RAISE EXCEPTION 'Analytics terminal reason changed' USING ERRCODE='40001';END IF;
 ELSE
  IF j.status<>'running' OR j.lease_until IS NULL OR j.lease_until<=clock_timestamp() THEN RAISE EXCEPTION 'Analytics publication claim denied' USING ERRCODE='42501';END IF;
  UPDATE app.analytics_job_grants SET status=status WHERE id=p_grant AND status='active';
  UPDATE app.analytics_jobs SET status='superseded',failure_code=p_code,lease_until=NULL WHERE id=j.id RETURNING * INTO j;
 END IF;
 RETURN jsonb_build_object('principal_id',j.principal_id,'grant_id',j.grant_id,'job_id',j.id,'claim_id',j.claim_id,
  'generation',j.expected_generation,'status','superseded','failure_code',j.failure_code);
END $$;
"""


RESTORE_HUMAN_GETTERS_SQL = r"""
CREATE OR REPLACE FUNCTION app.tenant_actor_id() RETURNS uuid LANGUAGE sql STABLE SECURITY INVOKER SET search_path=pg_catalog AS $$
 SELECT CASE WHEN session_user='fincopilot_analytics' THEN NULL
  WHEN current_setting('fincopilot.user_id',true) ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
  THEN current_setting('fincopilot.user_id',true)::uuid ELSE NULL END
$$;
CREATE OR REPLACE FUNCTION app.current_tenant_id() RETURNS uuid LANGUAGE sql STABLE SECURITY INVOKER SET search_path=pg_catalog AS $$
 SELECT CASE WHEN session_user='fincopilot_analytics' THEN NULL
  WHEN current_setting('fincopilot.tenant_id',true) ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
  THEN current_setting('fincopilot.tenant_id',true)::uuid ELSE NULL END
$$;
CREATE OR REPLACE FUNCTION app.authenticated_user_id() RETURNS uuid LANGUAGE sql STABLE SECURITY INVOKER SET search_path=pg_catalog AS $$
 SELECT CASE WHEN session_user='fincopilot_analytics' THEN NULL ELSE nullif(current_setting('fincopilot.user_id',true),'')::uuid END
$$;
"""
SUBJECT_SQL = (
    RESTORE_HUMAN_GETTERS_SQL
    + r"""
CREATE FUNCTION worker.analytics_job_subject_id() RETURNS uuid LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE value uuid;
BEGIN
 -- This private identity projection is not a financial authorization guard.
 -- Every closed operation still validates the full current job before reading
 -- or writing facts. Only genuine SQL-opened, backend/transaction-bound context
 -- supplies identity; caller GUCs and a prior transaction never do.
 IF session_user<>'fincopilot_analytics' OR current_setting('transaction_isolation')<>'repeatable read'
 THEN RAISE EXCEPTION 'Verified analytics identity required' USING ERRCODE='42501';END IF;
 SELECT (context.descriptor->>'subject_id')::uuid INTO value FROM worker.analytics_job_contexts context
  WHERE context.backend_id=pg_backend_pid() AND context.transaction_id=txid_current();
 IF NOT FOUND OR value IS NULL THEN RAISE EXCEPTION 'Verified analytics identity required' USING ERRCODE='42501';END IF;
 RETURN value;
END $$;
CREATE FUNCTION worker.analytics_job_tenant_id() RETURNS uuid LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE value uuid;
BEGIN
 -- This private identity projection is not a financial authorization guard.
 -- Every closed operation still validates the full current job before reading
 -- or writing facts. Only genuine SQL-opened, backend/transaction-bound context
 -- supplies identity; caller GUCs and a prior transaction never do.
 IF session_user<>'fincopilot_analytics' OR current_setting('transaction_isolation')<>'repeatable read'
 THEN RAISE EXCEPTION 'Verified analytics identity required' USING ERRCODE='42501';END IF;
 SELECT (context.descriptor->>'tenant_id')::uuid INTO value FROM worker.analytics_job_contexts context
  WHERE context.backend_id=pg_backend_pid() AND context.transaction_id=txid_current();
 IF NOT FOUND OR value IS NULL THEN RAISE EXCEPTION 'Verified analytics identity required' USING ERRCODE='42501';END IF;
 RETURN value;
END $$;
CREATE FUNCTION app.analytics_subject_id() RETURNS uuid LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF session_user='fincopilot_analytics' THEN RETURN worker.analytics_job_subject_id();END IF;
 RETURN app.tenant_actor_id();
END $$;
CREATE FUNCTION app.analytics_tenant_id() RETURNS uuid LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF session_user='fincopilot_analytics' THEN RETURN worker.analytics_job_tenant_id();END IF;
 RETURN app.current_tenant_id();
END $$;
CREATE FUNCTION app.analytics_verify_tenant(p_tenant uuid) RETURNS TABLE(tenant_id uuid,tenant_version integer,membership_version integer,role text)
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE value jsonb;
BEGIN
 IF session_user<>'fincopilot_analytics' THEN RETURN QUERY SELECT * FROM app.verify_tenant(p_tenant);RETURN;END IF;
 value=worker.analytics_job_current();
 IF p_tenant IS DISTINCT FROM(value->>'tenant_id')::uuid THEN RAISE EXCEPTION 'Analytics tenant denied' USING ERRCODE='42501';END IF;
 RETURN QUERY SELECT(value->>'tenant_id')::uuid,(value->>'tenant_version')::integer,(value->>'membership_version')::integer,value->>'role';
END $$;
"""
)


JOBS_SQL += r"""
CREATE FUNCTION worker.analytics_job_commit_guard(p_job uuid,p_principal uuid,p_claim uuid) RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE j app.analytics_jobs;g app.analytics_job_grants;current jsonb;n integer;
BEGIN
 -- Existing guarded operator restore may replay historical provenance before
 -- quarantine. It cannot grant a service context or publish a new service job.
 IF session_user IN('fincopilot_migrator','fincopilot_admin','postgres') THEN RETURN;END IF;
 PERFORM worker.analytics_service_principal(p_principal);
 SELECT * INTO j FROM app.analytics_jobs WHERE id=p_job AND principal_id=p_principal AND claim_id=p_claim AND status='completed' AND revision IS NOT NULL AND completed_at IS NOT NULL;
 IF NOT FOUND THEN RAISE EXCEPTION 'Automatic effects require completed analytics job' USING ERRCODE='23514';END IF;
 IF EXISTS(SELECT 1 FROM app.analytics_jobs terminal WHERE terminal.grant_id=j.grant_id AND terminal.principal_id=j.principal_id
  AND terminal.id<>j.id AND terminal.expected_generation=j.expected_generation
  AND(terminal.status='completed' OR(terminal.status='superseded' AND terminal.failure_code IS NOT NULL)))
 THEN RAISE EXCEPTION 'Analytics generation already closed' USING ERRCODE='23514';END IF;
 current=worker.analytics_job_grant_current(p_principal,j.grant_id);
 SELECT * INTO g FROM app.analytics_job_grants WHERE id=j.grant_id;
 PERFORM workspace_id FROM app.analytics_invalidation_workspaces WHERE tenant_id=g.tenant_id AND workspace_id=ANY(g.workspace_ids) ORDER BY workspace_id FOR SHARE;
 GET DIAGNOSTICS n=ROW_COUNT;
 IF n<>cardinality(g.workspace_ids) OR worker.analytics_job_generation(g.id) IS DISTINCT FROM j.expected_generation
 THEN RAISE EXCEPTION 'Automatic effects require current analytics generation' USING ERRCODE='23514';END IF;
END $$;
"""

PRIVACY_SQL = r"""
CREATE FUNCTION app.analytics_job_clear_workspace(p_tenant uuid,p_workspace uuid) RETURNS integer LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE removed integer;
BEGIN
 DELETE FROM app.analytics_jobs WHERE id IN(SELECT j.id FROM app.analytics_jobs j JOIN app.analytics_job_grants g ON(g.tenant_id,g.id)=(j.tenant_id,j.grant_id)
  WHERE g.tenant_id=p_tenant AND g.workspace_ids @> ARRAY[p_workspace] ORDER BY j.id LIMIT 128);
 GET DIAGNOSTICS removed=ROW_COUNT;
 IF removed=0 THEN
  DELETE FROM app.analytics_job_grants WHERE id IN(SELECT id FROM app.analytics_job_grants WHERE tenant_id=p_tenant AND workspace_ids @> ARRAY[p_workspace] ORDER BY id LIMIT 128);
  GET DIAGNOSTICS removed=ROW_COUNT;
 END IF;
 RETURN removed;
END $$;
CREATE FUNCTION app.analytics_jobs_restore_quarantine() RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF session_user NOT IN('fincopilot_migrator','fincopilot_admin','postgres') THEN RAISE EXCEPTION 'Restore authority required' USING ERRCODE='42501';END IF;
 UPDATE app.analytics_job_grants SET status='revoked',revoked_at=clock_timestamp() WHERE status='active';
 UPDATE app.analytics_jobs SET status='superseded',lease_until=NULL WHERE status IN('pending','running');
 DELETE FROM worker.analytics_job_contexts;
 DELETE FROM worker.analytics_job_discovery;
END $$;
ALTER FUNCTION app.analytics_restore_quarantine() RENAME TO analytics_restore_quarantine_pre_jobs;
CREATE FUNCTION app.analytics_restore_quarantine() RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 PERFORM app.analytics_jobs_restore_quarantine();PERFORM app.analytics_restore_quarantine_pre_jobs();
END $$;
ALTER FUNCTION worker.privacy_erase(uuid,uuid,uuid,uuid) RENAME TO privacy_erase_pre_jobs;
CREATE FUNCTION worker.privacy_erase(p_principal uuid,p_tenant uuid,p_id uuid,p_claim uuid) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE claim jsonb;j app.privacy_jobs;removed integer;
BEGIN
 claim=worker.privacy_claim(p_principal,p_tenant,p_id,p_claim);IF claim ? 'terminal' THEN RETURN claim;END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||p_tenant::text,0));
 SELECT * INTO j FROM app.privacy_jobs WHERE tenant_id=p_tenant AND id=p_id FOR UPDATE;
 IF j.kind<>'delete' THEN RAISE EXCEPTION 'Privacy operation denied' USING ERRCODE='42501';END IF;
 IF NOT app.privacy_cross_scope(p_tenant,j.workspace_id) THEN
  removed=app.analytics_job_clear_workspace(p_tenant,j.workspace_id);
  IF removed>0 THEN UPDATE app.privacy_jobs SET local_state='running',reason='working',revision=revision+1,updated_at=clock_timestamp() WHERE id=p_id;RETURN jsonb_build_object('continue',true);END IF;
 END IF;
 RETURN worker.privacy_erase_pre_jobs(p_principal,p_tenant,p_id,p_claim);
END $$;
"""


PRIVACY_SQL += r"""
ALTER FUNCTION app.privacy_export_rows(uuid,uuid,uuid,integer,text) RENAME TO privacy_export_rows_pre_jobs;
CREATE FUNCTION app.privacy_export_rows(p_tenant uuid,p_actor uuid,p_workspace uuid,p_section integer,p_cursor text) RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE base jsonb;extra jsonb;result jsonb;
BEGIN
 base=app.privacy_export_rows_pre_jobs(p_tenant,p_actor,p_workspace,p_section,p_cursor);IF p_section<>9 THEN RETURN base;END IF;
 SELECT coalesce(jsonb_agg(value ORDER BY key),'[]') INTO extra FROM(SELECT key,value FROM(
  SELECT 'analytics.job-grant:'||g.id::text AS key,jsonb_build_object('key','analytics.job-grant:'||g.id::text,'value',
   jsonb_build_object('record_type','analytics_job_enrollment','grant_id',g.id,'workspace_id',p_workspace,'status',g.status,'created_at',g.created_at,'revoked_at',g.revoked_at)) AS value
   FROM app.analytics_job_grants g WHERE g.tenant_id=p_tenant AND g.authorizer_id=p_actor AND g.workspace_ids @> ARRAY[p_workspace]
  UNION ALL SELECT 'analytics.job:'||j.id::text,jsonb_build_object('key','analytics.job:'||j.id::text,'value',
   jsonb_build_object('record_type','analytics_job_attempt','job_id',j.id,'grant_id',g.id,'workspace_id',p_workspace,'status',j.status,'evaluated_at',j.evaluated_at,'completed_at',j.completed_at))
   FROM app.analytics_jobs j JOIN app.analytics_job_grants g ON(g.tenant_id,g.id)=(j.tenant_id,j.grant_id)
   WHERE g.tenant_id=p_tenant AND g.authorizer_id=p_actor AND g.workspace_ids @> ARRAY[p_workspace]
 ) all_rows WHERE p_cursor IS NULL OR key>p_cursor ORDER BY key LIMIT 25) page;
 SELECT coalesce(jsonb_agg(value ORDER BY value->>'key'),'[]') INTO result FROM(
  SELECT value FROM jsonb_array_elements(base||extra) x(value) WHERE p_cursor IS NULL OR value->>'key'>p_cursor ORDER BY value->>'key' LIMIT 25) page;
 RETURN result;
END $$;

ALTER FUNCTION app.demo_reset_batch(uuid,text) RENAME TO demo_reset_batch_pre_jobs;
CREATE FUNCTION app.demo_reset_batch(p_id uuid,p_instance text) RETURNS integer LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE d app.demo_datasets;base integer;removed integer;
BEGIN
 -- Run every predecessor environment, ownership, source-provenance and
 -- finalization guard first, even if only this new opaque metadata remains.
 base=app.demo_reset_batch_pre_jobs(p_id,p_instance);
 SELECT * INTO d FROM app.demo_datasets WHERE tenant_id=app.current_tenant_id() AND owner_user_id=app.tenant_actor_id() AND id=p_id AND instance_id=p_instance FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Demo access denied' USING ERRCODE='42501';END IF;
 DELETE FROM app.analytics_jobs WHERE id IN(SELECT j.id FROM app.analytics_jobs j JOIN app.analytics_job_grants g ON(g.tenant_id,g.id)=(j.tenant_id,j.grant_id)
  WHERE g.tenant_id=d.tenant_id AND g.dataset_ids @> ARRAY[d.id] ORDER BY j.id LIMIT 128);
 GET DIAGNOSTICS removed=ROW_COUNT;
 IF removed=0 THEN
  DELETE FROM app.analytics_job_grants WHERE id IN(SELECT id FROM app.analytics_job_grants WHERE tenant_id=d.tenant_id AND dataset_ids @> ARRAY[d.id] ORDER BY id LIMIT 128);
  GET DIAGNOSTICS removed=ROW_COUNT;
 END IF;
 IF removed>0 THEN INSERT INTO app.demo_reset_batches VALUES(d.tenant_id,d.id) ON CONFLICT DO NOTHING;END IF;
 RETURN base+removed;
END $$;
REVOKE ALL ON FUNCTION app.demo_reset_batch(uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.demo_reset_batch(uuid,text) TO fincopilot_app;
"""


# Closed argument shapes are frozen migration input, never caller SQL.
CANONICAL_ARGUMENTS_JSON = r"""{"analytics_history_evidence":["p_account"],"analytics_owner_authority":["p_ids"],"attribution_lock":["p_target"],"attribution_raw":["p_target"],"attribution_snapshot":["p_target"],"contribution_batch_inputs":["p_ids","p_accounts","p_selected","p_output","p_start","p_end","p_currency"],"contribution_inputs":["p_ids","p_accounts","p_transactions","p_start","p_end","p_currency"],"contribution_source":["p_ids","p_accounts","p_id","p_currency"],"economic_read":["p_ids","p_id"],"economic_snapshot":["p_ids","p_source","p_target"],"economic_value":["p_ids","p_id"],"enrichment_history":["p_target","p_limit","p_offset"],"enrichment_prepare":["p_binding","p_target"],"finance_lock_transaction":["p_workspace","p_transaction"],"finance_lock_transaction_pre_reconciliation":["p_workspace","p_id"],"finance_require_owner":["p_workspace"],"insight_finish":["p_ids","p_accounts","p_scope","p_keys","p_start","p_end","p_evidence"],"insight_put":["p_ids","p_accounts","p_start","p_end","p_scope","p_content","p_evidence"],"insight_read":["p_ids","p_accounts","p_id"],"insight_scope":["p_ids","p_accounts","p_start","p_end"],"insight_scope_pre_liquidity":["p_ids","p_accounts","p_start","p_end"],"lifecycle_require_acquisition":["p_id"],"lifecycle_require_acquisition_pre_manual":["p_id"],"lifecycle_source":["p_id","p_consent"],"planning_list":["p_workspace","p_plan","p_limit","p_cursor"],"planning_occurrence_read":["p_workspace","p_id"],"planning_plan_read":["p_workspace","p_id"],"planning_scope":["p_workspace","p_accounts","p_currency"],"planning_source":["p_workspace","p_accounts","p_id"],"privacy_has_consent":["p_workspace","p_purpose"],"privacy_require_consent":["p_workspace","p_purpose"],"quality_lock":["p_accounts"],"reconciliation_current":["p_tenant","p_id","p_kind"],"reconciliation_excluded":["p_tenant","p_workspaces","p_kind"],"recurring_hint":["p_target"],"recurring_put":["p_ids","p_account","p_transactions","p_candidate","p_evidence"],"recurring_read":["p_ids","p_id"],"recurring_snapshot":["p_ids","p_account","p_transactions"],"sync_source_lock":["p_tenant","p_binding"],"taxonomy_snapshot":["p_target"],"tenant_is_member":["p_tenant"],"transfer_guard":["p_ids","p_accounts","p_start","p_end","p_currency"]}"""
READER_ARGUMENTS_JSON = r"""{"accounts":["ids","accounts","currency"],"balance_choice":["account"],"balance_observations":["account","source","binding","start","end","mode"],"balance_route":["account"],"balance_source_control":["source"],"cash_accounts":["ids"],"enrichment_metadata":["target","revision"],"liquidity_accounts":["accounts"],"liquidity_observation_source":["id","account"],"owner_headers":["workspaces","accounts","cursor","limit"],"quality_accounts":["workspaces","selected_accounts","currency"],"quality_records":["workspaces","accounts"],"transaction_detail":["ids","id"],"workspace_kinds":["ids"],"workspace_scope":["ids"]}"""
GUARD_SQL = GUARD_SQL.replace(
    "FUNCTION_ARGUMENTS", "'" + CANONICAL_ARGUMENTS_JSON + "'::jsonb"
).replace("READER_ARGUMENTS", "'" + READER_ARGUMENTS_JSON + "'::jsonb")


BALANCE_GUARD_SQL = r"""
CREATE FUNCTION worker.analytics_job_check_balances(p_context jsonb,p_arguments jsonb) RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE operation text=p_arguments->>'operation';tenant uuid=(p_context->>'tenant_id')::uuid;
 account uuid=(p_arguments->>'account')::uuid;source uuid=(p_arguments->>'source')::uuid;
 binding uuid=(p_arguments->>'binding')::uuid;mode text=p_arguments->>'mode';item record;
 choice app.balance_source_choices;first timestamptz;last timestamptz;
BEGIN
 -- Supporting instant authorization is explicit UTC, separate from any metric's
 -- reporting calendar. No observation is made timely/complete by this check.
 first=(p_context->>'history_start')::date::timestamp AT TIME ZONE 'UTC';
 last=(p_context->>'history_end')::date::timestamp AT TIME ZONE 'UTC';
 IF account IS NOT NULL THEN
  SELECT * INTO choice FROM app.balance_source_choices selected_choice WHERE selected_choice.tenant_id=tenant AND selected_choice.account_id=account ORDER BY selected_choice.revision DESC LIMIT 1;
  IF FOUND AND choice.source_account_id<>account AND NOT EXISTS(SELECT 1 FROM app.reconciliation_account_links link
   WHERE link.tenant_id=tenant AND link.account_id=choice.source_account_id AND link.canonical_account_id=account
    AND link.binding_id=choice.binding_id AND link.canonical_binding_id=choice.canonical_binding_id)
  THEN RAISE EXCEPTION 'Verified canonical balance source required' USING ERRCODE='42501';END IF;
 END IF;
 IF operation='balance_source_control' THEN
  IF NOT EXISTS(SELECT 1 FROM app.accounts a WHERE a.tenant_id=tenant AND a.id=source
   AND a.source_workspace_id=ANY(worker.analytics_job_ids(p_context->'workspace_ids')))
   OR(NOT source=ANY(worker.analytics_job_ids(p_context->'account_ids')) AND NOT EXISTS(SELECT 1 FROM app.balance_history b
    WHERE b.tenant_id=tenant AND b.display_account_id=ANY(worker.analytics_job_ids(p_context->'account_ids')) AND b.source_current AND b.account_id=source))
  THEN RAISE EXCEPTION 'Analytics current balance source denied' USING ERRCODE='42501';END IF;
 ELSIF operation='balance_choice' THEN
  SELECT * INTO choice FROM app.balance_source_choices c WHERE c.tenant_id=tenant AND c.account_id=account ORDER BY c.revision DESC LIMIT 1;
  IF FOUND AND NOT EXISTS(SELECT 1 FROM app.accounts origin JOIN app.accounts target ON target.tenant_id=origin.tenant_id
   WHERE origin.tenant_id=tenant AND origin.id=choice.source_account_id AND target.id=account
    AND origin.source_workspace_id=ANY(worker.analytics_job_ids(p_context->'workspace_ids'))
    AND ROW(origin.source_workspace_id,origin.currency,origin.currency_exponent,origin.account_type)
     IS NOT DISTINCT FROM ROW(target.source_workspace_id,target.currency,target.currency_exponent,target.account_type)
    AND(origin.ownership='unknown' OR target.ownership='unknown' OR origin.ownership=target.ownership))
  THEN RAISE EXCEPTION 'Analytics balance choice denied' USING ERRCODE='42501';END IF;
 ELSIF operation='balance_observations' THEN
  IF mode IS NULL OR mode NOT IN('latest','range','at_start','at_end')
   OR(mode='latest' AND(source IS NOT NULL OR binding IS NOT NULL OR p_arguments->>'start' IS NOT NULL OR p_arguments->>'end' IS NOT NULL))
   OR(mode<>'latest' AND(source IS NULL OR p_arguments->>'start' IS NULL OR p_arguments->>'end' IS NULL))
  THEN RAISE EXCEPTION 'Analytics balance mode denied' USING ERRCODE='42501';END IF;
  IF mode<>'latest' THEN
   SELECT b.account_id,b.binding_id INTO item FROM app.balance_history b WHERE b.tenant_id=tenant AND b.display_account_id=account AND b.source_current
    ORDER BY b.observed_at DESC NULLS LAST,b.recorded_at DESC,b.id DESC LIMIT 1;
   IF NOT FOUND OR item.account_id IS DISTINCT FROM source OR item.binding_id IS DISTINCT FROM binding THEN RAISE EXCEPTION 'Analytics current balance family denied' USING ERRCODE='42501';END IF;
  END IF;
  FOR item IN SELECT b.id,b.account_id,b.observed_at,b.source_workspace_id FROM app.balance_history b
   WHERE b.tenant_id=tenant AND b.display_account_id=account AND b.source_current
    AND(mode='latest' OR(b.account_id=source AND b.binding_id IS NOT DISTINCT FROM binding AND(
     (mode='range' AND b.observed_at>=(p_arguments->>'start')::timestamptz AND b.observed_at<(p_arguments->>'end')::timestamptz)
     OR(mode='at_start' AND b.observed_at<=(p_arguments->>'start')::timestamptz)
     OR(mode='at_end' AND b.observed_at<=(p_arguments->>'end')::timestamptz))))
   ORDER BY b.observed_at DESC NULLS LAST,b.recorded_at DESC,b.id DESC LIMIT CASE WHEN mode='range' THEN 101 ELSE 1 END LOOP
   IF NOT item.source_workspace_id=ANY(worker.analytics_job_ids(p_context->'workspace_ids')) OR item.observed_at IS NULL
    OR item.observed_at<first OR item.observed_at>=last OR item.observed_at>(p_context->>'evaluated_at')::timestamptz
   THEN RAISE EXCEPTION 'Explicit current balance history required' USING ERRCODE='42501';END IF;
  END LOOP;
 ELSIF operation='liquidity_observation_source' THEN
  SELECT b.id,b.account_id,b.observed_at,b.source_workspace_id INTO item FROM app.balance_history b
   WHERE b.tenant_id=tenant AND b.id=(p_arguments->>'id')::uuid AND b.display_account_id=account AND b.source_current;
  IF NOT FOUND OR item.observed_at IS NULL OR item.observed_at<first OR item.observed_at>=last
   OR item.observed_at>(p_context->>'evaluated_at')::timestamptz OR NOT item.source_workspace_id=ANY(worker.analytics_job_ids(p_context->'workspace_ids'))
  THEN RAISE EXCEPTION 'Analytics balance observation denied' USING ERRCODE='42501';END IF;
 END IF;
END $$;
"""
