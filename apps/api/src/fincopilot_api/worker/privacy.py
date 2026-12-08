"""Dedicated privacy queues: opaque hints, fixed SQL scope and encrypted chunks."""

import asyncio
import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Literal
from uuid import UUID, uuid4

from celery import Celery, bootsteps  # type: ignore[import-untyped]
from celery.exceptions import Ignore, Reject  # type: ignore[import-untyped]
from pydantic import field_validator
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api.business_projection_routes import BusinessProjection
from fincopilot_api.privacy_lifecycle import key_id
from fincopilot_api.privacy_storage import (
    ArtifactCipher,
    PrivacyUnavailable,
    PrivateModel,
    canonical,
    context_for,
    load_control,
)
from fincopilot_api.privacy_worker_guard import install_worker_guard
from fincopilot_api.telemetry.events import span
from fincopilot_api.telemetry.metrics import Telemetry
from fincopilot_api.worker.app import make_exchange, make_queue, retry_delay
from fincopilot_api.worker.contracts import InvalidEnvelope, WorkerConfig
from fincopilot_api.worker.store import TerminalFailure, TransientFailure, database

QUEUES = {"delete": "fincopilot.privacy_delete.v1", "export": "fincopilot.privacy_export.v1"}
TASKS = {"delete": "fincopilot.privacy.delete.v1", "export": "fincopilot.privacy.export.v1"}
FAILED = {
    "delete": "fincopilot.privacy_delete.failed.v1",
    "export": "fincopilot.privacy_export.failed.v1",
}


class PrivacyHint(PrivateModel):
    version: Literal[1]
    tenant_id: UUID
    job_id: UUID
    claim_id: UUID
    kind: Literal["delete", "export"]

    @field_validator("version", mode="before")
    @classmethod
    def exact_version(cls, value: object) -> object:
        if type(value) is not int or value != 1:
            raise ValueError("Unsupported privacy hint")
        return value

    @classmethod
    def parse(cls, value: object) -> "PrivacyHint":
        try:
            if (
                not isinstance(value, dict)
                or len(value) != 5
                or len(json.dumps(value, default=str)) > 1024
            ):
                raise InvalidEnvelope()
            return cls.model_validate(value)
        except (ValueError, TypeError):
            raise InvalidEnvelope() from None


def declaration() -> tuple[Any, tuple[Any, ...]]:
    exchange = make_exchange("fincopilot.privacy", type="direct", durable=True)
    queues = []
    for kind, name in QUEUES.items():
        failed = make_exchange(name + ".failed", type="direct", durable=True)
        queues.append(
            make_queue(
                name,
                exchange,
                routing_key=name,
                durable=True,
                queue_arguments={
                    "x-queue-type": "quorum",
                    "x-delivery-limit": 5,
                    "x-dead-letter-exchange": failed.name,
                    "x-dead-letter-routing-key": FAILED[kind],
                },
            )
        )
        queues.append(
            make_queue(
                FAILED[kind],
                failed,
                routing_key=FAILED[kind],
                durable=True,
                queue_arguments={"x-queue-type": "quorum"},
            )
        )
    return exchange, tuple(queues)


def execute_hint(
    config: WorkerConfig,
    control_path: Path,
    hint: PrivacyHint,
    *,
    telemetry: Telemetry | None = None,
) -> str:
    control = load_control(control_path)
    if control.instance_id != config.instance_id:
        raise TerminalFailure("privacy_target_denied")
    engine = database(config)
    try:
        install_worker_guard(engine, control_path, config.instance_id)
        parameters = {
            "principal": config.principal_id,
            "tenant": hint.tenant_id,
            "job": hint.job_id,
            "claim": hint.claim_id,
        }
        with engine.begin() as db:
            if telemetry is not None:
                aggregates = db.scalar(
                    text("SELECT worker.privacy_aggregate(:principal,:tenant)"), parameters
                )
                values = {row["kind"]: row for row in aggregates}
                for kind in ("delete", "export"):
                    row = values.get(kind)
                    telemetry.workload(
                        "privacy_" + kind,
                        int(row["count"]) if row else 0,
                        float(row["oldest"]) if row else None,
                    )
            guard = db.execute(
                text(
                    "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard WHERE singleton"
                )
            ).one()
            if tuple(guard) != (
                "development",
                "synthetic",
                "fincopilot-dev",
                config.instance_id,
            ):
                raise TerminalFailure("privacy_target_denied")
            if hint.kind == "delete":
                value = db.scalar(
                    text("SELECT worker.privacy_erase(:principal,:tenant,:job,:claim)"),
                    parameters,
                )
                return str(value.get("terminal", "continue"))
            value = db.scalar(
                text("SELECT worker.privacy_export_read(:principal,:tenant,:job,:claim)"),
                parameters,
            )
            if not isinstance(value, dict):
                raise TerminalFailure("privacy_result_invalid")
            if "terminal" in value:
                return str(value["terminal"])
            if value["artifact_key_id"] != key_id(control):
                raise TerminalFailure("privacy_key_unavailable")
            rows = value["rows"]
            if not isinstance(rows, list) or len(rows) > 25:
                raise TerminalFailure("privacy_result_invalid")
            payload = bytearray()
            cursor = value["cursor"]
            for row in rows:
                data = row["value"]
                if value["scope"]["kind"] == "business_projection":
                    data = BusinessProjection.model_validate(data).model_dump(mode="json")
                line = canonical(data) + b"\n"
                if len(line) > control.chunk_bytes:
                    return _fail(db, parameters, "limit_exceeded")
                if len(payload) + len(line) > control.chunk_bytes:
                    break
                payload.extend(line)
                cursor = str(row["key"])
            sealed = (
                ArtifactCipher(control.artifact_key.get_secret_value(), control.chunk_bytes).seal(
                    bytes(payload), context_for(value, value["ordinal"])
                )
                if payload
                else None
            )
            # All reads/encryption/CAS share this transaction and its job row
            # lock: duplicate delivery cannot shift encrypted AAD ordinals.
            status = db.scalar(
                text(
                    "SELECT worker.privacy_export_write(:principal,:tenant,:job,:claim,:expected,:cursor,:sealed,:plain,:advance)"
                ),
                {
                    **parameters,
                    "expected": value["revision"],
                    "cursor": cursor,
                    "sealed": sealed,
                    "plain": len(payload) if payload else None,
                    "advance": not rows,
                },
            )
            return str(status)
    except DBAPIError as error:
        state = getattr(error.orig, "sqlstate", None)
        if (
            state is None
            or state.startswith("08")
            or state in {"40001", "40P01", "55P03", "57014", "57P01"}
        ):
            raise TransientFailure("privacy_temporarily_unavailable") from None
        raise TerminalFailure("privacy_scope_denied") from None
    except (PrivacyUnavailable, OSError):
        raise TransientFailure("privacy_storage_unavailable") from None
    finally:
        engine.dispose()


def _fail(db: Any, parameters: Mapping[str, object], reason: str) -> str:
    return str(
        db.scalar(
            text("SELECT worker.privacy_fail(:principal,:tenant,:job,:claim,:reason)"),
            {**parameters, "reason": reason},
        )
    )


def expire_assigned(config: WorkerConfig, control_path: Path) -> int:
    """Fixed registered-principal maintenance; no caller-selected tenant or data."""
    control = load_control(control_path)
    if control.instance_id != config.instance_id:
        raise PrivacyUnavailable()
    engine = database(config)
    try:
        install_worker_guard(engine, control_path, config.instance_id)
        with engine.begin() as db:
            return int(
                db.scalar(
                    text("SELECT worker.privacy_expire_assigned(:principal,25)"),
                    {"principal": config.principal_id},
                )
            )
    finally:
        engine.dispose()


class PrivacyExpiryStep(bootsteps.StartStopStep):  # type: ignore[misc]
    """Existing worker parent timer, also active while the export queue is idle."""

    requires = ("celery.worker.components:Timer",)

    def __init__(self, worker: Any, **kwargs: Any) -> None:
        self.config, self.control_path = worker.app._privacy_expiry
        self.entry: Any = None

    def start(self, worker: Any) -> None:
        self.entry = worker.timer.call_repeatedly(10.0, self.poll)

    def poll(self) -> None:
        try:
            expire_assigned(self.config, self.control_path)
        except Exception:
            # Availability cannot extend logical download expiry; retry on the
            # next bounded maintenance tick, without leaking driver details.
            return

    def stop(self, worker: Any) -> None:
        if self.entry is not None:
            self.entry.cancel()

    terminate = stop


def create_privacy_worker(
    config: WorkerConfig,
    control_path: Path,
    kind: Literal["delete", "export"],
    *,
    telemetry_runtime: bool = False,
) -> Celery:
    if kind not in QUEUES:
        raise ValueError("Unsupported privacy worker")
    control = load_control(control_path)
    if control.instance_id != config.instance_id:
        raise TerminalFailure("privacy_target_denied")
    app = Celery("fincopilot-privacy-" + kind, broker=config.broker_url, backend=None)
    if telemetry_runtime:
        from fincopilot_api.telemetry.worker import attach

        telemetry, app._monitor, app._metrics_owner = attach(app)
    else:
        telemetry = Telemetry("worker")
    app._telemetry = telemetry
    app._privacy_expiry = (config, control_path)
    app.steps["worker"].add(PrivacyExpiryStep)
    exchange, queues = declaration()
    app.conf.update(
        accept_content=["json"],
        task_serializer="json",
        result_serializer="json",
        task_protocol=2,
        task_ignore_result=True,
        task_store_errors_even_if_ignored=False,
        task_default_queue=QUEUES[kind],
        task_default_exchange=exchange.name,
        task_default_routing_key=QUEUES[kind],
        task_create_missing_queues=False,
        task_queues=queues,
        task_routes={TASKS[kind]: {"queue": QUEUES[kind], "routing_key": QUEUES[kind]}},
        task_default_delivery_mode="persistent",
        broker_transport_options={"confirm_publish": True},
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        task_acks_on_failure_or_timeout=False,
        task_soft_time_limit=20,
        task_time_limit=25,
        worker_prefetch_multiplier=1,
        worker_concurrency=1,
        worker_max_tasks_per_child=100,
        worker_max_memory_per_child=180000,
        worker_enable_remote_control=False,
        worker_send_task_events=False,
        task_send_sent_event=False,
        broker_connection_retry_on_startup=True,
        broker_connection_max_retries=3,
        broker_connection_timeout=3,
        worker_hijack_root_logger=False,
        enable_utc=True,
        timezone="UTC",
    )

    @app.task(bind=True, name=TASKS[kind], shared=False, max_retries=3)  # type: ignore[untyped-decorator]
    def consume(task: Any, envelope: object) -> None:
        try:
            hint = PrivacyHint.parse(envelope)
            if hint.kind != kind:
                raise InvalidEnvelope()
        except InvalidEnvelope:
            raise Ignore() from None
        try:
            with span(telemetry, uuid4()):
                result = execute_hint(config, control_path, hint, telemetry=telemetry)
            if result == "deferred":
                # Existing approved Connector cleanup owns token revocation.
                # Preserve escrow; bounded retries then explicit Owner dispatch.
                raise TransientFailure("privacy_cleanup_pending")
            if result in {"continue", "duplicate"}:
                # Publish after committed bounded progress. Lost publish/ACK is
                # recovered through the same durable job and a fenced retry.
                task.apply_async(
                    kwargs={"envelope": hint.model_dump(mode="json")},
                    queue=QUEUES[kind],
                    routing_key=QUEUES[kind],
                    argsrepr="()",
                    kwargsrepr="[privacy hint]",
                    retry=False,
                )
        except TransientFailure:
            if task.request.retries >= 3:
                raise Reject("privacy_unavailable", requeue=False) from None
            raise task.retry(
                exc=TransientFailure("privacy_unavailable"),
                countdown=retry_delay(task.request.retries),
            ) from None
        except Exception:
            raise Reject("privacy_denied", requeue=False) from None

    app.finalize()
    for name in tuple(app.tasks):
        if name != TASKS[kind]:
            app.tasks.unregister(name)
    return app


class PrivacyPublisher:
    def __init__(self, broker: str):
        self.app = Celery("fincopilot-privacy-publisher", broker=broker, backend=None)
        self.exchange, self.queues = declaration()
        self.app.conf.update(
            accept_content=["json"],
            task_serializer="json",
            result_serializer="json",
            task_protocol=2,
            task_ignore_result=True,
            task_create_missing_queues=False,
            task_queues=self.queues,
            task_default_queue=QUEUES["export"],
            task_default_exchange=self.exchange.name,
            task_default_exchange_type="direct",
            task_default_routing_key=QUEUES["export"],
            task_default_delivery_mode="persistent",
            task_routes={
                TASKS[kind]: {
                    "queue": name,
                    "routing_key": name,
                    "exchange": self.exchange.name,
                }
                for kind, name in QUEUES.items()
            },
            broker_transport_options={"confirm_publish": True},
        )

    def _send(self, hint: PrivacyHint) -> None:
        with self.app.connection_for_write(
            connect_timeout=2,
            transport_options={
                "confirm_publish": True,
                "read_timeout": 2,
                "write_timeout": 2,
            },
        ) as connection:
            with connection.channel() as channel:
                for queue in self.queues:
                    queue.bind(channel).declare()
            self.app.send_task(
                TASKS[hint.kind],
                kwargs={"envelope": hint.model_dump(mode="json")},
                argsrepr="()",
                kwargsrepr="[privacy hint]",
                queue=QUEUES[hint.kind],
                routing_key=QUEUES[hint.kind],
                exchange=self.exchange.name,
                delivery_mode=2,
                ignore_result=True,
                retry=False,
                timeout=2,
                confirm_timeout=2,
                connection=connection,
            )

    async def publish(self, hint: PrivacyHint) -> None:
        await asyncio.to_thread(self._send, hint)


def main() -> None:
    import argparse

    from fincopilot_api.telemetry.events import configure_logging

    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", choices=("delete", "export"), required=True)
    args = parser.parse_args()
    configure_logging("worker")
    try:
        config = WorkerConfig(
            os.environ["FINCOPILOT_WORKER_BROKER_URL"],
            os.environ["FINCOPILOT_WORKER_DATABASE_URL"],
            UUID(os.environ["FINCOPILOT_WORKER_PRINCIPAL_ID"]),
            os.environ["FINCOPILOT_WORKER_INSTANCE_ID"],
        )
        app = create_privacy_worker(
            config,
            Path(os.environ["FINCOPILOT_PRIVACY_CONTROL_FILE"]),
            args.kind,
            telemetry_runtime=True,
        )
    except Exception:
        raise SystemExit("Privacy worker configuration unavailable; values suppressed") from None
    app.start(
        [
            "--quiet",
            "worker",
            "--loglevel=WARNING",
            "--queues=" + QUEUES[args.kind],
            "--concurrency=1",
            "--without-gossip",
            "--without-mingle",
            "--without-heartbeat",
        ]
    )


if __name__ == "__main__":
    main()
