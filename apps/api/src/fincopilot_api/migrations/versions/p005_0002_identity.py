"""Immutable issuer/subject identity only; no workspace or bank permission."""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "p005_0002"
down_revision = "p003_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("oidc_issuer", sa.String(512), nullable=False),
        sa.Column("oidc_subject", sa.String(255), nullable=False),
        sa.Column("email", sa.String(254), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.UniqueConstraint("oidc_issuer", "oidc_subject", name="uq_users_oidc_identity"),
        schema="app",
    )


def downgrade() -> None:
    raise RuntimeError("Identity data removal requires a separately reviewed recovery plan.")
