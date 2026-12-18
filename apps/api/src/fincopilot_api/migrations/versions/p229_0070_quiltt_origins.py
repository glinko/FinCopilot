"""Allow separate, immutable Quiltt Sandbox origins for MX and Finicity."""

from alembic import op

revision = "p229_0070"
down_revision = "p233_0069"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Keep the independent adapter/environment guard, the immutable identity
    # triggers and all p225_0054 exact-equality checks. No existing pin changes.
    # Both replacements commit together. No session can see an unchecked pin.
    for table in ("provider_configurations", "sandbox_connector_attempts"):
        constraint = f"{table}_expected_connectivity_origin_check"
        op.execute(
            f"ALTER TABLE app.{table} DROP CONSTRAINT {constraint}, "
            f"ADD CONSTRAINT {constraint} CHECK "
            "(expected_connectivity_origin IN ('mock','plaid','mx','finicity'))"
        )

    op.execute(READERS)


def downgrade() -> None:
    raise RuntimeError("Preserve bound origins with forward repair or protected recovery")


# Replace in place to retain ownership and the exact caller ACLs from p225_0054.
# The existing inner readers still own consent, authorization and source locks.
READERS = r"""
CREATE OR REPLACE FUNCTION app.provider_reader_pin(p_tenant uuid,p_binding uuid) RETURNS jsonb
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE origin text; cfg uuid;
BEGIN
 origin=app.provider_source_origin(p_tenant,p_binding);
 IF origin IN ('mx','finicity') THEN
  SELECT b.configuration_id INTO cfg FROM app.provider_source_bindings b
   WHERE b.tenant_id=p_tenant AND b.id=p_binding AND b.status='verified'
     AND b.connectivity_origin=origin;
  IF NOT FOUND OR cfg IS NULL THEN
   RAISE EXCEPTION 'Source configuration denied' USING ERRCODE='42501';
  END IF;
  RETURN jsonb_build_object('connectivity_origin',origin,'configuration_id',cfg);
 END IF;
 RETURN jsonb_build_object('connectivity_origin',origin);
END $$;
REVOKE ALL ON FUNCTION app.provider_reader_pin(uuid,uuid) FROM PUBLIC,fincopilot_app;
DO $$BEGIN
 IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') THEN
  REVOKE ALL ON FUNCTION app.provider_reader_pin(uuid,uuid) FROM fincopilot_worker;
 END IF;
END $$;

CREATE OR REPLACE FUNCTION app.balance_prepare(p_binding uuid) RETURNS jsonb LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE value jsonb;
BEGIN
 value=app.balance_prepare_pre_origin(p_binding);
 RETURN value||app.provider_reader_pin(app.current_tenant_id(),p_binding);
END $$;

CREATE OR REPLACE FUNCTION app.enrichment_prepare(p_binding uuid,p_target uuid) RETURNS jsonb LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE value jsonb;
BEGIN
 value=app.enrichment_prepare_pre_origin(p_binding,p_target);
 RETURN value||app.provider_reader_pin(app.current_tenant_id(),p_binding);
END $$;

CREATE OR REPLACE FUNCTION worker.sync_claim(p_principal uuid,p_tenant uuid,p_run uuid) RETURNS jsonb LANGUAGE plpgsql
 SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE value jsonb;
BEGIN
 value=worker.sync_claim_pre_origin(p_principal,p_tenant,p_run);
 IF value IS NULL THEN RETURN NULL; END IF;
 RETURN value||app.provider_reader_pin(p_tenant,(value->>'binding')::uuid);
END $$;
"""
