#!/usr/bin/env python3
"""Cold-start the shared RabbitMQ probe on nonce-owned tmpfs, never shared data."""

import fcntl
import importlib.util
import json
import os
import secrets
import tempfile
from pathlib import Path

import yaml

SPEC = importlib.util.spec_from_file_location("dev_stack", Path(__file__).with_name("dev-stack.py"))
STACK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STACK)


def main():
    nonce = secrets.token_hex(16)
    project = "fincopilot-health-" + nonce[:12]
    source = yaml.safe_load((STACK.ROOT / "compose.yaml").read_text())["services"]["rabbitmq"]
    health = source["healthcheck"]
    if health["test"][:5] != ["CMD", "su-exec", "rabbitmq", "sh", "-ec"]:
        raise ValueError("Shared health probe must run as the broker identity")
    password = secrets.token_hex(32)
    config = {
        "services": {
            "rabbitmq": {
                "image": source["image"],
                "hostname": "rabbitmq",
                "network_mode": "none",
                # With no Docker network there is no service DNS. Erlang's
                # node hostname must still resolve on its own loopback.
                "extra_hosts": {"rabbitmq": "127.0.0.1"},
                "mem_limit": source["mem_limit"],
                "cpus": source["cpus"],
                "security_opt": ["no-new-privileges:true"],
                # Shared config requires >2GiB logical free disk. tmpfs size is
                # only a ceiling; actual memory remains capped at512MiB.
                "tmpfs": ["/var/lib/rabbitmq:rw,size=3g"],
                "labels": {"cv.fincopilot.test-run": nonce},
                "environment": {
                    "RABBITMQ_DEFAULT_USER": "fincopilot",
                    "RABBITMQ_DEFAULT_PASS": password,
                    "RABBITMQ_DEFAULT_VHOST": "fincopilot_demo",
                    "RABBITMQ_NODENAME": "rabbit@rabbitmq",
                    "RABBITMQ_SERVER_ADDITIONAL_ERL_ARGS": "+S 1:1 +A 2",
                },
                "volumes": [
                    str(STACK.ROOT / "infrastructure/compose/rabbitmq.conf")
                    + ":/etc/rabbitmq/conf.d/20-fincopilot.conf:ro"
                ],
                "healthcheck": health,
            }
        }
    }
    records = STACK.ROOT.parent / "deployment-records"
    records.mkdir(mode=0o700, exist_ok=True)
    with (records / "backend-verification.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if STACK.docker(
            "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
        ).strip():
            raise ValueError("Refusing existing RabbitMQ test project before mutation")
        with tempfile.TemporaryDirectory(prefix="rabbit-health-", dir=records) as directory:
            path = Path(directory) / "compose.json"
            path.write_text(json.dumps(config))
            path.chmod(0o600)
            empty = Path(directory) / "empty.env"
            empty.touch(mode=0o600)

            def compose(*args, timeout=180):
                return STACK.docker(
                    "compose",
                    "--project-name",
                    project,
                    "--env-file",
                    str(empty),
                    "-f",
                    str(path),
                    *args,
                    timeout=timeout,
                )

            try:
                print("Checking absent-cookie probe without starting the broker.", flush=True)
                compose(
                    "run",
                    "--rm",
                    "--no-deps",
                    "--entrypoint",
                    "sh",
                    "rabbitmq",
                    "-ec",
                    'test ! -e /var/lib/rabbitmq/.erlang.cookie; if "$@"; then exit 1; fi; '
                    "test ! -e /var/lib/rabbitmq/.erlang.cookie",
                    "absent-cookie-check",
                    *health["test"][1:],
                )
                print(
                    "Cold-starting broker with isolated loopback hostname resolution.", flush=True
                )
                compose("up", "--detach", "--wait", "--wait-timeout", "150")
                # The exact early probe above must not create the cookie. The
                # server must now own it, without group/other permissions.
                output = compose(
                    "exec",
                    "-T",
                    "rabbitmq",
                    "su-exec",
                    "rabbitmq",
                    "sh",
                    "-ec",
                    "test -s /var/lib/rabbitmq/.erlang.cookie; "
                    "test -r /var/lib/rabbitmq/.erlang.cookie; "
                    'test "$(stat -c %u /var/lib/rabbitmq/.erlang.cookie)" = "$(id -u)"; '
                    'case "$(stat -c %a /var/lib/rabbitmq/.erlang.cookie)" in 400|600) ;; *) exit 1 ;; esac; '
                    "echo cookie-owner-pass",
                )
                if output.strip() != "cookie-owner-pass":
                    raise ValueError("Broker cookie ownership verification failed")
                # Force the exact shared probe now rather than just trusting
                # Docker's cached health status.
                compose("exec", "-T", "rabbitmq", *health["test"][1:])
                print(
                    "PASS cold shared RabbitMQ readiness, broker-owned cookie and all three diagnostics; no shared volume/ports."
                )
            finally:
                ids = STACK.docker(
                    "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
                ).split()
                if ids:
                    inspected = json.loads(STACK.docker("inspect", *ids))
                    if any(
                        item["Config"]["Labels"].get("cv.fincopilot.test-run") != nonce
                        for item in inspected
                    ):
                        raise ValueError("Refusing cleanup of unowned RabbitMQ resource")
                compose("down", "--timeout", "15", timeout=60)
                if STACK.docker(
                    "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
                ).strip():
                    raise ValueError("Disposable RabbitMQ cleanup incomplete")


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except Exception:
        raise SystemExit(
            "Disposable shared healthcheck verification failed; private diagnostics suppressed."
        ) from None
