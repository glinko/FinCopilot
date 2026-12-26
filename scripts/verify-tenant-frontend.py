#!/usr/bin/env python3
"""Build/test the tenant UI on an owned synthetic loopback-only contract preview.

Does not read .env, join live networks, migrate a DB, or replace live image tags.
The fake session fixture is not evidence of hosted identity/tenant authorization.
"""

import fcntl
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import tempfile

SPEC = importlib.util.spec_from_file_location("dev_stack", Path(__file__).with_name("dev-stack.py"))
STACK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STACK)
NODE = "docker.io/library/node:24.24.0-alpine3.24@sha256:0a86784c21bbebb1d901d01fcfb06659da580c0d7e81a712d93e4fa2fb3a89f0"
IMAGE = "fincopilot-web-tenant-test:dev"


def main():
    nonce = secrets.token_hex(16)
    project = "fincopilot-p004-" + nonce[:12]
    label = {"cv.fincopilot.test-run": nonce}
    common = {
        "labels": label,
        "read_only": True,
        "cap_drop": ["ALL"],
        "security_opt": ["no-new-privileges:true"],
        "user": "node",
        "tmpfs": ["/tmp:rw,noexec,nosuid,size=32m,mode=1777"],
        "networks": ["private"],
        "pids_limit": 100,
        "mem_limit": "192m",
    }
    config = {
        "services": {
            "api": {
                **common,
                "image": NODE,
                "command": ["node", "/fixture/api.mjs"],
                "environment": {"FINCOPILOT_PREVIEW_SYNTHETIC": "1"},
                "volumes": [
                    str(STACK.ROOT / "apps/web/tests/tenant-preview/api.mjs")
                    + ":/fixture/api.mjs:ro"
                ],
                "healthcheck": {
                    "test": [
                        "CMD",
                        "node",
                        "-e",
                        "fetch('http://localhost:8000/api/v1/_fixture').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))",
                    ],
                    "interval": "2s",
                    "timeout": "2s",
                    "retries": 20,
                },
            },
            "web": {
                **common,
                "image": IMAGE,
                "ports": ["127.0.0.1::3000"],
                "networks": ["private", "loopback"],
                "depends_on": {"api": {"condition": "service_healthy"}},
            },
        },
        "networks": {
            "private": {"internal": True, "labels": label},
            "loopback": {"internal": False, "labels": label},
        },
    }
    # Reuse the hosted harness's exact production fingerprint; test scripts do
    # not change the deployed artifact and are checked from this checkout.
    image_spec = importlib.util.spec_from_file_location(
        "review_images", Path(__file__).with_name("verify-tenant-identity.py")
    )
    review_images = importlib.util.module_from_spec(image_spec)
    image_spec.loader.exec_module(review_images)
    print("Checking separate tenant test image fingerprint; live tags unchanged.", flush=True)
    review_images.build_review_image("web", {})
    directory = STACK.ROOT.parent / "deployment-records"
    with tempfile.TemporaryDirectory(prefix="p004-preview-", dir=directory) as private:
        compose_file = Path(private) / "compose.json"
        compose_file.write_text(json.dumps(config), encoding="utf-8")
        env_file = Path(private) / "empty.env"
        env_file.touch(mode=0o600)

        def compose(*args, timeout=60):
            return STACK.docker(
                "compose",
                "--project-name",
                project,
                "--env-file",
                str(env_file),
                "-f",
                str(compose_file),
                *args,
                timeout=timeout,
            )

        def ownership():
            ids = STACK.docker(
                "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
            ).split()
            if ids:
                for item in json.loads(STACK.docker("inspect", *ids)):
                    if item["Config"]["Labels"].get("cv.fincopilot.test-run") != nonce:
                        raise STACK.StackError("Refused: preview container ownership mismatch.")
            networks = STACK.docker("network", "ls", "--format", "{{.Name}}").splitlines()
            for suffix in ("private", "loopback"):
                if project + "_" + suffix in networks:
                    network = json.loads(
                        STACK.docker("network", "inspect", project + "_" + suffix)
                    )[0]
                    if network["Labels"].get("cv.fincopilot.test-run") != nonce or network[
                        "Internal"
                    ] != (suffix == "private"):
                        raise STACK.StackError(
                            "Refused: preview network ownership/isolation mismatch."
                        )

        if STACK.docker(
            "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
        ).strip() or any(
            project + "_" + suffix
            in STACK.docker("network", "ls", "--format", "{{.Name}}").splitlines()
            for suffix in ("private", "loopback")
        ):
            raise STACK.StackError("Refused: preview resource name already exists.")
        try:
            compose("up", "-d", "--wait", "--wait-timeout", "60", timeout=90)
            ownership()
            address = compose("port", "web", "3000").strip()
            print("Synthetic preview binding: " + repr(address[:100]), flush=True)
            if not re.fullmatch(r"127\.0\.0\.1:[0-9]+", address) or address.split(":")[1] in (
                "13000",
                "18000",
                "18080",
            ):
                raise STACK.StackError("Refused: invalid isolated loopback binding.")
            environment = {key: os.environ[key] for key in ("HOME", "PATH") if key in os.environ}
            environment["FINCOPILOT_TENANT_PREVIEW_URL"] = "http://" + address
            result = subprocess.run(
                [
                    "pnpm",
                    "--filter",
                    "@fincopilot/web",
                    "exec",
                    "playwright",
                    "test",
                    "--config=playwright.tenant.config.ts",
                ],
                cwd=STACK.ROOT,
                env=environment,
                timeout=240,
                check=False,
            )
            if result.returncode:
                raise STACK.StackError(
                    "Tenant preview browser checks failed; inspect synthetic test output."
                )
        finally:
            ownership()
            compose("down", "--timeout", "10", timeout=45)
            if STACK.docker(
                "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
            ).strip():
                raise STACK.StackError("Preview cleanup incomplete.")
            print("Removed only this preview run; shared services/database untouched.", flush=True)


if __name__ == "__main__":
    try:
        # Share the backend verification lock to serialize compact-VM builds.
        with (STACK.ROOT.parent / "deployment-records/backend-verification.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise STACK.StackError("Another verification run owns the resource lock.") from None
            main()
    except STACK.StackError as error:
        raise SystemExit(str(error))
    except Exception:
        raise SystemExit("Tenant preview failed; inspect only synthetic resources.") from None
