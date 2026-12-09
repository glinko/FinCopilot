"""Actual P207 recipient spending reuses current restricted P202 contributions."""

import re
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_scope, attribution, finance, spending_analytics
from fincopilot_api.settings import load_settings
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied
from sqlalchemy import text
from test_analytics_scope import granted_parts as granted_parts
from test_analytics_scope import recipient_query
from test_attribution import reviewed as reviewed
from test_finance import ledger as ledger

pytestmark = pytest.mark.integration
FIELDS = {
    "id",
    "business_id",
    "amount_minor",
    "currency",
    "currency_exponent",
    "date",
    "merchant",
    "purpose",
}
SUMMARY_FIELDS = {"status", "reason", "metric", "coverage", "revision", "items", "totals", "groups"}


async def selected(ledger, *identities):
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        return await analytics_scope.select_recipient(context, recipient_query(ledger, *identities))


async def delivered(ledger, selection):
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        return await spending_analytics.recipient(context, selection)


async def test_spending_recipient_uses_deduplicated_current_eight_field_grants(
    ledger, granted_parts
):
    """RECIP-01:120+30USD is150USD; source amounts/private remainders do not appear."""
    first, second, duplicate, *_ = granted_parts
    selection = await selected(ledger, first, second)
    actual = await delivered(ledger, selection)
    data = actual.data
    assert set(data) == SUMMARY_FIELDS
    assert data["status"] == "ready" and data["reason"] is None
    assert data["metric"] == "granted_business_expenses_v1"
    assert data["coverage"] == "selected_grants_only"
    assert len(data["items"]) == len(actual.evidence) == 2
    assert all(set(item) == FIELDS for item in data["items"])
    assert {item["amount_minor"] for item in data["items"]} == {"-12000", "-3000"}
    assert all(item["purpose"] == "business" for item in data["items"])
    assert data["totals"] == [
        {
            "business_id": str(ledger[4].id),
            "currency": "USD",
            "currency_exponent": 2,
            "amount_minor": "15000",
            "count": 2,
        }
    ]
    assert data["groups"] == [
        {**data["totals"][0], "date": "2026-11-25", "merchant": "Synthetic store"}
    ]
    repeated = await delivered(ledger, await selected(ledger, first, duplicate, second, first))
    assert repeated.data["totals"] == data["totals"]
    assert repeated.data["groups"] == data["groups"]
    assert len(repeated.data["items"]) == 2
    assert all(set(item) == FIELDS for item in repeated.data["items"])
    assert all(
        set(group)
        == {
            "business_id",
            "currency",
            "currency_exponent",
            "amount_minor",
            "count",
            "date",
            "merchant",
        }
        for group in repeated.data["groups"]
    )


async def test_spending_recipient_withholds_real_unproven_derived_overlap(
    ledger, granted_parts, migration_engine
):
    """RECIP-02: operator-scoped derived-cache damage is not invented bank evidence."""
    first, second, _, source, *_ = granted_parts
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        privileges = (
            await context.session.execute(
                text(
                    "SELECT has_table_privilege(current_user,'app.business_projections','INSERT'),"
                    "has_table_privilege(current_user,'app.business_projections','UPDATE')"
                )
            )
        ).one()
        assert tuple(privileges) == (False, False)
    settings = load_settings()
    fault = uuid4()
    with migration_engine.begin() as db:
        assert tuple(
            db.execute(
                text(
                    "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                )
            ).one()
        ) == ("development", "synthetic", "fincopilot-dev", settings.instance_id)
        assert re.fullmatch(r"[a-f0-9]{32}", settings.instance_id)
        assert tuple(
            db.execute(
                text(
                    "SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls "
                    "FROM pg_roles WHERE rolname=current_user"
                )
            ).one()
        ) == ("fincopilot_migrator", False, False, False, False, False)
        assert (
            db.scalar(
                text("SELECT slug FROM app.tenants WHERE id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )
            == "finance-" + ledger[3].tenant_id.hex
        )
        assert tuple(
            db.execute(
                text(
                    "SELECT provider,environment FROM app.provider_namespaces "
                    "WHERE tenant_id=:tenant AND id=:namespace"
                ),
                {"tenant": ledger[3].tenant_id, "namespace": ledger[0].kw["info"]["namespace_id"]},
            ).one()
        ) == ("mock", "synthetic")
        # The accepted P202 synthetic fault modifies only a copy in the existing
        # DERIVED projection table. It does not manufacture canonical identities,
        # bank transactions, financial source revisions or source permissions.
        inserted = db.execute(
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
        assert inserted.rowcount == 1
    result = await delivered(ledger, await selected(ledger, first, second, fault))
    assert set(result.data) == SUMMARY_FIELDS
    assert result.data["status"] == "withheld"
    assert result.data["reason"] == "unproven_overlap"
    assert result.data["totals"] == [] and result.data["groups"] == []
    assert all(set(item) == FIELDS for item in result.data["items"])
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        original = await finance.get_transaction(
            context, await resolve_scope(context, "workspace", [ledger[3].id]), source.id
        )
        assert original.source_revision == source.source_revision == 1
        assert original.facts.normalized().amount_minor == -120000


async def test_spending_recipient_rechecks_grant_revoke_and_rejects_owner_impersonation(
    ledger, granted_parts
):
    first, second, *_ = granted_parts
    selection = await selected(ledger, first, second)
    assert (await delivered(ledger, selection)).data["totals"][0]["amount_minor"] == "15000"
    # Source ownership is not the actual recipient identity of these grants.
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await spending_analytics.recipient(context, selection)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await attribution.revoke(context, first)
    with pytest.raises(FinancialAccessDenied):
        await delivered(ledger, selection)
    # Another independently current grant remains available, without restoring
    # the revoked contribution or broadening the old selection.
    remaining = await delivered(ledger, await selected(ledger, second))
    assert remaining.data["status"] == "ready"
    assert remaining.data["totals"][0]["amount_minor"] == "3000"
    assert remaining.data["totals"][0]["count"] == 1
    assert all(set(item) == FIELDS for item in remaining.data["items"])
