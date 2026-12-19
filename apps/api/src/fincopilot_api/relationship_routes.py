"""Bounded Owner review of existing economic intent; no raw snapshot delivery."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Request
from fincopilot_financial_domain.errors import FinancialAccessDenied
from pydantic import Field, StrictBool, model_validator

from fincopilot_api import economic_relationships as economic
from fincopilot_api import transfer_matching
from fincopilot_api.analytics_contracts import Revision
from fincopilot_api.analytics_routes import OwnerRequest, owner_operation
from fincopilot_api.analytics_scope import OwnerSelection
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import WorkspaceScope, resolve_scope
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/analytics/owner/relationships",
    tags=["owner-relationship-review"],
    responses={code: {"model": ErrorEnvelope} for code in (401, 403, 404, 409, 422, 503)},
)


class RelationshipPageRequest(OwnerRequest):
    cursor: UUID | None = None
    limit: int = Field(default=25, strict=True, ge=1, le=25)


class RelationshipObjectRequest(OwnerRequest):
    id: UUID


class RelationshipPrepareRequest(OwnerRequest):
    source_id: UUID
    target_id: UUID | None = None

    @model_validator(mode="after")
    def distinct_sources(self) -> "RelationshipPrepareRequest":
        if self.source_id == self.target_id:
            raise ValueError("Distinct relationship sources required")
        return self


class ExplicitRelationshipRequest(OwnerRequest):
    confirmed: StrictBool

    @model_validator(mode="after")
    def explicit(self) -> "ExplicitRelationshipRequest":
        if not self.confirmed:
            raise ValueError("Explicit relationship decision required")
        return self


class RelationshipProposeRequest(ExplicitRelationshipRequest):
    data: economic.RelationshipDraft
    request_id: UUID


class RelationshipReviewRequest(ExplicitRelationshipRequest):
    id: UUID
    decision: economic.RelationshipReview


class RelationshipResponse(ApiModel):
    relationship: economic.RelationshipView
    scope_key: Revision
    authority_revision: Revision


class RelationshipPageResponse(ApiModel):
    items: tuple[economic.RelationshipView, ...]
    next_cursor: UUID | None
    coverage: Literal["bounded_local_window"] = "bounded_local_window"
    scope_key: Revision
    authority_revision: Revision


class RelationshipProof(ApiModel):
    source_id: UUID
    target_id: UUID | None
    evidence_revision: Revision
    scope_key: Revision
    authority_revision: Revision


async def _snapshot(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    selection: OwnerSelection,
    source_id: UUID,
    target_id: UUID | None,
) -> economic.RelationshipEvidence:
    # The underlying lifecycle authorizes selected workspaces. This delivery
    # contract additionally respects the selected accounts, period, currency and
    # pending policy for BOTH endpoints, without returning its private raw JSON.
    snapshot = await economic.snapshot(context, scope, source_id, target_id)
    transfer_matching.posting(snapshot.source, selection)
    if snapshot.target is not None:
        transfer_matching.posting(snapshot.target, selection)
    return snapshot


def _response(selection: OwnerSelection, value: economic.RelationshipView) -> RelationshipResponse:
    if selection.query.currency is not None and value.currency != selection.query.currency:
        raise FinancialAccessDenied("Relationship outside selected currency")
    return RelationshipResponse(
        relationship=value,
        scope_key=selection.scope_key,
        authority_revision=selection.authority_revision,
    )


@router.post(
    "/page", response_model=RelationshipPageResponse, operation_id="page_owner_relationships"
)
async def page(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: RelationshipPageRequest
) -> RelationshipPageResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        scope = await resolve_scope(context, "unified", list(selection.query.workspace_ids))
        result = await economic.list_relationships(context, scope, value.limit, value.cursor)
        items = []
        for row in result.items:
            if selection.query.currency is not None and row.currency != selection.query.currency:
                continue
            snapshot = await economic.snapshot(context, scope, row.source_id, row.target_id)
            try:
                transfer_matching.posting(snapshot.source, selection)
                if snapshot.target is not None:
                    transfer_matching.posting(snapshot.target, selection)
            except FinancialAccessDenied:
                # Filter a bounded authorized local window. Do not swallow an
                # actual source/consent denial from the preceding snapshot.
                continue
            items.append(row)
        return RelationshipPageResponse(
            items=tuple(items),
            next_cursor=result.next_cursor,
            scope_key=selection.scope_key,
            authority_revision=selection.authority_revision,
        )


@router.post("/read", response_model=RelationshipResponse, operation_id="read_owner_relationship")
async def read(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    value: RelationshipObjectRequest,
) -> RelationshipResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        scope = await resolve_scope(context, "unified", list(selection.query.workspace_ids))
        result = await economic.get(context, scope, value.id)
        await _snapshot(context, scope, selection, result.source_id, result.target_id)
        return _response(selection, result)


@router.post(
    "/prepare", response_model=RelationshipProof, operation_id="prepare_owner_relationship"
)
async def prepare(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    value: RelationshipPrepareRequest,
) -> RelationshipProof:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        scope = await resolve_scope(context, "unified", list(selection.query.workspace_ids))
        proof = await _snapshot(context, scope, selection, value.source_id, value.target_id)
        return RelationshipProof(
            source_id=value.source_id,
            target_id=value.target_id,
            evidence_revision=proof.evidence_revision,
            scope_key=selection.scope_key,
            authority_revision=selection.authority_revision,
        )


@router.post(
    "/propose", response_model=RelationshipResponse, operation_id="propose_owner_relationship"
)
async def propose(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    value: RelationshipProposeRequest,
) -> RelationshipResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        scope = await resolve_scope(context, "unified", list(selection.query.workspace_ids))
        await _snapshot(context, scope, selection, value.data.source_id, value.data.target_id)
        result = await economic.propose(context, scope, value.data, value.request_id)
        return _response(selection, result)


@router.post(
    "/review", response_model=RelationshipResponse, operation_id="review_owner_relationship"
)
async def review(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    value: RelationshipReviewRequest,
) -> RelationshipResponse:
    async with owner_operation(request, principal, tenant, value.query) as (context, selection):
        scope = await resolve_scope(context, "unified", list(selection.query.workspace_ids))
        row = await economic.get(context, scope, value.id)
        await _snapshot(context, scope, selection, row.source_id, row.target_id)
        result = await economic.review(context, scope, value.id, value.decision)
        response = _response(selection, result)
        request.state.analytics_event = "relationship_" + value.decision.state
        return response
