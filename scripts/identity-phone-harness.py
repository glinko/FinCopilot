"""Private parent for the disposable P2-43 browser and SMS sink."""

import json
import os
import re
import secrets
import socketserver
import stat
import subprocess
import threading
import time

DOCKER = ["sudo", "-n", "docker", "--host", "unix:///var/run/docker.sock"]
TARGET = "/app/owned-phone-capture.py"
ACTORS = {"primary": "+12025550123", "replacement": "+12025550124"}
PROOF = set(
    "passed wrong_code_denied signup_verified automatic_membership_absent independent_proof_required recovery_verified retired_key_denied prior_password_denied old_sessions_denied contact_change_verified stable_identity quota_denied".split()
)
EXPECTED = {
    ("primary", "signup"),
    ("primary", "notice"),
    ("replacement", "change"),
    ("replacement", "notice"),
    ("replacement", "recovery"),
    ("replacement", "login"),
}


def check(condition):
    if not condition:
        raise ValueError("Owned phone fixture unavailable")


def docker(*args, data=None):
    run = subprocess.run(
        [*DOCKER, *args],
        input=data,
        text=True,
        capture_output=True,
        timeout=12,
        env={"PATH": "/usr/local/bin:/usr/bin:/bin"},
    )
    check(run.returncode == 0)
    return run.stdout.strip()


def inspect(kind, identifier):
    (item,) = json.loads(docker(kind, "inspect", identifier))
    return item


def browser_stage(stderr):
    match = re.search(
        r"Tenant identity check failed at: (phone (?:login|signup|change|recovery|notice) (?:capture|cooldown|entry|submit|wrong challenge|rejection|session denial|capture denial|final checks|challenge|key|completed|after change|application identity|old session denial)) last HTTP ",
        stderr,
    )
    return match[1] if match else "browser"


def run_phone(root, project, nonce, private, ports, delivery_key, api_image, network):
    step = "configuration"
    container = process = server = thread = None
    wrapper = private / "phone-controller.py"
    path = private / "phone.sock"
    files = {}
    control_key = secrets.token_hex(32)
    observed = {}
    result = None
    failed = False

    def owned():
        check(re.fullmatch("[a-f0-9]{64}", container))
        item = inspect("container", container)
        labels = item["Config"]["Labels"]
        check(
            item["Id"] == container
            and item["Image"] == api_image
            and labels["cv.fincopilot.test-run"] == nonce
            and labels["cv.fincopilot.phone-owner"] == project
        )
        return item

    def control(op, **fields):
        cmd = {"run": nonce, "control_key": control_key, "tenant": "fincopilot", "op": op, **fields}
        return json.loads(
            docker(
                "exec",
                "-i",
                container,
                "python",
                "-B",
                TARGET,
                "control",
                data=json.dumps(cmd) + "\n",
            )
        )

    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            self.connection.settimeout(5)
            query = json.loads(self.rfile.readline(513))
            check(set(query) == {"op", "actor", "purpose"} and query["op"] == "read")
            actor, purpose = query["actor"], query["purpose"]
            check(
                actor in ACTORS and purpose in {"signup", "login", "change", "recovery", "notice"}
            )
            response = control("read", actor=actor, purpose=purpose)
            if response != {"ok": False}:
                check(set(response) == {"ok", "code"} and response["ok"] is True)
                code = response["code"]
                check(code == "" if purpose == "notice" else re.fullmatch("[0-9]{6}", code))
                check((actor, purpose) in EXPECTED and (actor, purpose) not in observed)
                observed[actor, purpose] = code
            self.wfile.write(json.dumps(response).encode() + b"\n")

    class Server(socketserver.UnixStreamServer):
        def handle_error(self, *args):
            pass

    try:
        check(re.fullmatch("[a-f0-9]{32}", nonce) and project == "fincopilot-p005-" + nonce[:12])
        check(network == project + "_private" and re.fullmatch("sha256:[a-f0-9]{64}", api_image))
        check(re.fullmatch("[a-f0-9]{64}", delivery_key) and delivery_key != control_key)
        check(
            len(ports) == 2
            and all(
                re.fullmatch(r"127\.0\.0\.1:[1-9][0-9]{1,4}", p) and int(p.split(":")[1]) <= 65535
                for p in ports
            )
        )
        check(
            private.is_dir()
            and not private.is_symlink()
            and private.stat().st_uid == os.getuid()
            and stat.S_IMODE(private.stat().st_mode) == 0o700
        )
        source = root / "scripts/identity-phone-capture.py"
        check(source.is_file() and not source.is_symlink())
        net = inspect("network", network)
        check(
            net["Name"] == network
            and net["Internal"] is True
            and net["Labels"]["cv.fincopilot.test-run"] == nonce
        )
        step = "create"
        container = docker(
            "create",
            "--interactive",
            "--name",
            project + "-phone-capture",
            "--network",
            network,
            "--network-alias",
            "phone-capture",
            "--label",
            "cv.fincopilot.test-run=" + nonce,
            "--label",
            "cv.fincopilot.phone-owner=" + project,
            "--read-only",
            "--user",
            "10001:10001",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges:true",
            "--pids-limit",
            "24",
            "--memory",
            "64m",
            "--cpus",
            "0.25",
            "--env",
            "FINCOPILOT_APP_ENV=development",
            "--env",
            "FINCOPILOT_DATA_MODE=synthetic",
            "--env",
            "FINCOPILOT_INSTANCE_ID=" + nonce,
            "--mount",
            f"type=bind,src={source},dst={TARGET},readonly",
            api_image,
            "python",
            "-B",
            TARGET,
        )
        step = "attestation"
        item = owned()
        (mount,) = item["Mounts"]
        check(mount["Source"] == str(source) and mount["Destination"] == TARGET and not mount["RW"])
        check(
            not item["HostConfig"]["PortBindings"]
            and not item["HostConfig"]["PublishAllPorts"]
            and item["HostConfig"]["ReadonlyRootfs"]
            and item["Config"]["User"] == "10001:10001"
        )
        step = "startup"
        process = subprocess.Popen(
            [*DOCKER, "start", "-a", "-i", container],
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env={"PATH": "/usr/local/bin:/usr/bin:/bin"},
        )
        config = {
            "bind": "phone-capture",
            "run": nonce,
            "tenant": "fincopilot",
            "actors": ACTORS,
            "delivery_key": delivery_key,
            "control_key": control_key,
        }
        process.stdin.write(json.dumps(config).encode() + b"\n")
        process.stdin.flush()
        deadline = time.monotonic() + 20
        while True:
            check(process.poll() is None and time.monotonic() < deadline)
            try:
                status = control("status")
                break
            except Exception:
                time.sleep(0.25)
        check(status == {"ok": True, "captured": 0, "remaining": 0})
        networks = owned()["NetworkSettings"]["Networks"]
        check(set(networks) == {network} and networks[network]["NetworkID"] == net["Id"])
        step = "controller"
        server = Server(str(path), Handler)
        files[path] = path.lstat().st_ino
        path.chmod(0o600)
        with os.fdopen(os.open(wrapper, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as file:
            files[wrapper] = os.fstat(file.fileno()).st_ino
            file.write(
                "import socket,sys\nwith socket.socket(socket.AF_UNIX) as s:\n s.settimeout(6)\n s.connect("
                + repr(str(path))
                + ")\n s.sendall(sys.stdin.buffer.read(513)+b'\\n')\n sys.stdout.buffer.write(s.makefile('rb').readline(1024))\n"
            )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        payload = {
            "phone_control": str(wrapper),
            "phone_lifecycle": True,
            "web": "http://" + ports[0],
            "idp": "http://" + ports[1],
            "registration_password": secrets.token_hex(32),
            "recovery_password": secrets.token_hex(32),
        }
        step = "browser"
        run = subprocess.run(
            ["node", "apps/web/tests/tenant-identity.mjs"],
            cwd=root,
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            timeout=480,
        )
        if run.returncode:
            step = browser_stage(run.stderr)
            counts = control("status")
            if type(counts.get("captured")) is int:
                print("PHONE_CAPTURE_COUNT", counts["captured"], flush=True)
            (cid,) = docker(
                "ps",
                "-q",
                "--no-trunc",
                "--filter",
                "label=com.docker.compose.project=" + project,
                "--filter",
                "label=com.docker.compose.service=keycloak",
            ).split()
            check(inspect("container", cid)["Config"]["Labels"]["cv.fincopilot.test-run"] == nonce)
            logs = subprocess.run(
                [*DOCKER, "logs", "--tail", "200", cid], capture_output=True, text=True, timeout=15
            )
            for entry in re.findall(
                r"PHONE_STAGE (?:OwnedPhoneService|OwnedPhoneAuthenticator|OwnedRevocationListener)\.java [0-9]{1,4}",
                logs.stdout + logs.stderr,
            ):
                print(entry, flush=True)
            check(False)
        step = "summary"
        proof = json.loads(run.stdout)
        check(set(proof) == PROOF and all(v is True for v in proof.values()))
        check(
            set(observed) == EXPECTED
            and control("status") == {"ok": True, "captured": 6, "remaining": 0}
        )
        step = "closure"
        check(control("close") == {"ok": True})
        step = "sink exit"
        process.stdin.write(b"done\n")
        process.stdin.close()
        check(process.wait(timeout=12) == 0)
        state = owned()["State"]
        check(state["Status"] == "exited" and state["ExitCode"] == 0)
        step = "log inspection"
        check(not docker("logs", container))
        sensitive = [
            delivery_key,
            control_key,
            payload["registration_password"],
            payload["recovery_password"],
            *ACTORS.values(),
            *observed.values(),
        ]
        for service in ("api", "keycloak", "web", "gateway"):
            (cid,) = docker(
                "ps",
                "-q",
                "--no-trunc",
                "--filter",
                "label=com.docker.compose.project=" + project,
                "--filter",
                "label=com.docker.compose.service=" + service,
            ).split()
            check(inspect("container", cid)["Config"]["Labels"]["cv.fincopilot.test-run"] == nonce)
            logs = subprocess.run(
                [*DOCKER, "logs", "--tail", "2000", cid],
                capture_output=True,
                text=True,
                timeout=15,
                env={"PATH": "/usr/local/bin:/usr/bin:/bin"},
            )
            check(logs.returncode == 0)
            text = logs.stdout + logs.stderr
            check(len(text) <= 2000000 and not any(s and s in text for s in sensitive))
            check(
                not re.search(
                    r"\beyJ[\w-]+\.[\w-]+\.[\w-]+|(?:confirmKey|newPassword|recovery|phone|code)=[^ &\s]+",
                    text,
                )
            )
        result = {**proof, "captured": 6, "logs_verified": True}
    except Exception:
        failed = True
    finally:
        try:
            if server is not None:
                if thread and thread.is_alive():
                    server.shutdown()
                    thread.join(timeout=5)
                server.server_close()
            for file, inode in files.items():
                check(file.lstat().st_ino == inode)
                file.unlink()
        except Exception:
            failed = True
            step = "controller cleanup"
        try:
            if container:
                owned()
                docker("rm", "--force", container)
                check(not docker("ps", "-aq", "--filter", "id=" + container))
            if process:
                if not process.stdin.closed:
                    process.stdin.close()
                process.wait(timeout=12)
        except Exception:
            failed = True
            step = "container cleanup"
        observed.clear()
    if failed or result is None:
        print("PHONE_FAILURE " + step, flush=True)
        raise RuntimeError("Private phone probe failed") from None
    result["cleanup_verified"] = True
    print("PHONE_LIFECYCLE " + json.dumps(result, sort_keys=True), flush=True)
    return result
