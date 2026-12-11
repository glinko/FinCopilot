"""Current-authority liquidity collector; no saved estimate is a cash grant."""

from dataclasses import asdict, dataclass, replace
from datetime import datetime
from uuid import UUID

from fincopilot_financial_domain import liquidity as domain
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_readiness import (
    MetricProfile,
    MetricReadiness,
    MetricRequest,
    assess_metric,
)
from fincopilot_financial_domain.quality import aware

from fincopilot_api import balance_analytics, planning_inputs
from fincopilot_api.analytics_read_context import AnalyticsReadContext
from fincopilot_api.analytics_scope import OwnerSelection, current_owner, digest, select_owner
from fincopilot_api.balance_analytics import ReportingCalendar, _rows


@dataclass(frozen=True, slots=True)
class OwnerLiquidity:
    plan_id: UUID
    report: domain.LiquidityReport
    scope_key: str
    authority_revision: str
    revision: str
    evaluated_at: datetime
    balance_revision: str
    planning_revision: str
    balance_observed_at: tuple[tuple[UUID, datetime | None], ...]
    warnings: tuple[str, ...]
    metric_readiness: MetricReadiness


async def owner(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    plan_id: UUID,
    evaluated_at: datetime,
    *,
    profile: MetricProfile | None = None,
    calendar: ReportingCalendar | None = None,
    include_confirmed_income: bool = False,
) -> OwnerLiquidity:
    selection = await current_owner(context, selection)
    aware(evaluated_at)
    if type(plan_id) is not UUID or type(include_confirmed_income) is not bool:
        raise FinancialValidation("Invalid liquidity request")
    if calendar is not None and not isinstance(calendar, ReportingCalendar):
        raise FinancialValidation("Invalid trusted reporting calendar")
    # A timestamp's supplied offset is not a reporting-timezone decision.
    plan = await planning_inputs.get_plan(context, selection, plan_id)
    inputs = plan.inputs.domain()
    missing: set[str] = set()
    valid_calendar = calendar is not None and set(calendar.workspace_ids) == {inputs.workspace_id}
    if not valid_calendar:
        missing.add("reporting_calendar_unconfigured")
    evaluated_on = (
        evaluated_at.astimezone(calendar.zone).date()
        if valid_calendar and calendar is not None
        else inputs.start
    )
    prepared = await planning_inputs.calendar(context, selection, plan_id, evaluated_on)
    missing.update(prepared.prepared["missing_requirements"])
    rows = await _rows(
        context,
        """SELECT a.*,w.type::text AS context_kind,n.environment AS source_environment
        FROM app.accounts a JOIN app.workspaces w ON(w.tenant_id,w.id)=(a.tenant_id,a.source_workspace_id)
        JOIN app.connections c ON(c.tenant_id,c.id)=(a.tenant_id,a.connection_id)
        JOIN app.provider_namespaces n ON(n.tenant_id,n.id)=(c.tenant_id,c.provider_namespace_id)
        WHERE a.tenant_id=:tenant AND a.id=ANY(CAST(:accounts AS uuid[])) ORDER BY a.id LIMIT 26""",
        {"tenant": context.scope.tenant_id, "accounts": list(inputs.account_ids)},
        operation="liquidity_accounts",
    )
    if len(rows) != len(inputs.account_ids):
        raise FinancialValidation("Current complete planning account scope required")
    kind = rows[0]["context_kind"]
    if kind not in {"personal", "household", "business"}:
        raise FinancialValidation("Unsupported planning context")
    selected = await select_owner(
        context,
        selection.query.model_copy(
            update={
                "view": kind,
                "workspace_ids": (inputs.workspace_id,),
                "account_ids": inputs.account_ids,
                "currency": inputs.currency,
                "basis": "cash_movement",
            }
        ),
    )
    balances = await balance_analytics.owner(context, selected, evaluated_at, profile=profile)
    by_id = {value.account_id: value for value in balances.report.accounts}
    if balances.accounts_truncated:
        missing.add("complete_selected_scope")
    cash = []
    source_families = set()
    for row in rows:
        reasons: set[str] = set()
        balance = by_id.get(row["id"])
        latest = balance.latest if balance is not None else None
        if row["source_workspace_id"] != inputs.workspace_id or row["account_type"] not in {
            "checking",
            "savings",
        }:
            reasons.add("eligible_cash_context_required")
        expected = {"business"} if kind == "business" else {"individual", "joint"}
        if row["ownership"] not in expected:
            reasons.add("eligible_economic_ownership_required")
        # Only the actual synthetic source contract proves unrestricted available
        # cash/hold semantics today. A generic bank 'available' field is insufficient.
        if row["provider"] != "mock" or row["source_environment"] != "synthetic":
            reasons.add("available_cash_semantics_unverified")
        if latest is not None:
            sources = await _rows(
                context,
                """SELECT b.account_id,b.binding_id,s.provider,n.environment
                FROM app.balance_history b JOIN app.accounts s ON(s.tenant_id,s.id)=(b.tenant_id,b.account_id)
                JOIN app.connections c ON(c.tenant_id,c.id)=(s.tenant_id,s.connection_id)
                JOIN app.provider_namespaces n ON(n.tenant_id,n.id)=(c.tenant_id,c.provider_namespace_id)
                WHERE b.tenant_id=:tenant AND b.id=:id AND b.display_account_id=:account AND b.source_current LIMIT 1""",
                {"tenant": context.scope.tenant_id, "id": latest.id, "account": row["id"]},
                operation="liquidity_observation_source",
            )
            if len(sources) != 1 or (sources[0]["provider"], sources[0]["environment"]) != (
                "mock",
                "synthetic",
            ):
                reasons.add("available_cash_semantics_unverified")
            else:
                family = (sources[0]["account_id"], sources[0]["binding_id"])
                if family in source_families:
                    missing.add("duplicate_cash_source_unresolved")
                source_families.add(family)
        if latest is None or latest.origin not in {
            "mock_balance_observation_v1",
            "provider_record_instant",
        }:
            reasons.add("trusted_available_observation_required")
        cash.append(
            domain.CashAccount(
                row["id"],
                row["source_workspace_id"],
                latest.available if latest else None,
                latest.id if latest else None,
                tuple(sorted(reasons)),
            )
        )
    result = domain.estimate(
        inputs,
        tuple(value.domain(value.effective_state) for value in prepared.items),
        tuple(cash),
        evaluated_on,
        context_kind=kind,
        include_confirmed_income=include_confirmed_income,
        missing_requirements=tuple(sorted(missing)),
    )
    # Reuse the actual collector evidence, not another metric's configured age.
    # Only the actual calculated planning report discharges P2-13's missing
    # planning-producer prerequisite. A generic readiness call stays unavailable.
    if len(balances.metric_windows) != 1:
        raise FinancialValidation("One complete current cash currency window required")
    proof = assess_metric(
        replace(balances.metric_windows[0], planning_report=result),
        MetricRequest(
            result.metric_id, "cash_movement", inputs.start, inputs.end_exclusive, evaluated_at
        ),
        profile,
    )
    if proof.missing_requirements or proof.status not in {"ready", "ready_with_warnings"}:
        result = domain.estimate(
            inputs,
            tuple(value.domain(value.effective_state) for value in prepared.items),
            tuple(cash),
            evaluated_on,
            context_kind=kind,
            include_confirmed_income=include_confirmed_income,
            missing_requirements=tuple(sorted(missing | set(proof.missing_requirements))),
        )
    # Lock ordering is the existing reconciliation/quality path. Repeat the
    # current plan and balance collectors before returning, detecting source/CAS
    # changes even at READ COMMITTED. No caller supplies a reflected=true flag.
    final_plan = await planning_inputs.calendar(context, selected, plan_id, evaluated_on)
    final_balances = await balance_analytics.owner(context, selected, evaluated_at, profile=profile)
    if final_plan != prepared or final_balances.revision != balances.revision:
        from fincopilot_financial_domain.errors import FinancialConflict

        raise FinancialConflict("Liquidity evidence changed")
    await current_owner(context, selection)
    revision = digest(
        domain.VERSION,
        plan_id,
        prepared.model_dump(mode="json"),
        balances.revision,
        [dict(row) for row in rows],
        asdict(result),
        asdict(proof),
        profile.revision if profile else None,
        calendar.version if calendar else None,
        str(calendar.zone) if calendar else None,
        evaluated_at,
    )
    return OwnerLiquidity(
        plan_id,
        result,
        selected.scope_key,
        selected.authority_revision,
        revision,
        evaluated_at,
        balances.revision,
        prepared.evidence_revision,
        tuple(
            (value.account_id, value.latest.observed_at if value.latest else None)
            for value in balances.report.accounts
        ),
        tuple(
            sorted(
                set(proof.warnings)
                | {
                    "planning_support_not_spending_guarantee",
                    "synthetic_mock_available_cash_contract",
                }
            )
        ),
        proof,
    )
