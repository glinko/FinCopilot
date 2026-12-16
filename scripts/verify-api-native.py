#!/usr/bin/env python3
"""Check native libraries and real TLS in one disposable, isolated API image.

Only the fixed local CI tag is selected, then its immutable ID is executed.
Synthetic keys exist only in the non-root container's private tmpfs. Raw Docker,
linker and TLS diagnostics never reach stdout, stderr or repository artifacts.
"""

import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCKER = ["sudo", "-n", "docker", "--host", "unix:///var/run/docker.sock"]
IMAGE = "fincopilot-ci-api:local"
LABEL = "cv.fincopilot.native-test"
CHECKS = frozenset(
    {
        "initialization",
        "identity",
        "python",
        "system_ssl",
        "system_libc",
        "sqlite",
        "psycopg",
        "pillow",
        "bundled_crypto",
        "links",
        "tls",
        "psycopg_tls",
    }
)

PROBE = r"""
import ctypes
import datetime
import importlib
import importlib.util
import json
import os
import platform
import re
import socket
import sqlite3
import ssl
import stat
import subprocess
import sys
import sysconfig
import tempfile
import threading
from pathlib import Path

import psycopg
import psycopg_c.pq
from cryptography import x509
from cryptography.hazmat.backends.openssl.backend import backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
from PIL import features

CHECK = "initialization"


def require(condition):
    if not condition:
        raise RuntimeError("Native contract failed")


def private_file(path, data):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(data)
    require(stat.S_IMODE(path.stat().st_mode) == 0o600)


def receive_exact(secure, expected):
    data = b""
    while len(data) < len(expected):
        chunk = secure.recv(len(expected) - len(data))
        require(bool(chunk))
        data += chunk
    require(data == expected)


def tls_case(certificate, private_key, version, rejection=None):
    server_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server_context.minimum_version = server_context.maximum_version = version
    server_context.load_cert_chain(certificate, private_key)
    if rejection == "untrusted_ca":
        client_context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    else:
        client_context = ssl.create_default_context(cafile=str(certificate))
    client_context.minimum_version = client_context.maximum_version = version
    require(client_context.check_hostname and client_context.verify_mode == ssl.CERT_REQUIRED)
    hostname = "wrong.invalid" if rejection == "hostname" else "localhost"
    outcome = {}
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.settimeout(3)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)

        def server():
            try:
                connection, _ = listener.accept()
                with connection:
                    connection.settimeout(3)
                    with server_context.wrap_socket(connection, server_side=True) as secure:
                        receive_exact(secure, b"synthetic-tls-probe")
                        secure.sendall(b"synthetic-tls-ok")
                        outcome["accepted"] = True
            except ssl.SSLError:
                outcome["rejected"] = True
            except Exception:
                outcome["failed"] = True

        thread = threading.Thread(target=server, daemon=True)
        thread.start()
        rejected = False
        accepted = False
        try:
            with socket.create_connection(listener.getsockname(), timeout=3) as connection:
                with client_context.wrap_socket(connection, server_hostname=hostname) as secure:
                    require(secure.version() == version.name.replace("_", "."))
                    secure.sendall(b"synthetic-tls-probe")
                    receive_exact(secure, b"synthetic-tls-ok")
                    accepted = True
        except ssl.SSLCertVerificationError as error:
            if rejection == "hostname":
                require(error.verify_code == 62)
            else:
                require(rejection == "untrusted_ca" and error.verify_code in {18, 19, 20, 21})
            rejected = True
        finally:
            thread.join(timeout=5)
        require(not thread.is_alive() and "failed" not in outcome)
        if rejection:
            require(rejected and not accepted and outcome == {"rejected": True})
        else:
            require(accepted and not rejected and outcome == {"accepted": True})


def check_tls(case=tls_case):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "synthetic.localhost")])
    now = datetime.datetime.now(datetime.timezone.utc)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=1))
        .not_valid_after(now + datetime.timedelta(minutes=10))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost")]), critical=False)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .sign(key, hashes.SHA256())
    )
    with tempfile.TemporaryDirectory(prefix="api-native-", dir="/tmp") as directory:
        root = Path(directory)
        certificate_path, key_path = root / "certificate.pem", root / "key.pem"
        private_file(certificate_path, certificate.public_bytes(serialization.Encoding.PEM))
        private_file(
            key_path,
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            ),
        )
        for version in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3):
            case(certificate_path, key_path, version)
            case(certificate_path, key_path, version, "untrusted_ca")
            case(certificate_path, key_path, version, "hostname")
    return {"TLSv1.2": "passed", "TLSv1.3": "passed", "ca_and_hostname_negatives": 4}


def check_links():
    targets = {Path(sys.executable).resolve()}
    for root in (
        Path("/usr/local/lib/python3.12/lib-dynload"),
        Path("/opt/venv/lib/python3.12/site-packages"),
    ):
        require(root.is_dir())
        for path in root.rglob("*"):
            if path.is_file() and (path.name.endswith(".so") or ".so." in path.name):
                targets.add(path.resolve())
    require(2 <= len(targets) <= 512)
    optional = []
    for path in sorted(targets):
        result = subprocess.run(["ldd", str(path)], capture_output=True, text=True, timeout=5)
        require(result.returncode == 0)
        output = result.stdout + result.stderr
        if "not found" not in output:
            continue
        # The pinned official slim recipe deliberately excludes *tkinter* from
        # its dependency retention. Report this unavailable optional module;
        # every other extension and wheel library still requires a full closure.
        # docker-library/python@3d7e95597e56a415d9e4abc0f15877e005d2cb2e:
        # 3.12/slim-trixie/Dockerfile, lines132-141.
        tkinter = Path("/usr/local/lib/python3.12/lib-dynload") / (
            "_tkinter" + sysconfig.get_config_var("EXT_SUFFIX")
        )
        missing = set(re.findall(r"([A-Za-z0-9_.+-]+) => not found", output))
        require(path == tkinter and missing == {"libtk8.6.so", "libtcl8.6.so"})
        missing_lines = [line for line in output.splitlines() if "not found" in line]
        require(len(missing_lines) == 2 and all(
            re.fullmatch(r"\s*(libtk8\.6\.so|libtcl8\.6\.so)\s+=>\s+not found\s*", line)
            for line in missing_lines
        ))
        try:
            importlib.import_module("_tkinter")
        except ImportError as error:
            require(any(library in str(error) for library in missing))
        else:
            raise RuntimeError("Optional module availability differs from upstream baseline")
        optional.append({
            "module": "_tkinter",
            "availability": "upstream_slim_unavailable",
            "missing_libraries": sorted(missing),
        })
    return {
        "objects_inspected": len(targets),
        "required_objects_checked": len(targets) - len(optional),
        "unavailable_optional_modules": optional,
    }


def system_libc():
    mapped = set()
    for line in Path("/proc/self/maps").read_text().splitlines():
        parts = line.split(maxsplit=5)
        if len(parts) == 6 and parts[5].startswith("/"):
            path = Path(parts[5]).resolve()
            if path.name == "libc.so.6":
                mapped.add(path)
    require(len(mapped) == 1)
    path = mapped.pop()
    require(path.is_relative_to(Path("/usr/lib")))
    owner = subprocess.check_output(["dpkg-query", "-S", str(path)], text=True, timeout=5)
    require(owner.partition(": ")[0].split(":")[0] == "libc6")
    packages = {}
    for package in ("libc6", "libc-bin"):
        version = subprocess.check_output(
            ["dpkg-query", "-W", "-f=${Version}", package], text=True, timeout=5
        )
        require(version == "2.41-12+deb13u6")
        packages[package] = version
    library = ctypes.CDLL(None)
    version = library.gnu_get_libc_version
    version.argtypes = []
    version.restype = ctypes.c_char_p
    value = version().decode("ascii")
    require(value == "2.41")
    return {"provenance": "debian_system_libc", "version": value,
            "path": str(path), "packages": packages}


def system_psycopg_libraries():
    require(importlib.util.find_spec("psycopg_binary") is None)
    site = Path("/opt/venv/lib/python3.12/site-packages")
    require(not list(site.glob("psycopg_binary*")) and not list(site.glob("psycopg_c.libs")))
    mapped = set()
    for line in Path("/proc/self/maps").read_text().splitlines():
        parts = line.split(maxsplit=5)
        if len(parts) == 6 and parts[5].startswith("/"):
            mapped.add(Path(parts[5]).resolve())
    extension = Path(psycopg_c.pq.__file__).resolve()
    require(extension.is_relative_to(site))
    closure = subprocess.check_output(["ldd", str(extension)], text=True, timeout=5)
    libraries = {}
    for soname, package, expected_version in (
        ("libpq.so.5", "libpq5", "17.12-0+deb13u1"),
        ("libssl.so.3", "libssl3t64", "3.5.10-1~deb13u1"),
        ("libcrypto.so.3", "libssl3t64", "3.5.10-1~deb13u1"),
    ):
        found = re.findall(r"^\s*" + re.escape(soname) + r" => (/\S+) ", closure, re.MULTILINE)
        require(len(found) == 1)
        path = Path(found[0]).resolve()
        require(path in mapped and path.is_relative_to(Path("/usr/lib")))
        owner = subprocess.check_output(["dpkg-query", "-S", str(path)], text=True, timeout=5)
        require(owner.partition(": ")[0].split(":")[0] == package)
        version = subprocess.check_output(
            ["dpkg-query", "-W", "-f=${Version}", package], text=True, timeout=5
        )
        require(version == expected_version)
        libraries[soname] = {"path": str(path), "package": package, "version": version}
    library = ctypes.CDLL(libraries["libcrypto.so.3"]["path"], mode=ctypes.RTLD_LOCAL)
    version = library.OpenSSL_version
    version.argtypes = [ctypes.c_int]
    version.restype = ctypes.c_char_p
    value = version(0).decode("ascii")
    require(value == ssl.OPENSSL_VERSION)
    return {"provenance": "debian_system_libraries", "version": value, "libraries": libraries}


def psycopg_tls_case(certificate, private_key, version, rejection=None):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = context.maximum_version = version
    context.load_cert_chain(certificate, private_key)
    outcome = {}
    marker = "FINCOPILOT_SYNTHETIC_TLS_CONFIRMED"
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.settimeout(4)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)

        def server():
            try:
                connection, _ = listener.accept()
                with connection:
                    connection.settimeout(4)
                    receive_exact(connection, b"\x00\x00\x00\x08\x04\xd2\x16\x2f")
                    connection.sendall(b"S")
                    with context.wrap_socket(connection, server_side=True) as secure:
                        require(secure.version() == version.name.replace("_", "."))
                        data = b""
                        while len(data) < 4:
                            part = secure.recv(4 - len(data))
                            if not part:
                                require(not data)
                                outcome["rejected"] = True
                                return
                            data += part
                        length = int.from_bytes(data, "big")
                        require(8 <= length <= 4096)
                        data = b""
                        while len(data) < length - 4:
                            part = secure.recv(length - 4 - len(data))
                            require(bool(part))
                            data += part
                        require(data[:4] == b"\x00\x03\x00\x00")
                        outcome["startup_received"] = True
                        payload = b"SFATAL\x00C08006\x00M" + marker.encode() + b"\x00\x00"
                        secure.sendall(b"E" + (len(payload) + 4).to_bytes(4, "big") + payload)
            except ssl.SSLError:
                outcome["rejected"] = True
            except Exception:
                outcome["failed"] = True

        thread = threading.Thread(target=server, daemon=True)
        thread.start()
        options = {
            "host": "wrong.invalid" if rejection == "hostname" else "localhost",
            "hostaddr": "127.0.0.1", "port": listener.getsockname()[1],
            "user": "synthetic", "dbname": "synthetic", "connect_timeout": 3,
            "sslmode": "verify-full", "sslnegotiation": "postgres",
            "sslrootcert": "/etc/ssl/certs/ca-certificates.crt" if rejection == "untrusted_ca" else str(certificate),
            "ssl_min_protocol_version": version.name.replace("_", "."),
            "ssl_max_protocol_version": version.name.replace("_", "."),
        }
        message = ""
        try:
            connection = psycopg.connect(**options)
        except psycopg.OperationalError as error:
            message = str(error)
        else:
            connection.close()
            raise RuntimeError("Synthetic server must never authenticate a connection")
        finally:
            thread.join(timeout=5)
        require(not thread.is_alive() and "failed" not in outcome)
        if rejection:
            require(marker not in message and outcome == {"rejected": True})
            if rejection == "hostname":
                require("does not match host name" in message)
            else:
                require("certificate verify failed" in message)
        else:
            require(marker in message and outcome == {"startup_received": True})


def check_psycopg_tls():
    # Reuse generated, short-lived local certificates without logging key data.
    return check_tls(psycopg_tls_case)


def main():
    global CHECK
    os.umask(0o077)
    CHECK = "identity"
    require(os.getuid() == 10001 and os.getgid() == 10001)
    CHECK = "python"
    require(platform.python_version() == "3.12.16")
    CHECK = "system_ssl"
    require(ssl.OPENSSL_VERSION.startswith("OpenSSL 3.5.10 "))
    CHECK = "system_libc"
    libc = system_libc()
    CHECK = "sqlite"
    require(sqlite3.sqlite_version == "3.46.1")
    CHECK = "psycopg"
    require(os.environ.get("PSYCOPG_IMPL") == "c")
    require(psycopg.pq.__impl__ == "c" and psycopg.pq.version() == 170012)
    CHECK = "pillow"
    require(features.check("jpg") and features.check("zlib"))
    CHECK = "bundled_crypto"
    psycopg_openssl = system_psycopg_libraries()
    CHECK = "links"
    native_links = check_links()
    CHECK = "tls"
    tls = check_tls()
    CHECK = "psycopg_tls"
    psycopg_tls = check_psycopg_tls()
    result = {
        "status": "passed",
        "uid": os.getuid(),
        "gid": os.getgid(),
        "python": platform.python_version(),
        "system_openssl": ssl.OPENSSL_VERSION,
        "system_libc": libc,
        "sqlite": sqlite3.sqlite_version,
        "psycopg_pq": psycopg.pq.version(),
        "psycopg_implementation": psycopg.pq.__impl__,
        "cryptography_openssl": backend.openssl_version_text(),
        "psycopg_openssl": psycopg_openssl,
        "pillow_jpeg": features.check("jpg"),
        "pillow_zlib": features.check("zlib"),
        "native_links": native_links,
        "tls": tls,
        "psycopg_tls": psycopg_tls,
    }
    print(json.dumps(result, sort_keys=True))


try:
    main()
except Exception:
    print(json.dumps({"status": "failed", "check": CHECK}))
    sys.exit(1)
"""


class NativeFailure(RuntimeError):
    def __init__(self, check: str):
        self.check = check
        super().__init__("Native contract failed")


def docker(*arguments: str, timeout: int = 30, data: str | None = None) -> str:
    result = subprocess.run(
        [*DOCKER, *arguments], capture_output=True, text=True, input=data, timeout=timeout
    )
    if result.returncode:
        if data == PROBE:
            try:
                failure = json.loads(result.stdout)
                if failure.get("status") == "failed" and failure.get("check") in CHECKS:
                    raise NativeFailure(failure["check"])
            except (AttributeError, TypeError, ValueError):
                pass
        raise RuntimeError("Disposable native check command failed")
    if len(result.stdout) > 64 * 1024:
        raise RuntimeError("Unexpected native check output")
    return result.stdout


def run_probe() -> dict[str, object]:
    image = json.loads(docker("image", "inspect", IMAGE))[0]
    image_id = image.get("Id", "")
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", image_id):
        raise RuntimeError("Invalid local image identity")
    if image.get("Config", {}).get("User") != "10001:10001":
        raise RuntimeError("API must inherit the accepted non-root identity")
    nonce = secrets.token_hex(16)
    name = "fincopilot-native-" + nonce
    if docker("ps", "-aq", "--filter", "name=^/" + name + "$").strip():
        raise RuntimeError("Disposable native check name already exists")
    try:
        output = docker(
            "run",
            "--rm",
            "--interactive",
            "--pull=never",
            "--name",
            name,
            "--label",
            LABEL + "=" + nonce,
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges:true",
            "--memory=256m",
            "--cpus=0.75",
            "--pids-limit=64",
            "--tmpfs=/tmp:rw,noexec,nosuid,size=16m,mode=1777",
            image_id,
            "python",
            "-",
            timeout=90,
            data=PROBE,
        )
        result = json.loads(output)
        if not isinstance(result, dict) or result.get("status") != "passed":
            raise RuntimeError("Native check did not pass")
        result["image_id"] = image_id
        result["image_tag"] = IMAGE
        return result
    finally:
        ids = docker("ps", "-aq", "--filter", "name=^/" + name + "$").split()
        if ids:
            inspected = json.loads(docker("inspect", *ids))
            if (
                len(inspected) != 1
                or (inspected[0].get("Config", {}).get("Labels") or {}).get(LABEL) != nonce
            ):
                raise RuntimeError("Refused cleanup of unowned native check")
            docker("rm", "--force", ids[0])
        if docker("ps", "-aq", "--filter", "name=^/" + name + "$").strip():
            raise RuntimeError("Disposable native check cleanup incomplete")


def main() -> int:
    import fcntl

    os.umask(0o077)
    records = ROOT.parent / "deployment-records"
    records.mkdir(mode=0o700, exist_ok=True)
    with (records / "backend-verification.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        result = run_probe()
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except NativeFailure as error:
        print(json.dumps({"status": "failed", "check": error.check}))
        code = 1
    except Exception:
        print(json.dumps({"status": "failed", "check": "api_native_runtime"}))
        code = 1
    sys.exit(code)
