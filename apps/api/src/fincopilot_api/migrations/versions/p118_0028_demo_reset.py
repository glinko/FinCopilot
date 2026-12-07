"""Bound demo reset statements while enforcing transaction-wide completion."""

from alembic import op

revision = "p118_0028"
down_revision = "p119_0027"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(r"""
-- This marker can never survive a committed transaction. Only the existing
-- finalizer's dataset deletion can remove it through this private FK cascade.
CREATE TABLE app.demo_reset_batches(
 tenant_id uuid NOT NULL,dataset_id uuid NOT NULL,
 PRIMARY KEY(tenant_id,dataset_id),
 FOREIGN KEY(tenant_id,dataset_id) REFERENCES app.demo_datasets(tenant_id,id) ON DELETE CASCADE
);
ALTER TABLE app.demo_reset_batches ENABLE ROW LEVEL SECURITY;
ALTER TABLE app.demo_reset_batches FORCE ROW LEVEL SECURITY;
CREATE POLICY migration_maintenance ON app.demo_reset_batches TO fincopilot_migrator USING(true) WITH CHECK(true);
REVOKE ALL ON app.demo_reset_batches FROM PUBLIC,fincopilot_app;
CREATE FUNCTION app.demo_reset_complete() RETURNS trigger LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF EXISTS(SELECT 1 FROM app.demo_reset_batches WHERE tenant_id=NEW.tenant_id AND dataset_id=NEW.dataset_id) THEN
  RAISE EXCEPTION 'Incomplete demo reset' USING ERRCODE='23514';
 END IF;
 RETURN NULL;
END $$;
REVOKE ALL ON FUNCTION app.demo_reset_complete() FROM PUBLIC,fincopilot_app;
CREATE CONSTRAINT TRIGGER demo_reset_complete AFTER INSERT ON app.demo_reset_batches
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION app.demo_reset_complete();

CREATE FUNCTION app.demo_reset_batch(p_id uuid,p_instance text) RETURNS integer LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE d app.demo_datasets;resource record;v_connection_ids uuid[];v_account_ids uuid[];v_transaction_ids uuid[];removed_count integer;
BEGIN
 -- Exactly the existing reset's environment, actor, provenance and source gates.
 PERFORM app.demo_require_environment(p_instance);
 SELECT * INTO d FROM app.demo_datasets WHERE tenant_id=app.current_tenant_id()
  AND owner_user_id=app.tenant_actor_id() AND id=p_id AND instance_id=p_instance FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Demo access denied' USING ERRCODE='42501'; END IF;
 FOR resource IN SELECT r.workspace_id,r.connection_id FROM app.demo_resources r
  WHERE r.tenant_id=d.tenant_id AND r.dataset_id=d.id ORDER BY r.connection_id FOR UPDATE LOOP
  PERFORM app.finance_require_owner(resource.workspace_id);
  PERFORM 1 FROM app.connections c WHERE c.tenant_id=d.tenant_id AND c.id=resource.connection_id
   AND c.workspace_id=resource.workspace_id AND c.provider_namespace_id=d.namespace_id
   AND c.namespace=d.owner_user_id AND c.provider='mock' FOR UPDATE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Demo provenance denied' USING ERRCODE='42501'; END IF;
 END LOOP;
 SELECT coalesce(array_agg(connection_id),'{}'::uuid[]) INTO v_connection_ids FROM app.demo_resources
  WHERE tenant_id=d.tenant_id AND dataset_id=d.id;
 IF EXISTS(SELECT 1 FROM app.connections WHERE tenant_id=d.tenant_id AND provider_namespace_id=d.namespace_id
  AND NOT(id=ANY(v_connection_ids))) THEN RAISE EXCEPTION 'Unregistered source retained' USING ERRCODE='42501'; END IF;
 -- Locks persist across batches, blocking new account/transaction FK inserts.
 PERFORM id FROM app.accounts WHERE tenant_id=d.tenant_id AND connection_id=ANY(v_connection_ids) ORDER BY id FOR UPDATE;
 SELECT coalesce(array_agg(id),'{}'::uuid[]) INTO v_account_ids FROM app.accounts
  WHERE tenant_id=d.tenant_id AND connection_id=ANY(v_connection_ids);
 SELECT coalesce(array_agg(id),'{}'::uuid[]) INTO v_transaction_ids FROM (
  SELECT id FROM app.transactions WHERE tenant_id=d.tenant_id AND account_id=ANY(v_account_ids)
  ORDER BY id LIMIT 128 FOR UPDATE
 ) bounded;
 removed_count=cardinality(v_transaction_ids);
 IF removed_count=0 THEN RETURN 0; END IF;
 SET CONSTRAINTS ALL DEFERRED;
 INSERT INTO app.demo_reset_batches VALUES(d.tenant_id,d.id) ON CONFLICT DO NOTHING;
 UPDATE app.transactions SET active_allocation_set_id=NULL,effective_classification_id=NULL,
  allocation_state='unresolved' WHERE tenant_id=d.tenant_id AND id=ANY(v_transaction_ids);
 DELETE FROM app.transaction_allocations WHERE tenant_id=d.tenant_id AND set_id IN
  (SELECT id FROM app.allocation_sets WHERE tenant_id=d.tenant_id AND transaction_id=ANY(v_transaction_ids));
 DELETE FROM app.allocation_sets WHERE tenant_id=d.tenant_id AND transaction_id=ANY(v_transaction_ids);
 DELETE FROM app.classifications WHERE tenant_id=d.tenant_id AND transaction_id=ANY(v_transaction_ids);
 DELETE FROM app.transaction_versions WHERE tenant_id=d.tenant_id AND transaction_id=ANY(v_transaction_ids);
 DELETE FROM app.transactions WHERE tenant_id=d.tenant_id AND id=ANY(v_transaction_ids);
 RETURN removed_count;
END $$;
REVOKE ALL ON FUNCTION app.demo_reset_batch(uuid,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.demo_reset_batch(uuid,text) TO fincopilot_app;
""")


def downgrade() -> None:
    raise RuntimeError("Atomic demo reset requires reviewed forward repair or protected restore")
