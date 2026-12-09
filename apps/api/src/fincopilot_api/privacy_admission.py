"""Quarantine configured financial HTTP processing until restore authority matches."""

import asyncio
import re
from contextvars import ContextVar

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from starlette.types import ASGIApp, Receive, Scope, Send

from fincopilot_api.errors import error_response
from fincopilot_api.settings import Settings

FINANCIAL_REQUEST: ContextVar[bool] = ContextVar(
    "privacy_financial_request", default=False
)

METADATA = frozenset(
    {
        "/api/v1/meta",
        "/api/v1/users/me",
        "/api/v1/users/me/presentation",
        "/api/v1/openapi.json",
        "/api/v1/tenants",
        "/api/v1/workspaces",
        "/api/v1/workspaces/scope",
        "/api/v1/workspaces/pair",
    }
)
IDENTITY = (
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)


def financial_processing(path: str) -> bool:
    path = path.rstrip("/")
    if path == "/webhooks/v1" or path.startswith("/webhooks/v1/"):
        return True
    if path != "/api/v1" and not path.startswith("/api/v1/"):
        return False
    if (
        path in METADATA
        or path == "/api/v1/portal"
        or path.startswith("/api/v1/portal/")
    ):
        return False
    if re.fullmatch(r"/api/v1/workspaces/" + IDENTITY, path):
        return False
    if re.fullmatch(r"/api/v1/tenants/" + IDENTITY + r"/settings", path):
        return False
    # Unknown future product routes are quarantined too. A path/name/header is
    # never authority to exempt financial processing as metadata.
    return True


async def authority_ready(
    settings: Settings, sessions: async_sessionmaker[AsyncSession]
) -> bool:
    from fincopilot_api.privacy_lifecycle import authority_ready as verify

    return await verify(settings, sessions)


class PrivacyAdmissionMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        financial = False
        if scope["type"] == "http" and financial_processing(scope.get("path", "")):
            request = Request(scope)
            settings = request.app.state.settings
            if getattr(settings, "privacy_control_file", None) is not None:
                financial = True
                admitted = False
                try:
                    async with asyncio.timeout(settings.readiness_timeout):
                        admitted = await authority_ready(
                            settings, request.app.state.sessions
                        )
                except Exception:
                    pass
                if not admitted:
                    await error_response(scope, 503)(scope, receive, send)
                    return
        token = FINANCIAL_REQUEST.set(financial)
        try:
            await self.app(scope, receive, send)
        finally:
            FINANCIAL_REQUEST.reset(token)
