# Development environment plan

Status: `baseline_ready_for_review`, 2026-12-02 UTC; independent acceptance pending.
Source baseline: `13853e0fe993e641083920753cc0eac24c24d9b6` on `main`.
Implementation branch: `infra/proxmox-bootstrap`.

The maintainer subsequently selected **4 GiB RAM,20 GiB disk and no backup for
now**. This supersedes the earlier illustrative minimum and backup capacity
requirement. The compact plan retains4 vCPU,3GiB host memory reserve and8GiB
storage reserve. Live preflight passed before staging. The guest/runtime
baseline is deployed and validated; no application deployment is claimed.

The maintainer initially requested infrastructure preparation, then instructed the agent
to check access again and begin implementation. This authorizes the bootstrap
tooling and discovery work described here. Exact provisioning/ingress scope is
not accepted by this initial assessment. Historical evidence below is retained;
the later explicit compact-profile instruction is the current provisioning scope.

## Candidate configuration

| Profile | vCPU | RAM | SSD-backed guest disk | Intended use |
|---|---:|---:|---:|---|
| Owner-selected compact | 4 | 4 GiB | 20 GiB | Initial guest/runtime baseline; backup deferred by owner |
| Minimum | 4 | 8 GiB | 80 GiB | One developer, sequential tests/builds |
| Balanced | 8 | 16 GiB | 120 GiB | Full stack and isolated review/test projects |
| Advanced | 12–16 | 32 GiB | 250 GiB | Concurrent builds/tests; unsuitable for current documented host |

The selected compact target uses an existing private bridge,
official Ubuntu 24.04 cloud image, VirtIO, guest agent, named SSH operator and
Docker Compose baseline. Guest data is synthetic-only. No GPU/LLM or live bank
provider is needed. Database/cache/broker/admin interfaces remain private.
Exact node, VMID, datastore, lease and approved public-key path stay in the
restricted inventory/plan outside Git. The owner-approved compact plan SHA256
is `f34aed6160d548df83b407b1f38592f24661a604d838de47a24d8a7ac35a7082`.

## Initial directly verified constraints before compact-profile approval

Protected Vault-backed SSH access succeeded on the renewed attempt. No vault
credential, SSH policy, certificate validation, account or permission changed.
The earlier access blocker is resolved.

Current host: PVE 9.3.1, kernel 7.0.14-31-pve, i7-3770 with 4 physical cores /
8 logical CPUs, 31.24 GiB usable RAM. Final dedicated preflight at
2026-12-02T01:32:16Z observed 7.86 GiB MemAvailable. Earlier full inventory and
preflight samples had 7.97 and 8.07 GiB respectively; the initial full inventory
showed zero swap used. These are separate observations.

| Storage role / type | Verified free physical space | Assessment |
|---|---:|---|
| Existing SSD filesystem used for VM images | 28.46 GiB | Too small for 80 GiB plus growth reserve |
| System SSD thin pool | 17.86 GiB | Actual thin data free; metadata 2.66%; too small |
| Separate SSD conventional LVM group | 16.47 GiB | Unallocated extents, not guest filesystem free; too small |
| Healthy system SSD backup filesystem | 15.11 GiB | Too small for full-disk backup policy |
| HDD group and backup filesystem | Substantial free bytes | Excluded: 1,792 reallocated, 4,304 pending and 4,304 uncorrectable sectors |

These are capacities in distinct pools/filesystems and cannot be added together
to justify a single disk. SMART status is a current indicator, not a guarantee.
The selected example private candidate uses the first SSD filesystem for the
VM and a physically separate system SSD for backups; both fail capacity checks.

Read-only live preflight returned:

- RAM: need 11.00 GiB available including 3 GiB host reserve; have 7.86 GiB.
- VM disk: need 96.06 GiB physical space including 16 GiB reserve/metadata;
  have 28.46 GiB.
- Backup: need 96.00 GiB including reserve; have 15.11 GiB.
- Remote mutations: **0**.

Existing backup jobs use explicit guest lists; the candidate guest is absent.
Their routing, retention and schedules were preserved. Four stopped VMs were
identified. Read-only filesystem block accounting measured about108.7GiB
allocated to their four image files in total. Their purpose is not confirmed;
their disks were not treated as disposable and no cleanup or reuse was attempted.
Stopping already-stopped VMs cannot recover RAM. Guest memory reservations and 24-hour history
were inspected; reducing a guest limit is not assumed to free physical memory.

## Earlier capacity proposal, superseded by the owner's compact scope

The earlier8/80GiB proposal required a healthy VM datastore with at least96.06GiB
available under this policy, a distinct healthy backup destination with at
least 96 GiB, and enough actual host MemAvailable for an 8 GiB VM plus reserve.
Options are additional storage, explicitly approved cleanup/migration of
identified data/workloads, or a different host. A reduced service/VM profile
would require a revised scope; it cannot be labeled a verified full-stack VM.
No existing guest shutdown, deletion, disk resizing or hardware purchase was
performed. The compact selection removed this capacity blocker.

After resources are identified, review the exact plan/hash, image provenance,
node/VMID/network, package versions, backup/retention and rollback. Re-run live
preflight, create only the approved guest, verify trusted management access,
install/test the pinned guest/runtime baseline, and run IB-01–IB-20 as applicable.
Enable autostart only after guest validation. Any partial apply failure requires
inspection of its private state journal; no automatic volume deletion.

Review remains LAN/VPN-only. Public DNS, ingress, TLS credentials, router changes
and external reviewers require the exact route/access scope to be agreed.
If a Portal entry is later included, update both card catalogues, access registry
and Caddy gate together with an initial LAN/VPN policy; path deployments require
their own path policy. No such changes have been made.

The Phase 0 application still lacks deployable source/Compose. Guest bootstrap
does not complete P0-02, whose prerequisite P0-01 is not accepted. No manifest
task has been dispatched or accepted by this infrastructure assignment.

## Current deployed baseline and handoff

- 4vCPU,4096MiB fixed RAM,20GiB virtual disk on the healthy SSD filesystem;
  VirtIO, guest agent, named SSH operator and DHCP with preserved MAC.
- Ubuntu24.04.5 LTS; kernel6.8.0-151-generic after package updates and a
  controlled reboot. Guest root filesystem has15.69GiB available.
- Docker Engine29.10.1, Compose CLI plugin5.8.1, containerd2.4.2 and Buildx0.39.1.
  The actual compatible package versions are pinned in the installer.
- Private key-only SSH verified; root/password logins denied. UFW permits SSH
  from the approved management subnet; an isolated off-subnet test confirmed
  SSH blocking while ICMP confirmed the test link worked. No published container
  port, database, public route or application endpoint exists.
- A real Compose container and its volume survived a guest reboot. Synthetic
  test resources were removed after validation. Installer repeat preserved
  package versions; local log rotation/live-restore are active.
- VM autostart is enabled. The existing PVE monitor now covers the new guest;
  all7 new guest/filesystem/telemetry checks are healthy. Existing monitor
  thresholds, backup lists and notification delivery policies were preserved.
- Backups are deferred by the owner. The new disk has `backup=0`; no backup
  job or restore test was created. DHCP reservation remains an owner/network
  follow-up; the address and SSH identity survived the controlled reboot.
- Post-deployment host sample:5.86GiB MemAvailable and25.55GiB free on the VM
  datastore. Existing guests and their files were not resized, stopped or removed.

Owner access on the configured control computer: `ssh fincopilot-dev`.
Project deployment directories exist under `/srv/fincopilot`, `/etc/fincopilot`
and `/var/lib/fincopilot`. They contain no application or banking credentials.
The next application task remains governed by the existing manifest and review
process; this bootstrap does not accept P0-01/P0-02 or start another task.
