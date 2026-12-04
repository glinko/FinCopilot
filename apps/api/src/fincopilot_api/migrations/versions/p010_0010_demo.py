"""Owned synthetic dataset registry and narrowly scoped activation/reset writers."""
from alembic import op

revision = "p010_0010"
down_revision = "p012_0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(r"""
    CREATE TABLE app.demo_datasets (
      id uuid PRIMARY KEY, tenant_id uuid NOT NULL, owner_user_id uuid NOT NULL,
      namespace_id uuid NOT NULL UNIQUE, instance_id text NOT NULL CHECK(instance_id ~ '^[a-f0-9]{32}$'),
      config jsonb NOT NULL CHECK(jsonb_typeof(config)='object' AND octet_length(config::text)<=2048),
      status text NOT NULL CHECK(status IN ('building','active')), receipt jsonb,
      provider text NOT NULL DEFAULT 'mock' CHECK(provider='mock'),
      UNIQUE(tenant_id,id), UNIQUE(tenant_id,owner_user_id),
      FOREIGN KEY(tenant_id,owner_user_id) REFERENCES app.tenant_memberships(tenant_id,user_id),
      FOREIGN KEY(tenant_id,namespace_id,provider) REFERENCES app.provider_namespaces(tenant_id,id,provider)
    );
    CREATE TABLE app.demo_resources (
      tenant_id uuid NOT NULL, dataset_id uuid NOT NULL, workspace_id uuid NOT NULL,
      connection_id uuid NOT NULL, PRIMARY KEY(tenant_id,dataset_id,connection_id),
      UNIQUE(tenant_id,connection_id),
      FOREIGN KEY(tenant_id,dataset_id) REFERENCES app.demo_datasets(tenant_id,id),
      FOREIGN KEY(tenant_id,workspace_id) REFERENCES app.workspaces(tenant_id,id),
      FOREIGN KEY(tenant_id,connection_id) REFERENCES app.connections(tenant_id,id)
    );
    ALTER TABLE app.demo_datasets ENABLE ROW LEVEL SECURITY;
    ALTER TABLE app.demo_resources ENABLE ROW LEVEL SECURITY;
    REVOKE ALL ON app.demo_datasets,app.demo_resources FROM PUBLIC,fincopilot_app;
    GRANT SELECT ON app.demo_datasets,app.demo_resources TO fincopilot_app;
    CREATE POLICY demo_owner ON app.demo_datasets FOR SELECT TO fincopilot_app
      USING(tenant_id=app.current_tenant_id() AND app.tenant_is_member(tenant_id)
        AND owner_user_id=app.tenant_actor_id());
    CREATE POLICY demo_owner ON app.demo_resources FOR SELECT TO fincopilot_app
      USING(tenant_id=app.current_tenant_id() AND EXISTS(SELECT 1 FROM app.demo_datasets d
        WHERE (d.tenant_id,d.id)=(demo_resources.tenant_id,demo_resources.dataset_id)));

    CREATE FUNCTION app.demo_require_environment(p_instance text) RETURNS void
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    BEGIN
      IF (SELECT count(*) FROM infra.environment_guard)<>1 OR NOT EXISTS(
        SELECT 1 FROM infra.environment_guard WHERE instance_id=p_instance AND data_mode='synthetic'
          AND ((environment='development' AND project='fincopilot-dev')
            OR (environment='review' AND project='fincopilot-review')))
      THEN RAISE EXCEPTION 'Demo environment denied' USING ERRCODE='42501'; END IF;
      PERFORM * FROM app.verify_tenant(app.current_tenant_id());
      IF NOT pg_try_advisory_xact_lock(hashtextextended(app.current_tenant_id()::text||':'||app.tenant_actor_id()::text,1010))
      THEN RAISE EXCEPTION 'Demo claim busy' USING ERRCODE='55P03'; END IF;
    END $$;
    REVOKE ALL ON FUNCTION app.demo_require_environment(text) FROM PUBLIC,fincopilot_app;

    CREATE FUNCTION app.demo_begin(p_id uuid,p_namespace uuid,p_config jsonb,p_instance text) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE d app.demo_datasets; resource record;
    BEGIN
      PERFORM app.demo_require_environment(p_instance);
      SELECT * INTO d FROM app.demo_datasets WHERE tenant_id=app.current_tenant_id()
        AND owner_user_id=app.tenant_actor_id() FOR UPDATE;
      IF FOUND THEN
        IF d.id<>p_id OR d.namespace_id<>p_namespace OR d.config<>p_config OR d.instance_id<>p_instance
        THEN RAISE EXCEPTION 'Reset active dataset before changing configuration' USING ERRCODE='40001'; END IF;
        FOR resource IN SELECT workspace_id FROM app.demo_resources
          WHERE tenant_id=d.tenant_id AND dataset_id=d.id LOOP
          PERFORM app.finance_require_owner(resource.workspace_id);
        END LOOP;
        RETURN d.id;
      END IF;
      IF jsonb_typeof(p_config)<>'object' OR octet_length(p_config::text)>2048
        OR NOT p_config ?& ARRAY['persona','months','seed','reference_date','version','income_minor','expense_minor']::text[]
        OR p_config - ARRAY['persona','months','seed','reference_date','version','income_minor','expense_minor']::text[] <> '{}'::jsonb
      THEN RAISE EXCEPTION 'Invalid demo configuration' USING ERRCODE='23514'; END IF;
      INSERT INTO app.provider_namespaces(id,tenant_id,provider,environment,configuration_ref)
        VALUES(p_namespace,app.current_tenant_id(),'mock','synthetic','p010-'||p_id::text);
      INSERT INTO app.demo_datasets(id,tenant_id,owner_user_id,namespace_id,instance_id,config,status,receipt)
        VALUES(p_id,app.current_tenant_id(),app.tenant_actor_id(),
        p_namespace,p_instance,p_config,'building',NULL);
      RETURN p_id;
    END $$;

    CREATE FUNCTION app.demo_register(p_id uuid,p_workspace uuid,p_connection uuid) RETURNS void
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE d app.demo_datasets;
    BEGIN
      SELECT * INTO d FROM app.demo_datasets WHERE tenant_id=app.current_tenant_id()
        AND owner_user_id=app.tenant_actor_id() AND id=p_id FOR UPDATE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Demo access denied' USING ERRCODE='42501'; END IF;
      PERFORM app.demo_require_environment(d.instance_id);
      IF d.status<>'building' THEN RAISE EXCEPTION 'Demo already active' USING ERRCODE='40001'; END IF;
      PERFORM app.finance_require_owner(p_workspace);
      PERFORM 1 FROM app.connections WHERE tenant_id=d.tenant_id AND id=p_connection
        AND workspace_id=p_workspace AND provider_namespace_id=d.namespace_id
        AND namespace=d.owner_user_id AND provider='mock' FOR UPDATE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Demo provenance denied' USING ERRCODE='42501'; END IF;
      INSERT INTO app.demo_resources VALUES(d.tenant_id,p_id,p_workspace,p_connection);
    END $$;

    CREATE FUNCTION app.demo_complete(p_id uuid,p_receipt jsonb) RETURNS void
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE d app.demo_datasets;
    BEGIN
      SELECT * INTO d FROM app.demo_datasets WHERE tenant_id=app.current_tenant_id()
        AND owner_user_id=app.tenant_actor_id() AND id=p_id FOR UPDATE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Demo access denied' USING ERRCODE='42501'; END IF;
      PERFORM app.demo_require_environment(d.instance_id);
      IF d.status<>'building' OR NOT EXISTS(SELECT 1 FROM app.demo_resources
        WHERE tenant_id=d.tenant_id AND dataset_id=d.id)
      THEN RAISE EXCEPTION 'Invalid demo transition' USING ERRCODE='23514'; END IF;
      IF jsonb_typeof(p_receipt)<>'object'
        OR NOT p_receipt ?& ARRAY['dataset_id','config','workspace_ids','account_count','transaction_count']::text[]
        OR p_receipt - ARRAY['dataset_id','config','workspace_ids','account_count','transaction_count']::text[] <> '{}'::jsonb
        OR p_receipt->>'dataset_id'<>p_id::text OR p_receipt->'config'<>d.config
      THEN RAISE EXCEPTION 'Invalid public demo receipt' USING ERRCODE='23514'; END IF;
      UPDATE app.demo_datasets SET receipt=p_receipt,status='active' WHERE id=d.id AND tenant_id=d.tenant_id;
    END $$;

    CREATE FUNCTION app.demo_reset(p_id uuid,p_instance text) RETURNS void
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE d app.demo_datasets; resource record; v_connection_ids uuid[]; v_account_ids uuid[]; v_transaction_ids uuid[]; v_workspace_ids uuid[]; v_workspace_id uuid;
    BEGIN
      PERFORM app.demo_require_environment(p_instance);
      SELECT * INTO d FROM app.demo_datasets WHERE tenant_id=app.current_tenant_id()
        AND owner_user_id=app.tenant_actor_id() AND id=p_id AND instance_id=p_instance FOR UPDATE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Demo access denied' USING ERRCODE='42501'; END IF;
      FOR resource IN SELECT r.workspace_id,r.connection_id FROM app.demo_resources r
        WHERE r.tenant_id=d.tenant_id AND r.dataset_id=d.id FOR UPDATE LOOP
        PERFORM app.finance_require_owner(resource.workspace_id);
        PERFORM 1 FROM app.connections c WHERE c.tenant_id=d.tenant_id AND c.id=resource.connection_id
          AND c.workspace_id=resource.workspace_id AND c.provider_namespace_id=d.namespace_id
          AND c.namespace=d.owner_user_id AND c.provider='mock' FOR UPDATE;
        IF NOT FOUND THEN RAISE EXCEPTION 'Demo provenance denied' USING ERRCODE='42501'; END IF;
      END LOOP;
      SELECT coalesce(array_agg(connection_id),'{}'::uuid[]) INTO v_connection_ids FROM app.demo_resources
        WHERE tenant_id=d.tenant_id AND dataset_id=d.id;
      SELECT coalesce(array_agg(DISTINCT workspace_id),'{}'::uuid[]) INTO v_workspace_ids FROM app.demo_resources
        WHERE tenant_id=d.tenant_id AND dataset_id=d.id;
      IF EXISTS(SELECT 1 FROM app.connections WHERE tenant_id=d.tenant_id AND provider_namespace_id=d.namespace_id
        AND NOT(id=ANY(v_connection_ids))) THEN RAISE EXCEPTION 'Unregistered source retained' USING ERRCODE='42501'; END IF;
      PERFORM id FROM app.accounts WHERE tenant_id=d.tenant_id AND connection_id=ANY(v_connection_ids) FOR UPDATE;
      SELECT coalesce(array_agg(id),'{}'::uuid[]) INTO v_account_ids FROM app.accounts
        WHERE tenant_id=d.tenant_id AND connection_id=ANY(v_connection_ids);
      PERFORM id FROM app.transactions WHERE tenant_id=d.tenant_id AND account_id=ANY(v_account_ids) FOR UPDATE;
      SELECT coalesce(array_agg(id),'{}'::uuid[]) INTO v_transaction_ids FROM app.transactions
        WHERE tenant_id=d.tenant_id AND account_id=ANY(v_account_ids);
      SET CONSTRAINTS ALL DEFERRED;
      UPDATE app.transactions SET active_allocation_set_id=NULL,effective_classification_id=NULL,
        allocation_state='unresolved' WHERE tenant_id=d.tenant_id AND id=ANY(v_transaction_ids);
      DELETE FROM app.transaction_allocations WHERE tenant_id=d.tenant_id AND set_id IN
        (SELECT id FROM app.allocation_sets WHERE tenant_id=d.tenant_id AND transaction_id=ANY(v_transaction_ids));
      DELETE FROM app.allocation_sets WHERE tenant_id=d.tenant_id AND transaction_id=ANY(v_transaction_ids);
      DELETE FROM app.classifications WHERE tenant_id=d.tenant_id AND transaction_id=ANY(v_transaction_ids);
      DELETE FROM app.transaction_versions WHERE tenant_id=d.tenant_id AND transaction_id=ANY(v_transaction_ids);
      DELETE FROM app.transactions WHERE tenant_id=d.tenant_id AND id=ANY(v_transaction_ids);
      DELETE FROM app.balance_snapshots WHERE tenant_id=d.tenant_id AND account_id=ANY(v_account_ids);
      DELETE FROM app.accounts WHERE tenant_id=d.tenant_id AND id=ANY(v_account_ids);
      DELETE FROM app.demo_resources WHERE tenant_id=d.tenant_id AND dataset_id=d.id;
      DELETE FROM app.connections WHERE tenant_id=d.tenant_id AND id=ANY(v_connection_ids);
      DELETE FROM app.demo_datasets WHERE tenant_id=d.tenant_id AND id=d.id;
      DELETE FROM app.provider_namespaces WHERE tenant_id=d.tenant_id AND id=d.namespace_id;
      FOREACH v_workspace_id IN ARRAY v_workspace_ids LOOP
        -- Remove only the exact registered empty shell. Preserve manual sources,
        -- external allocation targets and other members; never sweep an owner.
        IF NOT EXISTS(SELECT 1 FROM app.connections WHERE tenant_id=d.tenant_id AND workspace_id=v_workspace_id)
          AND NOT EXISTS(SELECT 1 FROM app.transaction_allocations WHERE tenant_id=d.tenant_id AND workspace_id=v_workspace_id)
          AND NOT EXISTS(SELECT 1 FROM app.memberships WHERE tenant_id=d.tenant_id AND workspace_id=v_workspace_id
            AND user_id<>d.owner_user_id) THEN
          BEGIN
            DELETE FROM app.business_entities WHERE tenant_id=d.tenant_id AND workspace_id=v_workspace_id;
            DELETE FROM app.memberships WHERE tenant_id=d.tenant_id AND workspace_id=v_workspace_id
              AND user_id=d.owner_user_id;
            DELETE FROM app.workspaces WHERE tenant_id=d.tenant_id AND id=v_workspace_id
              AND owner_user_id=d.owner_user_id;
          EXCEPTION WHEN foreign_key_violation THEN
            -- Restore the shell and metadata when another subsystem references it.
            NULL;
          END;
        END IF;
      END LOOP;
    END $$;
    """)
    for name, args in (("demo_begin", "uuid,uuid,jsonb,text"),
                       ("demo_register", "uuid,uuid,uuid"),
                       ("demo_complete", "uuid,jsonb"), ("demo_reset", "uuid,text")):
        op.execute(f"REVOKE ALL ON FUNCTION app.{name}({args}) FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{name}({args}) TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Owned demo history requires forward repair or protected restore")
