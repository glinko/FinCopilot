#!/usr/bin/env python3
"""Bounded scan/backup jobs; stable source approval is required on every run."""
import argparse
import fcntl
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path


def module(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def run(action, candidate=False):
    if action not in {"scan", "backup"}:
        raise ValueError("Unsupported periodic operation")
    review = module("review-stack")
    with (review.BASE / "operation.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            if action == "backup":
                raise RuntimeError("Recovery lock busy; bounded systemd retry required") from None
            return {"skipped": "another_owned_review_operation"}
        values = review.values()
        review.ownership(values)
        release = review.accepted_release(review.BASE / "candidate-release.private.json", candidate)
        source = module("review-source")
        if source.verified_source_digest(review.S.ROOT, release["source_commit"]) != release["source_content_digest"]:
            raise ValueError("Operator source changed after approval")
        cfg = json.loads((review.BASE / "compose.private.json").read_text())
        for name in ["api", "web"]:
            if cfg["services"][name]["image"] != release[name + "_image"]:
                raise ValueError("Runtime image selection changed after approval")
        if candidate:
            if any(p.get("host_ip") != "127.0.0.1" for p in cfg["services"]["oidc-gateway"]["ports"]):
                raise ValueError("Candidate job verification must remain private")
        else:
            stable = json.loads((review.BASE / "progress/release.json").read_text())
            if stable.get("status") != "healthy" or stable.get("source_commit") != release["source_commit"]:
                raise ValueError("No independently approved successful stable release")
        review.verify_migration_history(values, review.schema_checkpoint(values))
        if action == "scan":
            review.compose("run", "--rm", "portal-scan", v=values, timeout=480)
            outcome = {"bounded_quarantine_batch_processed": True}
        else:
            backup = module("review-backup")
            outcome = backup.backup_review(kind="daily")
            outcome.update(backup.retain_daily(outcome["snapshot_id"]))
        receipt = {"action": action, "completed_at": datetime.now(timezone.utc).isoformat(),
                   "source_commit": release["source_commit"], "candidate_test": candidate,
                   "result": outcome}
        review.private_write(review.BASE / ("periodic-" + action + ".private.json"), json.dumps(receipt))
        return {"completed": action, "candidate_test": candidate}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["scan", "backup"])
    parser.add_argument("--candidate", action="store_true",
                        help="Explicit loopback-only rehearsal; never enabled by the stable timers")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.action, args.candidate)))
    except Exception:
        raise SystemExit("Periodic review operation refused/failed; inspect protected state, no private content logged.") from None
