"""Reuse the explicit locked Owner roots without duplicate helper execution."""

from alembic import op
from fincopilot_api.migrations.versions.p202_0033_analytics import FUNCTIONS as SEALED_ANALYTICS_SQL

revision = "p221_0046"
down_revision = "p221_0045"
branch_labels = None
depends_on = None

# The original definition is immutable migration evidence and the exact rollback
# target. Its recipient function and original grants are not replayed.
LEGACY_AUTHORITY_SQL = SEALED_ANALYTICS_SQL.split(
    "\nCREATE FUNCTION app.analytics_recipient_selected(", 1
)[0].replace(
    "CREATE FUNCTION app.analytics_owner_authority(",
    "CREATE OR REPLACE FUNCTION app.analytics_owner_authority(",
    1,
)


def upgrade() -> None:
    # CREATE OR REPLACE preserves this established function's OID and ACL.
    # A damaged predecessor must fail, rather than create a PUBLIC executable.
    op.execute("SELECT 'app.analytics_owner_authority(uuid[])'::regprocedure")
    op.execute(AUTHORITY_SQL)


def downgrade() -> None:
    op.execute("SELECT 'app.analytics_owner_authority(uuid[])'::regprocedure")
    op.execute(LEGACY_AUTHORITY_SQL)


AUTHORITY_SQL = r"""
CREATE OR REPLACE FUNCTION app.analytics_owner_authority(p_ids uuid[]) RETURNS text
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE tenant uuid=app.current_tenant_id();actor uuid=app.tenant_actor_id();
 scope jsonb;proof jsonb='[]';selected uuid;owner app.memberships;workspace app.workspaces;consent app.consents;
BEGIN
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||tenant::text,0));
 SELECT to_jsonb(v) INTO scope FROM app.verify_tenant(tenant) v;
 IF p_ids IS NULL OR cardinality(p_ids) NOT BETWEEN 1 AND 100 OR array_ndims(p_ids)<>1
  OR EXISTS(SELECT 1 FROM unnest(p_ids) x(id) WHERE id IS NULL) THEN
  RAISE EXCEPTION 'Invalid analytics selection' USING ERRCODE='23514';END IF;
 FOR selected IN SELECT DISTINCT id FROM unnest(p_ids) x(id) ORDER BY id LOOP
  -- These explicit locks cover the same Owner and current consent predicates
  -- as the old nested helpers. The tenant roots are already verified and held.
  SELECT * INTO workspace FROM app.workspaces WHERE tenant_id=tenant AND id=selected AND owner_user_id=actor FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics access denied' USING ERRCODE='42501';END IF;
  SELECT * INTO owner FROM app.memberships WHERE tenant_id=tenant AND workspace_id=selected AND user_id=actor AND role='Owner' FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics access denied' USING ERRCODE='42501';END IF;
  SELECT * INTO consent FROM app.consents WHERE tenant_id=tenant AND workspace_id=selected AND grantor_user_id=actor
   AND purpose='financial_data' AND policy_version='phase0-synthetic-v1' AND revoked_at IS NULL FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Analytics access denied' USING ERRCODE='42501';END IF;
  proof=proof||jsonb_build_array(jsonb_build_array(selected,workspace.version,workspace.event_generation,
   owner.id,owner.disclosure_version,consent.id,consent.revision));
 END LOOP;
 RETURN encode(sha256(convert_to(jsonb_build_array(actor,scope,proof)::text,'UTF8')),'hex');
END $$;
"""
