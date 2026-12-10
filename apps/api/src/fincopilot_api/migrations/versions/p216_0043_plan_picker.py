"""Bounded current-Owner saved-plan read for Today; no financial state rewrite."""

from alembic import op

revision = "p216_0043"
down_revision = "p216_merge1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(r"""
CREATE FUNCTION app.planning_plan_list(p_workspace uuid) RETURNS SETOF jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE r record; BEGIN
 PERFORM app.analytics_owner_authority(ARRAY[p_workspace]);
 FOR r IN SELECT id FROM app.planning_plans
  WHERE tenant_id=app.current_tenant_id() AND workspace_id=p_workspace
   AND owner_id=app.tenant_actor_id() ORDER BY id LIMIT 25 LOOP
  -- Recheck every plan's current source/account/consent proof, not just membership.
  RETURN NEXT app.planning_plan_read(p_workspace,r.id);
 END LOOP;
END $$;
REVOKE ALL ON FUNCTION app.planning_plan_list(uuid) FROM PUBLIC,fincopilot_app;
DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker')
 THEN REVOKE ALL ON FUNCTION app.planning_plan_list(uuid) FROM fincopilot_worker; END IF;END $$;
GRANT EXECUTE ON FUNCTION app.planning_plan_list(uuid) TO fincopilot_app;
""")


def downgrade() -> None:
    op.execute("DROP FUNCTION app.planning_plan_list(uuid)")
