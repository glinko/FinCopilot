"""P1-25 source catalog and exact executed-case evidence, never product policy."""

import argparse
import ast
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MATRIX = ROOT / "tests/evaluation/p1_25_matrix_v1.json"
SPEC = ROOT / "docs/phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md"


def validate(matrix, root=ROOT):
    catalog = {}
    for line in (root / SPEC.relative_to(ROOT)).read_text(encoding="utf-8-sig").splitlines():
        if re.match(r"\| F1-\d{3} \|", line):
            parts = [part.strip() for part in line.split("|")[1:-1]]
            catalog[parts[0]] = parts[1:]
    expected = {f"F1-{i:03}" for i in range(1, 41)}
    if matrix.get("schema_version") != 1 or set(catalog) != expected:
        raise ValueError("Invalid source/catalog version")
    rows = matrix.get("rows", [])
    if len(rows) != 40 or {row.get("id") for row in rows} != expected:
        raise ValueError("Missing or duplicate F1 requirement")
    required = {}
    for row in rows:
        if [row.get("scenario"), row.get("expected")] != catalog[row["id"]]:
            raise ValueError("F1 source obligation changed")
        if row.get("provider_scope") != "synthetic_only" or row.get("selection") not in {
            "exact_case",
            "exact_cases",
        }:
            raise ValueError("Unqualified provider/selection claim")
        selectors = row.get("selectors", [])
        if not selectors or len(selectors) != len(set(selectors)):
            raise ValueError("Missing or duplicate selectors")
        identities = set()
        for selector in selectors:
            if not isinstance(selector, str) or selector.count("::") != 1:
                raise ValueError("Invalid exact selector")
            name, case = selector.split("::")
            path = (root / name).resolve()
            if not path.is_relative_to((root / "tests/backend").resolve()) or path.suffix != ".py":
                raise ValueError("Selector outside backend tests")
            function = case.split("[", 1)[0]
            tree = ast.parse(path.read_text(encoding="utf-8-sig"))
            if not any(
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == function
                for node in tree.body
            ):
                raise ValueError("Stale source selector")
            identities.add((name[:-3].replace("/", "."), case))
        required[row["id"]] = identities
    return required


def verify_execution(matrix, reports):
    required = validate(matrix)
    if not 1 <= len(reports) <= 8:
        raise ValueError("Bounded source-pinned report set required")
    observed = set()
    for path in reports:
        raw = Path(path).read_bytes()
        if (
            not 0 < len(raw) <= 8 * 1024 * 1024
            or b"<!DOCTYPE" in raw.upper()
            or b"<!ENTITY" in raw.upper()
        ):
            raise ValueError("Invalid bounded JUnit artifact")
        tree = ET.fromstring(raw)
        seen = set()
        for case in tree.iter("testcase"):
            identity = case.get("classname"), case.get("name")
            if not all(identity) or identity in seen:
                raise ValueError("Duplicate/missing executed case identity")
            seen.add(identity)
            if any(case.find(tag) is not None for tag in ("failure", "error", "skipped")):
                raise ValueError("Nonpassing artifact cannot establish F1 execution")
            observed.add(identity)
    missing = [key for key, identities in required.items() if not identities <= observed]
    if missing:
        raise ValueError("Missing executed F1 evidence: " + ",".join(missing))
    return {
        "requirements": len(required),
        "exact_selectors": len(set.union(*required.values())),
        "executed_source_cases": len(observed),
        "provider_scope": "synthetic_only",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--revision", required=True)
    parser.add_argument("reports", nargs="+")
    args = parser.parse_args()
    # Revision is administrative metadata: root must also verify installed-source
    # hashes with the existing harness. JUnit alone cannot prove a Git revision.
    if not re.fullmatch(r"[a-f0-9]{40}", args.revision):
        raise SystemExit("Exact verified source revision required")
    try:
        result = verify_execution(json.loads(MATRIX.read_text()), args.reports)
        print(json.dumps({"revision": args.revision, **result}, sort_keys=True))
    except Exception:
        raise SystemExit(
            "F1 execution evidence incomplete/invalid; private artifacts suppressed"
        ) from None
