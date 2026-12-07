"""Narrow authorization locks for database-first quality reads; no financial grants."""

from alembic import op

revision = "p119_0027"
down_revision = "p118_0026"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(r"""
CREATE FUNCTION app.quality_lock(p_accounts uuid[]) RETURNS void LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE a app.accounts;c app.connections;found_count integer=0;
BEGIN
 IF p_accounts IS NULL OR cardinality(p_accounts) NOT BETWEEN 1 AND 25
  OR array_ndims(p_accounts)<>1 OR array_position(p_accounts,NULL) IS NOT NULL
  OR (SELECT count(DISTINCT x) FROM unnest(p_accounts) x)<>cardinality(p_accounts) THEN
  RAISE EXCEPTION 'Quality scope unavailable' USING ERRCODE='42501'; END IF;
 PERFORM pg_advisory_xact_lock(hashtextextended('reconciliation:'||app.current_tenant_id()::text,0));
 PERFORM * FROM app.verify_tenant(app.current_tenant_id());
 FOR a IN SELECT * FROM app.accounts WHERE tenant_id=app.current_tenant_id() AND id=ANY(p_accounts) ORDER BY id LOOP
  PERFORM app.finance_require_owner(a.source_workspace_id);
  PERFORM app.privacy_require_consent(a.source_workspace_id,'financial_data');
  SELECT * INTO c FROM app.connections WHERE tenant_id=a.tenant_id AND id=a.connection_id
   AND workspace_id=a.source_workspace_id FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Quality scope unavailable' USING ERRCODE='42501'; END IF;
  PERFORM 1 FROM app.provider_namespaces WHERE tenant_id=a.tenant_id AND id=c.provider_namespace_id
   AND provider=c.provider AND status='active' FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Quality scope unavailable' USING ERRCODE='42501'; END IF;
  PERFORM 1 FROM app.accounts WHERE tenant_id=a.tenant_id AND id=a.id AND source_workspace_id=a.source_workspace_id FOR SHARE;
  IF NOT FOUND THEN RAISE EXCEPTION 'Quality scope unavailable' USING ERRCODE='42501'; END IF;
  found_count=found_count+1;
 END LOOP;
 IF found_count<>cardinality(p_accounts) THEN RAISE EXCEPTION 'Quality scope unavailable' USING ERRCODE='42501'; END IF;
END $$;
REVOKE ALL ON FUNCTION app.quality_lock(uuid[]) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION app.quality_lock(uuid[]) TO fincopilot_app;
""")


def downgrade() -> None:
    op.execute("DROP FUNCTION app.quality_lock(uuid[])")
