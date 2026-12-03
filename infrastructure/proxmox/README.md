# Proxmox bootstrap

This implements discovery, capacity checks and guarded one-time VM creation.
The owner selected4GiB RAM/20GiB disk and deferred backups. That compact
configuration passed live checks. The guest/runtime baseline is now
`baseline_ready_for_review`. No Financial Copilot application is deployed.

The existing [bootstrap specification](../../docs/implementation/INFRASTRUCTURE_BOOTSTRAP.md)
governs scope, exact-plan approval, private access, testing and independent review.
This separately assigned environment bootstrap does not complete P0-01/P0-02
or change the implementation manifest.

## Commands

Requires Python 3.11+; no third-party Python packages. Discovery and apply run
on the authorized Proxmox node with its existing operator privileges. `check`
and unit tests can also run on a developer computer. Use protected credential
injection or an existing approved SSH identity; do not put credentials in a
plan, command argument, source, shell history or report.

Create inventory in a restricted directory outside the checkout:

```sh
python3 infrastructure/proxmox/bootstrap.py inspect \
  --node APPROVED_NODE --out /secure/inventory.private.json
```

`inspect` executes read-only PVE GET requests, filesystem/LVM queries and SMART
attribute reads. It writes only the explicitly named inventory file. It does
not run SMART self-tests or start/stop guests. Output includes private resource
names; the JSON is deliberately excluded from Git and created mode 0600.
Choose a new output filename for each assessment; existing files are not overwritten.

Copy `plan.example.json` to a private plan, then resolve all placeholders from
verified inventory and maintainer decisions. The example VMID is illustrative,
not reserved. Check the candidate:

```sh
python3 infrastructure/proxmox/bootstrap.py check \
  --plan /secure/plan.private.json --inventory /secure/inventory.private.json
```

Exit 0 means the **capacity check** passed, 2 means blocked, 1 means invalid
input or an inspection error. A recorded inventory is diagnostic; it cannot
authorize apply or replace fresh checks. This command never mutates PVE.

After the maintainer approves the exact plan bytes, provide that file's SHA256:

```sh
python3 infrastructure/proxmox/bootstrap.py apply \
  --plan /secure/plan.private.json \
  --approved-plan-sha256 REVIEWED_PLAN_SHA256 \
  --state /secure/bootstrap-state.private.json
```

The hash detects plan drift; it does not itself establish human authorization.
Use a bounded, authorized operator session. Do not start long-running apply
through a short-lived secret helper that may time out and leave its child alive.

Apply performs a new live inspection and refuses to proceed when resources,
disk health, backup placement, VMID/name or bridge prerequisites fail. It also
requires an existing, independently verified official Ubuntu 24.04 amd64 qcow2
image, its expected SHA256 from a trusted official manifest, no backing image,
and exactly one authorized Ed25519 public key. A familiar image filename alone
is not provenance. Downloads and image manifest/signature verification remain
operator prerequisites; the script does not fetch a mutable `current` image.

Optional cloud-init vendor data installs the guest agent and Docker baseline:

```sh
python3 infrastructure/proxmox/bootstrap.py render-vendor \
  --hostname fincopilot-dev \
  --runtime-script infrastructure/proxmox/guest-baseline.sh \
  --out /secure/fincopilot-vendor.yaml
```

Set the private plan's `vendor_data_volume` to its approved datastore snippet.
The JSON vendor data is valid cloud-config YAML with a `#cloud-config` header.
It retains PVE's named-user/public-key configuration. Package updates run only
inside the new VM. `guest-baseline.sh` refuses another hostname, OS,
architecture or virtualization type. Docker uses its official signed apt
repository. The versions verified on the real guest are pinned in the script
and passed explicitly to apt. An unexpected installed version requires review;
the script does not silently upgrade/downgrade it. A repeated real invocation
preserved every runtime version. Transfer shell files with SCP/SFTP; Windows
text pipelines can append CRLF even when the source is LF.

The guarded creation configures VirtIO, guest-agent support, cloud-init with
the `fincopilot` guest operator and SSH public key, private-bridge DHCP,
fixed memory and no automatic host boot. It imports/expands only the new
guest's image and boots that guest. With the optional vendor data, first boot
installs the Docker baseline. It does not install a database, OIDC or an
application, create a backup job, or configure ingress.

The immediate result is `provisioned_awaiting_guest_baseline`, never application
readiness. Verify the guest lease and host key through
the trusted PVE console/guest channel. Then use the approved package baseline:
QEMU agent, SSH/CA/git/curl/jq/make/rsync and pinned Docker Engine/CLI/Compose
packages from the official signed repository. Record exact OS/image/package
versions and validate the guest before enabling autostart. Actual installation,
firewall and restart results belong in the report. Backup is owner-deferred.

## Capacity and safety policy

- Supported compact request: at least4vCPU,4GiB RAM,20GiB guest disk. This is
  the owner's baseline selection, not measured full-stack application sizing.
- Default host RAM reserve: 3 GiB; a plan cannot reduce it below 2 GiB.
- Compact storage reserve:8GiB plus64MiB VM metadata; larger plans may use16GiB.
- Require physical space for full disk growth. Thin/sparse capacity does not
  manufacture free physical bytes; LVM free extents and thin-pool free data
  are measured separately. Thin metadata must be below 80%.
- SMART failure, pending/uncorrectable/reallocated sectors, unknown physical
  provenance and unverified disk health block placement. No destructive test
  or repair is run. This is a point-in-time health check, not a lifetime guarantee.
- With backups enabled, require a healthy destination with space for the full guest disk plus
  reserve, on a distinct physical device. This conservative policy does not
  establish backup frequency, encryption, retention or restore success; those
  remain exact-plan decisions and separate validation gates. Same-host copies
  also do not establish off-host disaster recovery. Owner-selected
  `backup_enabled:false` and `backup_storage:null` skip backup capacity and
  placement checks and set `backup=0` on the new disk. VM disk-health checks
  and existing-job protection remain enabled. No existing backup job is changed.
- An existing scheduled backup that would automatically include the new VM
  blocks creation until reconciled. Unrelated explicit selections are preserved.
- Never resize existing guests or pools, delete data, alter a router/proxy/DNS,
  reset a credential or manipulate GPU scheduling to make a check pass.

Apply is a guarded one-time operation, not a reconciler for an existing VM.
A repeated invocation cannot overwrite a guest or an existing state journal.
On failure, preserve any partial VM/volumes and the private journal; inspect
actual state before deciding on recovery. No automatic rollback deletes data.
The report must distinguish a failed command from an operation whose outcome
is unknown after a transport timeout.

## Validation

```sh
python3 -m unittest discover -s infrastructure/proxmox -p test_bootstrap.py -v
```

The real guest also passed `guest-validate.py prepare` followed by a controlled
guest reboot and `guest-validate.py verify`. Use the expected hostname and a
scoped private management CIDR. The script configures key-only SSH, a private
ingress firewall, bounded journal storage and an isolated Compose test project.
It pulls the official BusyBox smoke image, resolves its immutable digest before
execution and writes a synthetic marker once into a named volume. The running
container only sleeps; it cannot recreate the marker during reboot. Verification
requires a changed boot ID, the same container identity, preserved marker and
the expected volume ownership label before removing that disposable project.
No application database/volume is reset or deleted.

Current owner access on the control computer: `ssh fincopilot-dev`. The SSH
host key was obtained through the pinned PVE administrative channel, and guest
reboot preserved the identity. The guest operator has administrative sudo;
Docker is accessed through sudo. Exact address/key references are held in the
control computer's SSH configuration and restricted inventory, outside Git.

Tests exercise capacity exhaustion, disk provenance/health, backup isolation
and selection, thin metadata, existing guests, changed plan hashes, corrupted
images and preservation of private files. Unit tests alone do not establish VM
creation/package installation. The actual deployment, restart, network and
persistence evidence is in the [report](../../docs/infrastructure/reports/INFRASTRUCTURE_BOOTSTRAP_REPORT.md).
