# P0-07 — Financial Domain Model Report

Status:`review`; independent acceptance pending. Date:2026-12-02 UTC.
Branch:`phase-00/p0-07`; base HEAD:`13853e0fe993e641083920753cc0eac24c24d9b6`.
Preserve existing staged/untracked work and external snapshots; no invented commit.

## Selection, audit and reconciliation before code

Maintainer accepted P0-06 against196-file digest
`dc66b04822f2938fca08299dd61905e0a5d0660ee6df54c4118e6720cb360421`
and requested continuation. P0-07 is the first eligible pending full task, with
accepted P0-03/P0-06 and actual verified seams. Existing runtime audit at13:22 UTC:
7 healthy/no OOM;20 installed API file hashes and12 pins match; headp006_0003,
health/ready200, anonymous me401/protected Today307. MemAvailable2468176KiB;
root free4491608064 bytes. Accepted baseline121 unit/safety/component tests,
14 real PG/Redis tests, stopped-test-DB and hosted identity/workspace/4 UI scenarios.

Read root instructions, vision, Phase0 financial/base schema, task, execution,
documentation/planning/report policies, dependency reports, relevant ADRs and Phase1–3
identity/version/allocation/source-access contracts. No nested instructions or other
owner found. Reuse exact existing transactions/principals/RLS/source scopes/roles,
schema/client tooling and VM. No financial package/schema/engine exists yet; the
financial-domain README is a future boundary. Foundation ExactAmount is transport,
not a financial engine. No competing framework/dependency upgrade is needed.

## Implementation plan and decisions before coding

Add a pure Python financial-domain workspace package with immutable Money/source/
account/balance/classification/allocation types. Use signed int64 minor amounts,
explicit currency/exponent, initially USD/EUR exponent2; reject floats/bools,
unsupported pairs, extra fractional minor units, overflow and mixed-currency math.
No implicit rounding/conversion; JSON minor amounts are canonical decimal strings.
Canonical debits/outflows are negative, credits/inflows positive; this does not
infer income/expense/tax treatment. Preserve original normalized-provider sign facts.

Add the seven required financial base tables plus a necessary versioned allocation
set header. Connections are mock/synthetic only with a server-derived actor namespace;
accounts/transactions use provider+verified connection/account scopes and stable
UUID/unique constraints. No amount/date/merchant dedupe, live provider, raw payload,
credentials, full account numbers, account matching or pending-to-posted engine.

Source revisions/classifications/snapshots/allocation history are append-only. Keep
immutable source facts, separate provenance/confidence, and prefer explicit user
classification over later automated suggestions. Unknown balance/confidence/time
stays null; available credit/credit limit is separate from cash. Amount/removal
corrections reopen active splits rather than silently editing a user's decision.

Use narrow fixed PostgreSQL writer functions, explicit Owner/source checks, revoked
PUBLIC execution/direct runtime DML, hardened search paths and ENABLE/FORCE RLS.
This extends P0-06's trusted-role boundary to restrict all financial write paths;
it does not grant a bypass/admin role to the app. Security-definer writers/constraint
triggers run as the existing trusted migration owner and must validate every actor,
source/target and invariant before writing/returning. No dynamic SQL or arbitrary
provider payload is executed. Owner RLS remains on ordinary reads.

Finalization locks its source row, requires source/allocation revisions, checks
authorized targets, exact signed/currency conservation and bounded entries, writes
the whole set atomically and activates it. Deferred DB constraints validate sums,
source/header lineage and active split consistency even with concurrent/direct
function calls. Classification cannot rewrite source records. Repositories consume
fresh AuthorizedScope; destination attribution never permits source reads.

Expose bounded scoped financial reads with generated safe-money API contracts;
ingestion stays an internal synthetic repository seam for P0-08/10. No demo data,
financial dashboard, tax engine, production banking or later-phase workflows.

## Validation, docs and phase planning

Test pure exact arithmetic/serialization/precision and real PostgreSQL scoped
duplicates/concurrency/atomic sum/rollback/revisions/provenance/null balances/RLS/
non-bypass/direct-write restrictions. Verify clean and upgrade migrations preserving
P0-06 data, actual runtime package installs and readonly API/auth/browser regressions.
Keep existing private4GiB/20GiB/no-backup constraints; no new services/public route.

Create Proposed ADR-007 before code, required financial dictionary/invariant/ER/
future-contract docs and update ADR-004/setup/commands/schema/client/handoff. Resolve
P0DOC-004 via the mandatory domain dictionary; broader product/design consolidation
remains optional. Trace changes to Phase1 ingestion, Phase2 analytics and Phase3
review without implementing their tables/workflows; preserve original specifications.

Phase0:6/16 accepted,7/16 projected only if independently accepted. No50% threshold
yet. Existing PLAN-01-001/PLAN-02-001 remain; next task acceptance could bring the
50% planning trigger closer. Do not self-accept this task or auto-start P0-08.

## Implemented components and contracts

New local uv workspace package `fincopilot-financial-domain==0.0.0` has no external
runtime dependencies. Frozen Money/account/source/allocation/classification/balance
types and canonical entity dataclasses live under `packages/financial-domain/src`.
Root/API workspace metadata, lock, Docker COPY and Ruff/mypy targets include it.
Existing external package pins are preserved; uv resolves51 packages including the
new local package. Backend API/repository/migration implementations remain in the
existing modular monolith, with no extra services or scheduler.

`p007_0004`, after `p006_0003`, adds the seven specified base tables and the
necessary `allocation_sets` header for immutable complete-set history. Scoped
provider/verified namespace uniqueness and composite lineage/currency FKs retain
stable UUIDs. Runtime has SELECT/FORCE RLS and six narrow authorized writer functions;
no direct financial DML. SQL uses static identifiers, bound data, hardened function
search paths and no PUBLIC execution. Deferred constraints independently check
exact complete sets and active-source consistency. Migration owner remains the
trusted maintenance boundary; runtime gets no bypass/admin role.

Imports require expected current revision for different corrections (0 for creation),
while equal current-fact retries are idempotent. An old retry cannot revert a new
correction; competing corrections have one winner. This is local concurrency control,
not verified provider event ordering. Amount/removal corrections reopen an active
split and retain its exact history. Metadata-only corrections preserve valid splits.
Source/classification/allocation revisions are independent; pinned source versions
remain visible after correction, without silently reconfirming interpretations.

Seven new API path templates provide bounded scoped accounts/balances/transactions,
consistent detail, user classification and allocation finalization. There are18
OpenAPI paths in total; JSON/TypeScript were regenerated offline. All financial
amounts are canonical strings, including values beyond2^53; known confidence is
also exact text. Client writes cannot supply provenance, confidence, actor or source
facts. Cookie writes use the existing CSRF boundary. Missing/foreign scope fails
closed, stale writes409 and invalid financial constraints422. Detail is a single
statement snapshot so concurrent writes cannot mix source and decision pointers.
No source-ingestion/account-creation/balance-write HTTP route or financial UI exists.

## Migrations and recovery

The isolated fixture refuses an existing app schema, initializes through P0-06,
commits a synthetic user/workspace/Owner sentinel, upgrades twice, asserts its
preservation and removes exactly that sentinel before tests. Every run uses separate
random credentials, labelled PostgreSQL/Redis containers, tmpfs data and the real
non-superuser/non-bypass app role. The live DB is never reset as a migration test.
All temporary financial fixtures are cleaned by the trusted fixture role in dependency
order. Runtime cannot invoke generic helpers or alter/delete financial history.

Automated downgrade refuses destructive history removal. Recovery requires a reviewed
forward fix preserving source and decisions; this does not establish backup recovery.
The owner's4GiB RAM/20GiB disk/private-only/no-backup decisions remain in force.

## Test evidence

Commands run on `fincopilot-dev`, `/srv/fincopilot/source`, Python3.12.3/Node24.22.3,
uv0.13.12/pnpm10.34.9 and the existing pinned container stack. Exit0 unless noted.

| Command / evidence | Actual result |
|---|---|
| `uv lock`, `uv sync --frozen --all-packages` |Local package integrated;51-package lock, no external pin upgrade |
| `uv run --frozen --no-sync pytest -q tests/backend/unit` |117 passed;35 pure-domain and13 financial API cases added to69 baseline |
| `make verify` |169 total unit/safety/component cases; Ruff, strict mypy29 files, ESLint, TS, offline locks and generated schema/client drift passed |
| `make test-integration` |29 real PG/Redis cases passed in8.86s; stopped isolated DB readiness503/liveness200 passed; owned test resources removed |
| `make build && make migrate && make up` |API/web built sequentially; guarded live development upgrade to p007_0004 and7 healthy services |
| `make verify-infra` |Actual protocols/privileges/loopback/private networks and marker persistence across restart passed; unavailable reset deleted nothing |
| `make test-browser` |Actual hosted login/registration/logout/expiry,4 authenticated Chromium scenarios, workspace flows and empty scoped financial reads/foreign denial passed; owned QA identity removed |
| Private runtime audit,16:40 UTC |24 API +5 domain Python file hashes and13 package versions match; current API/web image manifests, headp007_0004,7 healthy/no OOM, health/ready200 and anonymous me401/Today307 |

An early22-case run passed before adding upgrade/API/extra-negative coverage. A
subsequent migration failed at fixture setup because the new PL/pgSQL CASE expression
in an IF condition needed parentheses; fixed before live migration and29 cases then
passed. The first error output was dominated by SQL/duplicate fixture failures;
the wrapper now stops at the first failure with bounded sanitized diagnostics.
Ruff import/unused-import errors were fixed without suppressions. Inspection also
found NULL expected generations could bypass a plain SQL inequality; changed to
`IS DISTINCT FROM` and verified direct-writer rejection. These failed/intermediate
states are not claimed as passing evidence.

## Acceptance evidence for independent review

| Required scenario | Evidence |
|---|---|
| P0-07-TEST-001 duplicate/concurrent import |Eight simultaneous equal imports share one UUID/revision; different account namespace stays distinct |
| P0-07-TEST-002 exact -120000/-90000/-30000 |Repository and authenticated HTTP success, full atomic header/entries |
| P0-07-TEST-003 bad -90000/-40000 |Python and direct DB writer rejection; prior active set/generation/history unchanged |
| P0-07-TEST-004 competing finalizations |One commit/one conflict; stale and NULL generation rejection |
| P0-07-TEST-005 exact0.10+0.20 |30 minor units, float/bool/precision/overflow rejected, independent Decimal context |
| P0-07-TEST-006 mixed currency |Pure arithmetic/allocation and direct SQL USD/EUR rejection |
| P0-07-TEST-007 facts separate from decisions |Classification/provenance changes preserve source amount/date/identity; user decision beats later suggestion |
| P0-07-TEST-008 material correction |New source version, needs_review, cleared active set and retained history; stale retry/competing correction denial |
| P0-07-TEST-009 allocation is not access |Source-scoped get/list and raw counts/aggregate deny business Accountant/foreign user; all eight tables FORCE RLS/direct DML checked |
| P0-07-TEST-010 unknown/credit balance |Null stays null in PG and HTTP; cash/credit semantics and snapshot-conflict rejection |
| DB enforcement and safe transport |Deferred partial set rejected at commit; unauthorized target/currency rollback; signed int64 strings beyondJS-safe range; CSRF/forged-provenance denied |
| Future contracts / required docs |Documented only; no premature tables, provider integration or tax engine |
| Maintainer acceptance |Pending; implementer does not self-accept |

## Security review, limitations and handoff

No provider/LLM calls, real customer data, bank credentials/full account numbers,
raw retained payloads, browser token storage, implicit FX/rounding, fabricated
confidence/time/balance, account matching or tax deductibility was introduced.
Existing source scope/authentication/CSRF and migration/runtime identities are reused.
Trusted writer functions depend on the verified actor GUC; arbitrary malicious
backend SQL or trusted administrators remain outside that boundary, as in P0-06.
This is not a claim of final P0-11 threat review or production readiness.

| Remaining limit / owner | Concrete handoff |
|---|---|
| Only mock provider and USD/2/EUR/2 |P0-08/09 and future provider work must verify external namespace/ordering/signs/consent; currencies require coordinated registry/schema review |
| Immutable account metadata; no shared financial grants |Future approved workflow must version metadata/ownership and implement explicit source consent, not reinterpret attribution |
| No full pending/posting, transfer matching, freshness/coverage or aggregates |Phase1/2 must reconcile the documented contracts; no financial UI or analytics promised |
| Classification can remain pinned to old source revision |Future review must detect source mismatch, preserve explicit decisions and revalidate downstream interpretation |
| No expense evidence, professional review or tax rules |Phase3 owns approved review/evidence/rule contracts; candidate is not deductible |
| Narrow SQL writers are trusted migration-owned code |P0-11/15 review boundary, revocation/consent and future worker reauthorization; no extra runtime grants |
| No demo seeds/reset yet |P0-10 uses internal scoped repositories, exact signs/nulls and expected source revisions; never live DB reset |
| Uncommitted aggregate source, legitimate Git author unset |Review external source manifest/archive plus preserved index/worktree patches; no invented commit/push |
| Compact guest with deferred backups |Measure future worker/load/cache growth, preserve4GiB/20GiB and private access; no recovery guarantee |

## Documentation impact and rolling-wave assessment

Required domain dictionary [GLOSSARY.md](../../../product/GLOSSARY.md), ER/invariants
[FINANCIAL_DOMAIN.md](../../../architecture/FINANCIAL_DOMAIN.md),
[future contracts](../../../architecture/FUTURE_FINANCIAL_CONTRACTS.md),
[API](../../../api/FINANCIAL_DOMAIN.md) and
[runbook](../../../development/FINANCIAL_DOMAIN.md) were created. ADR-007 was proposed
before code; ADR-004 records the compatible financial extension. Root/package/API/
security/development/scripts/test docs, generated contracts, manifest and roadmap
are updated together. Original AGENTS/vision/Phase0/execution/planning/lifecycle
documents remain unchanged. New financial concepts make P0DOC-004 a required
dictionary deliverable, now implemented for review. P0DOC-001/003 broader product/
design consolidation stays optional; no material product/brand decision is invented.
P0DOC-002 carries resource/trust/revocation risks to security review.

Verified acceptance is6/16; projected7/16 if P0-07 is independently accepted.
No50%/75%/closure trigger has been reached. ROADMAP and PLAN-01-001/PLAN-02-001 were
revisited against actual source/version/scope contracts. Phase1 ingestion must adopt
verified identity/event sequencing and exact immutable facts; Phase2 aggregates must
preserve source permissions/nulls/currency and avoid double counting; Phase3 reviews
must pin source/allocation/rule revisions. No material conflict with their provisional
scope or authorization for those phases is asserted. No new phase pack is fabricated.
Worker/AI consumers must reauthorize and reuse deterministic Python calculations.

## Runtime evidence and review checkpoint

After build/migration, infrastructure restart and hosted browser checks, the final
16:40 UTC audit measured MemAvailable2461796KiB (~2404MiB) and root free4218368000
bytes (~3.93GiB). API91.13MiB/256, web51.37/256, Keycloak486.3/1024,
gateway44.69/64, PostgreSQL40.82/512, RabbitMQ84.33/512, Redis7.914/128. These
are point-in-time readings, not peak/load benchmarks. No service, port, public
route, resource size or backup configuration changed. The live transactions table
is empty; positive financial fixtures remain confined to isolated tests. Existing
hosted identity/workspace behavior and actual runtime/source consistency passed.

Continuation recovery: resumed the same P0-07 branch and preserved all prior
staged/untracked work. Only intentionally generated schema/formatter artifacts were
adopted after hash checks; source synchronization refused unknown concurrent edits.
No second agent/run or unrelated project work was introduced. Six original protected
documents remain unchanged, and the manifest's16 IDs/dependency graph are preserved.

P0-07 is ready for independent review, not completed. ADR-007 remains Proposed.
The217-file source manifest/archive, staged/worktree binary patches, receipt and
runtime audit are preserved outside Git on both control and VM under the P0-07
review checkpoint. Its digest is external to the report to avoid self-reference.
Previous accepted source snapshots remain intact. The maintainer must accept this
concrete source revision before P0-08, as required by AGENTS sections4/12 and the
execution protocol. Do not automatically start another task or mark Phase0 complete.
