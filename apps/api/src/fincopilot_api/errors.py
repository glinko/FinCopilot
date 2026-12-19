import logging
import time
from uuid import uuid4

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from fincopilot_api.telemetry.events import emit_current, span
from fincopilot_api.telemetry.metrics import ANALYTICS_ROUTES, Telemetry

PUBLIC_ERRORS: dict[int, tuple[str, str]] = {
    400: ("bad_request", "Request is invalid."),
    401: ("unauthorized", "Authentication is required."),
    403: ("forbidden", "Access is denied."),
    404: ("not_found", "Resource was not found."),
    405: ("method_not_allowed", "Method is not allowed."),
    408: ("request_timeout", "Request did not complete in time."),
    409: ("conflict", "Resource changed. Reload before saving."),
    413: ("payload_too_large", "Upload exceeds the permitted size."),
    415: ("unsupported_media_type", "File type is not permitted."),
    422: ("validation_error", "Request validation failed."),
    429: ("rate_limited", "Too many requests. Try again later."),
    501: ("feature_unavailable", "This feature is unavailable."),
    503: ("not_ready", "Service is not ready."),
    500: ("internal_error", "An internal error occurred."),
}


def error_response(scope: Scope, status: int) -> JSONResponse:
    code, message = PUBLIC_ERRORS.get(status, PUBLIC_ERRORS[500])
    if status not in PUBLIC_ERRORS:
        status = 500
    return JSONResponse(
        {"error": {"code": code, "message": message, "request_id": scope["state"]["request_id"]}},
        status_code=status,
        headers={"WWW-Authenticate": "Bearer"} if status == 401 else None,
    )


async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    # Never reflect arbitrary exception.detail, headers, validation inputs or URLs.
    return error_response(request.scope, exc.status_code)


async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    return error_response(request.scope, 422)


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp, telemetry: Telemetry) -> None:
        self.app = app
        self.telemetry = telemetry

    def _analytics(self, scope: Scope, status: int, outcome: str, elapsed: float) -> None:
        # Only the matched server route may select a fixed family. Never parse
        # the incoming path, request body or serialized response for metrics.
        operation_id = getattr(scope.get("route"), "operation_id", None)
        if type(operation_id) is not str or operation_id not in ANALYTICS_ROUTES:
            return
        self.telemetry.analytics(ANALYTICS_ROUTES[operation_id], outcome, elapsed)
        if status in (401, 403):
            self.telemetry.analytics_event("denied")
        if not 200 <= status < 300:
            return
        state = scope["state"]
        if operation_id == "read_owner_readiness" and "analytics_readiness" in state:
            self.telemetry.analytics_readiness(*state["analytics_readiness"])
        if "analytics_event" in state:
            self.telemetry.analytics_event(state["analytics_event"])

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        # Fresh server UUIDs prevent echo/log injection via caller-controlled IDs.
        source_id = uuid4()
        request_id = str(source_id)
        scope.setdefault("state", {})["request_id"] = request_id
        status = 500
        operation = {"/health": "health", "/ready": "readiness"}.get(
            scope.get("path", ""), "request"
        )
        started = time.perf_counter()

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = [
                    (name, value)
                    for name, value in message.get("headers", [])
                    if name.lower() != b"cache-control"
                ]
                headers.extend(
                    [
                        (b"x-request-id", request_id.encode()),
                        (b"cache-control", b"no-store"),
                        (b"x-content-type-options", b"nosniff"),
                    ]
                )
                message = {**message, "headers": headers}
            await send(message)

        with span(self.telemetry, source_id, source_id):
            try:
                await self.app(scope, receive, send_with_id)
            finally:
                if scope["state"].get("telemetry_failed"):
                    status = 500
                outcome = (
                    "success"
                    if status < 300
                    else "redirect"
                    if status < 400
                    else "client_error"
                    if status < 500
                    else "server_error"
                )
                code = "ok" if status < 400 else PUBLIC_ERRORS.get(status, PUBLIC_ERRORS[500])[0]
                elapsed = time.perf_counter() - started
                self.telemetry.observe(operation, outcome, elapsed)
                try:
                    self._analytics(scope, status, outcome, elapsed)
                except Exception:
                    emit_current(
                        "collector", "collector_unavailable", "server_error", logging.ERROR
                    )
                emit_current(
                    operation, code, outcome, logging.ERROR if status >= 500 else logging.INFO
                )


class ErrorBoundaryMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = False

        async def tracked_send(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, receive, tracked_send)
        except Exception:
            scope["state"]["telemetry_failed"] = True
            emit_current("request", "internal_error", "server_error", logging.ERROR)
            if not started:
                await error_response(scope, 500)(scope, receive, send)
            # No raw exception/traceback escapes to Uvicorn's diagnostic logger.
