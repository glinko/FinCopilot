"""Index the existing provider-independent canonical lookup used by page writers."""

from alembic import op

revision = "p124_0031"
down_revision = "p121_0030"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # p111/p113 resolve a proven account plus external transaction reference.
    # Their lookup deliberately does not infer a provider or merge uncertain IDs.
    # The old uniqueness index begins with provider and cannot directly seek the
    # complete predicate. Keep that constraint, every writer and all fences intact.
    op.execute(
        "CREATE INDEX transaction_account_external_lookup "
        "ON app.transactions(tenant_id,account_id,external_id) INCLUDE(id,source_revision)"
    )


def downgrade() -> None:
    # This performance-only index stores no independent facts/authority.
    op.execute("DROP INDEX app.transaction_account_external_lookup")
