"""Hydrate private contribution facts through the unchanged attribution guard."""

from alembic import op
from fincopilot_api.migrations.versions.p206_0037_contributions import (
    FUNCTIONS as SEALED_CONTRIBUTIONS_SQL,
)

revision = "p221_0047"
down_revision = "p221_0046"
branch_labels = None
depends_on = None

# Preserve the original private helper as the exact non-destructive rollback
# target. Public whole-window/batch functions and their grants are untouched.
LEGACY_SOURCE_SQL = SEALED_CONTRIBUTIONS_SQL.split("\nCREATE FUNCTION app.contribution_inputs(", 1)[
    0
].replace(
    "CREATE FUNCTION app.contribution_source(",
    "CREATE OR REPLACE FUNCTION app.contribution_source(",
    1,
)


def upgrade() -> None:
    # A missing predecessor must not create a new default-PUBLIC function.
    op.execute("SELECT 'app.contribution_source(uuid[],uuid[],uuid,text)'::regprocedure")
    op.execute(SOURCE_SQL)


def downgrade() -> None:
    op.execute("SELECT 'app.contribution_source(uuid[],uuid[],uuid,text)'::regprocedure")
    op.execute(LEGACY_SOURCE_SQL)


SOURCE_SQL = r"""
CREATE OR REPLACE FUNCTION app.contribution_source(p_ids uuid[],p_accounts uuid[],p_id uuid,p_currency text)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE v_value jsonb;v_workspace uuid;v_account uuid;
BEGIN
 -- Preserve the original invalid-source validation order without hydrating an
 -- unselected financial record, including under an invalid current tenant.
 IF p_id IS NULL THEN
  PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
  PERFORM * FROM app.verify_tenant(app.current_tenant_id());
  RAISE EXCEPTION 'Invalid relationship selection' USING ERRCODE='23514';
 END IF;
 -- Public parents retain transfer_guard. This private helper independently
 -- locks their complete current Owner/consent roots before source hydration.
 PERFORM app.analytics_owner_authority(p_ids);
 SELECT t.source_workspace_id,t.account_id INTO v_workspace,v_account FROM app.transactions t
  WHERE t.tenant_id=app.current_tenant_id() AND t.id=p_id
   AND t.source_workspace_id=ANY(p_ids) AND t.account_id=ANY(p_accounts) FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Contribution access denied' USING ERRCODE='42501';END IF;
 -- Keep the actual financial/source locking path, including current Owner,
 -- policy consent and canonical-alias refusal. No new raw-read authority.
 v_value=app.attribution_snapshot(p_id);
 IF v_value IS NULL OR(v_value->>'id')::uuid IS DISTINCT FROM p_id
  OR(v_value->>'workspace_id')::uuid IS DISTINCT FROM v_workspace
  OR(v_value->>'account_id')::uuid IS DISTINCT FROM v_account
  OR NOT((v_value->>'account_id')::uuid=ANY(p_accounts))
  OR(p_currency IS NOT NULL AND v_value->>'currency'<>p_currency)
 THEN RAISE EXCEPTION 'Contribution access denied' USING ERRCODE='42501';END IF;
 IF EXISTS(SELECT 1 FROM app.reconciliation_transaction_links
  WHERE tenant_id=app.current_tenant_id() AND transaction_id=p_id)
 THEN RAISE EXCEPTION 'Contribution source changed' USING ERRCODE='40001';END IF;
 RETURN v_value;
END $$;
"""
