"""Post-restore checks on two nonce-owned disposable databases only.

No product target override, live snapshots or privileged app queries. The source
contains only the representative synthetic upgrade sentinel prepared by conftest.
"""

import hashlib
import json
from pathlib import Path

from balance_upgrade import legacy_balance_rows
from fincopilot_api.migrate import migrate, migration_head
from fincopilot_api.settings import load_migration_settings, load_settings
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

TABLES = (
    "connections",
    "accounts",
    "transactions",
    "transaction_versions",
    "allocation_sets",
    "transaction_allocations",
    "classifications",
    "balance_snapshots",
)


def identity_snapshot(engine):
    # Only the synthetic upgrade owner. Compare stable identifiers, not volatile metadata.
    with engine.connect() as db:
        rows = db.execute(
            text("""
            SELECT u.id, u.oidc_issuer, u.oidc_subject, tm.id, tm.tenant_id, tm.role::text, tm.status,
                   m.id, m.workspace_id, m.role::text
              FROM app.users u
              JOIN app.tenant_memberships tm ON tm.user_id = u.id
              LEFT JOIN app.memberships m ON m.user_id = u.id AND m.tenant_id = tm.tenant_id
             WHERE u.oidc_issuer = 'https://upgrade.example.invalid'
               AND u.oidc_subject = 'synthetic-upgrade'
             ORDER BY tm.id, m.id
        """)
        ).all()
        assert len(rows) == 3
        assert len({row[3] for row in rows}) == 2
        assert len({row[7] for row in rows if row[7] is not None}) == 2
        return rows


def snapshot(engine):
    with engine.connect() as db:
        rows = [
            db.execute(
                text(
                    f"SELECT coalesce(jsonb_agg(to_jsonb(x)-'tenant_id'-'provider_namespace_id' ORDER BY x.id),'[]')::text FROM app.{table} x"
                )
            ).scalar_one()
            for table in TABLES
        ]
        rows[-1] = json.dumps(
            legacy_balance_rows(json.loads(rows[-1])), sort_keys=True, separators=(",", ":")
        )
        totals = db.execute(
            text(
                "SELECT currency,sum(amount_minor::numeric)::text FROM app.transaction_versions GROUP BY currency ORDER BY currency"
            )
        ).all()
        return hashlib.sha256("\n".join(rows).encode()).hexdigest(), totals


def main():
    settings = load_migration_settings()
    source_url = make_url(settings.migration_database_url.get_secret_value())
    assert source_url.database == "fincopilot_demo" and source_url.host == "postgres"
    restored_url = source_url.set(database="fincopilot_restore")
    source = create_engine(source_url, hide_parameters=True)
    restored = create_engine(restored_url, hide_parameters=True)
    try:
        for engine in (source, restored):
            with engine.connect() as db:
                guard = db.execute(
                    text(
                        "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                    )
                ).one()
                assert tuple(guard) == (
                    "development",
                    "synthetic",
                    "fincopilot-dev",
                    settings.instance_id,
                )
                assert (
                    db.execute(
                        text(
                            "SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname=current_database()"
                        )
                    ).scalar_one()
                    == "fincopilot_migrator"
                )
                assert (
                    db.execute(text("SELECT version_num FROM app.alembic_version")).scalar_one()
                    == "p0cr_0006"
                )
                assert db.execute(text("SELECT count(*) FROM app.transactions")).scalar_one() == 2
        identities = identity_snapshot(source)
        assert identity_snapshot(restored) == identities
        before = snapshot(source)
        assert snapshot(restored) == before

        def database_acl(engine):
            with engine.connect() as db:
                return db.execute(
                    text(
                        "SELECT x.grantee,x.privilege_type,x.is_grantable FROM pg_database d CROSS JOIN LATERAL aclexplode(coalesce(d.datacl,acldefault('d',d.datdba))) x WHERE d.datname=current_database() ORDER BY 1,2,3"
                    )
                ).all()

        assert database_acl(restored) == database_acl(source)
        payload = json.loads(Path("/tmp/fincopilot-recovery-map.json").read_text())
        # Explicit test-only new DB selection; migrate still enforces guard/role.
        restored_settings = settings.model_copy(
            update={
                "migration_database_url": SecretStr(
                    restored_url.render_as_string(hide_password=False)
                )
            }
        )
        migrate(restored_settings, financial_namespace_mapping=payload["mapping"])
        assert identity_snapshot(restored) == identities
        migrate(restored_settings)
        assert identity_snapshot(restored) == identities
        with restored.connect() as db:
            assert (
                db.execute(text("SELECT version_num FROM app.alembic_version")).scalar_one()
                == migration_head()
            )
            assert db.execute(text("SELECT count(*) FROM app.consents")).scalar_one() == 0
        assert snapshot(restored) == before
        with source.connect() as db:
            assert (
                db.execute(text("SELECT version_num FROM app.alembic_version")).scalar_one()
                == "p0cr_0006"
            )
        app_url = make_url(load_settings().database_url.get_secret_value()).set(
            database="fincopilot_restore"
        )
        app = create_engine(app_url, hide_parameters=True)
        try:
            with app.connect() as db:
                assert db.execute(text("SELECT current_user")).scalar_one() == "fincopilot_app"
                assert db.execute(text("SELECT count(*) FROM app.transactions")).scalar_one() == 0
        finally:
            app.dispose()
        print(
            "PASS protected isolated pg_dump/restore at0006; restored "
            + migration_head()
            + " upgrade/idempotence, owner/ACL fidelity, stable IDs/history/nulls/exact currency totals and runtime RLS; original source unchanged"
        )
    finally:
        source.dispose()
        restored.dispose()


if __name__ == "__main__":
    main()
