# P0-02 — Development Infrastructure Report

Status: `completed`. Accepted by the maintainer's «Продолжай» after the P0-02
review handoff on2026-12-02 UTC. Reviewed90-file source manifest digest:
`6b0bc83e85717ab8c8bab974e575a12fae0edd1ee99c48178a9ccee3e4763fef`.
Its immutable private copy is retained outside Git on the control host and VM.
The submission/review evidence below is preserved; no Git commit is invented.
Base commit: `13853e0fe993e641083920753cc0eac24c24d9b6`.
Branch: `phase-00/p0-02`; Windows source and `/srv/fincopilot/source` on the
existing development VM. Implementation commit pending (author identity unset).

## Pre-implementation audit and continuation checkpoint

Invocation: maintainer continuation after accepting P0-01 in chat, 2026-12-02 UTC.
The accepted P0-01 source manifest is identified in its report. The existing
source/tools/locks, owner-key SSH, Docker and Make doctor were verified on the VM.
No other task or concurrent agent owns this change. Prior index and working
patches were preserved privately; no existing work was reset or committed.

Baseline: Ubuntu24.04.5 x86_64, Python3.12.3, Docker29.10.1, Compose5.8.1;
Node24.22.3/pnpm10.34.9/uv0.13.12 available. At03:14 UTC the VM had3421MiB
MemAvailable,16GiB filesystem free, no containers/volumes, only SSH and local DNS
listeners. P0-01's service commands were intentionally unavailable. No existing
database or application requires migration. P0-02 is selected by manifest order
with its sole hard dependency accepted. Phase1 remains unauthorized.

## Implementation plan and scope

Reuse the approved4vCPU/4GiB/20GiB guest; backups remain owner-deferred.
Implement pinned PostgreSQL, Redis, RabbitMQ and development Keycloak with
private networking, bounded resources, persistent volumes and generated local
credentials. Separate application/migration/identity DB roles. Bind only OIDC to
loopback; add no Portal/DNS/NAT or shared-host change. Make service commands real;
unimplemented application migrations/seeding/reset must fail explicitly.

Verify configuration failures, health, real DB persistence, least privilege,
authentication, network bindings, environment/target reset guards and resource
headroom. Update required environment docs and Proposed ADR-010/012. Application
API/web/worker remain owned by P0-03/04/12; no placeholder claims readiness.

## Documentation impact assessment

| Trigger | Document/action | Current state / owner |
|---|---|---|
| Service startup/config | Root README, .env.example, infrastructure README, development runbook | Done; exact commands, unavailable app targets, recovery and secret boundary documented |
| Environment boundaries | ADR-010 and environment-isolation document | Done; ADR remains Proposed for independent review |
| Broker choice | ADR-012 proposal | Done; worker semantics remain P0-12 |
| Accepted dependency/progress | P0-01 report, manifest, ROADMAP | Maintainer acceptance recorded; P0-02 in review |
| Compact capacity/risk | This report; existing P0DOC-002 | Measured below; formal register remains P0-11 |
| Product, financial/privacy requirements | AGENTS, vision, original phase and protocols | Reuse unchanged; no new financial behavior |

## Rolling-wave planning assessment

Phase0:1/16 accepted;2/16 projected if P0-02 is subsequently accepted. No50%,75%
or closure milestone. Phase1 specification and Phase2 draft exist; existing
PLAN-01-001/PLAN-02-001 remain sufficient. No future implementation pack generated.
P0DOC-001 remains optional before product/UI choices; P0DOC-002 receives measured
capacity evidence here and returns under P0-11. No new material scope proposal.

Required document checks: passed at submission. Links, Python syntax, required
files, ignored private files and bounded credential scan passed on90 source
files with0 skipped. No mandatory current-task document remains missing. Existing
P0DOC-001/002 are retained, not duplicated; no new optional documentation proposal
or material product/financial requirement change. ADR-010/012 require review and
must not be represented as independently Accepted.

## Implemented components and source handoff

- Root `compose.yaml`: four pinned dependencies plus a small pinned local OIDC
  gateway. Internal dependency network, health-based ordering, resource/log
  limits, named persistent volumes and instance labels. No fake API/web/worker.
- `infrastructure/compose/`: empty-volume PostgreSQL roles/schema/guard bootstrap,
  Redis private configuration, RabbitMQ memory/disk limits, Keycloak readiness
  probe and fictional realm import, Caddy's sole static Keycloak upstream.
- `scripts/dev-stack.py`: generated mode0600 local environment; fixed local
  Docker socket/project/file, sanitized process environment, host/ownership/
  database guards, redacted diagnostics, real service lifecycle commands.
- `scripts/verify-infra.py` and10 safety unit tests: actual protocol, permission,
  port/network/health and persistence evidence; fail closed with no fabricated
  application functionality. Makefile includes the new interfaces/checks.
- Required root/setup/environment/decision docs updated. Unrelated-project test
  rows removed from the two older reports at the maintainer's instruction; those
  checks were not run or counted for this task.

Windows and VM source are synchronized with LF normalization, per-file SHA256
and a previous-manifest concurrent-edit guard. The final90-file manifest/archive
is held outside Git in `/srv/fincopilot/deployment-records` and the control host's
private task directory. No private `.env` was transferred to the control checkout.
Git history still has the recorded base commit; author identity remains unset,
so no implementation commit, invented identity, push, PR or CI run is claimed.

## Runtime versions and measured capacity

The official registry manifest indexes were inspected before use and pinned by
digest in Compose: PostgreSQL17.12-bookworm, Redis8.12.0-alpine,
RabbitMQ4.4.1-alpine, Keycloak26.8.2 and Caddy2.11.9-alpine. Installed Linux tooling
remains the audited baseline. Image acquisition uses the Docker host network;
no paid/cloud inference or financial provider call occurred.

At05:51 UTC after the verified restart:

| Service | Docker memory usage | Configured limit |
|---|---|---|
| PostgreSQL |27.62MiB |512MiB |
| Redis |5.434MiB |128MiB |
| RabbitMQ |76.46MiB |512MiB |
| Keycloak |399.4MiB |1024MiB |
| OIDC gateway |9.711MiB |64MiB |

Sum of this sample:518.625MiB; combined caps2240MiB. Guest MemAvailable2782MiB,
no swap; root filesystem available14,235,414,528 bytes (about13.26GiB).
Docker reported1.945GB images (including the prior BusyBox),176.7MB container
writable layers,79.45MB across3 volumes, no build cache. No OOM-killed container
was observed. CPU samples are point observations, not a workload benchmark.

This establishes dependency fit on the owner-selected4vCPU/4GiB/20GiB guest,
not capacity for concurrent application builds/API/web/workers or larger data.
The phase's4vCPU/8GB minimum and8vCPU/16GB comfortable profiles remain planning
assumptions. No resize or backup-policy change was made. P0-03/04/12 must measure
their real workload; P0-11 revisits the compact-resource risk under P0DOC-002.

## Test evidence

All commands below ran on the designated VM unless a control-host method is
explicitly identified. Successful final checks returned exit0.

| Test / criterion | Command or actual method | Result |
|---|---|---|
| P0-02-TEST-001 | `make bootstrap`, `make config`; verifier's explicit `/dev/null` env Compose config | Valid generated config; missing required values rejected; no expanded secrets printed |
| P0-02-TEST-002 | `make up` from initially empty VM container/volume inventory | Four dependencies became healthy; final gateway healthy with real HTTP access |
| P0-02-TEST-003 / T-014 | `make verify-infra` creates an owned synthetic table/marker, `compose restart`, waits healthy, reads marker, cleans own table | Marker survived real restart; guard unchanged; runtime DML passed, ALTER denied |
| P0-02-TEST-004 | Verifier inspects actual `NetworkSettings.Ports`, labels, network membership and DB role flags; real authenticated SQL | Only gateway127.0.0.1:18080 published; four dependencies internal-only; app/migrator/identity non-superuser and non-bypass; runtime cannot DDL/edit guard/connect identity DB |
| P0-02-TEST-005 | Actual negative CLI fixture plus unit cases for production/staging/live; `make reset-demo` equivalent after live target verification | Non-demo rejected before any sudo/Docker call (sentinel absent); correct target reports unavailable/exit2 and deletes nothing |
| Full repository regression | `make verify` |39 tests passed:7 foundation,22 VM-bootstrap,10 stack safety;0 skips on Linux; doctor/syntax/90-file scan/frozen offline locks passed |
| OIDC protocol | `make verify-infra` |Real fictional-user authorization-code/PKCE exchange, RSA signature, issuer/audience/nonce/expiry checked; no token persisted; not a frontend/browser test |
| Cache/broker authentication | Same verifier |Redis PONG with password; NOAUTH without; RabbitMQ authenticator accepts generated credential, no guest/admin-tag account |
| Safe ordinary shutdown/recreation | Operator script invokes bootstrap/down/up with an owned test table and compares volume creation metadata and private-env hash in memory |Bootstrap preserves secrets; all3 original named volumes retained after down; marker/secrets survive container/network recreation; own table removed |
| Actual network access | `ss -lntp`; control-host socket checks to known VM ports5432/6379/5672/8080/9000/18080 |No LAN connection succeeded; only new host listener127.0.0.1:18080 |
| Owner access | Temporary owner-key `ssh -N -L 127.0.0.1:18080:127.0.0.1:18080 fincopilot-dev`, control-host OIDC discovery |Canonical issuer returned through tunnel; temporary tunnel closed |
| Secret/ownership boundary | Safety suite and final source inspection |Mode/symlink/invalid secret/foreign volume+network/wrong marker/lost env/ambient Docker target cases reject; actual.env ignored and untracked |

No application integration, tenant/RLS, financial invariant, production provider,
AMQP message-delivery, frontend browser, live-customer or CI result is claimed.
Application `migrate`, `seed`, `reset-demo`, `build`, integration/security/client
generation targets remain explicitly unavailable until their owning tasks.

## Discoveries, corrections and architecture deviations

Initial four-container health was insufficient for host reachability: Docker29
accepted the requested Keycloak mapping on the internal bridge but stored no
actual mapping. The first live OIDC check failed. The final design adds Caddy on
private plus normal loopback-ingress bridges; only Caddy is host-published and
has normal host egress. The four dependencies keep their internal-only network.
Tests now inspect actual bindings and perform HTTP instead of trusting requested
configuration. This is the phase's existing reverse-proxy pattern, scoped to
private development; no shared Caddy/Portal route or exposure policy was changed.
See [Docker's upstream discussion](https://github.com/moby/moby/discussions/53256).

During implementation an unquoted tmpfs list caused a mount-path startup error;
quoting corrected it. The protocol test initially rejected Keycloak's Secure
localhost cookies; its narrowly tested localhost policy now matches documented
browser behavior without changing the identity provider's cookie flags. A test
also initially classified PostgreSQL's valid `must be owner of table` rejection
as an unexpected failure; it now recognizes that ownership denial. These failed
attempts are not counted as passes. The final complete live verifier passed.
RabbitMQ's initial1024-file-descriptor warning was corrected with65536 soft/hard
nofile limits and a healthy recreated container.

Upstream Keycloak development/deprecation warnings and Redis scheduler-stall
warnings were observed; they are not application latency measurements. No
production, HA, throughput or audible/AI benchmark claim follows. The compact
resource profile is an owner-authorized deviation from illustrative sizing;
functional/security requirements were retained.

## Contracts, migrations and rollback / forward-fix

Application DB `fincopilot_demo`, schema `app`: runtime `fincopilot_app`, DML-only
default grants for objects created by `fincopilot_migrator`. No domain tables or
Alembic history yet. `infra.environment_guard` is admin-owned and readable but
not writable by runtime/migrator. Identity uses its own `keycloak_dev` database
and role; PostgreSQL PUBLIC connection/schema rights were removed as documented.

Container endpoints: `postgres:5432`, `redis:6379`, `rabbitmq:5672` with vhost
`fincopilot_demo`, Keycloak `keycloak:8080`. Canonical issuer:
`http://localhost:18080/realms/fincopilot-dev`; client `fincopilot-web`, public
authorization-code/S256 PKCE, localhost3000 redirects only. Internal JWKS transport
vs canonical issuer requires explicit P0-05 integration; never relax validation.

Empty-volume provisioning is not an application migration. Existing volumes are
never reinitialized or removed by these tools. Rotating `.env` alone does not
rotate existing database/identity/broker passwords; recover original secrets if
lost, or arrange a separately reviewed recovery. `make down` rolls back runtime
containers/networks while retaining all data. Future forward fixes to schema
must use reviewed migrations; no destructive reset shortcut is provided.

## Security, privacy and financial integrity review

Generated secrets stay mode0600 on the VM and outside source snapshots/Git.
Scripts never evaluate dotenv as shell, inherit arbitrary Docker/Compose targets,
or print generated passwords; local Docker/root administrators remain trusted.
Container environments are not a production secret vault. Gateway runs without
capabilities, as uid1000, with read-only root and ephemeral writable directories;
admin API and automatic TLS/certificate acquisition are disabled. Only its fixed
Keycloak upstream is configured; no access log or external routing was added.

All identity/probe data is generated and fictional. No real financial data,
production banking credential, financial calculation, consent/access policy,
money movement, cloud inference or unrelated GPU service is involved. UFW/SSH,
Proxmox guest resources, existing monitoring and owner-deferred backups are
preserved. No Portal card, public route, DNS, router or NAT was changed.

## Acceptance evidence and remaining ownership

| Acceptance item | Evidence / state |
|---|---|
| Documented infrastructure startup |Actual bootstrap/config/up/status/down/recreation; five final healthy containers |
| Health and persistent database |Full live verifier and recreation probe |
| Private secrets/network/least privilege |Actual generated ignored env, auth/role/binding checks and LAN/tunnel tests |
| Fail-closed reset |Negative CLI before Docker and actual valid-target unavailable result |
| Environment and production proposal |Runbook, ENVIRONMENT_ISOLATION, Proposed ADR-010/012; no AWS provision |
| Required reports/docs and honest limitations |This report, root README, Makefile, manifest and ROADMAP synchronized |
| Independent acceptance |Maintainer acceptance against the source manifest above; implementing agent did not self-accept |

| Item | Impact / owner | Next action / reopening condition |
|---|---|---|
| P0-02 independent review, including Proposed ADRs |Required for dependent task acceptance; maintainer |Review final source snapshot and evidence; record decision against actual revision |
| API/web/worker, migrations, dataset and reset |P0-03/04/07/10/12 |Implement under existing task dependencies; add only relevant least-privilege credentials/readiness links |
| Production hardening/security/retention/backup design |P0-11 and later production gate |Development-only scope; no certification or production waiver |
| Compact workload capacity |P0-03/04/12 then P0-11 |Measure actual workloads before concurrency/data-scale claims; propose changes if limits are exceeded |
| Git implementation commit |Author identity unset; maintainer |Select legitimate repository author before committing/pushing; no identity fabricated |

## Handoff and review outcome

Required deliverables and current-task tests are ready for independent review.
P0-03/05/12 receive the connection/role/issuer contracts above and the runbook.
P0-04 remains separately eligible after accepted P0-01. P0DOC-001 returns before
product/UI choices; P0DOC-002 receives measured dependency-fit evidence but keeps
application concurrency as unverified. No planning milestone is crossed.

No second implementation task was started. Phase0 is not complete and Phase1
remains unauthorized. Next safe action is independent P0-02 review; this agent
does not accept its own task or automatically begin the backend task.
