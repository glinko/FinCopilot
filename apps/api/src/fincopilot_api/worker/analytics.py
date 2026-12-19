"""Explicit Sandbox analytics transport with a separate financial service login.

Only four opaque job references cross the broker. Policies are supplied by the
trusted server bootstrap, never imported or constructed from message content.
"""

from __future__ import annotations

import asyncio
import json
import re
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal
from urllib.parse import urlsplit
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from celery import Celery  # type: ignore[import-untyped]
from celery.exceptions import Ignore, Reject, SoftTimeLimitExceeded  # type: ignore[import-untyped]
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from fincopilot_api import analytics_job_authority as authority
from fincopilot_api.analytics_job_runner import AnalyticsJobPolicy, run_job
from fincopilot_api.telemetry.events import CURRENT, span
from fincopilot_api.telemetry.metrics import Telemetry
from fincopilot_api.worker.app import make_exchange, make_queue, retry_delay
from fincopilot_api.worker.store import TerminalFailure, TransientFailure

TASK = "fincopilot.analytics_job.v1"
QUEUE = "fincopilot.analytics_jobs.v1"
FAILED = "fincopilot.analytics_jobs.failed.v1"


class AnalyticsJobHint(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    principal_id: UUID
    grant_id: UUID
    job_id: UUID
    claim_id: UUID

    @classmethod
    def parse(cls, value: object) -> AnalyticsJobHint:
        try:
            if not isinstance(value, dict) or len(value) != 4:
                raise ValueError
            if len(json.dumps(value, default=str)) > 1024:
                raise ValueError
            return cls.model_validate(value)
        except (ValueError, TypeError, ValidationError):
            raise ValueError("Invalid analytics hint") from None


@dataclass(frozen=True, slots=True)
class AnalyticsWorkerConfig:
    broker_url: str = field(repr=False)
    database_url: str = field(repr=False)
    principal_id: UUID
    instance_id: str

    def __post_init__(self) -> None:
        try:
            for raw, scheme, user, hosts in (
                (self.broker_url, "amqp", "fincopilot", {"rabbitmq", "127.0.0.1", "localhost"}),
                (
                    self.database_url,
                    "postgresql+psycopg",
                    "fincopilot_analytics",
                    {"postgres", "127.0.0.1", "localhost"},
                ),
            ):
                parsed = urlsplit(raw)
                if (
                    parsed.scheme != scheme
                    or parsed.username != user
                    or parsed.hostname not in hosts
                    or parsed.path != "/fincopilot_demo"
                    or parsed.query
                    or parsed.fragment
                    or any(ord(character) < 33 for character in raw)
                    or parsed.port is not None
                    and not 1 <= parsed.port <= 65535
                    or not re.fullmatch(r"[a-f0-9]{64}", parsed.password or "")
                ):
                    raise ValueError
            if type(self.principal_id) is not UUID or not re.fullmatch(
                r"[a-f0-9]{32}", self.instance_id
            ):
                raise ValueError
        except (ValueError, TypeError):
            raise ValueError("Analytics worker configuration invalid; values suppressed") from None


def _policies(policies: Mapping[str, AnalyticsJobPolicy]) -> dict[str, AnalyticsJobPolicy]:
    if not isinstance(policies, Mapping) or len(policies) > 100:
        raise ValueError("Bounded trusted analytics policy registry required")
    result = dict(policies)
    if any(
        not isinstance(policy, AnalyticsJobPolicy) or key != policy.key
        for key, policy in result.items()
    ):
        raise ValueError("Analytics policy identity mismatch")
    return result


def _engine(config: AnalyticsWorkerConfig) -> AsyncEngine:
    return create_async_engine(
        config.database_url,
        poolclass=NullPool,
        hide_parameters=True,
        connect_args={
            "connect_timeout": 3,
            "options": "-c statement_timeout=1500 -c lock_timeout=1000 -c idle_in_transaction_session_timeout=5000",
        },
    )


async def _guard(factory: async_sessionmaker[AsyncSession], config: AnalyticsWorkerConfig) -> None:
    async with factory() as session, session.begin():
        value = (
            await session.execute(
                text(
                    "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                )
            )
        ).one()
        if value[0] not in {"development", "review"} or tuple(value)[1:] != (
            "synthetic",
            "fincopilot-dev",
            config.instance_id,
        ):
            raise TerminalFailure("analytics_target_denied")


async def execute_hint_async(
    config: AnalyticsWorkerConfig,
    hint: AnalyticsJobHint,
    policies: Mapping[str, AnalyticsJobPolicy],
) -> str:
    if not isinstance(config, AnalyticsWorkerConfig) or not isinstance(hint, AnalyticsJobHint):
        raise TerminalFailure("analytics_hint_denied")
    if hint.principal_id != config.principal_id:
        raise TerminalFailure("analytics_hint_denied")
    registered = _policies(policies)
    engine = _engine(config)
    factory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    owns_claim = False
    try:
        await _guard(factory, config)
        claimed = await authority.claim(factory, config.principal_id, hint.grant_id, hint.job_id)
        if (claimed.principal_id, claimed.grant_id, claimed.job_id) != (
            hint.principal_id,
            hint.grant_id,
            hint.job_id,
        ):
            raise TerminalFailure("analytics_hint_denied")
        if claimed.status in {"duplicate", "suppressed", "superseded"}:
            return claimed.status
        if claimed.claim_id != hint.claim_id:
            return "superseded"
        policy = registered.get(claimed.policy_key)
        if policy is None:
            raise TerminalFailure("analytics_policy_unavailable")
        owns_claim = True
        async with authority.analytics_job_transaction(
            factory, config.principal_id, hint.grant_id, hint.job_id, hint.claim_id
        ) as context:
            receipt = await run_job(context, policy)
        # Only a successfully exited transaction proves the rebuild committed.
        if receipt.status == "completed":
            _observe_lag(claimed.evaluated_at, receipt.completed_at)
        return receipt.status
    except FinancialConflict:
        raise TransientFailure("analytics_state_unavailable") from None
    except (FinancialAccessDenied, FinancialValidation):
        if owns_claim:
            await _mark_failure(factory, hint, "scope_denied")
        raise TerminalFailure("analytics_scope_denied") from None
    except DBAPIError as error:
        code = getattr(error.orig, "sqlstate", None)
        if (
            code is None
            or code.startswith("08")
            or code in {"40001", "40P01", "55P03", "57014", "57P01"}
        ):
            raise TransientFailure("analytics_state_unavailable") from None
        if owns_claim:
            await _mark_failure(factory, hint, "scope_denied")
        raise TerminalFailure("analytics_scope_denied") from None
    finally:
        await engine.dispose()


def _observe_lag(evaluated: datetime, completed: datetime) -> None:
    current = CURRENT.get()
    if current is None or current.telemetry.service != "worker":
        return
    try:
        seconds = (completed - evaluated).total_seconds()
        if seconds >= 0:
            current.telemetry.projections.lag.observe(seconds)
    except Exception:
        # A collector failure cannot make an already committed delivery retry.
        return


async def _mark_failure(
    factory: async_sessionmaker[AsyncSession],
    hint: AnalyticsJobHint,
    reason: Literal["scope_denied", "retry_exhausted"],
) -> None:
    """Best effort metadata retirement after the financial transaction rolls back.

    The database checks the exact still-live claim and generation. A replaced or
    expired claim cannot retire another attempt. Failure to record this marker
    must never hide the original sanitized processing failure.
    """
    try:
        await authority.fail(
            factory, hint.principal_id, hint.grant_id, hint.job_id, hint.claim_id, reason
        )
    except Exception:
        return


async def _retire_exhausted_async(config: AnalyticsWorkerConfig, hint: AnalyticsJobHint) -> None:
    engine = _engine(config)
    factory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    try:
        if hint.principal_id != config.principal_id:
            return
        await _guard(factory, config)
        await _mark_failure(factory, hint, "retry_exhausted")
    finally:
        await engine.dispose()


def _retire_exhausted(config: AnalyticsWorkerConfig, hint: AnalyticsJobHint) -> None:
    try:
        asyncio.run(_retire_exhausted_async(config, hint))
    except Exception:
        return


def execute_hint(
    config: AnalyticsWorkerConfig,
    hint: AnalyticsJobHint,
    policies: Mapping[str, AnalyticsJobPolicy],
) -> str:
    return asyncio.run(execute_hint_async(config, hint, policies))


def create_analytics_worker(
    config: AnalyticsWorkerConfig, policies: Mapping[str, AnalyticsJobPolicy]
) -> Celery:
    registered = _policies(policies)
    app = Celery("fincopilot-analytics-jobs", broker=config.broker_url, backend=None)
    telemetry = Telemetry("worker")
    app._telemetry = telemetry
    exchange = make_exchange("fincopilot.analytics_jobs", type="direct", durable=True)
    dead = make_exchange("fincopilot.analytics_jobs.failed", type="direct", durable=True)
    app.conf.update(
        accept_content=["json"],
        task_serializer="json",
        result_serializer="json",
        task_protocol=2,
        task_ignore_result=True,
        task_store_errors_even_if_ignored=False,
        task_default_queue=QUEUE,
        task_default_exchange=exchange.name,
        task_default_routing_key=QUEUE,
        task_create_missing_queues=False,
        task_queues=(
            make_queue(
                QUEUE,
                exchange,
                routing_key=QUEUE,
                durable=True,
                queue_arguments={
                    "x-queue-type": "quorum",
                    "x-delivery-limit": 5,
                    "x-dead-letter-exchange": dead.name,
                    "x-dead-letter-routing-key": FAILED,
                },
            ),
            make_queue(
                FAILED,
                dead,
                routing_key=FAILED,
                durable=True,
                queue_arguments={"x-queue-type": "quorum"},
            ),
        ),
        task_routes={TASK: {"queue": QUEUE, "routing_key": QUEUE}},
        task_default_delivery_mode="persistent",
        broker_transport_options={"confirm_publish": True},
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        task_acks_on_failure=True,
        task_acks_on_timeout=False,
        task_soft_time_limit=15,
        task_time_limit=20,
        worker_prefetch_multiplier=1,
        worker_concurrency=1,
        worker_max_tasks_per_child=100,
        worker_max_memory_per_child=180000,
        worker_enable_remote_control=False,
        worker_send_task_events=False,
        task_send_sent_event=False,
        broker_connection_retry_on_startup=True,
        broker_connection_max_retries=3,
        broker_connection_timeout=2,
        worker_hijack_root_logger=False,
        enable_utc=True,
        timezone="UTC",
    )

    @app.task(bind=True, name=TASK, max_retries=3, shared=False)  # type: ignore[untyped-decorator]
    def consume(task: Any, envelope: object) -> None:
        started = time.perf_counter()
        outcome = "invalid"
        try:
            try:
                hint = AnalyticsJobHint.parse(envelope)
            except ValueError:
                raise Ignore() from None
            retries = task.request.retries
            if type(retries) is not int or not 0 <= retries <= 3:
                raise Ignore() from None
            outcome = "server_error"
            try:
                # No broker reference, principal or financial identifier enters a span.
                with span(telemetry, uuid4()):
                    result = execute_hint(config, hint, registered)
                outcome = {
                    "completed": "success",
                    "duplicate": "duplicate",
                    "superseded": "terminal",
                    "suppressed": "terminal",
                }.get(result, "unknown")
            except (TransientFailure, SoftTimeLimitExceeded):
                if retries >= 3:
                    outcome = "terminal"
                    _retire_exhausted(config, hint)
                    raise Reject("analytics_job_unavailable", requeue=False) from None
                outcome = "retry"
                raise task.retry(
                    exc=TransientFailure("analytics_state_unavailable"),
                    countdown=retry_delay(retries),
                ) from None
            except Exception:
                outcome = "terminal"
                raise Reject("analytics_job_denied", requeue=False) from None
        finally:
            telemetry.observe("task", outcome, time.perf_counter() - started)

    app.finalize()
    for name in tuple(app.tasks):
        if name != TASK:
            app.tasks.unregister(name)
    return app


class AnalyticsPublisher:
    def __init__(self, app: Celery):
        self.app = app

    def _send(self, hint: AnalyticsJobHint) -> None:
        with self.app.connection_for_write(
            connect_timeout=2,
            transport_options={"confirm_publish": True, "read_timeout": 2, "write_timeout": 2},
        ) as connection:
            with connection.channel() as channel:
                for queue in self.app.conf.task_queues:
                    queue.bind(channel).declare()
            self.app.send_task(
                TASK,
                kwargs={"envelope": hint.model_dump(mode="json")},
                argsrepr="()",
                kwargsrepr="[analytics job references]",
                queue=QUEUE,
                routing_key=QUEUE,
                retry=False,
                timeout=2,
                confirm_timeout=2,
                connection=connection,
            )

    async def publish(self, hint: AnalyticsJobHint) -> None:
        await asyncio.to_thread(self._send, hint)


async def schedule_and_publish(
    config: AnalyticsWorkerConfig,
    grant_id: UUID,
    policy: AnalyticsJobPolicy,
    publisher: AnalyticsPublisher,
    *,
    attempt_id: UUID | None = None,
) -> authority.JobClaim:
    """Commit an attempt/claim before confirmed at-least-once publication."""
    if (
        not isinstance(policy, AnalyticsJobPolicy)
        or type(grant_id) is not UUID
        or (attempt_id is not None and type(attempt_id) is not UUID)
    ):
        raise FinancialValidation("Explicit analytics scheduling metadata required")
    engine = _engine(config)
    factory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    try:
        await _guard(factory, config)
        attempt = await authority.schedule(
            factory,
            config.principal_id,
            grant_id,
            attempt_id or uuid4(),
            policy.key,
            policy.reporting_date,
        )
        claimed = await authority.claim(factory, config.principal_id, grant_id, attempt.job_id)
        if (claimed.principal_id, claimed.grant_id, claimed.job_id) != (
            config.principal_id,
            grant_id,
            attempt.job_id,
        ):
            raise TerminalFailure("analytics_hint_denied")
        if claimed.status == "claimed":
            await publisher.publish(
                AnalyticsJobHint(
                    principal_id=config.principal_id,
                    grant_id=grant_id,
                    job_id=claimed.job_id,
                    claim_id=claimed.claim_id,
                )
            )
        return claimed
    finally:
        await engine.dispose()


class _Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    principal_id: UUID
    grant_id: UUID
    policy_key: str = Field(pattern=r"^[a-f0-9]{64}$")
    expected_generation: str = Field(pattern=r"^[a-f0-9]{64}$")


async def reconcile_and_publish(
    config: AnalyticsWorkerConfig,
    policies: Mapping[str, AnalyticsJobPolicy],
    publisher: AnalyticsPublisher,
    *,
    limit: int = 25,
) -> int:
    """Bounded metadata discovery repairs lost publication and dirty generations.

    Generation changes are recorded atomically by the existing event producers.
    This uses their private epochs, never scans/reconstructs a financial ledger.
    Repeating discovery republishes the same live claim or reclaims an expired
    one. The job clock stays pinned; completion is never inferred from publish.
    The application's trusted startup may invoke this bounded pass periodically.
    No scheduler, enrollment or service is implicitly activated by import.
    """
    if type(limit) is not int or not 1 <= limit <= 25:
        raise FinancialValidation("Bounded analytics discovery required")
    registered = _policies(policies)
    engine = _engine(config)
    factory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)
    try:
        await _guard(factory, config)
        rows = await authority.candidates(factory, config.principal_id, limit)
    finally:
        await engine.dispose()
    if len(rows) > limit:
        raise FinancialValidation("Analytics discovery exceeded bounds")
    published = 0
    for row in rows:
        candidate = _Candidate.model_validate(row)
        if candidate.principal_id != config.principal_id:
            raise TerminalFailure("analytics_hint_denied")
        policy = registered.get(candidate.policy_key)
        if policy is None:
            continue
        attempt_id = uuid5(
            NAMESPACE_URL,
            "fincopilot-analytics-job-v1:"
            + ":".join(
                (
                    str(candidate.principal_id),
                    str(candidate.grant_id),
                    candidate.expected_generation,
                    candidate.policy_key,
                )
            ),
        )
        try:
            claimed = await schedule_and_publish(
                config, candidate.grant_id, policy, publisher, attempt_id=attempt_id
            )
        except (FinancialAccessDenied, FinancialConflict, FinancialValidation):
            # A revoked/stale or incompatible candidate must not discard the
            # rest of a page whose cursor has already advanced. Infrastructure
            # and publisher failures still propagate to the trusted caller.
            continue
        if claimed.status == "claimed":
            published += 1
    return published
