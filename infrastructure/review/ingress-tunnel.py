#!/usr/bin/env python3
"""Dedicated restricted SSH transport; never changes Caddy, DNS or WAN policy."""
import argparse
import json
import os
import pwd
import re
import subprocess
from pathlib import Path

MARKER = "# Managed by INFRA-REVIEW-01\n"
PROXY = "192.168.88.5"
GUEST = "192.168.88.57"


def command(*args):
    return subprocess.check_output(args, stderr=subprocess.PIPE, text=True, timeout=30)


def host(address):
    if os.geteuid() != 0:
        raise ValueError("Use the named host's authorized root operator")
    addresses = json.loads(command("ip", "-j", "address", "show"))
    if not any(a.get("local") == address for row in addresses for a in row.get("addr_info", [])):
        raise ValueError("Wrong selected infrastructure host")


def write_owned(path, body, mode=0o600):
    if path.is_symlink() or (path.exists() and not path.read_text().startswith(MARKER)):
        raise ValueError("Foreign configuration must not be replaced")
    fd = os.open(path, os.O_CREAT | os.O_TRUNC | os.O_WRONLY | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "w") as stream:
        stream.write(MARKER + body)
    path.chmod(mode)


def account(name):
    base = Path("/var/lib") / name
    try:
        user = pwd.getpwnam(name)
        if (user.pw_dir != str(base) or user.pw_shell != "/usr/sbin/nologin"
                or user.pw_uid >= 1000 or not (base / ".infra-review-owned").is_file()):
            raise ValueError("Foreign account; deliberate reconciliation required")
    except KeyError:
        if base.exists():
            raise ValueError("Foreign account storage")
        command("useradd", "--system", "--home-dir", str(base), "--no-create-home",
                "--shell", "/usr/sbin/nologin", name)
        user = pwd.getpwnam(name)
        base.mkdir(mode=0o700)
        (base / ".infra-review-owned").write_text(MARKER)
        (base / ".infra-review-owned").chmod(0o600)
    if base.is_symlink() or base.stat().st_mode & 0o022:
        raise ValueError("Unsafe account storage")
    return user, base


def public_key(path):
    if not path.is_absolute() or path.is_symlink() or path.stat().st_size > 1024:
        raise ValueError("Unsafe public key input")
    parts = path.read_text().strip().split()
    if len(parts) < 2 or parts[0] != "ssh-ed25519" or not re.fullmatch(r"[A-Za-z0-9+/]+=*", parts[1]):
        raise ValueError("Expected a dedicated Ed25519 public key")
    command("ssh-keygen", "-lf", str(path))
    return " ".join(parts[:2])


def proxy_prepare():
    host(PROXY)
    user, base = account("fincopilot-review-tunnel")
    os.chown(base, user.pw_uid, user.pw_gid)
    key = base / "id_ed25519"
    if not key.exists():
        command("runuser", "-u", user.pw_name, "--", "ssh-keygen", "-q", "-t", "ed25519",
                "-N", "", "-C", "INFRA-REVIEW-01", "-f", str(key))
    if key.is_symlink() or key.stat().st_uid != user.pw_uid or key.stat().st_mode & 0o077:
        raise ValueError("Unsafe existing dedicated private key")
    return {"public_key": public_key(key.with_suffix(".pub")), "public_ingress_changed": False}


def guest_install(key_path):
    host(GUEST)
    key = public_key(key_path)
    user, base = account("fincopilot-review-ingress")
    base.chmod(0o755)
    folder = base / ".ssh"
    if folder.is_symlink():
        raise ValueError("Unsafe authorization directory")
    folder.mkdir(mode=0o700, exist_ok=True)
    os.chown(folder, 0, user.pw_gid)
    folder.chmod(0o750)
    write_owned(folder / "authorized_keys",
                'from="' + PROXY + '",restrict,port-forwarding,permitopen="127.0.0.1:23000",'
                'command="/usr/sbin/nologin" ' + key + "\n")
    os.chown(folder / "authorized_keys", 0, user.pw_gid)
    (folder / "authorized_keys").chmod(0o640)
    config = Path("/etc/ssh/sshd_config.d/60-fincopilot-review-ingress.conf")
    previous = config.read_bytes() if config.exists() else None
    write_owned(config, """Match User fincopilot-review-ingress
    AuthenticationMethods publickey
    PasswordAuthentication no
    KbdInteractiveAuthentication no
    AllowTcpForwarding local
    PermitOpen 127.0.0.1:23000
    PermitListen none
    AllowAgentForwarding no
    X11Forwarding no
    PermitTTY no
    ForceCommand /usr/sbin/nologin
Match all
""", 0o644)
    try:
        command("/usr/sbin/sshd", "-t")
        effective = command("/usr/sbin/sshd", "-T", "-C",
                            "user=" + user.pw_name + ",host=review-proxy,addr=" + PROXY)
        for expected in ["allowtcpforwarding local", "permitopen 127.0.0.1:23000",
                         "permitlisten none", "passwordauthentication no", "permittty no",
                         "forcecommand /usr/sbin/nologin"]:
            if expected not in effective.splitlines():
                raise ValueError("Effective SSH restriction differs")
    except Exception:
        if previous is None:
            config.unlink()
        else:
            config.write_bytes(previous)
        raise
    command("systemctl", "reload", "ssh")
    return {"restricted_guest_identity_installed": True, "destination": "loopback:23000"}


def proxy_start(host_key):
    host(PROXY)
    user, base = account("fincopilot-review-tunnel")
    key = public_key(host_key)
    # Supplied host key must come over the already trusted guest management channel.
    known = base / "known_hosts"
    body = GUEST + " " + key + "\n"
    if known.is_symlink() or (known.exists() and known.read_text() != body):
        raise ValueError("Pinned guest host key changed")
    fd = os.open(known, os.O_CREAT | os.O_TRUNC | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as stream:
        os.fchown(stream.fileno(), user.pw_uid, user.pw_gid)
        stream.write(body)
    unit = Path("/etc/systemd/system/fincopilot-review-tunnel.service")
    if not unit.exists() and command("ss", "-H", "-ltn", "sport", "=", ":23000").strip():
        raise ValueError("Foreign proxy listener")
    write_owned(unit, """[Unit]
Description=Financial Copilot restricted origin transport
After=network-online.target
[Service]
User=fincopilot-review-tunnel
ExecStart=/usr/bin/ssh -F /dev/null -NT -L 127.0.0.1:23000:127.0.0.1:23000 -i /var/lib/fincopilot-review-tunnel/id_ed25519 -o BatchMode=yes -o IdentitiesOnly=yes -o ExitOnForwardFailure=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=/var/lib/fincopilot-review-tunnel/known_hosts -o ServerAliveInterval=30 -o ServerAliveCountMax=3 fincopilot-review-ingress@192.168.88.57
Restart=always
RestartSec=10
UMask=0077
NoNewPrivileges=true
PrivateTmp=true
PrivateDevices=true
ProtectHome=true
ProtectSystem=strict
RestrictAddressFamilies=AF_UNIX AF_INET
CapabilityBoundingSet=
[Install]
WantedBy=multi-user.target
""", 0o644)
    command("systemd-analyze", "verify", str(unit))
    command("systemctl", "daemon-reload")
    command("systemctl", "enable", "--now", unit.name)
    return {"restricted_tunnel_started": True, "proxy_bind": "127.0.0.1:23000", "public_ingress_changed": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["proxy-prepare", "guest-install", "proxy-start"])
    parser.add_argument("--public-key", type=Path)
    args = parser.parse_args()
    try:
        result = (proxy_prepare() if args.action == "proxy-prepare" else
                  guest_install(args.public_key) if args.action == "guest-install" else proxy_start(args.public_key))
        print(json.dumps(result))
    except Exception:
        raise SystemExit("Restricted ingress setup refused/failed; private diagnostics suppressed.") from None
