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
    assert len(snapshot.phases) == 9 and snapshot.current_phase == 1
    assert (
        snapshot.checkpoint
        == json.loads((ROOT / "docs/product/progress-public.json").read_text(encoding="utf-8"))[
            "development"
        ]["checkpoint"]
    )
    assert snapshot.phases[1].status == "in_progress"
    assert snapshot.phases[1].mandatory is None and not snapshot.phases[1].tasks
    assert snapshot.phases[0].accepted == 16 and snapshot.phases[0].progress == 100
    assert all(p.progress is None for p in snapshot.phases[1:])
    raw = snapshot.model_dump_json()
    assert "192.168." not in raw and "postgresql" not in raw
    assert snapshot.changes[0]["status"] == "closed"


@pytest.mark.parametrize(
    "position",
    [
        {"current_phase": True, "checkpoint": "P1-12"},
        {"current_phase": 8, "checkpoint": "P1-12"},
        {"current_phase": 1, "checkpoint": "P1-26"},
        {"current_phase": 0, "checkpoint": "P1-12"},
        {"current_phase": 1, "checkpoint": "P1-99"},
    ],
)
def test_development_position_rejects_unstarted_phase_or_unaccepted_checkpoint(position):
    public = json.loads((ROOT / "docs/product/progress-public.json").read_text())
    public["development"] = position
    with pytest.raises(ValueError):
        SYNC.development_position(ROOT, public)


def test_development_position_requires_checkpoint_acceptance():
    public = json.loads((ROOT / "docs/product/progress-public.json").read_text())
    public["acceptance"][public["development"]["checkpoint"]]["accepted"] = False
    with pytest.raises(ValueError):
        SYNC.development_position(ROOT, public)


def test_reopened_does_not_retain_prior_acceptance_in_progress():
    snapshot = SYNC.generate(ROOT)
    phase = snapshot.phases[0]
    # Reopening removes this task from the accepted count.
    latest = next(task for task in phase.tasks if task.id == "P0-14")
    latest.status = "reopened"
    latest.acceptance = None
    phase.status = "in_progress"
    phase.accepted = 15
    phase.progress = 93.75
    snapshot.validate_consistency()
    phase.accepted = 16
    phase.progress = 100
    with pytest.raises(ValueError):
        snapshot.validate_consistency()


def test_reopened_recommended_predecessor_preserves_independent_acceptance():
    snapshot = SYNC.generate(ROOT)
    phase = snapshot.phases[0]
    prerequisite = next(task for task in phase.tasks if task.id == "P0-13")
    prerequisite.status = "reopened"
    prerequisite.acceptance = None
    phase.status = "in_progress"
    phase.accepted = 15
    phase.progress = 93.75
    snapshot.validate_consistency()
    assert next(t for t in phase.tasks if t.id == "P0-14").acceptance.accepted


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
