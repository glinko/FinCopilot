"""Real restricted PostgreSQL transactions against independent POSIX authority.

Head rollback here is a focused transaction admission test. The separate full
dump/restore lifecycle check is required to establish restore replay behavior.
"""

import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fincopilot_api.privacy_storage import (
    ZERO,
    PrivacyControl,
    PrivacyUnavailable,
    SuppressionIntent,
    SuppressionJournal,
    canonical,
)
from fincopilot_api.settings import load_settings
from fincopilot_api.worker import store
from fincopilot_api.worker.contracts import WorkerConfig
from sqlalchemy import event, text
from sqlalchemy.exc import DBAPIError

pytestmark = pytest.mark.integration


@pytest.fixture
def authority(tmp_path, migration_engine, monkeypatch):
    instance = load_settings().instance_id
    journal_directory, head_directory = tmp_path / "journal", tmp_path / "authority"
    journal_directory.mkdir(mode=0o700)
    head_directory.mkdir(mode=0o700)
    control = PrivacyControl(
        instance_id=instance,
        artifact_key=secrets.token_hex(32),
        journal_key=secrets.token_hex(32),
        journal_path=journal_directory / "intents.jsonl",
        head_path=head_directory / "head.json",
        proof_seconds=60,
        artifact_seconds=300,
        chunk_bytes=1024,
        max_artifact_bytes=2048,
    )
    path = tmp_path / "control.json"
    value = control.model_dump(mode="json")
    value["artifact_key"] = control.artifact_key.get_secret_value()
    value["journal_key"] = control.journal_key.get_secret_value()
    path.write_bytes(canonical(value))
    path.chmod(0o600)
    journal = SuppressionJournal(control)
    journal.initialize_for_operator()
    with migration_engine.begin() as database:
        original = database.execute(text("SELECT seq,mac FROM app.privacy_authority")).one()
        database.execute(text("UPDATE app.privacy_authority SET seq=0,mac=:mac"), {"mac": ZERO})
    url = os.environ.get("FINCOPILOT_SCENARIO_WORKER_DATABASE_URL") or os.environ.get(
        "FINCOPILOT_WORKER_DATABASE_URL"
    )
    assert url, "Actual restricted worker DB URL required"
    config = WorkerConfig(
        "amqp://fincopilot:" + secrets.token_hex(32) + "@localhost:5672/fincopilot_demo",
        url,
        uuid4(),
        instance,
    )
    monkeypatch.setenv("FINCOPILOT_PRIVACY_CONTROL_FILE", str(path))
    engine = store.database(config)
    try:
        yield engine, journal, migration_engine
    finally:
        engine.dispose()
        with migration_engine.begin() as database:
            database.execute(
                text("UPDATE app.privacy_authority SET seq=:seq,mac=:mac"),
                {"seq": original.seq, "mac": original.mac},
            )


def append(journal):
    return journal.append(
        SuppressionIntent(
            operation_id=uuid4(),
            tenant_id=uuid4(),
            actor_id=uuid4(),
            workspace_id=uuid4(),
            kind="delete",
            consent_id=None,
        )
    )


def test_native_worker_lock_spans_commit_and_release_after_checkin(authority):
    engine, journal, _ = authority
    seen = []

    @event.listens_for(engine, "commit")
    def committing(connection):
        def outsider():
            with pytest.raises(PrivacyUnavailable):
                with journal.lock():
                    pytest.fail("Authority lock was released before actual commit")

        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(outsider).result(timeout=2)
        seen.append(True)

    with engine.begin() as database:
        assert database.scalar(text("SELECT current_user")) == "fincopilot_worker"
    assert seen == [True]
    assert journal.verified()[1].seq == 0


def test_existing_engine_denies_new_unacknowledged_suppression_before_statement(authority):
    engine, journal, _ = authority
    with engine.begin() as database:
        assert database.scalar(text("SELECT 1")) == 1
    append(journal)
    with pytest.raises(store.TransientFailure, match="^privacy_authority_unavailable$"):
        with engine.begin() as database:
            database.execute(text("SELECT 1"))
    assert journal.verified()[1].seq == 1  # No leaked lock on the denied path.


def test_old_database_watermark_denies_existing_worker_after_previously_valid_head(authority):
    engine, journal, migration_engine = authority
    entry = append(journal)
    with migration_engine.begin() as database:
        database.execute(
            text("UPDATE app.privacy_authority SET seq=:seq,mac=:mac"),
            {"seq": entry.seq, "mac": entry.mac},
        )
    with engine.begin() as database:
        assert database.scalar(text("SELECT 1")) == 1
    # Isolated operator fixture simulates only the old financial DB watermark.
    with migration_engine.begin() as database:
        database.execute(text("UPDATE app.privacy_authority SET seq=0,mac=:mac"), {"mac": ZERO})
    with pytest.raises(store.TransientFailure, match="^privacy_authority_unavailable$"):
        with engine.begin() as database:
            database.execute(text("SELECT 1"))
    assert journal.verified()[1].seq == 1


def test_generic_worker_cannot_acknowledge_or_read_private_suppression_state(authority):
    engine, journal, _ = authority
    for statement in (
        "SELECT * FROM app.privacy_authority",
        "UPDATE app.privacy_authority SET seq=0",
        "SELECT * FROM app.privacy_intents",
    ):
        with pytest.raises(DBAPIError) as error:
            with engine.begin() as database:
                database.execute(text(statement))
        assert error.value.orig.sqlstate == "42501"
    assert journal.verified()[1].seq == 0
