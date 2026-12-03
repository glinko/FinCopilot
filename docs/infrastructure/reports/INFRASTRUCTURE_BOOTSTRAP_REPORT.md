# Infrastructure Bootstrap Report

Status: `baseline_ready_for_review` — 2026-12-02 UTC. Independent acceptance pending.
The infrastructure baseline is deployed. Financial Copilot application code is
not deployed and no phase/task has been accepted by this report.

## Scope, authorization and source

The owner requested Proxmox preparation, renewed access/discovery and implementation,
then explicitly selected **4GiB RAM,20GiB disk and no backup for now**. This
superseded the earlier8GiB/80GiB sizing assumption and backup capacity gate.
The current plan retains4vCPU,3GiB host RAM reserve and8GiB storage reserve.
No existing guest shutdown, deletion, resize, migration or hardware purchase occurred.

Source checkout: separate FinCopilot repository, branch `infra/proxmox-bootstrap`,
base commit `13853e0fe993e641083920753cc0eac24c24d9b6`. Implementation remains a
local reviewable change set; no push/PR or repository setting changed. Existing
AGENTS, financial invariants, phase documents and manifest dependencies were preserved.
The initial repository was documentation-only; there is no deployable application stack.

## Deployed environment

| Item | Actual result |
|---|---|
| Purpose | Private synthetic development/runtime baseline |
| VM allocation |4vCPU,4096MiB fixed RAM,20GiB virtual disk; VirtIO and guest agent |
| Storage |Healthy SSD filesystem; exact identifiers held in private inventory |
| OS |Ubuntu24.04.5 LTS amd64; kernel6.8.0-151-generic after updates/reboot |
| Docker Engine / CLI |29.10.1 /29.10.1 |
| Compose CLI plugin |5.8.1; real Compose execution verified |
| containerd / Buildx |2.4.2 /0.39.1 |
| QEMU guest agent |1:8.2.2+ds-0ubuntu1.18, active after reboot |
| Management |Named operator, authorized owner key, strict host-key verification; LAN/VPN SSH |
| Autostart |Enabled for the new VM only |
| Project directories |`/srv/fincopilot`, `/etc/fincopilot`, `/var/lib/fincopilot` |
| Application / review URL |Not deployed; no public/Portal route was added |
| Backups |Owner-deferred; new disk has `backup=0`; no backup job/restore test |

Docker package pins are embedded in the reviewed `guest-baseline.sh` and recorded
in the guest's root-only runtime-package-pins.txt. The official signed Docker apt
repository is used. An unexpected installed version stops the pinned installer.
The brief's Compose v2 terminology is implemented using the current Docker CLI
Compose plugin5.8.1; application compatibility remains a later P0-02 integration check.
No legacy application stack or hidden runtime fallback was introduced.

Official Ubuntu image:
`https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img`.
SHA256 from the official HTTPS manifest, independently checked against image bytes:
`04e8f2461a16a44e78a370284471f29616cdd9baf1893df25807b71f985b6c94`.
An existing template matched this exact digest and was reused without modifying
its original file; the task's partial upload was removed after the verified copy.
No unverified image was booted. The root-only staging cache is digest-named.

Owner-approved compact plan SHA256:
`f34aed6160d548df83b407b1f38592f24661a604d838de47a24d8a7ac35a7082`.
Exact node/VMID/address/MAC/key-path records and raw evidence remain in restricted
inventory outside Git. Owner access on the control computer: `ssh fincopilot-dev`.
The host key came through the pinned PVE administrative SSH and guest agent,
not an unauthenticated network key scan. The guest operator has administrative sudo.

## Implementation and actual evidence

- `bootstrap.py`: private read-only discovery, physical device/SMART/LVM/thin
  accounting, actual MemAvailable, selected-backup checks and explicit backup
  deferral, plan hashing, safe one-time creation and cloud-init vendor rendering.
- `guest-baseline.sh`: guest/OS guard, signed repository, exact package pins,
  bounded Docker logging and live-restore. Runs only in the designated Ubuntu guest.
- `guest-validate.py`: scoped SSH/firewall/logging setup and a disposable real
  Compose persistence check across guest reboot; ownership checked before cleanup.
- `.gitignore` and `.gitattributes`: private artifacts excluded; Linux shell LF preserved.
- Environment plan, operational README, this report and factual roadmap note.

| Verification | Command / method | Actual result |
|---|---|---|
| Local safety suite |`python -m unittest discover -s infrastructure/proxmox -p test_bootstrap.py -q` |22 passed |
| Same safety suite on PVE |Staged module and unittest discovery before creation |22 passed |
| Python / Bash syntax |Python compile; `bash -n` on the real host/guest |Passed |
| Live compact preflight |Current physical inventory,4GiB/20GiB/no-backup plan |No blockers before creation |
| Real VM creation |Guarded `qm create/importdisk/set/resize/start` |New guest booted; existing guests preserved |
| Guest software |cloud-init, package queries, Docker info/version, Compose version |Installed and active |
| Real Compose execution |Official BusyBox pulled, resolved to immutable digest, then `compose up --pull never` |Container ran without networking/capabilities/host ports |
| Reboot and persistence |Changed guest boot ID; same container ID; volume marker written only before reboot |Container autostart and persistence passed |
| Synthetic cleanup |Guarded Compose project/volume ownership check and cleanup |Test container and volume removed; zero running containers afterwards |
| Private network |Isolated temporary namespace/veth; ICMP positive control; SSH connect from off-subnet interface |Link worked; SSH blocked; namespace/interfaces removed |
| SSH authentication |Owner public key; separate password-only and root-login negative probes |Key login works; both negative probes denied |
| Effective exposure |sshd/UFW policy, `ss -lntup`, Docker bindings |Only SSH as an external TCP listener, allowed from approved management subnet |
| Installer idempotency |Pinned installer repeated in the real guest |Exit0; all package versions unchanged; Docker remained active |
| Log limits |Docker info and journald configuration |Local Docker log driver/live-restore active; bounded journal storage |
| Monitoring |Existing collector, read-only sample after registering only the new expected guest |7 new guest/filesystem/telemetry checks level0; timer active |

The smoke image was executed as
`busybox@sha256:73aaf090f3d85aa34ee199857f03fa3a95c8ede2ffd4cc2cdb5b94e566b11662`.
The persistent marker was not recreated by the container on startup. Its owning
Compose project was checked before disposable volume removal. No application
volume/database, recording, transcript or financial record was created or reset.

The first text-pipeline transfer of the final pinned shell installer appended
a trailing CRLF and returned an error after installation. It was replaced with
binary-safe SCP, LF bytes verified, and the actual installer repeated successfully
without version changes. Source shell LF and transfer instructions now address this.

cloud-init finished with no fatal errors and exit2 due solely to a recoverable
PVE-generated `user` string deprecation, scheduled for removal in cloud-init27.2.
This warning is retained in evidence; history was not cleared to manufacture exit0.
Docker/Compose, SSH, agent and reboot checks passed independently.

## Capacity, monitoring and changes to shared services

Initial direct inventory: PVE9.3.1/kernel7.0.14-31-pve, i7-3770 with4 physical/
8 logical CPUs and31.24GiB usable RAM. The initial8/80GiB plan correctly failed
RAM/storage/backup gates. Four stopped guest images occupy about108.7GiB but
were not treated as disposable. The owner-selected compact plan then passed.

Post-deployment host sample at02:21:13UTC:5.86GiB MemAvailable and25.55GiB free
on the VM datastore. Guest post-reboot root:15.69GiB available; monitor reports
14.3% used and4.7% inode use. These are observed samples, not future reservations.
The failing HDD was not selected for the new guest or a backup.

Only the new VM's autostart was enabled. The existing monitor configuration was
backed up root-only and one expected-guest entry added; optimistic concurrency
and unchanged backup settings were checked. Source configuration matches it.
Existing thresholds, schedules, backup selections, alarm state and notification
routing were preserved. Only read-only collection was invoked manually; no email
or notification send command was run. No Portal card, DNS, Caddy, NAT, router,
public exposure, GPU lease/model or independent scheduler was changed.

## Acceptance status

| Criterion | Evidence |
|---|---|
| IB-01 scope/inventory |Compact owner instruction, exact plan hash and direct inventory |
| IB-02–IB-07 guest/resources/packages/access/network/runtime/repeatability |Real boot, SSH, pinned installer and repeat check; VM creation is guarded one-time, not an existing-VM reconciler |
| IB-08 service isolation |Effective listeners, firewall, off-subnet negative probe and no published container ports |
| IB-09–IB-10 review ingress |Not applicable to this SSH-only private baseline; application route deferred |
| IB-11–IB-12 application deployment/health |Deferred; application not implemented |
| IB-13 synthetic boundary |Only synthetic smoke marker; no banking/provider/production credentials |
| IB-14–IB-16 persistence/test isolation/recovery |Guest reboot and isolated disposable project passed; original runtime/container state recovered |
| IB-17 backup/restore |Explicitly deferred by owner; not claimed passed |
| IB-18 observability |New guest covered by existing healthy monitor checks and bounded logs |
| IB-19 secret handling |Protected vault injection, no credential values in source/output; private artifacts outside Git |
| IB-20 independent handoff |Operational access documented; independent maintainer acceptance pending |

Readiness is VM/runtime baseline ready for review, not application or production
readiness. No GPU inference, speech latency measurement or financial feature test
was requested or claimed.

## Operations, limitations and rollback

Use `ssh fincopilot-dev`, sudo for Docker/admin operations, the operational README
and restricted inventory. Keep the VM MAC after restore. DHCP reservation was
not added because router configuration is outside this change; update the private
SSH address if a future lease changes. The address survived the controlled reboot.
No backup protection is claimed until the owner requests/configures it.

A future stop/removal requires checking this guest's persistent data and owner
scope. Do not delete volumes automatically. The private PVE journal identifies
this VM and its plan; the monitor backup is for reference. Remove only this
expected-guest entry if rolling back, preserving subsequent unrelated config.
Do not blindly restore shared configuration over newer owner changes.

## Documentation and rolling-wave assessment

Created/updated the environment plan, runbook, report, private artifact exclusions,
LF convention and factual roadmap note. Actual versions and tested commands are
recorded above. No accepted architecture, financial invariant or task dependency
was changed. The compact sizing and backup deferral are explicit owner decisions.

Phase0 manifest remains unchanged:0 independently accepted tasks evidenced out
of16. This separately authorized bootstrap does not complete P0-01/P0-02.
No50%/75%/closure milestone was reached. Existing Phase1 detailed baseline and
Phase2 draft remain future planning under PLAN-01-001/PLAN-02-001; no duplicate
proposal, future task implementation or orchestrator was created.

Remaining work: independent baseline review; P0-01 repository foundation and
subsequent application tasks under the manifest. Browser review/ingress, application
security/health and backup/restore belong to their explicitly selected scopes.
