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


def downgrade() -> None:
    raise RuntimeError("Preserve bound origins with forward repair or protected recovery")
