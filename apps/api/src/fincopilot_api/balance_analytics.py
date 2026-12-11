"""Bounded actual selected-source balances under current Owner authority."""

import re
from dataclasses import asdict, dataclass, replace
from datetime import datetime, time, timezone, tzinfo
from typing import Any, Literal, cast
from uuid import UUID

from fincopilot_financial_domain.balance_analytics import (
    AccountBalances,
    BalanceObservation,
    BalanceReport,
    BalanceRequest,
    aggregate,
)
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.metric_readiness import (
    MetricAccount,
    MetricProfile,
    MetricRequest,
    MetricWindow,
    assess_metric,
)
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.quality import AccountEvidence
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api.analytics_read_context import (
    AnalyticsReadContext,
    reader_execute,
    reader_scalar,
    require_reader,
)
from fincopilot_api.analytics_scope import OwnerSelection, current_owner, digest


@dataclass(frozen=True, slots=True)
class ReportingCalendar:
    """Trusted server policy, never an HTTP proof or an operational default."""

    version: str
    zone: tzinfo
    workspace_ids: tuple[UUID, ...]

    def __post_init__(self) -> None:
        if (
            type(self.version) is not str
            or re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}", self.version) is None
            or not isinstance(self.zone, tzinfo)
            or type(self.workspace_ids) is not tuple
            or not 1 <= len(self.workspace_ids) <= 100
            or any(type(value) is not UUID for value in self.workspace_ids)
            or len(set(self.workspace_ids)) != len(self.workspace_ids)
        ):
            raise FinancialValidation("Invalid reporting calendar")


@dataclass(frozen=True, slots=True)
class SnapshotReconciliation:
    account_id: UUID
    status: Literal["matched", "mismatch", "not_comparable"]
    observed_delta: Money | None
    cash_movement: Money | None
    warnings: tuple[str, ...]
    opening_id: UUID | None
    closing_id: UUID | None


@dataclass(frozen=True, slots=True)
class OwnerBalances:
    report: BalanceReport
    scope_key: str
    authority_revision: str
    revision: str
    evaluated_at: datetime
    accounts_truncated: bool
    reconciliation: tuple[SnapshotReconciliation, ...] = ()
    rule_version: str = "balance-analytics-v1"
    metric_windows: tuple[MetricWindow, ...] = ()


async def _rows(
    context: AnalyticsReadContext,
    query: str,
    params: dict[str, object],
    *,
    operation: str,
    mode: str | None = None,
) -> list[Any]:
    try:
        async with context.session.begin_nested():
            return list(
                (await reader_execute(context, operation, text(query), {**params, "mode": mode}))
                .mappings()
                .all()
            )
    except DBAPIError as error:
        state = getattr(error.orig, "sqlstate", None)
        if state == "42501":
            raise FinancialAccessDenied("Balance source access denied") from None
        if state in {"40001", "40P01", "55P03", "57014"}:
            raise FinancialConflict("Balance source changed or unavailable") from None
        raise


COLUMNS = """b.id,b.account_id,b.binding_id,b.source_workspace_id,b.currency,b.currency_exponent,
 b.account_type,b.current_minor::text,b.available_minor::text,b.observed_at,b.recorded_at,
 b.timestamp_source,b.timestamp_precision,
 CASE WHEN b.binding_id IS NOT NULL AND b.source_proof IS NOT NULL AND b.raw_values IS NOT NULL
  AND b.rule_version='balance-v1' THEN 'balance-v1' END AS rule_version"""
BASE = (
    "SELECT "
    + COLUMNS
    + " FROM app.balance_history b WHERE b.tenant_id=:tenant AND b.display_account_id=:account AND b.source_current"
)
ORDER = " ORDER BY b.observed_at DESC NULLS LAST,b.recorded_at DESC,b.id DESC"
FAMILY = " AND b.account_id=:source AND b.binding_id IS NOT DISTINCT FROM CAST(:binding AS uuid)"


def _observation(row: Any, account: Any) -> BalanceObservation:
    if (
        row["source_workspace_id"],
        row["currency"],
        row["currency_exponent"],
        row["account_type"],
    ) != (
        account["source_workspace_id"],
        account["currency"],
        account["currency_exponent"],
        account["account_type"],
    ):
        raise FinancialConflict("Balance account semantics changed")
    origin = (
        "provider_record_instant"
        if row["observed_at"] is not None
        and row["timestamp_source"] == "provider_record"
        and row["timestamp_precision"] == "instant"
        else "mock_balance_observation_v1"
        if account["provider"] == "mock"
        and row["binding_id"] is None
        and row["observed_at"] is not None
        else None
    )
    return BalanceObservation(
        row["id"],
        Money(int(row["current_minor"]), row["currency"], row["currency_exponent"])
        if row["current_minor"] is not None
        else None,
        Money(int(row["available_minor"]), row["currency"], row["currency_exponent"])
        if row["available_minor"] is not None
        else None,
        row["observed_at"],
        row["recorded_at"],
        cast(Literal["provider_record_instant", "mock_balance_observation_v1"] | None, origin),
        row["rule_version"],
        digest(
            "balance-source-family-v1",
            row["account_id"],
            row["binding_id"],
            row["rule_version"],
            row["account_type"],
        ),
    )


async def owner(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    evaluated_at: datetime,
    *,
    profile: MetricProfile | None = None,
    history_start: datetime | None = None,
    history_end_exclusive: datetime | None = None,
    calendar: ReportingCalendar | None = None,
) -> OwnerBalances:
    selection = await current_owner(context, selection)
    request = BalanceRequest(evaluated_at, history_start, history_end_exclusive)
    if calendar is not None and not isinstance(calendar, ReportingCalendar):
        raise FinancialValidation("Invalid reporting calendar")
    if profile is not None and not isinstance(profile, MetricProfile):
        raise FinancialValidation("Invalid metric profile")
    params: dict[str, object] = {
        "tenant": context.scope.tenant_id,
        "ids": list(selection.account_ids),
        "workspaces": list(selection.query.workspace_ids),
        "currency": selection.query.currency,
    }
    accounts = await _rows(
        context,
        """SELECT a.* FROM app.accounts a WHERE a.tenant_id=:tenant
      AND a.id=ANY(CAST(:ids AS uuid[])) AND a.source_workspace_id=ANY(CAST(:workspaces AS uuid[]))
      AND (CAST(:currency AS text) IS NULL OR a.currency=CAST(:currency AS text)) ORDER BY a.id LIMIT 26""",
        params,
        operation="accounts",
    )
    truncated = len(accounts) > 25
    accounts = accounts[:25]
    if accounts:
        await reader_scalar(
            context,
            "SELECT app.quality_lock(CAST(:accounts AS uuid[]))",
            {"accounts": [a["id"] for a in accounts]},
        )
    values = []
    revisions = []
    grouped: dict[tuple[str, int], list[MetricAccount]] = {}
    for account in accounts:
        base_params = {"tenant": context.scope.tenant_id, "account": account["id"]}
        rows = await _rows(
            context,
            BASE + ORDER + " LIMIT 1",
            base_params,
            operation="balance_observations",
            mode="latest",
        )
        history_truncated = False
        if rows:
            latest = rows[0]
            family_params = {
                **base_params,
                "source": latest["account_id"],
                "binding": latest["binding_id"],
                "start": history_start,
                "end": history_end_exclusive,
            }
            if history_start is not None and history_end_exclusive is not None:
                history = await _rows(
                    context,
                    BASE
                    + FAMILY
                    + " AND b.observed_at>=:start AND b.observed_at<:end"
                    + ORDER
                    + " LIMIT 101",
                    family_params,
                    operation="balance_observations",
                    mode="range",
                )
                history_truncated = len(history) > 100
                rows.extend(history[:100])
                rows.extend(
                    await _rows(
                        context,
                        BASE + FAMILY + " AND b.observed_at<=:start" + ORDER + " LIMIT 1",
                        family_params,
                        operation="balance_observations",
                        mode="at_start",
                    )
                )
                rows.extend(
                    await _rows(
                        context,
                        BASE + FAMILY + " AND b.observed_at<=:end" + ORDER + " LIMIT 1",
                        family_params,
                        operation="balance_observations",
                        mode="at_end",
                    )
                )
        # Selection decisions and current source control participate in revision
        # even when a reselected source happens to yield the same balance value.
        choice = await _rows(
            context,
            "SELECT id,revision,source_account_id,binding_id FROM app.balance_source_choices "
            "WHERE tenant_id=:tenant AND account_id=:account ORDER BY revision DESC LIMIT 1",
            base_params,
            operation="balance_choice",
        )
        route = await _rows(
            context,
            "SELECT revision,balances_binding_id FROM app.provider_route_revisions "
            "WHERE tenant_id=:tenant AND account_id=:account ORDER BY revision DESC LIMIT 1",
            base_params,
            operation="balance_route",
        )
        source_control = []
        if rows:
            source_control = await _rows(
                context,
                """SELECT COALESCE(l.control,'enabled') AS control,
                COALESCE(l.source_authorization,'unknown') AS authorization,
                COALESCE(l.connectivity,'unknown') AS connectivity FROM app.accounts source
                LEFT JOIN app.connection_lifecycle l ON l.tenant_id=source.tenant_id AND l.connection_id=source.connection_id
                WHERE source.tenant_id=:tenant AND source.id=:source""",
                {"tenant": context.scope.tenant_id, "source": rows[0]["account_id"]},
                operation="balance_source_control",
            )
        state = source_control[0] if source_control else {}
        connection_state = (
            state.get("control", "enabled")
            if state.get("control", "enabled") != "enabled"
            else "authorization_" + state["authorization"]
            if state.get("authorization") in {"expired", "revoked"}
            else state.get("connectivity", "unknown")
        )
        by_id = {row["id"]: row for row in rows}
        observations = tuple(_observation(row, account) for row in by_id.values())
        value = AccountBalances(
            account["id"],
            account["source_workspace_id"],
            account["account_type"],
            account["currency"],
            account["currency_exponent"],
            observations,
            history_truncated,
        )
        values.append(value)
        latest_value = observations[0] if observations else None
        evidence = AccountEvidence(
            account["currency"],
            account["currency_exponent"],
            latest_value is not None and latest_value.current is not None,
            latest_value.observed_at if latest_value else None,
            latest_value is not None and latest_value.origin is not None,
            connection_state=connection_state,
            balance_kind="cash"
            if account["account_type"] in {"checking", "savings"}
            else "debt"
            if account["account_type"] in {"credit_card", "loan"}
            else "other",
            available_cash_present=latest_value is not None
            and latest_value.available is not None
            and account["account_type"] in {"checking", "savings"},
        )
        grouped.setdefault((account["currency"], account["currency_exponent"]), []).append(
            MetricAccount(evidence, latest_value.origin if latest_value else None)
        )
        revisions.append(
            [
                dict(account),
                [dict(row) for row in by_id.values()],
                history_truncated,
                [dict(row) for row in choice],
                [dict(row) for row in route],
                [dict(row) for row in source_control],
            ]
        )
    readiness = tuple(
        assess_metric(
            MetricWindow(tuple(group), accounts_truncated=truncated),
            MetricRequest(
                metric,
                "account_activity",
                selection.query.start,
                selection.query.end_exclusive,
                evaluated_at,
            ),
            profile,
        )
        for _, group in sorted(grouped.items())
        for metric in (
            "observed_cash_current",
            "observed_cash_available",
            "observed_liabilities",
            "observed_net_position",
        )
    )
    report = aggregate(tuple(values), request, readiness)
    require_reader(context, selection.tenant)
    result = OwnerBalances(
        report,
        selection.scope_key,
        selection.authority_revision,
        digest(
            "owner-balances-v1",
            selection.scope_key,
            selection.authority_revision,
            revisions,
            profile.revision if profile else None,
            asdict(report),
        ),
        evaluated_at,
        truncated,
        metric_windows=tuple(
            MetricWindow(tuple(group), accounts_truncated=truncated)
            for _, group in sorted(grouped.items())
        ),
    )

    if history_start is not None and history_end_exclusive is not None:
        items = await _reconcile(context, selection, result, profile, calendar)
        return replace(
            result,
            reconciliation=items,
            revision=digest(
                result.revision,
                calendar.version if calendar else None,
                str(calendar.zone) if calendar else None,
                [asdict(item) for item in items],
            ),
        )
    return result


async def _reconcile(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    result: OwnerBalances,
    profile: MetricProfile | None,
    calendar: ReportingCalendar | None,
) -> tuple[SnapshotReconciliation, ...]:
    request = result.report.request
    start, end = request.history_start, request.history_end_exclusive
    if start is None or end is None:
        return ()
    reason = None
    if calendar is None:
        reason = "reporting_calendar_unconfigured"
    elif set(calendar.workspace_ids) != set(selection.query.workspace_ids):
        reason = "reporting_calendar_scope_mismatch"
    else:
        expected_start = datetime.combine(selection.query.start, time.min, tzinfo=calendar.zone)
        expected_end = datetime.combine(
            selection.query.end_exclusive, time.min, tzinfo=calendar.zone
        )
        if (
            start is None
            or end is None
            or start.astimezone(timezone.utc) != expected_start.astimezone(timezone.utc)
            or end.astimezone(timezone.utc) != expected_end.astimezone(timezone.utc)
        ):
            reason = "snapshot_cash_period_mismatch"
    cash = None
    if reason is None:
        from fincopilot_api.income_cashflow import owner as cashflow

        cash = (await cashflow(context, selection, result.evaluated_at, profile=profile)).cash
    answers = []
    for account in result.report.accounts:
        if account.account_type not in {"checking", "savings"}:
            continue
        missing = reason
        opening, closing = account.opening, account.closing
        movement = None
        if missing is None:
            if (
                opening is None
                or closing is None
                or account.observed_delta is None
                or opening.observed_at is None
                or closing.observed_at is None
                or opening.observed_at.astimezone(timezone.utc) != start.astimezone(timezone.utc)
                or closing.observed_at.astimezone(timezone.utc) != end.astimezone(timezone.utc)
            ):
                missing = "exact_comparable_snapshot_anchors_required"
            elif cash is not None:
                group = next(
                    (
                        g
                        for g in cash.groups
                        if (g.currency, g.currency_exponent)
                        == (account.currency, account.currency_exponent)
                    ),
                    None,
                )
                if group is None or group.net.complete is None or result.accounts_truncated:
                    missing = "complete_matching_cash_history_required"
                else:
                    bucket = next(
                        (b for b in group.accounts if b.account_id == account.account_id), None
                    )
                    movement = (
                        bucket.net
                        if bucket
                        else Money(0, account.currency, account.currency_exponent)
                    )
        mismatch = missing is None and account.observed_delta != movement
        answers.append(
            SnapshotReconciliation(
                account.account_id,
                "not_comparable" if missing else "mismatch" if mismatch else "matched",
                account.observed_delta,
                movement,
                (missing,)
                if missing
                else ("snapshot_delta_differs_observed_cash_movement", "cause_unresolved")
                if mismatch
                else (),
                opening.id if opening else None,
                closing.id if closing else None,
            )
        )
    return tuple(answers)
