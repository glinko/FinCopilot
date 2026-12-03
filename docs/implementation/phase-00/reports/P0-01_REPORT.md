# P0-01 — Repository Initialization Report

Status: `completed`. Accepted by the maintainer in chat on 2026-12-02 UTC:
«с этой всё хорошо», with authorization to continue development.
Reviewed source snapshot (not a Git commit):
`d79ce79be893c3aacf94560650b707be8ef90f391ed87ed8fe0939395ce67f5e`.
The private 75-file manifest is retained outside Git on the control host and VM.
The maintainer also excluded unrelated-project checks from this project; their
report row has been removed. FinCopilot checks remain applicable.
Branch:`phase-00/p0-01`. Source HEAD:`13853e0fe993e641083920753cc0eac24c24d9b6`.
Implementation commit:pending; the local Git author is unconfigured. No identity
was invented, global Git setting changed, commit created or remote push performed.

## Pre-implementation audit and selection

The maintainer explicitly authorized Phase0 development using the deployed
compact VM. The task pack, original vision/AGENTS and execution/planning/lifecycle
protocols were inspected. All16 tasks were pending, with no accepted reports.
P0-01 has no hard dependencies and was the first eligible task. No other task,
provider experiment or parallel agent was dispatched.

The prior11-file infrastructure change set was preserved, with its staged patch
and file-hash checkpoint held privately before P0-01. Its VM/SSH/Docker baseline
is reused. New root ignore/line-ending conventions and roadmap evidence extend
that baseline; existing bootstrap implementation and original requirements remain.
No source was reset/stashed and no unrelated user edit was replaced.

The original repository lacked root setup/contribution/security docs, language
workspaces/locks and application code. The VM initially had Python3.12.3 and
Docker, but no Node/pnpm/uv. The6 original control/vision/phase documents were
compared against HEAD with normalized line endings and remained unchanged.

## Implemented scope

- README,CONTRIBUTING,SECURITY and safe .env.example; existing AGENTS reused
  with its full financial/privacy/security invariants. No license/visibility change.
- Documented apps/api,apps/web,packages/api-client,packages/ui,
  packages/financial-domain,workers,infrastructure,scripts and tests boundaries.
  No fake service, financial algorithm, empty installed package or generated API
  contract is claimed. Owning future tasks add real package metadata/code.
- Python3.12 virtual uv root with one uv.lock; Node24 root with one pnpm lock
  and workspace paths. Root package is private; dependencies are currently empty.
- Verified Node24.22.3,pnpm10.34.9 and uv0.13.12 installed in the unprivileged
  operator home. Official release checksums/integrity match toolchain.json.
  Existing system Python3.12.3 is reused. The tools installer repeated successfully.
- Actual Make targets for doctor/check/syntax/test/frozen-lock verification.
  Application/service/reset targets fail explicitly until their owning tasks.
- Repository link/metadata/ignore checks and a bounded heuristic credential scan;
  values are suppressed, symlinks not followed and skipped coverage disclosed.
- Editor/LF conventions, initial reconciliation, ADR template and Proposed ADR-001.
  No accepted application ADR or task acceptance is fabricated.

The first developer-tool installation used the wrong npm-local binary directory.
Only its known managed dangling pnpm link was repaired; actual version checks and
an idempotent repeat subsequently passed. No unrelated user tool path was replaced.

## Development VM and source handoff

The owner-key SSH development checkout is `/srv/fincopilot/source`. A private Git
bundle initialized its existing history; source files were synchronized over SSH
with Git-compatible LF text. No GitHub token/deploy credential was stored in the
VM. Its origin points to the existing private repository; no remote push occurred.

Native operator tools live under ~/.local/share/fincopilot/toolchain and links
under ~/.local/bin. No sudo, new service/listener, Docker container, root account,
backup policy, public ingress, GPU model or scheduler change was required.
The4GiB/20GiB allocation and owner-deferred backup scope are preserved.

Use the existing `ssh fincopilot-dev`, then `cd /srv/fincopilot/source` and
`make doctor`/`make verify`. Source is a development working tree, not a deployed
application release. There is no UI URL, API, database, OIDC or running worker yet.
The compact full service budget must be measured in P0-02.

## Actual test evidence

| Check | Command/method | Result |
|---|---|---|
| Doctor |`make doctor` on the VM |Python3.12.3,Node24.22.3,pnpm10.34.9,uv0.13.12 Available; real executable checks |
| Repository/syntax |`make check`, `make lint` |75 text files,0 skipped binary/large files,0 errors at tested snapshot |
| Foundation tests |`python3 -m unittest discover -s tests/repository -p 'test_*.py' -v` |7 passed on Linux VM,0 skips |
| Bootstrap regression |`python3 -m unittest discover -s infrastructure/proxmox -p test_bootstrap.py -v` |22 passed |
| Frozen locks |`uv lock --check --offline`; `pnpm install --frozen-lockfile --offline --ignore-scripts` |Passed; one virtual Python root and empty JS importer; no application dependencies implied |
| Fresh clone |Disposable source fixture committed with explicit synthetic .invalid test identity, cloned locally; `make verify` |All29 tests/checks passed; clone stayed Git-clean; real project author unchanged |
| Actual .env rule |Exclusively created synthetic .env; checked ignored; example trackable; removed only owned bytes |Passed; existing private env would not be read/overwritten |
| Scanner negative CLI |Temporary generated synthetic GitHub-pattern canary in source; full CLI run |Exit1, detected; value not echoed; fixture removed and positive check passed |
| Original requirements |Compared AGENTS,vision,Phase0 and3 execution/planning/lifecycle docs with source HEAD |All6 preserved |
| Manifest |Safe YAML parse,16 unique IDs,status/path/reference checks,DFS cycle check |Valid acyclic graph; dependency edges unchanged |
| Unavailable targets |`make up`; `make reset-demo` |Expected exit2 with explanation; no running containers/data reset |
| Tool repeat |`make bootstrap-tools` after successful installation |Exit0; same pinned versions and managed paths |

No CI/PR run exists. Gitleaks/Trivy, backend pytest, frontend Vitest/browser tests,
application build, DB invariants and real provider/financial behavior are not
implemented or claimed by these foundation checks. Lint currently means syntax
and repository hygiene, as documented. No inference/benchmark was requested.

## P0-01 acceptance mapping

| Criterion | Evidence |
|---|---|
| P0-01-TEST-001 readable clean checkout |Actual fresh source-fixture clone, all paths/checks valid and Git-clean after verify |
| P0-01-TEST-002 private env ignored/example trackable |Actual VM placement plus regression test |
| P0-01-TEST-003 secret scan/canary behavior |Positive75-file scan and real negative CLI canary with suppression |
| P0-01-TEST-004 original docs preserved |Six baseline document comparisons, phase spec/AGENTS intact |
| Root docs and intended structure |Required-file/link checks and root repository map |
| Financial/privacy invariants |Original AGENTS preserved; authoritative Python boundary documented |
| Safe example/ignore conventions |No working credentials; private root package; exclusion checks |
| ADR/task/review conventions |Template,Proposed ADR-001,CONTRIBUTING and unchanged root protocol |
| Accurate setup/commands/report |Real toolchain and VM checks; unavailable commands fail explicitly |
| Independent acceptance |Maintainer accepted the source snapshot above; no agent self-acceptance |

## Contracts, migration and recovery

No application API, data model or financial semantics changed. No database or
migration exists. Workspace roots own their lockfiles; members are added only
with real manifests. Node/pnpm/uv pins are synchronized by the repository check.

If reverting foundation tooling, inspect/remove only its versioned operator-home
paths and links after checking subsequent use. Do not delete VM/source/data or
restore old infrastructure settings indiscriminately. The prior staged-patch
checkpoint distinguishes bootstrap work from this foundation task. No reset or
removal command was run against application/user data.

## Documentation impact assessment

| Trigger | Documents/action | Status / next owner |
|---|---|---|
| Repository startup |Root README,CONTRIBUTING,SECURITY,.env.example |Created,checked; dedicated incident channel confirmed under P0-11 later |
| Existing agent rules |AGENTS and original protocols |Reused unchanged; no policy/acceptance weakening |
| Workspace/tooling |WORKSPACE.md,toolchain metadata,Makefile,boundary READMEs |Created and tested on VM |
| Phase start |PHASE_00_RECONCILIATION.md,manifest,ROADMAP,this report |Factual execution/review state; no accepted task count increase |
| Architecture convention |ADR template,Proposed ADR-001 |Ready for independent review,not Accepted |
| Product documentation |P0DOC-001 proposed below |No speculative document body created |
| Risk/security lifecycle |P0DOC-002 proposed below |No fake completed threat/risk model |

## Rolling-wave planning and proposals

At submission P0-01 was in review with0/16 accepted. The subsequent maintainer
acceptance above establishes1/16. No50%/75%/closure threshold is reached.
Phase1 detailed baseline and Phase2 draft exist; their packs remain future work
under existing PLAN-01-001/PLAN-02-001. No duplicate future-phase task was added.

| Proposal | Trigger/gap | Action,owner and revisit |
|---|---|---|
| P0DOC-001 |Product documentation registry at P0-01; vision/specs exist but no consolidated requirements/decision log |Propose docs/product/PRODUCT_REQUIREMENTS.md and PROJECT_DECISIONS.md only when consolidating actual product choices; maintainer/P0-04, revisit before UI/workspace flows; optional,not a current blocker |
| P0DOC-002 |Current compact-resource constraint and P0-11 risk-register trigger |Propose docs/management/RISK_REGISTER.md under P0-11; P0-02 measures4GiB/20GiB stack budget first; revisit before service/security/provider claims; no broader risk work executed now |

## Review handoff

Inspect the root diff, exact tool/workspace metadata, report and actual VM
checkout. Accept P0-01 only against the reviewed source revision/snapshot;
commit metadata remains pending until the owner selects Git author identity.
This submission started no second task and claimed no application readiness.
Following the maintainer's acceptance, P0-02 may reuse these verified interfaces.
