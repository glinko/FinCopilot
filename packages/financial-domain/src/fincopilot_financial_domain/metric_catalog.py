"""Versioned metric definitions, not calculators or grants of financial access."""

from dataclasses import dataclass
from datetime import date
from types import MappingProxyType

from fincopilot_financial_domain.errors import FinancialValidation

BASES = frozenset(
    {"account_activity", "economic_purpose", "cash_movement", "recipient_contribution"}
)
PERIOD = "canonical_date_only_half_open_workspace_period"
SNAPSHOT = "source_observed_at_per_account_not_transaction_period"
OCCURRENCE = "dated_occurrence_within_explicit_horizon"
CURRENCY_POLICY = "exact_minor_string_per_currency_exponent_no_implicit_fx"
AUTHORITY = frozenset(
    {"current_identity_scope_and_consent", "authority_revision", "canonical_identity"}
)
SOURCE = AUTHORITY | {"source_revision", "selected_source_generation", "coverage_policy_version"}
DECISIONS = SOURCE | {"effective_classification_revision", "economic_relationship_revision"}
BALANCES = SOURCE | {
    "balance_observation_revision",
    "balance_semantics_revision",
    "freshness_policy_version",
}
PLANNING = BALANCES | {
    "planning_context_revision",
    "commitment_settlement_revision",
    "reserve_revision",
    "essential_spending_confirmation",
}


@dataclass(frozen=True, slots=True)
class MetricDefinition:
    metric_id: str
    bases: frozenset[str]
    input_kind: str
    source_statuses: frozenset[str]
    amount_policy: str
    date_policy: str
    scope_policy: str
    inclusions: tuple[str, ...]
    exclusions: tuple[str, ...]
    evidence_requirements: frozenset[str]
    result_shape: str
    consumer_task: str
    definition_version: str = "1"
    currency_policy: str = CURRENCY_POLICY

    @property
    def versioned_id(self) -> str:
        return self.metric_id + "_v" + self.definition_version


def _definition(
    identity: str,
    *,
    bases: frozenset[str],
    kind: str,
    statuses: frozenset[str],
    amount: str,
    dates: str,
    scope: str,
    include: tuple[str, ...],
    exclude: tuple[str, ...],
    evidence: frozenset[str],
    shape: str = "money_minor_string_or_null",
    task: str,
) -> MetricDefinition:
    return MetricDefinition(
        identity,
        bases,
        kind,
        statuses,
        amount,
        dates,
        scope,
        include,
        exclude,
        evidence,
        shape,
        task,
    )


ECONOMIC = frozenset({"account_activity", "economic_purpose"})
POSTED = frozenset({"posted"})
HISTORY_EXCLUSIONS = ("active_pending", "removed_or_superseded", "unresolved_canonical_overlap")
ECONOMIC_EXCLUSIONS = HISTORY_EXCLUSIONS + (
    "internal_transfer",
    "card_debt_settlement",
    "loan_principal",
    "unresolved_economic_type",
)
HISTORY_SCOPE = "currently_authorized_unique_sources_or_confirmed_purpose_parts_never_add_bases"

_DEFINITIONS = (
    _definition(
        "observed_cash_current",
        bases=frozenset({"account_activity"}),
        kind="balance_snapshot",
        statuses=frozenset(),
        amount="signed_observed_current_cash",
        dates=SNAPSHOT,
        scope="unique_cash_assets_grouped_by_owner",
        include=("latest_valid_current_cash_observation",),
        exclude=("credit_capacity", "debt_accounts", "missing_or_stale_as_zero"),
        evidence=BALANCES,
        task="P2-08",
    ),
    _definition(
        "observed_cash_available",
        bases=frozenset({"account_activity"}),
        kind="balance_snapshot",
        statuses=frozenset(),
        amount="signed_reported_available_cash",
        dates=SNAPSHOT,
        scope="unique_cash_assets_grouped_by_owner",
        include=("known_reliable_available_cash",),
        exclude=("current_balance_substitution", "credit_capacity", "unknown_balance_semantics"),
        evidence=BALANCES,
        task="P2-08",
    ),
    _definition(
        "observed_liabilities",
        bases=frozenset({"account_activity"}),
        kind="balance_snapshot",
        statuses=frozenset(),
        amount="positive_obligation_under_verified_debt_semantics",
        dates=SNAPSHOT,
        scope="unique_authorized_debt_accounts_grouped_by_owner",
        include=("known_outstanding_debt",),
        exclude=("credit_limit_as_debt", "unknown_sign_inference", "missing_as_zero"),
        evidence=BALANCES,
        task="P2-08",
    ),
    _definition(
        "observed_net_position",
        bases=frozenset({"account_activity"}),
        kind="balance_snapshot",
        statuses=frozenset(),
        amount="known_assets_minus_known_liabilities_signed",
        dates=SNAPSHOT,
        scope="authorized_observed_assets_and_debt_with_coverage",
        include=("eligible_known_asset_and_liability_observations",),
        exclude=("full_net_worth_claim", "unobserved_assets_or_debt_as_zero"),
        evidence=BALANCES,
        task="P2-08",
    ),
    _definition(
        "economic_income",
        bases=ECONOMIC,
        kind="canonical_transaction_or_purpose_part",
        statuses=POSTED,
        amount="positive_recognized_income",
        dates=PERIOD,
        scope=HISTORY_SCOPE,
        include=("recognized_earned_or_operating_income", "other_income_separately_labeled"),
        exclude=ECONOMIC_EXCLUSIONS
        + ("purchase_refunds", "loan_proceeds", "owner_related_without_supported_income_treatment"),
        evidence=DECISIONS,
        task="P2-08",
    ),
    _definition(
        "gross_spending",
        bases=ECONOMIC,
        kind="canonical_transaction_or_purpose_part",
        statuses=POSTED,
        amount="positive_expense_magnitude_before_refunds",
        dates=PERIOD,
        scope=HISTORY_SCOPE,
        include=("recognized_expense", "card_purchase_once"),
        exclude=ECONOMIC_EXCLUSIONS + ("refunds",),
        evidence=DECISIONS,
        task="P2-07",
    ),
    _definition(
        "spending_refunds",
        bases=ECONOMIC,
        kind="canonical_transaction_or_purpose_part",
        statuses=POSTED,
        amount="positive_recognized_purchase_refund_magnitude",
        dates=PERIOD,
        scope=HISTORY_SCOPE,
        include=("supported_purchase_refund_on_actual_refund_date",),
        exclude=ECONOMIC_EXCLUSIONS + ("unconfirmed_refund_candidate", "earned_income"),
        evidence=DECISIONS,
        task="P2-07",
    ),
    _definition(
        "net_spending",
        bases=ECONOMIC,
        kind="derived_economic_metric",
        statuses=POSTED,
        amount="gross_spending_minus_spending_refunds_can_be_negative",
        dates=PERIOD,
        scope=HISTORY_SCOPE,
        include=("same_scope_period_currency_version_gross_and_refunds",),
        exclude=ECONOMIC_EXCLUSIONS,
        evidence=DECISIONS,
        task="P2-07",
    ),
    _definition(
        "economic_surplus",
        bases=ECONOMIC,
        kind="derived_economic_metric",
        statuses=POSTED,
        amount="economic_income_minus_net_spending_signed",
        dates=PERIOD,
        scope=HISTORY_SCOPE,
        include=("same_scope_period_currency_version_income_and_spending",),
        exclude=ECONOMIC_EXCLUSIONS + ("accounting_profit_claim", "cash_retained_claim"),
        evidence=DECISIONS,
        task="P2-08",
    ),
    _definition(
        "cash_inflows",
        bases=frozenset({"cash_movement"}),
        kind="canonical_cash_asset_transaction",
        statuses=POSTED,
        amount="positive_observed_cash_increase",
        dates=PERIOD,
        scope="authorized_cash_asset_accounts_selected_once",
        include=("positive_cash_asset_movement", "financing_and_transfers_by_cash_basis"),
        exclude=HISTORY_EXCLUSIONS + ("credit_card_purchase_or_receipt_as_cash",),
        evidence=SOURCE,
        task="P2-08",
    ),
    _definition(
        "cash_outflows",
        bases=frozenset({"cash_movement"}),
        kind="canonical_cash_asset_transaction",
        statuses=POSTED,
        amount="positive_observed_cash_decrease_magnitude",
        dates=PERIOD,
        scope="authorized_cash_asset_accounts_selected_once",
        include=("negative_cash_asset_movement", "card_payment_from_cash_account"),
        exclude=HISTORY_EXCLUSIONS + ("card_purchase_as_cash_payment",),
        evidence=SOURCE,
        task="P2-08",
    ),
    _definition(
        "net_cash_movement",
        bases=frozenset({"cash_movement"}),
        kind="derived_cash_metric",
        statuses=POSTED,
        amount="cash_inflows_minus_cash_outflows_signed",
        dates=PERIOD,
        scope="authorized_cash_asset_accounts_selected_once",
        include=("same_scope_period_currency_version_cash_in_and_out",),
        exclude=HISTORY_EXCLUSIONS + ("profit_or_distributable_cash_claim",),
        evidence=SOURCE,
        task="P2-08",
    ),
    _definition(
        "financing_inflows",
        bases=frozenset({"cash_movement"}),
        kind="recognized_cash_financing_transaction",
        statuses=POSTED,
        amount="positive_financing_cash_increase",
        dates=PERIOD,
        scope="authorized_cash_asset_accounts_selected_once",
        include=("supported_loan_proceeds_or_financing_inflow",),
        exclude=HISTORY_EXCLUSIONS
        + ("ordinary_income_label", "unsupported_principal_interest_split"),
        evidence=DECISIONS,
        task="P2-08",
    ),
    _definition(
        "financing_outflows",
        bases=frozenset({"cash_movement"}),
        kind="recognized_cash_financing_transaction",
        statuses=POSTED,
        amount="positive_financing_cash_decrease_magnitude",
        dates=PERIOD,
        scope="authorized_cash_asset_accounts_selected_once",
        include=("supported_financing_principal_cash_outflow",),
        exclude=HISTORY_EXCLUSIONS
        + ("operating_expense_label", "unsupported_principal_interest_split"),
        evidence=DECISIONS,
        task="P2-08",
    ),
    _definition(
        "cross_context_transfers",
        bases=frozenset({"cash_movement"}),
        kind="verified_economic_relationship",
        statuses=POSTED,
        amount="signed_or_direction_separated_visible_context_flows",
        dates=PERIOD,
        scope="authorized_context_legs_no_inferred_hidden_leg",
        include=("confirmed_or_explicit_source_verified_cross_context_transfer",),
        exclude=HISTORY_EXCLUSIONS
        + ("income_or_expense_reclassification", "heuristic_match_as_confirmation"),
        evidence=DECISIONS,
        shape="direction_separated_money_and_count",
        task="P2-08",
    ),
    _definition(
        "unresolved_activity",
        bases=ECONOMIC | {"cash_movement"},
        kind="unresolved_canonical_activity",
        statuses=POSTED,
        amount="signed_items_and_separate_inflow_outflow_magnitudes",
        dates=PERIOD,
        scope=HISTORY_SCOPE,
        include=("unknown_economic_type", "unconfirmed_relationship", "unresolved_purpose_part"),
        exclude=HISTORY_EXCLUSIONS + ("forced_income_or_expense", "netting_away_ambiguity"),
        evidence=SOURCE,
        shape="direction_separated_money_and_count",
        task="P2-07",
    ),
    _definition(
        "pending_activity",
        bases=ECONOMIC | {"cash_movement"},
        kind="active_canonical_pending",
        statuses=frozenset({"pending"}),
        amount="signed_items_and_separate_inflow_outflow_magnitudes",
        dates=PERIOD,
        scope=HISTORY_SCOPE,
        include=("active_pending_source_revision",),
        exclude=(
            "posted_replacement",
            "removed_or_superseded",
            "pending_as_posted_income_or_spending",
        ),
        evidence=SOURCE,
        shape="direction_separated_money_and_count",
        task="P2-08",
    ),
    _definition(
        "recurring_commitments",
        bases=frozenset({"cash_movement"}),
        kind="dated_recurring_occurrence",
        statuses=frozenset(),
        amount="signed_occurrences_confirmed_and_inferred_separate",
        dates=OCCURRENCE,
        scope="authorized_planning_context",
        include=(
            "current_confirmed_occurrences",
            "observed_inferred_occurrences_separately_labeled",
        ),
        exclude=("double_counted_settlement", "prediction_as_confirmed_fact"),
        evidence=SOURCE | {"recurrence_revision", "occurrence_revision", "settlement_revision"},
        shape="confirmed_and_inferred_occurrences",
        task="P2-11",
    ),
    _definition(
        "safe_to_spend_estimate",
        bases=frozenset({"cash_movement"}),
        kind="strict_available_cash_primary_plan",
        statuses=frozenset(),
        amount="max_zero_minimum_time_ordered_cash_minus_reserve",
        dates=OCCURRENCE,
        scope="one_eligible_personal_or_household_planning_context",
        include=(
            "reliable_available_cash_only",
            "known_confirmed_required_outflows",
            "explicit_nonoverlapping_reserve",
            "explicit_horizon_at_most_30_days",
        ),
        exclude=(
            "all_future_inflows_including_confirmed_income",
            "current_only_fallback",
            "business_cash",
            "credit_capacity",
            "double_reflected_pending_or_settlement",
            "unknown_critical_inputs_as_zero",
        ),
        evidence=PLANNING,
        shape="estimate_or_null_with_shortfall_readiness_and_assumptions",
        task="P2-12",
    ),
    _definition(
        "business_unallocated_cash",
        bases=frozenset({"cash_movement"}),
        kind="strict_available_cash_primary_plan",
        statuses=frozenset(),
        amount="max_zero_minimum_time_ordered_cash_minus_reserve",
        dates=OCCURRENCE,
        scope="one_eligible_business_operating_context",
        include=(
            "reliable_available_operating_cash_only",
            "known_confirmed_required_outflows",
            "explicit_nonoverlapping_reserve",
            "explicit_horizon_at_most_30_days",
        ),
        exclude=(
            "all_future_inflows_including_confirmed_income",
            "current_only_fallback",
            "personal_cash",
            "credit_capacity",
            "distributable_cash_or_profit_claim",
            "double_reflected_pending_or_settlement",
            "unknown_critical_inputs_as_zero",
        ),
        evidence=PLANNING,
        shape="estimate_or_null_with_shortfall_readiness_and_assumptions",
        task="P2-12",
    ),
    _definition(
        "granted_business_expenses",
        bases=frozenset({"recipient_contribution"}),
        kind="current_verified_eight_field_expense_projection",
        statuses=POSTED,
        amount="positive_magnitude_of_negative_signed_granted_contributions",
        dates=PERIOD,
        scope="actual_current_recipient_business_and_currency_only",
        include=(
            "posted_negative_expense_allocation_under_current_0025_grant",
            "same_verified_canonical_contribution_counted_once",
        ),
        exclude=(
            "revoked_or_stale_grant",
            "conflicting_same_key_contribution",
            "positive_source_grant",
            "hidden_personal_remainder",
            "source_account_category_balance_or_notes",
            "income_profit_or_complete_business_finances_claim",
        ),
        evidence=AUTHORITY
        | {
            "recipient_binding_revision",
            "grant_revision",
            "private_canonical_contribution_identity",
            "source_revision",
            "allocation_revision",
        },
        task="P2-07",
    ),
)

METRICS = MappingProxyType({definition.metric_id: definition for definition in _DEFINITIONS})


def metric_definition(metric_id: str, *, basis: str | None = None) -> MetricDefinition:
    """Resolve a known definition; this lookup cannot authorize its inputs."""
    if type(metric_id) is not str or metric_id not in METRICS:
        raise FinancialValidation("Unknown financial metric")
    result = METRICS[metric_id]
    if basis is not None and (type(basis) is not str or basis not in result.bases):
        raise FinancialValidation("Metric basis is not supported")
    return result


def reporting_date_in_period(value: date, start: date, end_exclusive: date) -> bool:
    """Canonical source dates are dates, never midnight-UTC instants."""
    if (
        any(type(item) is not date for item in (value, start, end_exclusive))
        or start >= end_exclusive
    ):
        raise FinancialValidation("A valid half-open date-only period is required")
    return start <= value < end_exclusive
