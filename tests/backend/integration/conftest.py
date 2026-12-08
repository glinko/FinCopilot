import json
import os
import secrets
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from balance_upgrade import legacy_balance_rows
from fincopilot_api.app import create_app
from fincopilot_api.finance_routes import router as finance_router
from fincopilot_api.migrate import migrate, migration_config
from fincopilot_api.settings import load_migration_settings, load_settings
from sqlalchemy import create_engine, text


@pytest.fixture
def legacy_app():
    """Historical07 financial router invariants on0005 only; never product runtime.

    Keep original financial HTTP assertions until07 tenant remediation. Actual app
    gates these routes, independently tested in test_browser_tenants.py. No runtime
    flag, environment switch or production authorization bypass is introduced.
    """

    def build(settings):
        app = create_app(settings)
        app.router.routes = [
            route
            for route in app.router.routes
            if getattr(route, "original_router", None) not in (finance_router,)
        ]
        app.include_router(finance_router)
        return app

    return build


@pytest.fixture(scope="session", autouse=True)
def migration_engine():
    settings = load_migration_settings()
    engine = create_engine(settings.migration_database_url.get_secret_value(), hide_parameters=True)
    try:
        with engine.connect() as connection:
            assert (
                connection.execute(
                    text("SELECT count(*) FROM pg_tables WHERE schemaname='app'")
                ).scalar_one()
                == 0
            )
        profile = os.environ.get("FINCOPILOT_TEST_SCHEMA", "current")
        assert profile in {"current", "clean", "recovery"}
        if profile == "clean":
            migrate(settings)
            migrate(settings)
            yield engine
            return
        # Supported upgrade checkpoint on this fresh disposable database only.
        user, workspace, membership = uuid4(), uuid4(), uuid4()
        business, business_member, entity = uuid4(), uuid4(), uuid4()
        with engine.begin() as connection:
            guard = connection.execute(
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
            config = migration_config()
            config.attributes["connection"] = connection
            command.upgrade(config, "p006_0003")
            connection.execute(
                text(
                    "INSERT INTO app.users(id,oidc_issuer,oidc_subject,email) VALUES (:id,'https://upgrade.example.invalid','synthetic-upgrade',NULL)"
                ),
                {"id": user},
            )
            connection.execute(
                text(
                    "INSERT INTO app.workspaces(id,owner_user_id,type,name) VALUES (:id,:user,'personal','Preserved upgrade sentinel')"
                ),
                {"id": workspace, "user": user},
            )
            connection.execute(
                text(
                    "INSERT INTO app.memberships(id,workspace_id,user_id,role) VALUES (:id,:workspace,:user,'Owner')"
                ),
                {"id": membership, "workspace": workspace, "user": user},
            )
            connection.execute(
                text(
                    "INSERT INTO app.workspaces(id,owner_user_id,type,name) VALUES (:id,:user,'business','Preserved business')"
                ),
                {"id": business, "user": user},
            )
            connection.execute(
                text(
                    "INSERT INTO app.memberships(id,workspace_id,user_id,role) VALUES (:id,:workspace,:user,'Owner')"
                ),
                {"id": business_member, "workspace": business, "user": user},
            )
            connection.execute(
                text(
                    "INSERT INTO app.business_entities(id,workspace_id,legal_name,entity_type) VALUES (:id,:workspace,'Synthetic Legacy LLC','llc')"
                ),
                {"id": entity, "workspace": business},
            )
            original_workspace = {
                table: connection.execute(
                    text(f"SELECT jsonb_agg(to_jsonb(item) ORDER BY item.id) FROM app.{table} item")
                ).scalar_one()
                for table in ["workspaces", "memberships", "business_entities"]
            }
            command.upgrade(config, "p007_0004")
            connection.execute(
                text("SELECT set_config('fincopilot.user_id',:id,true)"), {"id": str(user)}
            )
            link = connection.execute(
                text("SELECT app.finance_connection(:ws,'upgrade-link')"), {"ws": workspace}
            ).scalar_one()
            account = connection.execute(
                text("SELECT app.finance_account(:ws,:link,CAST(:data AS jsonb))"),
                {
                    "ws": workspace,
                    "link": link,
                    "data": json.dumps(
                        {
                            "external_id": "upgrade-account",
                            "name": "Synthetic upgrade cash",
                            "currency": "USD",
                            "currency_exponent": 2,
                            "account_type": "checking",
                            "ownership": "individual",
                            "usage": "mixed",
                        }
                    ),
                },
            ).scalar_one()
            source = {
                "amount_minor": "-120000",
                "source_amount_minor": "-120000",
                "source_sign": "debit_negative",
                "currency": "USD",
                "currency_exponent": 2,
                "transaction_date": "2026-11-25",
                "status": "posted",
                "merchant_name": None,
                "provider_category": None,
            }
            transaction = connection.execute(
                text(
                    "SELECT app.finance_import(:ws,:account,'upgrade-source',0,CAST(:data AS jsonb))"
                ),
                {"ws": workspace, "account": account, "data": json.dumps(source)},
            ).scalar_one()
            connection.execute(
                text("SELECT app.finance_finalize(:ws,:tx,1,0,CAST(:parts AS jsonb))"),
                {
                    "ws": workspace,
                    "tx": transaction,
                    "parts": json.dumps(
                        [
                            {
                                "workspace_id": str(business),
                                "amount_minor": "-120000",
                                "currency": "USD",
                                "currency_exponent": 2,
                                "purpose": "business",
                            }
                        ]
                    ),
                },
            )
            decision = {
                "source_revision": 1,
                "classification_revision": 0,
                "provenance": "user_confirmed",
                "purpose": "personal",
                "category": None,
                "economic_type": "expense",
                "tax_review_status": "not_reviewed",
                "confidence": None,
                "model_version": None,
            }
            connection.execute(
                text("SELECT app.finance_classify(:ws,:tx,CAST(:data AS jsonb))"),
                {"ws": workspace, "tx": transaction, "data": json.dumps(decision)},
            )
            connection.execute(
                text(
                    "SELECT app.finance_balance(:ws,:account,'upgrade-observation',CAST(:data AS jsonb))"
                ),
                {
                    "ws": workspace,
                    "account": account,
                    "data": json.dumps(
                        {
                            "currency": "USD",
                            "currency_exponent": 2,
                            "current_minor": "9007199254740993",
                            "available_minor": None,
                            "credit_limit_minor": None,
                            "available_credit_minor": None,
                            "observed_at": None,
                        }
                    ),
                },
            )
            source.update(amount_minor="-130000", source_amount_minor="-130000")
            connection.execute(
                text(
                    "SELECT app.finance_import(:ws,:account,'upgrade-source',1,CAST(:data AS jsonb))"
                ),
                {"ws": workspace, "account": account, "data": json.dumps(source)},
            )
            euro_account = connection.execute(
                text("SELECT app.finance_account(:ws,:link,CAST(:data AS jsonb))"),
                {
                    "ws": workspace,
                    "link": link,
                    "data": json.dumps(
                        {
                            "external_id": "upgrade-eur-account",
                            "name": "Synthetic EUR cash",
                            "currency": "EUR",
                            "currency_exponent": 2,
                            "account_type": "checking",
                            "ownership": "individual",
                            "usage": "personal",
                        }
                    ),
                },
            ).scalar_one()
            euro_source = {
                **source,
                "amount_minor": "-3300",
                "source_amount_minor": "-3300",
                "currency": "EUR",
            }
            connection.execute(
                text(
                    "SELECT app.finance_import(:ws,:account,'upgrade-eur-source',0,CAST(:data AS jsonb))"
                ),
                {"ws": workspace, "account": euro_account, "data": json.dumps(euro_source)},
            )
            tables = [
                "connections",
                "accounts",
                "transactions",
                "transaction_versions",
                "allocation_sets",
                "transaction_allocations",
                "classifications",
                "balance_snapshots",
            ]

            def snapshot(db):
                values = {
                    table: db.execute(
                        text(
                            f"SELECT jsonb_agg(to_jsonb(item)-'tenant_id'-'provider_namespace_id' ORDER BY item.id) FROM app.{table} item WHERE {'workspace_id' if table == 'connections' else 'source_workspace_id'}=:ws"
                        ),
                        {"ws": workspace},
                    ).scalar_one()
                    for table in tables
                }
                values["balance_snapshots"] = legacy_balance_rows(values["balance_snapshots"])
                return values

            legacy = snapshot(connection)
        migrate(settings, target="p0cr_0005")
        migrate(settings, target="p0cr_0005")
        if profile in {"current", "recovery"}:
            # Failure/retry rehearsals are on this owned synthetic DB only.
            mapping = [
                {
                    "workspace_id": str(workspace),
                    "tenant_id": "00000000-0000-4000-8000-000000000001",
                    "owner_user_id": str(user),
                }
            ]
            with engine.connect() as connection:
                tenant = connection.execute(
                    text("SELECT id FROM app.tenants WHERE slug='fincopilot'")
                ).scalar_one()
            mapping[0]["tenant_id"] = str(tenant)
            mapping.append(
                {
                    "workspace_id": str(business),
                    "tenant_id": str(tenant),
                    "owner_user_id": str(user),
                }
            )
            for candidate in [
                None,
                [],
                [{**mapping[0], "owner_user_id": str(uuid4())}],
                mapping + mapping,
            ]:
                with pytest.raises(RuntimeError):
                    migrate(settings, workspace_tenant_mapping=candidate)
            # Correct mapping with missing membership must still fail, without DDL.
            with pytest.raises(RuntimeError):
                migrate(settings, workspace_tenant_mapping=mapping)
            with engine.begin() as connection:
                assert (
                    connection.execute(
                        text("SELECT version_num FROM app.alembic_version")
                    ).scalar_one()
                    == "p0cr_0005"
                )
                assert (
                    connection.execute(
                        text(
                            "SELECT count(*) FROM information_schema.columns WHERE table_schema='app' AND table_name='workspaces' AND column_name='tenant_id'"
                        )
                    ).scalar_one()
                    == 0
                )
                assert snapshot(connection) == legacy
                assert (
                    connection.execute(
                        text("SELECT count(*) FROM app.tenant_memberships")
                    ).scalar_one()
                    == 0
                )
                connection.execute(
                    text(
                        "INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES (:tenant,:user,'tenant_user')"
                    ),
                    {"tenant": tenant, "user": user},
                )
            second_tenant = uuid4()
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO app.tenants(id,slug,display_name) VALUES (:id,:slug,'Mapping conflict fixture')"
                    ),
                    {"id": second_tenant, "slug": "mapping-" + second_tenant.hex},
                )
                connection.execute(
                    text(
                        "INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES (:tenant,:user,'tenant_user')"
                    ),
                    {"tenant": second_tenant, "user": user},
                )
            with pytest.raises(RuntimeError, match="financial links"):
                migrate(
                    settings,
                    workspace_tenant_mapping=[
                        mapping[0],
                        {**mapping[1], "tenant_id": str(second_tenant)},
                    ],
                )
            migrate(settings, workspace_tenant_mapping=mapping, target="p0cr_0006")
            namespace_mapping = [
                {
                    "connection_id": str(link),
                    "tenant_id": str(tenant),
                    "namespace_id": str(uuid4()),
                    "provider": "mock",
                    "environment": "synthetic",
                    "configuration_ref": "reviewed_upgrade",
                }
            ]
            if profile == "recovery":
                private = Path("/tmp/fincopilot-recovery-map.json")
                private.write_text(
                    json.dumps({"mapping": namespace_mapping, "workspace": str(workspace)})
                )
                private.chmod(0o600)
                yield engine
                return
            with pytest.raises(RuntimeError):
                migrate(settings)
            for invalid_namespace in [
                namespace_mapping + namespace_mapping,
                [{**namespace_mapping[0], "tenant_id": str(second_tenant)}],
            ]:
                with pytest.raises(RuntimeError):
                    migrate(settings, financial_namespace_mapping=invalid_namespace)
            orphan = uuid4()
            with engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO app.users(id,oidc_issuer,oidc_subject) VALUES (:id,'https://orphan.invalid',:sub)"
                    ),
                    {"id": orphan, "sub": orphan.hex},
                )
                connection.execute(
                    text(
                        "UPDATE app.classifications SET actor_user_id=:actor WHERE source_workspace_id=:ws"
                    ),
                    {"actor": orphan, "ws": workspace},
                )
            with pytest.raises(RuntimeError, match="Historical actor"):
                migrate(settings, financial_namespace_mapping=namespace_mapping)
            with engine.begin() as connection:
                assert (
                    connection.execute(
                        text("SELECT version_num FROM app.alembic_version")
                    ).scalar_one()
                    == "p0cr_0006"
                )
                assert connection.execute(
                    text("SELECT to_regclass('app.provider_namespaces') IS NULL")
                ).scalar_one()
                connection.execute(
                    text(
                        "UPDATE app.classifications SET actor_user_id=:actor WHERE source_workspace_id=:ws"
                    ),
                    {"actor": user, "ws": workspace},
                )
                connection.execute(text("DELETE FROM app.users WHERE id=:id"), {"id": orphan})
            migrate(settings, financial_namespace_mapping=namespace_mapping)
            migrate(settings)
            runtime = create_engine(
                load_settings().database_url.get_secret_value(), hide_parameters=True
            )
            try:
                for selector in [None, second_tenant]:
                    with runtime.begin() as app:
                        app.execute(
                            text("SELECT set_config('fincopilot.user_id',:id,true)"),
                            {"id": str(user)},
                        )
                        if selector:
                            app.execute(
                                text("SELECT set_config('fincopilot.tenant_id',:id,true)"),
                                {"id": str(selector)},
                            )
                        for table in tables + ["workspaces", "memberships", "business_entities"]:
                            assert (
                                app.execute(text(f"SELECT count(*) FROM app.{table}")).scalar_one()
                                == 0
                            )
            finally:
                runtime.dispose()
            with engine.begin() as connection:
                for table in ["workspaces", "memberships", "business_entities"]:
                    observed = connection.execute(
                        text(
                            f"SELECT jsonb_agg(to_jsonb(item)-'tenant_id' ORDER BY item.id) FROM app.{table} item"
                        )
                    ).scalar_one()
                    expected = original_workspace[table]
                    if table == "workspaces":
                        # 0026 preserves old fields and adds a monotonic event fence.
                        expected = [{**item, "event_generation": 1} for item in expected]
                    if table == "memberships":
                        # 0025 preserves every old field and adds the exact initial fence.
                        expected = [{**item, "disclosure_version": 1} for item in expected]
                    assert observed == expected
                connection.execute(
                    text("DELETE FROM app.tenant_memberships WHERE tenant_id=:id"),
                    {"id": second_tenant},
                )
                connection.execute(
                    text("DELETE FROM app.tenants WHERE id=:id"), {"id": second_tenant}
                )
        with engine.begin() as connection:
            assert snapshot(connection) == legacy
            assert connection.execute(
                text("SELECT count(*) FROM app.tenant_memberships")
            ).scalar_one() == (0 if profile == "legacy" else 1)
            assert (
                connection.execute(
                    text("SELECT count(*) FROM app.tenants WHERE slug='fincopilot'")
                ).scalar_one()
                == 1
            )
            assert connection.execute(
                text("SELECT owner_user_id,name FROM app.workspaces WHERE id=:id"),
                {"id": workspace},
            ).one() == (user, "Preserved upgrade sentinel")
            assert (
                connection.execute(
                    text("SELECT role::text FROM app.memberships WHERE id=:id"), {"id": membership}
                ).scalar_one()
                == "Owner"
            )
            for table in [
                "transaction_allocations",
                "allocation_sets",
                "classifications",
                "balance_snapshots",
                "transaction_versions",
                "transactions",
                "accounts",
                "connections",
            ]:
                connection.execute(
                    text(
                        f"DELETE FROM app.{table} WHERE {'workspace_id' if table == 'connections' else 'source_workspace_id'}=:ws"
                    ),
                    {"ws": workspace},
                )
            connection.execute(
                text("DELETE FROM app.business_entities WHERE id=:id"), {"id": entity}
            )
            connection.execute(
                text("DELETE FROM app.memberships WHERE id=:id"), {"id": business_member}
            )
            connection.execute(text("DELETE FROM app.workspaces WHERE id=:id"), {"id": business})
            connection.execute(text("DELETE FROM app.memberships WHERE id=:id"), {"id": membership})
            connection.execute(text("DELETE FROM app.workspaces WHERE id=:id"), {"id": workspace})
            connection.execute(
                text(
                    "DELETE FROM app.provider_namespaces WHERE tenant_id=(SELECT id FROM app.tenants WHERE slug='fincopilot')"
                )
            )
            connection.execute(
                text("DELETE FROM app.tenant_memberships WHERE user_id=:id"), {"id": user}
            )
            connection.execute(text("DELETE FROM app.users WHERE id=:id"), {"id": user})
        yield engine
    finally:
        engine.dispose()


@pytest.fixture(scope="session")
def lifecycle_control(tmp_path_factory, migration_engine):
    assert os.name == "posix", "Privacy private-file boundary requires native POSIX"
    from fincopilot_api.privacy_storage import SuppressionJournal, load_control

    with migration_engine.connect() as database:
        assert database.scalar(text("SELECT seq FROM app.privacy_authority")) == 0
    root = tmp_path_factory.mktemp("privacy-authority")
    root.chmod(0o700)
    for name in ("journal", "trusted"):
        (root / name).mkdir(mode=0o700)
    path = root / "control.json"
    path.write_text(
        json.dumps(
            {
                "instance_id": load_settings().instance_id,
                "artifact_key": secrets.token_hex(32),
                "journal_key": secrets.token_hex(32),
                "journal_path": str(root / "journal" / "intents"),
                "head_path": str(root / "trusted" / "head"),
                "proof_seconds": 300,
                "artifact_seconds": 3600,
                "chunk_bytes": 8192,
                "max_artifact_bytes": 20000000,
            }
        ),
        encoding="utf-8",
    )
    path.chmod(0o600)
    control = load_control(path)
    SuppressionJournal(control).initialize_for_operator()
    yield path
    # Journal/head remain independent of test financial rows; never reset their
    # monotonic watermark merely to make another test pass.
