"""Owner-scoped economic relationship intent; no matching or bank-fact writer."""

from typing import Any, Literal
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.money import MAX_MINOR
from pydantic import Field, StrictBool, model_validator

from fincopilot_api.analytics_scope import require, scalar
from fincopilot_api.contracts import ApiModel, UtcDatetime
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import WorkspaceScope

Kind = Literal[
    "internal_transfer",
    "credit_card_payment",
    "refund",
    "reversal",
    "financing",
    "owner_transfer_candidate",
    "reimbursement_candidate",
]
State = Literal["candidate", "confirmed", "rejected", "invalidated", "needs_review"]


class RelationshipEvidence(ApiModel):
    source: dict[str, Any]
    target: dict[str, Any] | None
    evidence_revision: str = Field(pattern=r"^[a-f0-9]{64}$")


def valid_minor(value: str | None) -> None:
    if value is not None and not 0 < int(value) <= MAX_MINOR:
        raise ValueError("Invalid matched amount")


class RelationshipDraft(ApiModel):
    kind: Kind
    source_id: UUID
    target_id: UUID | None = None
    matched_amount_minor: str = Field(pattern=r"^[1-9][0-9]{0,18}$")
    currency: Literal["USD", "EUR"]
    currency_exponent: Literal[2] = 2
    evidence_revision: str = Field(pattern=r"^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def bounded(self) -> "RelationshipDraft":
        valid_minor(self.matched_amount_minor)
        if self.source_id == self.target_id:
            raise ValueError("A relationship needs distinct source records")
        return self


class RelationshipReview(ApiModel):
    expected_revision: int = Field(strict=True, ge=1, le=2_147_483_646)
    evidence_revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    state: Literal["confirmed", "rejected"]
    request_id: UUID
    confirmed: StrictBool = True
    matched_amount_minor: str | None = Field(default=None, pattern=r"^[1-9][0-9]{0,18}$")

    @model_validator(mode="after")
    def bounded(self) -> "RelationshipReview":
        valid_minor(self.matched_amount_minor)
        return self


class RelationshipView(ApiModel):
    id: UUID
    tenant_id: UUID
    kind: Kind
    state: State
    revision: int
    source_id: UUID
    target_id: UUID | None
    workspace_id: UUID
    target_workspace_id: UUID | None
    source_revision: int
    target_revision: int | None
    matched_amount_minor: str
    currency: Literal["USD", "EUR"]
    currency_exponent: Literal[2]
    evidence_revision: str
    current_evidence_revision: str
    evidence_codes: list[str]
    method_version: Literal["economic_relationships_v1"]
    auto_confirm_eligible: Literal[False] = False
    auto_confirm_reason: Literal["no_verified_source_link"] = "no_verified_source_link"
    confirmed_by: UUID | None
    confirmed_at: UtcDatetime | None
    created_at: UtcDatetime
    updated_at: UtcDatetime


class RelationshipPage(ApiModel):
    items: list[RelationshipView]
    next_cursor: UUID | None
    coverage: Literal["bounded_local_window"] = "bounded_local_window"


class HistoryPage(ApiModel):
    items: list[dict[str, Any]]
    next_revision: int | None


def parameters(context: VerifiedTenantTransaction, scope: WorkspaceScope) -> dict[str, object]:
    require(context, scope.tenant)
    if not 1 <= len(scope.workspace_ids) <= 100:
        raise FinancialValidation("Select a bounded relationship scope")
    return {"workspaces": list(scope.workspace_ids)}


async def snapshot(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    source_id: UUID,
    target_id: UUID | None = None,
) -> RelationshipEvidence:
    value = await scalar(
        context,
        "SELECT app.economic_snapshot(CAST(:workspaces AS uuid[]),:source,:target)",
        {**parameters(context, scope), "source": source_id, "target": target_id},
    )
    return RelationshipEvidence.model_validate(
        {key: value[key] for key in ("source", "target", "evidence_revision")}
    )


async def propose(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    draft: RelationshipDraft,
    request_id: UUID,
) -> RelationshipView:
    value = await scalar(
        context,
        "SELECT app.economic_propose(CAST(:workspaces AS uuid[]),CAST(:draft AS jsonb),:request)",
        {**parameters(context, scope), "draft": draft.model_dump_json(), "request": request_id},
    )
    return RelationshipView.model_validate(value)


async def review(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    identity: UUID,
    decision: RelationshipReview,
) -> RelationshipView:
    if not decision.confirmed:
        raise FinancialValidation("Explicit relationship decision required")
    value = await scalar(
        context,
        "SELECT app.economic_review(CAST(:workspaces AS uuid[]),:id,CAST(:decision AS jsonb))",
        {**parameters(context, scope), "id": identity, "decision": decision.model_dump_json()},
    )
    return RelationshipView.model_validate(value)


async def get(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    identity: UUID,
) -> RelationshipView:
    value = await scalar(
        context,
        "SELECT app.economic_read(CAST(:workspaces AS uuid[]),:id)",
        {**parameters(context, scope), "id": identity},
    )
    return RelationshipView.model_validate(value)


async def list_relationships(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    limit: int = 25,
    cursor: UUID | None = None,
) -> RelationshipPage:
    if (
        type(limit) is not int
        or not 1 <= limit <= 25
        or (cursor is not None and not isinstance(cursor, UUID))
    ):
        raise FinancialValidation("Invalid relationship window")
    value = await scalar(
        context,
        "SELECT app.economic_list(CAST(:workspaces AS uuid[]),:limit,:cursor)",
        {**parameters(context, scope), "limit": limit, "cursor": cursor},
    )
    return RelationshipPage.model_validate(value)


async def history(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    identity: UUID,
    after_revision: int = 0,
    limit: int = 25,
) -> HistoryPage:
    if (
        type(limit) is not int
        or not 1 <= limit <= 25
        or type(after_revision) is not int
        or not 0 <= after_revision <= 2_147_483_646
    ):
        raise FinancialValidation("Invalid relationship history window")
    value = await scalar(
        context,
        "SELECT app.economic_history(CAST(:workspaces AS uuid[]),:id,:after,:limit)",
        {**parameters(context, scope), "id": identity, "after": after_revision, "limit": limit},
    )
    return HistoryPage.model_validate(value)


async def auto_confirm(
    context: VerifiedTenantTransaction,
    scope: WorkspaceScope,
    identity: UUID,
    expected_revision: int,
    evidence_revision: str,
    request_id: UUID,
) -> RelationshipView:
    if type(expected_revision) is not int or not 1 <= expected_revision <= 2_147_483_646:
        raise FinancialValidation("Invalid relationship revision")
    value = await scalar(
        context,
        "SELECT app.economic_auto_review(CAST(:workspaces AS uuid[]),:id,:revision,:evidence,:request)",
        {
            **parameters(context, scope),
            "id": identity,
            "revision": expected_revision,
            "evidence": evidence_revision,
            "request": request_id,
        },
    )
    return RelationshipView.model_validate(value)
