"""Own current management context only; no registry, enrollment or management writer."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy.exc import DBAPIError

from fincopilot_api import platform_management
from fincopilot_api.browser_tenants import generation_matches, locked_session
from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.identity_enrollment import ManagementProof, ManagementScope

router = APIRouter(
    prefix="/api/v1/platform-management",
    tags=["platform-management"],
    responses={status: {"model": ErrorEnvelope} for status in (401, 404, 409, 422, 500, 503)},
)


@router.get("/context", response_model=ManagementProof, operation_id="get_management_context")
async def context(
    request: Request, principal: CurrentUser, query: Annotated[ManagementScope, Query()]
) -> ManagementProof:
    try:
        async with locked_session(request, principal) as locked:
            generations = request.headers.getlist("x-session-generation")
            if len(generations) != 1:
                raise HTTPException(404)
            generation_matches(locked.data, generations[0])
            # Active financial tenant is neither required nor a management grant.
            async with platform_management.management_context(
                locked.database, principal, query
            ) as verified:
                return platform_management.read_context(verified)
    except platform_management.ManagementDenied:
        raise HTTPException(404) from None
    except platform_management.ManagementConflict:
        raise HTTPException(409) from None
    except DBAPIError as error:
        state = getattr(error.orig, "sqlstate", None)
        if state == "42501":
            raise HTTPException(404) from None
        if state in {"40001", "40P01"}:
            raise HTTPException(409) from None
        if state in {"55P03", "57014"}:
            raise HTTPException(503) from None
        if state in {"23514", "23502", "22P02", "22003"}:
            raise HTTPException(422) from None
        raise
