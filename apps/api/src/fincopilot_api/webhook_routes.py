"""Raw-body provider authentication, independent of browser/OIDC sessions."""

import asyncio
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.requests import ClientDisconnect

from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.providers.webhooks import (
    MAX_BYTES,
    WebhookFailure,
    WebhookGateway,
    parse_verified,
    verify,
)
from fincopilot_api.telemetry.events import measured

router = APIRouter(
    tags=["provider-webhooks"],
    responses={code: {"model": ErrorEnvelope} for code in (400, 401, 404, 409, 413, 415, 422, 503)},
)


@router.post(
    "/webhooks/v1/quiltt/{endpoint_id}",
    status_code=204,
    response_class=Response,
    description="Default-off Quiltt subscription receiver. Verify unchanged raw bytes before parsing; acknowledge only a committed scoped notification batch. No browser/OIDC financial authorization.",
    openapi_extra={
        "parameters": [
            {
                "in": "header",
                "name": "Quiltt-Timestamp",
                "required": True,
                "schema": {"type": "string", "pattern": "^[1-9][0-9]{0,10}$"},
            },
            {
                "in": "header",
                "name": "Quiltt-Signature",
                "required": True,
                "schema": {"type": "string", "minLength": 44, "maxLength": 44},
            },
        ],
        "requestBody": {
            "required": True,
            "description": "Exact provider JSON bytes, at most256KiB; at most100 events. Never reserialize for signature verification.",
            "content": {
                "application/json": {
                    "schema": {
                        "type": "object",
                        "required": ["environment", "eventTypes", "events"],
                    },
                }
            },
        },
    },
)
@measured("webhook")
async def quiltt_webhook(request: Request, endpoint_id: UUID) -> Response:
    gateway: WebhookGateway | None = getattr(request.app.state, "webhook_gateway", None)
    if gateway is None or endpoint_id not in gateway.endpoints:
        raise HTTPException(404)
    endpoint = gateway.endpoints[endpoint_id]
    try:
        for header in (
            "quiltt-timestamp",
            "quiltt-signature",
            "content-type",
            "content-length",
            "content-encoding",
        ):
            if len(request.headers.getlist(header)) > 1:
                raise WebhookFailure(400)
        if request.headers.get("content-encoding") is not None:
            raise WebhookFailure(415)
        if (
            request.headers.get("content-type", "").split(";")[0].strip().lower()
            != "application/json"
        ):
            raise WebhookFailure(415)
        length = request.headers.get("content-length")
        if length is not None:
            if not length.isascii() or not length.isdecimal() or len(length) > 9:
                raise WebhookFailure(400)
            if int(length) > MAX_BYTES:
                raise WebhookFailure(413)
        body = bytearray()
        async with asyncio.timeout(5):
            async for chunk in request.stream():
                if len(body) + len(chunk) > MAX_BYTES:
                    raise WebhookFailure(413)
                body.extend(chunk)
        if length is not None and len(body) != int(length):
            raise WebhookFailure(400)
        raw = bytes(body)
        verify(
            endpoint,
            raw,
            request.headers.get("quiltt-timestamp", ""),
            request.headers.get("quiltt-signature", ""),
            datetime.now(timezone.utc),
        )
        notices = parse_verified(endpoint, raw)
        async with asyncio.timeout(5):
            await gateway.receive(endpoint, notices)
    except WebhookFailure as error:
        raise HTTPException(error.status) from None
    except (TimeoutError, ClientDisconnect):
        raise HTTPException(503) from None
    return Response(status_code=204)
