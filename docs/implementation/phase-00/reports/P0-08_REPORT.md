# P0-08 — Provider abstraction

## Maintainer acceptance amendment — 2026-12-04

Follow-up maintainer verification: «`phase-00/p0-08` проверил. все ок».
The local branch was rechecked and resolves to the same accepted
da9e59ca7e4dcf8d6b78f15f0d9709373e1941e4. This confirms the existing decision;
accepted task count and P0-09 independent-review requirements do not change.

The maintainer answered «принимаю» immediately after the source-bound handoff
that named P0-08 source `da9e59c` as the required acceptance. Accepted revision:
`da9e59ca7e4dcf8d6b78f15f0d9709373e1941e4`, branch `phase-00/p0-08`.
This records maintainer acceptance, not implementing-agent self-acceptance or
acceptance of the incomplete P0-09 comparison. P0-08 is completed; Phase0 accepted
progress is10/16 (62.5%). The provider contracts/gateway/mock are preserved in
that source; current P0-09 branch has not merged the sibling runtime code. No
deployment, branch integration, banking connectivity or Phase1 approval follows.
Original review submission/evidence below remain historical.

## Status and review
Status: `review`. Independent acceptance pending; no deployment authorized.

## Git and environment
Base: `f1e96af6f97692a0acdb9b4d6fda709f90fce9cf`, branch `phase-00/p0-08`, existing checkout
`C:/Users/admin/FinCopilot`. Implementation revision: uncommitted.
Archive recovery verified all 328 source hashes against SOURCE-CHECKSUMS.json.
Transfer instructions/checksum inventory are untracked archive metadata, preserved.
Windows; uv 0.13.12 installed, frozen workspace uses CPython 3.12.13. Host Python
3.14.4/Node 22.22.2/pnpm 11.25.0 differ from the Linux development toolchain.

## Pre-implementation audit and selection
Authorized continuation selects one full Phase 0 task, P0-08, by manifest order.
P0-01–07 acceptance and CR-0001 closure are recorded in CR-0001_CLOSURE.md;
accepted source is integrated in this main. Verified exact Money/SourceFacts,
namespace-aware financial writers, scoped repositories, tenant transactions and
workspace authorization. No existing provider adapter/gateway or ADR-006 exists.
No live task claim or conflicting implementation changes found. Review portal
remains independently in review; its open workspace-refresh P2 is outside P0-08.

Reuse canonical models, namespace schema, RLS and financial writers. Add internal
provider contracts/gateway/mock and a bounded canonical importer; no public route,
provider SDK, schema/privilege change, live calls or production configuration.
Profile, connection and workspace identities remain separate. Mock profile scope
is explicit tenant/configuration/actor, not an asserted real-provider mapping.

Baseline: repository hygiene passed (330 text files); repository unittest suite
7 tests OK, 1 Linux-only skip; Proxmox bootstrap suite 22 tests OK.
Infrastructure suite on Windows: 13 discovered, 12 skipped, 1 import error because
review-stack.py uses Linux fcntl. This existing platform limit is not changed.
Frozen uv sync passed. Windows backend baseline: 175 passed, 2 existing portal
failures (`fcntl`, `os.O_NOFOLLOW` unavailable); native mypy reports 7 existing
Linux-only API attribute errors in portal files. Linux-platform mypy passes.
Docker/uv were absent initially; Docker remains unavailable. Existing dev VM
The maintainer supplied existing VM SSH access with this computer's key. It was
verified; isolated validation source is `/srv/fincopilot/p008-validation-20261203-a1`.
Shared source has pre-existing changes and was not overwritten. Live review
containers and their data/configuration are outside this run's test resources.

## Implementation plan and scope
1. Typed immutable DTOs, capabilities/errors, explicit snapshot/checkpoint semantics
   and separate enrichment protocol using canonical Money and source facts.
2. Deterministic network-free Mock with scoped profiles/connections, paging,
   missing values, unsupported refresh, disconnect/revoke/delete lifecycle.
3. Gateway verifies active tenant/source/namespace and canonical connection before
   adapter calls. Import bounded snapshot via existing fixed financial writers;
   preserve identities, source history, nulls and user interpretations on retries.
4. Shared adapter contract tests, negative gateway tests and actual DB integration
   tests; report unavailable environments honestly. Document adapter authoring and
   Phase 1 extension points, update factual roadmap/manifest state.

## Contracts, migrations and rollback
No migrations or dependency/lock changes. Existing namespace mappings
must be operator-reviewed, never inferred or enrolled by the gateway. Revert added
application files to roll back; canonical financial history remains untouched.

## Implemented components and modified files

- `providers/contracts.py`: typed financial/enrichment protocols, normalized
  immutable DTOs, exact canonical values, support/unknown/unavailable distinctions,
  sanitized errors, bounded paging and coverage/freshness validation.
- `providers/mock.py`: deterministic tenant/config/actor profiles, independent
  simulated links, discovery/paging, USD/EUR source facts, explicit observation
  metadata/nulls, disconnect/revoke/delete lifecycle and no network code. Refresh,
  incremental checkpoints and profile insights explicitly unsupported.
- `providers/gateway.py`: explicit synthetic-only registry; current DB source,
  tenant, actor and namespace checks before/after adapter reads; independently
  filtered discovery; bounded atomic snapshot import through existing writers.
  Enrichment fetches its own authorized page and forwards only unenriched records.
- `test_provider_contract.py`: 20 contract scenarios/cases; future adapters can
  extend fixtures with approved sandbox capability-specific expectations.
- `test_provider_gateway.py`: 14 actual PostgreSQL cases for retry identity,
  exact Money/nulls, user decisions, A/B separation, forged source, revocation
  during balances/sync/enrichment, disconnect/history, atomic rollback, malformed
  paging/identities, scoped discovery and append-only corrections/removals.
- `verify-backend.py --isolated-only`: reuse the existing nonce-owned bounded
  PostgreSQL/Redis harness without live `.env`/dev-stack dependency. Existing
  default target verification and all test ownership/cleanup checks retained.
- `.gitattributes`: all shell scripts use LF. Original archive checksums were
  verified before development; archive CRLF in the PostgreSQL init shell caused
  the first disposable PostgreSQL to exit. Test snapshots normalize text line
  endings to Git-compatible LF; shell script content matches base Git blobs.
- Adapter guide, proposed ADR-006, README, roadmap, phase README/manifest/report
  document actual scope, evidence, access and dependent-task handoff.

## Test evidence and execution notes

Initial Linux snapshot: Ruff/mypy passed, 195 backend units passed; 7 repository
and 22 infrastructure checks passed. The remaining Proxmox command was interrupted
by a CR appended by the Windows-to-SSH stdin pipe, not by a failing test. The
validation clone initially lacked HEAD; importing the actual base Git bundle and
index fixed progress tests without changing implementation or inventing a commit.
Initial isolated DB run: 71 passed, clean install passed, recovery checkpoint and
protected restore passed, database-loss behavior passed, owned cleanup passed.

Final Linux unit attempt during concurrent Docker rebuild: 196 passed, 1 startup
configuration subprocess exceeded its existing 10-second limit. No assertion or
timeout was weakened. Serial rerun after Docker verification passed all 197 tests
in 9.28 seconds, consistent with resource contention during the concurrent build.

Final commands/results are recorded below. Browser/frontend
builds are not part of this backend-only internal change; no route/OpenAPI/client
change. `test-security` remains unavailable under P0-11; actual DB authorization,
RLS, financial integrity, migration and recovery regressions use the existing
integration suite rather than claiming that dedicated target is implemented.

| Command / environment | Exit | Result |
|---|---|---|
| Windows `python -m uv sync --frozen --all-packages` | 0 | Pinned workspace installed |
| Windows `python -m uv run --frozen --no-sync pytest -q tests/backend/unit/test_provider_contract.py` | 0 | 20 passed |
| Windows `python -m uv run --frozen --no-sync mypy --platform linux` | 0 | 47 source files, no issues |
| Linux `uv run --frozen --no-sync ruff check apps/api/src packages/financial-domain/src tests/backend` | 0 | All checks passed |
| Linux `uv run --frozen --no-sync mypy` | 0 | 47 source files, no issues |
| Linux `uv run --frozen --no-sync python scripts/verify-backend.py --isolated-only` | 0 | Final current profile: 79 passed (32.73s); clean: 1 passed; recovery checkpoint: 1 passed; actual protected dump/restore and DB-loss probes passed; owned cleanup complete |
| Linux serial `uv run --frozen --no-sync pytest -q tests/backend/unit` | 0 | 197 passed (9.28s), including all 20 provider contract cases |
| Linux `python3 -m unittest discover -s tests/repository -p 'test_*.py' -q` | 0 | 7 passed |
| Linux `python3 -m unittest discover -s tests/infrastructure -p 'test_*.py' -q` | 0 | 22 passed |
| Linux `python3 -m unittest discover -s infrastructure/proxmox -p 'test_bootstrap.py' -q` | 0 | 22 passed |
| Linux `uv lock --check --offline` | 0 | 55 packages resolved; unchanged frozen lock |
| Windows `python -m uv run --frozen --no-sync python scripts/export-openapi.py --check` | 0 | Actual OpenAPI unchanged |
| Windows `python -m uv lock --check --offline` | 0 | Lock current; no dependency changes |
| Windows `python scripts/check_repository.py --syntax`; `git diff --check` | 0 / 0 | Repository hygiene/syntax/links/heuristic secret scan and whitespace passed |

## Acceptance evidence

| Requirement / test | Evidence |
|---|---|
| P0-08-TEST-001 / T-011 | Shared lifecycle + normalized exact-data contract; gateway actual DB connect/discover/import |
| P0-08-TEST-002 | Unsupported refresh/checkpoint/insights and no live registry fallback |
| P0-08-TEST-003 | Repeated snapshot returns identical canonical IDs; source/balance counts and revisions unchanged |
| P0-08-TEST-004 | Null balances and unavailable enrichment preserve usable exact source transactions |
| P0-08-TEST-005 | Foreign actor/tenant denied before adapter retrieval; forged scope and expired context denied |
| P0-08-TEST-006 | Disconnect blocks later retrieval/import; independent Owner history remains readable |
| WL-21 | Separate tenant/namespace/config/actor mock identities and canonical A/B records; invalid refs fail closed |
| Documentation and Phase 1 extension points | Adapter guide, proposed ADR-006 and planning assessment |
| Independent acceptance | Pending; no self-acceptance, push or deployment |

## Security, privacy and limitations

No financial source, SQL writer, migration, privilege, public endpoint, live
provider, SDK, secret field, tax/classification rule, external AI processing or
money movement added. Mock creates fictional records only; no bank credentials
or production data are needed. Namespace/source/tenant revocation is checked
again after retrieval and before persistence; fixed writers retain their locking
and RLS boundary. Failed imports roll back their own savepoint. User decisions
and earlier source history survive retries/corrections; missing observations stay
unknown and currencies remain separate.

Mock lifecycle is process-local. Profile deletion simulates provider state only,
never canonical retention/deletion. The mock snapshot bridge has no durable cursor,
event ordering, real consent rights or cross-provider matching; Phase 1 must supply
those before enabling any actual provider. No hosted browser/CI/provider experiment
or production readiness is claimed. Existing portal-refresh P2 and final portal
acceptance remain separate. Independent P0-08 acceptance is still required.

## Handoff and credentials

P0-09 receives capability/error/normalization contracts and documented unknown
profile/consent/history/deletion rights. P0-10 can extend synthetic fixtures without
changing Money/source identity. P0-12/15 and Phase 1 must preserve tenant/source
checks and explicitly commit future cursors only with authorized canonical writes.
No dependent task is started in this invocation.

P0-08 needs no additional credential: existing SSH key and sudo Docker access were
verified; isolated service passwords are generated per run and never copied into
Git. GitHub authentication is only needed for separately authorized publication.
P0-09 will need authorized sandbox project access for Quiltt/Plaid and enrichment
only if investigated. Store future credentials privately, not in reports or chat.

## Documentation impact assessment
Create provider integration guide and proposed ADR-006 implementation record;
update README, roadmap, phase README/manifest and this report. Existing accepted
ADR-014, source permissions, privacy and Money semantics remain unchanged. No new
retention promises; real adapters, durable sync and enrichment belong to later tasks.

| Trigger | Document | Action / status | Owner / next action |
|---|---|---|---|
| New provider boundary | `docs/providers/ADAPTER_GUIDE.md` | create / done | P0-09/10/Phase 1 consume and reconcile |
| Task-required ADR-006 absent | `docs/decisions/ADR-006-provider-abstraction.md` | create proposed record / done | Independent reviewer; no self-approval |
| Actual implementation and access | `README.md`, this report | update / done | P0-08 review |
| Task/phase coordination | Phase README/manifest, `ROADMAP.md` | update factual state / done | Acceptance remains independent |
| Existing authorization, financial and tenancy contracts | ADR-007/014, financial-domain and workspace/source documentation | no_change / not_needed | No domain/schema/permission semantics changed |
| Future durability/provider rights and analytics coverage | Existing PLAN-01-001 / PLAN-02-001 | propose / retained | Maintainer at P0-08 acceptance / 50% planning review |

Required document checks: repository links and syntax pass. Future phase pack and
broader product/design/risk proposals remain with their existing owners and gates;
none is silently accepted or inserted into the task graph.

## Rolling-wave planning assessment
Current accepted mandatory progress: 7/16 (43.75%). P0-08 acceptance would project
8/16 (50%), not achieved by implementation or review. Revisit existing PLAN-01-001
at acceptance: reconcile Phase 1 namespace/profile/account-scoped adapter contracts
and prepare pack by 75%. Phase 1 remains specified/unreconciled, no approved pack;
Phase 2/3 provisional, 4–8 concepts. PLAN-02-001 retains analytics data-quality,
currency/freshness and coverage questions. No later-phase execution authorized.

## Continuation checkpoint
Implemented and validated P0-08 only; manifest is `review`. Linux validation used
the exact normalized source snapshot and original Git base. Final sanitized
integration log is retained on the VM in the isolated validation directory and
locally under `artifacts/p008-backend-verification.log` (ignored). Disposable test
containers/network were removed; existing review services remain healthy. No
shared checkout/data/configuration, applied migration or deployed image changed.
No commit, push, PR, merge or new task execution. The two untracked archive transfer
metadata files remain preserved. Next safe action: independent review of this
working tree; only an authorized reviewer may accept P0-08. Proposed planning
action PLAN-01-001 is due at that acceptance/50% milestone, not implemented here.
