import logging
from uuid import uuid4

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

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
LOGGER = logging.getLogger("fincopilot_api")


def error_response(scope: Scope, status: int) -> JSONResponse:
    code, message = PUBLIC_ERRORS.get(status, PUBLIC_ERRORS[500])
    if status not in PUBLIC_ERRORS:
        status = 500
    return JSONResponse(
        {"error": {"code": code, "message": message,
                   "request_id": scope["state"]["request_id"]}}, status_code=status,
        headers={"WWW-Authenticate": "Bearer"} if status == 401 else None,
    )


async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    # Never reflect arbitrary exception.detail, headers, validation inputs or URLs.
    return error_response(request.scope, exc.status_code)


async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    return error_response(request.scope, 422)


class RequestContextMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        # Fresh server UUIDs prevent echo/log injection via caller-controlled IDs.
        request_id = str(uuid4())
        scope.setdefault("state", {})["request_id"] = request_id

        async def send_with_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.extend([
                    (b"x-request-id", request_id.encode()),
                    (b"cache-control", b"no-store"),
                    (b"x-content-type-options", b"nosniff"),
                ])
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_id)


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
            LOGGER.error("request_failed request_id=%s", scope["state"]["request_id"])
            if not started:
                await error_response(scope, 500)(scope, receive, send)
            # No raw exception/traceback escapes to Uvicorn's diagnostic logger.
