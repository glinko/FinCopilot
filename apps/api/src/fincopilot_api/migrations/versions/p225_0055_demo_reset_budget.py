"""Reduce one demo transaction deletion chunk within the existing SQL deadline."""

from alembic import op

revision = "p225_0055"
down_revision = "p225_0054"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Patch only the sealed predecessor's bounded leaf. CREATE OR REPLACE keeps
    # its identity, owner and private ACL; every later wrapper remains in place.
    op.execute(
        r"""
DO $$
DECLARE
 definition text;
 needle constant text = 'ORDER BY id LIMIT 128 FOR UPDATE';
BEGIN
 definition = pg_get_functiondef('app.demo_reset_batch_pre_economic(uuid,text)'::regprocedure);
 IF definition IS NULL OR length(definition)-length(replace(definition,needle,''))<>length(needle) THEN
  RAISE EXCEPTION 'Unexpected demo reset leaf definition';
 END IF;
 EXECUTE replace(definition,needle,'ORDER BY id LIMIT 32 FOR UPDATE');
END $$;
"""
    )


def downgrade() -> None:
    raise RuntimeError("Preserve bounded demo reset; use forward repair or protected restore")
