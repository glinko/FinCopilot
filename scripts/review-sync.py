#!/usr/bin/env python3
"""Operator-only export. Publish only explicit customer projection; no runtime GitHub token."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import yaml
from fincopilot_api.progress import Acceptance, ProgressSnapshot


def canonical_source_bytes(data: bytes) -> bytes:
    """Normalize text checkout endings without corrupting binary reference assets."""
    return data if b"\0" in data else data.replace(b"\r\n", b"\n")


def development_position(root: Path, public: dict) -> tuple[int, str] | None:
    """Current approved work is independent of a published counting denominator."""
    position = public.get("development")
    if position is None:
        return None  # Preserve compatibility with older accepted source trees.
    if not isinstance(position, dict) or set(position) != {"current_phase", "checkpoint"}:
        raise ValueError("Invalid development position")
    phase, checkpoint = position["current_phase"], position["checkpoint"]
    if (
        type(phase) is not int
        or phase not in range(9)
        or not isinstance(checkpoint, str)
        or not re.fullmatch(r"P[0-8]-[0-9]{2}", checkpoint)
        or int(checkpoint[1]) > phase
    ):
        raise ValueError("Invalid development position")
    base = root / f"docs/implementation/phase-{phase:02}"
    manifest = base / "implementation.yaml"
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError("Missing current implementation phase")
    data = yaml.safe_load(manifest.read_text())
    if (
        data.get("schema_version") != 1
        or data.get("phase") != phase
        or data.get("status") not in {"in_progress", "completed"}
    ):
        raise ValueError("Current phase has not started")
    checkpoint_base = root / f"docs/implementation/phase-{int(checkpoint[1]):02}"
    checkpoint_manifest = checkpoint_base / "implementation.yaml"
    if checkpoint_manifest.is_symlink() or not checkpoint_manifest.is_file():
        raise ValueError("Missing checkpoint manifest")
    checkpoint_data = yaml.safe_load(checkpoint_manifest.read_text())
    if checkpoint_data.get("schema_version") != 1 or checkpoint_data.get("phase") != int(
        checkpoint[1]
    ):
        raise ValueError("Invalid checkpoint manifest")
    matches = [t for t in checkpoint_data["tasks"] if t["id"] == checkpoint]
    if len(matches) != 1 or matches[0]["status"] != "completed":
        raise ValueError("Checkpoint has not completed")
    acceptance = Acceptance.model_validate(public["acceptance"].get(checkpoint))
    report = checkpoint_base / matches[0]["report"]
    if (
        not acceptance.accepted
        or report.is_symlink()
        or not report.resolve().is_relative_to(root.resolve())
        or not report.is_file()
    ):
        raise ValueError("Missing checkpoint acceptance evidence")
    return phase, checkpoint


def generate(root: Path, source_commit: str | None = None) -> ProgressSnapshot:
    public = json.loads((root / "docs/product/progress-public.json").read_text())
    public_phases = public.get("public_pack_phases", [0])
    task_phases = public.get("public_task_phases", public_phases)
    for label, inventory in (("approved public pack", public_phases), ("public task", task_phases)):
        if (
            not isinstance(inventory, list)
            or any(type(n) is not int or n not in range(9) for n in inventory)
            or len(set(inventory)) != len(inventory)
            or 0 not in inventory
        ):
            raise ValueError(f"Invalid {label} inventory")
    if not set(public_phases).issubset(task_phases):
        raise ValueError("Approved packs must have visible tasks")
    source = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root
    )
    names = sorted(set(n.decode() for n in source.split(b"\0") if n))
    manifest = {}
    git_blobs = {}
    for name in names:
        p = root / name
        if (
            p.is_symlink()
            or not p.is_file()
            or (p.name.startswith(".env") and p.name != ".env.example")
        ):
            raise ValueError("Unsafe source export")
        data = canonical_source_bytes(p.read_bytes())
        manifest[name] = hashlib.sha256(data).hexdigest()
        git_blobs[name] = hashlib.sha1(
            b"blob " + str(len(data)).encode() + b"\0" + data, usedforsecurity=False
        ).hexdigest()
    digest = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()
    commit = (
        source_commit
        or subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    )
    if not re.fullmatch("[a-f0-9]{40}", commit):
        raise ValueError("Invalid source revision")
    tree = subprocess.check_output(["git", "ls-tree", "-r", "-z", commit], cwd=root)
    expected = {}
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, kind, identifier = metadata.decode().split()
        if mode not in {"100644", "100755"} or kind != "blob":
            raise ValueError("Unsafe release tree")
        expected[name.decode()] = identifier
    committed = expected == git_blobs
    if source_commit is not None and not committed:
        raise ValueError("Selected release commit does not match current source")
    rows = re.findall(
        r"^\| ([0-8]) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \|",
        (root / "ROADMAP.md").read_text(),
        re.M,
    )
    if len(rows) != 9:
        raise ValueError("Roadmap phase inventory changed; reconcile exporter")
    position = development_position(root, public)
    phases = []
    checkpoint = "No accepted implementation"
    current = None
    for number, title, deps, readiness, pack in rows:
        n = int(number)
        tasks = []
        declared_complete = False
        base = root / f"docs/implementation/phase-{n:02}"
        spec = base / "implementation.yaml"
        # Display approval is separate from approval of a counting denominator.
        counted = n in public_phases
        if n in task_phases:
            if spec.is_symlink() or not spec.is_file():
                raise ValueError("Missing public task manifest")
            data = yaml.safe_load(spec.read_text())
            if data["schema_version"] != 1 or data["phase"] != n:
                raise ValueError("Unsupported manifest")
            declared_complete = data.get("status") == "completed"
            for t in data["tasks"]:
                if counted and t.get("mandatory", True) is not True:
                    raise ValueError("Reconcile optional-task counting before publishing this pack")
                # Include only reviewed public fields, not any raw report text/path.
                if not (base / t["specification"]).resolve().is_relative_to(root.resolve()):
                    raise ValueError("Unsafe specification path")
                if not (base / t["specification"]).is_file():
                    raise ValueError("Missing task specification")
                acceptance = public["acceptance"].get(t["id"])
                if t["status"] == "completed":
                    report = base / t["report"]
                    if report.is_symlink() or not report.resolve().is_relative_to(root.resolve()):
                        raise ValueError("Unsafe accepted report path")
                    if not acceptance or not acceptance["accepted"] or not report.is_file():
                        raise ValueError("Missing accepted report evidence")
                    checkpoint = t["id"]
                tasks.append(
                    {
                        "id": t["id"],
                        "title": t["name"],
                        "description": public["task_descriptions"][t["id"]],
                        "status": t["status"],
                        "dependencies": t["dependencies"],
                        "acceptance": acceptance if t["status"] == "completed" else None,
                        "report_summary": public["report_summaries"].get(
                            t["id"],
                            "Verified task completion within the recorded scope."
                            if t["status"] == "completed"
                            else "Implementation has not been accepted.",
                        ),
                        "tests": public["tests"].get(t["id"], []),
                        "limitations": public["limitations"].get(t["id"], []),
                        "blockers": [],  # Task sequencing is advisory; actual gaps stay in reports.
                        "changes": ["CR-0001"],
                        "last_updated": None,
                    }
                )
        accepted = sum(t["status"] == "completed" and t["acceptance"] is not None for t in tasks)
        if counted and tasks and accepted != len(tasks) and current is None:
            current = n
        descriptions = public["phase_descriptions"][number]
        phases.append(
            {
                "id": n,
                "title": title,
                "description": descriptions[0],
                "outcome": descriptions[1],
                "documentation": re.sub(r"`([^`]+)`.*", r"\1", readiness),
                "status": (
                    "completed"
                    if tasks and accepted == len(tasks) and (counted or declared_complete)
                    else "in_progress"
                    if any(t["status"] != "pending" for t in tasks)
                    or (position is not None and position[0] == n)
                    else "not_started"
                ),
                "dependencies": [int(d) for d in re.findall(r"\d+", deps)],
                "dependency_summary": deps,
                "tasks": tasks,
                "accepted": accepted,
                "mandatory": len(tasks) if counted and tasks else None,
                "progress": round(100 * accepted / len(tasks), 2) if counted and tasks else None,
                "last_updated": None,
            }
        )
    result = ProgressSnapshot.model_validate(
        {
            "schema_version": 1,
            "source_commit": commit,
            "source_content_digest": digest,
            "source_state": "committed" if committed else "working_tree",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "validation_status": "valid",
            "project": public["project"],
            "description": public["description"],
            "current_phase": position[0]
            if position is not None
            else current
            if current is not None
            else max(public_phases),
            "checkpoint": position[1] if position is not None else checkpoint,
            "phases": phases,
            "changes": public["changes"],
            "changelog": public["changelog"],
        }
    )
    result.validate_consistency()
    return result


def atomic(path: Path, data: bytes) -> None:
    fd, tmp = tempfile.mkstemp(prefix=".candidate-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        # Explicitly sanitized projection, read-only mounted outside the web root.
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def synchronize(root: Path, output: Path, source_commit: str | None = None) -> None:
    import fcntl

    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    if output.is_symlink():
        raise ValueError("Unsafe snapshot destination")
    with (output / ".sync.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            snapshot = generate(root, source_commit)
            atomic(output / "progress.json", snapshot.model_dump_json().encode())
        except Exception:
            atomic(
                output / "sync-state.json",
                json.dumps(
                    {
                        "last_attempt_ok": False,
                        "attempted_at": datetime.now(timezone.utc).isoformat(),
                    }
                ).encode(),
            )
            raise ValueError(
                "Snapshot validation failed; previous valid snapshot preserved"
            ) from None
        atomic(
            output / "sync-state.json",
            json.dumps(
                {"last_attempt_ok": True, "attempted_at": datetime.now(timezone.utc).isoformat()}
            ).encode(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-commit")
    args = parser.parse_args()
    if not args.output.is_absolute() or args.output.is_symlink():
        raise SystemExit("Snapshot output must be a direct absolute operator path")
    synchronize(args.root.resolve(), args.output, args.source_commit)
    print("Validated customer-safe snapshot published")
