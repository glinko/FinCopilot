"""Erase obsolete source connection proofs without removing shared namespace fences."""

from alembic import op

revision = "p222_0051"
down_revision = "p222_0050"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Preserve the existing function identity, callers and restricted grants.
    op.execute(STAFF_CLEAR_WORKSPACE)


def downgrade() -> None:
    raise RuntimeError("Preserve scoped proof erasure: use forward repair or protected restore")


STAFF_CLEAR_WORKSPACE = r"""
CREATE OR REPLACE FUNCTION app.staff_clear_workspace(p_tenant uuid,p_workspace uuid,p_accounts uuid[] DEFAULT NULL) RETURNS integer
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE removed integer=0;affected integer;ids uuid[];
BEGIN
 IF p_accounts IS NULL THEN
  SELECT coalesce(array_agg(id),'{}') INTO ids FROM app.accounts WHERE tenant_id=p_tenant AND source_workspace_id=p_workspace;
 ELSE ids=p_accounts;END IF;
 DELETE FROM app.staff_analysis_requests WHERE ctid IN(SELECT ctid FROM app.staff_analysis_requests WHERE tenant_id=p_tenant AND p_workspace=ANY(workspace_ids) LIMIT 128);
 GET DIAGNOSTICS removed=ROW_COUNT;IF removed>0 THEN RETURN removed;END IF;
 DELETE FROM app.staff_analysis_audit WHERE ctid IN(SELECT ctid FROM app.staff_analysis_audit WHERE tenant_id=p_tenant AND workspace_ids=ARRAY[p_workspace] LIMIT 128);
 GET DIAGNOSTICS removed=ROW_COUNT;IF removed>0 THEN RETURN removed;END IF;
 UPDATE app.staff_analysis_audit SET workspace_ids=array_remove(workspace_ids,p_workspace) WHERE ctid IN(SELECT ctid FROM app.staff_analysis_audit WHERE tenant_id=p_tenant AND p_workspace=ANY(workspace_ids) LIMIT 128);
 GET DIAGNOSTICS removed=ROW_COUNT;IF removed>0 THEN RETURN removed;END IF;
 DELETE FROM app.staff_analysis_delegations WHERE tenant_id=p_tenant AND account_ids<@ids;
 GET DIAGNOSTICS affected=ROW_COUNT;removed=removed+affected;
 UPDATE app.staff_analysis_delegations SET account_ids=ARRAY(SELECT x FROM unnest(account_ids) x WHERE NOT x=ANY(ids)),active=false,revision=revision+1
  WHERE tenant_id=p_tenant AND account_ids&&ids;
 GET DIAGNOSTICS affected=ROW_COUNT;removed=removed+affected;
 DELETE FROM app.staff_analysis_agreements WHERE tenant_id=p_tenant AND workspace_ids=ARRAY[p_workspace];
 GET DIAGNOSTICS affected=ROW_COUNT;removed=removed+affected;
 UPDATE app.staff_analysis_agreements SET workspace_ids=array_remove(workspace_ids,p_workspace),account_ids=ARRAY(SELECT x FROM unnest(account_ids) x WHERE NOT x=ANY(ids)),
  authority=authority-p_workspace::text-ARRAY(SELECT 'account:'||x::text FROM unnest(ids) x)
   -- Only erased-source connection proofs are obsolete. Shared namespace
   -- generations and retained-source proofs still fence current staff reads.
   -ARRAY(SELECT 'connection:'||c.id::text FROM app.connections c
     WHERE c.tenant_id=p_tenant AND c.workspace_id=p_workspace
      AND(p_accounts IS NULL OR EXISTS(SELECT 1 FROM app.accounts a
       WHERE a.tenant_id=p_tenant AND a.connection_id=c.id AND a.id=ANY(ids)))
     UNION
     -- Demo reset passes captured account IDs after predecessor parent cleanup.
     -- Their original account proof supplies the same connection coordinate.
     SELECT 'connection:'||(authority->('account:'||x::text)->>0) FROM unnest(ids) x
      WHERE authority ? ('account:'||x::text)),revision=revision+1
  WHERE tenant_id=p_tenant AND p_workspace=ANY(workspace_ids);
 GET DIAGNOSTICS affected=ROW_COUNT;removed=removed+affected;
 DELETE FROM app.staff_analysis_source_rights WHERE tenant_id=p_tenant AND workspace_ids=ARRAY[p_workspace];
 GET DIAGNOSTICS affected=ROW_COUNT;removed=removed+affected;
 UPDATE app.staff_analysis_source_rights SET workspace_ids=array_remove(workspace_ids,p_workspace),authority=authority-p_workspace::text,revision=revision+1
  WHERE tenant_id=p_tenant AND p_workspace=ANY(workspace_ids);
 GET DIAGNOSTICS affected=ROW_COUNT;RETURN removed+affected;
END $$;
"""
