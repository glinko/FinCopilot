"""Server-composed metric readiness over freshly authorized P1/P2 inputs."""

from dataclasses import asdict, dataclass, replace
from datetime import datetime, timedelta

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_catalog import metric_definition
from fincopilot_financial_domain.metric_readiness import (
    MetricProfile,
    MetricReadiness,
    MetricRequest,
    MetricWindow,
    assess_metric,
)
from fincopilot_financial_domain.quality import Request, Status, aware

from fincopilot_api import data_quality
from fincopilot_api.analytics_scope import (
    OwnerSelection,
    RecipientSelection,
    current_owner,
    digest,
    recipient_summary,
)
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import resolve_scope


@dataclass(frozen=True, slots=True)
class OwnerReadiness:
    metric_id: str
    status: Status
    groups: tuple[MetricReadiness, ...]
    scope_key: str
    authority_revision: str
    revision: str
    evaluated_at: datetime
    value: None = None
    rule_version: str = "metric-readiness-v1"


async def evaluate_owner(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    metric_id: str,
    evaluated_at: datetime,
    *,
    profile: MetricProfile | None = None,
) -> OwnerReadiness:
    """Internal server injection only; no route, policy selector or cache is added."""
    # An absent profile never skips live authority or turns a saved selection
    # into a reusable financial grant. Re-read before touching any source input.
    selection = await current_owner(context, selection)
    if metric_id == "granted_business_expenses":
        raise FinancialValidation("Recipient metric requires its current recipient selection")
    query = selection.query
    request = MetricRequest(metric_id, query.basis, query.start, query.end_exclusive, evaluated_at)
    scope = await resolve_scope(context, "unified", list(query.workspace_ids))
    inputs = await data_quality._collect(
        context,
        scope,
        Request(
            query.start, query.end_exclusive - timedelta(days=1), evaluated_at, "account_overview"
        ),
        trusted_history=True,
        selected_accounts=selection.account_ids,
        currency=query.currency,
        include_pending=query.include_pending and metric_id == "pending_activity",
    )
    windows = inputs.groups or (
        MetricWindow(
            (),
            accounts_truncated=inputs.accounts_truncated,
            records_truncated=inputs.records_truncated,
        ),
    )
    groups = tuple(assess_metric(window, request, profile) for window in windows)
    if metric_id == "pending_activity" and not query.include_pending:
        groups = tuple(
            replace(
                group,
                status="not_ready",
                comparison_eligible=False,
                missing_requirements=tuple(
                    sorted(set(group.missing_requirements) | {"pending_not_selected"})
                ),
            )
            for group in groups
        )
    status: Status = (
        "not_ready"
        if any(group.status == "not_ready" for group in groups)
        else "unknown"
        if any(group.status == "unknown" for group in groups)
        else "ready_with_warnings"
        if len(groups) > 1 or any(group.status == "ready_with_warnings" for group in groups)
        else "ready"
    )
    context.require_scope(selection.tenant)
    revision = digest(
        "metric-readiness-v1",
        selection.scope_key,
        selection.authority_revision,
        asdict(request),
        inputs.revision,
        profile.revision if profile else None,
        [asdict(group) for group in groups],
    )
    return OwnerReadiness(
        metric_id,
        status,
        groups,
        selection.scope_key,
        selection.authority_revision,
        revision,
        evaluated_at,
    )


@dataclass(frozen=True, slots=True)
class RecipientReadiness(OwnerReadiness):
    """Same readiness-only shape; never source account or granted item payloads."""


async def evaluate_recipient(
    context: VerifiedTenantTransaction,
    selection: RecipientSelection,
    evaluated_at: datetime,
    *,
    profile: MetricProfile | None = None,
) -> RecipientReadiness:
    """Use the existing actual-recipient producer, not Owner collection or flags."""
    summary = await recipient_summary(context, selection)
    aware(evaluated_at)
    if profile is not None and not isinstance(profile, MetricProfile):
        raise FinancialValidation("Invalid metric profile")
    definition = metric_definition("granted_business_expenses", basis="recipient_contribution")
    missing: set[str] = set()
    if profile is None or profile.rule(definition.metric_id) is None:
        missing.add("metric_policy_unconfigured")
    if summary.data["status"] == "withheld":
        missing.add(summary.data["reason"])
    units = sorted(
        {(item["currency"], item["currency_exponent"]) for item in summary.data["items"]}
    )
    if not units:
        missing.add("recipient_scope_empty")
    status: Status = "unknown" if missing else "ready_with_warnings"
    groups = tuple(
        MetricReadiness(
            definition.metric_id,
            definition.definition_version,
            "recipient_contribution",
            currency,
            exponent,
            status,
            tuple(sorted(missing)),
            ("selected_grants_only",),
            None,
            bool(summary.data["items"]),
            False,
            profile.profile_id if profile else None,
            profile.version if profile else None,
            profile.revision if profile else None,
        )
        for currency, exponent in (units or [(None, None)])
    )
    context.require_scope(selection.tenant)
    revision = digest(
        "recipient-readiness-v1",
        definition.versioned_id,
        summary.scope_key,
        summary.data["revision"],
        summary.cache_key,
        evaluated_at,
        profile.revision if profile else None,
        [asdict(group) for group in groups],
    )
    return RecipientReadiness(
        definition.metric_id,
        status,
        groups,
        summary.scope_key,
        summary.data["revision"],
        revision,
        evaluated_at,
    )
