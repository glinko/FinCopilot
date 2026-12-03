#!/usr/bin/env python3
"""Real private health-failure drill; verifies unchanged source data and rollback."""
import fcntl
import importlib.util
import json
from pathlib import Path
import secrets

spec=importlib.util.spec_from_file_location("review_stack",Path(__file__).with_name("review-stack.py"))
R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
bs=importlib.util.spec_from_file_location("review_backup",Path(__file__).with_name("review-backup.py"))
B=importlib.util.module_from_spec(bs);bs.loader.exec_module(B)


def main():
    v=R.values();R.ownership(v)
    release=json.loads((R.BASE/"candidate-release.private.json").read_text())
    if release.get("decision")!="candidate_for_review" or release.get("scope")!="loopback_only":
        raise ValueError("Drill is restricted to the private candidate")
    snapshot=json.loads((R.BASE/"progress/progress.json").read_text())
    if snapshot.get("source_state")!="committed" or snapshot.get("validation_status")!="valid":
        raise ValueError("Drill requires the exact committed current source")
    # Images remain the previous runtime; only the reviewed operator source and
    # its projection advance. The deploy gate verifies both image fingerprints.
    release["source_commit"]=snapshot["source_commit"]
    release["source_content_digest"]=snapshot["source_content_digest"]
    previous=(R.BASE/"compose.private.json").read_bytes()
    if any(p.get("host_ip")!="127.0.0.1" for p in json.loads(previous)["services"]["oidc-gateway"]["ports"]):
        raise ValueError("No LAN/WAN fault injection is allowed")
    def compose(*args):return R.compose(*args,v=v)
    before=B.fingerprint(compose,"fincopilot_review",["app","infra"])
    descriptor=R.BASE/"rollback-drill.private.json"
    release["release_id"]="rollback-drill-"+secrets.token_hex(6)
    R.private_write(descriptor,json.dumps(release))
    original=R.prepare
    def fault(allow_existing=False):
        result=original(allow_existing)
        cfg=json.loads((R.BASE/"compose.private.json").read_text())
        # Actual Docker health failure, never a fabricated application verdict.
        cfg["services"]["oidc-gateway"]["healthcheck"]={
            "test":["CMD","/bin/false"],"interval":"1s","timeout":"1s","retries":1,"start_period":"0s"}
        R.private_write(R.BASE/"compose.private.json",json.dumps(cfg))
        return result
    R.prepare=fault
    failed=False
    try:
        R.deploy(descriptor,candidate=True)
    except Exception:
        failed=True
    finally:
        R.prepare=original
    result=json.loads((R.BASE/"deployment-failed.private.json").read_text())
    if not failed or result.get("previous_runtime_restored") is not True:
        raise ValueError("Expected health failure did not restore the previous compatible runtime")
    if (R.BASE/"compose.private.json").read_bytes()!=previous:
        raise ValueError("Previous exact runtime configuration differs")
    if B.fingerprint(compose,"fincopilot_review",["app","infra"])!=before:
        raise ValueError("Review data or security changed during rollback")
    R.ownership(v)
    status=compose("ps","--format","json")
    rows=json.loads(status) if status.lstrip().startswith("[") else [json.loads(x) for x in status.splitlines() if x.strip()]
    if len(rows)!=6 or any(x.get("Health")!="healthy" for x in rows):
        raise ValueError("Restored runtime is not healthy")
    proof={"injected_private_health_failure":True,"automatic_same_schema_rollback":True,
           "application_data_and_security_unchanged":True,"previous_configuration_exact":True,
           "services_healthy":6,"public_ingress_changed":False}
    R.private_write(R.BASE/"rollback-proof.private.json",json.dumps(proof))
    print(json.dumps(proof))


if __name__=="__main__":
    try:
        with (R.BASE/"operation.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            main()
    except Exception:
        raise SystemExit("Private rollback drill failed; ingress remains unpromoted and private diagnostics are suppressed.") from None
