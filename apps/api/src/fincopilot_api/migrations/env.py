from alembic import context
from sqlalchemy import MetaData

connection = context.config.attributes.get("connection")
if connection is None:
    raise RuntimeError("Use the guarded fincopilot-api migrate command.")
context.configure(
    connection=connection, target_metadata=MetaData(schema="app"),
    version_table_schema="app", compare_type=True,
)
with context.begin_transaction():
    context.run_migrations()
