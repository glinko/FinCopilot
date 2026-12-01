# Infrastructure Bootstrap — Development, Testing and Review Environment

**Version:** 0.1  
**Status:** Proposed reusable infrastructure-agent specification; not an execution authorization  
**Repository location:** `docs/implementation/INFRASTRUCTURE_BOOTSTRAP.md`  
**Audience:** Codex, infrastructure agents, maintainers and future development orchestrators  
**Primary target:** Self-hosted Linux VM on Proxmox VE  
**Current reference project:** Financial Copilot

## 1. Mission and boundaries

Prepare a reproducible, secure and maintainable environment in which a developing product can be deployed, tested, demonstrated and reviewed by its maintainers. The environment must support incremental releases from a Git repository, automated tests, recovery, and remote review without depending on the session of the agent that originally created it.

This specification is intentionally reusable across projects. The actual application stack, ports, runtime versions and service requirements must be discovered from the target repository. Financial Copilot is the initial reference deployment, not a hard-coded limitation of the bootstrap process.

The maintainer has indicated the availability of a Proxmox server, an owned domain and an external IP address. Treat these as available capabilities to confirm, not as permission to access, reconfigure or publish anything. A home-lab network may also include a MikroTik gateway, existing reverse proxy such as Caddy, local DNS and a VPN such as Tailscale. Reuse compatible existing infrastructure only after confirming it is present and authorized. Do not assume a particular node, subnet, domain, IP address, router configuration, amount of free storage or administrative access.

### Required outcome

- An approved, appropriately sized Linux VM with persistent storage, secure management access and documented network configuration.
- A reproducible OS/runtime baseline, required packages, container tooling and project-specific development dependencies.
- An isolated application/test environment, capable of deploying the available repository revision or a clearly identified placeholder when application code does not yet exist.
- A review URL with appropriate access control and HTTPS, if a remotely accessible URL is requested and feasible.
- A versioned infrastructure configuration, operational runbook, acceptance evidence and a safe handoff to developers and reviewers.

### Out of scope by default

Production deployment, live customer or bank data, permanent public administrative access, hosting arbitrary third-party workloads, changing unrelated VM or host settings, purchasing resources, installing production provider credentials, developing application features, or automatically starting the next implementation task. Each requires separate authorization and applicable project gates.

For Financial Copilot, this environment is synthetic/demo-only. Explicitly approved isolated provider sandbox experiments may be enabled when required by the corresponding task. A sandbox must never silently fall back to production. Public HTTPS does not turn a review system into a production system.

## 2. Relationship to repository development

Read root and applicable nested `AGENTS.md`, `PROJECT_VISION.md` (or the equivalent product description), relevant phase specs, accepted ADRs, the current implementation manifest, `EXECUTION_PROTOCOL.md`, `DOCUMENTATION_LIFECYCLE.md` and relevant dependency reports.

For Financial Copilot, this specification complements Phase 0 section 0.12 and `P0-02_INFRASTRUCTURE.md`. Distinguish the two layers:

| Layer | Owner / scope |
|---|---|
| Environment bootstrap (this document) | Real VM provisioning, guest baseline, network, access, review ingress, operational validation and handoff. |
| P0-02 — Development Infrastructure | Repository-owned Compose configuration, DB roles, service health checks, application bootstrap commands and reproducible developer environment. |
| P0-03 through P0-15 | Application implementation, security, CI, integration and demo verification according to task scope. |
| Later production phase | Separate approved infrastructure, data policies, production security and commercial readiness. |

A bootstrap may be planned independently of P0-01, and a separately authorized VM baseline can be provisioned before application code exists. It does not make P0-02 complete. If P0-02 is assigned, obey its start and acceptance dependencies. Do not modify the task graph, invent a task ID or mark a manifest task accepted merely because a VM exists. Link the infrastructure report from P0-02 and subsequent deployment-related reports when applicable. If infrastructure work warrants a separate tracked task, propose it to the maintainer and follow the manifest migration/review process.

Do not duplicate existing working IaC, scripts, Compose services or deployment procedures to match this example. Record mappings and reconcile material changes before execution. If the project is already deployed somewhere, inventory and preserve that environment rather than automatically creating a competing one.

## 3. Agent execution contract and mandatory approval gates

**The first response to a bootstrap assignment must be a sizing proposal and a consolidated discovery questionnaire. Do not create a VM or change infrastructure in the first response.** Use confirmed context instead of asking the maintainer to repeat it. If the maintainer has already answered some questions, show those as confirmed and ask only for missing details.

```mermaid
flowchart TD
    A[Read project requirements] --> B[Offer three sizing profiles and request missing resources/access]
    B --> C{Authorized read-only discovery possible?}
    C -->|Yes| D[Inventory Proxmox and existing network/services]
    C -->|No| E[Request sanitized inventory or provide manual discovery instructions]
    D --> F[Reconcile sizing and draft deployment plan]
    E --> F
    F --> G{Maintainer approves exact scope?}
    G -->|No| H[Stop or revise plan]
    G -->|Yes| I[Provision VM and configure guest]
    I --> J[Validate private baseline]
    J --> K{Review exposure explicitly approved?}
    K -->|No| L[Private review only]
    K -->|Yes| M[Configure approved DNS ingress and TLS]
    L --> N[Deploy current revision or labeled placeholder]
    M --> N
    N --> O[Run acceptance tests and document actual evidence]
    O --> P[Independent review and handoff]
```

### Gate A — discovery and access

Ask for the information in sections 4 and 5. Read-only discovery requires authorization and access to the relevant resources; absence of a connector or a credential is a blocker, not permission to circumvent it. If only a sanitized inventory is available, label findings as supplied rather than directly verified. Do not scan an entire LAN or internet-facing address range to discover resources.

### Gate B — provisioning approval

After discovery, present a concrete plan including VM/node/storage choices, estimated host resource impact, networking, access model, package and runtime choices, data boundaries, changes to shared infrastructure, costs (if any), rollback steps and tests. Request explicit approval of the chosen configuration and allowed operations before creating or modifying resources. Keep this approval scoped to the identified environment and operations. A prior approval of a size tier does not authorize arbitrary host, router or DNS changes.

### Gate C — exposure and external changes

Before creating public DNS records, NAT/port forwards, reverse proxy routes, certificates requiring DNS credentials, public webhooks or external CI runners, confirm the exact intended hostname, route, access policy and changed resources. A single approved plan may cover these operations if it describes them explicitly. No implicit permission follows from owning a domain or public IP.

### Gate D — acceptance

Run validation and generate the handoff report. The implementing agent reports the actual outcome and stops at review. An authorized independent reviewer or maintainer accepts the work. A working private VM may be accepted as a private environment if external review was not required; missing mandatory public-review or other requirements must remain visible blockers. Do not advertise placeholder deployment as a functioning application.

## 4. Hardware sizing — propose alternatives before provisioning

Use the following initial profiles for a typical containerized web application with a relational database, cache, worker and identity service. The values are VM allocations, not dedicated physical-core guarantees. Adapt after repository inspection, host inventory, expected dataset size, simultaneous builds/tests and concurrency requirements. For a different project, keep the three-tier comparison but recalculate resource estimates. Do not treat the illustrative limits as measured capacity.

| Parameter | Minimum / Lean | Recommended / Balanced | High-capacity / Advanced |
|---|---:|---:|---:|
| vCPU | 4 | 8 | 12–16 |
| RAM | 8 GiB | 16 GiB | 32–64 GiB |
| Guest SSD-backed storage | 60–80 GiB | 100–150 GiB | 250–350 GiB |
| Network | 1 virtual NIC, VirtIO where supported | Same; optional isolated test VLAN | Same; separate test network if required |
| OS | Supported Ubuntu Server LTS or approved equivalent | Same | Same |
| GPU | None | None | None by default; separate approval if needed |
| Intended use | Basic stack, single developer, sequential checks | Full development stack, one review deployment and moderate integration tests | Parallel test/build workloads, larger synthetic datasets, optional isolated CI test resources |
| Trade-offs | Limited disk/build headroom; optional monitoring may need disabling | Best initial balance for this project | More host contention; may be unnecessary and should be justified by workload |

Recommended initial Financial Copilot profile: 8 vCPU, 16 GiB RAM, 100–150 GiB SSD-backed storage, provided the Proxmox host can spare them. The minimum and recommended tiers extend the Phase 0 sizing assumptions. No LLM or GPU service is required for Phase 0. A high-capacity VM does not replace isolation between independent environments or parallel CI jobs.

Before selecting a profile, quantify:

- Host CPU capacity and current load; memory available after existing guests, host services and ZFS ARC (if applicable); existing overcommit policy.
- Usable storage, thin provisioning and actual free physical capacity; SSD/HDD characteristics, snapshots, backup growth and database I/O contention.
- Expected build cache, container image/log volume, synthetic transaction history, concurrent tests and reviewers. Reserve sufficient headroom and agree on monitoring thresholds.
- Whether the review VM should also compile/run tests or receive artifacts built elsewhere. Prefer external CI for expensive builds if the minimum tier is selected.
- Network bandwidth/latency, outbound package access and whether the chosen VLAN can access required dependencies.

Do not allocate all free host resources, resize existing workloads, change ZFS parameters or reserve GPU passthrough without explicit authorization. If none of the tiers fit, propose a reduced service profile, a different host, or separate build/test workloads instead of forcing the deployment.

The sizing proposal must explain what will work, what is limited, approximate resource impact, and how to scale later (RAM/vCPU expansion, larger disk or separate database/test runner), with actual observed capacity shown separately from estimates.

## 5. Discovery questionnaire and resource/access inventory

The agent asks the maintainer to confirm the following in one coherent request before provisioning. Never request a password, private SSH key, unrestricted API token or DNS credential in a chat or Markdown file. Ask for access availability, account role and the approved secure delivery method, not the secret value.

| Area | Required questions / information |
|---|---|
| Project | Which repository and branch/commit? Current development phase? What must be testable now? Which dependencies and OS versions are required by the repository? |
| Proxmox | Management endpoint (provided securely), version, node/cluster, authorized resource pool, free VMID or naming policy, CPU architecture, available VM template/image, API/CLI access method. |
| Hardware | Actual CPU capacity/load, RAM headroom, available disk/datastore, storage type, snapshot and backup support, other workloads that must not be disturbed. Which sizing option is preferred? |
| Network | Approved bridge/VLAN, subnet, DHCP reservation or static private IP, gateway, DNS, NTP, IPv6 status, egress restrictions and MTU if relevant. Which network segments may access the VM? |
| External connectivity | Is the external IP static or dynamic? Is it directly routed, behind NAT or CGNAT? Are inbound connections possible and already in use? Is IPv6 routable? Confirm actual topology before making changes. |
| Domain / DNS | Which owned domain and review subdomain may be used? Who controls authoritative DNS? Existing A/AAAA/CNAME, wildcard DNS, local split DNS, existing certificate/ACME configuration and allowed changes. |
| Edge ingress | Existing Caddy/Nginx/Traefik or another proxy? Where is it hosted? Which services already use ports 80/443? Who may modify router/NAT/firewall or proxy config? |
| Private access | Existing LAN, VPN (e.g. Tailscale), ACLs, SSH bastion, identity-aware proxy? Who needs SSH vs browser-only review? Should review be private, invite-only via internet, or explicitly public demo? |
| Credentials | Is scoped Proxmox access available? Guest SSH public key and approved management identity? Scoped Git repo or registry access? DNS/router access only if required? Who creates and rotates credentials? |
| Runtime and CI | Docker/Compose or accepted alternative? Existing GitHub Actions, trusted runner, container registry and build artifacts? Is a new runner necessary? Expected tests and concurrency? |
| Data / backups | Allowed data classification; synthetic/sandbox only for this project. Backup target, retention, recovery objective, encryption requirements, restore-test permission and maintenance window. |
| Limits | Resource/cost ceilings, permitted egress, acceptable downtime, change window, allowed external services, excluded resources and explicit stop conditions. |
| Review / handoff | Authorized reviewers and expected URL, access expiry, notification method, who approves deployments and who maintains the VM afterward. |

If the maintainer prefers to provision Proxmox or DNS personally, provide a parameterized plan and exact commands or UI steps appropriate to the verified platform version, then continue from the verified guest baseline. Do not require Proxmox admin access merely to deploy an application over SSH.

### Access minimization

| Resource | Preferred access model |
|---|---|
| Proxmox | Scoped API token or authorized operator actions limited to designated pool/node, VM and storage operations; no general root access by default. |
| VM | Dedicated named user, SSH public key, least privilege; controlled sudo for bootstrap operations only as required. |
| GitHub / registry | Read-only deploy credentials scoped to the repository/artifact, or another approved short-lived mechanism; deployment identity separate from source-code write/review identity. |
| DNS | Scoped credential for the authorized record/zone, or maintainer-performed change. Avoid broad DNS account credentials. |
| Router / reverse proxy | Narrow approved change set; preferably maintainer applies shared-edge configuration when broad admin access would otherwise be required. |
| Reviewers | Individual or scoped application/gateway authentication; browser access alone must not grant shell access. |

Credentials should be provisioned using a secret manager, protected environment injection, agent-compatible secure credential mechanism or a maintainer-controlled interactive process. Do not commit credentials, private keys, API tokens, passwords, public-IP inventory if private, or real infrastructure topology to a public repository. Disable shell tracing around secret handling, sanitize logs and avoid passing secrets in process arguments. Treat Docker daemon access, membership in the `docker` group and broad sudo as privileged host access.

## 6. Read-only discovery and deployment plan

With explicitly authorized access, inspect only the agreed resources. Record versions, availability, network constraints and dependencies. Prefer Proxmox API queries or operator-provided inventory; use approved SSH/CLI only where necessary. Examples of relevant guest-level checks include `uname -m`, `lsb_release -a` or `/etc/os-release`, `lscpu`, `free -h`, `lsblk`, `df -h`, `ip addr`, `ip route`, `ss -lntup`, and runtime version checks. These are illustrative commands, not permission to connect to a host.

For existing Proxmox, inspect the authorized node, storage, VMIDs, cloud-init template and bridge configuration, and verify no hostname/address conflict. Confirm whether guest OS packages and images can be obtained from trusted upstream repositories. Do not disable TLS verification to work around certificate or connectivity problems.

Inspect repository instructions, lockfiles, runtime version files, Compose definitions, migration and seed commands, health endpoints, `.env.example`, CI workflows, IaC and deployment docs. Establish the intended application revision. If the repository is unavailable, prepare a generic baseline plan only and mark project-specific deployment as blocked.

### Plan to present for approval

```yaml
# Illustrative plan; fill only with verified or explicitly proposed values.
# Never put secrets here. Keep sensitive inventory in approved restricted storage.
environment: review
purpose: synthetic-development-and-review
repository_revision: pending_verification
vm:
  platform: proxmox
  node: to_confirm
  vmid: to_confirm
  name: project-review
  vcpu: 8
  memory_gib: 16
  disk_gib: 120
  datastore: to_confirm
  os: supported-ubuntu-lts
network:
  bridge: to_confirm
  vlan: to_confirm
  address_mode: to_confirm
  management_access: private-vpn-or-lan
  review_access: private-by-default
  hostname: to_confirm
  external_ingress: disabled
services:
  runtime: docker-compose
  application_revision: pending_verification
  optional_components: []
data_policy: synthetic_only
backup_target: to_confirm
approved_changes: []
approval_reference: pending
rollback_plan: pending
```

The submitted plan must additionally list exact resources to create/modify, estimated disk/network/CPU impact, access roles and delivery mechanisms, exposure matrix, dependencies and alternatives, potential downtime, rollback steps, expected test evidence, and any unresolved assumptions. Request approval before changes. Do not store sensitive infrastructure inventory in Git by default; commit a sanitized template and keep environment-specific values in authorized restricted storage.

## 7. Target architecture and exposure model

```mermaid
flowchart LR
    DEV[Developer or authorized coding agent] --> VPN[Private LAN / VPN / bastion]
    OPS[Infrastructure maintainer] --> VPN
    VPN --> PVE[Proxmox management]
    VPN --> SSH[Guest SSH]
    PVE --> VM[Dedicated Linux review VM]
    SSH --> VM
    REVIEW[Authorized browser reviewer] --> EDGE[Approved HTTPS ingress / access gate]
    EDGE --> APP[Application endpoint]
    subgraph VM[Dedicated Linux review VM]
      APP --> API[Application API]
      API --> DB[(Private database)]
      API --> CACHE[(Private cache / broker)]
      WORKER[Background worker] --> DB
      WORKER --> CACHE
      IDP[Development identity service] --> API
    end
    GH[Git repository / trusted CI artifacts] --> VM
    VM --> BACKUP[Approved backup destination]
```

The edge proxy may already exist outside the VM, or it may be installed in the VM if that is appropriate and explicitly approved. The diagram does not require exposing Proxmox, SSH, databases, queues or administrative consoles to the internet.

### Review connectivity options — select one with the maintainer

| Mode | Architecture | When appropriate |
|---|---|---|
| A — Private review (default) | LAN/VPN + private DNS, HTTPS where practical, no new WAN forwards | Internal development and trusted reviewers; simplest and lowest exposure. |
| B — Controlled internet review | Existing edge reverse proxy + owned subdomain + TLS + authentication/allowlist; private VM upstream | Remote browser reviewers without VPN, explicitly authorized access. |
| C — Approved tunnel / alternative ingress | Existing authorized outbound tunnel or access service + TLS + authentication | No usable inbound ports, CGNAT, or existing edge constraints. Requires review of provider terms and data flows. |

A valid public IP does not prove public inbound connectivity, and multiple services cannot independently consume the same public TCP port on the same IP without appropriate multiplexing/routing. Prefer existing HTTPS ingress with host-based routing over a separate port-forward for every application. Do not expose the Proxmox management service as a substitute for a review URL.

## 8. VM provisioning procedure (after approval)

1. Verify approved node, pool, VMID, name, datastore, resource availability and network again immediately before applying changes. Check the existing environment and change approval for drift.
2. Prefer a supported official Linux cloud image and Proxmox cloud-init workflow, or an existing trusted maintained template. Verify source and available checksums/signatures. Use a supported Ubuntu Server LTS release compatible with the project. Ubuntu 24.04 LTS is a reasonable reference where compatible; do not upgrade hosts or select a new distribution solely because it is newer.
3. Create a dedicated QEMU/KVM VM with the approved CPU, memory, virtual disk, network bridge/VLAN and storage configuration. Use VirtIO networking/storage where supported and appropriate. Select CPU type based on portability/migration requirements; avoid blindly forcing host-specific CPU flags. Enable the guest agent, if supported. Avoid nested virtualization unless justified.
4. Configure cloud-init or equivalent with hostname, authorized SSH public keys, named guest identity and approved network parameters. Ensure secrets are not embedded in reusable cloud-init templates, repository files, shell history or guest image metadata.
5. Start the VM and verify console access, guest IP, SSH host key through a trusted channel, network reachability, DNS, time synchronization and cloud-init completion. Retain a known-good administrative access path before tightening controls.
6. Apply supported guest OS security updates and approved reboot if required. Do not run host-wide upgrades on Proxmox as part of guest provisioning. Record actual package and OS versions.
7. Configure guest filesystem and storage layout, sufficient space for DB volumes, images and logs, and appropriate log rotation. Use persistent named volumes rather than storing critical state in ephemeral containers. Use separate test database/volume names for destructive tests.
8. Add only approved guest-level firewall and access rules, confirm the resulting connectivity from expected locations, and verify unauthorized access is denied. Do not modify global firewall policy or disable existing protection as a shortcut.
9. Create a baseline snapshot only if supported and authorized, record its identifier and limitations. A snapshot is not a backup; preserve independent backup/restore procedures.

Where the existing VM meets the approved requirements, reuse it rather than create a duplicate. Record which resources are new versus reused.

## 9. Guest software and package baseline

Install only what the verified project needs. Select supported, compatible versions, use trusted signed package repositories and lockfiles where available, and record versions and install commands. Prefer package-manager installation or an audited official procedure rather than unreviewed `curl | sh` scripts. No unnecessary privileged services.

| Category | Baseline / candidate software | Requirement |
|---|---|---|
| OS management | OpenSSH server/client, CA certificates, curl, git, sudo, time synchronization, cloud-init where used, QEMU guest agent | Required as applicable to the chosen guest/template. |
| Build utilities | make, compiler/build-essential, pkg-config, archive utilities, jq, rsync | Install when needed by bootstrap/build/test workflows. |
| Container runtime | Docker Engine, CLI, Compose v2 plugin, Buildx (if needed) | Financial Copilot default; use accepted equivalent for another project. |
| Python | Project-compatible Python, uv, virtual environment support | Required for host-side development only when not contained in images; use actual lockfiles. |
| JavaScript | Project-compatible Node.js and pnpm | Required for host-side builds only when not contained in images; use actual lockfiles and packageManager setting. |
| Networking / diagnostics | iproute2, DNS tools, openssl, selected monitoring utilities | Minimum needed for validation and troubleshooting. |
| Reverse proxy | Caddy or accepted existing proxy | Install only if the approved ingress plan needs a new proxy. |
| Browser testing | Playwright browser/runtime dependencies or compatible test image | Add when E2E tests require them; prefer isolated test containers. |
| Observability | Existing collector/agent or Prometheus/Grafana/OpenTelemetry components | Optional at baseline; align with P0-13 and approved resource budget. |
| Infrastructure automation | cloud-init, Ansible or OpenTofu tooling in the approved control environment | Prefer existing repository conventions; do not run unreviewed apply plans. |

For Financial Copilot, PostgreSQL, Redis, RabbitMQ, development OIDC (Keycloak or accepted equivalent), FastAPI, Next.js and Celery workers should normally run from repository-managed Compose services with pinned images/build definitions. Do not install duplicate host-native database/broker instances or recreate application schemas manually. No GPU driver or LLM runtime is required for the initial baseline.

Never use `latest` indiscriminately for reproducible builds. Do not copy production configuration or `.env` from another environment. Document any package upgrades, service restarts or reboot requirements. Keep host OS and application runtime dependencies separately reproducible.

## 10. Network, DNS, HTTPS and reviewer access

### 10.1 Private network baseline

- Assign a stable private address using an approved DHCP reservation or static configuration. Verify gateway, DNS and subnet conflicts. Prefer existing approved VLAN or segmentation; restrict lateral movement to required dependencies.
- Keep management access on a trusted private LAN/VPN/bastion. SSH uses authorized keys, no direct root login and no password authentication once key-based access and recovery access are verified. Do not expose hypervisor management (typically TCP 8006) to the public internet.
- Container DB/cache/broker/admin services must use private networks and must not have publicly reachable listeners. Prefer no host port publishing unless needed. If a local tool requires a listener, bind to loopback or the explicitly approved private interface and test actual reachability.
- Docker port publishing and firewall behavior can bypass ordinary UFW expectations. Inspect both container bindings and effective host/edge policy. Verify actual ingress from an authorized external/private test location rather than relying on configuration text alone.

### 10.2 Domain and public-IP integration

For an approved internet-facing review route, propose a dedicated hostname such as `review.<owned-domain>` or `<project>-review.<owned-domain>`. These are placeholders, not actual domain assignments. A public IP can usually be shared with existing services through an edge reverse proxy. Reuse that proxy if compatible rather than taking over 80/443 or reconfiguring existing routes.

1. Verify actual WAN topology, authoritative DNS, existing DNS records, router/NAT configuration, external IPv4/IPv6 reachability, dynamic-address behavior, and approved hostname.
2. Prepare the exact DNS record (A/AAAA/CNAME as applicable), intended target, TTL, prior value and rollback. Do not create an AAAA record unless the IPv6 route is functional and secured. Do not alter apex/wildcard records unnecessarily.
3. For inbound HTTP/TLS routing, request only the required edge port changes, typically TCP 443 and TCP 80 if necessary for the chosen certificate challenge/redirect. NAT must target the authorized edge, not expose the guest broadly. If existing edge already receives these ports, add only the approved hostname route.
4. Choose TLS issuance method supported by actual topology. HTTP-01/TLS-ALPN challenges require appropriate inbound reachability; DNS-01 can be used without exposing the certificate-issuing server but does not itself create an application route. Use a scoped DNS credential only where necessary. Private environments may use an approved internal CA or another validated private TLS solution; do not instruct reviewers to ignore browser certificate warnings.
5. Configure proxy routing and appropriate forwarded headers, upstream timeouts, request/body limits, logging redaction and health endpoints. Trust forwarded identity/client IP headers only from approved proxies; do not allow origin bypass. Validate config before reload and preserve other routes. Keep OIDC issuer/callback URLs consistent with the approved hostname and identity architecture.
6. Enable authentication for the review environment (approved VPN policy, access gateway, application OIDC, or other explicitly reviewed mechanism). No anonymous access by default. Prefer individual identities, expiring invitations, role-based access and a visible non-production banner. Admin consoles and debugging endpoints remain private. Search-engine `noindex` is optional hygiene, not access control.
7. Verify DNS externally and from intended internal networks, HTTPS validity/renewal readiness, HTTP redirect when configured, reviewer authentication and protected routes. Check for IPv6 exposure, direct origin access and unintended open ports. If internal hairpin NAT is unavailable, consider existing split DNS instead of disruptive router changes.

### 10.3 Exposure matrix — default policy

| Interface/service | Permitted reachability |
|---|---|
| Proxmox management | Approved management network only |
| Guest SSH | Authorized private management network/VPN only |
| Review HTTPS | Approved reviewers; internet ingress only after explicit approval |
| Application API | Via approved HTTPS route or private service network; no unnecessary separate public port |
| PostgreSQL / Redis / RabbitMQ | Private container network or explicitly scoped private maintenance path |
| OIDC login endpoints | Only those required for the approved login flow; management/admin private |
| Grafana / Prometheus / dashboards | Private authenticated management access |
| Webhooks | Disabled by default; exact signed endpoint may be enabled in an approved later sandbox task |
| Docker socket / remote daemon | Never public; privileged access restricted |

Provider webhook ingress, if later required, must be designed separately from the reviewer login gate: only the exact verified callback route may bypass the reviewer gateway when necessary, and it must use provider-specific signature/replay verification and minimal rate-limited exposure. No blanket authentication bypass for API routes.

## 11. Repository access and initial application deployment

Do not expect application code to exist before implementation. Check the current branch/commit, actual build commands, dependency definitions and available Compose services. Do not invent missing functionality.

### Mode A — bootstrap before application code exists

- Install and verify the guest/runtime baseline.
- If approved, create a minimal placeholder health/review page clearly labeled `Infrastructure ready — application not deployed` and isolate it from future app volumes. The placeholder must not claim the financial platform works.
- Document prerequisites still pending, including P0-02 Compose definitions and app startup commands. Hand off the working VM and instructions to deploy the first valid revision later.

### Mode B — application repository is deployable

- Clone or obtain an approved artifact using scoped access. Verify the repository/registry, branch/commit, artifact digest where available and that there are no untrusted scripts to execute without review.
- Use a dedicated project directory (e.g. `/srv/<project>` or the accepted existing convention), separate environment configuration and restricted secret storage. Do not deploy from an arbitrary dirty working tree.
- Build or pull the selected revision using actual README/Makefile/CI commands. Use the repository's `.env.example` as a template, generate non-default development secrets securely, and validate configuration without printing secret-expanded output to logs.
- Use actual Compose definitions and migration/seed procedures. Examples from Phase 0 include `make bootstrap`, `make up`, `make migrate`, `make seed`, `make test`, and `make down`; verify availability and semantics first. Guard migrations and seeds against wrong-environment targets. Never use `down -v`, reset or destructive migrations as routine redeploy steps.
- Deploy synthetic data only, verify dependency health, application readiness, test identity and review access. When the project has no database or service, do not fabricate one solely to satisfy the reference stack.
- Record commit/artifact identifier, deployed version, migration revision, health results, configuration reference (without secrets), and previous rollback target.

### Environment separation

If the VM serves both development and review, isolate the stable reviewed deployment from developer/test activity using distinct Compose project names, networks, DBs/volumes, configuration, test identities and resource limits. The stable review route points only to a selected approved revision; developers should not be able to break it by running integration tests against its database. Do not treat branch-specific public preview environments as authorized by default. Separate VMs are preferable when trust boundaries, resource contention or workload isolation require them.

## 12. Build, test and review workflow

The environment should be usable both manually and by a future authorized development orchestrator. Align with the existing manifest-driven workflow, independent task review and documentation lifecycle.

```mermaid
flowchart TD
    A[Approved repository revision or PR] --> B[Build and run CI checks in isolated runner]
    B --> C{Required checks passed?}
    C -->|No| D[Report failure; keep existing review release]
    C -->|Yes| E{Deployment authorized?}
    E -->|No| F[Prepare candidate and stop]
    E -->|Yes| G[Deploy pinned artifact to review environment]
    G --> H[Run health checks and smoke tests]
    H --> I{Checks passed?}
    I -->|No| J[Rollback or approved forward recovery]
    I -->|Yes| K[Publish restricted review link and release metadata]
    K --> L[Independent product/technical review]
```

### Initial/manual operation

Provide documented, repeatable commands for deploy, status, logs, smoke tests, rollback and stop. Use actual repository targets instead of introducing a second unrelated deployment system. Specify whether deploy restarts services, performs migrations or changes seeds. Verify service and container restart persistence.

### Future automated operation (design, not authorization)

Propose a protected deploy workflow from GitHub Actions or the approved orchestrator (e.g. n8n/custom coordinator) when development automation reaches that stage. Separate build/implementation identity, deployment identity and acceptance/reviewer identity. The manifest selects the task; the deployment workflow selects a reviewed revision under explicit policy. One deployment lock per review environment, bounded retries, time/cost limits, audit trail and stop/rollback capability are required.

Do not register a privileged self-hosted runner for untrusted PRs or fork code on the Proxmox host or a long-lived review VM. Prefer hosted or isolated disposable runners; if a self-hosted runner is justified, use a separate trust boundary, tightly scoped credentials and approved job restrictions. Never expose the Docker socket or hypervisor token to an untrusted build. Secrets are injected only to authorized jobs. A green CI result, successful preview or accepted task is not independent authorization for production deployment or the next task.

If CI or orchestration is not yet implemented, document the integration contract and defer actual automation under the documentation lifecycle. Do not invent a passing CI run or deploy automatically just because a commit was pushed.

## 13. Operational reliability, backup and recovery

- Establish an approved snapshot/backup policy based on available Proxmox/storage facilities, test data needs and agreed RPO/RTO. Propose daily backups with a short retention window as a starting point only; confirm capacity, encryption, destination and ownership. Treat a snapshot on the same storage as distinct from an independent backup.
- Keep infrastructure definitions, configuration templates and deployment commands in Git. Environment-specific secrets, private topology and backup keys remain in authorized secret/inventory storage.
- Persist stateful service data across reboot/redeploy. Document DB-consistent backup procedure where applicable; a VM snapshot may be crash-consistent and not a verified database-consistent backup.
- Test a restore into an isolated target when authorized; never overwrite the running review VM or connect a restored VM with duplicate IP to the same network. Prevent stale credentials or deleted data from being unintentionally restored in later environments.
- Monitor CPU/RAM/disk usage, I/O, service health, certificate expiry, failed SSH/login attempts, backup status and application errors. Set thresholds after observing actual workload. Sanitize logs, avoid personal/financial data and ensure log rotation.
- Document update cadence, service ownership, approved maintenance window, alert recipients, backup status and escalation. Do not schedule unattended risky upgrades or external monitoring services without approval.

### Rollback strategy

Before every infrastructure or release change, capture relevant prior configuration and version identifiers. For failed deployments, restore the previous compatible artifact/configuration; database migration rollback must be explicitly tested or use an approved forward-fix plan. Never assume reverting an image automatically reverts its database schema. For network/edge changes, restore only affected routes/records and verify existing services. Delete newly provisioned resources only when the specific rollback action is authorized, targets are verified and data loss is understood. If a safe rollback is unavailable, stop and escalate rather than improvise destructive recovery.

## 14. Security and privacy checklist

- [ ] Approved target, access scope and network exposure recorded; least-privilege identities in use.
- [ ] SSH keys verified; no internet-exposed hypervisor, SSH or internal service endpoints.
- [ ] TLS verification maintained; approved review access policy enforced; no direct-origin bypass.
- [ ] No credentials or private inventory committed or included in reports, prompts, build output or logs.
- [ ] Container privilege and host mounts reviewed; no privileged containers or Docker socket mounts without approved need.
- [ ] Synthetic/sandbox-only data enforced; no production secrets, databases, financial payloads or live account connections.
- [ ] Review and test workloads isolated; destructive commands fail closed against non-demo/incorrect targets.
- [ ] Backup access restricted and retention documented; recovery path tested or explicitly unresolved.
- [ ] Repository, registry, OS and dependency sources verified; lockfiles/pinning honored where applicable.
- [ ] Unresolved security findings recorded and handled according to `AGENTS.md` and the execution protocol.

Security, access and financial-data boundaries are mandatory, not waivable for convenience. Do not grant the infrastructure agent standing production permissions. If a later phase introduces real customer data, the home-lab review environment is not automatically eligible; conduct a separate production readiness, compliance and security review.

## 15. Implementation outputs and documentation lifecycle

Prefer the existing repository conventions. The following is a proposed layout, not a mandate to move existing files or create empty modules:

```text
docs/
  implementation/
    INFRASTRUCTURE_BOOTSTRAP.md       # This reusable instruction
  infrastructure/
    ENVIRONMENT_PLAN.md              # Sanitized approved plan and resource assumptions
    DEVELOPMENT_ENVIRONMENT.md      # Actual installed versions, startup/test commands
    REVIEW_DEPLOYMENT_RUNBOOK.md     # Deploy, access, logs, troubleshooting, rollback
    NETWORK_AND_ACCESS.md            # Sanitized topology and access responsibilities
    BACKUP_AND_RECOVERY.md            # Actual backup/restore policy and evidence
    reports/
      INFRASTRUCTURE_BOOTSTRAP_REPORT.md
infrastructure/
  environments/
    development/                     # Existing or new approved configs
    review/                          # Only if genuinely separate and needed
  opentofu/                          # Existing IaC or approved reusable provisioning
  docker/                            # Existing application container configuration
scripts/
  bootstrap/                         # Idempotent guest setup, where justified
  deployment/                        # Actual deployment helpers, where justified
```

Do not commit real IP addresses, private hostnames, secret references that reveal credentials, or internal network inventory if repository access does not permit that disclosure. Use placeholders, environment variables and secure inventory references; provide the maintainer with sensitive connection details through an approved private channel. Keep configuration templates, dependency pins, reproducible provisioning and test procedures under version control. Scripts must be idempotent or have explicit guarded one-time steps. A second run should detect existing resources and avoid duplicate VM creation or destructive resets.

Apply `DOCUMENTATION_LIFECYCLE.md`: create/update mandatory documents in scope, propose material architecture/security changes and defer nonessential documents with an owner and trigger. Update README setup instructions and relevant ADRs if approved. Record all actual commands and exceptions. For a simple environment, several runbooks may be consolidated into existing documents with clear links; do not generate five overlapping documents merely to match a directory tree.

### Proposed integration into AGENTS.md

The maintainer or P0-01 agent should add the following short reference to the documentation map/execution rules (merge with current instructions, preserve newer changes and respect the repository's agent-instruction size limits):

> Before provisioning or materially changing a development, test or review environment, read `docs/implementation/INFRASTRUCTURE_BOOTSTRAP.md`. Follow its sizing and resource discovery, explicit authorization gates, reproducibility, security, validation and handoff requirements. This specification complements P0-02; it does not grant access, authorize public exposure, alter manifest dependencies or permit an agent to accept its own work. Report missing prerequisites and propose documentation updates through the documentation lifecycle.

If this document is adopted by a different project, replace the P0-02 reference with the appropriate task or deployment policy. Do not automatically edit AGENTS.md as part of infrastructure execution unless authorized.

## 16. Acceptance tests

Run only approved non-destructive tests on identified resources. Use controlled probes from authorized locations; do not scan unrelated hosts. Record exact command or procedure, target environment, exit code, actual observations and artifact/review references. `Not run`, `blocked`, `not applicable` and `failed` are distinct from `passed`.

| ID | Verification | Expected result |
|---|---|---|
| IB-01 | Approved scope and inventory | VM/node/storage/network choices match approved plan; no unauthorized resource changes. |
| IB-02 | Guest boot and resources | VM boots; observed CPU, RAM, disk and interfaces match approved profile. |
| IB-03 | OS and package baseline | Supported OS, required packages, runtime versions and trusted repositories verified. |
| IB-04 | Secure management | Authorized key access works; prohibited access paths denied; recovery path documented. |
| IB-05 | Network and DNS | Approved private IP, routing, DNS and time sync work; no address conflict. |
| IB-06 | Runtime smoke test | Approved container/runtime smoke workload starts and cleans up without affecting unrelated workloads. |
| IB-07 | Reproducibility | Re-run bootstrap dry-run or safe idempotency check; no duplicate VM or destructive changes. |
| IB-08 | Private service isolation | DB/cache/broker/admin/Docker interfaces are not externally reachable; effective Docker/host/edge bindings checked. |
| IB-09 | Review ingress (if required) | Approved hostname resolves, valid TLS works, expected access policy enforced, direct-origin bypass denied. |
| IB-10 | Unauthorized reviewer (if review enabled) | An unauthenticated or unauthorized test identity cannot access protected review content. |
| IB-11 | Repository/artifact verification (if deployable) | Running application corresponds to intended commit/digest and environment configuration. |
| IB-12 | Dependency and application health (if deployable) | Actual required services and health/readiness checks pass; placeholders are labeled correctly. |
| IB-13 | Synthetic-data boundary | Only authorized synthetic or approved sandbox configuration is present; no production credentials or live data. |
| IB-14 | Persistence | Controlled container/guest restart preserves approved persistent test state and restores service readiness. |
| IB-15 | Test isolation | Test/seed/reset operations target separate verified test resources, not the stable review database. |
| IB-16 | Rollback | Approved rollback procedure tested with a harmless change or disposable deployment; previous compatible state recovered. |
| IB-17 | Backup/restore | Approved backup and isolated restore verified, or specific missing capability explicitly blocks the required recovery level. |
| IB-18 | Observability | Basic resource/service checks, redacted logs and log rotation verified; monitor ownership recorded. |
| IB-19 | Secret leakage check | Repository diff and selected logs/reports contain no exposed credentials or unauthorized sensitive inventory. |
| IB-20 | Independent handoff | Another authorized developer/reviewer can use the documented access and deployment procedure without the original agent session. |

If application code is not ready, mark IB-11/12/15 and other genuinely app-specific checks as deferred or not applicable to the VM-baseline stage; they become mandatory for the application-review-ready stage. Do not skip security checks for an empty VM or placeholder review route.

## 17. Definition of Done and readiness levels

### VM baseline ready

- [ ] Maintainer approved the selected size and provisioning scope.
- [ ] Authorized VM is bootable and reachable via approved management path.
- [ ] OS, packages and runtime baseline are installed, versioned and tested.
- [ ] Persistent storage, network/access boundaries, update and recovery procedures are documented.
- [ ] Baseline tests and security checks are passed; blockers are explicitly documented.
- [ ] Infrastructure report and reproducible configuration are ready for independent review.

### Application review ready (additional criteria)

- [ ] Approved repository revision/artifact is deployed with required services.
- [ ] Application health, smoke tests and available required checks pass against synthetic data.
- [ ] Test resources are isolated from stable review state.
- [ ] Review access works for intended reviewers with appropriate authentication and TLS; unauthorized access is denied.
- [ ] Deployment and rollback procedure is documented and validated; backup/restore requirement is satisfied.
- [ ] Handoff contains actual URLs/access instructions via approved channels, release metadata, test evidence and known limitations.
- [ ] Independent reviewer or maintainer accepts the environment against the verified evidence.

### Explicit status semantics

Use `planned`, `blocked`, `provisioned`, `baseline_ready_for_review`, or `application_ready_for_review` in the infrastructure report, and record independent acceptance separately. These are local report descriptors, **not additional values for the existing implementation.yaml state machine**. When associated with a manifest task, use its actual schema and approved statuses. The implementing agent must not mark its own work `completed`.

Do not claim `application_ready` if there is only a placeholder, no successful application deployment, missing required acceptance tests or no approved review access. Do not claim public reachability if it was never verified. No readiness level in this document constitutes production readiness.

## 18. Infrastructure completion report template

Create or update the following report in the agreed documentation path. Use the shared implementation report template as well when this work is part of a tracked task. Reports must be sanitized. Private access details should be exchanged through the approved channel rather than committed.

```markdown
# Infrastructure Bootstrap Report

## Status and scope
- Environment purpose and readiness level:
- Task/phase reference (if any):
- Approval reference and authorized changes:
- Independent review status:

## Repository and baseline
- Repository / branch / deployed commit or artifact digest:
- Baseline revision and existing environment:
- Reuse versus new resources:

## Resource sizing
- Options presented:
- Selected profile and rationale:
- Verified host capacity and reserved headroom (sanitized):
- Actual VM resources and approved inventory reference:

## Installed components
- Guest OS and version:
- Runtime/package versions:
- Application/service versions:
- Reproducible configuration paths:

## Network and access
- Private management access method:
- Review mode and approved URL or restricted inventory reference:
- DNS/TLS status:
- Access controls and exposure verification:
- Credential handoff method (no secret values):

## Deployment and testing
- Deployment procedure and current release:
- Test commands, environment, exit codes and observed results:
- Acceptance test evidence (IB-01 through IB-20):
- Unavailable/deferred/failed checks:

## Operations and recovery
- Health checks and logs:
- Backup configuration and restore evidence:
- Rollback procedure and test result:
- Maintenance and responsible maintainer:

## Changes, risks and limitations
- Created/modified resources:
- Deviations from approved plan and approvals:
- Outstanding blockers and scope exclusions:
- Documentation impact assessment (create/update/propose/defer/no_change):

## Handoff
- Developer instructions:
- Reviewer instructions:
- Remaining prerequisites and responsible tasks:
- Independent review decision / reference:
```

## 19. Standard invocation and expected first response

The maintainer may invoke an infrastructure agent with a short prompt:

> Prepare a development, testing and review environment for this project using `docs/implementation/INFRASTRUCTURE_BOOTSTRAP.md`. Use my available Proxmox infrastructure, owned domain and external IP where appropriate. Read the repository instructions. First present minimum, recommended and high-capacity VM configurations, explain the trade-offs, and ask only for the missing inventory and access information. Do not provision or expose anything until the plan and scope are approved. Once approved, provision and validate the environment, document the reproducible setup, and stop at independent review.

The first agent response should contain: (1) known capabilities and unresolved assumptions; (2) the three sizing options adapted to the actual project; (3) a recommended tier and rationale; (4) a consolidated questionnaire and secure access requirements; (5) proposed review access mode and next approval gate. No real changes, guessed infrastructure addresses or requests to paste secrets. If all prerequisites and applicable approvals have already been established, verify their scope and recency and proceed only within them.

## 20. Reference documentation

Check official documentation against the actually installed product versions before executing commands. These resources are starting points, not a substitute for version-specific validation:

- Proxmox VE documentation: https://pve.proxmox.com/pve-docs/ (VM provisioning, cloud-init, storage and API).
- Ubuntu Server documentation: https://documentation.ubuntu.com/server/
- Docker Engine on Ubuntu: https://docs.docker.com/engine/install/ubuntu/
- Docker port publishing: https://docs.docker.com/engine/network/port-publishing/
- Docker firewall behavior: https://docs.docker.com/engine/network/packet-filtering-firewalls/
- Caddy HTTPS: https://caddyserver.com/docs/automatic-https
- Caddy reverse proxy: https://caddyserver.com/docs/quick-starts/reverse-proxy
- GitHub Actions documentation: https://docs.github.com/en/actions
- Project-owned `AGENTS.md`, phase specifications, approved ADRs and implementation task instructions.

The repository is the durable record of approved infrastructure decisions and reproducible procedures. Live infrastructure state, secrets and operational approvals must still be verified at execution time.
