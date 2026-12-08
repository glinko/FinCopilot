import hashlib
import json
import logging
import time
from collections.abc import Awaitable, Callable, Coroutine, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import wraps
from typing import TYPE_CHECKING, Any, Literal, ParamSpec, TypeVar
from uuid import UUID, uuid4

if TYPE_CHECKING:
    from fincopilot_api.telemetry.metrics import Telemetry

OPERATIONS = frozenset(
    {
        "request",
        "health",
        "readiness",
        "task",
        "task_publish",
        "identity",
        "collector",
        "internal",
        "webhook",
        "sync",
        "quality",
    }
)
OUTCOMES = frozenset(
    {
        "success",
        "redirect",
        "client_error",
        "server_error",
        "retry",
        "terminal",
        "duplicate",
        "invalid",
        "unknown",
    }
)
CODES = frozenset(
    {
        "ok",
        "internal_event",
        "internal_error",
        "bad_request",
        "unauthorized",
        "forbidden",
        "not_found",
        "method_not_allowed",
        "request_timeout",
        "conflict",
        "payload_too_large",
        "unsupported_media_type",
        "validation_error",
        "rate_limited",
        "feature_unavailable",
        "not_ready",
        "auth_rejected",
        "task_retry",
        "task_terminal",
        "task_invalid",
        "task_duplicate",
        "collector_unavailable",
        "broker_unavailable",
        "worker_ready",
        "worker_stopped",
    }
)


def trace_key(value: UUID) -> str:
    # Opaque linkage, not an authorization token or anonymization of user IDs.
    # Never log caller strings or raw wire correlation IDs from the broker.
    return hashlib.sha256(b"fincopilot-trace-v1:" + value.bytes).hexdigest()[:32]


@dataclass(frozen=True)
class Span:
    telemetry: "Telemetry"
    source_id: UUID
    correlation_id: str
    span_id: str
    request_id: str | None


CURRENT: ContextVar[Span | None] = ContextVar("fincopilot_span", default=None)

P = ParamSpec("P")
R = TypeVar("R")


def measured(
    operation: Literal["webhook", "sync", "quality"],
) -> Callable[[Callable[P, Awaitable[R]]], Callable[P, Coroutine[Any, Any, R]]]:
    """Technical attempts only: no payload, source time, completeness or SLA claim."""

    def decorate(function: Callable[P, Awaitable[R]]) -> Callable[P, Coroutine[Any, Any, R]]:
        @wraps(function)
        async def run(*args: P.args, **kwargs: P.kwargs) -> R:
            parent, started, outcome = CURRENT.get(), time.perf_counter(), "success"
            try:
                return await function(*args, **kwargs)
            except BaseException as error:
                status = getattr(error, "status_code", getattr(error, "status", None))
                outcome = (
                    "client_error"
                    if type(status) is int and 400 <= status < 500
                    else "server_error"
                )
                raise
            finally:
                if parent:
                    parent.telemetry.observe(operation, outcome, time.perf_counter() - started)

        return run

    return decorate


@contextmanager
def span(
    telemetry: "Telemetry", correlation: UUID, request_id: UUID | None = None
) -> Iterator[Span]:
    value = Span(
        telemetry,
        correlation,
        trace_key(correlation),
        uuid4().hex,
        str(request_id) if request_id is not None else None,
    )
    token = CURRENT.set(value)
    try:
        yield value
    finally:
        CURRENT.reset(token)


@dataclass(frozen=True)
class _Event:
    service: Literal["api", "worker"]
    operation: str
    code: str
    outcome: str
    correlation_id: str | None
    request_id: str | None
    span_id: str | None


def emit(
    service: Literal["api", "worker"],
    operation: str,
    code: str = "ok",
    outcome: str = "success",
    severity: int = logging.INFO,
) -> None:
    context = CURRENT.get()
    event = _Event(
        service,
        operation if operation in OPERATIONS else "internal",
        code if code in CODES else "internal_event",
        outcome if outcome in OUTCOMES else "unknown",
        context.correlation_id if context else None,
        context.request_id if context else None,
        context.span_id if context else None,
    )
    logging.getLogger("fincopilot.telemetry").log(
        severity, "telemetry", extra={"_fincopilot_event": event}
    )


def emit_current(
    operation: str, code: str, outcome: str = "client_error", severity: int = logging.WARNING
) -> None:
    current = CURRENT.get()
    emit(current.telemetry.service if current else "api", operation, code, outcome, severity)


class SafeJsonFormatter(logging.Formatter):
    def __init__(self, service: Literal["api", "worker"]):
        super().__init__()
        self.service = service

    def format(self, record: logging.LogRecord) -> str:
        event = getattr(record, "_fincopilot_event", None)
        if not isinstance(event, _Event):
            # Do not call getMessage/formatException; messages, args, names, URLs,
            # headers, arbitrary extras and tracebacks from libraries are untrusted.
            event = _Event(self.service, "internal", "internal_event", "unknown", None, None, None)
        severity = (
            record.levelname
            if record.levelname in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
            else "WARNING"
        )
        return json.dumps(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "service": event.service,
                "severity": severity,
                "operation": event.operation,
                "error_code": event.code,
                "outcome": event.outcome,
                "request_id": event.request_id,
                "correlation_id": event.correlation_id,
                "span_id": event.span_id,
            },
            separators=(",", ":"),
        )


class SafeFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return (
            isinstance(getattr(record, "_fincopilot_event", None), _Event)
            or record.levelno >= logging.WARNING
        )


def configure_logging(service: Literal["api", "worker"]) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(SafeJsonFormatter(service))
    handler.addFilter(SafeFilter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)
