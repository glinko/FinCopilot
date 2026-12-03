"""Selected only by the owned recovery profile, never ordinary test collection."""
from sqlalchemy import text


def test_checkpoint(migration_engine):
    with migration_engine.connect() as db:
        assert db.execute(text("SELECT version_num FROM app.alembic_version")).scalar_one() == "p0cr_0006"
        assert db.execute(text("SELECT count(*) FROM app.transactions")).scalar_one() == 2
        assert db.execute(text("SELECT count(*) FROM app.transaction_versions")).scalar_one() == 3
        assert db.execute(text("SELECT count(*) FROM app.classifications")).scalar_one() == 1
        assert db.execute(text("SELECT count(*) FROM app.allocation_sets")).scalar_one() == 1
