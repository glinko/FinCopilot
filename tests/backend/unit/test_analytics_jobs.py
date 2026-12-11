"""Service lifetime and closed response contracts; SQL authority is tested on PG."""

from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import UUID

import pytest
from celery.exceptions import Reject
from fincopilot_api import analytics_job_authority as api
from fincopilot_api import analytics_read_context as readers
from fincopilot_api.analytics_job_runner import AnalyticsJobPolicy
from fincopilot_api.analytics_scope import AnalyticsQuery
from fincopilot_api.tenancy import TenantAccessDenied, TenantScope
from fincopilot_api.worker import analytics as transport
from fincopilot_api.worker.analytics import (
    QUEUE,
    TASK,
    AnalyticsJobHint,
    AnalyticsWorkerConfig,
    create_analytics_worker,
)
from fincopilot_api.worker.store import TerminalFailure, TransientFailure
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from fincopilot_financial_domain.period_trends import DateWindow, PeriodPair
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

OWNER, TENANT, WORKSPACE, ACCOUNT, PRINCIPAL, GRANT, JOB, CLAIM, ATTEMPT = (
    UUID(int=index) for index in range(1, 10)
)
SCOPE = TenantScope(OWNER, TENANT, 1, 1, "tenant_user")
NOW = datetime(2026, 12, 11, 12, tzinfo=timezone.utc)


def query(**changes):
    return AnalyticsQuery(
        **{
            "view": "personal",
            "workspace_ids": (WORKSPACE,),
            "account_ids": (ACCOUNT,),
            "start": date(2026, 9, 1),
            "end_exclusive": date(2026, 12, 1),
            "currency": "USD",
            **changes,
        }
    )


def bounds():
    return api.JobBounds(
        query=query(),
        history_start=date(2026, 9, 1),
        history_end=date(2026, 12, 1),
        policy_key="a" * 64,
        authority_revision="b" * 64,
        expected_generation="c" * 64,
        evaluated_at=NOW,
    )


def context(**changes):
    altered = changes.copy()
    forged_lifetime = altered.pop("_lifetime", None)
    lifetime = api._Lifetime()
    values = {
        "session": SimpleNamespace(in_transaction=lambda: True),
        "scope": SCOPE,
        "authorizer_user_id": OWNER,
        "executor_principal_id": PRINCIPAL,
        "grant_id": GRANT,
        "job_id": JOB,
        "claim_id": CLAIM,
        "scope_bounds": bounds(),
        "_lifetime": lifetime,
        **altered,
    }
    current = api.VerifiedAnalyticsJobTransaction(**values)
    lifetime.bind(current)
    return replace(current, _lifetime=forged_lifetime) if forged_lifetime is not None else current


@pytest.mark.parametrize("extra", ["amount_minor", "transactions", "owner_token", "sql", "profile"])
def test_job_claim_cannot_carry_financial_payload_credentials_or_arbitrary_policy(extra):
    data = {
        "principal_id": PRINCIPAL,
        "grant_id": GRANT,
        "job_id": JOB,
        "claim_id": CLAIM,
        "policy_key": "a" * 64,
        "expected_generation": "b" * 64,
        "evaluated_at": NOW,
        "status": "claimed",
        extra: "synthetic-untrusted-value",
    }
    with pytest.raises(ValidationError) as caught:
        api.JobClaim.model_validate(data)
    assert "synthetic-untrusted-value" not in str(caught.value)


@pytest.mark.parametrize(
    "changes",
    [
        {"_lifetime": SimpleNamespace(active=False)},
        {"session": SimpleNamespace(in_transaction=lambda: False)},
        {"authorizer_user_id": UUID(int=100)},
    ],
)
def test_service_reader_requires_its_active_transaction_and_bound_subject(changes):
    current = context(**changes)
    with pytest.raises(TenantAccessDenied):
        current.require_analytics_scope(SCOPE)
    with pytest.raises(FinancialAccessDenied):
        readers.require_reader(current)


def test_service_context_never_satisfies_human_mutation_authorization():
    current = context()
    current.require_analytics_scope(SCOPE)
    with pytest.raises(TenantAccessDenied):
        current._lifetime.bind(current)
    copied_lifetime = replace(current, _lifetime=replace(current._lifetime))
    with pytest.raises(TenantAccessDenied):
        copied_lifetime.require_analytics_scope(SCOPE)
    current.require_analytics_scope(SCOPE)
    with pytest.raises(TenantAccessDenied):
        current.require_scope(SCOPE)
    with pytest.raises(TenantAccessDenied):
        current.require_analytics_scope(TenantScope(UUID(int=100), TENANT, 1, 1, "tenant_user"))


async def test_service_dispatcher_rejects_unknown_reader_before_touching_sql():
    session = SimpleNamespace(in_transaction=lambda: True, execute=AsyncMock())
    current = context(session=session)
    with pytest.raises(FinancialAccessDenied):
        await readers.reader_execute(current, "arbitrary_source_sql", text("SELECT 1"), {})
    session.execute.assert_not_awaited()


async def test_service_dispatcher_uses_closed_projection_instead_of_human_sql():
    session = SimpleNamespace(in_transaction=lambda: True, execute=AsyncMock(return_value="rows"))
    current = context(session=session)
    result = await readers.reader_execute(
        current,
        "workspace_kinds",
        text("SELECT synthetic_human_only_statement"),
        {"ids": [WORKSPACE]},
    )
    assert result == "rows"
    statement, values = session.execute.await_args.args
    assert (
        str(statement) == "SELECT * FROM worker.analytics_job_workspace_kinds(CAST(:ids AS uuid[]))"
    )
    assert "synthetic_human_only_statement" not in str(statement)
    assert values["ids"] == [WORKSPACE]


@pytest.mark.parametrize(
    "changes",
    [
        {"account_ids": None},
        {"account_ids": tuple(UUID(int=i) for i in range(100, 126))},
        {"basis": "economic_purpose"},
    ],
)
async def test_enrollment_rejects_implicit_unbounded_or_nonactivity_accounts(monkeypatch, changes):
    scalar = AsyncMock()
    monkeypatch.setattr(api, "_scalar", scalar)
    owner = SimpleNamespace(scope=SCOPE, require_scope=Mock(), session=object())
    with pytest.raises(FinancialValidation):
        await api.authorize(
            owner,
            principal_id=PRINCIPAL,
            query=query(**changes),
            history_start=date(2026, 9, 1),
            history_end=date(2026, 12, 1),
            policy_key="a" * 64,
            request_id=ATTEMPT,
        )
    scalar.assert_not_awaited()


@pytest.mark.parametrize("fail", [False, True])
async def test_service_context_is_database_bound_and_expires_after_success_or_failure(
    monkeypatch, fail
):
    session = SimpleNamespace(
        is_active=True, execute=AsyncMock(), connection=AsyncMock(), in_transaction=lambda: True
    )

    @asynccontextmanager
    async def entered():
        yield session

    session.begin = entered
    factory = entered
    raw = {
        "authorizer_id": str(OWNER),
        "tenant_id": str(TENANT),
        "principal_id": str(PRINCIPAL),
        "grant_id": str(GRANT),
        "job_id": str(JOB),
        "claim_id": str(CLAIM),
        "tenant_version": 1,
        "membership_version": 1,
        "role": "tenant_user",
        "bounds": bounds().model_dump(mode="json"),
    }

    async def opened(*_args):
        session.connection.assert_awaited_once_with(
            execution_options={"isolation_level": "REPEATABLE READ"}
        )
        return raw

    scalar = AsyncMock(side_effect=opened)
    monkeypatch.setattr(api, "_scalar", scalar)
    captured = None

    async def run():
        nonlocal captured
        async with api.analytics_job_transaction(factory, PRINCIPAL, GRANT, JOB, CLAIM) as current:
            captured = current
            current.require_analytics_scope(SCOPE)
            assert (
                current.executor_principal_id == PRINCIPAL and current.authorizer_user_id == OWNER
            )
            with pytest.raises(TenantAccessDenied):
                current.require_scope(SCOPE)
            if fail:
                raise RuntimeError("synthetic aborted attempt")

    if fail:
        with pytest.raises(RuntimeError, match="synthetic aborted attempt"):
            await run()
    else:
        await run()
    assert captured is not None
    with pytest.raises(TenantAccessDenied):
        captured.require_analytics_scope(SCOPE)
    scalar.assert_awaited_once()
    assert "worker.analytics_job_open(" in scalar.await_args.args[1]
    session.execute.assert_awaited_once()
    assert str(session.execute.await_args.args[0]) == "SELECT worker.analytics_job_close()"


@pytest.mark.parametrize(
    "field",
    [
        "session",
        "scope.tenant_id",
        "scope.user_id",
        "scope.tenant_version",
        "scope.membership_version",
        "scope.role",
        "authorizer_user_id",
        "executor_principal_id",
        "grant_id",
        "job_id",
        "claim_id",
        "_lifetime",
        "bounds.query",
        "bounds.history_start",
        "bounds.history_end",
        "bounds.policy_key",
        "bounds.authority_revision",
        "bounds.expected_generation",
        "bounds.evaluated_at",
        "bounds.reporting_date",
    ],
)
async def test_replacing_any_database_bound_service_field_cannot_reuse_its_valid_lifetime(
    monkeypatch, field
):
    session = SimpleNamespace(
        is_active=True, execute=AsyncMock(), connection=AsyncMock(), in_transaction=lambda: True
    )

    @asynccontextmanager
    async def entered():
        yield session

    session.begin = entered
    raw = {
        "authorizer_id": str(OWNER),
        "tenant_id": str(TENANT),
        "principal_id": str(PRINCIPAL),
        "grant_id": str(GRANT),
        "job_id": str(JOB),
        "claim_id": str(CLAIM),
        "tenant_version": 1,
        "membership_version": 1,
        "role": "tenant_user",
        "bounds": bounds().model_dump(mode="json"),
    }
    monkeypatch.setattr(api, "_scalar", AsyncMock(return_value=raw))
    async with api.analytics_job_transaction(entered, PRINCIPAL, GRANT, JOB, CLAIM) as current:
        current.require_analytics_scope(SCOPE)
        if field == "session":
            changed = {"session": SimpleNamespace(in_transaction=lambda: True, execute=AsyncMock())}
        elif field == "_lifetime":
            changed = {"_lifetime": api._Lifetime()}
        elif field.startswith("scope."):
            name = field.split(".")[1]
            replacement = (
                "tenant_admin"
                if name == "role"
                else 2
                if name.endswith("version")
                else UUID(int=100)
            )
            changed = {"scope": replace(current.scope, **{name: replacement})}
        elif field.startswith("bounds."):
            name = field.split(".")[1]
            replacement = {
                "query": query(account_ids=(UUID(int=100),)),
                "history_start": date(2026, 8, 1),
                "history_end": date(2027, 1, 1),
                "policy_key": "d" * 64,
                "authority_revision": "d" * 64,
                "expected_generation": "d" * 64,
                "evaluated_at": NOW + timedelta(days=1),
                "reporting_date": date(2026, 12, 2),
            }[name]
            changed = {"scope_bounds": current.scope_bounds.model_copy(update={name: replacement})}
        else:
            changed = {field: UUID(int=100)}
        forged = replace(current, **changed)
        with pytest.raises(TenantAccessDenied):
            forged.require_analytics_scope(forged.scope)
        with pytest.raises(FinancialAccessDenied):
            readers.require_reader(forged)
        with pytest.raises(TenantAccessDenied):
            await api.complete(forged, "e" * 64)
        # Detect namespace/policy tampering without consuming the real grant.
        current.require_analytics_scope(SCOPE)
    with pytest.raises(TenantAccessDenied):
        current.require_analytics_scope(SCOPE)
    api._scalar.assert_awaited_once()
    session.connection.assert_awaited_once_with(
        execution_options={"isolation_level": "REPEATABLE READ"}
    )


@pytest.mark.parametrize(
    "extra", ["amount_minor", "owner_id", "tenant_id", "evaluated_at", "policy", "transactions"]
)
def test_broker_hint_contains_exactly_four_opaque_references(extra):
    data = {
        "principal_id": str(PRINCIPAL),
        "grant_id": str(GRANT),
        "job_id": str(JOB),
        "claim_id": str(CLAIM),
    }
    hint = AnalyticsJobHint.parse(data)
    assert set(hint.model_dump()) == set(data)
    with pytest.raises(ValueError) as caught:
        AnalyticsJobHint.parse({**data, extra: "synthetic-forbidden-value"})
    assert str(caught.value) == "Invalid analytics hint"
    assert "synthetic-forbidden-value" not in str(caught.value)


@pytest.mark.parametrize(
    "user", ["fincopilot_app", "fincopilot_migrator", "fincopilot_worker", "postgres"]
)
def test_analytics_transport_never_reuses_app_migration_or_receipt_database_login(user):
    secret = "a" * 64
    with pytest.raises(ValueError) as caught:
        AnalyticsWorkerConfig(
            "amqp://fincopilot:" + secret + "@127.0.0.1/fincopilot_demo",
            "postgresql+psycopg://" + user + ":" + secret + "@127.0.0.1/fincopilot_demo",
            PRINCIPAL,
            "b" * 32,
        )
    assert secret not in str(caught.value)


def test_trusted_policy_identity_excludes_attempt_clock_and_binds_exact_reporting_date():
    policy = AnalyticsJobPolicy(reporting_date=date(2026, 12, 1))
    first = policy.bind(NOW, date(2026, 12, 1))
    from datetime import timedelta

    later = policy.bind(NOW + timedelta(seconds=1), date(2026, 12, 1))
    assert first.evaluated_at == NOW and first.revision != later.revision
    assert policy.key == AnalyticsJobPolicy(reporting_date=date(2026, 12, 1)).key
    with pytest.raises(FinancialValidation):
        policy.bind(NOW, date(2026, 12, 2))


def test_enrollment_policy_names_comparison_span_and_only_explicit_supporting_plans():
    chosen = query(start=date(2026, 10, 1), end_exclusive=date(2026, 11, 1))
    compared = PeriodPair(
        current=DateWindow(date(2026, 10, 1), date(2026, 11, 1)),
        previous=DateWindow(date(2026, 8, 1), date(2026, 9, 1)),
        mode="custom",
    )
    evaluated, first, second = UUID(int=100), UUID(int=101), UUID(int=102)
    policy = AnalyticsJobPolicy(
        periods=compared, plan_id=evaluated, reporting_date=date(2026, 11, 1)
    )
    explicit = policy.enrollment_bounds(chosen, supporting_plan_ids=(second, first, first))
    assert explicit == {
        "periods": [
            {"start": "2026-08-01", "end_exclusive": "2026-09-01"},
            {"start": "2026-08-01", "end_exclusive": "2026-11-01"},
            {"start": "2026-10-01", "end_exclusive": "2026-11-01"},
        ],
        "plan_ids": [str(evaluated), str(first), str(second)],
        "evaluated_plan_id": str(evaluated),
        "bases": ["account_activity", "cash_movement"],
    }
    # Supporting history coordinates cannot silently become arbitrary report
    # windows or plans: this pure command names only its explicit inputs.
    empty = AnalyticsJobPolicy().enrollment_bounds(chosen)
    assert empty["plan_ids"] == [] and empty["evaluated_plan_id"] is None
    assert empty["periods"] == [{"start": "2026-10-01", "end_exclusive": "2026-11-01"}]
    assert policy.enrollment_bounds(chosen)["plan_ids"] == [str(evaluated)]


@pytest.mark.parametrize(
    "plans", [[UUID(int=100)], ("unselected-plan",), tuple(UUID(int=i) for i in range(100, 126))]
)
def test_enrollment_policy_refuses_implicit_or_unbounded_supporting_plan_inputs(plans):
    with pytest.raises(FinancialValidation):
        AnalyticsJobPolicy().enrollment_bounds(query(), supporting_plan_ids=plans)


def test_analytics_transport_is_json_only_persistent_bounded_and_single_purpose():
    policy = AnalyticsJobPolicy()
    config = AnalyticsWorkerConfig(
        "amqp://fincopilot:" + "a" * 64 + "@127.0.0.1/fincopilot_demo",
        "postgresql+psycopg://fincopilot_analytics:" + "b" * 64 + "@127.0.0.1/fincopilot_demo",
        PRINCIPAL,
        "c" * 32,
    )
    assert "a" * 64 not in repr(config) and "b" * 64 not in repr(config)
    app = create_analytics_worker(config, {policy.key: policy})
    try:
        assert set(app.tasks) == {TASK}
        assert app.conf.accept_content == ["json"] and app.conf.task_serializer == "json"
        assert app.conf.task_default_delivery_mode == "persistent"
        assert app.conf.task_acks_late and app.conf.task_reject_on_worker_lost
        assert app.conf.worker_prefetch_multiplier == app.conf.worker_concurrency == 1
        assert not app.conf.task_create_missing_queues
        queues = {item.name: item for item in app.conf.task_queues}
        assert QUEUE in queues and len(queues) == 2
        assert all(
            item.durable and item.queue_arguments["x-queue-type"] == "quorum"
            for item in queues.values()
        )
    finally:
        app.close()


def transport_config():
    return AnalyticsWorkerConfig(
        "amqp://fincopilot:" + "a" * 64 + "@127.0.0.1/fincopilot_demo",
        "postgresql+psycopg://fincopilot_analytics:" + "b" * 64 + "@127.0.0.1/fincopilot_demo",
        PRINCIPAL,
        "c" * 32,
    )


@pytest.mark.parametrize(
    "failure", ["access", "validation", "transient", "database", "unknown_policy"]
)
async def test_transport_marks_only_owned_terminal_processing_failures(monkeypatch, failure):
    policy = AnalyticsJobPolicy()
    hint = AnalyticsJobHint(principal_id=PRINCIPAL, grant_id=GRANT, job_id=JOB, claim_id=CLAIM)
    engine = SimpleNamespace(dispose=AsyncMock())
    factory = object()
    monkeypatch.setattr(transport, "_engine", Mock(return_value=engine))
    monkeypatch.setattr(transport, "async_sessionmaker", Mock(return_value=factory))
    monkeypatch.setattr(transport, "_guard", AsyncMock())
    claimed = SimpleNamespace(
        principal_id=PRINCIPAL,
        grant_id=GRANT,
        job_id=JOB,
        claim_id=CLAIM,
        status="claimed",
        policy_key="d" * 64 if failure == "unknown_policy" else policy.key,
    )
    monkeypatch.setattr(api, "claim", AsyncMock(return_value=claimed))

    @asynccontextmanager
    async def entered(*_args):
        yield object()

    opening = Mock(side_effect=entered)
    monkeypatch.setattr(api, "analytics_job_transaction", opening)
    marker = AsyncMock()
    monkeypatch.setattr(transport, "_mark_failure", marker)
    database_error = type("SyntheticDatabaseError", (Exception,), {"sqlstate": "23514"})()
    errors = {
        "access": FinancialAccessDenied("synthetic denied"),
        "validation": FinancialValidation("synthetic invalid"),
        "transient": FinancialConflict("synthetic changed"),
        "database": DBAPIError(None, None, database_error),
        "unknown_policy": RuntimeError("must not run"),
    }
    producer = AsyncMock(side_effect=errors[failure])
    monkeypatch.setattr(transport, "run_job", producer)
    expected = TransientFailure if failure == "transient" else TerminalFailure
    with pytest.raises(expected):
        await transport.execute_hint_async(transport_config(), hint, {policy.key: policy})
    if failure in {"access", "validation", "database"}:
        marker.assert_awaited_once_with(factory, hint, "scope_denied")
    else:
        marker.assert_not_awaited()
    if failure == "unknown_policy":
        producer.assert_not_awaited()
        opening.assert_not_called()
    engine.dispose.assert_awaited_once()


async def test_terminal_marker_failure_cannot_replace_the_sanitized_processing_error(monkeypatch):
    marker = AsyncMock(side_effect=RuntimeError("synthetic marker unavailable"))
    monkeypatch.setattr(api, "fail", marker)
    hint = AnalyticsJobHint(principal_id=PRINCIPAL, grant_id=GRANT, job_id=JOB, claim_id=CLAIM)
    factory = object()
    await transport._mark_failure(factory, hint, "scope_denied")
    marker.assert_awaited_once_with(factory, PRINCIPAL, GRANT, JOB, CLAIM, "scope_denied")


def test_retry_exhaustion_retires_exact_hint_then_rejects_without_requeue(monkeypatch):
    policy, config = AnalyticsJobPolicy(), transport_config()
    hint = AnalyticsJobHint(principal_id=PRINCIPAL, grant_id=GRANT, job_id=JOB, claim_id=CLAIM)
    monkeypatch.setattr(
        transport, "execute_hint", Mock(side_effect=TransientFailure("synthetic unavailable"))
    )
    retired = Mock()
    monkeypatch.setattr(transport, "_retire_exhausted", retired)
    app = create_analytics_worker(config, {policy.key: policy})
    task = app.tasks[TASK]
    task.push_request(retries=3)
    try:
        with pytest.raises(Reject) as rejected:
            task.run(hint.model_dump(mode="json"))
        assert rejected.value.requeue is False
        retired.assert_called_once_with(config, hint)
    finally:
        task.pop_request()
        app.close()
