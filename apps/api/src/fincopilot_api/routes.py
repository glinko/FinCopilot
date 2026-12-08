import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from fincopilot_api.contracts import (
    ApiMetadata,
    ErrorEnvelope,
    HealthResponse,
    ReadyResponse,
)
from fincopilot_api.database import database_ready
from fincopilot_api.identity import Principal
from fincopilot_api.privacy_admission import authority_ready
from fincopilot_api.sessions import require_principal

router = APIRouter(responses={422: {"model": ErrorEnvelope}, 500: {"model": ErrorEnvelope}})
v1 = APIRouter(prefix="/api/v1")


@router.get("/health", response_model=HealthResponse, operation_id="health", tags=["operations"])
async def health() -> HealthResponse:
    return HealthResponse()


@router.get(
    "/ready",
    response_model=ReadyResponse,
    responses={503: {"model": ErrorEnvelope}},
    operation_id="readiness",
    tags=["operations"],
)
async def ready(request: Request) -> ReadyResponse:
    tasks = {}
    privacy = None
    try:
        async with asyncio.timeout(request.app.state.settings.readiness_timeout):
            async with asyncio.TaskGroup() as group:
                database = group.create_task(
                    database_ready(
                        request.app.state.engine,
                        request.app.state.settings.instance_id,
                        request.app.state.settings.app_env,
                    )
                )
                cache = group.create_task(request.app.state.cache.ping())
                provider = group.create_task(request.app.state.oidc.available())
                tasks = {"database": database, "cache": cache, "identity": provider}
                if getattr(request.app.state.settings, "privacy_control_file", None) is not None:
                    privacy = group.create_task(
                        authority_ready(request.app.state.settings, request.app.state.sessions)
                    )
                    tasks["privacy"] = privacy
                else:
                    request.app.state.telemetry.health("privacy", -1)
            if (
                database.result()
                and cache.result()
                and provider.result()
                and (privacy is None or privacy.result())
            ):
                return ReadyResponse()
    except Exception:
        pass
    finally:
        for name, task in tasks.items():
            state = (
                -1
                if task.cancelled() or not task.done()
                else 0
                if task.exception() is not None
                else int(bool(task.result()))
            )
            request.app.state.telemetry.health(name, state)
    raise HTTPException(503)


@v1.get("/meta", response_model=ApiMetadata, operation_id="api_metadata", tags=["foundation"])
async def metadata() -> ApiMetadata:
    return ApiMetadata()


@v1.get(
    "/users/me",
    responses={401: {"model": ErrorEnvelope}, 503: {"model": ErrorEnvelope}},
    response_model=Principal,
    operation_id="current_user",
    tags=["identity"],
)
async def current_user(principal: Annotated[Principal, Depends(require_principal)]) -> Principal:
    return principal


router.include_router(v1)
