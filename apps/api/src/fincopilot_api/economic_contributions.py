"""Current Owner economic contributions and explicit refund proposals; no transport."""

import hmac
import re
from dataclasses import asdict, dataclass, replace
from datetime import date
from typing import Any, Literal, cast
from uuid import UUID

from fincopilot_financial_domain.attribution import assess
from fincopilot_financial_domain.economic_contributions import (
    Contributions,
    EconomicLink,
    EconomicRecord,
    RelationshipEvidence,
    evaluate,
)
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.models import Allocation
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.taxonomy import CategoryProjection
from fincopilot_financial_domain.transfer_matching import Posting
from sqlalchemy import text

from fincopilot_api import economic_relationships as economic
from fincopilot_api import financial_history
from fincopilot_api.analytics_read_context import (
    AnalyticsReadContext,
    reader_execute,
    reader_scalar,
    require_reader,
)
from fincopilot_api.analytics_scope import (
    OwnerSelection,
    current_owner,
    digest,
    owner_records,
    scalar,
)
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.transfer_matching import PARAMETERS, PERIOD, parameters
from fincopilot_api.workspace_authorization import WorkspaceScope, resolve_scope


@dataclass(frozen=True, slots=True)
class RefundPolicy:
    version: str
    max_days: int

    def __post_init__(self) -> None:
        if (
            type(self.version) is not str
            or re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", self.version) is None
            or type(self.max_days) is not int
            or not 0 <= self.max_days <= 3660
        ):
            raise FinancialValidation("Explicit bounded refund policy required")


@dataclass(frozen=True, slots=True)
class RefundOffer:
    purchase: Posting
    source_id: UUID
    target_id: UUID
    evidence_revision: str
    relationship_id: UUID | None
    state: str | None
    auto_confirm_eligible: Literal[False] = False


@dataclass(frozen=True, slots=True)
class CandidatePage:
    anchor: Posting
    items: tuple[RefundOffer, ...]
    next_cursor: UUID | None
    scope_key: str
    revision: str
    coverage: Literal["bounded_local_window"] = "bounded_local_window"


@dataclass(frozen=True, slots=True)
class ContributionWindow:
    items: tuple[Contributions, ...]
    scope_key: str
    authority_revision: str
    revision: str
    truncated: bool
    coverage: Literal["bounded_local_window"] = "bounded_local_window"


def _posting(raw: Any, selection: OwnerSelection, *, reporting: bool) -> Posting:
    if not isinstance(raw, dict):
        raise FinancialValidation("Invalid contribution source")
    legacy = raw.get("legacy") or {}
    value = Posting(
        UUID(raw["id"]),
        UUID(raw["account_id"]),
        UUID(raw["workspace_id"]),
        Money(int(raw["amount_minor"]), raw["currency"], raw["currency_exponent"]),
        date.fromisoformat(raw["date"]),
        raw["account_type"],
        raw["status"],
        legacy.get("economic_type", "unknown"),
        legacy.get("provenance") in {"user_confirmed", "accountant_reviewed"}
        and legacy.get("source_revision") == raw["source_revision"],
        raw["source_revision"],
    )
    q = selection.query
    if (
        value.account_id not in selection.account_ids
        or value.workspace_id not in q.workspace_ids
        or (q.currency is not None and q.currency != value.amount.currency)
        or (reporting and not q.start <= value.date < q.end_exclusive)
        or (reporting and value.status == "pending" and not q.include_pending)
    ):
        raise FinancialAccessDenied("Contribution outside selected source scope")
    return value


def _relationship(raw: Any, selection: OwnerSelection) -> RelationshipEvidence:
    relation = economic.RelationshipView.model_validate(raw["link"])
    link = EconomicLink(
        relation.kind,
        relation.state,
        relation.source_id,
        relation.target_id,
        Money(int(relation.matched_amount_minor), relation.currency, relation.currency_exponent),
        relation.evidence_revision,
        relation.current_evidence_revision,
        relation.source_revision,
        relation.target_revision,
        relation.revision,
    )
    return RelationshipEvidence(
        link,
        _posting(raw["source"], selection, reporting=False),
        _posting(raw["target"], selection, reporting=False) if raw["target"] else None,
    )


async def contributions(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    ids: tuple[UUID, ...] | None = None,
) -> ContributionWindow:
    selection = await current_owner(context, selection)
    if ids is not None and (
        type(ids) is not tuple
        or not 1 <= len(ids) <= 100
        or any(type(value) is not UUID for value in ids)
        or len(set(ids)) != len(ids)
    ):
        raise FinancialValidation("Select bounded unique contribution records")
    scope = WorkspaceScope(selection.tenant, "unified", selection.query.workspace_ids)
    observations: dict[UUID, financial_history.FinancialRecord] = {}
    truncated = False
    page_revisions = []
    if ids is None:
        cursor = None
        for _ in range(4):
            page = await owner_records(context, selection, cursor=cursor, limit=25)
            observations.update((value.transaction.id, value) for value in page.items)
            page_revisions.append(page.revision)
            cursor = page.next_cursor
            if cursor is None:
                break
        truncated = cursor is not None
        ids = tuple(observations)
    if not ids:
        return ContributionWindow(
            (),
            selection.scope_key,
            selection.authority_revision,
            digest("economic-window-v1", selection.scope_key, page_revisions, truncated),
            truncated,
        )
    # Bound expensive source/proof hydration per SQL statement, while retaining
    # the complete window for cross-batch relationships and the final digest.
    # Every call uses this same verified transaction; no partial window escapes.
    raw: list[Any] = []
    for offset in range(0, len(ids), 10):
        batch = ids[offset : offset + 10]
        values = await reader_scalar(
            context,
            "SELECT app.contribution_batch_inputs("
            + PARAMETERS
            + ",CAST(:selected AS uuid[]),CAST(:transactions AS uuid[]),"
            + PERIOD
            + ")",
            {**parameters(selection), "selected": list(ids), "transactions": list(batch)},
        )
        if not isinstance(values, list) or len(values) != len(batch):
            raise FinancialValidation("Invalid contribution response")
        raw.extend(values)
    # Type is context metadata of the already selected current Owner workspaces,
    # not an extra grant. Never fetch hidden/unselected allocation target metadata.
    target_kinds: dict[UUID, str] = dict(
        cast(
            list[tuple[UUID, str]],
            (
                await reader_execute(
                    context,
                    "workspace_kinds",
                    text(
                        "SELECT id,type::text FROM app.workspaces WHERE tenant_id=:tenant AND id=ANY(CAST(:ids AS uuid[]))"
                    ),
                    {"tenant": context.scope.tenant_id, "ids": list(selection.query.workspace_ids)},
                )
            ).all(),
        )
    )
    results = []
    for identity, row in zip(ids, raw, strict=True):
        value = _posting(row["posting"], selection, reporting=True)
        if value.id != identity:
            raise FinancialConflict("Contribution source changed")
        observation = observations.get(identity) or await financial_history.record(
            context, scope, identity
        )
        tx = observation.transaction
        if (
            tx.source_revision != value.source_revision
            or tx.classification_revision != row["posting"]["classification_revision"]
        ):
            raise FinancialConflict("Contribution source changed")
        category = observation.category
        projected = CategoryProjection(
            category.state,
            category.code,
            category.label,
            1,
            category.source,
            value.source_revision,
            category.confirmed,
            category.needs_review,
            category.reason,
            source_alignment=category.source_alignment,
        )
        purpose = assess(
            row["posting"], category.code if not category.needs_review else "uncategorized"
        )
        if tx.active_allocations and any(
            entry.purpose == "business"
            and entry.workspace_id in target_kinds
            and target_kinds[entry.workspace_id] != "business"
            for entry in tx.active_allocations.entries
        ):
            purpose = replace(
                purpose,
                needs_review=True,
                reasons=tuple(sorted(set(purpose.reasons) | {"allocation_target_kind_conflict"})),
            )
        record = EconomicRecord(
            value,
            projected,
            tx.merchant_name,
            purpose,
            tuple(
                Allocation(
                    entry.workspace_id,
                    Money(
                        int(entry.amount.amount_minor),
                        entry.amount.currency,
                        entry.amount.currency_exponent,
                    ),
                    entry.purpose,
                )
                for entry in tx.active_allocations.entries
            )
            if tx.active_allocations
            else (),
            tx.classification_revision,
            tx.allocation_revision,
            tx.allocation_state,
        )
        results.append(
            evaluate(
                record,
                tuple(_relationship(item, selection) for item in row["relationships"]),
                selected_ids=frozenset(ids),
            )
        )
    require_reader(context, selection.tenant)
    return ContributionWindow(
        tuple(results),
        selection.scope_key,
        selection.authority_revision,
        digest(
            "economic-window-v1",
            selection.scope_key,
            selection.authority_revision,
            page_revisions,
            raw,
            [asdict(value) for value in results],
            truncated,
        ),
        truncated,
    )


async def refund_candidates(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    refund_id: UUID,
    policy: RefundPolicy,
    *,
    cursor: UUID | None = None,
    limit: int = 25,
) -> CandidatePage:
    selection = await current_owner(context, selection)
    if (
        not isinstance(policy, RefundPolicy)
        or type(refund_id) is not UUID
        or (cursor is not None and type(cursor) is not UUID)
        or type(limit) is not int
        or not 1 <= limit <= 25
    ):
        raise FinancialValidation("Invalid refund request")
    raw = await scalar(
        context,
        "SELECT app.refund_candidates("
        + PARAMETERS
        + ",:refund,"
        + PERIOD
        + ",:days,:cursor,:limit)",
        {
            **parameters(selection),
            "refund": refund_id,
            "days": policy.max_days,
            "cursor": cursor,
            "limit": limit,
        },
    )
    if (
        not isinstance(raw, dict)
        or not isinstance(raw.get("items"), list)
        or len(raw["items"]) > limit
    ):
        raise FinancialValidation("Invalid refund response")
    anchor = _posting(raw["anchor"], selection, reporting=True)
    offers = []
    for pair in raw["items"]:
        purchase = _posting(pair["purchase"], selection, reporting=False)
        relation = (
            economic.RelationshipView.model_validate(pair["relationship"])
            if pair["relationship"]
            else None
        )
        offers.append(
            RefundOffer(
                purchase,
                purchase.id,
                anchor.id,
                pair["evidence_revision"],
                relation.id if relation else None,
                relation.state if relation else None,
            )
        )
    context.require_scope(selection.tenant)
    return CandidatePage(
        anchor,
        tuple(offers),
        UUID(raw["next_cursor"]) if raw["next_cursor"] else None,
        selection.scope_key,
        digest(
            "refund-candidates-v1",
            selection.scope_key,
            selection.authority_revision,
            asdict(policy),
            cursor,
            limit,
            raw,
        ),
    )


async def propose_refund(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    purchase_id: UUID,
    refund_id: UUID,
    matched: Money,
    policy: RefundPolicy,
    request_id: UUID,
    expected_evidence_revision: str,
) -> economic.RelationshipView:
    selection = await current_owner(context, selection)
    if (
        not isinstance(policy, RefundPolicy)
        or not isinstance(matched, Money)
        or matched.amount_minor <= 0
        or any(type(value) is not UUID for value in (purchase_id, refund_id, request_id))
        or type(expected_evidence_revision) is not str
        or re.fullmatch(r"[a-f0-9]{64}", expected_evidence_revision) is None
    ):
        raise FinancialValidation("Invalid refund proposal")
    raw = await scalar(
        context,
        "SELECT app.refund_pair(" + PARAMETERS + ",:purchase,:refund," + PERIOD + ",:days)",
        {
            **parameters(selection),
            "purchase": purchase_id,
            "refund": refund_id,
            "days": policy.max_days,
        },
    )
    refund = _posting(raw["refund"], selection, reporting=True)
    matched.compatible(refund.amount)
    if matched.amount_minor > refund.amount.amount_minor:
        raise FinancialValidation("Refund match exceeds source")
    if not hmac.compare_digest(raw["evidence_revision"], expected_evidence_revision):
        raise FinancialConflict("Refund evidence changed")
    result = await economic.propose(
        context,
        await resolve_scope(context, "unified", list(selection.query.workspace_ids)),
        economic.RelationshipDraft.model_validate(
            {
                "kind": "refund",
                "source_id": purchase_id,
                "target_id": refund_id,
                "matched_amount_minor": str(matched.amount_minor),
                "currency": matched.currency,
                "currency_exponent": matched.currency_exponent,
                "evidence_revision": expected_evidence_revision,
            }
        ),
        request_id,
    )
    context.require_scope(selection.tenant)
    return result
