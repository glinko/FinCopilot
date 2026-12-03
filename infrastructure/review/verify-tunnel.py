#!/usr/bin/env python3
"""Run on the authorized Caddy host after the private review candidate is healthy."""
import json
import os
import signal
import socket
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

BASE = Path("/var/lib/fincopilot-review-tunnel")
SSH = ["runuser", "-u", "fincopilot-review-tunnel", "--", "ssh", "-F", "/dev/null",
       "-i", str(BASE / "id_ed25519"), "-o", "BatchMode=yes", "-o", "IdentitiesOnly=yes",
       "-o", "StrictHostKeyChecking=yes", "-o", "UserKnownHostsFile=" + str(BASE / "known_hosts"),
       "-o", "ExitOnForwardFailure=yes", "-o", "ConnectTimeout=5"]
DESTINATION = "fincopilot-review-ingress@192.168.88.57"


def denied(args, expected):
    process = subprocess.Popen(SSH + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               start_new_session=True)
    try:
        out, err = process.communicate(timeout=8)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        raise ValueError("Forbidden channel did not fail closed") from None
    if process.returncode == 0 or expected not in (out + err).decode(errors="replace"):
        raise ValueError("Forbidden channel refusal differs")


def main():
    if os.geteuid() != 0:
        raise ValueError("Use the named proxy operator")
    denied(["-T", DESTINATION, "id"], "not available")
    denied(["-W", "127.0.0.1:22", DESTINATION], "administratively prohibited")
    denied(["-NT", "-R", "127.0.0.1:23456:127.0.0.1:23000", DESTINATION], "remote port forwarding failed")
    listeners = subprocess.check_output(["ss", "-H", "-ltn", "sport", "=", ":23000"], text=True)
    if len(listeners.splitlines()) != 1 or "127.0.0.1:23000" not in listeners:
        raise ValueError("Proxy transport is not loopback only")
    try:
        connection = socket.create_connection(("192.168.88.57", 23000), timeout=3)
    except OSError:
        pass
    else:
        connection.close()
        raise ValueError("Direct LAN origin is reachable")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    request = urllib.request.Request("http://127.0.0.1:23000/api/v1/portal/projects",
                                    headers={"Host": "fincopilot.rootnode.cv"})
    try:
        opener.open(request, timeout=10).close()
    except urllib.error.HTTPError as error:
        if error.code != 401:
            raise ValueError("Tunneled application denial differs") from None
    else:
        raise ValueError("Anonymous portal API was allowed")
    proof = {"shell_denied": True, "other_destination_denied": True,
             "remote_forward_denied": True, "proxy_loopback_only": True,
             "direct_lan_origin_denied": True, "real_tunneled_portal_unauthenticated_status": 401,
             "public_routes_changed": False}
    path = BASE / "verification.private.json"
    fd = os.open(path, os.O_CREAT | os.O_TRUNC | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as stream:
        json.dump(proof, stream)
    print(json.dumps(proof))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit("Restricted tunnel verification failed; no credentials/content logged.") from None
