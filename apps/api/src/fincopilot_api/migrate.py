from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text

from fincopilot_api.settings import ConfigurationError, MigrationSettings


def migration_config() -> Config:
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).with_name("migrations")))
    return config


def migration_head() -> str:
    head = ScriptDirectory.from_config(migration_config()).get_current_head()
    if head is None:
        raise ConfigurationError("Migration history has no head.")
    return head


def migrate(settings: MigrationSettings, *, workspace_tenant_mapping: list[dict[str, str]] | None = None,
            financial_namespace_mapping: list[dict[str, str]] | None = None, target: str = "head") -> None:
    if target not in {"head", "p0cr_0005", "p0cr_0006"}:
        raise ConfigurationError("Unsupported migration target.")
    engine = create_engine(
        settings.migration_database_url.get_secret_value(), hide_parameters=True, echo=False,
        connect_args={"connect_timeout": 2, "options": "-c timezone=UTC -c statement_timeout=10000 -c lock_timeout=3000"},
    )
    try:
        with engine.begin() as connection:
            row = connection.execute(text(
                "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
            )).one()
            if tuple(row) != (settings.app_env, "synthetic", "fincopilot-review" if settings.app_env == "review" else "fincopilot-dev", settings.instance_id):
                raise ConfigurationError("Migration target guard mismatch.")
            role = connection.execute(text(
                "SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls "
                "FROM pg_roles WHERE rolname=current_user"
            )).one()
            if tuple(role) != ("fincopilot_migrator", False, False, False, False, False):
                raise ConfigurationError("Migration role is unsafe.")
            connection.execute(text("SELECT pg_advisory_xact_lock(7093001)"))
            config = migration_config()
            config.attributes["connection"] = connection
            config.attributes["workspace_tenant_mapping"] = workspace_tenant_mapping or []
            config.attributes["financial_namespace_mapping"] = financial_namespace_mapping or []
            command.upgrade(config, target)
    finally:
        engine.dispose()
