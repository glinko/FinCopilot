"""Execute real replay dispatch at an equal external head; no restored DB claim."""

import importlib.util
from contextlib import contextmanager, nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fincopilot_api import privacy_lifecycle as lifecycle
from sqlalchemy import text

ROOT = Path(__file__).resolve().parents[3]
HOOK = "SELECT app.customer_enrollment_restore_quarantine()"


def replay_fixture(monkeypatch, *, failed=False, role="fincopilot_migrator", foreign=False):
    head = SimpleNamespace(seq=7, mac="a" * 64)
    control = SimpleNamespace(instance_id="1" * 32)
    queries, transactions = [], []

    def execute(statement):
        query = str(statement)
        queries.append(query)
        if query == "SELECT data_mode,instance_id FROM infra.environment_guard WHERE singleton":
            row = ("synthetic", "2" * 32 if foreign else control.instance_id)
        elif query == "SELECT seq,mac FROM app.privacy_authority_head()":
            row = SimpleNamespace(seq=head.seq, mac=head.mac)
        elif query == lifecycle.HEAD_QUERY:
            row = (head.seq, head.mac, "synthetic", control.instance_id)
        else:
            assert query in {
                "SELECT app.staff_restore_quarantine()",
                "SELECT app.analytics_restore_quarantine()",
                "SELECT app.platform_management_restore_quarantine()",
                HOOK,
            }
            if failed and query == HOOK:
                raise RuntimeError("Closed quarantine failure")
            row = None
        return SimpleNamespace(one=lambda: row)

    database = SimpleNamespace(scalar=Mock(return_value=role), execute=execute)

    @contextmanager
    def begin():
        try:
            yield database
        except Exception:
            transactions.append("rollback")
            raise
        else:
            transactions.append("commit")

    engine = SimpleNamespace(begin=begin)
    journal = SimpleNamespace(lock=lambda: nullcontext(), verified_locked=lambda: ([], head))
    monkeypatch.setattr(
        lifecycle, "SuppressionJournal", lambda given: journal if given is control else None
    )
    return engine, control, queries, transactions, head


def test_equal_head_replay_always_quarantines_admission_and_preserves_existing_hooks(monkeypatch):
    engine, control, queries, transactions, head = replay_fixture(monkeypatch)
    assert lifecycle.replay_authority(engine, control) == head.seq
    assert transactions == ["commit"]
    assert queries == [
        "SELECT data_mode,instance_id FROM infra.environment_guard WHERE singleton",
        "SELECT seq,mac FROM app.privacy_authority_head()",
        "SELECT app.staff_restore_quarantine()",
        "SELECT app.analytics_restore_quarantine()",
        "SELECT app.platform_management_restore_quarantine()",
        HOOK,
        lifecycle.HEAD_QUERY,
    ]


def test_quarantine_failure_keeps_recovery_failed_and_rolls_back(monkeypatch):
    engine, control, queries, transactions, _ = replay_fixture(monkeypatch, failed=True)
    with pytest.raises(RuntimeError, match="^Closed quarantine failure$"):
        lifecycle.replay_authority(engine, control)
    assert queries[-1] == HOOK and transactions == ["rollback"]


@pytest.mark.parametrize("scope", ["application_role", "foreign_instance"])
def test_untrusted_recovery_cannot_enter_any_quarantine_or_replay(monkeypatch, scope):
    engine, control, queries, transactions, _ = replay_fixture(
        monkeypatch,
        role="fincopilot_app" if scope == "application_role" else "fincopilot_migrator",
        foreign=scope == "foreign_instance",
    )
    with pytest.raises(lifecycle.PrivacyUnavailable):
        lifecycle.replay_authority(engine, control)
    assert queries == ["SELECT data_mode,instance_id FROM infra.environment_guard WHERE singleton"]
    assert transactions == ["rollback"]


def test_forward_migration_executes_literal_sql_and_refuses_destructive_downgrade(monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "customer_enrollment_restore_migration",
        ROOT
        / "apps/api/src/fincopilot_api/migrations/versions/p241_0058_enrollment_restore_fence.py",
    )
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    executed = []
    monkeypatch.setattr(migration.op, "execute", executed.append)
    migration.upgrade()
    assert migration.revision == "p241_0058" and migration.down_revision == "p241_0057"
    assert len(executed) == 6
    assert executed[:3] == [migration.DOCUMENTS, migration.EXPIRE_OLD_DOCUMENTS, migration.FUNCTION]
    assert all(not text(statement).compile().params for statement in executed)
    with pytest.raises(RuntimeError, match="forward repair or protected restore"):
        migration.downgrade()
