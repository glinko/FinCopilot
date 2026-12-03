#!/usr/bin/env python3
"""Guarded, dependency-free Proxmox VM bootstrap. inspect/check are read-only."""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

GIB = 1024**3
MIB = 1024**2


class BootstrapError(Exception):
    """An operation was refused or could not be verified."""


def command(args: list[str], timeout: int = 20) -> str:
    proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if proc.returncode:
        raise BootstrapError(f"{Path(args[0]).name} failed (exit {proc.returncode}); private output suppressed")
    return proc.stdout.strip()


def strict_json(raw: str) -> Any:
    def reject(value: str) -> None:
        raise BootstrapError(f"Non-finite JSON value: {value}")
    return json.loads(raw, parse_constant=reject)


def api(path: str, *options: str) -> Any:
    return strict_json(command(["pvesh", "get", path, *options, "--output-format", "json"]))


def private_json(path: Path, value: Any) -> None:
    """Create a private artifact; never overwrite another file or follow a symlink."""
    private_text(path, json.dumps(value, indent=2, allow_nan=False)+"\n")


def private_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        stream.write(content)


def vendor_data(runtime_script: str, hostname: str) -> str:
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,62}", hostname):
        raise BootstrapError("Invalid guest hostname")
    if not runtime_script.startswith("#!/bin/bash\n"):
        raise BootstrapError("Expected the reviewed Bash runtime script")
    config = {"package_update": True, "package_upgrade": True,
              "packages": ["qemu-guest-agent", "ca-certificates", "curl", "git", "jq", "make", "rsync", "python3-venv", "ufw"],
              "write_files": [{"path": "/usr/local/sbin/fincopilot-install-runtime",
                               "permissions": "0700", "owner": "root:root", "content": runtime_script}],
              "runcmd": [["systemctl", "enable", "--now", "qemu-guest-agent"],
                         ["/usr/local/sbin/fincopilot-install-runtime", "--expected-hostname", hostname]]}
    return "#cloud-config\n"+json.dumps(config, indent=2)+"\n"


def disk_ancestors(tree: list[dict], source: str) -> set[str]:
    found: set[str] = set()
    def walk(item: dict, parents: set[str]) -> None:
        current = parents | ({item["path"]} if item.get("type") == "disk" else set())
        if os.path.realpath(item["path"]) == os.path.realpath(source):
            found.update(current)
        for child in item.get("children", []):
            walk(child, current)
    for item in tree:
        walk(item, set())
    return found


def smart_health(device: str) -> dict:
    # smartctl may return a nonzero bit mask while still providing useful health data.
    proc = subprocess.run(["smartctl", "-a", "-j", device], capture_output=True, text=True, timeout=10)
    data = strict_json(proc.stdout)
    attrs = {x["id"]: x.get("raw", {}).get("value")
             for x in data.get("ata_smart_attributes", {}).get("table", [])}
    faults = {str(k): attrs[k] for k in (5, 197, 198) if k in attrs}
    nvme = data.get("nvme_smart_health_information_log", {})
    if data.get("smart_status", {}).get("passed") is not True or proc.returncode & 7:
        health = "unknown_or_failed"
    elif any(value is None or value > 0 for value in faults.values()):
        health = "degraded"
    elif nvme.get("critical_warning", 0) or nvme.get("media_errors", 0):
        health = "degraded"
    else:
        health = "healthy"
    return {"device": device, "health": health, "fault_counters": faults,
            "model": data.get("model_name", data.get("model_number"))}


def inspect(node: str) -> dict:
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]{0,62}", node):
        raise BootstrapError("Invalid node name")
    if Path("/etc/pve/local").resolve().name != node:
        raise BootstrapError("Run on the selected node; local LVM/memory must not be mixed with another node's API")
    status = api(f"/nodes/{node}/status")
    definitions = {x["storage"]: x for x in api("/storage")}
    devices = strict_json(command(["lsblk", "-J", "-p", "-o", "NAME,PATH,TYPE"]))["blockdevices"]
    pvs = strict_json(command(["pvs", "--reportformat", "json", "--units", "b", "--nosuffix",
                              "-o", "pv_name,vg_name"]))["report"][0]["pv"]
    vgs = strict_json(command(["vgs", "--reportformat", "json", "--units", "b", "--nosuffix",
                              "-o", "vg_name,vg_free"]))["report"][0]["vg"]
    lvs = strict_json(command(["lvs", "--reportformat", "json", "--units", "b", "--nosuffix",
                              "-o", "vg_name,lv_name,lv_size,data_percent,metadata_percent"]))["report"][0]["lv"]
    meminfo = {line.split(":")[0]: int(line.split()[1])*1024
               for line in Path("/proc/meminfo").read_text().splitlines()
               if line.startswith(("MemAvailable:", "MemTotal:"))}
    health_cache: dict[str, dict] = {}
    storages = []
    for item in api(f"/nodes/{node}/storage"):
        spec = definitions[item["storage"]]
        physical: set[str] = set()
        free = int(item["avail"]) if item.get("avail") is not None else None
        metadata = None
        if spec["type"] == "dir" and item.get("active"):
            mounted = strict_json(command(["findmnt", "-J", "-T", spec["path"], "-o", "SOURCE"]))
            physical = disk_ancestors(devices, mounted["filesystems"][0]["source"])
            free = min(free, os.statvfs(spec["path"]).f_bavail * os.statvfs(spec["path"]).f_frsize) if free is not None else None
        elif spec["type"] in {"lvm", "lvmthin"}:
            for pv in pvs:
                if pv["vg_name"] == spec["vgname"]:
                    physical.update(disk_ancestors(devices, pv["pv_name"]))
            if spec["type"] == "lvm":
                vg = next(x for x in vgs if x["vg_name"] == spec["vgname"])
                free = min(free, int(Decimal(vg["vg_free"]))) if free is not None else None
            else:
                pool = next(x for x in lvs if x["vg_name"] == spec["vgname"] and x["lv_name"] == spec["thinpool"])
                physical_free = int(Decimal(pool["lv_size"]) * (1 - Decimal(pool["data_percent"])/100))
                free = min(free, physical_free) if free is not None else None
                metadata = float(Decimal(pool["metadata_percent"]))
        checks = []
        for disk in sorted(physical):
            if disk not in health_cache:
                health_cache[disk] = smart_health(disk)
            checks.append(health_cache[disk])
        storages.append({"id": item["storage"], "type": spec["type"],
                         "active": item.get("active") == 1, "content": spec["content"].split(","),
                         "free_bytes": free, "thin_metadata_percent": metadata,
                         "disks": checks})
    guests = api("/cluster/resources", "--type", "vm")
    jobs = api("/cluster/backup")
    return {"schema_version": 1, "observed_utc": datetime.now(timezone.utc).isoformat(),
            "node": node, "pve_version": status["pveversion"],
            "logical_cpus": status["cpuinfo"]["cpus"],
            "memory_total_bytes": meminfo["MemTotal"], "memory_available_bytes": meminfo["MemAvailable"],
            "storages": storages,
            "guests": [{k:x.get(k) for k in ("vmid", "name", "node", "status", "type")} for x in guests],
            "bridges": [x["iface"] for x in api(f"/nodes/{node}/network") if x["type"] == "bridge" and x.get("active")],
            "backup_jobs": [{k:x.get(k) for k in ("id", "enabled", "all", "exclude", "vmid", "storage")} for x in jobs]}


def validate_plan(plan: dict) -> None:
    integers = {"schema_version": (1, 1), "vmid": (100, 999999999), "vcpu": (4, 16),
                "memory_mib": (4096, 65536), "disk_gib": (20, 350),
                "reserve_memory_mib": (2048, 65536), "reserve_storage_gib": (8, 1000)}
    backup_enabled = plan.get("backup_enabled", True)
    if type(backup_enabled) is not bool:
        raise BootstrapError("backup_enabled must be a boolean")
    if not backup_enabled and plan.get("backup_storage") is not None:
        raise BootstrapError("Disabled backups require backup_storage=null")
    text_keys = ("node", "name", "storage", "bridge") + (("backup_storage",) if backup_enabled else ())
    for key, (low, high) in integers.items():
        value = plan.get(key)
        if type(value) is not int or not low <= value <= high:
            raise BootstrapError(f"Invalid plan field: {key}")
    for key in text_keys:
        if not isinstance(plan.get(key), str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,62}", plan[key]) or plan[key].startswith("REPLACE"):
            raise BootstrapError(f"Unresolved or invalid plan field: {key}")
    for key in ("node", "name"):
        if "_" in plan[key]:
            raise BootstrapError(f"Invalid hostname field: {key}")


def blockers(plan: dict, inventory: dict) -> list[str]:
    validate_plan(plan)
    issues = []
    if inventory.get("node") != plan["node"]:
        issues.append("Inventory node differs from plan")
    if plan["vcpu"] > inventory["logical_cpus"]:
        issues.append("vCPU request exceeds host logical CPUs")
    needed_memory = (plan["memory_mib"] + plan["reserve_memory_mib"])*MIB
    if inventory["memory_available_bytes"] < needed_memory:
        issues.append(f"RAM: need {needed_memory/GIB:.2f} GiB available including reserve; have {inventory['memory_available_bytes']/GIB:.2f}")
    if any(x["vmid"] == plan["vmid"] or x["name"] == plan["name"] for x in inventory["guests"]):
        issues.append("VMID or guest name already exists; no existing guest may be overwritten")
    if plan["bridge"] not in inventory["bridges"]:
        issues.append("Selected private bridge is not active")
    roles = [("VM", plan["storage"], "images")]
    if plan.get("backup_enabled", True):
        roles.append(("Backup", plan["backup_storage"], "backup"))
    for role, identifier, content in roles:
        selected = next((x for x in inventory["storages"] if x["id"] == identifier), None)
        if not selected or not selected["active"] or content not in selected["content"]:
            issues.append(f"{role}: selected storage unavailable or incompatible")
            continue
        if not selected["disks"] or any(x["health"] != "healthy" for x in selected["disks"]):
            issues.append(f"{role}: physical disk health is failed, degraded or unknown")
        if role == "VM" and selected["type"] not in {"dir", "lvm", "lvmthin"}:
            issues.append("VM: unsupported datastore type")
        metadata = selected.get("thin_metadata_percent")
        if selected["type"] == "lvmthin" and (metadata is None or not 0 <= metadata < 80):
            issues.append(f"{role}: thin metadata usage unavailable or >=80%")
        needed = (plan["disk_gib"] + plan["reserve_storage_gib"])*GIB + (64*MIB if role == "VM" else 0)
        if selected["free_bytes"] is None or selected["free_bytes"] < needed:
            have = "unknown" if selected["free_bytes"] is None else f"{selected['free_bytes']/GIB:.2f} GiB"
            issues.append(f"{role}: need {needed/GIB:.2f} GiB physical capacity including reserve; have {have}")
    vm_storage = next((x for x in inventory["storages"] if x["id"] == plan["storage"]), None)
    backup_storage = next((x for x in inventory["storages"] if x["id"] == plan.get("backup_storage")), None)
    if vm_storage and backup_storage:
        vm_disks = {x["device"] for x in vm_storage["disks"]}
        if vm_disks.intersection(x["device"] for x in backup_storage["disks"]):
            issues.append("VM and backup destination share a physical disk")
    for job in inventory["backup_jobs"]:
        selected = str(plan["vmid"]) in str(job.get("vmid") or "").split(",")
        excluded = str(plan["vmid"]) in str(job.get("exclude") or "").split(",")
        if job.get("enabled") and (selected or (job.get("all") and not excluded)):
            issues.append("Existing backup job would select the new VM; reconcile it before provisioning")
    return issues


def provision(plan: dict, approval_hash: str, state_path: Path) -> dict:
    """Guarded one-time creation; on any partial failure retain state for review."""
    validate_plan(plan)
    inventory = inspect(plan["node"])
    issues = blockers(plan, inventory)
    if issues:
        return {"status": "blocked", "blockers": issues, "remote_mutations": 0}
    vmid = str(plan["vmid"])
    if any((Path("/etc/pve") / kind / (vmid+".conf")).exists() for kind in ("qemu-server", "lxc")):
        raise BootstrapError("VMID became occupied; refusing creation")
    image = Path(plan["image_path"])
    expected = plan["image_sha256"]
    if not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise BootstrapError("Verified official image SHA256 is required")
    with image.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise BootstrapError("Image checksum mismatch")
    info = strict_json(command(["qemu-img", "info", "--output=json", str(image)]))
    if info.get("format") != "qcow2" or info.get("backing-filename") or info["virtual-size"] > plan["disk_gib"]*GIB:
        raise BootstrapError("Unsupported cloud image or image exceeds target disk")
    command(["qemu-img", "check", str(image)])
    public_key = Path(plan["ssh_public_key_path"])
    key_text = public_key.read_text().strip()
    if len(key_text.splitlines()) != 1:
        raise BootstrapError("Exactly one authorized public key is required")
    fields = key_text.split()
    if len(fields) < 2 or fields[0] != "ssh-ed25519" or len(base64.b64decode(fields[1], validate=True)) != 51:
        raise BootstrapError("One authorized Ed25519 public key is required")
    state = {"status": "creating", "plan_sha256": approval_hash, "vmid": plan["vmid"], "steps": []}
    private_json(state_path, state)  # Exclusive creation prevents an unnoticed rerun.
    def mutation(args: list[str]) -> None:
        try:
            command(args, timeout=600)
        except (BootstrapError, subprocess.TimeoutExpired):
            state["status"] = "operation_failed_or_unknown"
            state["failed_operation"] = args[:2]
            with state_path.open("w", encoding="utf-8") as stream:
                json.dump(state, stream, indent=2)
            raise
        state["steps"].append(args[:2])
        # The state file was created by this run; do not replace an unrelated file.
        with state_path.open("w", encoding="utf-8") as stream:
            json.dump(state, stream, indent=2)
    create = ["qm", "create", vmid, "--name", plan["name"], "--cores", str(plan["vcpu"]),
              "--sockets", "1", "--cpu", "x86-64-v2-AES", "--memory", str(plan["memory_mib"]),
              "--balloon", "0", "--ostype", "l26", "--scsihw", "virtio-scsi-single",
              "--net0", "virtio,bridge="+plan["bridge"]+",firewall=1", "--agent", "enabled=1",
              "--ciuser", "fincopilot", "--sshkeys", str(public_key), "--ipconfig0", "ip=dhcp",
              "--ide2", plan["storage"]+":cloudinit", "--serial0", "socket", "--vga", "serial0",
              "--onboot", "0", "--tags", "fincopilot;development",
              "--description", "Synthetic-only bootstrap; application not deployed; plan "+approval_hash]
    if plan.get("vendor_data_volume"):
        vendor = plan["vendor_data_volume"]
        if not re.fullmatch(re.escape(plan["storage"])+r":snippets/fincopilot-[0-9]+-vendor\.yaml", vendor):
            raise BootstrapError("Invalid scoped cloud-init vendor-data volume")
        create += ["--cicustom", "vendor="+vendor]
    mutation(create)
    kind = next(x["type"] for x in inventory["storages"] if x["id"] == plan["storage"])
    mutation(["qm", "importdisk", vmid, str(image), plan["storage"], "--format", "qcow2" if kind == "dir" else "raw"])
    config = api(f"/nodes/{plan['node']}/qemu/{vmid}/config")
    unused = [v for k, v in config.items() if k.startswith("unused")]
    if len(unused) != 1 or not unused[0].startswith(plan["storage"]+":"):
        raise BootstrapError("Imported volume cannot be identified; preserve partial VM for review")
    backup_option = "1" if plan.get("backup_enabled", True) else "0"
    mutation(["qm", "set", vmid, "--scsi0", unused[0]+",discard=on,iothread=1,ssd=1,backup="+backup_option, "--boot", "order=scsi0"])
    if info["virtual-size"] < plan["disk_gib"]*GIB:
        mutation(["qm", "resize", vmid, "scsi0", str(plan["disk_gib"])+"G"])
    mutation(["qm", "start", vmid])
    state["status"] = "provisioned_awaiting_guest_baseline"
    with state_path.open("w", encoding="utf-8") as stream:
        json.dump(state, stream, indent=2)
    return state


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    discover = sub.add_parser("inspect")
    discover.add_argument("--node", required=True)
    discover.add_argument("--out", type=Path, required=True)
    render = sub.add_parser("render-vendor")
    render.add_argument("--hostname", required=True)
    render.add_argument("--runtime-script", type=Path, required=True)
    render.add_argument("--out", type=Path, required=True)
    check = sub.add_parser("check")
    check.add_argument("--plan", type=Path, required=True)
    check.add_argument("--inventory", type=Path, required=True, help="Diagnostic only; apply always reinspects live state")
    apply = sub.add_parser("apply")
    apply.add_argument("--plan", type=Path, required=True)
    apply.add_argument("--approved-plan-sha256", required=True, help="Exact reviewed plan bytes; does not replace maintainer authorization")
    apply.add_argument("--state", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "inspect":
            private_json(args.out, inspect(args.node))
            print(json.dumps({"status": "inventory_written", "remote_mutations": 0}))
            return 0
        if args.action == "render-vendor":
            private_text(args.out, vendor_data(args.runtime_script.read_text(encoding="utf-8"), args.hostname))
            print(json.dumps({"status": "vendor_data_written", "remote_mutations": 0}))
            return 0
        raw = args.plan.read_bytes()
        plan = strict_json(raw.decode("utf-8"))
        validate_plan(plan)
        if args.action == "check":
            issues = blockers(plan, strict_json(args.inventory.read_text(encoding="utf-8")))
            outcome = {"status": "blocked" if issues else "capacity_check_passed", "blockers": issues, "remote_mutations": 0}
        else:
            actual = hashlib.sha256(raw).hexdigest()
            if args.approved_plan_sha256 != actual:
                raise BootstrapError("Reviewed plan hash mismatch; no remote operation attempted")
            outcome = provision(plan, actual, args.state)
        print(json.dumps(outcome, indent=2, allow_nan=False))
        return 2 if outcome["status"] == "blocked" else 0
    except (BootstrapError, OSError, ValueError, KeyError, StopIteration, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"status": "error", "error_type": type(exc).__name__,
                          "message": str(exc) if isinstance(exc, BootstrapError) else "Operation failed; private details suppressed; inspect any partial state"}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
