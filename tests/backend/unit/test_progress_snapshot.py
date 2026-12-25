import importlib.util
import json
from pathlib import Path

import pytest
import yaml
from fincopilot_api.progress import read_snapshot

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location("review_sync", ROOT / "scripts/review-sync.py")
SYNC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SYNC)


def test_source_fingerprint_preserves_png_bytes_and_text_checkout_equivalence():
    png = ROOT / "docs/design/modern/reference/assets/present.png"
    original = png.read_bytes()
    assert original.startswith(b"\x89PNG\r\n\x1a\n")
    assert SYNC.canonical_source_bytes(original) == original
    assert SYNC.canonical_source_bytes(b"title\r\nbody\r\n") == b"title\nbody\n"
    assert SYNC.canonical_source_bytes(b"title\nbody\n") == b"title\nbody\n"


def test_progress_uses_actual_manifest_and_no_future_percentages():
    snapshot = SYNC.generate(ROOT)
    assert len(snapshot.phases) == 9 and snapshot.current_phase == 2
    assert (
        snapshot.checkpoint
        == json.loads((ROOT / "docs/product/progress-public.json").read_text(encoding="utf-8"))[
            "development"
        ]["checkpoint"]
    )
    assert snapshot.phases[1].status == "completed"
    phase = snapshot.phases[1]
    manifest = yaml.safe_load(
        (ROOT / "docs/implementation/phase-01/implementation.yaml").read_text()
    )
    assert [t.id for t in phase.tasks] == [t["id"] for t in manifest["tasks"]]
    assert phase.mandatory is None and phase.progress is None
    assert phase.accepted == sum(t["status"] == "completed" for t in manifest["tasks"])
    assert phase.accepted > 0
    assert all(
        t.acceptance and t.acceptance.accepted for t in phase.tasks if t.status == "completed"
    )
    assert snapshot.phases[0].accepted == 16 and snapshot.phases[0].progress == 100
    assert all(p.progress is None for p in snapshot.phases[1:])
    raw = snapshot.model_dump_json()
    assert "192.168." not in raw and "postgresql" not in raw
    assert snapshot.changes[0]["status"] == "closed"


def test_phase02_execution_tracks_only_verified_step_without_counting():
    snapshot = SYNC.generate(ROOT)
    manifest = yaml.safe_load(
        (ROOT / "docs/implementation/phase-02/implementation.yaml").read_text()
    )
    phase = snapshot.phases[2]
    assert [task.id for task in phase.tasks] == [task["id"] for task in manifest["tasks"]]
    assert len(phase.tasks) == 52
    expected_status = manifest["tasks"][0]["status"]
    assert expected_status in {"in_progress", "completed"}
    assert phase.status == "in_progress"
    assert phase.accepted == sum(task["status"] == "completed" for task in manifest["tasks"])
    assert phase.mandatory is None and phase.progress is None
    assert phase.tasks[0].id == "P2-01" and phase.tasks[0].status == expected_status
    if expected_status == "completed":
        assert phase.tasks[0].acceptance.accepted
    else:
        assert phase.tasks[0].acceptance is None
    assert [task.status for task in phase.tasks] == [task["status"] for task in manifest["tasks"]]
    assert all(task.acceptance is None for task in phase.tasks if task.status != "completed")
    assert snapshot.current_phase == 2
    checkpoint = json.loads(
        (ROOT / "docs/product/progress-public.json").read_text(encoding="utf-8")
    )["development"]["checkpoint"]
    assert snapshot.checkpoint == checkpoint
    if checkpoint.startswith("P2-"):
        current = next(task for task in phase.tasks if task.id == checkpoint)
        assert current.status == "completed" and current.acceptance.accepted
    else:
        assert expected_status != "completed" and checkpoint == "P1-26"
    assert next(task for task in phase.tasks if task.id == "P2-01").dependencies == ["P1-26"]
    assert phase.tasks[-1].id == "P2-52"
    plaid = next(task for task in phase.tasks if task.id == "P2-25")
    assert plaid.title == "Plaid Sandbox integration"
    assert "P2-25" in next(t for t in phase.tasks if t.id == "P2-23").dependencies
    assert [task.id for task in phase.tasks] == [f"P2-{i:02}" for i in range(1, 53)]
    assert "P2-51" in next(t for t in phase.tasks if t.id == "P2-23").dependencies
    assert "contracts" in next(t for t in phase.tasks if t.id == "P2-38").title
    assert "internal" in next(t for t in phase.tasks if t.id == "P2-45").description
    assert any("MODERN" in task.title for task in phase.tasks)
    assert any("Finicity" in task.title for task in phase.tasks)


def test_phase02_task_visibility_cannot_fabricate_a_completion_percentage():
    snapshot = SYNC.generate(ROOT)
    phase = snapshot.phases[2]
    phase.progress = 0.0
    with pytest.raises(ValueError):
        snapshot.validate_consistency()
    phase.progress = None
    # Fabricate a completion without relying on any live task being pending.
    task = phase.tasks[-1]
    if task.status == "completed":
        phase.accepted -= 1
    task.status = "completed"
    task.acceptance = None
    with pytest.raises(ValueError, match="Missing verified completion evidence"):
        snapshot.validate_consistency()


def test_visible_future_pack_does_not_start_or_accept_it(monkeypatch):
    manifest_path = ROOT / "docs/implementation/phase-02/implementation.yaml"
    public_path = ROOT / "docs/product/progress-public.json"
    manifest = yaml.safe_load(manifest_path.read_text())
    manifest["status"] = "pending"
    for task in manifest["tasks"]:
        task["status"] = "pending"
    public = json.loads(public_path.read_text())
    public["development"] = {"current_phase": 1, "checkpoint": "P1-26"}
    original = Path.read_text

    def read(path, *args, **kwargs):
        if path == manifest_path:
            return yaml.safe_dump(manifest)
        if path == public_path:
            return json.dumps(public)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)
    snapshot = SYNC.generate(ROOT)
    phase = snapshot.phases[2]
    assert snapshot.current_phase == 1
    assert phase.status == "not_started" and phase.accepted == 0
    assert phase.mandatory is None and phase.progress is None
    assert len(phase.tasks) == 52
    assert all(task.status == "pending" and task.acceptance is None for task in phase.tasks)


def test_verified_first_step_advances_checkpoint_without_accepting_phase_or_denominator(
    monkeypatch,
):
    manifest_path = ROOT / "docs/implementation/phase-02/implementation.yaml"
    public_path = ROOT / "docs/product/progress-public.json"
    manifest = yaml.safe_load(manifest_path.read_text())
    for task in manifest["tasks"]:
        task["status"] = "pending"
    manifest["tasks"][0]["status"] = "completed"
    public = json.loads(public_path.read_text())
    public["acceptance"]["P2-01"] = {
        "accepted": True,
        "evidence": "synthetic-verified-step-fixture",
        "revision": public["acceptance"]["P1-26"]["revision"],
    }
    public["development"] = {"current_phase": 2, "checkpoint": "P2-01"}
    original = Path.read_text

    def read(path, *args, **kwargs):
        if path == manifest_path:
            return yaml.safe_dump(manifest)
        if path == public_path:
            return json.dumps(public)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)
    snapshot = SYNC.generate(ROOT)
    phase = snapshot.phases[2]
    assert snapshot.current_phase == 2 and snapshot.checkpoint == "P2-01"
    assert phase.status == "in_progress" and phase.accepted == 1
    assert phase.mandatory is None and phase.progress is None
    assert all(task.status == "pending" and task.acceptance is None for task in phase.tasks[1:])


@pytest.mark.parametrize("mutation", ["phase_not_closed", "closure_reopened"])
def test_uncounted_phase_requires_recorded_closure_and_all_accepted_steps(monkeypatch, mutation):
    path = ROOT / "docs/implementation/phase-01/implementation.yaml"
    manifest = yaml.safe_load(path.read_text())
    public_path = ROOT / "docs/product/progress-public.json"
    public = json.loads(public_path.read_text())
    public["development"] = {"current_phase": 2, "checkpoint": "P1-26"}
    if mutation == "phase_not_closed":
        manifest["status"] = "in_progress"
    else:
        next(task for task in manifest["tasks"] if task["id"] == "P1-26")["status"] = "reopened"
    original = Path.read_text

    def read(candidate, *args, **kwargs):
        if candidate == path:
            return yaml.safe_dump(manifest)
        if candidate == public_path:
            return json.dumps(public)
        return original(candidate, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)
    if mutation == "closure_reopened":
        # A reopened checkpoint must fail closed. Use the prior still-accepted
        # checkpoint only to inspect the resulting incomplete phase display.
        with pytest.raises(ValueError, match="Checkpoint has not completed"):
            SYNC.generate(ROOT)
        public["development"]["checkpoint"] = "P1-25"
    phase = SYNC.generate(ROOT).phases[1]
    assert phase.status == "in_progress"
    assert phase.accepted == (26 if mutation == "phase_not_closed" else 25)
    assert phase.mandatory is None and phase.progress is None
    if mutation == "closure_reopened":
        assert next(task for task in phase.tasks if task.id == "P1-26").acceptance is None


@pytest.mark.parametrize("field,value", [("progress", 53.85), ("accepted", 0), ("mandatory", 26)])
def test_visible_tasks_do_not_approve_a_denominator_or_fabricate_progress(field, value):
    snapshot = SYNC.generate(ROOT)
    setattr(snapshot.phases[1], field, value)
    with pytest.raises(ValueError):
        snapshot.validate_consistency()


def test_visible_phase_reopened_step_loses_checkmark_without_a_percentage():
    snapshot = SYNC.generate(ROOT)
    phase = snapshot.phases[1]
    task = next(t for t in phase.tasks if t.status == "completed")
    task.status = "reopened"
    task.acceptance = None
    phase.accepted -= 1
    snapshot.validate_consistency()
    assert phase.progress is None and phase.mandatory is None
    task.status = "completed"
    with pytest.raises(ValueError):
        snapshot.validate_consistency()


@pytest.mark.parametrize("inventory", [[0, 1, 1], [0, True], [1], [0, 9], "0,1", [0, 2]])
def test_invalid_or_missing_visible_phase_inventory_fails_closed(monkeypatch, inventory):
    public = json.loads((ROOT / "docs/product/progress-public.json").read_text())
    public["public_task_phases"] = inventory
    original = Path.read_text

    def read(path, *args, **kwargs):
        if path == ROOT / "docs/product/progress-public.json":
            return json.dumps(public)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)
    with pytest.raises(ValueError):
        SYNC.generate(ROOT)


def test_legacy_public_inventory_keeps_future_tasks_hidden(monkeypatch):
    public = json.loads((ROOT / "docs/product/progress-public.json").read_text())
    public.pop("public_task_phases")
    original = Path.read_text

    def read(path, *args, **kwargs):
        if path == ROOT / "docs/product/progress-public.json":
            return json.dumps(public)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)
    snapshot = SYNC.generate(ROOT)
    assert snapshot.phases[1].tasks == []
    assert snapshot.phases[1].progress is None


@pytest.mark.parametrize(
    "position",
    [
        {"current_phase": True, "checkpoint": "P1-12"},
        {"current_phase": 8, "checkpoint": "P1-12"},
        {"current_phase": 2, "checkpoint": "P2-02"},
        {"current_phase": 0, "checkpoint": "P1-12"},
        {"current_phase": 1, "checkpoint": "P1-99"},
    ],
)
def test_development_position_rejects_unstarted_phase_or_unaccepted_checkpoint(position):
    public = json.loads((ROOT / "docs/product/progress-public.json").read_text())
    public["development"] = position
    if position == {"current_phase": 2, "checkpoint": "P2-02"}:
        # Keep an explicitly unaccepted fixture after the real step has closed.
        public["acceptance"].pop("P2-02", None)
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
