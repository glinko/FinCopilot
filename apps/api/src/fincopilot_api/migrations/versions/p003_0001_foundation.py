"""Migration metadata baseline; no financial or identity domain tables."""
from alembic import op

revision = "p003_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Default app DML grants must not allow the runtime to forge schema readiness.
    op.execute("REVOKE INSERT,UPDATE,DELETE ON app.alembic_version FROM fincopilot_app")


def downgrade() -> None:
    # No domain data or objects were created by this baseline.
    pass
