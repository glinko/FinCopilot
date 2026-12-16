"""Restored pending admission cannot revive a revoked invitation or approval."""

from alembic import op

revision = "p241_0058"
down_revision = "p241_0057"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(DOCUMENTS)
    op.execute(EXPIRE_OLD_DOCUMENTS)
    op.execute(FUNCTION)
    op.execute(
        "REVOKE ALL ON FUNCTION app.customer_enrollment_restore_quarantine() "
        "FROM PUBLIC,fincopilot_app"
    )
    op.execute(
        "GRANT EXECUTE ON FUNCTION app.customer_enrollment_restore_quarantine() "
        "TO fincopilot_migrator"
    )
    op.execute(
        "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_admin') THEN "
        "GRANT EXECUTE ON FUNCTION app.customer_enrollment_restore_quarantine() "
        "TO fincopilot_admin; END IF;END $$"
    )


def downgrade() -> None:
    raise RuntimeError(
        "Preserve admission revocation evidence: forward repair or protected restore"
    )


FUNCTION = r"""
CREATE FUNCTION app.customer_enrollment_restore_quarantine() RETURNS void
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF session_user NOT IN('fincopilot_migrator','fincopilot_admin','postgres')
 THEN RAISE EXCEPTION 'Protected enrollment recovery required' USING ERRCODE='42501';END IF;
 PERFORM app.platform_management_environment();
 -- Run while admission is offline, including equal privacy-head recovery. A
 -- restored dump cannot prove that a pending invitation/approval is still live.
 -- Historical completed receipts and ordinary memberships remain unchanged.
 UPDATE app.customer_invitations
  SET state=CASE WHEN state='pending' THEN 'revoked' ELSE state END,
      revision=revision+1,ciphertext=NULL
  WHERE state='pending' OR ciphertext IS NOT NULL;
 UPDATE app.customer_enrollments SET state='revoked',revision=revision+1
  WHERE state IN('pending','approved');
END $$;
"""


DOCUMENTS = r"""
CREATE OR REPLACE FUNCTION app.customer_enrollment_documents(p jsonb) RETURNS void LANGUAGE plpgsql IMMUTABLE
 SET search_path=pg_catalog,pg_temp AS $$
BEGIN
 IF p->'confirmed' IS DISTINCT FROM 'true'::jsonb
  OR p->'terms'->>'version' IS DISTINCT FROM '2' OR p->'privacy'->>'version' IS DISTINCT FROM '2'
  OR p->'terms' IS DISTINCT FROM '{"kind":"terms","version": 2,"digest":"a9d17ab1b30645ea339d76f16f637adfd62a99eefc966c23d2afdbd4310c6510"}'::jsonb
  OR p->'privacy' IS DISTINCT FROM '{"kind":"privacy","version": 2,"digest":"6b65a37d4112e5b70fa4ba82b3c935c2cca71fc16529e29377dd3dbd0540ab10"}'::jsonb
 THEN RAISE EXCEPTION 'Enrollment confirmation changed' USING ERRCODE='23514';END IF;
END $$;
"""


EXPIRE_OLD_DOCUMENTS = r"""
-- Preserve the customer's historical document payload, without treating it as
-- current consent. Existing explicit renewal archives it before a new request.
UPDATE app.customer_enrollments SET expires_at=clock_timestamp(),revision=revision+1
 WHERE state IN('pending','approved') AND(expires_at IS NULL OR expires_at>clock_timestamp())
 AND(terms IS DISTINCT FROM '{"kind":"terms","version": 2,"digest":"a9d17ab1b30645ea339d76f16f637adfd62a99eefc966c23d2afdbd4310c6510"}'::jsonb
  OR privacy IS DISTINCT FROM '{"kind":"privacy","version": 2,"digest":"6b65a37d4112e5b70fa4ba82b3c935c2cca71fc16529e29377dd3dbd0540ab10"}'::jsonb);
"""
