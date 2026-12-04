import importlib.util
import json
from pathlib import Path

import pytest
from fincopilot_api.progress import read_snapshot

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location("review_sync", ROOT / "scripts/review-sync.py")
SYNC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SYNC)


def test_progress_uses_actual_manifest_and_no_future_percentages():
    snapshot = SYNC.generate(ROOT)
    assert len(snapshot.phases) == 9 and snapshot.current_phase == 0
    assert snapshot.phases[0].accepted == 13 and snapshot.phases[0].progress == 81.25
    assert all(p.progress is None for p in snapshot.phases[1:])
    raw = snapshot.model_dump_json()
    assert "192.168." not in raw and "postgresql" not in raw
    assert snapshot.changes[0]["status"] == "closed"


def test_reopened_does_not_retain_prior_acceptance_in_progress():
    snapshot = SYNC.generate(ROOT)
    phase = snapshot.phases[0]
    # Reopen an accepted leaf; reopening a prerequisite also invalidates its
    # accepted dependents and is a separate fail-closed reconciliation case.
    latest = next(task for task in phase.tasks if task.id == "P0-11")
    latest.status = "reopened"
    latest.acceptance = None
    phase.accepted = 12
    phase.progress = 75
    snapshot.validate_consistency()
    phase.accepted = 13
    phase.progress = 81.25
    with pytest.raises(ValueError):
        snapshot.validate_consistency()


def test_reopened_prerequisite_rejects_stale_dependent_acceptance():
    snapshot = SYNC.generate(ROOT)
    phase = snapshot.phases[0]
    prerequisite = next(task for task in phase.tasks if task.id == "P0-13")
    prerequisite.status = "reopened"
    prerequisite.acceptance = None
    phase.accepted = 12
    phase.progress = 75
    with pytest.raises(ValueError, match="unaccepted prerequisite"):
        snapshot.validate_consistency()


def test_failed_sync_preserves_last_valid_snapshot_and_shows_staleness(tmp_path):
    SYNC.synchronize(ROOT, tmp_path)
    before = (tmp_path / "progress.json").read_bytes()
    assert read_snapshot(tmp_path)[1] is False
    with pytest.raises(ValueError):
        SYNC.synchronize(tmp_path / "missing-source", tmp_path)
    assert (tmp_path / "progress.json").read_bytes() == before
    assert read_snapshot(tmp_path)[1] is True


def test_missing_acceptance_and_duplicate_dependencies_fail_closed(tmp_path):
    snapshot = SYNC.generate(ROOT)
    snapshot.phases[0].tasks[0].acceptance = None
    with pytest.raises(ValueError):
        snapshot.validate_consistency()
    snapshot = SYNC.generate(ROOT)
    snapshot.phases[0].tasks[0].dependencies = ["P0-07"]
    with pytest.raises(ValueError):
        snapshot.validate_consistency()
    (tmp_path / "progress.json").write_text(json.dumps({"schema_version": 999}))
    with pytest.raises(ValueError):
        read_snapshot(tmp_path)
