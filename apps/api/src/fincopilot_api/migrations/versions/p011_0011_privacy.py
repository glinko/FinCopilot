"""Explicit synthetic processing consent, scoped audit and revocation locks."""
from alembic import op

revision = "p011_0011"
down_revision = "p010_0010"
branch_labels = None
depends_on = None

FINANCIAL_TABLES = ("connections", "accounts", "transactions", "transaction_versions",
    "allocation_sets", "transaction_allocations", "classifications", "balance_snapshots")


def upgrade() -> None:
    op.execute(r"""
    CREATE TABLE app.consents (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), tenant_id uuid NOT NULL,
      grantor_user_id uuid NOT NULL REFERENCES app.users(id), workspace_id uuid NOT NULL,
      purpose text NOT NULL CHECK(purpose IN ('financial_data','synthetic_demo')),
      policy_version text NOT NULL CHECK(policy_version='phase0-synthetic-v1'),
      revision integer NOT NULL DEFAULT 1 CHECK(revision>0),
      granted_at timestamptz NOT NULL DEFAULT clock_timestamp(), revoked_at timestamptz,
      UNIQUE(tenant_id,id),
      FOREIGN KEY(tenant_id,workspace_id) REFERENCES app.workspaces(tenant_id,id) ON DELETE CASCADE,
      CHECK(revoked_at IS NULL OR revoked_at>=granted_at)
    );
    CREATE UNIQUE INDEX one_active_processing_consent ON app.consents
      (tenant_id,grantor_user_id,workspace_id,purpose) WHERE revoked_at IS NULL;
    CREATE TABLE app.security_audit_events (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      tenant_id uuid NOT NULL REFERENCES app.tenants(id) ON DELETE CASCADE,
      actor_kind text NOT NULL CHECK(actor_kind IN ('user','operator')), actor_user_id uuid,
      actor_db_role text NOT NULL CHECK(actor_db_role IN ('fincopilot_app','fincopilot_migrator','fincopilot_admin','postgres')),
      action text NOT NULL CHECK(action IN ('consent_granted','consent_revoked','tenant_changed',
        'tenant_membership_changed','workspace_owner_changed','workspace_membership_changed',
        'provider_namespace_changed','worker_principal_changed','worker_scope_changed')),
      target_id uuid NOT NULL, outcome text NOT NULL CHECK(outcome='succeeded'),
      occurred_at timestamptz NOT NULL DEFAULT clock_timestamp(),
      CHECK((actor_kind='user' AND actor_user_id IS NOT NULL AND actor_db_role='fincopilot_app')
        OR (actor_kind='operator' AND actor_user_id IS NULL AND actor_db_role<>'fincopilot_app'))
    );
    CREATE INDEX own_security_audit_time ON app.security_audit_events(tenant_id,actor_user_id,occurred_at,id);
    ALTER TABLE app.consents ENABLE ROW LEVEL SECURITY;
    ALTER TABLE app.consents FORCE ROW LEVEL SECURITY;
    ALTER TABLE app.security_audit_events ENABLE ROW LEVEL SECURITY;
    ALTER TABLE app.security_audit_events FORCE ROW LEVEL SECURITY;
    REVOKE ALL ON app.consents,app.security_audit_events FROM PUBLIC,fincopilot_app;
    GRANT SELECT ON app.consents,app.security_audit_events TO fincopilot_app;
    CREATE POLICY consent_maintenance ON app.consents TO fincopilot_migrator USING(true) WITH CHECK(true);
    CREATE POLICY audit_maintenance ON app.security_audit_events TO fincopilot_migrator USING(true) WITH CHECK(true);
    CREATE POLICY own_consent_read ON app.consents FOR SELECT TO fincopilot_app
      USING(tenant_id=app.current_tenant_id() AND app.tenant_is_member(tenant_id)
        AND grantor_user_id=app.tenant_actor_id());
    CREATE POLICY own_audit_read ON app.security_audit_events FOR SELECT TO fincopilot_app
      USING(tenant_id=app.current_tenant_id() AND app.tenant_is_member(tenant_id)
        AND actor_kind='user' AND actor_user_id=app.tenant_actor_id());
    CREATE FUNCTION app.privacy_record_event(p_tenant uuid,p_action text,p_target uuid) RETURNS void
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE v_kind text; v_actor uuid;
    BEGIN
      -- A physical tenant delete also removes its audit. Cascading child
      -- cleanup must not insert a new event referencing the deleted parent.
      IF NOT EXISTS(SELECT 1 FROM app.tenants WHERE id=p_tenant) THEN RETURN; END IF;
      IF session_user='fincopilot_app' THEN
        v_kind='user'; v_actor=app.tenant_actor_id();
        IF v_actor IS NULL OR p_tenant IS DISTINCT FROM app.current_tenant_id() THEN
          RAISE EXCEPTION 'Audit actor denied' USING ERRCODE='42501'; END IF;
      ELSIF session_user IN ('fincopilot_migrator','fincopilot_admin','postgres') THEN
        v_kind='operator'; v_actor=NULL;
      ELSE RAISE EXCEPTION 'Audit actor denied' USING ERRCODE='42501'; END IF;
      INSERT INTO app.security_audit_events(tenant_id,actor_kind,actor_user_id,actor_db_role,action,target_id,outcome)
        VALUES(p_tenant,v_kind,v_actor,session_user,p_action,p_target,'succeeded');
    END $$;
    REVOKE ALL ON FUNCTION app.privacy_record_event(uuid,text,uuid) FROM PUBLIC,fincopilot_app;
    CREATE FUNCTION app.privacy_lifecycle_audit() RETURNS trigger
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE v_tenant uuid; v_target uuid; v_action text;
    BEGIN
      IF TG_TABLE_NAME='consents' THEN
        v_tenant=NEW.tenant_id; v_target=NEW.id;
        v_action=CASE WHEN TG_OP='INSERT' THEN 'consent_granted' ELSE 'consent_revoked' END;
      ELSIF TG_TABLE_NAME='tenants' THEN
        v_tenant=NEW.id; v_target=NEW.id; v_action='tenant_changed';
      ELSIF TG_TABLE_NAME='tenant_memberships' THEN
        IF TG_OP='DELETE' THEN v_tenant=OLD.tenant_id; v_target=OLD.id;
        ELSE v_tenant=NEW.tenant_id; v_target=NEW.id; END IF;
        v_action='tenant_membership_changed';
      ELSIF TG_TABLE_NAME='workspaces' THEN
        IF NEW.owner_user_id IS NOT DISTINCT FROM OLD.owner_user_id THEN RETURN NEW; END IF;
        v_tenant=NEW.tenant_id; v_target=NEW.id; v_action='workspace_owner_changed';
      ELSIF TG_TABLE_NAME='memberships' THEN
        IF TG_OP='DELETE' THEN v_tenant=OLD.tenant_id; v_target=OLD.id;
        ELSE v_tenant=NEW.tenant_id; v_target=NEW.id; END IF;
        v_action='workspace_membership_changed';
      ELSIF TG_TABLE_NAME='provider_namespaces' THEN
        IF TG_OP='DELETE' THEN v_tenant=OLD.tenant_id; v_target=OLD.id;
        ELSE v_tenant=NEW.tenant_id; v_target=NEW.id; END IF;
        v_action='provider_namespace_changed';
      ELSIF TG_TABLE_SCHEMA='worker' AND TG_TABLE_NAME IN ('principals','scopes') THEN
        IF TG_OP='DELETE' THEN v_tenant=OLD.tenant_id; v_target=OLD.id;
        ELSE v_tenant=NEW.tenant_id; v_target=NEW.id; END IF;
        v_action=CASE WHEN TG_TABLE_NAME='principals' THEN 'worker_principal_changed' ELSE 'worker_scope_changed' END;
      ELSE RAISE EXCEPTION 'Unsupported audit target' USING ERRCODE='23514'; END IF;
      PERFORM app.privacy_record_event(v_tenant,v_action,v_target);
      IF TG_OP='DELETE' THEN RETURN OLD; END IF;
      RETURN NEW;
    END $$;
    REVOKE ALL ON FUNCTION app.privacy_lifecycle_audit() FROM PUBLIC,fincopilot_app;
    CREATE TRIGGER privacy_processing_consent_audit AFTER INSERT OR UPDATE ON app.consents
      FOR EACH ROW EXECUTE FUNCTION app.privacy_lifecycle_audit();
    CREATE TRIGGER privacy_tenant_audit AFTER INSERT OR UPDATE ON app.tenants
      FOR EACH ROW EXECUTE FUNCTION app.privacy_lifecycle_audit();
    CREATE TRIGGER privacy_tenant_member_audit AFTER INSERT OR UPDATE OR DELETE ON app.tenant_memberships
      FOR EACH ROW EXECUTE FUNCTION app.privacy_lifecycle_audit();
    CREATE TRIGGER privacy_workspace_owner_audit AFTER UPDATE OF owner_user_id ON app.workspaces
      FOR EACH ROW EXECUTE FUNCTION app.privacy_lifecycle_audit();
    CREATE TRIGGER privacy_workspace_member_audit AFTER INSERT OR UPDATE OR DELETE ON app.memberships
      FOR EACH ROW EXECUTE FUNCTION app.privacy_lifecycle_audit();
    CREATE TRIGGER privacy_provider_namespace_audit AFTER INSERT OR UPDATE OR DELETE ON app.provider_namespaces
      FOR EACH ROW EXECUTE FUNCTION app.privacy_lifecycle_audit();
    CREATE TRIGGER privacy_worker_principal_audit AFTER INSERT OR UPDATE OR DELETE ON worker.principals
      FOR EACH ROW EXECUTE FUNCTION app.privacy_lifecycle_audit();
    CREATE TRIGGER privacy_worker_scope_audit AFTER INSERT OR UPDATE OR DELETE ON worker.scopes
      FOR EACH ROW EXECUTE FUNCTION app.privacy_lifecycle_audit();
    CREATE FUNCTION app.privacy_consent_immutable() RETURNS trigger LANGUAGE plpgsql
      SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
      IF ROW(NEW.id,NEW.tenant_id,NEW.grantor_user_id,NEW.workspace_id,NEW.purpose,NEW.policy_version,NEW.granted_at)
         IS DISTINCT FROM ROW(OLD.id,OLD.tenant_id,OLD.grantor_user_id,OLD.workspace_id,OLD.purpose,OLD.policy_version,OLD.granted_at)
        OR OLD.revoked_at IS NOT NULL OR NEW.revoked_at IS NULL OR NEW.revision<>OLD.revision+1 THEN
        RAISE EXCEPTION 'Immutable consent history' USING ERRCODE='23514'; END IF;
      RETURN NEW; END $$;
    REVOKE ALL ON FUNCTION app.privacy_consent_immutable() FROM PUBLIC,fincopilot_app;
    CREATE TRIGGER immutable_processing_consent BEFORE UPDATE ON app.consents
      FOR EACH ROW EXECUTE FUNCTION app.privacy_consent_immutable();

    CREATE FUNCTION app.privacy_has_consent(p_workspace uuid,p_purpose text) RETURNS boolean
      LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
      SELECT EXISTS(SELECT 1 FROM app.consents c WHERE c.tenant_id=app.current_tenant_id()
        AND app.tenant_is_member(c.tenant_id)
        AND c.workspace_id=p_workspace AND c.grantor_user_id=app.tenant_actor_id()
        AND c.purpose=p_purpose AND c.policy_version='phase0-synthetic-v1' AND c.revoked_at IS NULL)
    $$;
    CREATE FUNCTION app.privacy_require_consent(p_workspace uuid,p_purpose text) RETURNS void
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
      PERFORM * FROM app.verify_tenant(app.current_tenant_id());
      PERFORM 1 FROM app.consents c WHERE c.tenant_id=app.current_tenant_id()
        AND c.workspace_id=p_workspace AND c.grantor_user_id=app.tenant_actor_id()
        AND c.purpose=p_purpose AND c.policy_version='phase0-synthetic-v1' AND c.revoked_at IS NULL
        FOR SHARE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Processing consent denied' USING ERRCODE='42501'; END IF;
    END $$;
    CREATE FUNCTION app.privacy_grant(p_workspace uuid,p_purpose text,p_policy text) RETURNS uuid
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE v_result uuid;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
      IF p_purpose IS NULL OR p_purpose NOT IN ('financial_data','synthetic_demo')
        OR p_policy IS DISTINCT FROM 'phase0-synthetic-v1' THEN
        RAISE EXCEPTION 'Unsupported consent contract' USING ERRCODE='23514'; END IF;
      INSERT INTO app.consents(tenant_id,grantor_user_id,workspace_id,purpose,policy_version)
        VALUES(app.current_tenant_id(),app.tenant_actor_id(),p_workspace,p_purpose,p_policy)
        ON CONFLICT DO NOTHING RETURNING id INTO v_result;
      IF v_result IS NULL THEN
        SELECT id INTO v_result FROM app.consents WHERE tenant_id=app.current_tenant_id()
          AND grantor_user_id=app.tenant_actor_id() AND workspace_id=p_workspace AND purpose=p_purpose
          AND policy_version=p_policy AND revoked_at IS NULL FOR SHARE;
        IF v_result IS NULL THEN RAISE EXCEPTION 'Consent state conflict' USING ERRCODE='40001'; END IF;
      END IF;
      RETURN v_result;
    END $$;
    CREATE FUNCTION app.privacy_revoke(p_id uuid) RETURNS void
      LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE v_consent app.consents;
    BEGIN
      PERFORM * FROM app.verify_tenant(app.current_tenant_id());
      SELECT * INTO v_consent FROM app.consents WHERE tenant_id=app.current_tenant_id()
        AND id=p_id AND grantor_user_id=app.tenant_actor_id() FOR UPDATE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Processing consent denied' USING ERRCODE='42501'; END IF;
      IF v_consent.revoked_at IS NOT NULL THEN RETURN; END IF;
      UPDATE app.consents SET revoked_at=clock_timestamp(),revision=revision+1
        WHERE tenant_id=v_consent.tenant_id AND id=v_consent.id;
    END $$;
    ALTER TABLE worker.scopes ADD COLUMN consent_id uuid;
    ALTER TABLE worker.scopes ADD COLUMN consent_revision integer;
    ALTER TABLE worker.scopes ADD CONSTRAINT worker_processing_consent
      FOREIGN KEY(tenant_id,consent_id) REFERENCES app.consents(tenant_id,id);
    ALTER TABLE worker.scopes ADD CONSTRAINT worker_consent_binding
      CHECK((consent_id IS NULL AND consent_revision IS NULL)
        OR (consent_id IS NOT NULL AND consent_revision IS NOT NULL AND consent_revision>0));
    CREATE FUNCTION worker.immutable_consent_binding() RETURNS trigger LANGUAGE plpgsql
      SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
      IF ROW(NEW.consent_id,NEW.consent_revision) IS DISTINCT FROM ROW(OLD.consent_id,OLD.consent_revision)
        THEN RAISE EXCEPTION 'Immutable processing consent binding' USING ERRCODE='23514'; END IF;
      RETURN NEW; END $$;
    REVOKE ALL ON FUNCTION worker.immutable_consent_binding() FROM PUBLIC,fincopilot_app;
    CREATE TRIGGER immutable_processing_consent BEFORE UPDATE ON worker.scopes
      FOR EACH ROW EXECUTE FUNCTION worker.immutable_consent_binding();
    """)
    for name,args in (("privacy_has_consent","uuid,text"), ("privacy_require_consent","uuid,text"),
                      ("privacy_grant","uuid,text,text"), ("privacy_revoke","uuid")):
        op.execute(f"REVOKE ALL ON FUNCTION app.{name}({args}) FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{name}({args}) TO fincopilot_app")
    for table in FINANCIAL_TABLES:
        column = "workspace_id" if table == "connections" else "source_workspace_id"
        op.execute(f"DROP POLICY tenant_source_owner_read ON app.{table}")
        op.execute(f"CREATE POLICY tenant_source_owner_read ON app.{table} FOR SELECT TO fincopilot_app USING(tenant_id=app.current_tenant_id() AND app.tenant_is_member(tenant_id) AND EXISTS(SELECT 1 FROM app.workspaces w WHERE (w.tenant_id,w.id)=({table}.tenant_id,{table}.{column}) AND w.owner_user_id=app.tenant_actor_id()) AND app.privacy_has_consent({column},'financial_data'))")
    op.execute(SOURCE_WRITERS)
    op.execute(WORKER_REQUIRE_SCOPE)


def downgrade() -> None:
    raise RuntimeError("Processing consent history requires reviewed forward repair or protected restore")


# Static successor copies retain canonical financial validation; only the source
# processing guard is added. Finalization/classification call the guarded lock.
SOURCE_WRITERS = r"""
    CREATE OR REPLACE FUNCTION app.finance_connection(p_workspace uuid,p_namespace uuid,p_external text) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE result uuid; existing_workspace uuid;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
      PERFORM app.privacy_require_consent(p_workspace,'financial_data');
      PERFORM 1 FROM app.provider_namespaces WHERE tenant_id=app.current_tenant_id()
        AND id=p_namespace AND provider='mock' AND environment='synthetic' AND status='active' FOR SHARE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
      INSERT INTO app.connections(tenant_id,provider_namespace_id,workspace_id,provider,namespace,external_id)
        VALUES(app.current_tenant_id(),p_namespace,p_workspace,'mock',app.tenant_actor_id(),p_external)
        ON CONFLICT(tenant_id,provider_namespace_id,provider,namespace,external_id) DO NOTHING RETURNING id INTO result;
      IF result IS NULL THEN
        SELECT id,workspace_id INTO result,existing_workspace FROM app.connections
          WHERE tenant_id=app.current_tenant_id() AND provider_namespace_id=p_namespace
          AND provider='mock' AND namespace=app.tenant_actor_id() AND external_id=p_external;
        IF existing_workspace IS DISTINCT FROM p_workspace THEN RAISE EXCEPTION 'Identity scope conflict' USING ERRCODE='40001'; END IF;
      END IF;
      RETURN result;
    END $$;
    CREATE OR REPLACE FUNCTION app.finance_account(p_workspace uuid,p_connection uuid,p_data jsonb) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE c app.connections; result uuid; old app.accounts;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
      PERFORM app.privacy_require_consent(p_workspace,'financial_data');
      SELECT * INTO c FROM app.connections WHERE tenant_id=app.current_tenant_id() AND id=p_connection;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
      PERFORM app.finance_require_owner(c.workspace_id);
      PERFORM app.privacy_require_consent(c.workspace_id,'financial_data');
      PERFORM app.finance_require_namespace(c.provider_namespace_id);
      INSERT INTO app.accounts(tenant_id,connection_id,provider,source_workspace_id,external_id,name,account_type,ownership,usage,currency,currency_exponent)
        VALUES(app.current_tenant_id(),c.id,c.provider,p_workspace,p_data->>'external_id',p_data->>'name',p_data->>'account_type',p_data->>'ownership',p_data->>'usage',p_data->>'currency',(p_data->>'currency_exponent')::integer)
        ON CONFLICT(provider,connection_id,external_id) DO NOTHING RETURNING id INTO result;
      IF result IS NULL THEN
        SELECT * INTO old FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND connection_id=c.id AND provider=c.provider AND external_id=p_data->>'external_id';
        IF old.source_workspace_id IS DISTINCT FROM p_workspace OR old.name IS DISTINCT FROM p_data->>'name'
          OR old.account_type IS DISTINCT FROM p_data->>'account_type' OR old.ownership IS DISTINCT FROM p_data->>'ownership'
          OR old.usage IS DISTINCT FROM p_data->>'usage' OR old.currency IS DISTINCT FROM p_data->>'currency'
          OR old.currency_exponent IS DISTINCT FROM (p_data->>'currency_exponent')::integer THEN
            RAISE EXCEPTION 'Account metadata requires reviewed revision' USING ERRCODE='40001'; END IF;
        result=old.id;
      END IF;
      RETURN result;
    END $$;
    CREATE OR REPLACE FUNCTION app.finance_import(p_workspace uuid,p_account uuid,p_external text,p_expected integer,p_data jsonb) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE a app.accounts; t app.transactions; old app.transaction_versions; result uuid; next_revision integer;
      amount bigint; original bigint; day date; material boolean;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
      PERFORM app.privacy_require_consent(p_workspace,'financial_data');
      SELECT * INTO a FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=p_account AND source_workspace_id=p_workspace;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
      PERFORM app.finance_require_namespace((SELECT provider_namespace_id FROM app.connections WHERE tenant_id=app.current_tenant_id() AND id=a.connection_id));
      IF jsonb_typeof(p_data->'amount_minor') IS DISTINCT FROM 'string' OR jsonb_typeof(p_data->'source_amount_minor') IS DISTINCT FROM 'string'
        OR p_data->>'currency' IS DISTINCT FROM a.currency OR (p_data->>'currency_exponent')::integer IS DISTINCT FROM a.currency_exponent
        THEN RAISE EXCEPTION 'Invalid exact source money' USING ERRCODE='23514'; END IF;
      amount=(p_data->>'amount_minor')::bigint; original=(p_data->>'source_amount_minor')::bigint; day=(p_data->>'transaction_date')::date;
      INSERT INTO app.transactions(tenant_id,account_id,provider,source_workspace_id,external_id,currency,currency_exponent)
        VALUES(app.current_tenant_id(),a.id,a.provider,a.source_workspace_id,p_external,a.currency,a.currency_exponent) ON CONFLICT(provider,account_id,external_id) DO NOTHING RETURNING id INTO result;
      IF result IS NULL THEN SELECT id INTO result FROM app.transactions WHERE tenant_id=app.current_tenant_id() AND provider=a.provider AND account_id=a.id AND external_id=p_external; END IF;
      t=app.finance_lock_transaction(p_workspace,result);
      SELECT * INTO old FROM app.transaction_versions WHERE tenant_id=app.current_tenant_id() AND transaction_id=t.id AND revision=t.source_revision;
      IF FOUND AND ROW(old.amount_minor,old.source_amount_minor,old.source_sign,old.transaction_date,old.status,old.merchant_name,old.provider_category)
        IS NOT DISTINCT FROM ROW(amount,original,p_data->>'source_sign',day,p_data->>'status',p_data->>'merchant_name',p_data->>'provider_category') THEN RETURN t.id; END IF;
      IF p_expected IS DISTINCT FROM (CASE WHEN old.id IS NULL THEN 0 ELSE t.source_revision END)
        THEN RAISE EXCEPTION 'Source revision conflict' USING ERRCODE='40001'; END IF;
      next_revision=CASE WHEN old.id IS NULL THEN 1 ELSE t.source_revision+1 END;
      material=old.id IS NOT NULL AND (old.amount_minor<>amount OR old.status='removed' OR p_data->>'status'='removed');
      INSERT INTO app.transaction_versions(tenant_id,transaction_id,source_workspace_id,revision,amount_minor,source_amount_minor,source_sign,currency,currency_exponent,transaction_date,status,merchant_name,provider_category)
        VALUES(app.current_tenant_id(),t.id,t.source_workspace_id,next_revision,amount,original,p_data->>'source_sign',a.currency,a.currency_exponent,day,p_data->>'status',p_data->>'merchant_name',p_data->>'provider_category');
      UPDATE app.transactions SET source_revision=next_revision,
        allocation_revision=allocation_revision+CASE WHEN material AND active_allocation_set_id IS NOT NULL THEN 1 ELSE 0 END,
        allocation_state=CASE WHEN material AND allocation_state<>'unresolved' THEN 'needs_review' ELSE allocation_state END,
        active_allocation_set_id=CASE WHEN material THEN NULL ELSE active_allocation_set_id END WHERE tenant_id=app.current_tenant_id() AND id=t.id;
      RETURN t.id;
    END $$;
    CREATE OR REPLACE FUNCTION app.finance_lock_transaction(p_workspace uuid,p_id uuid) RETURNS app.transactions
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE t app.transactions;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
      PERFORM app.privacy_require_consent(p_workspace,'financial_data');
      SELECT * INTO t FROM app.transactions WHERE tenant_id=app.current_tenant_id() AND id=p_id AND source_workspace_id=p_workspace FOR UPDATE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
      RETURN t;
    END $$;
    CREATE OR REPLACE FUNCTION app.finance_balance(p_workspace uuid,p_account uuid,p_ref text,p_data jsonb) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE a app.accounts; result uuid; old app.balance_snapshots; current_value bigint; available_value bigint; limit_value bigint; credit_value bigint; observed timestamptz;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
      PERFORM app.privacy_require_consent(p_workspace,'financial_data');
      SELECT * INTO a FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=p_account AND source_workspace_id=p_workspace;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
      PERFORM app.finance_require_namespace((SELECT provider_namespace_id FROM app.connections WHERE tenant_id=app.current_tenant_id() AND id=a.connection_id));
      IF p_data->>'currency' IS DISTINCT FROM a.currency OR (p_data->>'currency_exponent')::integer IS DISTINCT FROM a.currency_exponent
        THEN RAISE EXCEPTION 'Balance currency invalid' USING ERRCODE='23514'; END IF;
      IF EXISTS(SELECT 1 FROM jsonb_each(p_data) e WHERE e.key IN ('current_minor','available_minor','credit_limit_minor','available_credit_minor') AND jsonb_typeof(e.value) NOT IN ('null','string'))
        THEN RAISE EXCEPTION 'Balances require exact text or null' USING ERRCODE='23514'; END IF;
      IF p_data->>'observed_at' IS NOT NULL AND (p_data->>'observed_at') !~ '(Z|[+-][0-9]{2}:[0-9]{2})$'
        THEN RAISE EXCEPTION 'Observation timezone required' USING ERRCODE='23514'; END IF;
      current_value=(p_data->>'current_minor')::bigint; available_value=(p_data->>'available_minor')::bigint;
      limit_value=(p_data->>'credit_limit_minor')::bigint; credit_value=(p_data->>'available_credit_minor')::bigint; observed=(p_data->>'observed_at')::timestamptz;
      INSERT INTO app.balance_snapshots(tenant_id,account_id,source_workspace_id,snapshot_ref,currency,currency_exponent,account_type,current_minor,available_minor,credit_limit_minor,available_credit_minor,observed_at)
        VALUES(app.current_tenant_id(),a.id,a.source_workspace_id,p_ref,a.currency,a.currency_exponent,a.account_type,current_value,available_value,limit_value,credit_value,observed) ON CONFLICT(account_id,snapshot_ref) DO NOTHING RETURNING id INTO result;
      IF result IS NULL THEN
        SELECT * INTO old FROM app.balance_snapshots WHERE tenant_id=app.current_tenant_id() AND account_id=a.id AND snapshot_ref=p_ref;
        IF ROW(old.current_minor,old.available_minor,old.credit_limit_minor,old.available_credit_minor,old.observed_at)
          IS DISTINCT FROM ROW(current_value,available_value,limit_value,credit_value,observed) THEN RAISE EXCEPTION 'Snapshot identity conflict' USING ERRCODE='40001'; END IF;
        result=old.id;
      END IF;
      RETURN result;
    END $$;
"""

WORKER_REQUIRE_SCOPE = r"""
    CREATE OR REPLACE FUNCTION worker.require_scope(p_principal uuid,p_tenant uuid,p_scope uuid,p_version integer)
      RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    BEGIN
      IF session_user<>'fincopilot_worker' OR NOT EXISTS(
        SELECT 1 FROM pg_roles WHERE rolname=session_user AND NOT rolsuper
          AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication AND NOT rolbypassrls)
        THEN RAISE EXCEPTION 'Worker scope denied' USING ERRCODE='42501'; END IF;
      PERFORM 1 FROM worker.principals p JOIN worker.scopes s
        ON (s.tenant_id,s.principal_id)=(p.tenant_id,p.id)
        JOIN app.consents c ON (c.tenant_id,c.id)=(s.tenant_id,s.consent_id)
        JOIN app.tenants t ON t.id=s.tenant_id
        JOIN app.workspaces w ON (w.tenant_id,w.id)=(s.tenant_id,s.source_workspace_id)
        JOIN app.tenant_memberships m ON (m.tenant_id,m.user_id)=(w.tenant_id,w.owner_user_id)
        JOIN app.memberships wm ON (wm.tenant_id,wm.workspace_id,wm.user_id)=(w.tenant_id,w.id,w.owner_user_id)
        WHERE p.id=p_principal AND p.tenant_id=p_tenant AND p.db_role=session_user
          AND p.status='active' AND s.id=p_scope AND s.version=p_version
          AND s.status='active' AND s.purpose='synthetic_demo' AND s.expires_at>clock_timestamp()
          AND c.workspace_id=s.source_workspace_id AND c.grantor_user_id=s.owner_user_id
          AND c.purpose='synthetic_demo' AND c.policy_version='phase0-synthetic-v1'
          AND c.revoked_at IS NULL AND c.revision=s.consent_revision
          AND t.status='active' AND m.status='active' AND wm.role='Owner'
          AND w.owner_user_id=s.owner_user_id
        FOR SHARE OF p,s,c,t,w,m,wm;
      IF NOT FOUND THEN RAISE EXCEPTION 'Worker scope denied' USING ERRCODE='42501'; END IF;
    END $$;
"""
