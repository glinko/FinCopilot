"""Read-only checks for the pinned Phase2 story transfer; no third-party dependencies."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[3]
PACK = Path(__file__).resolve().parent


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    provenance = json.loads((PACK / "USER_STORY_SOURCE_INPUTS.json").read_text(encoding="utf-8"))
    registry = json.loads((PACK / "USER_STORY_TASK_MAP.json").read_text(encoding="utf-8"))
    errors: list[str] = []
    # A second checkout can legitimately use LF where the original Windows
    # snapshot used CRLF. Compare Git-cleaned content to the pinned Git blobs;
    # retain the original raw SHA256 snapshot as historical provenance.
    baseline_tree = subprocess.check_output(
        ["git", "-C", str(ROOT), "ls-tree", "-r", provenance["base"]], text=True
    )
    baseline_blobs = {
        line.split("\t", 1)[1]: line.split()[2] for line in baseline_tree.splitlines()
    }
    protected_paths = list(provenance["protected_files"])
    existing_paths = [path for path in protected_paths if (ROOT / path).is_file()]
    current_blobs = subprocess.run(
        ["git", "-c", "core.safecrlf=false", "-C", str(ROOT), "hash-object", "--stdin-paths"],
        input="\n".join(existing_paths) + "\n",
        capture_output=True,
        text=True,
        check=True,
    )
    current_blobs = dict(zip(existing_paths, current_blobs.stdout.splitlines(), strict=True))
    checkout_encoding_differences = []
    for path, expected in provenance["protected_files"].items():
        target = ROOT / path
        if not target.is_file() or current_blobs.get(path) != baseline_blobs.get(path):
            errors.append(f"Protected baseline changed: {path}")
        elif digest(target.read_bytes()) != expected:
            checkout_encoding_differences.append(path)

    tasks = {}
    for block in (PACK / "implementation.yaml").read_text(encoding="utf-8").split("\n- id: ")[1:]:
        tid = block.splitlines()[0]
        tasks[tid] = {
            key: re.search(r"^  " + key + r": (.+)$", block, re.M).group(1)
            for key in ["status", "specification"]
        }

    accepted_ids = {f"USR-{n:02}" for n in range(1, 21)} | {f"OPD-{n:02}" for n in range(17, 26)}
    approved = []
    criterion_ids = set()
    seen_stories = set()
    for row in registry["stories"]:
        sid = row["story"]
        if sid in seen_stories:
            errors.append(f"Duplicate story: {sid}")
        seen_stories.add(sid)
        source = (ROOT / row["source"]).read_text(encoding="utf-8")
        if sid.startswith("NAV-"):
            match = re.search(r"^\| " + sid + r" \| (.+?) \|$", source, re.M)
            criteria = [match.group(1)] if match else []
        else:
            match = re.search(r"^### " + sid + r"\b.*?(?=^#{1,3} |\Z)", source, re.M | re.S)
            if not match:
                errors.append(f"Missing canonical section: {sid}")
                continue
            section = match.group().strip() + "\n"
            criteria = re.findall(r"^- (.+)$", section.split("**Критерии приёмки:**", 1)[1], re.M)
            if row["approval"] == "accepted_product":
                approved.append(sid)
                acceptance_name = (
                    "END_USER_REQUIREMENTS_ACCEPTANCE.md"
                    if sid.startswith("USR-")
                    else "OPERATOR_STORIES_17_25_ACCEPTANCE.md"
                )
                acceptance = (ROOT / "docs/design" / acceptance_name).read_text(encoding="utf-8")
                expected = re.search(r"^\| " + sid + r" \| ([0-9a-f]{64}) \|", acceptance, re.M)
                actual = digest(section.encode("utf-8"))
                if (
                    not expected
                    or actual != expected.group(1)
                    or actual != row["accepted_section_sha256"]
                ):
                    errors.append(f"Approved section digest mismatch: {sid}")
        if criteria != [c["text"] for c in row["criteria"]]:
            errors.append(f"Canonical criterion text mismatch: {sid}")
        for index, criterion in enumerate(row["criteria"], 1):
            expected_id = sid if sid.startswith("NAV-") else f"{sid}-AC{index}"
            if criterion["id"] != expected_id or criterion["id"] in criterion_ids:
                errors.append(f"Invalid/duplicate criterion ID: {criterion['id']}")
            criterion_ids.add(criterion["id"])
            if not criterion["delivery_owners"] or not criterion["integration_owners"]:
                errors.append(f"Unassigned criterion: {criterion['id']}")
            if (
                criterion["delivery_owners"] != row["delivery_owners"]
                or criterion["integration_owners"] != row["integration_owners"]
            ):
                errors.append(f"Inconsistent story/criterion owners: {criterion['id']}")
        for tid in row["delivery_owners"] + row["integration_owners"]:
            task = tasks.get(tid)
            if not task or task["status"] == "completed" or tid in ["P2-11", "P2-14"]:
                errors.append(f"Closed/active/missing delivery task: {sid} -> {tid}")
                continue
            specification = (PACK / task["specification"]).read_text(encoding="utf-8")
            handoff = specification.split("## User-story handoff — 2026-12-09")
            if len(handoff) != 2 or sid not in handoff[1]:
                errors.append(f"Missing reciprocal task handoff: {sid} -> {tid}")
        for tid in row["reuse_only"]:
            if tid not in tasks:
                errors.append(f"Missing reuse producer: {sid} -> {tid}")
    if set(approved) != accepted_ids:
        errors.append("Accepted product scope changed: expected USR-01–20 and OPD-17–25 only")
    expected_stories = (
        accepted_ids
        | {f"OPD-{n:02}" for n in range(1, 17)}
        | {f"TAD-{n:02}" for n in range(1, 18)}
        | {f"TAN-{n:02}" for n in range(1, 9)}
        | {f"NAV-{n:02}" for n in range(1, 9)}
    )
    if seen_stories != expected_stories:
        errors.append("Catalogue coverage differs from all five imported catalogues")
    accepted_criteria = sum(
        len(row["criteria"]) for row in registry["stories"] if row["approval"] == "accepted_product"
    )
    if accepted_criteria != 96:
        errors.append(f"Expected 96 accepted criteria, found {accepted_criteria}")

    # Check only this assignment's changed Markdown, not unrelated historical link debt.
    changed = subprocess.check_output(
        [
            "git",
            "-c",
            "core.safecrlf=false",
            "-C",
            str(ROOT),
            "diff",
            "--name-only",
            provenance["base"],
        ],
        text=True,
    ).splitlines()
    untracked = subprocess.check_output(
        [
            "git",
            "-c",
            "core.safecrlf=false",
            "-C",
            str(ROOT),
            "ls-files",
            "--others",
            "--exclude-standard",
        ],
        text=True,
    ).splitlines()
    markdown_files = []
    for name in sorted(set(changed + untracked)):
        if not (name.startswith("docs/") or name == "ROADMAP.md"):
            errors.append(f"Out-of-scope non-documentation change: {name}")
        if re.search(
            r"docs/implementation/phase-02/(?:reports/)?P2-(?:0[1-9]|10|11|13|14)(?:_|\.)", name
        ):
            errors.append(f"Closed or adjacent active task changed: {name}")
        path = ROOT / name
        if not path.is_file() or path.suffix != ".md":
            continue
        markdown_files.append(name)
        source = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)", source):
            if target.startswith(("https:", "http:", "mailto:", "#", "plugin:", "app:")):
                continue
            target = unquote(target.split("#", 1)[0].strip("<>"))
            # Links in documentation examples may contain a title; all new links use plain paths.
            if target and not (path.parent / target).resolve().exists():
                errors.append(f"Broken local link: {name} -> {target}")

    result = {
        "status": "failed" if errors else "passed",
        "accepted_stories": len(approved),
        "accepted_criteria": accepted_criteria,
        "catalogue_stories_and_scenarios": len(seen_stories),
        "protected_files": len(provenance["protected_files"]),
        "checkout_encoding_differences": checkout_encoding_differences,
        "changed_markdown_checked": len(markdown_files),
        "errors": errors,
        "scope": "pinned planning reconciliation; no runtime, DB, browser or provider test claim",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
