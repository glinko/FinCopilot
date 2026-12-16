"""Generate one private, resource-pinned Node-to-operator L1 bridge.

No constructor or import starts resources. Capture capabilities traverse only the
dedicated process pipe, never this bridge's durable metadata or diagnostics.
"""

import hashlib
import importlib.util
import json
import os
import re
import secrets
import stat
import subprocess
import sys
from pathlib import Path
from uuid import UUID, uuid5


class BridgeFailure(Exception):
    pass


def require(value):
    if not value:
        raise BridgeFailure("Owned enrollment bridge unavailable") from None


def _uuid(value):
    require(isinstance(value, str))
    try:
        require(str(UUID(value)) == value)
    except ValueError:
        require(False)


def configuration(
    private,
    root,
    project,
    nonce,
    run_id,
    admin_subject,
    api_image_id,
    api_fingerprint,
    env_file,
    compose_file,
    capture_control,
):
    require(isinstance(nonce, str) and re.fullmatch(r"[a-f0-9]{32}", nonce))
    require(project == "fincopilot-p005-" + nonce[:12])
    _uuid(run_id)
    _uuid(admin_subject)
    require(isinstance(api_image_id, str) and re.fullmatch(r"sha256:[a-f0-9]{64}", api_image_id))
    require(isinstance(api_fingerprint, str) and re.fullmatch(r"[a-f0-9]{64}", api_fingerprint))
    paths = {
        key: Path(value)
        for key, value in {
            "private": private,
            "root": root,
            "env_file": env_file,
            "compose_file": compose_file,
            "capture_control": capture_control,
        }.items()
    }
    require(all(path.is_absolute() and ".." not in path.parts for path in paths.values()))
    require(
        all(
            paths[key].parent == paths["private"]
            for key in ("env_file", "compose_file", "capture_control")
        )
    )
    require(paths["capture_control"].name == "capture-control.py")
    return {
        **{key: str(path) for key, path in paths.items()},
        "project": project,
        "nonce": nonce,
        "run_id": run_id,
        "admin_subject": admin_subject,
        "api_image_id": api_image_id,
        "api_fingerprint": api_fingerprint,
    }


def validate_resources(items, image, config):
    require(isinstance(items, list) and len(items) in {6, 7})
    names = []
    for item in items:
        labels = item["Config"]["Labels"]
        require(
            labels.get("com.docker.compose.project") == config["project"]
            and labels.get("cv.fincopilot.test-run") == config["nonce"]
        )
        name = labels.get("com.docker.compose.service")
        names.append(name)
        if name == "api":
            require(
                item["Image"] == config["api_image_id"]
                and item["Config"].get("User") == "10001:10001"
            )
    expected = {"postgres", "redis", "keycloak", "api", "web", "gateway"}
    require(len(names) == len(set(names)) and set(names) in (expected, expected | {"capture"}))
    require(isinstance(image, dict) and image.get("Id") == config["api_image_id"])
    require(
        image["Config"]["Labels"].get("cv.fincopilot.review-source") == config["api_fingerprint"]
    )


def command(value, config):
    require(isinstance(value, dict) and value.get("op") in {"begin", "end", "capture"})
    expected = {"op", "customer", "actor_handle"}
    if value["op"] == "capture":
        expected |= {
            "admin_cookie",
            "customer_cookie",
            "session_generation",
            "invitation_id",
            "tenant_id",
        }
    require(set(value) == expected)
    _uuid(value["actor_handle"])
    customer = value["customer"]
    require(
        isinstance(customer, dict)
        and set(customer) == {"run_id", "subject", "local_user_id", "recipient", "password"}
    )
    for name in ("run_id", "subject", "local_user_id"):
        _uuid(customer[name])
    require(
        customer["run_id"] == config["run_id"] and customer["subject"] != config["admin_subject"]
    )
    require(
        isinstance(customer["recipient"], str)
        and re.fullmatch(r"owned-[a-f0-9]{32}@example\.invalid", customer["recipient"])
    )
    require(
        isinstance(customer["password"], str)
        and re.fullmatch(r"[a-f0-9]{64}", customer["password"])
    )
    if value["op"] == "capture":
        for name in ("admin_cookie", "customer_cookie", "session_generation"):
            require(isinstance(value[name], str) and re.fullmatch(r"[a-f0-9]{64}", value[name]))
        for name in ("invitation_id", "tenant_id"):
            _uuid(value[name])
        require(
            value["tenant_id"]
            == str(uuid5(UUID(config["nonce"]), "customer-enrollment/v1/invite_only"))
        )
    return value


def customer_digest(value):
    minimized = {
        "actor_handle": value["actor_handle"],
        **{key: item for key, item in value["customer"].items() if key != "password"},
    }
    return hashlib.sha256(
        json.dumps(minimized, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _directory(path):
    require(os.name == "posix" and path.is_absolute() and ".." not in path.parts)
    require(not any(part.is_symlink() for part in (path, *path.parents)))
    info = path.lstat()
    require(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.getuid()
        and stat.S_IMODE(info.st_mode) == 0o700
    )


def _file(path, maximum=1048576):
    require(not path.is_symlink())
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        require(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.getuid()
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600
            and 0 <= info.st_size <= maximum
        )
        with os.fdopen(fd, "rb", closefd=False) as stream:
            value = stream.read(maximum + 1)
        require(len(value) <= maximum)
        return value
    finally:
        os.close(fd)


def _write(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    require(spec is not None and spec.loader is not None)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_bridge(
    private,
    root,
    project,
    nonce,
    run_id,
    admin_subject,
    api_image_id,
    api_fingerprint,
    env_file,
    compose_file,
    *,
    capture_control,
):
    config = configuration(
        private,
        root,
        project,
        nonce,
        run_id,
        admin_subject,
        api_image_id,
        api_fingerprint,
        env_file,
        compose_file,
        capture_control,
    )
    directory, source = Path(config["private"]), Path(config["root"])
    _directory(directory)
    require(source.resolve() == source and not source.is_symlink())
    for key in ("env_file", "compose_file", "capture_control"):
        _file(Path(config[key]))
    scripts = (
        "customer-enrollment-bridge.py",
        "customer-enrollment-control.py",
        "customer-enrollment-fixture.py",
        "identity-capture-harness.py",
        "dev-stack.py",
        "review-source.py",
    )
    hashes = {}
    for name in scripts:
        path = source / "scripts" / name
        require(path.is_file() and not path.is_symlink())
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    config["source_hashes"] = hashes
    config["capture_control_hash"] = hashlib.sha256(
        _file(Path(config["capture_control"]))
    ).hexdigest()
    _write(
        directory / "customer-enrollment-state.private.json",
        json.dumps(
            {
                "version": 1,
                "phase": "unstarted",
                "capture": "not_attempted",
                "customer_digest": None,
            }
        ).encode(),
    )
    _write(directory / "customer-enrollment-bridge.lock", b"")
    wrapper = directory / "customer-enrollment-bridge.py"
    body = """import hashlib,importlib.util,json,sys
from pathlib import Path
try:
 config=json.loads(CONFIG)
 path=Path(config['root'])/'scripts/customer-enrollment-bridge.py'
 assert not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==config['source_hashes']['customer-enrollment-bridge.py']
 spec=importlib.util.spec_from_file_location('owned_enrollment_bridge',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 module.main(config)
except Exception:
 sys.stderr.write('Owned enrollment bridge unavailable\\n');raise SystemExit(1) from None
""".replace("CONFIG", repr(json.dumps(config, separators=(",", ":"))))
    _write(wrapper, body.encode())
    return wrapper


def _state(path):
    value = json.loads(_file(path, 4096))
    require(
        isinstance(value, dict) and set(value) == {"version", "phase", "capture", "customer_digest"}
    )
    require(type(value["version"]) is int and value["version"] == 1)
    require(
        value["phase"]
        in {"unstarted", "begin_in_flight", "begun", "end_in_flight", "ended", "unknown"}
    )
    require(value["capture"] in {"not_attempted", "in_flight", "closed", "unknown"})
    require(
        value["customer_digest"] is None or re.fullmatch(r"[a-f0-9]{64}", value["customer_digest"])
    )
    return value


def _save(path, value):
    _directory(path.parent)
    _file(path, 4096)
    temporary = path.with_name(".enrollment-state-" + secrets.token_hex(16))
    try:
        _write(temporary, json.dumps(value, separators=(",", ":")).encode())
        _directory(path.parent)
        os.replace(temporary, path)
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if temporary.exists():
            temporary.unlink()


def execute(config, value):
    import fcntl

    private, root = Path(config["private"]), Path(config["root"])
    _directory(private)
    for name, digest in config["source_hashes"].items():
        path = root / "scripts" / name
        require(
            path.is_file()
            and not path.is_symlink()
            and hashlib.sha256(path.read_bytes()).hexdigest() == digest
        )
    require(
        hashlib.sha256(_file(Path(config["capture_control"]))).hexdigest()
        == config["capture_control_hash"]
    )
    _file(Path(config["env_file"]))
    _file(Path(config["compose_file"]))
    stack = _load(root / "scripts/dev-stack.py", "enrollment_stack")
    source = _load(root / "scripts/review-source.py", "enrollment_source")
    require(source.image_fingerprint(root, "api") == config["api_fingerprint"])
    ids = stack.docker(
        "ps", "-q", "--filter", "label=com.docker.compose.project=" + config["project"]
    ).split()
    require(6 <= len(ids) <= 7)
    items = json.loads(stack.docker("inspect", *ids))
    images = json.loads(stack.docker("image", "inspect", config["api_image_id"]))
    require(isinstance(images, list) and len(images) == 1)
    validate_resources(items, images[0], config)
    if len(items) == 7:
        capture = _load(root / "scripts/identity-capture-harness.py", "enrollment_capture_resource")
        capture.validate_capture_container(
            next(
                item
                for item in items
                if item["Config"]["Labels"]["com.docker.compose.service"] == "capture"
            ),
            project=config["project"],
            nonce=config["nonce"],
            image_id=config["api_image_id"],
        )
    require(isinstance(value, dict))
    value = command(value, config)
    state_path = private / "customer-enrollment-state.private.json"
    lock_path = private / "customer-enrollment-bridge.lock"
    _file(lock_path, 0)
    fd = os.open(lock_path, os.O_RDWR | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        require(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.getuid()
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600
        )
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = _state(state_path)
        digest = customer_digest(value)
        require(state["customer_digest"] in {None, digest})
        state["customer_digest"] = digest
        observed = subprocess.run(
            ["python3", config["capture_control"]],
            input=json.dumps({"op": "issuer_state", "actor_handle": value["actor_handle"]}),
            text=True,
            capture_output=True,
            timeout=60,
        )
        require(observed.returncode == 0 and len(observed.stdout) <= 16384)
        actual = json.loads(observed.stdout)
        require(
            isinstance(actual, dict)
            and set(actual) == {"ok", "subject", "email_verified", "local_user_id", "memberships"}
        )
        require(
            actual["ok"] is True
            and actual["email_verified"] is True
            and actual["subject"] == value["customer"]["subject"]
            and actual["local_user_id"] == value["customer"]["local_user_id"]
        )
        require(type(actual["memberships"]) is int and 0 <= actual["memberships"] <= 3)
        if value["op"] == "begin":
            require(state["phase"] == "unstarted" and actual["memberships"] == 0)
        elif value["op"] == "capture":
            require(
                state["phase"] == "begun"
                and state["capture"] == "not_attempted"
                and actual["memberships"] == 1
            )
        else:
            require(state["capture"] in {"not_attempted", "closed"})
            if state["phase"] == "ended":
                require(actual["memberships"] == 0)
                return {
                    "ok": True,
                    "cleaned": True,
                    "custody_closed": True,
                    "customer_memberships": 0,
                }

        def compose(*args, stdin=None):
            return stack.docker(
                "compose",
                "--project-name",
                config["project"],
                "--env-file",
                config["env_file"],
                "-f",
                config["compose_file"],
                *args,
                stdin=stdin,
            )

        operator = _load(root / "scripts/customer-enrollment-control.py", "enrollment_operator")
        if value["op"] == "capture":
            state["capture"] = "in_flight"
            _save(state_path, state)
            private_command = {
                "op": "capture_invitation",
                "instance_id": config["nonce"],
                "project": config["project"],
                "run_id": config["run_id"],
                "admin_subject": config["admin_subject"],
                **{
                    key: value[key]
                    for key in (
                        "admin_cookie",
                        "customer_cookie",
                        "session_generation",
                        "invitation_id",
                        "tenant_id",
                    )
                },
                "customer": {
                    key: value["customer"][key] for key in ("subject", "local_user_id", "recipient")
                },
            }
            try:
                result = compose(
                    "exec",
                    "-T",
                    "api",
                    "python",
                    "-c",
                    (root / "scripts/customer-enrollment-fixture.py").read_text(),
                    stdin=json.dumps(private_command),
                )
                require(len(result) <= 4096)
                receipt = json.loads(result)
                require(
                    isinstance(receipt, dict)
                    and set(receipt) == {"ok", "capture_closed", "invitation_token"}
                    and receipt["ok"] is True
                    and receipt["capture_closed"] is True
                    and isinstance(receipt["invitation_token"], str)
                    and re.fullmatch(r"[a-f0-9]{64}", receipt["invitation_token"])
                )
            except Exception:
                state["capture"] = "unknown"
                _save(state_path, state)
                raise BridgeFailure("Owned enrollment bridge unavailable") from None
            state["capture"] = "closed"
            _save(state_path, state)
            return receipt
        state["phase"] = "begin_in_flight" if value["op"] == "begin" else "end_in_flight"
        _save(state_path, state)
        try:
            result = operator.main(
                value["op"],
                nonce=config["nonce"],
                run_id=config["run_id"],
                admin_subject=config["admin_subject"],
                customer_subject=value["customer"]["subject"],
                compose=compose,
                custody_closed=state["capture"] in {"not_attempted", "closed"},
            )
        except Exception:
            state["phase"] = "unknown"
            _save(state_path, state)
            raise BridgeFailure("Owned enrollment bridge unavailable") from None
        state["phase"] = "begun" if value["op"] == "begin" else "ended"
        _save(state_path, state)
        return result
    finally:
        os.close(fd)


def main(config):
    try:
        raw = sys.stdin.buffer.read(16385)
        require(len(raw) <= 16384)

        def unique(pairs):
            value = {}
            for key, item in pairs:
                require(key not in value)
                value[key] = item
            return value

        result = execute(config, json.loads(raw, object_pairs_hook=unique))
        sys.stdout.write(json.dumps(result, separators=(",", ":")))
    except Exception:
        sys.stderr.write("Owned enrollment bridge unavailable\n")
        raise SystemExit(1) from None
