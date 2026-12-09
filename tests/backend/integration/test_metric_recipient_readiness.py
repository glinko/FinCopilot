"""Readiness consumes actual selected-grant proof, never private Owner inputs."""

from dataclasses import asdict
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_readiness, analytics_scope, attribution
from fincopilot_financial_domain.errors import FinancialAccessDenied
from fincopilot_financial_domain.metric_readiness import MetricProfile, MetricRule
from sqlalchemy import text
from test_analytics_scope import PROJECTION_FIELDS, recipient_query
from test_analytics_scope import granted_parts as granted_parts
from test_attribution import reviewed as reviewed
from test_finance import ledger as ledger

pytestmark = pytest.mark.integration
NOW = datetime(2026, 11, 25, 12, tzinfo=timezone.utc)
PROFILE = MetricProfile(
    "independent-recipient-synthetic", "test-v1", (MetricRule("granted_business_expenses"),)
)


async def select(ledger, *identities):
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        return await analytics_scope.select_recipient(context, recipient_query(ledger, *identities))


async def evaluate(ledger, selected, *, profile=PROFILE):
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        return await analytics_readiness.evaluate_recipient(context, selected, NOW, profile=profile)


async def test_recipient_readiness_uses_real_deduplicated_selected_contributions_without_owner_fields(
    ledger, granted_parts
):
    first, second, duplicate, *_ = granted_parts
    selected = await select(ledger, first, second, duplicate)
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        actual = await analytics_scope.recipient_summary(context, selected)
        assert actual.data["status"] == "ready"
        assert len(actual.data["items"]) == 2
        assert all(set(item) == PROJECTION_FIELDS for item in actual.data["items"])
        assert actual.data["totals"][0]["amount_minor"] == "15000"
        assert actual.data["totals"][0]["count"] == 2
    result = await evaluate(ledger, selected)
    assert result.metric_id == "granted_business_expenses"
    assert result.status == "ready_with_warnings" and result.value is None
    assert result.scope_key == selected.scope_key
    assert len(result.groups) == 1
    group = result.groups[0]
    assert group.currency == "USD" and group.exponent == 2
    assert group.status == "ready_with_warnings" and group.value is None
    assert group.basis == "recipient_contribution" and group.comparison_eligible is False
    assert "selected_grants_only" in group.warnings
    assert "recipient_evidence_unavailable" not in group.missing_requirements
    forbidden = {
        "items",
        "totals",
        "account_id",
        "transaction_id",
        "projection_ids",
        "amount_minor",
        "source_workspace_id",
        "workspace_id",
        "merchant",
        "purpose",
        "current_minor",
    }
    assert not (set(asdict(result)) & forbidden)
    assert not (set(asdict(group)) & forbidden)
    assert (await evaluate(ledger, selected)).revision == result.revision
    changed = await evaluate(
        ledger, selected, profile=MetricProfile(PROFILE.profile_id, "test-v2", PROFILE.rules)
    )
    assert changed.revision != result.revision and changed.groups[0].profile_version == "test-v2"


async def test_recipient_missing_profile_is_unknown_without_fabricating_unavailable_grant_evidence(
    ledger, granted_parts
):
    first, second, *_ = granted_parts
    selected = await select(ledger, first, second)
    result = await evaluate(ledger, selected, profile=None)
    assert result.status == "unknown" and result.value is None
    assert "metric_policy_unconfigured" in result.groups[0].missing_requirements
    assert result.groups[0].profile_id is None
    assert result.groups[0].comparison_eligible is False


async def test_recipient_saved_readiness_selection_denied_after_real_grant_revoke_even_without_profile(
    ledger, granted_parts
):
    first, second, *_ = granted_parts
    selected = await select(ledger, first, second)
    assert (await evaluate(ledger, selected)).status == "ready_with_warnings"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await attribution.revoke(context, first)
    for configured in (PROFILE, None):
        with pytest.raises(FinancialAccessDenied):
            await evaluate(ledger, selected, profile=configured)


async def test_recipient_readiness_withholds_unproven_overlap_from_existing_projection_producer(
    ledger, granted_parts, migration_engine
):
    first, second, *_ = granted_parts
    fault = uuid4()
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        assert (
            await context.session.scalar(
                text(
                    "SELECT has_table_privilege(current_user,'app.business_projections','INSERT,UPDATE')"
                )
            )
            is False
        )
    # Reuse the accepted synthetic DERIVED-cache fault. Bank/source facts and
    # private canonical linkage are neither manufactured nor changed.
    with migration_engine.begin() as db:
        db.execute(
            text("""INSERT INTO app.business_projections(
           id,tenant_id,workspace_id,transaction_id,source_revision,input_token,business_id,recipient_id,
           membership_id,membership_version,grantor_id,grantor_version,recipient_version,tenant_version,
           consent_id,consent_revision,projection,request_id)
          SELECT :fault,tenant_id,workspace_id,transaction_id,source_revision,input_token,business_id,recipient_id,
           membership_id,membership_version,grantor_id,grantor_version,recipient_version,tenant_version,
           consent_id,consent_revision,jsonb_set(projection,'{amount_minor}',to_jsonb(CAST(:amount AS text))),:request
          FROM app.business_projections WHERE tenant_id=:tenant AND id=:original"""),
            {
                "fault": fault,
                "request": uuid4(),
                "amount": "-12001",
                "tenant": ledger[3].tenant_id,
                "original": first,
            },
        )
    selected = await select(ledger, first, second, fault)
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        actual = await analytics_scope.recipient_summary(context, selected)
        assert actual.data["status"] == "withheld" and actual.data["reason"] == "unproven_overlap"
        assert actual.data["totals"] == []
    result = await evaluate(ledger, selected)
    assert result.status == "unknown" and result.value is None
    assert len(result.groups) == 1 and result.groups[0].currency == "USD"
    assert all(
        group.value is None and group.comparison_eligible is False for group in result.groups
    )
    assert all("unproven_overlap" in group.missing_requirements for group in result.groups)
