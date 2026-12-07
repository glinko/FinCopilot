# P1-17 — Personal and Business Attribution

Maintainer acceptance confirmation (2026-12-07): «Принял P1-17. Продолжай
P1-18 из ветки codex/p1-17-attribution…». Accepted source:
`d4f1764ef6350e46d4caf7db499b4f997c928333`. This supplements the verified
step closure below; historical implementation/test evidence is preserved.

Status: in_progress. Explicit assignment2026-12-07 after maintainer acceptance of
P1-16 at2e1b3331d30a7dc3fece184367d0418c0fbcd789. Base/clean integrated worktree:
`C:/Users/admin/.codex/worktrees/p116-history-integration/FinCopilot`; new branch
`codex/p1-17-attribution`. Exactly P1-17, no agents, push/main merge, Actions,
application deployment, infrastructure change or new provider experiment.

## Audit and baseline

Read AGENTS0.5, execution/lifecycle/planning and step policies, vision/roadmap,
Phase1 §§1.14/1.20.3/1.25.2, task/manifest/traceability, accepted CR-0001 closure,
ADR-014/020 and existing financial/privacy/workspace services and restricted
writers. P1-13 preserves canonical source identity; P1-16 stable taxonomy/manual
confirmation protection is maintainer-accepted. Reuse their actual services and
version fences, not just manifest flags. Preserve all24 accepted migration hashes.

Windows baseline with this worktree's API/domain on PYTHONPATH:
`C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -m pytest
tests/backend/unit/test_financial_domain.py tests/backend/unit/test_taxonomy.py -q`:
exit0,52 passed. Prior585-unit/373-PG-worker evidence at8fb771d is historical,
not a new execution. Native existing isolated harness/compact-VM resource lock and
unchanged600/900s budgets will verify changed SQL and affected broker paths.

## Reconciliation and plan

Reuse exact signed Money/atomic allocation sets and source/classification CAS;
no second allocation engine or automatic purpose/economic/tax rewrite. Add a pure
versioned attribution assessment, Owner review receipts and basic uncertain
transfer candidates. Candidates never merge sources, move money, confirm economic
type or disappear from reporting. Owner purpose feedback must not reconfirm old
category/economic/tax decisions merely by copying a full legacy classification.
Source/decision changes must produce needs_review/conflict with old history intact.

Actual missing decision: P1-DEC-04 disclosure remains explicitly pending in phase
reconciliation. All current financial services are Owner-only; Accountant role is
reserved but denies financial data, with no projection or grant service. The
[concrete ADR-021 proposal](../../../decisions/ADR-021-limited-business-projection.md)
defines a separate explicit grant and minimal allocated expense snapshot for an
existing same-tenant Accountant, internal synthetic-only. Obtain the actual
maintainer decision before implementing that access seam; independent Owner
assessment/review/candidate work may proceed. Do not call denial-only behavior a
passing positive F1-033 path or create role administration/provider rights.

Append0025 only if needed; keep existing source writers and RLS unchanged.
Review/source/allocation and recipient/consent races require real PostgreSQL,
negative direct/table/list tests and atomic rollback. Forward-fix/restore only,
no reset of shared state or destructive downgrade. No HTTP/OpenAPI/UI planned
in this internal foundation step; P1-20 owns views.

## Documentation and rolling planning

Create attribution/disclosure/review contract; maintain domain/source lifecycle,
privacy/access/consent/retention/threat, phase reconciliation, traceability and
handoffs with actual implementation. ADR-021 is proposed until answered.
PLAN-P1-HISTORY-001/HIST-01–07 remains proposed as integrated on accepted main:
use local PostgreSQL evidence, zero provider calls on reads, no repeated paid
enrichment. Freshness/rights/storage/retention/cost proposals remain assigned to
P1-19/20/21/22/25/26; no new task/edge/denominator or cadence.

Sixteen steps closed, projected17 only after actual completion. Mandatory
denominator remains unknown, so no percentage/milestone claim. PLAN-02-001 and
PLAN-03-001 remain: future analytics/expense intelligence must qualify source and
review uncertainty, preserve currency, ownership and access boundaries, and never
equate categories/business allocation with deductibility. No new phase execution.

## Validation, closure and handoff

Implementation and new unit/actual DB/worker/recovery/security checks pending.

Actual maintainer answer to the concrete ADR-021 proposal: «Да, реализовать
ограниченную проекцию». Record accepted bounded Sandbox grant, without source
RLS changes, accountant mutation/role administration, HTTP/UI, deployment or
real-data rights. Source/date/purpose/allocation and recipient/consent generations
must invalidate old disclosures. Implement only this accepted seam; no extra
independent approval of the same decision is required.

First implementation checkpoint: pure attribution/transfer rules, fixed internal
service and additive0025 (four forced-RLS receipt/projection tables, monotonic
workspace-membership disclosure generation, source/consent/version-bound grants,
private allowlist reader and reconciliation history guard). No legacy source RLS,
financial scalar writer, category, tax or economic decision is widened/rewritten.
Grant eligibility additionally requires a current independently confirmed expense,
posted debit and explicit finalized business allocation; it is never a tax claim.

Windows new pure cases:19 passed. Evidence-roster plus pure cases:29 tests/12
subtests pass. Integration collection finds23 new attribution cases, not executed
yet; one additional broker reconciliation guard case is enumerated separately.
Initial local style/type findings were corrected before native verification;
final ruff/format pass and `mypy --platform linux` passes114 source modules.
Native installed-source audit now includes both new modules; exact broker-only
omission roster adds only the new reconciliation test (70→71), with no skip/xfail
permission in the full worker profile. Native checks remain pending.

Nativefe7c250 Python quality exits0:604 units/zero omissions,114 typed modules,
111 format inputs/108 unchanged debt and original24 immutable migration pins.
First backend migration compiles/installs0025, then its preservation fixture
correctly detects the new memberships.disclosure_version column. Update the
expected legacy membership snapshot with exactly default1 while comparing every
old field unchanged; no discarded comparison or relaxed isolation. No PG/worker
passing result is claimed from that failed candidate. Add the required bounded
Owner review-queue seam and its local/negative tests before the corrected run.
One single-module Windows mypy invocation omitted sibling source roots and
reported import-untyped; full configured mypy immediately passes114 modules.

Corrected25d8c4a Python quality exits0 again604 units/114 modules/unchanged24 pins.
Its PG stage passes30 cases then the positive recipient projection fails42501.
Root cause: reconciliation_current also requires the *current actor* to be source
Owner, so it cannot authorize a recipient's approved derivative. Keep that helper
and all source RLS unchanged. In the fixed private projection reader, after checking
the exact recipient/grant and independently locked source/business Owner grantor,
test only canonical-link exclusion; never impersonate Owner or change actor GUC.
Actual full recipient/source-denial/race checks are repeated after this correction.

Final pure-rule audit also keeps legacy confirmed business purpose with missing
allocation in the review queue and labels rejected nonqualifying transfer history
as evidence_no_longer_matches.21 pure tests pass; these are conservative review/
explanation fixes, not financial rewriting or new rights. No SQL stage was passed
by the failed candidates; their cleanup completed and no worker run was claimed.
No current step completion or new provider verification claimed. Record actual
decision, commands/source/results/criteria and final metadata separately. Ordinary
closure follows step policy only after requirements/checks/docs and real questions
are resolved; P1-26 retains independent phase acceptance. Stop after this task.

At02db174 native Python passes606 units/114 modules/unchanged24 pins. The PG stage
passes271 cases (including all new grant/recipient/revocation cases), with57 known
broker omissions, then fails the existing maximum24-month family reset with57014
in275.85s. This is not a passing full profile. New direct source-version FKs expand
per-bank-row cascade fanout; use one sparse indexed source-version anchor shared
by all derivatives, keeping exact transitive scoped FKs/cascade and five forced-RLS
private tables. Original reset/600s/900s timeouts stay unchanged. Add the anchor's
actual wrong-workspace/revision constraints and post-grant source-denial assertions.
Repeat full native checks on the corrected source, including the same max fixture.

Corrected source8f897d2101b910e2281f4551f7c5e5edae6c3c94 has606 native units,
114 typed modules,111 checked format inputs/108 unchanged debt and24 unchanged
migration pins, exit0. New source-constraint coverage is26 attribution cases plus
one broker guard (full expected collection400); collection is not passing evidence.
Windows OpenAPI export check exits0 with unchanged actual schema. No HTTP/client,
dependency/lockfile, runtime image or infrastructure input change. Full native
current/clean/recovery/broker checks remain in progress against this source.

## Corrected actual PostgreSQL checkpoint

At8f897d2 the unchanged backend harness current profile exits0:329 passed,
71 exactly enumerated broker omissions,383.04s; validator confirms400 collected
cases. All26 new attribution cases pass, including exact mixed atomic rollback,
manual conflict/review queue, current minimal projection, direct source denial
*after grant*, six authority/input invalidations, read/revoke and source/grant
races, and wrong-workspace/version anchor FK rejection. The same maximum24-month
reset/persona scenarios pass with the original statement and harness timeouts.
The shared indexed anchor resolves the observed regression without weakening
lineage, RLS, assertions or budgets. Clean1/2.10s and recovery1/1.41s pass without
omissions; protected restore/DB-loss completion and full400-case broker evidence
are recorded below when actually complete. Step stays in_progress meanwhile.

The backend harness subsequently exits0: protected isolated pg_dump/restore at0006
upgrades/idempotently reachesp117_0025 with owner/ACL fidelity, stable identities,
history/nulls/exact currency totals and runtime RLS preserved. Controlled isolated
DB loss returns sanitized readiness503/liveness200. Only owned resources removed.
The full400-case PostgreSQL/Redis/RabbitMQ profile now runs against the same8f897d2;
installed API/domain attribution, worker/provider and telemetry hashes match that
source. No test deadline, scanner threshold, source RLS or live service changed.

Downstream impact: projection snapshots are permission-bound derivatives, not new
bank facts. P1-18/19/20/21 consumers/cache/export paths must recheck tenant/actor/
grant generations, avoid Owner-wide totals or unrelated personal counts, and never
double count a business allocation with its original source. Phase2/3 planning
retains qualified currency/review/coverage and tax-evidence requirements. No new
phase pack, graph edge, milestone denominator, paid call or implementation task.

Final coverage audit adds two test-only F1-024/025 scenarios: an actual personal
credit-card business split with partial disclosure, and a personal purchase on an
actual business-use card with no projection. They assert unchanged ownership/usage
and bank facts; no production code/migration/harness changes. Full broker profile
still runs frozen8f897d2. After its cleanup, repeat the current/clean/recovery
profile on this test-only revision, retaining actual source-bound broker evidence
for byte-identical executable inputs. Do not claim these added cases passed until
they actually execute, or relabel the earlier400-case worker run as402 cases.

Full worker harness at8f897d2101b910e2281f4551f7c5e5edae6c3c94 exits0:
400 passed in672.05s, zero skips/xfails/omissions. Installed new API/domain and
existing worker/provider/telemetry source hashes match. The new purpose-on-shadow
reconciliation guard and all71 broker cases execute successfully under the
original900s limit. Nonce-owned resources removed; live stack untouched.

After that cleanup, the serial native handoff loads test-only6d58dcb. Static
`git diff8f897d2` verifies all apps/packages/migrations/scripts/infrastructure,
conftest, broker cases and roster are identical; only two additional non-broker
card scenarios and documentation differ. Repeat current/clean/recovery against
that source. Its added cases are not broker omissions and must actually pass;
the already successful unchanged71-case broker evidence remains source-bound.

## Final verified source and delegated completion

Final test revision6d58dcbfeb7562c00d4bf736e2b833c1cf9f193b exits0 in native
Python and backend harnesses:606 units/zero omissions/114 modules;331 current PG
cases and71 exactly enumerated broker omissions in389.67s; clean1/2.09s and
recovery1/1.24s; protected0006→0025 restore/upgrade/idempotence, owner/ACL/data/
RLS and isolated readiness503/liveness200. Both added card scenarios actually pass.
Owned resources cleaned, original/live data untouched.

Financial/migration/harness core remains byte-identical to8f897d2, whose full400
PG/broker cases passed672.05s without omissions. The final delta adds only two
non-broker test functions plus their AccountInput import and documentation; all
previous test functions and broker cases/roster remain unchanged. Therefore402
distinct restricted PG cases are actually exercised across this source-bound
matrix, including all71 broker-only cases. No claim that402 ran in the earlier
400-case command. Original statement, backend600s and worker900s limits remain.

| Command / environment | Actual source | Result |
|---|---|---|
| `.venv/bin/python scripts/ci-check.py python`, existing native VM |6d58dcb|exit0;606 units,no omissions;114 typed modules,111 format inputs/108 unchanged debt,24 predecessor migration pins, repository/infrastructure checks pass|
| `python3 scripts/verify-backend.py --isolated-only`, isolated PostgreSQL/Redis |6d58dcb|exit0;331 current/71 exact omissions,389.67s;clean1/recovery1/protected0025 restore/DB-loss pass|
| `python3 scripts/verify-workers.py`, isolated PG/Redis/RabbitMQ |8f897d2,identical executable inputs|exit0;400/400,672.05s,zero omissions;installed API/domain/provider/worker/telemetry hashes match|
| Configured `mypy --platform linux`,Windows |8f897d2 code|exit0;114 modules;single-file import-root mistake above is not passing evidence|
| New pure attribution cases plus evidence-roster checks,Windows |same pure code|21 pure cases pass;earlier19+10 roster cases/12 subtests pass;latest complete606-unit native gate includes all pure cases|
| `scripts/export-openapi.py --check`,Windows |unchanged public routes|exit0;actual schema/client surface unchanged|
| Unchanged native scanner/canary and redacted Gitleaks `git --log-opts=eef4c36..HEAD` |6d58dcb|exit0;zero new-range findings;historical/main CI follow-ups remain|

Acceptance mapping:

- TEST-001 / F1-023–026: exact signed mixed split and matching business context,
  invalid atomic rollback, purpose correction/rejection/manual conflict/source
  re-review and local queue pass. Personal-card business purchase and business-card
  personal purchase keep actual ownership/usage/bank facts unchanged. Basic paired/
  one-sided transfer uncertainty/rejection/history/CAS passes without canonical
  merge, economic/tax/category change, invented counterpart or reporting exclusion.
- TEST-002 / F1-033: actual non-bypass Accountant read sees only explicit granted
  business portion/date/merchant/purpose; membership alone reveals nothing. Exact
  allowlist, post-grant direct source/account/finance denial, source/grant race and
  locked read/revoke ordering pass. No original balance/history/count/scope leak.
- TEST-003: wrong Owner/tenant/revoked consent, private tables/helpers and unknown/
  foreign grant denials pass. Source, allocation, purpose, consent regrant, workspace
  role return and tenant-member generations cannot revive old grants. Source-anchor
  wrong workspace/revision is rejected by actual FK constraints. Sparse/indexed
  cascade preserves original maximum24-month reset checks, source versions and RLS.
- All24 predecessor migrations stay immutable; append0025 only and pin its tested
  bytes on closure. No changed source RLS, account ownership, exact-money engine,
  external provider, dependency/lockfile or runtime image. Forward-fix/verified
  isolated restore only; no destructive downgrade or reset of shared data.

Documentation: accepted ADR-021 and attribution/disclosure/review contract; updated
financial domain/provider storage/future contracts, source/consent/access/privacy/
retention/threat, phase reconciliation/spec, traceability, acceptance/manifest and
current roadmap. All HIST proposals/addenda survive without new IDs/edges/authority.
P1-18/19/20/21/22/25/26 handoffs and PLAN-02-001/03-001 remain explicit. Minimal
projection is a derivative, never authority to query or aggregate personal sources.

Limits: internal synthetic-only service; no HTTP/UI/enrollment/accountant writer,
live banking/data-use rights, paid/provider/worker activation or deployment.
No tax determination; Phase2 full matching/reporting and P1-21 scoped export/
erase/restore suppression remain assigned, with no new retention duration/promise.
Original working-tree design/transfer artifacts are untouched; main/origin/main
remain291fdfd. No push/main merge or GitHub Actions run.

Closure mode: implementer_verified under STEP_ACCEPTANCE_POLICY.md after actual
ADR-021 maintainer answer and verified mandatory checks/docs, not independent phase
or fabricated human acceptance. Set P1-17 completed; seventeen steps closed,26
visible and mandatory denominator/percentage unknown. P1-26 retains independent
phase review. P1-18 stays pending for a fresh invocation; stop after this task.
Final committed metadata/secret/projection checks and progress-only receipt follow.

## Committed metadata and actual publication

At97f3828af8ce249ee515bf4379f6c34a597c3224 native committed checks exit0:
110 format inputs/108 unchanged debt; all25 migration pins match actual bytes,
all24 predecessor pins and original debt mappings unchanged. Full taskeef4c36..HEAD
secret delta has zero findings; unchanged scanner/canary still rejects adjacent
synthetic keys. Linux projection/publisher regressions pass39 tests/12 subtests,
zero omissions. Safe YAML/spec/report/path/DAG checks confirm16 Phase0 and17 Phase1
completed steps, P1-18 pending/P1-26 independent,26 visible and null mandatory/
percentage. All ten HIST proposal limitations and the source plan remain unchanged.
Static source comparison proves executable/migration/harness inputs equal8f897d2;
AST comparison preserves every old attribution test function and adds exactly the
two actually executed card scenarios. Windows hygiene passes649 files/no findings.

Actual progress-only publication2026-12-07T18:33:35.417642Z:
source97f3828af8ce249ee515bf4379f6c34a597c3224, previous6c8f192. The deployed API
parsed staged bytes and read Phase1/checkpointP1-17,26 visible/17 completed,
stale=false,no percentage. Canonical HTTPS/roadmap/200 with normal TLS verification.
Existing operation→sync locks, protected previous pair and atomic replacement/
rollback retained. Exact six service IDs/images/start times and release/deployment
marker hashes are unchanged: app8e9ca1c/p114_0022 review/synthetic, not P1-17 code.
No financial DB access/migration, app restart, provider/worker activation, timer,
GitHub push/main merge or Actions. Protected receipt/recovery pair:
`deployment-records/p117-97f3828a-publication/`.

Final handoff: clean `codex/p1-17-attribution` in the integrated worktree above.
Main/origin/main remain291fdfd; original checkout/design/transfer artifacts remain
untouched. Exactly P1-17 closed; P1-18 requires a fresh invocation. No phase or
production acceptance inferred. Later receipt commits change documentation only;
published source97f3828 continues to identify the actual tested metadata snapshot.
