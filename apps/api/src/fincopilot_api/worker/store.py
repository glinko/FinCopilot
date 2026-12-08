"""Each delivery owns a fresh DB transaction; no global tenant session/GUC."""

import os
from pathlib import Path

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import DBAPIError

from fincopilot_api.worker.contracts import Envelope, WorkerConfig


class TransientFailure(Exception):
    pass


class TerminalFailure(Exception):
    pass


def database(config: WorkerConfig) -> Engine:
    engine = create_engine(
        config.database_url,
        pool_size=1,
        max_overflow=0,
        pool_pre_ping=True,
        pool_timeout=1,
        hide_parameters=True,
        connect_args={
            "connect_timeout": 2,
            "options": "-c timezone=UTC -c statement_timeout=3000 -c lock_timeout=1000 -c idle_in_transaction_session_timeout=5000",
        },
    )
    if control_path := os.environ.get("FINCOPILOT_PRIVACY_CONTROL_FILE"):
        from fincopilot_api.privacy_worker_guard import install_worker_guard

        install_worker_guard(engine, Path(control_path), config.instance_id)
    return engine


def execute(config: WorkerConfig, envelope: Envelope, failure: str | None = None) -> str:
    engine = database(config)
    try:
        with engine.begin() as db:
            guard = db.execute(
                text(
                    "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                )
            ).one()
            if tuple(guard) != ("development", "synthetic", "fincopilot-dev", config.instance_id):
                raise TerminalFailure("target_denied")
            parameters = {
                "principal": config.principal_id,
                "tenant": envelope.tenant_id,
                "scope": envelope.scope_ref,
                "operation": envelope.operation_id,
                "version": envelope.scope_version,
                "correlation": envelope.correlation_id,
            }
            if failure is not None:
                if failure not in {"terminal", "retry_exhausted"}:
                    raise TerminalFailure("invalid_failure")
                db.execute(
                    text(
                        "SELECT worker.record_failure(:principal,:tenant,:scope,:operation,:version,:correlation,:code)"
                    ),
                    {**parameters, "code": failure},
                )
                return "failed"
            result = db.execute(
                text(
                    "SELECT worker.run_demo(:principal,:tenant,:scope,:operation,:version,:correlation)"
                ),
                parameters,
            ).scalar_one()
            if result not in {"completed", "duplicate"}:
                raise TerminalFailure("invalid_result")
            return str(result)
    except DBAPIError as error:
        state = getattr(error.orig, "sqlstate", None)
        if (
            state is None
            or state.startswith("08")
            or state in {"40001", "40P01", "55P03", "57014", "57P01"}
        ):
            raise TransientFailure("temporarily_unavailable") from None
        raise TerminalFailure("scope_or_operation_denied") from None
    finally:
        engine.dispose()
