"""Coordinator contracts; actual authority, rollback and Money live in PG tests."""

from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from fincopilot_api import analytics_rebuild as api
from fincopilot_api.analytics_scope import AnalyticsQuery, OwnerSelection, digest
from fincopilot_api.tenancy import TenantAccessDenied, TenantScope
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.metric_readiness import ClockRule, MetricProfile, MetricRule
from fincopilot_financial_domain.period_trends import DateWindow, PeriodPair
from pydantic import ValidationError

ACTOR, TENANT, WORKSPACE, ACCOUNT, REQUEST, EPOCH = (UUID(int=i) for i in range(1, 7))
AUTHORITY, GENERATION, SCOPE, INSIGHTS = (letter * 64 for letter in "abcd")
EVALUATED = datetime(2026, 11, 1, 12, tzinfo=timezone.utc)


def query(**changes):
    return AnalyticsQuery(
        **{
            "view": "personal",
            "workspace_ids": (WORKSPACE,),
            "account_ids": (ACCOUNT,),
            "start": date(2026, 8, 1),
            "end_exclusive": date(2026, 11, 1),
            "currency": "USD",
            **changes,
        }
    )


def request(**changes):
    return api.RebuildRequest(
        **{
            "request_id": REQUEST,
            "query": query(),
            "expected_generation": GENERATION,
            "expected_authority_revision": AUTHORITY,
            **changes,
        }
    )


def policy(**changes):
    return api.TrustedRebuildPolicy(**{"evaluated_at": EVALUATED, **changes})


def arrange(monkeypatch):
    state = SimpleNamespace(events=[], rollbacks=0)

    @asynccontextmanager
    async def savepoint():
        state.events.append("begin")
        try:
            yield
        except Exception:
            state.rollbacks += 1
            raise
        finally:
            state.events.append("end")

    tenant = TenantScope(ACTOR, TENANT, 1, 1, "tenant_user")
    selected = OwnerSelection(query(), tenant, (ACCOUNT,), SCOPE, AUTHORITY)
    context = SimpleNamespace(
        scope=tenant,
        session=SimpleNamespace(begin_nested=savepoint),
        require_scope=lambda value: value == tenant,
    )
    snapshot = SimpleNamespace(
        tenant_id=TENANT,
        actor_id=ACTOR,
        authority_revision=AUTHORITY,
        configuration_revision=1,
        restore_epoch=EPOCH,
        workspaces=(SimpleNamespace(workspace_id=WORKSPACE, revision=7),),
        revision=GENERATION,
    )
    produced = SimpleNamespace(
        scope_key=SCOPE,
        authority_revision=AUTHORITY,
        evaluated_at=EVALUATED,
        revision=INSIGHTS,
    )
    chosen = AsyncMock(return_value=selected)
    current = AsyncMock(return_value=selected)
    snapshots = AsyncMock(return_value=snapshot)
    lookup = AsyncMock(return_value=None)
    refresh = AsyncMock(return_value=produced)

    async def complete(actual, workspace_ids, key, generation, revision, request_id):
        assert actual is context and workspace_ids == (WORKSPACE,)
        return SimpleNamespace(
            tenant_id=TENANT,
            actor_id=ACTOR,
            request_id=request_id,
            query_key=key,
            generation=generation,
            revision=revision,
            status="completed",
            completed_at=EVALUATED,
        )

    checkpoint = AsyncMock(side_effect=complete)
    monkeypatch.setattr(api, "select_owner", chosen)
    monkeypatch.setattr(api, "current_owner", current)
    monkeypatch.setattr(api.invalidation, "snapshot_owner", snapshots)
    monkeypatch.setattr(api.invalidation, "lookup_owner", lookup)
    monkeypatch.setattr(api.invalidation, "complete_owner", checkpoint)
    monkeypatch.setattr(api.insight_rules, "refresh", refresh)
    return SimpleNamespace(
        state=state,
        context=context,
        selected=selected,
        snapshot=snapshot,
        produced=produced,
        chosen=chosen,
        current=current,
        snapshots=snapshots,
        lookup=lookup,
        refresh=refresh,
        checkpoint=checkpoint,
    )


@pytest.mark.parametrize(
    "extra", ["payload", "amount_minor", "profile", "evaluated_at", "actor_id"]
)
def test_closed_request_never_accepts_financial_policy_or_actor_payload(extra):
    value = request().model_dump(mode="json")
    with pytest.raises(ValidationError):
        api.RebuildRequest.model_validate({**value, extra: "untrusted"})


@pytest.mark.parametrize(
    "changes",
    [
        {"expected_generation": "x" * 64},
        {"expected_generation": True},
        {"expected_authority_revision": "a" * 63},
        {"query": query(basis="economic_purpose")},
    ],
)
def test_optimistic_bounds_are_explicit_closed_and_account_activity_only(changes):
    with pytest.raises(ValidationError):
        request(**changes)


@pytest.mark.parametrize(
    "changes",
    [
        {"evaluated_at": EVALUATED.replace(tzinfo=None)},
        {"profile": {}},
        {"rules": {}},
        {"periods": {}},
        {"calendar": {}},
        {"reporting_date": EVALUATED},
        {"plan_id": UUID(int=7)},
    ],
)
def test_server_policy_does_not_guess_clock_age_calendar_or_plan_context(changes):
    with pytest.raises(FinancialValidation):
        policy(**changes)


def test_policy_revision_binds_the_exact_clock_profile_and_reported_period():
    current = policy()
    assert len(current.revision) == 64
    assert (
        current.revision
        == policy(evaluated_at=EVALUATED.astimezone(timezone(timedelta(hours=-5)))).revision
    )
    assert current.revision != policy(evaluated_at=EVALUATED + timedelta(microseconds=1)).revision
    assert current.revision != policy(reporting_date=date(2026, 11, 1)).revision
    profile = MetricProfile(
        "test-rebuild-readiness",
        "fixture-v1",
        (
            MetricRule(
                "gross_spending",
                history=ClockRule(timedelta(hours=2), frozenset({"mock-bounded-snapshot-v1"})),
            ),
        ),
    )
    assert current.revision != policy(profile=profile).revision


async def test_prepare_captures_current_bounds_without_rebuilding_or_scheduling(monkeypatch):
    setup = arrange(monkeypatch)
    value = await api.prepare(setup.context, query(), REQUEST)
    assert value == request()
    setup.chosen.assert_awaited_once_with(setup.context, query())
    setup.snapshots.assert_awaited_once_with(setup.context, (WORKSPACE,))
    setup.current.assert_awaited_once_with(setup.context, setup.selected)
    setup.refresh.assert_not_awaited()
    setup.lookup.assert_not_awaited()
    setup.checkpoint.assert_not_awaited()


async def test_current_rebuild_runs_one_canonical_producer_and_publishes_exact_checkpoint(
    monkeypatch,
):
    setup = arrange(monkeypatch)
    trusted = policy()
    result = await api.rebuild(setup.context, request(), policy=trusted)
    key = digest("owner-rebuild-query-v1", SCOPE, query().model_dump(mode="json"), trusted.revision)
    revision = digest("owner-rebuild-result-v1", key, GENERATION, INSIGHTS)
    assert (result.request_id, result.query_key, result.generation, result.revision) == (
        REQUEST,
        key,
        GENERATION,
        revision,
    )
    assert result.status == "completed" and result.insights is setup.produced
    setup.refresh.assert_awaited_once_with(
        setup.context,
        setup.selected,
        EVALUATED,
        profile=None,
        reporting_date=None,
        policy=None,
        periods=None,
        plan_id=None,
        liquidity_calendar=None,
    )
    setup.checkpoint.assert_awaited_once_with(
        setup.context, (WORKSPACE,), key, GENERATION, revision, REQUEST
    )
    assert setup.snapshots.await_count == 3 and setup.current.await_count == 2
    assert setup.state.events == ["begin", "end"] and setup.state.rollbacks == 0


async def test_duplicate_is_current_metadata_only_and_never_replays_derived_writes(monkeypatch):
    setup = arrange(monkeypatch)
    first = await api.rebuild(setup.context, request(), policy=policy())
    setup.lookup.return_value = SimpleNamespace(**{**vars(first.receipt), "status": "duplicate"})
    setup.refresh.reset_mock()
    setup.checkpoint.reset_mock()
    result = await api.rebuild(setup.context, request(), policy=policy())
    assert result.status == "duplicate" and result.insights is None
    assert result.revision == first.revision
    setup.refresh.assert_not_awaited()
    setup.checkpoint.assert_not_awaited()
    assert setup.snapshots.await_count == 5


@pytest.mark.parametrize("field", ["expected_generation", "expected_authority_revision"])
async def test_stale_request_is_denied_before_lookup_or_any_financial_refresh(monkeypatch, field):
    setup = arrange(monkeypatch)
    with pytest.raises(FinancialConflict):
        await api.rebuild(setup.context, request(**{field: "e" * 64}), policy=policy())
    setup.lookup.assert_not_awaited()
    setup.refresh.assert_not_awaited()
    setup.checkpoint.assert_not_awaited()
    assert setup.state.rollbacks == 1


@pytest.mark.parametrize("field", ["tenant_id", "actor_id", "authority_revision", "workspaces"])
async def test_snapshot_cannot_substitute_actor_tenant_authority_or_workspaces(monkeypatch, field):
    setup = arrange(monkeypatch)
    bad = {
        **vars(setup.snapshot),
        field: ()
        if field == "workspaces"
        else "e" * 64
        if field == "authority_revision"
        else UUID(int=99),
    }
    setup.snapshots.return_value = SimpleNamespace(**bad)
    with pytest.raises(FinancialConflict):
        await api.rebuild(setup.context, request(), policy=policy())
    setup.refresh.assert_not_awaited()


@pytest.mark.parametrize("field", ["scope_key", "authority_revision", "evaluated_at"])
async def test_producer_cannot_publish_a_different_scope_authority_or_clock(monkeypatch, field):
    setup = arrange(monkeypatch)
    setup.refresh.return_value = SimpleNamespace(
        **{
            **vars(setup.produced),
            field: EVALUATED + timedelta(seconds=1) if field == "evaluated_at" else "e" * 64,
        }
    )
    with pytest.raises(FinancialConflict):
        await api.rebuild(setup.context, request(), policy=policy())
    setup.checkpoint.assert_not_awaited()
    assert setup.state.rollbacks == 1


@pytest.mark.parametrize("phase", ["after_refresh", "after_checkpoint"])
async def test_late_generation_change_rolls_back_without_delivering_a_partial_rebuild(
    monkeypatch, phase
):
    setup = arrange(monkeypatch)
    changed = SimpleNamespace(**{**vars(setup.snapshot), "revision": "e" * 64})
    setup.snapshots.side_effect = (
        [setup.snapshot, changed]
        if phase == "after_refresh"
        else [setup.snapshot, setup.snapshot, changed]
    )
    with pytest.raises(FinancialConflict):
        await api.rebuild(setup.context, request(), policy=policy())
    assert setup.state.rollbacks == 1
    assert setup.checkpoint.await_count == (0 if phase == "after_refresh" else 1)


async def test_lost_current_tenant_scope_never_touches_the_producer(monkeypatch):
    setup = arrange(monkeypatch)

    def denied(_value):
        raise TenantAccessDenied("unavailable")

    setup.context.require_scope = denied
    with pytest.raises(FinancialAccessDenied):
        await api.rebuild(setup.context, request(), policy=policy())
    setup.chosen.assert_not_awaited()
    setup.refresh.assert_not_awaited()


async def test_comparison_must_match_the_selected_current_period(monkeypatch):
    setup = arrange(monkeypatch)
    previous = DateWindow(date(2026, 5, 1), date(2026, 8, 1))
    current = DateWindow(date(2026, 8, 2), date(2026, 11, 1))
    periods = PeriodPair(current, previous, mode="custom")
    with pytest.raises(FinancialValidation):
        await api.rebuild(setup.context, request(), policy=policy(periods=periods))
    setup.snapshots.assert_not_awaited()
    setup.refresh.assert_not_awaited()


@pytest.mark.parametrize("count", [0, 26])
async def test_rebuild_rejects_unbounded_or_empty_account_selection(monkeypatch, count):
    setup = arrange(monkeypatch)
    setup.chosen.return_value = replace(
        setup.selected, account_ids=tuple(UUID(int=100 + n) for n in range(count))
    )
    with pytest.raises(FinancialValidation):
        await api.rebuild(setup.context, request(), policy=policy())
    setup.refresh.assert_not_awaited()
