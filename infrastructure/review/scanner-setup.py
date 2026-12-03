#!/usr/bin/env python3
"""Private attachment scanner only; no TCP listener, shared GPU or external scanning."""
import grp
import json
import os
import pwd
import re
import socket
import subprocess
from pathlib import Path

ROOT = Path("/var/lib/fincopilot-review-scanner")
MARKER = "# INFRA-REVIEW-01 managed attachment scanner\n"


def setup():
    if os.getuid()!=0 or socket.gethostname()!="fincopilot-dev":
        raise ValueError("Expected authorized review guest operator")
    packages=[]
    for package in ["clamav-daemon","clamav-freshclam"]:
        policy=subprocess.check_output(["apt-cache","policy",package],text=True)
        match=re.search(r"Candidate: ([A-Za-z0-9.+:~_-]+)",policy)
        if not match:
            raise ValueError("No supported scanner package candidate")
        packages.append(package+"="+match[1])
    install=subprocess.run(["apt-get","install","-y","--no-install-recommends",*packages],
                           stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=180)
    if install.returncode:
        raise ValueError("Scanner package installation failed")
    # Packages may create defaults; only these newly installed scanner services are stopped.
    subprocess.run(["systemctl","disable","--now","clamav-daemon.service","clamav-freshclam.service"],
                   stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
    try:
        group=grp.getgrgid(10001)
        if group.gr_name!="fincopilot-review-scan":
            raise ValueError("Scanner group ID is already owned; no reassignment")
    except KeyError:
        subprocess.run(["groupadd","--gid","10001","fincopilot-review-scan"],check=True)
    account=pwd.getpwnam("clamav")
    if ROOT.exists() and not (ROOT/".owner").exists():
        raise ValueError("Foreign scanner directory")
    ROOT.mkdir(mode=0o750,exist_ok=True)
    os.chown(ROOT,0,10001)
    ROOT.chmod(0o750)
    runtime=ROOT/"run"
    runtime.mkdir(mode=0o750,exist_ok=True)
    os.chown(runtime,account.pw_uid,10001)
    (ROOT/".owner").write_text(MARKER)
    signatures=ROOT/"signatures"
    signatures.mkdir(mode=0o700,exist_ok=True)
    os.chown(signatures,account.pw_uid,account.pw_gid)
    (ROOT/"clamd.conf").write_text(MARKER+"""DatabaseDirectory /var/lib/fincopilot-review-scanner/signatures
LocalSocket /var/lib/fincopilot-review-scanner/run/clamd.sock
LocalSocketGroup fincopilot-review-scan
LocalSocketMode 660
FixStaleSocket yes
User clamav
Foreground yes
SelfCheck 60
ConcurrentDatabaseReload no
MaxThreads 1
MaxQueue 2
MaxScanSize 30M
MaxFileSize 20M
StreamMaxLength 20M
MaxRecursion 8
MaxScanTime 5000
ScanArchive no
LogClean no
LogVerbose no
""")
    (ROOT/"freshclam.conf").write_text(MARKER+"""DatabaseDirectory /var/lib/fincopilot-review-scanner/signatures
DatabaseOwner clamav
DatabaseMirror database.clamav.net
ConnectTimeout 15
ReceiveTimeout 60
MaxAttempts 1
TestDatabases no
""")
    (ROOT/"clamd.conf").chmod(0o644)
    (ROOT/"freshclam.conf").chmod(0o644)
    # Keep Ubuntu profiles enforced; add only paths owned by this new service.
    additions = {
      "usr.bin.freshclam": "/var/lib/fincopilot-review-scanner/freshclam.conf r,\n/var/lib/fincopilot-review-scanner/signatures/ rw,\n/var/lib/fincopilot-review-scanner/signatures/** rwk,\n",
      "usr.sbin.clamd": "/var/lib/fincopilot-review-scanner/clamd.conf r,\n/var/lib/fincopilot-review-scanner/signatures/ r,\n/var/lib/fincopilot-review-scanner/signatures/** rmk,\n/var/lib/fincopilot-review-scanner/run/ rw,\n/var/lib/fincopilot-review-scanner/run/** rwk,\n",
    }
    for profile, rules in additions.items():
        source=Path("/etc/apparmor.d")/profile
        if not source.exists():
            raise ValueError("Expected enforced distro scanner profile")
        local=source.parent/"local"/profile
        prior=local.read_text() if local.exists() else ""
        begin="# BEGIN INFRA-REVIEW-01\n";end="# END INFRA-REVIEW-01\n"
        if begin in prior:
            start=prior.index(begin);finish=prior.index(end,start)+len(end)
            prior=prior[:start]+prior[finish:]
        local.write_text(prior.rstrip()+"\n"+begin+rules+end)
        subprocess.run(["apparmor_parser","-r",str(source)],check=True,capture_output=True)
    system=Path("/etc/systemd/system")
    units={
        "fincopilot-review-scan.service":"""[Unit]
Description=Financial Copilot isolated attachment scanner
After=network.target
[Service]
Type=simple
User=clamav
Group=fincopilot-review-scan
ExecStart=/usr/sbin/clamd --config-file=/var/lib/fincopilot-review-scanner/clamd.conf --foreground=true
Restart=on-failure
RestartSec=30
MemoryMax=1280M
CPUQuota=100%
NoNewPrivileges=true
PrivateTmp=true
PrivateDevices=true
ProtectSystem=strict
ProtectHome=true
RestrictAddressFamilies=AF_UNIX
ReadWritePaths=/var/lib/fincopilot-review-scanner/run
CapabilityBoundingSet=
[Install]
WantedBy=multi-user.target
""",
        "fincopilot-review-signatures.service":"""[Unit]
Description=Financial Copilot scanner definition update
[Service]
Type=oneshot
User=clamav
Group=fincopilot-review-scan
ExecStart=/usr/bin/freshclam --config-file=/var/lib/fincopilot-review-scanner/freshclam.conf --stdout
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/lib/fincopilot-review-scanner/signatures
MemoryMax=384M
CPUQuota=50%
""",
        "fincopilot-review-signatures.timer":"""[Unit]
Description=Daily Financial Copilot scanner definitions
[Timer]
OnCalendar=daily
Persistent=true
RandomizedDelaySec=15m
[Install]
WantedBy=timers.target
"""}
    for name,body in units.items():
        path=system/name
        if path.exists() and not path.read_text().startswith(MARKER):
            raise ValueError("Foreign unit; no overwrite")
        path.write_text(MARKER+body)
    subprocess.run(["systemd-analyze","verify",*[str(system/name) for name in units]],check=True,capture_output=True)
    subprocess.run(["systemctl","daemon-reload"],check=True)
    updated=subprocess.run(["systemctl","start","fincopilot-review-signatures.service"],capture_output=True,timeout=180)
    if updated.returncode:
        return {"installed":True,"definitions_available":False,"scanner":"unavailable","uploads":"quarantined",
                "action":"Inspect official update availability/cooldown; do not fake a verdict"}
    subprocess.run(["systemctl","enable","--now","fincopilot-review-signatures.timer"],check=True,capture_output=True)
    subprocess.run(["systemctl","enable","--now","fincopilot-review-scan.service"],check=True,capture_output=True)
    return {"installed":True,"definitions_available":True,"scanner":"starting","public_ports":False}


if __name__=="__main__":
    try:
        print(json.dumps(setup()))
    except Exception:
        raise SystemExit("Private scanner setup failed; no content or credentials displayed.") from None
