from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from fincopilot_api.migrate import migration_head
from fincopilot_api.settings import Settings

BASELINE_REVISION = migration_head()
GUARD_SQL = text("SELECT environment,data_mode,project,instance_id FROM infra.environment_guard")


def create_database(settings: Settings) -> AsyncEngine:
    engine = create_async_engine(
        settings.database_url.get_secret_value(),
        pool_size=3,
        max_overflow=0,
        pool_timeout=0.5,
        pool_pre_ping=True,
        hide_parameters=True,
        echo=False,
        connect_args={
            "connect_timeout": 2,
            "options": "-c timezone=UTC -c statement_timeout=1500 -c lock_timeout=1000 -c idle_in_transaction_session_timeout=5000",
        },
    )
    if settings.privacy_control_file is not None:
        from fincopilot_api.privacy_worker_guard import install_api_guard

        install_api_guard(
            engine.sync_engine,
            settings.privacy_control_file,
            settings.instance_id,
            settings.readiness_timeout,
        )
    return engine


@asynccontextmanager
async def session_scope(factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncSession]:
    # Handlers/services must explicitly `async with session.begin()` to commit
    # BEFORE emitting success. Dependency teardown never commits implicitly.
    async with factory() as session:
        try:
            yield session
        finally:
            await session.rollback()


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with session_scope(request.app.state.sessions) as session:
        yield session


async def database_ready(
    engine: AsyncEngine, instance_id: str, environment: str = "development"
) -> bool:
    async with engine.connect() as connection:
        guard = (await connection.execute(GUARD_SQL)).one()
        if tuple(guard) != (
            environment,
            "synthetic",
            "fincopilot-review" if environment == "review" else "fincopilot-dev",
            instance_id,
        ):
            return False
        role = (
            await connection.execute(
                text(
                    "SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls "
                    "FROM pg_roles WHERE rolname=current_user"
                )
            )
        ).one()
        if tuple(role) != ("fincopilot_app", False, False, False, False, False):
            return False
        revision = (
            await connection.execute(text("SELECT version_num FROM app.alembic_version"))
        ).scalar_one()
        return bool(revision == BASELINE_REVISION)
