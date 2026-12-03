"""Bounded customer-safe snapshot contract; no Markdown or repository reads in HTTP."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PublicModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Acceptance(PublicModel):
    accepted: bool
    evidence: str = Field(max_length=100)
    revision: str = Field(pattern=r"^[a-f0-9]{40,64}$")


class ProgressTask(PublicModel):
    id: str = Field(pattern=r"^P[0-9]+-[0-9]{2}$")
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(max_length=1200)
    status: Literal["pending", "ready", "in_progress", "blocked", "review", "completed", "reopened"]
    dependencies: list[str]
    acceptance: Acceptance | None
    report_summary: str = Field(max_length=2000)
    tests: list[str]
    limitations: list[str]
    blockers: list[str]
    changes: list[str]
    last_updated: str | None
    documentation: str = Field(default="specification_present", max_length=100)


class ProgressPhase(PublicModel):
    id: int = Field(ge=0, le=99)
    title: str = Field(max_length=160)
    description: str = Field(max_length=1200)
    outcome: str = Field(max_length=1200)
    documentation: str = Field(max_length=100)
    status: str = Field(max_length=100)
    dependencies: list[int]
    tasks: list[ProgressTask]
    accepted: int = Field(ge=0)
    mandatory: int | None = Field(ge=1)
    progress: float | None = Field(ge=0, le=100)
    last_updated: str | None
    dependency_summary: str = Field(default="", max_length=300)


class ProgressSnapshot(PublicModel):
    schema_version: Literal[1]
    source_commit: str = Field(pattern=r"^[a-f0-9]{40}$")
    source_content_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_state: Literal["working_tree", "committed"] = "working_tree"
    generated_at: str
    validation_status: Literal["valid"]
    project: str
    description: str
    current_phase: int
    checkpoint: str
    phases: list[ProgressPhase]
    changes: list[dict[str, str]]
    changelog: list[str]

    def validate_consistency(self) -> None:
        timestamp = datetime.fromisoformat(self.generated_at)
        if timestamp.tzinfo is None or timestamp > datetime.now(timezone.utc):
            raise ValueError("Invalid snapshot timestamp")
        ids = [p.id for p in self.phases]
        if len(ids) != len(set(ids)) or self.current_phase not in ids:
            raise ValueError("Invalid phase graph")
        all_tasks = {t.id for p in self.phases for t in p.tasks}
        if len(all_tasks) != sum(len(p.tasks) for p in self.phases):
            raise ValueError("Duplicate task")
        graph = {t.id: t.dependencies for p in self.phases for t in p.tasks}
        visited: set[str] = set()
        active: set[str] = set()
        def visit(item: str) -> None:
            if item not in graph or item in active:
                raise ValueError("Invalid task dependency")
            if item in visited:
                return
            active.add(item)
            for dep in graph[item]:
                visit(dep)
            active.remove(item)
            visited.add(item)
        for item in graph:
            visit(item)
        for phase in self.phases:
            accepted = sum(t.status == "completed" and t.acceptance is not None
                           and t.acceptance.accepted for t in phase.tasks)
            if phase.mandatory is None:
                if phase.tasks or phase.accepted or phase.progress is not None:
                    raise ValueError("Undefined pack cannot have numerical progress")
            elif (phase.mandatory != len(phase.tasks) or phase.accepted != accepted
                  or phase.progress != round(100 * accepted / phase.mandatory, 2)):
                raise ValueError("Invalid acceptance progress")
            for task in phase.tasks:
                if task.status == "completed" and (not task.acceptance or not task.acceptance.accepted):
                    raise ValueError("Missing independent acceptance evidence")
                if task.status == "completed" and any(
                    next(t for p in self.phases for t in p.tasks if t.id == dep).status != "completed"
                    for dep in task.dependencies
                ):
                    raise ValueError("Accepted task has an unaccepted prerequisite; reconcile evidence")
        raw = self.model_dump_json()
        if re.search(r"192\.168\.|postgresql://|secretapikey|PRIVATE KEY|password=", raw, re.I):
            raise ValueError("Unsafe public snapshot")

    def targets(self) -> set[str]:
        return {"project", *(f"phase:{p.id}" for p in self.phases),
                *(t.id for p in self.phases for t in p.tasks),
                *(c["id"] for c in self.changes)}


def read_snapshot(root: Path) -> tuple[ProgressSnapshot, bool]:
    path = root / "progress.json"
    if path.is_symlink() or path.stat().st_size > 2_000_000:
        raise ValueError("Unsafe snapshot")
    result = ProgressSnapshot.model_validate_json(path.read_bytes())
    result.validate_consistency()
    age = (datetime.now(timezone.utc) - datetime.fromisoformat(result.generated_at)).total_seconds()
    stale = age > 86400
    state_path = root / "sync-state.json"
    if state_path.exists():
        if state_path.is_symlink() or state_path.stat().st_size > 4096:
            raise ValueError("Unsafe sync state")
        state = json.loads(state_path.read_bytes())
        stale = stale or state.get("last_attempt_ok") is not True
    return result, stale
