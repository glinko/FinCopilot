"""Private complete Profile cardinality proof for explicit Owner status reads."""

from alembic import op

revision = "p225_0059"
down_revision = "p241_0058"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(FUNCTIONS)


def downgrade() -> None:
    raise RuntimeError("Source authority requires forward repair or protected restore")


FUNCTIONS = r"""
CREATE FUNCTION app.profile_single_source(p_context uuid,p_workspace uuid,p_binding uuid)
 RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE c app.provider_profile_contexts;
BEGIN
 c=app.profile_require(p_context,p_workspace);
 IF c.state<>'active' OR c.profile_id IS NULL OR p_binding IS NULL THEN RETURN false;END IF;
 -- Count the complete context/Profile, not only rows visible through Owner RLS.
 -- profile_require holds the context lock used by protected scope writers.
 RETURN (SELECT count(*) FROM app.provider_profile_scopes WHERE context_id=c.id)=1
  AND EXISTS(SELECT 1 FROM app.provider_profile_scopes s WHERE s.context_id=c.id
   AND s.tenant_id=c.tenant_id AND s.actor_user_id=c.actor_user_id AND s.workspace_id=p_workspace)
  AND (SELECT count(*) FROM app.provider_source_bindings WHERE profile_id=c.profile_id)=1
  AND EXISTS(SELECT 1 FROM app.provider_source_bindings b WHERE b.id=p_binding
   AND b.tenant_id=c.tenant_id AND b.workspace_id=p_workspace AND b.profile_id=c.profile_id
   AND b.configuration_id=c.configuration_id AND b.status='verified');
END $$;
REVOKE ALL ON FUNCTION app.profile_single_source(uuid,uuid,uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.profile_single_source(uuid,uuid,uuid) TO fincopilot_app;
"""
