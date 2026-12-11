"""P2-02 actual restricted PostgreSQL scopes and non-capability evidence."""

import copy
from dataclasses import replace
from datetime import date
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_scope as analytics
from fincopilot_api import attribution, finance, privacy
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialConflict
from fincopilot_financial_domain.models import AccountInput, Allocation, ClassificationInput
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from test_attribution import reviewed as reviewed
from test_finance import facts, imported
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_privacy import clear_financial_consent

pytestmark = pytest.mark.integration

PROJECTION_FIELDS = {
    "id",
    "business_id",
    "amount_minor",
    "currency",
    "currency_exponent",
    "date",
    "merchant",
    "purpose",
}


def query(view, *workspaces, accounts=None, currency=None):
    return analytics.AnalyticsQuery(
        view=view,
        workspace_ids=tuple(workspace.id for workspace in workspaces),
        account_ids=accounts,
        start=date(2026, 11, 1),
        end_exclusive=date(2026, 12, 1),
        currency=currency,
    )


async def add_source(ledger, actor, workspace, name, amount):
    async with tenant_transaction(ledger[0], actor) as context:
        await privacy.grant(context, workspace.id, "financial_data", privacy.POLICY_VERSION)
        scope = await resolve_scope(context, "unified", None)
        connection = await finance.create_connection(
            context, scope, workspace.id, name, namespace_id=ledger[0].kw["info"]["namespace_id"]
        )
        account = await finance.create_account(
            context,
            scope,
            workspace.id,
            connection.id,
            AccountInput(
                name, "Synthetic analytics source", "USD", 2, "checking", "unknown", "unknown"
            ),
        )
        transaction = await finance.import_transaction(
            context, scope, account.id, name, facts(amount)
        )
    return account, transaction


@pytest.fixture
async def scoped_sources(ledger):
    personal = await imported(ledger, "analytics-personal", -10000)
    sources = {"personal": (ledger[8], personal)}
    for kind, actor, workspace, amount in (
        ("business_a", ledger[1], ledger[4], -20000),
        ("business_b", ledger[1], ledger[5], -30000),
        ("household", ledger[2], ledger[6], -40000),
    ):
        sources[kind] = await add_source(ledger, actor, workspace, "analytics-" + kind, amount)
    return sources


@pytest.mark.parametrize(
    "view,workspace_index,actor_index,source",
    [
        pytest.param("personal", 3, 1, "personal", id="personal"),
        pytest.param("business", 4, 1, "business_a", id="business-a"),
        pytest.param("household", 6, 2, "household", id="household-existing-owner"),
    ],
)
async def test_owner_views_use_only_current_authorized_source_kind(
    ledger, scoped_sources, view, workspace_index, actor_index, source
):
    """F2-001/002 and HH-BASE-01: no relationship-implied financial grant."""
    account, transaction = scoped_sources[source]
    async with tenant_transaction(ledger[0], ledger[actor_index]) as context:
        selection = await analytics.select_owner(context, query(view, ledger[workspace_index]))
        window = await analytics.owner_records(context, selection)
        assert [item.transaction.id for item in window.items] == [transaction.id]
        assert all(item.transaction.account_id == account.id for item in window.items)
        assert window.coverage == "bounded_local_window"
        assert window.scope_key == selection.scope_key
        assert len(window.evidence) == 1
        record = await analytics.resolve_owner_evidence(context, selection, window.evidence[0])
        assert record.transaction.id == transaction.id
        fresh = await analytics.validate_owner_cache(context, selection, window)
        assert fresh.items == window.items


async def test_unified_preserves_owner_sources_and_canonical_account_dedup(ledger, scoped_sources):
    """F2-003/005: repeated references do not become repeated financial facts."""
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        selection = await analytics.select_owner(
            context, query("unified", ledger[3], ledger[4], ledger[5], ledger[3], ledger[4])
        )
        window = await analytics.owner_records(context, selection)
        assert {item.transaction.id for item in window.items} == {
            scoped_sources[name][1].id for name in ("personal", "business_a", "business_b")
        }
        assert len(window.items) == 3
        assert {item.transaction.source_workspace_id for item in window.items} == {
            ledger[3].id,
            ledger[4].id,
            ledger[5].id,
        }
        assert {item.transaction.amount.amount_minor for item in window.items} == {
            "-10000",
            "-20000",
            "-30000",
        }
        repeated = await analytics.select_owner(
            context, query("personal", ledger[3], accounts=(ledger[8].id, ledger[8].id))
        )
        single = await analytics.select_owner(
            context, query("personal", ledger[3], accounts=(ledger[8].id,))
        )
        assert repeated.account_ids == single.account_ids == (ledger[8].id,)
        assert repeated.scope_key == single.scope_key
        assert len((await analytics.owner_records(context, repeated)).items) == 1


async def test_owner_header_metadata_prunes_only_ineligible_hydration_under_real_rls(
    ledger, monkeypatch
):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        euro = await finance.create_account(
            context,
            scope,
            ledger[3].id,
            ledger[7].id,
            AccountInput("analytics-header-eur", "Synthetic EUR header", "EUR", 2, "checking"),
        )
        created = {}
        for name, day, status, account in (
            ("before", date(2026, 10, 31), "posted", ledger[8]),
            ("start", date(2026, 11, 1), "posted", ledger[8]),
            ("posted", date(2026, 11, 15), "posted", ledger[8]),
            ("end", date(2026, 12, 1), "posted", ledger[8]),
            ("pending", date(2026, 11, 16), "pending", ledger[8]),
            ("removed", date(2026, 11, 17), "removed", ledger[8]),
            ("eur", date(2026, 11, 15), "posted", euro),
        ):
            created[name] = await finance.import_transaction(
                context,
                scope,
                account.id,
                "analytics-header-" + name,
                replace(
                    facts(-1000, currency=account.details.currency),
                    transaction_date=day,
                    status=status,
                ),
            )
    hydrated = []
    original = analytics.financial_history.record

    async def record_current(context, scope, identity):
        hydrated.append(identity)
        return await original(context, scope, identity)

    monkeypatch.setattr(analytics.financial_history, "record", record_current)
    for currency, pending, names in (
        ("USD", False, {"start", "posted"}),
        ("USD", True, {"start", "posted", "pending"}),
        (None, True, {"start", "posted", "pending", "eur"}),
    ):
        hydrated.clear()
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            request = query("unified", ledger[3], currency=currency).model_copy(
                update={"include_pending": pending}
            )
            selected = await analytics.select_owner(context, request)
            window = await analytics.owner_records(context, selected)
        expected = {created[name].id for name in names}
        assert set(hydrated) == expected
        assert len(hydrated) == len(expected)
        assert {row.transaction.id for row in window.items} == expected
        assert {row.object_id for row in window.evidence} == expected
        assert window.next_cursor is None


async def test_empty_filtered_header_pages_keep_cursor_and_revision_correction_fence(
    ledger, monkeypatch
):
    created = {}
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        for index in range(6):
            reference = "analytics-header-cursor-" + str(index)
            row = await finance.import_transaction(
                context,
                scope,
                ledger[8].id,
                reference,
                replace(facts(-1000), transaction_date=date(2026, 10, 31)),
            )
            created[row.id] = reference
    ordered = sorted(created)
    hydrated = []
    original = analytics.financial_history.record

    async def record_current(context, scope, identity):
        hydrated.append(identity)
        return await original(context, scope, identity)

    monkeypatch.setattr(analytics.financial_history, "record", record_current)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        selected = await analytics.select_owner(context, query("personal", ledger[3]))
        first = await analytics.owner_records(context, selected, limit=2)
        second = await analytics.owner_records(context, selected, cursor=first.next_cursor, limit=2)
        last = await analytics.owner_records(context, selected, cursor=second.next_cursor, limit=2)
    assert first.items == second.items == last.items == ()
    assert first.next_cursor == ordered[1]
    assert second.next_cursor == ordered[3]
    assert last.next_cursor is None
    assert hydrated == []
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.import_transaction(
            context,
            await resolve_scope(context, "unified", None),
            ledger[8].id,
            created[ordered[0]],
            replace(facts(-1000), transaction_date=date(2026, 11, 15)),
            1,
        )
    with pytest.raises(FinancialConflict):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await analytics.validate_owner_cache(context, selected, first)
    assert hydrated == [ordered[0]]


@pytest.mark.parametrize(
    "view,workspace_index,actor_index",
    [
        pytest.param("personal", 4, 1, id="wrong-kind"),
        pytest.param("household", 6, 1, id="unshared-household"),
        pytest.param("personal", 3, 2, id="other-owner"),
    ],
)
async def test_membership_and_context_labels_never_authorize_sources(
    ledger, scoped_sources, view, workspace_index, actor_index
):
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[actor_index]) as context:
            await analytics.select_owner(context, query(view, ledger[workspace_index]))


async def test_foreign_tenant_admin_and_account_references_are_denied(
    ledger, scoped_sources, second_tenant, migration_engine
):
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.tenant_memberships SET role='tenant_admin' WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": ledger[3].tenant_id, "user": ledger[2].id},
        )
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            await analytics.select_owner(context, query("personal", ledger[3]))
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await analytics.select_owner(context, query("personal", second_tenant[1]))
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await analytics.select_owner(
                context, query("personal", ledger[3], accounts=(second_tenant[3].id,))
            )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        selection = await analytics.select_owner(context, query("personal", ledger[3]))
        window = await analytics.owner_records(context, selection)
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(second_tenant[0], ledger[1]) as context:
            await analytics.resolve_owner_evidence(context, selection, window.evidence[0])


async def test_owner_scope_cache_and_evidence_never_collide_across_workspaces(
    ledger, scoped_sources
):
    """F2-047: a cache or evidence key cannot substitute a different source."""
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        personal = await analytics.select_owner(context, query("personal", ledger[3]))
        business = await analytics.select_owner(context, query("business", ledger[4]))
        one = await analytics.owner_records(context, personal)
        two = await analytics.owner_records(context, business)
        assert personal.scope_key != business.scope_key
        assert one.cache_key != two.cache_key
        assert one.revision != two.revision or one.scope_key != two.scope_key
        with pytest.raises(FinancialAccessDenied):
            async with context.session.begin_nested():
                await analytics.validate_owner_cache(context, business, one)
        with pytest.raises(FinancialAccessDenied):
            async with context.session.begin_nested():
                await analytics.resolve_owner_evidence(context, business, one.evidence[0])
        forged = analytics.EvidenceRef(
            kind="owner",
            object_id=scoped_sources["business_b"][1].id,
            scope_key=personal.scope_key,
            revision=one.evidence[0].revision,
        )
        with pytest.raises(FinancialAccessDenied):
            async with context.session.begin_nested():
                await analytics.resolve_owner_evidence(context, personal, forged)


async def test_owner_period_scope_is_bound_to_evidence_and_cache(ledger, scoped_sources):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        selected = await analytics.select_owner(context, query("personal", ledger[3]))
        saved = await analytics.owner_records(context, selected)
        different_period = await analytics.select_owner(
            context,
            analytics.AnalyticsQuery(
                view="personal",
                workspace_ids=(ledger[3].id,),
                start=date(2026, 11, 1),
                end_exclusive=date(2026, 11, 25),
            ),
        )
        assert different_period.scope_key != selected.scope_key
        assert not (await analytics.owner_records(context, different_period)).items
        with pytest.raises(FinancialAccessDenied):
            async with context.session.begin_nested():
                await analytics.resolve_owner_evidence(context, different_period, saved.evidence[0])
        with pytest.raises(FinancialAccessDenied):
            async with context.session.begin_nested():
                await analytics.validate_owner_cache(context, different_period, saved)


async def test_owner_source_revision_invalidates_saved_evidence_and_cache(ledger, scoped_sources):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        selection = await analytics.select_owner(context, query("personal", ledger[3]))
        saved = await analytics.owner_records(context, selection)
    await imported(ledger, "analytics-personal", -10001, expected=1)
    for operation in ("evidence", "cache"):
        with pytest.raises(FinancialConflict):
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                if operation == "evidence":
                    await analytics.resolve_owner_evidence(context, selection, saved.evidence[0])
                else:
                    await analytics.validate_owner_cache(context, selection, saved)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        current = await analytics.select_owner(context, query("personal", ledger[3]))
        fresh = await analytics.owner_records(context, current)
        assert fresh.items[0].transaction.amount.amount_minor == "-10001"
        assert fresh.cache_key != saved.cache_key


async def test_revoked_owner_consent_denies_saved_scope_evidence_and_cache(ledger, scoped_sources):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        selection = await analytics.select_owner(context, query("personal", ledger[3]))
        saved = await analytics.owner_records(context, selection)
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    for operation in ("records", "evidence", "cache"):
        with pytest.raises(FinancialAccessDenied):
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                if operation == "records":
                    await analytics.owner_records(context, selection)
                elif operation == "evidence":
                    await analytics.resolve_owner_evidence(context, selection, saved.evidence[0])
                else:
                    await analytics.validate_owner_cache(context, selection, saved)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.grant(context, ledger[3].id, "financial_data", privacy.POLICY_VERSION)
    with pytest.raises(FinancialConflict):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await analytics.resolve_owner_evidence(context, selection, saved.evidence[0])


async def test_owner_cache_validation_delivers_fresh_authorized_payload(ledger, scoped_sources):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        selected = await analytics.select_owner(context, query("personal", ledger[3]))
        saved = await analytics.owner_records(context, selected)
        original = saved.items[0]
        forged_money = original.transaction.amount.model_copy(update={"amount_minor": "999999"})
        forged_transaction = original.transaction.model_copy(update={"amount": forged_money})
        forged_record = original.model_copy(update={"transaction": forged_transaction})
        untrusted = replace(saved, items=(forged_record,))
        delivered = await analytics.validate_owner_cache(context, selected, untrusted)
        assert delivered.items[0].transaction.amount.amount_minor == "-10000"
        assert delivered.items == saved.items


async def grant_part(ledger, transaction, part, *, grant=True):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.classify(
            context,
            scope,
            transaction.id,
            transaction.source_revision,
            0,
            ClassificationInput("unknown", None, "expense", "not_reviewed"),
        )
        row = await attribution.snapshot(context, transaction.id)
        remainder = transaction.facts.normalized().amount_minor - part
        await attribution.review(
            context,
            transaction.id,
            row["input_token"],
            row["review_revision"],
            "mixed",
            "confirmed",
            uuid4(),
            (
                Allocation(ledger[4].id, Money(part, "USD", 2), "business"),
                Allocation(ledger[3].id, Money(remainder, "USD", 2), "personal"),
            ),
        )
        if not grant:
            return None
        row = await attribution.snapshot(context, transaction.id)
        return await attribution.grant(
            context, transaction.id, row["input_token"], ledger[4].id, ledger[2].id, uuid4()
        )


@pytest.fixture
async def granted_parts(ledger, reviewed):
    first = await grant_part(ledger, reviewed, -12000)
    second_source = await imported(ledger, "analytics-second-part", -50000)
    second = await grant_part(ledger, second_source, -3000)
    hidden = await imported(ledger, "analytics-hidden-part", -70000)
    await grant_part(ledger, hidden, -7000, grant=False)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        row = await attribution.snapshot(context, reviewed.id)
        duplicate = await attribution.grant(
            context, reviewed.id, row["input_token"], ledger[4].id, ledger[2].id, uuid4()
        )
    return first, second, duplicate, reviewed, second_source, hidden


def recipient_query(ledger, *identities):
    return analytics.RecipientQuery(business_id=ledger[4].id, projection_ids=tuple(identities))


async def test_recipient_totals_are_exact_selected_expense_parts_and_eight_fields(
    ledger, granted_parts, monkeypatch
):
    """RECIP-01/F2-004:120+30USD; bank amounts and personal remainders stay private."""
    from fincopilot_api.providers.quiltt import QuilttClient

    def forbidden(*args, **kwargs):
        raise AssertionError("Analytics must use authorized local records")

    monkeypatch.setattr(QuilttClient, "__init__", forbidden)
    first, second, duplicate, *_ = granted_parts
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        selected = await analytics.select_recipient(context, recipient_query(ledger, first, second))
        summary = await analytics.recipient_summary(context, selected)
        data = summary.data
        assert set(data) == {
            "status",
            "reason",
            "metric",
            "coverage",
            "revision",
            "items",
            "totals",
            "groups",
        }
        assert data["status"] == "ready"
        assert data["metric"] == "granted_business_expenses_v1"
        assert data["coverage"] == "selected_grants_only"
        assert len(data["items"]) == 2
        assert all(set(item) == PROJECTION_FIELDS for item in data["items"])
        assert {item["amount_minor"] for item in data["items"]} == {"-12000", "-3000"}
        assert len(data["totals"]) == 1
        assert data["totals"][0]["amount_minor"] == "15000"
        assert data["totals"][0]["currency"] == "USD"
        assert data["totals"][0]["currency_exponent"] == 2
        assert data["totals"][0]["count"] == 2
        assert data["totals"][0]["business_id"] == str(ledger[4].id)
        assert data["groups"] == [
            {**data["totals"][0], "date": "2026-11-25", "merchant": "Synthetic store"}
        ]
        assert len(summary.evidence) == 2
        for reference in summary.evidence:
            value = await analytics.resolve_recipient_evidence(context, selected, reference)
            assert set(value) == PROJECTION_FIELDS
            assert value in data["items"]
        fresh = await analytics.validate_recipient_cache(context, selected, summary)
        assert fresh.data == data
        repeated = await analytics.select_recipient(
            context, recipient_query(ledger, first, duplicate, second, first)
        )
        deduplicated = await analytics.recipient_summary(context, repeated)
        assert len(deduplicated.data["items"]) == 2
        assert deduplicated.data["totals"] == data["totals"]
        assert {item["amount_minor"] for item in deduplicated.data["items"]} == {"-12000", "-3000"}
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            await analytics.select_owner(context, query("personal", ledger[3]))


async def test_recipient_selected_grant_evidence_and_cache_are_scope_bound(ledger, granted_parts):
    """F2-047: another valid selection cannot deliver a retained result/reference."""
    first, second, *_ = granted_parts
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        one = await analytics.select_recipient(context, recipient_query(ledger, first))
        two = await analytics.select_recipient(context, recipient_query(ledger, second))
        saved = await analytics.recipient_summary(context, one)
        other = await analytics.recipient_summary(context, two)
        assert one.scope_key != two.scope_key
        assert saved.cache_key != other.cache_key
        with pytest.raises(FinancialAccessDenied):
            async with context.session.begin_nested():
                await analytics.validate_recipient_cache(context, two, saved)
        with pytest.raises(FinancialAccessDenied):
            async with context.session.begin_nested():
                await analytics.resolve_recipient_evidence(context, two, saved.evidence[0])


@pytest.mark.parametrize("change", ["grant", "consent", "source", "membership"])
async def test_recipient_saved_selection_evidence_and_cache_cannot_survive_changed_authority(
    ledger, granted_parts, migration_engine, change
):
    """F2-048/RECIP-02: no stale authority from a non-capability reference."""
    first, second, _, transaction, *_ = granted_parts
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        selected = await analytics.select_recipient(context, recipient_query(ledger, first, second))
        saved = await analytics.recipient_summary(context, selected)
    if change == "grant":
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await attribution.revoke(context, first)
    elif change == "consent":
        await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    elif change == "source":
        await imported(ledger, "transaction", -120001, expected=transaction.source_revision)
    else:
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "UPDATE app.memberships SET role='Viewer' WHERE tenant_id=:tenant AND workspace_id=:business AND user_id=:user"
                ),
                {"tenant": ledger[3].tenant_id, "business": ledger[4].id, "user": ledger[2].id},
            )
    for operation in ("summary", "evidence", "cache"):
        with pytest.raises(FinancialAccessDenied):
            async with tenant_transaction(ledger[0], ledger[2]) as context:
                if operation == "summary":
                    await analytics.recipient_summary(context, selected)
                elif operation == "evidence":
                    await analytics.resolve_recipient_evidence(context, selected, saved.evidence[0])
                else:
                    await analytics.validate_recipient_cache(context, selected, saved)


async def test_owner_or_foreign_tenant_is_not_a_recipient_grant_bypass(
    ledger, granted_parts, second_tenant
):
    first, second, *_ = granted_parts
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await analytics.select_recipient(context, recipient_query(ledger, first, second))
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        selected = await analytics.select_recipient(context, recipient_query(ledger, first, second))
        saved = await analytics.recipient_summary(context, selected)
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(second_tenant[0], ledger[2]) as context:
            await analytics.resolve_recipient_evidence(context, selected, saved.evidence[0])
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            await analytics.select_recipient(context, recipient_query(ledger, first, uuid4()))


async def test_recipient_cache_validation_rereads_instead_of_delivering_cached_payload(
    ledger, granted_parts
):
    first, second, *_ = granted_parts
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        selected = await analytics.select_recipient(context, recipient_query(ledger, first, second))
        saved = await analytics.recipient_summary(context, selected)
        untrusted = copy.deepcopy(saved.data)
        untrusted["items"][0]["amount_minor"] = "-999999"
        untrusted["totals"][0]["amount_minor"] = "999999"
        delivered = await analytics.validate_recipient_cache(
            context, selected, replace(saved, data=untrusted)
        )
        assert delivered.data == saved.data
        assert delivered.data["totals"][0]["amount_minor"] == "15000"


async def test_unproven_duplicate_contribution_withholds_total_without_source_writes(
    ledger, granted_parts, migration_engine
):
    """RECIP-02: operator-only synthetic derived-cache fault, not a fake bank duplicate."""
    first, second, *_ = granted_parts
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
    fault = uuid4()
    with migration_engine.begin() as db:
        db.execute(
            text("""
          INSERT INTO app.business_projections(
           id,tenant_id,workspace_id,transaction_id,source_revision,input_token,business_id,recipient_id,
           membership_id,membership_version,grantor_id,grantor_version,recipient_version,tenant_version,
           consent_id,consent_revision,projection,request_id)
          SELECT :fault,tenant_id,workspace_id,transaction_id,source_revision,input_token,business_id,recipient_id,
           membership_id,membership_version,grantor_id,grantor_version,recipient_version,tenant_version,
           consent_id,consent_revision,jsonb_set(projection,'{amount_minor}',to_jsonb(CAST(:amount AS text))),:request
          FROM app.business_projections WHERE tenant_id=:tenant AND id=:original
        """),
            {
                "fault": fault,
                "request": uuid4(),
                "amount": "-12001",
                "tenant": ledger[3].tenant_id,
                "original": first,
            },
        )
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        selected = await analytics.select_recipient(
            context, recipient_query(ledger, first, second, fault)
        )
        result = await analytics.recipient_summary(context, selected)
        assert result.data["status"] == "withheld"
        assert result.data["reason"] == "unproven_overlap"
        assert result.data["totals"] == [] and result.data["groups"] == []
        assert all(set(item) == PROJECTION_FIELDS for item in result.data["items"])
