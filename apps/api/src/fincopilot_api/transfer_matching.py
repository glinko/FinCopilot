"""Current Owner matching and settlement primitives; no HTTP or source writer."""

import hmac
import re
from dataclasses import asdict, dataclass
from datetime import date
from typing import Any, Literal, cast
from uuid import UUID

from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.transfer_matching import (
    Candidate,
    CurrentLink,
    Kind,
    MatchPolicy,
    Posting,
    TransferEffect,
    detect,
    transfer_effect,
)

from fincopilot_api import economic_relationships as economic
from fincopilot_api.analytics_scope import OwnerSelection, current_owner, digest, require, scalar
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import resolve_scope


@dataclass(frozen=True, slots=True)
class CandidateOffer:
    kind: Literal["internal_transfer", "credit_card_payment"]
    source_id: UUID
    target_id: UUID
    counterpart: Posting
    evidence_revision: str
    relationship_id: UUID | None
    state: str | None
    reasons: tuple[str, ...]
    auto_confirm_eligible: Literal[False] = False


@dataclass(frozen=True, slots=True)
class CandidatePage:
    anchor: Posting
    items: tuple[CandidateOffer, ...]
    next_cursor: UUID | None
    scope_key: str
    revision: str
    coverage: Literal["bounded_local_window"] = "bounded_local_window"


@dataclass(frozen=True, slots=True)
class EffectPage:
    items: tuple[TransferEffect, ...]
    scope_key: str
    revision: str
    coverage: Literal["bounded_local_window"] = "bounded_local_window"


async def current(context: VerifiedTenantTransaction, selection: OwnerSelection) -> OwnerSelection:
    require(context)
    if not isinstance(selection, OwnerSelection):
        raise FinancialAccessDenied("Matching requires current Owner selection")
    return await current_owner(context, selection)


def parameters(selection: OwnerSelection) -> dict[str, object]:
    return {
        "workspaces": list(selection.query.workspace_ids),
        "accounts": list(selection.account_ids),
        "start": selection.query.start,
        "end": selection.query.end_exclusive,
        "currency": selection.query.currency,
    }


PARAMETERS = "CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[])"
PERIOD = ":start,:end,:currency"


def posting(raw: Any, selection: OwnerSelection) -> Posting:
    if not isinstance(raw, dict):
        raise FinancialValidation("Invalid matching source response")
    legacy = raw.get("legacy") or {}
    confirmed = (
        legacy.get("provenance") in {"user_confirmed", "accountant_reviewed"}
        and legacy.get("source_revision") == raw["source_revision"]
    )
    value = Posting(
        id=UUID(raw["id"]),
        account_id=UUID(raw["account_id"]),
        workspace_id=UUID(raw["workspace_id"]),
        amount=Money(int(raw["amount_minor"]), raw["currency"], raw["currency_exponent"]),
        date=date.fromisoformat(raw["date"]),
        account_type=raw["account_type"],
        status=raw["status"],
        economic_type=legacy.get("economic_type", "unknown"),
        classification_confirmed=confirmed,
        source_revision=raw["source_revision"],
    )
    q = selection.query
    if (
        value.account_id not in selection.account_ids
        or value.workspace_id not in q.workspace_ids
        or not q.start <= value.date < q.end_exclusive
        or (q.currency is not None and q.currency != value.amount.currency)
        or value.status not in ({"posted", "pending"} if q.include_pending else {"posted"})
    ):
        raise FinancialAccessDenied("Matching source outside selected scope")
    return value


def policy_input(policy: MatchPolicy) -> None:
    if not isinstance(policy, MatchPolicy):
        raise FinancialValidation("Explicit matching policy required")


async def candidates(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    anchor_id: UUID,
    policy: MatchPolicy,
    *,
    cursor: UUID | None = None,
    limit: int = 25,
) -> CandidatePage:
    selection = await current(context, selection)
    policy_input(policy)
    if (
        type(anchor_id) is not UUID
        or (cursor is not None and type(cursor) is not UUID)
        or type(limit) is not int
        or not 1 <= limit <= 25
    ):
        raise FinancialValidation("Invalid matching page")
    raw = await scalar(
        context,
        "SELECT app.transfer_candidates("
        + PARAMETERS
        + ",:anchor,"
        + PERIOD
        + ",:days,:cursor,:limit)",
        {
            **parameters(selection),
            "anchor": anchor_id,
            "days": policy.max_days,
            "cursor": cursor,
            "limit": limit,
        },
    )
    if (
        not isinstance(raw, dict)
        or not isinstance(raw.get("items"), list)
        or len(raw["items"]) > 25
    ):
        raise FinancialValidation("Invalid matching response")
    anchor = posting(raw["anchor"], selection)
    others = tuple(
        posting(pair["positive"] if anchor.amount.amount_minor < 0 else pair["negative"], selection)
        for pair in raw["items"]
    )
    proposed = detect(anchor, others, policy, truncated=raw["truncated"])
    by_pair = {(c.source_id, c.target_id): c for c in proposed.candidates}
    offers = []
    for pair, other in zip(raw["items"], others, strict=True):
        source_id, target_id = UUID(pair["negative"]["id"]), UUID(pair["positive"]["id"])
        candidate: Candidate | None = by_pair.get((source_id, target_id))
        if candidate is None or pair["kind"] != candidate.kind:
            raise FinancialValidation("Matching verification disagrees with source")
        relation = (
            economic.RelationshipView.model_validate(pair["relationship"])
            if pair["relationship"]
            else None
        )
        offers.append(
            CandidateOffer(
                candidate.kind,
                source_id,
                target_id,
                other,
                pair["evidence_revision"],
                relation.id if relation else None,
                relation.state if relation else None,
                candidate.reasons,
            )
        )
    context.require_scope(selection.tenant)
    return CandidatePage(
        anchor,
        tuple(offers),
        UUID(raw["next_cursor"]) if raw["next_cursor"] else None,
        selection.scope_key,
        digest(
            "transfer-candidates-v1",
            selection.scope_key,
            selection.authority_revision,
            asdict(policy),
            cursor,
            limit,
            raw,
        ),
    )


async def propose(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    anchor_id: UUID,
    counterpart_id: UUID,
    policy: MatchPolicy,
    request_id: UUID,
    expected_evidence_revision: str,
) -> economic.RelationshipView:
    selection = await current(context, selection)
    policy_input(policy)
    if (
        any(type(value) is not UUID for value in (anchor_id, counterpart_id, request_id))
        or type(expected_evidence_revision) is not str
        or re.fullmatch(r"[a-f0-9]{64}", expected_evidence_revision) is None
    ):
        raise FinancialValidation("Invalid matching proposal")
    pair = await scalar(
        context,
        "SELECT app.transfer_pair(" + PARAMETERS + ",:anchor,:other," + PERIOD + ",:days)",
        {
            **parameters(selection),
            "anchor": anchor_id,
            "other": counterpart_id,
            "days": policy.max_days,
        },
    )
    a, b = posting(pair["negative"], selection), posting(pair["positive"], selection)
    verified = detect(a, (b,), policy)
    if len(verified.candidates) != 1:
        raise FinancialValidation("Invalid matching evidence")
    if not hmac.compare_digest(pair["evidence_revision"], expected_evidence_revision):
        raise FinancialConflict("Matching evidence changed")
    candidate = verified.candidates[0]
    scope = await resolve_scope(context, "unified", list(selection.query.workspace_ids))
    result = await economic.propose(
        context,
        scope,
        economic.RelationshipDraft.model_validate(
            {
                "kind": candidate.kind,
                "source_id": pair["header_source_id"],
                "target_id": pair["header_target_id"],
                "matched_amount_minor": str(b.amount.amount_minor),
                "currency": b.amount.currency,
                "currency_exponent": b.amount.currency_exponent,
                "evidence_revision": expected_evidence_revision,
            }
        ),
        request_id,
    )
    context.require_scope(selection.tenant)
    return result


async def effects(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    ids: tuple[UUID, ...],
) -> EffectPage:
    selection = await current(context, selection)
    if (
        type(ids) is not tuple
        or not 1 <= len(ids) <= 25
        or any(type(value) is not UUID for value in ids)
        or len(set(ids)) != len(ids)
    ):
        raise FinancialValidation("Select bounded unique effect records")
    raw = await scalar(
        context,
        "SELECT app.transfer_effect_inputs("
        + PARAMETERS
        + ",CAST(:transactions AS uuid[]),"
        + PERIOD
        + ")",
        {**parameters(selection), "transactions": list(ids)},
    )
    if not isinstance(raw, list) or len(raw) != len(ids):
        raise FinancialValidation("Invalid effect response")
    selected = frozenset(ids)
    items = []
    for row in raw:
        value = posting(row["posting"], selection)
        relation = (
            economic.RelationshipView.model_validate(row["relationship"])
            if row["relationship"]
            else None
        )
        if relation is not None and relation.kind not in {
            "internal_transfer",
            "credit_card_payment",
        }:
            raise FinancialValidation("Unsupported relationship response")
        link = (
            None
            if relation is None
            else CurrentLink(
                kind=cast(Kind, relation.kind),
                source_id=relation.source_id,
                target_id=relation.target_id,
                matched=Money(
                    int(relation.matched_amount_minor),
                    relation.currency,
                    relation.currency_exponent,
                ),
                state=relation.state,
                evidence_revision=relation.evidence_revision,
                current_evidence_revision=relation.current_evidence_revision,
                source_revision=relation.source_revision,
                target_revision=relation.target_revision,
                revision=relation.revision,
            )
        )
        items.append(
            transfer_effect(
                value,
                link,
                posting(row["source"], selection) if row["source"] else None,
                posting(row["target"], selection) if row["target"] else None,
                selected_ids=selected,
            )
        )
    if tuple(item.posting_id for item in items) != ids:
        raise FinancialValidation("Effect source selection changed")
    context.require_scope(selection.tenant)
    return EffectPage(
        tuple(items),
        selection.scope_key,
        digest(
            "transfer-effects-v1",
            selection.scope_key,
            selection.authority_revision,
            ids,
            raw,
            [asdict(value) for value in items],
        ),
    )
