"""CR-0001 financial lineage. Applied predecessors remain immutable."""

from uuid import UUID

from alembic import op
from fincopilot_api.provider_namespace import verified_legacy_namespaces
from sqlalchemy import inspect, text

revision = "p0cr_0007"
down_revision = "p0cr_0006"
branch_labels = None
depends_on = None
TABLES = ("connections", "accounts", "transactions", "transaction_versions",
          "allocation_sets", "transaction_allocations", "classifications", "balance_snapshots")


def upgrade() -> None:
    db = op.get_bind()
    op.execute("LOCK TABLE " + ",".join("app."+t for t in (*TABLES, "workspaces", "memberships", "tenant_memberships")) + " IN ACCESS EXCLUSIVE MODE")
    config = op.get_context().config
    assert config is not None
    roots: dict[UUID, UUID] = dict(db.execute(text("SELECT c.id,w.tenant_id FROM app.connections c JOIN app.workspaces w ON w.id=c.workspace_id")).all())
    try:
        mapping = verified_legacy_namespaces(config.attributes.get("financial_namespace_mapping", []), roots)
    except ValueError:
        raise RuntimeError("Complete verified financial namespace mapping required") from None
    for table, actor in (("connections", "namespace"), ("allocation_sets", "actor_user_id"), ("classifications", "actor_user_id")):
        workspace = "workspace_id" if table == "connections" else "source_workspace_id"
        if db.execute(text(f"SELECT EXISTS(SELECT 1 FROM app.{table} f JOIN app.workspaces w ON w.id=f.{workspace} WHERE NOT EXISTS(SELECT 1 FROM app.tenant_memberships m WHERE m.tenant_id=w.tenant_id AND m.user_id=f.{actor}))")).scalar_one():
            raise RuntimeError("Historical actor tenant membership evidence required")
    # Snapshot actual predecessor constraints before expanding. Preserve every old FK.
    links = [(table, fk) for table in TABLES for fk in inspect(db).get_foreign_keys(table, schema="app")
             if fk["referred_table"] in (*TABLES, "workspaces")]
    op.execute("""
    CREATE TABLE app.provider_namespaces (
      id uuid PRIMARY KEY, tenant_id uuid NOT NULL REFERENCES app.tenants(id),
      provider text NOT NULL CHECK(provider='mock'), environment text NOT NULL CHECK(environment='synthetic'),
      configuration_ref varchar(63) NOT NULL CHECK(configuration_ref ~ '^[a-z][a-z0-9_-]{0,62}$'),
      status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','revoked')),
      UNIQUE(tenant_id,id,provider), UNIQUE(tenant_id,provider,environment,configuration_ref)
    );
    ALTER TABLE app.provider_namespaces ENABLE ROW LEVEL SECURITY;
    ALTER TABLE app.provider_namespaces FORCE ROW LEVEL SECURITY;
    CREATE POLICY migration_maintenance ON app.provider_namespaces TO fincopilot_migrator USING(true) WITH CHECK(true);
    CREATE POLICY selected_metadata ON app.provider_namespaces FOR SELECT TO fincopilot_app
      USING(tenant_id=app.current_tenant_id() AND app.tenant_is_member(tenant_id) AND status='active');
    REVOKE ALL ON app.provider_namespaces FROM PUBLIC,fincopilot_app;
    GRANT SELECT ON app.provider_namespaces TO fincopilot_app;
    CREATE FUNCTION app.namespace_identity_immutable() RETURNS trigger LANGUAGE plpgsql
      SECURITY INVOKER SET search_path=pg_catalog AS $$ BEGIN
      IF ROW(NEW.id,NEW.tenant_id,NEW.provider,NEW.environment,NEW.configuration_ref)
         IS DISTINCT FROM ROW(OLD.id,OLD.tenant_id,OLD.provider,OLD.environment,OLD.configuration_ref)
      THEN RAISE EXCEPTION 'Immutable namespace identity' USING ERRCODE='23514'; END IF;
      RETURN NEW; END $$;
    REVOKE ALL ON FUNCTION app.namespace_identity_immutable() FROM PUBLIC,fincopilot_app;
    CREATE TRIGGER immutable_namespace BEFORE UPDATE ON app.provider_namespaces
      FOR EACH ROW EXECUTE FUNCTION app.namespace_identity_immutable();
    """)
    for identity in set(mapping.values()):
        db.execute(text("INSERT INTO app.provider_namespaces(id,tenant_id,provider,environment,configuration_ref) VALUES (:id,:tenant,:provider,:environment,:ref)"),
                   {"id": identity.namespace_id, "tenant": identity.tenant_id, "provider": identity.provider,
                    "environment": identity.environment, "ref": identity.configuration_ref})
    for table in TABLES:
        op.execute(f"ALTER TABLE app.{table} ADD COLUMN tenant_id uuid")
        column = "workspace_id" if table == "connections" else "source_workspace_id"
        op.execute(f"UPDATE app.{table} f SET tenant_id=w.tenant_id FROM app.workspaces w WHERE w.id=f.{column}")
        op.execute("SET CONSTRAINTS ALL IMMEDIATE")
        op.execute(f"ALTER TABLE app.{table} ALTER COLUMN tenant_id SET NOT NULL")
        op.create_foreign_key(f"{table}_tenant_root", table, "tenants", ["tenant_id"], ["id"], source_schema="app", referent_schema="app")
        op.create_unique_constraint(f"{table}_tenant_identity", table, ["tenant_id", "id"], schema="app")
        op.execute(f"CREATE TRIGGER immutable_tenant BEFORE UPDATE ON app.{table} FOR EACH ROW EXECUTE FUNCTION app.workspace_root_immutable()")
        op.execute(f"CREATE INDEX {table}_tenant_source ON app.{table}(tenant_id,{column},id)")
    op.execute("ALTER TABLE app.connections ADD COLUMN provider_namespace_id uuid")
    for connection, identity in mapping.items():
        db.execute(text("UPDATE app.connections SET provider_namespace_id=:ns WHERE id=:id"), {"ns": identity.namespace_id, "id": connection})
    op.execute("ALTER TABLE app.connections ALTER COLUMN provider_namespace_id SET NOT NULL")
    op.create_foreign_key("connection_provider_scope", "connections", "provider_namespaces",
                          ["tenant_id", "provider_namespace_id", "provider"], ["tenant_id", "id", "provider"], source_schema="app", referent_schema="app")
    op.drop_constraint("connections_provider_namespace_external_id_key", "connections", type_="unique", schema="app")
    op.create_unique_constraint("connection_scoped_identity", "connections", ["tenant_id", "provider_namespace_id", "provider", "namespace", "external_id"], schema="app")
    # Every old financial parent/target/revision/currency relation gets a tenant pair.
    existing: set[tuple[str, tuple[str, ...]]] = {(table, ("tenant_id", "id")) for table in (*TABLES, "workspaces")}
    for index, (table, fk) in enumerate(links):
        parent = fk["referred_table"]
        target = ["tenant_id", *fk["referred_columns"]]
        signature = (parent, tuple(target))
        if signature not in existing:
            op.create_unique_constraint(f"cr7_parent_{index}", parent, target, schema="app")
            existing.add(signature)
        options = fk.get("options", {})
        op.create_foreign_key(f"cr7_link_{index}", table, parent, ["tenant_id", *fk["constrained_columns"]], target,
                              source_schema="app", referent_schema="app", deferrable=options.get("deferrable"), initially=options.get("initially"))
    for table, actor in (("connections", "namespace"), ("allocation_sets", "actor_user_id"), ("classifications", "actor_user_id")):
        op.create_foreign_key(f"{table}_tenant_actor", table, "tenant_memberships", ["tenant_id", actor], ["tenant_id", "user_id"], source_schema="app", referent_schema="app")
    for table in TABLES:
        column = "workspace_id" if table == "connections" else "source_workspace_id"
        op.execute(f"DROP POLICY source_owner_read ON app.{table}")
        op.execute(f"CREATE POLICY tenant_source_owner_read ON app.{table} FOR SELECT TO fincopilot_app USING(tenant_id=app.current_tenant_id() AND app.tenant_is_member(tenant_id) AND EXISTS(SELECT 1 FROM app.workspaces w WHERE (w.tenant_id,w.id)=({table}.tenant_id,{table}.{column}) AND w.owner_user_id=app.tenant_actor_id()))")
    op.execute(WRITERS)
    op.execute("SET CONSTRAINTS ALL DEFERRED")
    for name, args in (("finance_connection", "uuid,uuid,text"), ("finance_account", "uuid,uuid,jsonb"),
                       ("finance_import", "uuid,uuid,text,integer,jsonb"), ("finance_finalize", "uuid,uuid,integer,integer,jsonb"),
                       ("finance_classify", "uuid,uuid,jsonb"), ("finance_balance", "uuid,uuid,text,jsonb")):
        op.execute(f"REVOKE ALL ON FUNCTION app.{name}({args}) FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION app.{name}({args}) TO fincopilot_app")


def downgrade() -> None:
    raise RuntimeError("Financial tenant history requires reviewed forward repair or protected restore")


WRITERS = r"""
    CREATE FUNCTION app.finance_require_namespace(p_namespace uuid) RETURNS void
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$ BEGIN
      PERFORM 1 FROM app.provider_namespaces WHERE tenant_id=app.current_tenant_id()
        AND id=p_namespace AND status='active' FOR SHARE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
    END $$;
    REVOKE ALL ON FUNCTION app.finance_require_namespace(uuid) FROM PUBLIC,fincopilot_app;
    CREATE OR REPLACE FUNCTION app.finance_require_owner(p_workspace uuid) RETURNS void
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    BEGIN
      PERFORM * FROM app.verify_tenant(app.current_tenant_id());
      PERFORM 1 FROM app.workspaces w JOIN app.memberships m
        ON (m.tenant_id,m.workspace_id)=(w.tenant_id,w.id)
        WHERE w.tenant_id=app.current_tenant_id() AND w.id=p_workspace
        AND w.owner_user_id=app.tenant_actor_id() AND m.user_id=app.tenant_actor_id()
        AND m.role='Owner' FOR SHARE OF w,m;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
    END $$;
    CREATE OR REPLACE FUNCTION app.finance_lock_transaction(p_workspace uuid,p_id uuid) RETURNS app.transactions
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE t app.transactions;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
      SELECT * INTO t FROM app.transactions WHERE tenant_id=app.current_tenant_id() AND id=p_id AND source_workspace_id=p_workspace FOR UPDATE;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
      RETURN t;
    END $$;
    DROP FUNCTION app.finance_connection(uuid,text);
    CREATE OR REPLACE FUNCTION app.finance_connection(p_workspace uuid,p_namespace uuid,p_external text) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE result uuid; existing_workspace uuid;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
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
      SELECT * INTO c FROM app.connections WHERE tenant_id=app.current_tenant_id() AND id=p_connection;
      IF NOT FOUND THEN RAISE EXCEPTION 'Access denied' USING ERRCODE='42501'; END IF;
      PERFORM app.finance_require_owner(c.workspace_id);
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
    CREATE OR REPLACE FUNCTION app.finance_finalize(p_workspace uuid,p_id uuid,p_source integer,p_allocation integer,p_parts jsonb) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE t app.transactions; v app.transaction_versions; result uuid; part jsonb; position integer=0; total numeric=0; amount bigint;
    BEGIN
      t=app.finance_lock_transaction(p_workspace,p_id);
      IF t.source_revision IS DISTINCT FROM p_source OR t.allocation_revision IS DISTINCT FROM p_allocation THEN RAISE EXCEPTION 'Revision conflict' USING ERRCODE='40001'; END IF;
      SELECT * INTO STRICT v FROM app.transaction_versions WHERE tenant_id=app.current_tenant_id() AND transaction_id=t.id AND revision=t.source_revision;
      IF v.status='removed' OR jsonb_typeof(p_parts) IS DISTINCT FROM 'array' OR jsonb_array_length(p_parts) NOT BETWEEN 1 AND 100
        THEN RAISE EXCEPTION 'Invalid allocation set' USING ERRCODE='23514'; END IF;
      INSERT INTO app.allocation_sets(tenant_id,transaction_id,source_workspace_id,revision,source_revision,amount_minor,currency,currency_exponent,actor_user_id)
        VALUES(app.current_tenant_id(),t.id,t.source_workspace_id,t.allocation_revision+1,t.source_revision,v.amount_minor,t.currency,t.currency_exponent,app.authenticated_user_id()) RETURNING id INTO result;
      FOR part IN SELECT value FROM jsonb_array_elements(p_parts) LOOP
        PERFORM app.finance_require_owner((part->>'workspace_id')::uuid);
        IF jsonb_typeof(part->'amount_minor') IS DISTINCT FROM 'string' OR part->>'currency' IS DISTINCT FROM t.currency
          OR (part->>'currency_exponent')::integer IS DISTINCT FROM t.currency_exponent THEN RAISE EXCEPTION 'Allocation currency/amount invalid' USING ERRCODE='23514'; END IF;
        amount=(part->>'amount_minor')::bigint;
        IF (v.amount_minor<0 AND amount>=0) OR (v.amount_minor>0 AND amount<=0) OR (v.amount_minor=0 AND (amount<>0 OR jsonb_array_length(p_parts)<>1))
          THEN RAISE EXCEPTION 'Allocation sign invalid' USING ERRCODE='23514'; END IF;
        total=total+amount::numeric;
        INSERT INTO app.transaction_allocations(tenant_id,set_id,source_workspace_id,ordinal,workspace_id,amount_minor,currency,currency_exponent,purpose)
          VALUES(app.current_tenant_id(),result,t.source_workspace_id,position,(part->>'workspace_id')::uuid,amount,t.currency,t.currency_exponent,part->>'purpose');
        position=position+1;
      END LOOP;
      IF total<>v.amount_minor::numeric THEN RAISE EXCEPTION 'Allocation sum invalid' USING ERRCODE='23514'; END IF;
      UPDATE app.transactions SET active_allocation_set_id=result,allocation_state='finalized',allocation_revision=allocation_revision+1 WHERE tenant_id=app.current_tenant_id() AND id=t.id;
      RETURN result;
    END $$;
    CREATE OR REPLACE FUNCTION app.finance_classify(p_workspace uuid,p_id uuid,p_data jsonb) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE t app.transactions; previous app.classifications; result uuid; confidence numeric; source text;
    BEGIN
      t=app.finance_lock_transaction(p_workspace,p_id); source=p_data->>'provenance';
      IF t.source_revision IS DISTINCT FROM (p_data->>'source_revision')::integer OR t.classification_revision IS DISTINCT FROM (p_data->>'classification_revision')::integer
        THEN RAISE EXCEPTION 'Classification revision conflict' USING ERRCODE='40001'; END IF;
      IF source NOT IN ('bank_provider','fingoal','internal_rule','ml_model','llm_suggestion','user_confirmed') OR source IS NULL
        THEN RAISE EXCEPTION 'Unsupported classification authority' USING ERRCODE='23514'; END IF;
      IF p_data->>'confidence' IS NOT NULL THEN
        IF jsonb_typeof(p_data->'confidence')<>'string' THEN RAISE EXCEPTION 'Confidence requires exact text' USING ERRCODE='23514'; END IF;
        confidence=(p_data->>'confidence')::numeric;
        IF confidence<0 OR confidence>1 OR scale(confidence)>6 THEN RAISE EXCEPTION 'Invalid confidence' USING ERRCODE='23514'; END IF;
      END IF;
      IF source='user_confirmed' AND (confidence IS NOT NULL OR p_data->>'model_version' IS NOT NULL) THEN RAISE EXCEPTION 'User decision is not a model score' USING ERRCODE='23514'; END IF;
      INSERT INTO app.classifications(tenant_id,transaction_id,source_workspace_id,revision,source_revision,purpose,category,economic_type,tax_review_status,provenance,confidence,model_version,review_status,actor_user_id)
        VALUES(app.current_tenant_id(),t.id,t.source_workspace_id,t.classification_revision+1,t.source_revision,p_data->>'purpose',p_data->>'category',p_data->>'economic_type',p_data->>'tax_review_status',source,confidence,p_data->>'model_version',
          CASE WHEN source='user_confirmed' THEN 'user_confirmed' ELSE 'suggested' END,app.authenticated_user_id()) RETURNING id INTO result;
      SELECT * INTO previous FROM app.classifications WHERE tenant_id=app.current_tenant_id() AND id=t.effective_classification_id;
      UPDATE app.transactions SET classification_revision=classification_revision+1,
        effective_classification_id=CASE WHEN previous.provenance='user_confirmed' AND source<>'user_confirmed' THEN effective_classification_id ELSE result END WHERE tenant_id=app.current_tenant_id() AND id=t.id;
      RETURN result;
    END $$;
    CREATE OR REPLACE FUNCTION app.finance_balance(p_workspace uuid,p_account uuid,p_ref text,p_data jsonb) RETURNS uuid
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE a app.accounts; result uuid; old app.balance_snapshots; current_value bigint; available_value bigint; limit_value bigint; credit_value bigint; observed timestamptz;
    BEGIN
      PERFORM app.finance_require_owner(p_workspace);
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
    CREATE OR REPLACE FUNCTION app.finance_validate_set() RETURNS trigger
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE set_id uuid; s app.allocation_sets; v app.transaction_versions; total numeric; number integer; valid boolean;
    BEGIN
      IF TG_TABLE_NAME='allocation_sets' THEN set_id=CASE WHEN TG_OP='DELETE' THEN OLD.id ELSE NEW.id END;
      ELSE set_id=CASE WHEN TG_OP='DELETE' THEN OLD.set_id ELSE NEW.set_id END; END IF;
      SELECT * INTO s FROM app.allocation_sets WHERE id=set_id; IF NOT FOUND THEN RETURN NULL; END IF;
      SELECT * INTO STRICT v FROM app.transaction_versions WHERE tenant_id=s.tenant_id AND transaction_id=s.transaction_id AND revision=s.source_revision;
      SELECT count(*),sum(amount_minor::numeric),bool_and(CASE WHEN s.amount_minor<0 THEN amount_minor<0 WHEN s.amount_minor>0 THEN amount_minor>0 ELSE amount_minor=0 END)
        INTO number,total,valid FROM app.transaction_allocations WHERE tenant_id=s.tenant_id AND transaction_allocations.set_id=s.id;
      IF number NOT BETWEEN 1 AND 100 OR total IS DISTINCT FROM s.amount_minor::numeric OR valid IS DISTINCT FROM true
        OR (s.amount_minor=0 AND number<>1) OR s.amount_minor<>v.amount_minor OR s.currency<>v.currency OR s.currency_exponent<>v.currency_exponent
        THEN RAISE EXCEPTION 'Deferred allocation invariant failed' USING ERRCODE='23514'; END IF;
      RETURN NULL;
    END $$;
    CREATE OR REPLACE FUNCTION app.finance_validate_active() RETURNS trigger
    LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
    DECLARE t app.transactions; s app.allocation_sets; v app.transaction_versions;
    BEGIN
      SELECT * INTO t FROM app.transactions WHERE id=NEW.id;
      IF NOT FOUND OR t.active_allocation_set_id IS NULL THEN RETURN NULL; END IF;
      SELECT * INTO STRICT s FROM app.allocation_sets WHERE tenant_id=t.tenant_id AND id=t.active_allocation_set_id;
      SELECT * INTO STRICT v FROM app.transaction_versions WHERE tenant_id=t.tenant_id AND transaction_id=t.id AND revision=t.source_revision;
      IF s.transaction_id<>t.id OR s.revision<>t.allocation_revision OR s.amount_minor<>v.amount_minor OR s.currency<>v.currency OR s.currency_exponent<>v.currency_exponent OR v.status='removed'
        THEN RAISE EXCEPTION 'Active allocation/source mismatch' USING ERRCODE='23514'; END IF;
      RETURN NULL;
    END $$;

"""
