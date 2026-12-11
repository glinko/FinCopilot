"""Current Owner income and literal cash-flow composition, without public transport."""

from dataclasses import asdict, dataclass, replace
from datetime import datetime, timedelta
from typing import Literal, cast
from uuid import UUID

from fincopilot_financial_domain.economic_contributions import Contributions, RelationshipEvidence
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.income_cashflow import (
    CashflowReport,
    CashRequest,
    IncomeReport,
    IncomeRequest,
    aggregate_cash,
    aggregate_income,
)
from fincopilot_financial_domain.metric_readiness import (
    MetricProfile,
    MetricReadiness,
    MetricRequest,
    assess_metric,
)
from fincopilot_financial_domain.quality import Request, aware
from sqlalchemy import text

from fincopilot_api import data_quality, economic_contributions
from fincopilot_api.analytics_read_context import (
    AnalyticsReadContext,
    reader_execute,
    reader_scalar,
    require_reader,
)
from fincopilot_api.analytics_scope import OwnerSelection, current_owner, digest
from fincopilot_api.transfer_matching import PARAMETERS, PERIOD, parameters
from fincopilot_api.workspace_authorization import resolve_read_scope


@dataclass(frozen=True, slots=True)
class OwnerCashflow:
    income: IncomeReport
    cash: CashflowReport
    scope_key: str
    authority_revision: str
    revision: str
    source_revision: str
    evaluated_at: datetime
    rule_version: str = "income-cashflow-v1"


async def _proofs(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    ids: tuple[UUID, ...],
) -> tuple[RelationshipEvidence, ...]:
    if not ids:
        return ()
    raw = await reader_scalar(
        context,
        "SELECT app.contribution_inputs("
        + PARAMETERS
        + ",CAST(:transactions AS uuid[]),"
        + PERIOD
        + ")",
        {**parameters(selection), "transactions": list(ids)},
    )
    found: dict[tuple[str, UUID, UUID | None], RelationshipEvidence] = {}
    for row in raw:
        for item in row["relationships"]:
            link = item["link"]
            if (
                link["kind"] not in {"internal_transfer", "credit_card_payment"}
                or link["state"] != "confirmed"
                or link["evidence_revision"] != link["current_evidence_revision"]
                or link["target_id"] is None
                or UUID(link["source_id"]) not in ids
                or UUID(link["target_id"]) not in ids
            ):
                continue
            evidence = economic_contributions._relationship(item, selection)
            if evidence.target is None or not (
                evidence.link.matched.amount_minor
                == abs(evidence.source.amount.amount_minor)
                == abs(evidence.target.amount.amount_minor)
            ):
                continue
            found[evidence.link.kind, evidence.link.source_id, evidence.link.target_id] = evidence
    if len(found) > 100:
        raise FinancialValidation("Current transfer proof bound exceeded")
    return tuple(found.values())


async def _readiness(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    evaluated_at: datetime,
    profile: MetricProfile | None,
    values: tuple[Contributions, ...],
    truncated: bool,
    metrics: tuple[str, ...],
    *,
    cash_accounts: tuple[UUID, ...] | None = None,
) -> tuple[tuple[MetricReadiness, ...], str]:
    q = selection.query
    inputs = await data_quality._collect(
        context,
        await resolve_read_scope(context, "unified", list(q.workspace_ids)),
        Request(q.start, q.end_exclusive - timedelta(days=1), evaluated_at, "account_overview"),
        trusted_history=True,
        selected_accounts=selection.account_ids if cash_accounts is None else cash_accounts,
        currency=q.currency,
        include_pending=q.include_pending,
    )
    proof = []
    for window in inputs.groups:
        unit = window.accounts[0].evidence
        matching = tuple(
            value
            for value in values
            if value.record.posting.status == "posted"
            and (cash_accounts is None or value.record.posting.account_id in cash_accounts)
            and (
                value.record.posting.amount.currency,
                value.record.posting.amount.currency_exponent,
            )
            == (unit.currency, unit.exponent)
        )
        bound = replace(
            window,
            economic_contributions=matching,
            records_truncated=window.records_truncated or truncated,
        )
        for metric in metrics:
            proof.append(
                assess_metric(
                    bound,
                    MetricRequest(
                        metric,
                        "cash_movement"
                        if cash_accounts is not None
                        else "account_activity"
                        if q.basis == "cash_movement"
                        else q.basis,
                        q.start,
                        q.end_exclusive,
                        evaluated_at,
                    ),
                    profile,
                )
            )
    return tuple(proof), inputs.revision


async def owner(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    evaluated_at: datetime,
    *,
    profile: MetricProfile | None = None,
    purposes: frozenset[str] | None = None,
    purpose_workspaces: tuple[UUID, ...] | None = None,
    period: Literal["day", "week", "month"] = "month",
) -> OwnerCashflow:
    selection = await current_owner(context, selection)
    aware(evaluated_at)
    if profile is not None and not isinstance(profile, MetricProfile):
        raise FinancialValidation("Invalid metric profile")
    if selection.query.basis not in {"account_activity", "economic_purpose", "cash_movement"}:
        raise FinancialValidation("Invalid income/cash selection")
    if purposes is not None and (
        type(purposes) is not frozenset
        or not purposes
        or not purposes <= {"personal", "business", "unknown"}
    ):
        raise FinancialValidation("Invalid income purpose filter")
    if purpose_workspaces is not None and (
        type(purpose_workspaces) is not tuple
        or not purpose_workspaces
        or any(type(value) is not UUID for value in purpose_workspaces)
        or len(set(purpose_workspaces)) != len(purpose_workspaces)
        or not set(purpose_workspaces) <= set(selection.query.workspace_ids)
    ):
        raise FinancialValidation("Income purpose targets must be selected Owner workspaces")
    q = selection.query
    basis = "account_activity" if q.basis == "cash_movement" else q.basis
    request = IncomeRequest(
        q.start,
        q.end_exclusive,
        basis,
        period,
        (purpose_workspaces or q.workspace_ids)
        if basis == "economic_purpose"
        else purpose_workspaces,
        cast(tuple[Literal["personal", "business", "unknown"], ...], tuple(sorted(purposes)))
        if purposes
        else None,
    )
    economic = await economic_contributions.contributions(context, selection)
    proof, revision = await _readiness(
        context,
        selection,
        evaluated_at,
        profile,
        economic.items,
        economic.truncated,
        (
            "economic_income",
            "economic_surplus",
            "gross_spending",
            "spending_refunds",
            "net_spending",
        ),
    )
    # Read actual canonical metadata under the same current Owner/source locks.
    cash_accounts = tuple(
        (
            await reader_execute(
                context,
                "cash_accounts",
                text("""SELECT id FROM app.accounts
      WHERE tenant_id=:tenant AND id=ANY(CAST(:ids AS uuid[])) AND account_type IN('checking','savings') ORDER BY id"""),
                {"tenant": context.scope.tenant_id, "ids": list(selection.account_ids)},
            )
        )
        .scalars()
        .all()
    )
    cash_proof, cash_revision = await _readiness(
        context,
        selection,
        evaluated_at,
        profile,
        economic.items,
        economic.truncated,
        (
            "cash_inflows",
            "cash_outflows",
            "net_cash_movement",
            "financing_inflows",
            "financing_outflows",
            "cross_context_transfers",
        ),
        cash_accounts=cash_accounts,
    )
    relationships = await _proofs(
        context, selection, tuple(value.record.posting.id for value in economic.items)
    )
    income = aggregate_income(economic.items, request, proof)
    cash = aggregate_cash(
        economic.items,
        CashRequest(q.start, q.end_exclusive, period),
        cash_proof,
        relationships=relationships,
    )
    require_reader(context, selection.tenant)
    return OwnerCashflow(
        income,
        cash,
        selection.scope_key,
        selection.authority_revision,
        digest(
            "owner-income-cashflow-v1",
            selection.scope_key,
            selection.authority_revision,
            economic.revision,
            revision,
            cash_revision,
            profile.revision if profile else None,
            evaluated_at,
            asdict(income),
            asdict(cash),
        ),
        economic.revision,
        evaluated_at,
    )
