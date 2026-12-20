# Financial Copilot

Current roadmap evidence — 2026-12-20: Phase 2/P2-25, 49 completed, 1 pending
and 2 in progress out of 52 listed steps. Public metadata uses committed source
`1bdb24c3ef00a45e6e97178dabddfbacf95cef49`; main retains 45 closures through P2-51.
The maintainer accepted [P2-25's isolated Plaid-through-Quiltt scope](https://github.com/glinko/FinCopilot/blob/1bdb24c3ef00a45e6e97178dabddfbacf95cef49/docs/implementation/phase-02/reports/P2-25_REPORT.md)
and deferred direct Plaid to [PLD-DIRECT-01](https://github.com/glinko/FinCopilot/blob/1bdb24c3ef00a45e6e97178dabddfbacf95cef49/docs/implementation/phase-02/PLD-DIRECT-01.md), outside the 52 listed steps.
P2-24 and P2-30 remain in progress; P2-52 remains pending. MX/Finicity have
partial hosted synthetic evidence; full route lifecycle/history evidence remains open.
The [daily audit](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-20.md)
confirms the existing valid projection and healthy 3da163c8 runtime, recorded
schema `p229_0070`, with 48 closures at release. The audit preserves the published
metadata and performs no application rollout or code merge. Phase 1/2 mandatory
denominators and percentages remain unset; Phase 2 acceptance stays separate.

Historical P2-46 checkpoint: Phase 2 had 35 of 52 listed steps completed. [Apple](docs/implementation/phase-02/reports/P2-46_REPORT.md), [Google](docs/implementation/phase-02/reports/P2-45_REPORT.md) and [Facebook](docs/implementation/phase-02/reports/P2-47_REPORT.md) were verified on an isolated issuer. The [shared release](docs/implementation/review-environment/reports/ROADMAP_PUBLICATION_EB45D5B.md) keeps these methods disabled. Direct Plaid and load tests remain deferred.

Historical published review — 2026-12-15: `review-p225-progress-d1e522d`, source
`d1e522dc3110efcb4ecf69f88bdae3f70d8c195c`, recorded schema `p225_0059`.
The [actual working-branch publication](docs/implementation/review-environment/P2-25_P2-42_PROGRESS_D1E522D.md)
and [daily reconciliation](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-15.md)
confirm Phase2/P2-41,29closed/21pending/2in_progress of52; P2-25 and P2-42 remain
in_progress. This runtime is ahead of main's6fe9385 implementation; main manifests
retain their source scope. No code merge, new closure or rollout occurs in this audit.
Phase acceptance, mandatory percentage, provider/load/CI-image limits stay separate.

Historical published review — 2026-12-14: `review-p225-progress-6fe9385`, source
`6fe93859637fe62d3754878f75714205868a6651`, schema `p225_0055`. Main now includes
accepted P2-39 and current default-off P2-25 progress; see the [actual release receipt](docs/implementation/review-environment/P2-25_PROGRESS_PUBLICATION.md).
Roadmap remains Phase2/P2-39,27closed/23pending/2in_progress of52; P2-25 is not
accepted and no hosted banking or cleanup success is inferred. ADR-030 is accepted
for Sandbox; provider, hosted CI/image-audit and load follow-ups remain explicit.
The [2026-12-14 audit](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-14.md)
confirms the healthy current reader/runtime and leaves the valid snapshot unchanged.

Historical metadata-only roadmap evidence — 2026-12-13: Phase2/P2-39,27 of52 listed steps closed,
23pending/2in_progress. Accepted P2-39 and the assigned, incomplete P2-25 are
recorded from local source `3df92e41e6814066418e201f791e4745ec2d91a1` without
merging or deploying that branch. [Metadata publication audit](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-13.md).
Main/runtime then remained the P2-38 integration below; mandatory percentage stayed null.

Published review/synthetic — 2026-12-12: `review-p238-e485daa`, main source `e485daa`, schema `p238_0053`. Six services, actual private/public browser, preserved data/security and Phase2/P2-38 26 of52 pass. [Publication evidence](docs/implementation/review-environment/P2-38_PUBLICATION.md). P2-39 capture is not activated; load remains deferred.

Historical verified checkpoint — 2026-12-12: P2-38 completed implementer_verified on `ae840d6`. Identity/enrollment contracts and separate manual management authority pass current 1818 Python / 531 frontend / 485 PG-broker, actual issuer/browser and protected full restore. 26 of 52 listed steps closed, 25 pending, 1 partial; mandatory percentage remains null. [Evidence](docs/implementation/phase-02/reports/P2-38_REPORT.md). The shared runtime at that checkpoint was the accepted P2-38 publication; load and external delivery/provider readiness remain separate.

Previous published review/synthetic — 2026-12-12: `review-p231-9769670`, source `9769670`, schema `p231_0052`. Six steady services and private/public browser checks pass; original data/security and human credentials remain. Roadmap: Phase2/P2-31,25 of52 listed closed; load and processing activation remain separate. See [publication evidence](docs/implementation/review-environment/P2-31_PUBLICATION.md). Earlier release/checkpoint paragraphs retain their historical scopes.

Previous verified checkpoint — 2026-12-12: P2-31 completed implementer_verified
on `9e2e8f5`. Selected-tenant participant management has confirmed role/status
changes, current administrator/session/version checks and atomic last-admin
protection. Actual 1,770 Python/531 frontend/476 PG-RabbitMQ scenarios, real
OIDC/browser, clean/upgrade/recovery/protected restore and static/API checks pass.
25 of 52 listed Phase 2 steps closed, 25 pending and 2 partial; mandatory progress
remains null. See [P2-31 evidence](docs/implementation/phase-02/reports/P2-31_REPORT.md).
Load remains deferred. No push, merge, Actions, deployment or phase acceptance.
Earlier checkpoints below preserve their historical source/result scopes.

Previous verified checkpoint — 2026-12-11: P2-22 is completed implementer_verified on
`b563599`. The customer can inspect current staff-analysis terms, their own
agreement and activity, and explicitly withdraw human-review access. Mixed
export/erasure and recovery preserve unrelated sources and global preferences;
withdrawal also works after the original account inventory grows.
Current checks pass: 1,741 Python units, 509 frontend tests, 467 actual
PostgreSQL/RabbitMQ scenarios, 57 frontend browser scenarios, actual OIDC,
migrations/protected restore and static/API contracts.
24 of 52 listed Phase 2 steps are closed, 25 pending and 3 partial; the mandatory
denominator/percentage remains null. See [P2-22 evidence](docs/implementation/phase-02/reports/P2-22_REPORT.md).
Load/1M remains deferred. Runtime publication and phase acceptance remain separate.
Older checkpoints below preserve their original source/result scopes.

Previous verified checkpoint — 2026-12-11: P2-19 Review is completed implementer_verified
at `4aaf45a`; P2-18/P2-20 maintainer acceptance is recorded.22 of52 listed Phase2
steps closed,27pending and3partial; mandatory denominator/percentage remains null.
Current source:1647 Python units,494 frontend,390 actual PostgreSQL/RabbitMQ task
cases and57 Chromium scenarios pass, plus exact contribution diagnostics, actual
OIDC/Unified, clean/legacy upgrade/protected restore, contracts/build/secret checks.
Shared CLASSIC/MODERN Review preserves protected decisions, source facts and
current authority; candidates and confirmed commitments remain distinct.
See [P2-19 evidence](docs/implementation/phase-02/reports/P2-19_REPORT.md). P2-21 is the next ordinary continuation candidate;
revalidate its actual event/privacy contracts before execution. Source completion
is separate from push/main merge/hosted activation/deployment and phase acceptance.
Load/1M and broad Phase3 authoring retain their approved deferrals.
Older checkpoints below preserve their original source/result scopes.

Previous verified checkpoint — 2026-12-10: P2-18 Understand and P2-20 Future are completed
implementer_verified on `4f8919f` after the authorized parallel batch.
21 of52 listed Phase2 steps closed;28pending and3partial; mandatory percentage
remains null. P2-17/P2-27 maintainer acceptance is recorded. Current-source tests:
1615 Python units, 389 frontend, 265 actual PostgreSQL and 50 Chromium scenarios,
plus actual OIDC and source/secret/contract checks. See [P2-18](docs/implementation/phase-02/reports/P2-18_REPORT.md)
and [P2-20](docs/implementation/phase-02/reports/P2-20_REPORT.md). No push, main merge, hosted activation,
deployment, load test or phase acceptance. P2-19 is the next ordinary UI candidate.
Earlier checkpoints below retain their historical source/result scopes.


Historical main audit snapshot (superseded by the current checkpoint above):

Historical metadata-only roadmap evidence,2026-12-12: Phase2/P2-22,24 of52 listed steps
closed,25pending/3partial in_progress, mandatory denominator/percentage null.
Source `606405a4d831f27cddfed68a9a216bc23c7ac59e` is the verified local
`codex/p2-22-privacy-lifecycle` branch; its implementation is not merged into main
or deployed by this metadata update. See the [source-bound publication audit](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-12.md).
Runtime remains `review-demo-recovery-679ec09`; source679ec09/schema `p216_0043`.


Previous verified checkpoint: Phase 2; P2-16 completed `implementer_verified` at
`1516fb54fb31893b7da23a4500af6ae1df1ea6b3` under STEP_ACCEPTANCE_POLICY.
17 of 52 listed steps closed,32pending and3partial in_progress. Mandatory progress
remains unapproved/null. CLASSIC Personal/Household Today consumes actual P2-15
analytics and saved-plan liquidity; P2-26 preferences and all sealed predecessors
are preserved. Actual1581units/182web/368PG-broker,20browser, real Keycloak and
clean/legacy upgrade/protected restore pass. See the [P2-16 report](docs/implementation/phase-02/reports/P2-16_REPORT.md).
Operational policy/calendar configuration, MODERN, deployment and independent
Phase2 acceptance remain separate. The following checkpoint counts are historical.


P2-26 adds [principal-wide presentation settings](docs/architecture/PRESENTATION_CONTRACT.md)
and shared switching contracts. MODERN stays unavailable until P2-27 delivers and
verifies the real shell. See [task evidence](docs/implementation/phase-02/reports/P2-26_REPORT.md);
repository implementation is separate from the published review revision.

[Platform Observer](docs/operations/PLATFORM_OBSERVER.md) documents the interactive
architecture/roadmap map at `/observer`; actual publication is tracked in its report.
Observer was published in the agreed P2-10 release. Current healthy review runtime
is `review-demo-recovery-679ec09`, exact source679ec09, schema `p216_0043`;
see the [actual publication receipt](docs/implementation/review-environment/DEMO_WORKSPACE_RECOVERY_PUBLICATION.md).
The2026-12-11 metadata check confirms Phase2/P2-16,17 closed of52 listed steps,
with mandatory denominator/percentage still null. No new rollout is implied.

Historical P2-15 checkpoint: implementer_verified at `0c3dbc0525680d873a1645d0922c45b90f703cd2`.
15 of 52 listed steps closed, 34 pending, 3 partial steps in_progress.
Owner/recipient/lifecycle API, exact typed client and separate Sandbox staff reads
are verified: 1,566 units, 361 restricted PG/RabbitMQ cases, clean/0006upgrade/
protected restore, types/style/OpenAPI/scanner controls. See [P2-15](docs/implementation/phase-02/reports/P2-15_REPORT.md).
At this historical checkpoint, the approved minimum P2-31/P2-38/P2-41 slices
were partial and P2-16 was eligible next. Current full P2-31/P2-38 closure is
recorded above; P2-41 remains partial. This historical checkpoint asserts no
rollout; load/1M deferrals and independent phase acceptance remain separate.
The following P2-12/P2-14 checkpoint retains its actual verified source and results.
P2-12 baseline liquidity and all ten P2-14 insight families are implementer_verified
at `28d4aa2bee910cdac6ed80ffc4d79d10da3e054d`. Actual 1,410 unit cases, 315 PostgreSQL/broker cases and 24 focused cases, clean/real0006upgrade/
protected privacyrestore, types/style/OpenAPI/scanner controls pass. Exact evidence,
failed attempts and receipt custody are in [P2-12](docs/implementation/phase-02/reports/P2-12_REPORT.md)
and [P2-14](docs/implementation/phase-02/reports/P2-14_REPORT.md).

[Baseline liquidity](docs/architecture/BASELINE_LIQUIDITY.md) uses eligible available
cash and explicit confirmed planning, with its own per-metric freshness policy.
Primary excludes every future inflow; conditional stays separate. Missing critical
proof withholds; only qualified Mock/synthetic semantics are currently supported.
[Insights](docs/architecture/DETERMINISTIC_INSIGHTS.md) consume that actual producer
with typed current evidence and protected suppression/feedback. These are internal
services with the current P2-15 API; P2-19 owns review UI.

Independent phase acceptance and an approved mandatory percentage remain separate;
load / 1M and broader Phase 3 authoring retain their recorded deferrals. Application
publication is tracked separately in [deployment receipts](docs/implementation/review-environment/P2-11_PUBLICATION.md).
This source completion does not assert a new runtime rollout. Earlier checkpoints
below preserve their actual evidence.

The following dated checkpoints preserve historical evidence.

Historical roadmap-only refresh from5d6ed79 at2026-12-08T11:57:20Z:
Phase1/P1-20,20 completions, no percentage, stale=false, HTTPS200. Actual runtime
release/images/start times are unchanged; application remains91255b1/0028.

P1-20 source is completed under delegated step verification: bounded local
financial API/UI and ADR-022 read-only business portions over existing grants.
657 Python units,112 frontend/8 Node contracts,383 current PostgreSQL cases
(79 dedicated-broker omissions), real OIDC/recipient flows, protected0028 recovery
and12 strict preview cases pass. Phase1 has20 closed steps; phase acceptance and
application publication remain separate. See the [source report](docs/implementation/phase-01/reports/P1-20_REPORT.md).
P1-21 remains pending for a fresh continuation.

P1-10 adds a default-off Quiltt webhook receiver, minimized durable inbox and
recoverable notification handoff. See [webhook security](docs/security/WEBHOOK_SECURITY.md)
and [operation/consumer contract](docs/architecture/WEBHOOK_INBOX.md). Verified
notifications never directly import bank facts or declare complete history.

The separate approved [review environment and progress portal work](docs/implementation/review-environment/README.md)
is deployed at [Financial Copilot](https://fincopilot.rootnode.cv/) and the
[Project Development Portal](https://fincopilot.rootnode.cv/roadmap/). Final independent
task acceptance is pending. Its [runbook](docs/operations/REVIEW_DEPLOYMENT_RUNBOOK.md) covers the
isolated review profile, validated repository snapshots, protected uploads and
encrypted recovery. Task/source acceptance is recorded separately.
[Accepted source and publication evidence](docs/implementation/review-environment/SOURCE_PUBLICATION_ACCEPTANCE.md)
distinguish source acceptance, deployed runtime and final task acceptance.
At the P1-19 checkpoint the verified review release was `review-20261207-p119-91255b1`, schema `p118_0028`;
see the [publication receipt](docs/implementation/review-environment/P1-19_PUBLICATION.md).
The P1-19 publication checkpoint had19 closed steps through maintainer-accepted P1-19 at17792b5,
with tested source dccfa6c/schema0027. The bounded large-demo reset repair is
maintainer-accepted at8008b4a, with unchanged SQL deadlines and0028 pinned;
see its [report](docs/implementation/phase-01/reports/P1-18_DEMO_RESET_REPAIR.md).
The assigned [OIDC/tenant repair](docs/implementation/phase-01/reports/OIDC_TENANT_E2E_REPAIR.md)
at798e3b8 passes five real-cache cases,640 units,97 web/8 Node contracts, two
fresh full OIDC flows with zero browser API5xx and12 preview cases. Full PostgreSQL
passes366 current cases plus79 exact broker omissions; all445 cases pass in the
real-worker profile without skips. Clean/recovery/protected0028 restore pass.
The maintainer accepted the repair; main91255b1 is deployed review/synthetic through0028.
At application release, runtime identified91255b1 and roadmap showed Phase1/P1-19,19 completions,
stale=false, HTTPS200 and health/ready200. Accepted security/preview CI follow-ups remain.
Running API/schema includes accepted source through P1-19/0028. Provider workers and external enablement
retain their own gates; see the [Connector runbook](docs/operations/CONNECTOR_RUNBOOK.md).
The [Phase1 roadmap checklist correction](docs/implementation/review-environment/reports/ROADMAP_PHASE1_CHECKLIST.md)
was published with26 listed steps and14 completion checkmarks; the current
planning projection adds verified P1-15/16/17/18/19 and proposed HIST-01–07 while retaining
the checklist. Its task list does not
approve a numerical phase denominator. Daily documentation upkeep is scheduled
for09:00 America/New_York in the maintainer's Codex chat as additional control;
direct requests in that chat trigger the primary updates. See the proposed
[history/storage/sync plan](docs/implementation/phase-01/HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md)
and [integration report](docs/implementation/phase-01/reports/HISTORY_STORAGE_SYNC_PLANNING_REPORT.md).

Read-only financial intelligence for personal, household and small-business
workspaces. Development, tests and demonstrations use synthetic data.

Current Phase1 authority and acceptance are recorded in the
[acceptance log](docs/implementation/phase-01/ACCEPTANCE_LOG.md). The following
Phase0 checkpoints are source-bound history, not the current task count.
**P0-01–07 are accepted; the maintainer closed the foundational CR-0001 gate.**
See the [revision-bound closure](docs/implementation/phase-00/CR-0001_CLOSURE.md)
and [approval history](docs/implementation/phase-00/CR-0001_APPROVAL.md). P0-08 source
`da9e59c` is maintainer-accepted; its sibling runtime remains separately preserved.
P0-12 source `7f7dd24` and P0-13 source `422ed73` are maintainer-accepted;
P0-10 and P0-11 are also maintainer-accepted:12/16 Phase0 tasks accepted.
The separately authorized review rollout deployed
the API/private metrics and additive worker schema; worker/RabbitMQ execution
remains disabled there. Future deployments retain their own approval/recovery gates.

The existing synthetic review includes the accepted tenant/financial foundation;
this rollout preserved its financial records and source/access boundaries.
**P0-07 — Financial Domain Model** implements exact Money, versioned source facts,
scoped financial APIs and atomic allocations; tenant remediation is maintainer-accepted.
Banking provider, financial dashboard and AI workflows remain unavailable.
No displayed balance or account connection is real.

## Development checkout

On the owner's configured computer, use `ssh fincopilot-dev`. The development
checkout is `/srv/fincopilot/source`; private connection details remain outside
Git. The VM has4GiB RAM and20GiB disk; backups are deferred by the owner.

```sh
cd /srv/fincopilot/source
make doctor
make install
make bootstrap
make build
make up
make configure-oidc
make migrate
make verify
make status
```

Pinned tools: Python3.12, Node24.22.3, pnpm10.34.9 and uv0.13.12. See
[toolchain.json](toolchain.json) and [workspace conventions](docs/development/WORKSPACE.md).
On an authorized Linux x86_64 development VM, `make bootstrap-tools` installs
verified tools under the operator's home. It needs no sudo and changes no
application/service configuration. Open a new login shell or export
`PATH="$HOME/.local/bin:$PATH"` afterwards. Other development platforms may
install the same versions with their existing trusted package manager.

The P0-14 Debian security candidate uses system-linked Psycopg in Docker runtime
and test images; operator installation keeps its separate binary-driver profile.
See the [backend dependency profiles](docs/development/BACKEND.md) for the exact
selection, native checks and remaining operator-only limitation.

| Command | Current behavior |
|---|---|
| `make doctor` | Checks the actual Python/Node/pnpm/uv versions |
| `make check` | Required files, links, metadata consistency, ignored private files and heuristic secret scan |
| `make install` | Frozen root uv workspace/dev tools and pnpm dependencies |
| `make lint` | Repository hygiene/Python syntax, backend Ruff and frontend ESLint |
| `make test` | Repository/VM/stack safety, backend units and frontend component tests |
| `make typecheck` | Strict backend mypy plus client/frontend TypeScript compilation |
| `make check-locks` | Frozen/offline uv and pnpm lock validation |
| `make verify` | Tool/repository/unit/lock/type and API contract checks |
| `make bootstrap`, `config`, `up`, `down`, `logs`, `status` | Manage the fixed synthetic PostgreSQL/Redis/RabbitMQ/Keycloak stack; down retains volumes |
| `make verify-infra` | Actual dependency/protocol/permission checks and service-restart persistence test |
| `make build`, `migrate` | Build API/web sequentially; apply guarded Alembic head using the separate migration identity |
| `make test-integration` | Clean migrations, real DB transactions and stopped-DB readiness checks on a disposable test stack |
| `make generate-api-client`, `check-api-client` | Offline backend schema/client generation and drift checks |
| `make configure-identity`, `configure-oidc` | Extend the owned development environment/realm with managed BFF identity; preserve existing credentials/data |
| `make test-browser` | Historical hosted identity/shell harness; revise for CR tenant integration before cutover |
| `python3 scripts/verify-tenant-frontend.py` | Isolated synthetic tenant UI preview; no shared deployment or DB changes |
| `python3 scripts/verify-tenant-identity.py` | Actual isolated Keycloak/PG/Redis/API/web tenant-session review; no shared realm/data changes |
| `python3 scripts/verify-tenant-identity.py --customer-enrollment` | Owned captured email/password signup plus explicit customer admission and baseline regression; recovery/revocation remain unexecuted |
| `make seed PROFILE=... MONTHS=... SEED=... REFERENCE_DATE=... SESSION_FILE=... CONSENT_VERSION=phase0-synthetic-v1`, `make reset-demo DATASET_ID=... SESSION_FILE=...` | Explicit synthetic processing consent and authenticated owned activation/reset; [privacy transition](docs/development/PRIVACY.md) / [dataset runbook](docs/development/SYNTHETIC_DATA.md) |

| `make test-security` | Linux full unit + isolated PostgreSQL + real broker/worker security regressions; [privacy test guide](docs/development/PRIVACY.md) |
| `uv run --frozen --no-sync python scripts/ci-check.py python` | CI Python/repository parity, including formatting ratchet and strict unit evidence |
| `python scripts/ci-check.py web` | Frozen web/client lint, types, units, generated contracts and production build |
| `uv run --frozen --no-sync python scripts/ci-check.py integration` | Disposable PostgreSQL/recovery/runtime-role tests, shared RabbitMQ cold-start probe and real worker invariants |
| `uv run --frozen --no-sync python scripts/ci-check.py browser` | Disposable hosted identity/browser and tenant UI regression checks |
| `python scripts/ci-tools.py`, `python scripts/ci-check.py build`, `python scripts/ci-check.py scans` | Checksum-pinned local scanners, separate runtime image builds and high/critical dependency/container gates |

The [P0-15 synthetic integration runbook](docs/development/INTEGRATION_DEMO.md)
describes the local Today/Accounts candidate, six demo personas, scope switching,
cash summary and current acceptance gaps. It is review-only while the P0-14
hard dependency and P0-15 end-to-end checks remain open.

The [CI guide](docs/operations/CI.md) specifies pinned setup, scanner triage,
required check names, existing formatting debt and the current private-repository
branch-protection gap. Hosted execution is deferred under the maintainer's
local-only instruction; workflow configuration is not a claim of passing Actions.

Follow the [infrastructure runbook](docs/development/INFRASTRUCTURE.md) for private
OIDC access through an SSH tunnel, generated credentials, exact connection
contracts and recovery. Service health does not establish application readiness.
Application reset validates its target then reports Unavailable; it deletes no data.
The [backend runbook](docs/development/BACKEND.md) documents private API access
through an SSH tunnel to VM loopback18000; [API conventions](docs/api/CONVENTIONS.md)
define the actual foundation endpoints, errors and persistence boundaries.
The [frontend runbook](docs/development/FRONTEND.md) provides the owner-key tunnel
to VM loopback13000; open `http://localhost:13000` to explore its visibly labelled
synthetic shell. [UI routes/states](docs/design/UI_FOUNDATION.md) describe exactly
which actions are unavailable. This preview is private and not a production app.
Follow [identity setup](docs/development/IDENTITY.md) for the required two-port
tunnel, exact canonical origin and existing-environment upgrade commands.
See [workspace setup](docs/development/WORKSPACES.md) and the
[access/source policy](docs/security/WORKSPACE_ACCESS.md) before adding tenant data.
P0-07 adds the [financial domain](docs/architecture/FINANCIAL_DOMAIN.md),
[safe-money/scoped API](docs/api/FINANCIAL_DOMAIN.md) and
[migration/test runbook](docs/development/FINANCIAL_DOMAIN.md). Its source ingestion
is synthetic-only and internal; financial UI/provider/analytics remain unavailable.
P0-12 adds the opt-in [synthetic worker and recovery contract](docs/development/WORKERS.md):
Celery/RabbitMQ, a separate service DB identity and scoped atomic demo effects.
No shared worker deployment or financial processing is enabled.
P0-13 adds [private observability](docs/development/OBSERVABILITY.md): sanitized
structured events, API/worker correlation and bounded internal metrics with
local monitoring definitions. Monitoring has no published port or customer API;
see the [telemetry privacy contract](docs/security/TELEMETRY.md).

## Repository map

| Path | Purpose / owner task |
|---|---|
| [apps/api](apps/api/README.md) | Python/FastAPI service foundation, P0-03 |
| [apps/web](apps/web/README.md) | Next.js/TypeScript frontend, P0-04 |
| [packages/api-client](packages/api-client/README.md) | Client generated from the actual OpenAPI contract |
| [packages/ui](packages/ui/README.md) | Shared frontend components, P0-04 |
| [packages/financial-domain](packages/financial-domain/README.md) | Authoritative Python financial logic, P0-07 |
| [workers](workers/README.md) | Background execution, P0-12 |
| [infrastructure](infrastructure/README.md) | VM bootstrap and current private dependency Compose stack |
| [scripts](scripts/README.md) | Current development/repository tooling |
| [tests](tests/README.md) | Current test commands and future ownership |

These boundaries are documented rather than filled with speculative services.
Only packages with real package metadata will be added to the language workspaces.

## Process and scope

Read [AGENTS.md](AGENTS.md), [CONTRIBUTING.md](CONTRIBUTING.md),
[SECURITY.md](SECURITY.md), [project vision](PROJECT_VISION.md),
[roadmap](ROADMAP.md) and the [Phase0 pack](docs/implementation/phase-00/README.md).
The [Phase0 reconciliation](docs/phases/PHASE_00_RECONCILIATION.md) maps the
initial specification onto the current checkout and compact VM.

P0-01/P0-02 acceptance is recorded against source snapshots in their reports.
Later tasks retain independent review and manifest dependency gates.
Use [implementation.yaml](docs/implementation/phase-00/implementation.yaml)
and actual reports; documentation presence does not mean implementation acceptance.

No production banking, money movement, external AI processing of financial
data, paid provider calls, public exposure or new license is enabled by this
foundation. Application security and financial invariants remain those in AGENTS.


### Account setup (P1-06)

After a synthetic Connector verifies account identities, **Set up verified accounts**
imports their metadata. **Edit account usage** supports personal, household, business,
mixed and unknown designation with history and revision checks. Choosing a workspace
does not change legal ownership or share source records. Missing/unsupported currency
is explicitly held for review. See [account contract](docs/architecture/ACCOUNT_DISCOVERY.md).
Balances/transactions and runtime/provider activation remain separate work.
## Connection lifecycle (P1-07)

The Accounts section separates local acquisition control, provider connectivity,
upstream authorization, history coverage and enrichment. **Disconnect locally**
preserves history and stops applicable new acquisition. **Repair connection**
requires explicit confirmation; Mock is synthetic, and optional Quiltt Sandbox
requires accepted ADR-019 full-Profile proof and healthy independent token cleanup.
Refresh is explicitly unsupported and never claims new bank data. See the
[contract](docs/architecture/CONNECTION_LIFECYCLE.md) and
[error runbook](docs/operations/CONNECTION_LIFECYCLE_RUNBOOK.md).
## Transaction normalization (P1-09)

The internal bank normalizer reuses exact Money/SourceFacts with explicit source
scope and versioning. It returns accepted facts and minimal quarantine decisions;
bad records cannot silently round, default currency, infer economic type or imply
complete history. Date-only values stay separate from actual UTC timestamps.
Durable issue handling and runtime sync are later ingestion tasks. See the
[normalization contract](docs/architecture/TRANSACTION_NORMALIZATION.md).

## Initial and historical source import (P1-11)

The opt-in importer uses durable source-bound work and atomic page commits for
canonical facts, separate normalization metadata, minimal issues, encrypted
checkpoint and outbox. Bank-only reads keep enrichment independent. Progress
reports actual counts and unknown totals/history; exhausting a list never proves
removal or complete bank history. Existing public Mock import remains Mock-only;
Sandbox facts require the restricted page writer. See the
[contract](docs/architecture/INITIAL_HISTORY_SYNC.md) and
[synthetic recovery/run commands](docs/operations/INITIAL_SYNC_RUNBOOK.md).
No provider importer, credentials or new HTTP/UI operation is enabled in default
Compose/review. Actual verification status is in the task report.
## Incremental synchronization (opt-in development/synthetic)

P1-12 adds explicit owner-enrolled polling, local rereads and recoverable generic
notification hints. Use the existing protected sync registry and separate
incremental consumer; no service/provider is enabled by installing source.
See [contract](docs/architecture/INCREMENTAL_SYNC.md) and
[commands/recovery](docs/operations/INITIAL_SYNC_RUNBOOK.md). A page cursor is not
a change-feed checkpoint; available-page completion never proves removal/history.


P1-13 adds explicit internal reconciliation of observed bank versions and proved
source identity with preserved history; no new provider operation or public API
is activated. See [transaction lifecycle](docs/architecture/TRANSACTION_LIFECYCLE.md)
and [task evidence](docs/implementation/phase-01/reports/P1-13_REPORT.md).

## Internal analytics foundations (P2-02/03)

The [authorized scope/evidence contract](docs/architecture/ANALYTICS_SCOPE_AND_EVIDENCE.md)
provides bounded current-authority Owner inputs and separately granted recipient
expense contributions. It adds no HTTP route or active cache. The
[versioned metric catalog](docs/architecture/FINANCIAL_METRIC_CATALOG.md) and
`tests/evaluation/phase2_metric_golden_v1.json` pin definitions and independent
reference amounts; later steps implement actual dashboard/forecast algorithms.
Run `python scripts/verify-backend.py --isolated-only --entry-checks` for the
focused published-entry/customer-enrollment SQL checks. Its strict
`backend-entry-checks` evidence contains exactly35 current cases with no skips;
it is a diagnostic subset and does not replace complete regression/upgrade checks.
The same35 identities are mandatory in the complete backend/worker profiles.

Run `python scripts/verify-backend.py --isolated-only --task-checks` for the exact
synthetic scope/regression profile on the established isolated test environment.
`--migration-checks` separately selects clean, recovery and privacy-restore checks.
`--contribution-checks` selects only the exact six contribution-batch diagnostics
on isolated PostgreSQL. Its separate `backend-contributions` receipt cannot
substitute for the full task or worker regression profiles.
`--rebuild-checks` selects only the exact event/rebuild diagnostics on isolated
PostgreSQL. Its `backend-rebuilds` receipt likewise does not replace a full scoped
regression. See the [invalidation/rebuild contract](docs/architecture/ANALYTICS_INVALIDATION_AND_REBUILD.md)
for current Owner reconciliation and the separate proposed service authority.
These profiles preserve the existing SQL deadlines and do not run deferred load profiles.

The internal [economic relationship model](docs/architecture/ECONOMIC_RELATIONSHIPS.md)
adds current-Owner review, exact matched-amount caps, revision history and scoped
lifecycle cleanup. It reuses canonical bank identity; P2-19 delivers the protected
Owner relationship screens over the existing matching/review services. No current provider supplies the explicit
economic proof required to enable automatic confirmation.

[Trusted Mock history evidence](docs/architecture/ANALYTICS_READINESS.md) is a
separate bounded acquisition proof. It does not infer history from local writes,
page exhaustion or minimum/maximum transaction dates. The metric freshness profile
is still a documented proposal awaiting the maintainer's choice; there is no
implicit age/SLA. Authorized bank facts remain readable without that profile.
Use `python scripts/verify-workers.py --task-checks --evidence-dir <private-dir>`
for the exact analytics/sync/privacy regression profile on the existing isolated
real PostgreSQL/RabbitMQ harness. This selects no deferred load profile.

Internal [transfer/card matching](docs/architecture/TRANSFER_MATCHING.md) reuses
current Owner selections and economic review history; it adds no bank write or UI.

Internal [economic contributions](docs/architecture/ECONOMIC_CONTRIBUTIONS.md) and
[spending analytics](docs/architecture/SPENDING_ANALYTICS.md) separate refunds,
financing and unresolved activity from exact gross/refunds/net. Current Owner
source and actual recipient eight-field grants retain separate producer paths.
There is no new route/UI/provider activation; complete totals require actual
current history and an explicit server metric profile. Implementation evidence
and current status belong to the P2-06/P2-07 reports and manifest.
