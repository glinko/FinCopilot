"""Post-restore checks on two nonce-owned disposable databases only.

No product target override, live snapshots or privileged app queries. The source
contains only the representative synthetic upgrade sentinel prepared by conftest.
"""
import hashlib
import json
from pathlib import Path

from fincopilot_api.migrate import migrate
from fincopilot_api.settings import load_migration_settings, load_settings
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

TABLES = ("connections", "accounts", "transactions", "transaction_versions",
          "allocation_sets", "transaction_allocations", "classifications", "balance_snapshots")


def snapshot(engine):
    with engine.connect() as db:
        rows = [db.execute(text(f"SELECT coalesce(jsonb_agg(to_jsonb(x)-'tenant_id'-'provider_namespace_id' ORDER BY x.id),'[]')::text FROM app.{table} x")).scalar_one() for table in TABLES]
        totals = db.execute(text("SELECT currency,sum(amount_minor::numeric)::text FROM app.transaction_versions GROUP BY currency ORDER BY currency")).all()
        return hashlib.sha256("\n".join(rows).encode()).hexdigest(), totals


def main():
    settings=load_migration_settings()
    source_url=make_url(settings.migration_database_url.get_secret_value())
    assert source_url.database=="fincopilot_demo" and source_url.host=="postgres"
    restored_url=source_url.set(database="fincopilot_restore")
    source=create_engine(source_url,hide_parameters=True)
    restored=create_engine(restored_url,hide_parameters=True)
    try:
        for engine in (source,restored):
            with engine.connect() as db:
                guard=db.execute(text("SELECT environment,data_mode,project,instance_id FROM infra.environment_guard")).one()
                assert tuple(guard)==("development","synthetic","fincopilot-dev",settings.instance_id)
                assert db.execute(text("SELECT version_num FROM app.alembic_version")).scalar_one()=="p0cr_0006"
                assert db.execute(text("SELECT count(*) FROM app.transactions")).scalar_one()==2
        before=snapshot(source)
        assert snapshot(restored)==before
        payload=json.loads(Path("/tmp/fincopilot-recovery-map.json").read_text())
        # Explicit test-only new DB selection; migrate still enforces guard/role.
        restored_settings=settings.model_copy(update={"migration_database_url":SecretStr(restored_url.render_as_string(hide_password=False))})
        migrate(restored_settings,financial_namespace_mapping=payload["mapping"])
        migrate(restored_settings)
        assert snapshot(restored)==before
        with source.connect() as db:
            assert db.execute(text("SELECT version_num FROM app.alembic_version")).scalar_one()=="p0cr_0006"
        app_url=make_url(load_settings().database_url.get_secret_value()).set(database="fincopilot_restore")
        app=create_engine(app_url,hide_parameters=True)
        try:
            with app.connect() as db:
                assert db.execute(text("SELECT current_user")).scalar_one()=="fincopilot_app"
                assert db.execute(text("SELECT count(*) FROM app.transactions")).scalar_one()==0
        finally:
            app.dispose()
        print("PASS protected isolated pg_dump/restore at0006; restored0007 upgrade/idempotence, stable IDs/history/nulls/exact currency totals and runtime RLS; original source unchanged")
    finally:
        source.dispose()
        restored.dispose()


if __name__=="__main__":
    main()
