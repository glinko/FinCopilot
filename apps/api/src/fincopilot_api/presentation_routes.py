"""Authenticated current-principal preference; no target-user or tenant selector."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response

from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.identity import Principal
from fincopilot_api.presentation import (
    PresentationChange,
    PresentationPreference,
    preference,
)
from fincopilot_api.sessions import require_principal

router = APIRouter(
    prefix="/api/v1/users/me/presentation",
    tags=["presentation"],
    responses={
        code: {"model": ErrorEnvelope} for code in (401, 403, 409, 422, 500, 503)
    },
)
CurrentUser = Annotated[Principal, Depends(require_principal)]


@router.get(
    "",
    response_model=PresentationPreference,
    operation_id="get_presentation_preference",
)
async def read(
    request: Request, response: Response, principal: CurrentUser
) -> PresentationPreference:
    response.headers["Cache-Control"] = "no-store"
    return await preference(request.app.state.sessions, principal)


@router.patch(
    "",
    response_model=PresentationPreference,
    operation_id="set_presentation_preference",
)
async def write(
    request: Request,
    response: Response,
    principal: CurrentUser,
    change: PresentationChange,
    x_preference_principal: Annotated[UUID, Header()],
) -> PresentationPreference:
    # Stops a late request prepared under principal A from writing principal B
    # after a concurrent sign-out/sign-in changed the browser cookie.
    if x_preference_principal != principal.id:
        raise HTTPException(409)
    response.headers["Cache-Control"] = "no-store"
    return await preference(request.app.state.sessions, principal, change)
