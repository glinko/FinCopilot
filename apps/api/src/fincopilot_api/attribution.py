"""Scoped local attribution; a disclosure grant is independent from attribution."""

import json
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from fincopilot_financial_domain.attribution import (
    Attribution,
    TransferCandidate,
    assess,
    transfer_candidates,
)
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.models import Allocation
from sqlalchemy import text

from fincopilot_api import finance, taxonomy
from fincopilot_api.analytics_read_context import (
    AnalyticsReadContext,
    require_reader,
)
from fincopilot_api.tenancy import VerifiedTenantTransaction


async def snapshot(context: AnalyticsReadContext, target: UUID) -> dict[str, Any]:
    require_reader(context, context.scope)
    value = await context.session.scalar(
        text("SELECT app.attribution_snapshot(:id)"), {"id": target}
    )
    if not isinstance(value, dict):
        raise FinancialValidation("Invalid attribution snapshot")
    return value


async def assessment(context: VerifiedTenantTransaction, target: UUID) -> Attribution:
    row = await snapshot(context, target)
    category = await taxonomy.effective(context, target)
    return assess(
        row,
        category.category_code
        if not category.confirmed or not category.needs_review
        else "uncategorized",
    )


async def review(
    context: VerifiedTenantTransaction,
    target: UUID,
    token: str,
    revision: int,
    purpose: str,
    state: str,
    key: UUID,
    parts: tuple[Allocation, ...] | None = None,
) -> UUID:
    context.require_scope(context.scope)
    return await finance.call(
        context,
        "SELECT app.attribution_review(:id,:token,:revision,:purpose,:state,:key,CAST(:parts AS jsonb))",
        {
            "id": target,
            "token": token,
            "revision": revision,
            "purpose": purpose,
            "state": state,
            "key": key,
            "parts": json.dumps([p.to_json() for p in parts]) if parts is not None else None,
        },
    )


async def history(
    context: VerifiedTenantTransaction, target: UUID, limit: int = 50, offset: int = 0
) -> list[dict[str, Any]]:
    context.require_scope(context.scope)
    value = await context.session.scalar(
        text("SELECT app.attribution_history(:id,:limit,:offset)"),
        {"id": target, "limit": limit, "offset": offset},
    )
    if not isinstance(value, list):
        raise FinancialValidation("Invalid attribution history")
    return value


@dataclass(frozen=True, slots=True)
class CandidateWindow:
    candidates: tuple[TransferCandidate, ...]
    incomplete: bool
    rule_version: str = "attribution-v1"


@dataclass(frozen=True, slots=True)
class ReviewItem:
    transaction_id: UUID
    assessment: Attribution


@dataclass(frozen=True, slots=True)
class ReviewWindow:
    items: tuple[ReviewItem, ...]
    incomplete: bool


async def review_queue(
    context: VerifiedTenantTransaction, workspaces: tuple[UUID, ...], limit: int = 100
) -> ReviewWindow:
    context.require_scope(context.scope)
    value = await context.session.scalar(
        text("SELECT app.transfer_context(CAST(:ids AS uuid[]),:limit)"),
        {"ids": list(workspaces), "limit": limit},
    )
    if not isinstance(value, dict):
        raise FinancialValidation("Invalid review window")
    items = []
    for row in value["rows"][:limit]:
        view = await assessment(context, UUID(row["id"]))
        if view.needs_review:
            items.append(ReviewItem(UUID(row["id"]), view))
    return ReviewWindow(tuple(items), value["incomplete"])


async def candidates(
    context: VerifiedTenantTransaction, workspaces: tuple[UUID, ...], limit: int = 100
) -> CandidateWindow:
    context.require_scope(context.scope)
    value = await context.session.scalar(
        text("SELECT app.transfer_context(CAST(:ids AS uuid[]),:limit)"),
        {"ids": list(workspaces), "limit": limit},
    )
    if not isinstance(value, dict):
        raise FinancialValidation("Invalid transfer context")
    rows = value["rows"][:limit]
    ids = {r["id"] for r in rows}
    reviews = [
        r
        for r in value["reviews"]
        if r["left_id"] in ids and (r["right_id"] is None or r["right_id"] in ids)
    ]
    return CandidateWindow(transfer_candidates(rows, reviews), value["incomplete"])


async def review_transfer(
    context: VerifiedTenantTransaction, candidate: TransferCandidate, state: str, key: UUID
) -> UUID:
    context.require_scope(context.scope)
    return await finance.call(
        context,
        "SELECT app.transfer_review(:left,:right,:a,:b,:revision,:state,:key)",
        {
            "left": UUID(candidate.left),
            "right": UUID(candidate.right) if candidate.right else None,
            "a": candidate.left_token,
            "b": candidate.right_token,
            "revision": candidate.revision,
            "state": state,
            "key": key,
        },
    )


async def grant(
    context: VerifiedTenantTransaction,
    target: UUID,
    token: str,
    business: UUID,
    recipient: UUID,
    key: UUID,
) -> UUID:
    context.require_scope(context.scope)
    return await finance.call(
        context,
        "SELECT app.business_projection_grant(:id,:token,:business,:recipient,:key)",
        {"id": target, "token": token, "business": business, "recipient": recipient, "key": key},
    )


async def projection(context: VerifiedTenantTransaction, identity: UUID) -> dict[str, Any]:
    context.require_scope(context.scope)
    value = await context.session.scalar(
        text("SELECT app.business_projection_read(:id)"), {"id": identity}
    )
    if not isinstance(value, dict):
        raise FinancialValidation("Invalid business projection")
    return value


async def projections(
    context: VerifiedTenantTransaction, business: UUID, limit: int = 50, offset: int = 0
) -> list[dict[str, Any]]:
    context.require_scope(context.scope)
    value = await context.session.scalar(
        text("SELECT app.business_projection_list(:business,:limit,:offset)"),
        {"business": business, "limit": limit, "offset": offset},
    )
    if not isinstance(value, list):
        raise FinancialValidation("Invalid business projections")
    return value


async def revoke(context: VerifiedTenantTransaction, identity: UUID) -> None:
    context.require_scope(context.scope)
    from fincopilot_api.privacy_lifecycle import contextual_revoke

    if await contextual_revoke(context, identity, projection=True):
        return
    await context.session.execute(
        text("SELECT app.business_projection_revoke(:id)"), {"id": identity}
    )
