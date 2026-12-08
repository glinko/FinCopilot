"""Hold independent suppression authority through each financial DB transaction.

Engine commit/rollback events precede the DBAPI operation, so they cannot safely
release the lock. Pool checkin follows rollback/reset and releases it instead.
Workers use scoped connections, never detach connections from this engine.
"""

from contextlib import AbstractContextManager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, event

from fincopilot_api.privacy_storage import (
    PrivacyControl,
    PrivacyUnavailable,
    SuppressionJournal,
    load_control,
)

_KEY = "fincopilot_privacy_transaction_authority"
_OPTION = "fincopilot_privacy_guard_configuration"
_HEAD = (
    "SELECT p.seq,p.mac,g.environment,g.data_mode,g.project,g.instance_id "
    "FROM app.privacy_authority_head() p CROSS JOIN infra.environment_guard g WHERE g.singleton"
)


@dataclass(repr=False)
class _Authority:
    control: PrivacyControl
    lock: AbstractContextManager[None]


def _head_matches(connection: Any, journal: SuppressionJournal, instance_id: str) -> bool:
    _, head = journal.verified_locked()
    # Raw DBAPI access avoids recursive SQLAlchemy autobegin from the begin event.
    with connection.cursor() as cursor:
        cursor.execute(_HEAD)
        rows = cursor.fetchmany(2)
    return len(rows) == 1 and tuple(rows[0]) == (
        head.seq,
        head.mac,
        "development",
        "synthetic",
        "fincopilot-dev",
        instance_id,
    )


def install_worker_guard(engine: Engine, control_path: Path, instance_id: str) -> None:
    _install(engine, control_path, instance_id, api=False, wait_seconds=0)


def install_api_guard(
    engine: Engine, control_path: Path, instance_id: str, wait_seconds: float = 2.0
) -> None:
    if not 0 < wait_seconds <= 5:
        raise PrivacyUnavailable()
    _install(engine, control_path, instance_id, api=True, wait_seconds=wait_seconds)


def _install(
    engine: Engine, control_path: Path, instance_id: str, *, api: bool, wait_seconds: float
) -> None:
    configuration = (str(control_path), instance_id, api, wait_seconds)
    existing = engine.get_execution_options().get(_OPTION)
    if existing is not None:
        if existing != configuration:
            raise PrivacyUnavailable()
        return
    engine.update_execution_options(**{_OPTION: configuration})

    @event.listens_for(engine, "begin")
    def begin(connection: Any) -> None:
        from fincopilot_api.privacy_admission import FINANCIAL_REQUEST
        from fincopilot_api.worker.store import TransientFailure

        if api and not FINANCIAL_REQUEST.get():
            return

        authority: _Authority | None = connection.info.get(_KEY)
        held = authority.lock if authority is not None else None
        acquired = False
        try:
            control = load_control(control_path)
            if control.instance_id != instance_id:
                raise PrivacyUnavailable()
            if authority is not None and authority.control != control:
                raise PrivacyUnavailable()
            journal = SuppressionJournal(control)
            if held is None:
                adapted = connection.connection.dbapi_connection
                if api and hasattr(adapted, "run_async"):
                    # SQLAlchemy's documented async-event bridge keeps the
                    # owning Task while waiting for another short transaction.
                    held = adapted.run_async(
                        lambda raw: journal.acquire_async(wait_seconds=wait_seconds)
                    )
                else:
                    held = journal.lock()
                    held.__enter__()
                acquired = True
            if not _head_matches(connection.connection.dbapi_connection, journal, instance_id):
                raise PrivacyUnavailable()
            connection.info[_KEY] = _Authority(control, held)
        except BaseException as error:
            # A failed check never returns a transaction with unverified authority.
            try:
                connection.connection.dbapi_connection.rollback()
            except BaseException:
                pass
            finally:
                if acquired and held is not None:
                    held.__exit__(None, None, None)
            if not isinstance(error, Exception):
                raise
            if api:
                raise PrivacyUnavailable() from None
            raise TransientFailure("privacy_authority_unavailable") from None

    @event.listens_for(engine.pool, "checkin")
    def checkin(dbapi_connection: Any, record: Any) -> None:
        authority = record.info.pop(_KEY, None)
        if authority is not None:
            authority.lock.__exit__(None, None, None)
