"""Trusted policy binding and canonical derivation for an explicit service job.

An enrolled Owner is the data authorizer. The service principal remains the
executor; no human transaction or human completion receipt is constructed here.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime
from hmac import compare_digest
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialConflict, FinancialValidation
from fincopilot_financial_domain.insight_rules import RulePolicy
from fincopilot_financial_domain.metric_readiness import MetricProfile
from fincopilot_financial_domain.period_trends import PeriodPair

from fincopilot_api import analytics_job_authority as authority
from fincopilot_api import insight_rules
from fincopilot_api.analytics_rebuild import TrustedRebuildPolicy
from fincopilot_api.analytics_scope import AnalyticsQuery, current_owner, digest, select_owner
from fincopilot_api.balance_analytics import ReportingCalendar


@dataclass(frozen=True, slots=True)
class AnalyticsJobPolicy:
    """Server registry definition, never deserialized from a broker hint.

    No numerical freshness threshold or reporting timezone is introduced. The
    existing canonical producers receive these explicit, versioned policies.
    An attempt's evaluation clock comes exclusively from its persisted DB job.
    """

    profile: MetricProfile | None = None
    rules: RulePolicy | None = None
    periods: PeriodPair | None = None
    plan_id: UUID | None = None
    calendar: ReportingCalendar | None = None
    reporting_date: date | None = None

    def __post_init__(self) -> None:
        if (
            (self.profile is not None and not isinstance(self.profile, MetricProfile))
            or (self.rules is not None and not isinstance(self.rules, RulePolicy))
            or (self.periods is not None and not isinstance(self.periods, PeriodPair))
            or (self.plan_id is not None and type(self.plan_id) is not UUID)
            or (self.calendar is not None and not isinstance(self.calendar, ReportingCalendar))
            or (self.reporting_date is not None and type(self.reporting_date) is not date)
            or (self.plan_id is not None and self.reporting_date is None)
        ):
            raise FinancialValidation("Explicit analytics job policy required")

    @property
    def key(self) -> str:
        calendar = (
            {
                "version": self.calendar.version,
                "zone": str(self.calendar.zone),
                "workspaces": sorted(self.calendar.workspace_ids),
            }
            if self.calendar is not None
            else None
        )
        return digest(
            "analytics-job-policy-v1",
            self.profile.revision if self.profile is not None else None,
            self.rules.revision if self.rules is not None else None,
            asdict(self.periods) if self.periods is not None else None,
            self.plan_id,
            calendar,
            self.reporting_date,
        )

    def enrollment_periods(self, query: AnalyticsQuery) -> tuple[tuple[date, date], ...]:
        """All reporting windows must also be explicitly enrolled by the Owner."""
        periods = {(query.start, query.end_exclusive)}
        if self.periods is not None:
            if (self.periods.current.start, self.periods.current.end_exclusive) != (
                query.start,
                query.end_exclusive,
            ):
                raise FinancialValidation("Job comparison differs from selected period")
            periods.add((self.periods.previous.start, self.periods.previous.end_exclusive))
            # The canonical comparison proof also covers the explicit span of
            # both periods. Enrollment must name it, rather than treating all
            # supporting history as an arbitrary reporting authorization.
            periods.add((self.periods.previous.start, self.periods.current.end_exclusive))
        return tuple(sorted(periods))

    def enrollment_bounds(
        self, query: AnalyticsQuery, *, supporting_plan_ids: tuple[UUID, ...] = ()
    ) -> dict[str, object]:
        """Return explicit coordinates for the actual Owner enrollment command.

        Support plans are not discovered or silently added here. The trusted
        adapter must present the whole selected scope for Owner authorization.
        """
        if type(supporting_plan_ids) is not tuple or any(
            type(value) is not UUID for value in supporting_plan_ids
        ):
            raise FinancialValidation("Explicit supporting plans required")
        plan_ids = set(supporting_plan_ids)
        if self.plan_id is not None:
            plan_ids.add(self.plan_id)
        if len(plan_ids) > 25:
            raise FinancialValidation("Select bounded supporting plans")
        return {
            "periods": [
                {"start": first.isoformat(), "end_exclusive": last.isoformat()}
                for first, last in self.enrollment_periods(query)
            ],
            "plan_ids": [str(value) for value in sorted(plan_ids)],
            "evaluated_plan_id": str(self.plan_id) if self.plan_id is not None else None,
            "bases": ["account_activity", "cash_movement"],
        }

    def bind(self, evaluated_at: datetime, reporting_date: date | None) -> TrustedRebuildPolicy:
        if reporting_date != self.reporting_date:
            raise FinancialValidation("Stored analytics reporting policy changed")
        return TrustedRebuildPolicy(
            evaluated_at=evaluated_at,
            profile=self.profile,
            reporting_date=reporting_date,
            rules=self.rules,
            periods=self.periods,
            plan_id=self.plan_id,
            calendar=self.calendar,
        )


async def run_job(
    context: authority.VerifiedAnalyticsJobTransaction, policy: AnalyticsJobPolicy
) -> authority.JobReceipt:
    """Commit current canonical effects and a job receipt as one bounded effect."""
    if not isinstance(context, authority.VerifiedAnalyticsJobTransaction) or not isinstance(
        policy, AnalyticsJobPolicy
    ):
        raise FinancialValidation("Verified analytics job and trusted policy required")
    context.require_analytics_scope(context.scope)
    bounds = context.scope_bounds
    if not compare_digest(policy.key, bounds.policy_key):
        raise FinancialValidation("Analytics policy is not enrolled")
    query = bounds.query
    if query.basis != "account_activity" or query.account_ids is None:
        raise FinancialValidation("Explicit enrolled account activity required")
    bound_policy = policy.bind(bounds.evaluated_at, bounds.reporting_date)
    policy.enrollment_periods(query)
    if policy.calendar is not None and not set(policy.calendar.workspace_ids) <= set(
        query.workspace_ids
    ):
        raise FinancialValidation("Reporting calendar exceeds job scope")
    async with context.session.begin_nested():
        selected = await select_owner(context, query)
        if (
            not 1 <= len(selected.account_ids) <= 25
            or set(selected.account_ids) != set(query.account_ids)
            or not compare_digest(selected.authority_revision, bounds.authority_revision)
        ):
            raise FinancialConflict("Analytics job authority changed")
        # This is the same producer as the human rebuild. It already refreshes
        # recurrence, so there is no second financial calculation or delta loop.
        insights = await insight_rules.refresh(
            context,
            selected,
            bound_policy.evaluated_at,
            profile=bound_policy.profile,
            reporting_date=bound_policy.reporting_date,
            policy=bound_policy.rules,
            periods=bound_policy.periods,
            plan_id=bound_policy.plan_id,
            liquidity_calendar=bound_policy.calendar,
        )
        if (
            insights.scope_key != selected.scope_key
            or insights.authority_revision != selected.authority_revision
            or insights.evaluated_at != bound_policy.evaluated_at
        ):
            raise FinancialConflict("Analytics job evidence changed")
        await current_owner(context, selected)
        revision = digest(
            "analytics-job-result-v1",
            context.job_id,
            policy.key,
            bounds.expected_generation,
            insights.revision,
        )
        receipt = await authority.complete(context, revision)
        if (
            receipt.principal_id != context.executor_principal_id
            or receipt.grant_id != context.grant_id
            or receipt.job_id != context.job_id
            or receipt.claim_id != context.claim_id
            or not compare_digest(receipt.generation, bounds.expected_generation)
            or not compare_digest(receipt.revision, revision)
        ):
            raise FinancialValidation("Invalid analytics job completion")
        return receipt
