from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from pydantic import SecretStr
from redis.asyncio import BlockingConnectionPool, Redis
from sqlalchemy.ext.asyncio import async_sessionmaker
from starlette.exceptions import HTTPException
from starlette.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp, Receive, Scope, Send

from fincopilot_api import __version__
from fincopilot_api.account_setup_routes import router as account_setup_router
from fincopilot_api.analytics_lifecycle_routes import router as analytics_lifecycle_router
from fincopilot_api.analytics_routes import router as analytics_router
from fincopilot_api.auth_routes import auth
from fincopilot_api.business_projection_routes import (
    router as business_projection_router,
)
from fincopilot_api.connection_routes import router as connection_router
from fincopilot_api.connector_routes import router as connector_router
from fincopilot_api.customer_enrollment_routes import router as customer_enrollment_router
from fincopilot_api.dashboard_preset_routes import router as preset_router
from fincopilot_api.database import create_database
from fincopilot_api.errors import (
    ErrorBoundaryMiddleware,
    RequestContextMiddleware,
    error_response,
    http_error,
    validation_error,
)
from fincopilot_api.finance_routes import router as finance_router
from fincopilot_api.financial_history_routes import router as financial_history_router
from fincopilot_api.incident_routes import router as incident_router
from fincopilot_api.management_routes import router as management_router
from fincopilot_api.manual_import_routes import router as manual_import_router
from fincopilot_api.oidc import OIDC
from fincopilot_api.operations_routes import router as operations_router
from fincopilot_api.organization_invitation_routes import router as invitation_router
from fincopilot_api.organization_routes import router as organization_router
from fincopilot_api.platform_tenant_routes import router as platform_tenant_router
from fincopilot_api.portal_routes import router as portal_router
from fincopilot_api.presentation_routes import router as presentation_router
from fincopilot_api.privacy_admission import PrivacyAdmissionMiddleware
from fincopilot_api.privacy_lifecycle_routes import router as privacy_lifecycle_router
from fincopilot_api.privacy_routes import router as privacy_router
from fincopilot_api.privacy_storage import PrivacyUnavailable
from fincopilot_api.privacy_worker_guard import PrivacySession
from fincopilot_api.public_brand_routes import router as public_brand_router
from fincopilot_api.recipient_analytics_routes import router as recipient_analytics_router
from fincopilot_api.relationship_routes import router as relationship_router
from fincopilot_api.routes import router
from fincopilot_api.sandbox_connector_routes import router as sandbox_connector_router
from fincopilot_api.sessions import Sessions
from fincopilot_api.settings import Settings, load_settings
from fincopilot_api.staff_routes import router as staff_router
from fincopilot_api.synthetic_routes import router as synthetic_router
from fincopilot_api.telemetry.metrics import Telemetry
from fincopilot_api.telemetry.server import MetricsConfig, MetricsServer
from fincopilot_api.tenant_configuration_routes import router as configuration_router
from fincopilot_api.tenant_member_routes import router as tenant_member_router
from fincopilot_api.tenant_routes import router as tenant_router
from fincopilot_api.tenant_statistics_routes import router as tenant_statistics_router
from fincopilot_api.webhook_routes import router as webhook_router
from fincopilot_api.workspace_routes import router as workspace_router


class OwnedPhoneBoundary:
    """The dedicated phone verifier proves identity only, even for a preexisting actor."""

    reads = frozenset(
        (
            "/health",
            "/ready",
            "/api/auth/login",
            "/api/auth/callback",
            "/api/auth/session",
            "/api/v1/tenants",
        )
    )

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            path, method = scope["path"], scope["method"]
            if not (
                (method == "GET" and path in self.reads)
                or (method == "POST" and path == "/api/auth/logout")
            ):
                await error_response(scope, 404)(scope, receive, send)
                return
        await self.app(scope, receive, send)


def base_app() -> FastAPI:
    app = FastAPI(
        title="Financial Copilot API",
        version=__version__,
        description="Synthetic API with hosted identity and tenant sessions/metadata; tenant-isolated Owner workspace and financial operations for synthetic review.",
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/v1/openapi.json",
    )
    app.include_router(router)
    app.include_router(auth)
    app.include_router(workspace_router)
    app.include_router(finance_router)
    app.include_router(financial_history_router)
    app.include_router(analytics_router)
    app.include_router(analytics_lifecycle_router)
    app.include_router(relationship_router)
    app.include_router(recipient_analytics_router)
    app.include_router(staff_router)
    app.include_router(business_projection_router)
    app.include_router(tenant_router)
    app.include_router(tenant_member_router)
    app.include_router(management_router)
    app.include_router(platform_tenant_router)
    app.include_router(operations_router)
    app.include_router(configuration_router)
    app.include_router(incident_router)
    app.include_router(preset_router)
    app.include_router(invitation_router)
    app.include_router(organization_router)
    app.include_router(tenant_statistics_router)
    app.include_router(public_brand_router)
    app.include_router(customer_enrollment_router)
    app.include_router(portal_router)
    app.include_router(presentation_router)
    app.include_router(synthetic_router)
    app.include_router(privacy_router)
    app.include_router(privacy_lifecycle_router)
    app.include_router(manual_import_router)
    app.include_router(connector_router)
    app.include_router(sandbox_connector_router)
    app.include_router(account_setup_router)
    app.include_router(connection_router)
    app.include_router(webhook_router)
    app.add_exception_handler(HTTPException, http_error)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, validation_error)  # type: ignore[arg-type]

    @app.exception_handler(PrivacyUnavailable)
    async def unavailable(request: Any, error: PrivacyUnavailable) -> Any:
        return error_response(request.scope, 503)

    return app


def openapi_document() -> dict[str, Any]:
    # Offline schema extraction: no credentials, DB connections or startup needed.
    return base_app().openapi()


def create_app(
    settings: Settings | None = None, metrics_config: MetricsConfig | None = None
) -> FastAPI:
    settings = settings or load_settings()
    metrics_config = metrics_config or MetricsConfig.environment()
    if metrics_config.directory is not None:
        raise ValueError("API metrics require a separate single-process registry")
    telemetry = Telemetry("api")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        enrollment_control = None
        checked_connector_config = None
        if settings.customer_enrollment_control_file is not None:
            from fincopilot_api.customer_enrollment_config import load_enrollment_control

            forbidden_keys: tuple[SecretStr, ...] = (
                settings.session_encryption_key,
                settings.oidc_client_secret,
            )
            if settings.sandbox_connector_file is not None:
                from fincopilot_api.sandbox_connector import load_connector_config

                checked_connector_config = load_connector_config(settings.sandbox_connector_file)
                forbidden_keys += (
                    checked_connector_config.vault_key,
                    checked_connector_config.cleanup_key,
                    checked_connector_config.provider.api_key,
                )
            # Validate private activation before allocating DB/cache/HTTP clients.
            enrollment_control = load_enrollment_control(
                settings.customer_enrollment_control_file, settings, forbidden_keys=forbidden_keys
            )
        engine = create_database(settings)
        cache = Redis.from_pool(
            BlockingConnectionPool.from_url(
                settings.redis_url.get_secret_value(),
                max_connections=3,
                timeout=1,
                socket_connect_timeout=1,
                socket_timeout=1,
                decode_responses=False,
            )
        )
        app.state.settings = settings
        app.state.engine = engine
        app.state.cache = cache
        app.state.oidc = OIDC(settings)
        app.state.sessions_store = Sessions(settings, cache)
        app.state.sessions = async_sessionmaker(
            engine,
            expire_on_commit=False,
            sync_session_class=PrivacySession,
            info={"privacy_control_file": settings.privacy_control_file},
        )
        app.state.webhook_gateway = None
        if settings.webhook_config_file is not None:
            from fincopilot_api.providers.webhooks import (
                WebhookGateway,
                load_webhook_config,
            )

            app.state.webhook_gateway = WebhookGateway(
                app.state.sessions, load_webhook_config(settings.webhook_config_file)
            )
        app.state.sandbox_connector = None
        app.state.customer_enrollment = None
        connector_task = None
        if settings.sandbox_connector_file is not None:
            import asyncio

            from fincopilot_api.sandbox_connector import (
                SandboxConnector,
                load_connector_config,
            )

            app.state.sandbox_connector = SandboxConnector(
                app.state.sessions,
                checked_connector_config or load_connector_config(settings.sandbox_connector_file),
            )
            if settings.session_encryption_key in (
                app.state.sandbox_connector.config.vault_key,
                app.state.sandbox_connector.config.cleanup_key,
            ):
                raise ValueError("Independent Connector vault key required")
            await app.state.sandbox_connector.tick()
            connector_task = asyncio.create_task(app.state.sandbox_connector.run())
        if enrollment_control is not None:
            from fincopilot_api.customer_enrollment import EnrollmentService

            app.state.customer_enrollment = EnrollmentService(
                enrollment_control.master_key, enrollment_control.run_id, settings.app_origin
            )
        monitor = MetricsServer(telemetry, metrics_config)
        app.state.metrics_server = monitor
        try:
            monitor.start()
            yield
        finally:
            if connector_task is not None:
                import asyncio
                from contextlib import suppress

                connector_task.cancel()
                with suppress(asyncio.CancelledError):
                    await connector_task
                await app.state.sandbox_connector.reader.aclose()
                await app.state.sandbox_connector.port.aclose()
            monitor.close()
            await app.state.oidc.close()
            await cache.aclose()
            await engine.dispose()

    app = base_app()
    app.state.settings = settings
    app.state.telemetry = telemetry
    app.router.lifespan_context = lifespan
    app.add_middleware(PrivacyAdmissionMiddleware)
    if settings.sandbox_phone:
        app.add_middleware(OwnedPhoneBoundary)
    app.add_middleware(ErrorBoundaryMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "X-CSRF-Token", "Content-Type"],
        expose_headers=["X-Request-ID"],
        max_age=600,
    )
    app.add_middleware(RequestContextMiddleware, telemetry=telemetry)
    return app
