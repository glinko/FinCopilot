"""Principal metadata only. Financial selections/calculations are mode-independent."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import AwareDatetime, Field
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincopilot_api.authorization import tenant_transaction
from fincopilot_api.contracts import ApiModel
from fincopilot_api.identity import Principal

Mode = Literal["CLASSIC", "MODERN"]
Revision = Annotated[int, Field(strict=True, ge=0, le=2147483645)]


class PresentationChange(ApiModel):
    choice: Mode | None
    expected_revision: Revision


class PresentationPreference(ApiModel):
    principal_id: UUID
    choice: Mode | None
    revision: Annotated[int, Field(strict=True, ge=0, le=2147483646)]
    updated_at: AwareDatetime | None
    default_mode: Mode
    effective_mode: Mode
    modern_available: bool
    fallback_reason: Literal["modern_unavailable"] | None
    rollout_revision: Annotated[int, Field(strict=True, ge=1, le=2147483646)]
    contract_version: Literal["presentation-v1"] = "presentation-v1"


def resolve_preference(
    *,
    principal_id: UUID,
    choice: Mode | None,
    revision: int,
    updated_at: datetime | None,
    principal_created_at: datetime,
    modern_available: bool,
    first_available_at: datetime | None,
    rollout_revision: int,
) -> PresentationPreference:
    default: Mode = (
        "MODERN"
        if first_available_at is not None and principal_created_at >= first_available_at
        else "CLASSIC"
    )
    requested = choice or default
    fallback = requested == "MODERN" and not modern_available
    return PresentationPreference(
        principal_id=principal_id,
        choice=choice,
        revision=revision,
        updated_at=updated_at,
        default_mode=default,
        effective_mode="CLASSIC" if fallback else requested,
        modern_available=modern_available,
        fallback_reason="modern_unavailable" if fallback else None,
        rollout_revision=rollout_revision,
    )


class StoredPreference(ApiModel):
    principal_id: UUID
    choice: Mode | None
    revision: int
    updated_at: AwareDatetime | None
    principal_created_at: AwareDatetime
    modern_available: bool
    first_available_at: AwareDatetime | None
    rollout_revision: int

    def resolved(self) -> PresentationPreference:
        return resolve_preference(**self.model_dump())


async def preference(
    factory: async_sessionmaker[AsyncSession],
    principal: Principal,
    change: PresentationChange | None = None,
) -> PresentationPreference:
    try:
        # This legacy-named transaction binds user_id only, intentionally no tenant.
        async with tenant_transaction(factory, principal) as context:
            if change is None:
                result = await context.session.scalar(
                    text("SELECT app.presentation_read()")
                )
            else:
                result = await context.session.scalar(
                    text("SELECT app.presentation_write(:choice,:revision)"),
                    {"choice": change.choice, "revision": change.expected_revision},
                )
            state = StoredPreference.model_validate(result).resolved()
            if state.principal_id != principal.id:
                raise HTTPException(503)
        return state
    except DBAPIError as error:
        code = getattr(error.orig, "sqlstate", None)
        if code in {"P0001", "P0002"}:
            raise HTTPException(409) from None
        if code == "42501":
            raise HTTPException(403) from None
        raise
