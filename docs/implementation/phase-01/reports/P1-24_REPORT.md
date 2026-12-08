# P1-24 — Extended Mock Provider

Status: completed; implementer_verified at `4ee0c060127f8053dfa18cdc135666b23ab7b955`.
See the final combined-source closure/evidence below; historical checkpoints remain.
Base fc54fd83b2dd0c4229a1d6393d0d4d14a736d328; branch
codex/p1-24-mock-scenarios, owned p124-mock worktree. Explicitly assigned P1-24
inside the maintainer-authorized parallel P1-21/22/24 batch. CSV remains out of scope.

## Audit, baseline and plan

Read AGENTS0.5, vision, closed CR-0001 snapshot, execution/lifecycle/planning
protocols, Phase1 §1.28.2/F1-036, task/pack/manifest, accepted P1-09/10 evidence,
ADR-014/015/016 and existing Mock/synthetic/gateway/sync/reconciliation/events/
enrichment and integration fixtures. Reuse immutable source/tenant/consent and
worker contracts. Current source has20 closed steps/26 visible, mandatory
denominator unknown; Phase2/3 planning proposals remain, no new phase execution.

Windows baseline actual owned API/domain on sys.path: initial command referenced
nonexistent test_provider_gateway.py and exited4/no tests; corrected command
`C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -c "import sys;
sys.path[:0]=['apps/api/src','packages/financial-domain/src'];import pytest;
raise SystemExit(pytest.main(['-q','tests/backend/unit/test_synthetic_data.py',
'tests/backend/unit/test_provider_contract.py','tests/backend/unit/test_initial_sync.py']))"`
exits0:71 pass/4.04s. No result is inferred from the invalid-path invocation.

Plan: add finite scenario-v1 source timelines through accepted Mock provider;
15 seeded fault/recovery cases with independent canonical/event/quality oracle
under tests/evaluation; dedicated actual restricted PostgreSQL cases using
existing sync/reconcile/event seams; exact10000 source/replay golden regression
in its own module. No new broker skip cases. Root coordinates real native
resources, common harness/client/manifest/progress, migration chain and final
combined evidence. No registry activation, migration, dependency upgrade, API,
infrastructure, provider call, push/main/deploy or financial timeout change.

## Documentation and rollback

Create scenario catalog/reproduction runbook, new fixture/oracle, task evidence
and task-spec links; preserve synthetic-v1 golden and existing Mock defaults.
Scenario controls do not repair authorization, map account identities, grant
consent or choose canonical records. Expected results never enter runtime input.
Rollback removes opt-in source caller/modules and tests together; canonical
schema/history is unchanged. Phase2/P1-25 consumes qualified source facts and
independent oracle, not fabricated complete/fresh data or live-provider evidence.

## Verification / handoff

Implementation and focused native checks are recorded below. Full combined
regression and closure belong to root; no completion claim yet. Earlier pending
and failed candidate entries remain historical evidence, not the latest result.

## Implemented source and independent evaluation

Candidate a80410f16c618a9b4002d6e265017c9c0e9280c4 introduces only new files:
`apps/api/src/fincopilot_api/synthetic/scenarios.py`, dedicated unit/scenario/
golden tests, `tests/evaluation/mock_scenarios_v1.json` and this report. Subsequent
compatible review adds the source catalog/runbook, task link and an explicit
abandoned-lease/fenced-old-worker assertion in scenario10. Root owns actual
verification harness wiring and all shared schemas/client/manifest/progress.

Source version scenario-v1 retains accepted Mock profiles/context/lifecycle and
uses explicit seed/date/finite stage controls. It never imports oracle labels,
grants authority, performs network I/O or activates a registry. Runtime-visible
input contains original synthetic facts only. The independent evaluation JSON
holds final signed amount/status/revision, event counts, source-history/quality
qualifications and golden financial totals outside the application input.
Source serialization hash is a reviewed regression pin, not a substitute for
independent exact arithmetic, stable-identity and real SQL assertions.

Fifteen dedicated actual DB cases are implemented over existing restricted
initial_sync/reconciliation/webhook/event/enrichment/readiness seams. They require
native execution. Explicit source failures, checkpoint/cooldown persistence,
source-revision/lease CAS, consent race, canonical source review and negative
workspace/actor/tenant access assertions are present; no stubbed SQL writer or
expected-answer product path. Existing actual broker process-crash/ACK tests
remain complementary, not replaced by claiming a simulated abandoned lease is
an OS process termination.

The exact10000 case resides in separate test_mock_golden.py. It imports100 bounded
100-record pages, reimports a fresh complete snapshot and compares actual Owner
bank IDs/versions and audited events. Expected USD2 totals:2000 inflows2121787,
8000 outflows-4908408, net-2786621, exactly10000 distinct IDs and creation events.
Complete Mock inputs still do not establish complete/fresh real bank history.

## Actual local validation

The same owned-worktree sys.path command now includes test_mock_scenarios.py
plus the71 baseline cases: exit0,96 passes/5.81s (25 new cases). Initial new
unit invocation had24 pass/1 failure because the assertion used a nonexistent
SourceFacts.amount property; fixed the test to accepted source_amount and reran
successfully. No product behavior/assertion was weakened to address it.

`C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -m ruff check apps/api/src
tests/backend packages/financial-domain/src`: exit0. Ruff format on all new Python
files: exit0. Full `python -m mypy --platform linux`: exit0,125 modules.
`pytest --collect-only -q tests/backend/integration/test_mock_scenarios.py
tests/backend/integration/test_mock_golden.py` with owned source on sys.path:
exit0,16 exact cases collected/1.79s. Collection is not a passing integration run.

## Contracts, resources and rollback

No migration, lockfile, accepted golden/debt pin, existing Mock default, financial
calculation, provider contract or consent/retention policy changes. The only
shared harness requirement, coordinated with root: an ephemeral existing
fincopilot_worker role in the nonce-owned test PostgreSQL, authenticated with a
protected generated password and exposed only as
FINCOPILOT_SCENARIO_WORKER_DATABASE_URL. This avoids activating the79 existing
broker-only cases through their legacy WORKER_DATABASE_URL switch. Our fixture
fails if neither authorized scenario/full-worker URL exists, checks actual
least-privilege role and inserts only its scoped principal. The inert valid
broker URL is never used. Root adds an explicit strict backend-golden profile,
without changing financial SQL limits or silently skipping its mandatory case.

Rollback removes opt-in source modules/callers and corresponding tests/docs;
no database downgrade or deletion of source/history is required. No proof from
Quiltt/FinGoal/paid processing, real/customer data or production deployment is
claimed. Credentials, raw failed SQL/parameters and financial payloads stay out
of logs/reports. Maintenance account remapping/expiry in scenario fixtures is
synthetic test setup, not product grant/role/repair bypass.

## Documentation impact and planning/handoff

| Trigger | Document / action | Current result |
|---|---|---|
| New opt-in source/fault controls | docs/development/MOCK_SCENARIOS.md created |15 scenarios, independent oracle, exact10000 contract, safe reproduction/limits |
| Source/test execution | P1-24 spec/report maintained | Candidate/local evidence recorded; mandatory native evidence pending |
| Shared harness/profile | Root-owned verify-backend/verify-workers/ci evidence | Root coordinates exact golden profile and generated restricted role; not edited by this task branch |
| API/schema/security/retention | Existing financial/ADR/consent contracts inspected | No API, new permission, migration or retention policy; no new ADR needed |
| Manifest/roadmap/public source | Root owns integrated coordination | No status/count/phase approval invented by child agent |

Rolling-wave assessment: main fc54fd8/P1-20 has20 closed steps/26 listed, mandatory
denominator/percentage unapproved. This task's native verified completion could
increase accepted source count; parallel work is not counted prematurely.
PLAN-02-001/PLAN-03-001 remain the existing next-phase/N+2 proposals. P1-25 should
reuse the scenario catalog, external-rights gaps and actual combined-source
financial/security/load evidence, without declaring Mock a live-provider pass.
P1-21 supplies deletion/regrant/restore suppression contracts and P1-22 owns
usage/telemetry; source faults cannot bypass either. No downstream spec/policy
change or new phase is approved here.

Required document/source checks are locally maintained; integrated native results,
source-bound report finalization and final task closure remain root's next action.

## First native scenario failure: retained partial-source provenance

Root's focused candidate e5f235a first native attempt:3 pass, then S04 fails
because actual history_coverage is partial, while the initial evaluation oracle
incorrectly expected unknown. Native log is retained at
/srv/fincopilot/deployment-records/p12124-first-check.log. Golden was not run.
This is a failing oracle assumption, not evidence of a production-writer defect.

Source audit confirms immutable p111_0019: worker.sync_commit explicitly records
source_revision_requires_reconciliation when a changed existing bank fact is
observed; sync_status reports partial whenever that run's issue_count>0.
p113_0021 adds the same issue for explicit removals/aliases; an unproved rebound
mapping records source_mapping_requires_reconciliation. An explicit Owner review
fixes the canonical state but intentionally does not erase the historical capture
issue. Current overall readiness independently remains unknown where bank/source
coverage/clocks are unverified.

Correct the independent final oracle for S04/S06/S07/S11 to partial, retaining
exact expected issue reasons. Strengthen all15 cases to compare actual historical
issue_count/reason audit with the oracle; all canonical IDs/amounts/revisions,
event counts and quality assertions remain. S10's incomplete intermediate window
stays partial, then becomes unknown once all source pages finish with zero issues.
No production/migration/SQL limit or assertion is disabled. Native repeat required.

## Second native scenario failure: account-only reference change

Root's second focused candidate69e1d05:10 pass, then S11 fails because its
post-proof observation has the original opaque transaction UUID rather than None.
Native log retained at /srv/fincopilot/deployment-records/p124-second-check.log;
25 new unit cases pass/2.39s in that native run, golden is not executed.

Immutable p113_0021 lines393–395 explains this accepted behavior: after the
fictional verified new account mapping explicitly identifies the original cash
account, the unchanged external transaction ID primary resolves the original
transaction through the existing (account_id,external_id) fallback. Scenario11
changes only an account reference, unlike the older reconnection fixture which
changes both references. The earlier unmapped-account stage was correctly
quarantined and created no extra canonical transaction.

Correct the post-proof assertion to require the exact original transaction UUID,
then explicitly assert source_revision remains1 and bank facts remain byte-for-
byte equivalent BEFORE Owner review. Keep the explicit reviewed link/decision,
one canonical account/transaction and exact event/quality/issue assertions.
Do not change source inputs to manufacture an unknown transaction, and do not
relax identity, bank-history, financial or permission checks. Native repeat needed.

## First native exact10000 attempt: closed transient failure under investigation

Root's isolated golden candidate69e1d05 fails after201.25s during execute_page
at test_mock_golden.py:89 with the worker's closed SyncTemporaryFailure. Log:
/srv/fincopilot/deployment-records/p124-golden-check.log. No golden pass is
claimed; the final financial fingerprint was not reached. Existing SQL, lease,
provider and harness deadlines remain unchanged. No automatic retry is added.

The production worker intentionally suppresses raw DB errors from its public
exception. The original cause still exists in the Python exception context.
Add a test-only bounded, cycle-safe structural diagnostic on failure: zero-based
replay/page, five-character SQLSTATE, identifier-only PL/pgSQL function names
and constraint name. Do not stringify driver errors, SQL statements, parameters,
request/cursor/lease values or financial payloads. This enables the next native
attempt to identify the exact failing boundary before choosing an actual fix.
No production source or database writer is changed on an unverified hypothesis.

Local diagnostic checks: an AST-loaded helper exercises wrapped SQLSTATE/function
extraction, excludes sentinel secret SQL/params/messages, empty non-DB errors,
invalid SQLSTATE rejection and a cyclic cause/constraint chain:5 checks pass,
exit0. Ruff check/format and git diff --check pass, exit0. Native cause/result
remains pending. Immutable source audit also confirms scenario source rows are
already cached once per finite stage; this is not a repeated10k source generator.

## Measured growing canonical-lookup deadline and additive candidate fix

Root native candidateab3048d exact golden fails after178.93s: zero-based
replay0/page67, SQLSTATE57014, function worker.sync_commit, constraint absent.
Closed diagnostics work as intended. The function name identifies the outer
reconciliation writer rather than a nested financial writer. Latest15 scenario
PostgreSQL cases pass separately according to root; this does not make the golden
pass or establish an integrated closure.

Source audit finds the growing access path in immutable p113_0021: for every
previously unseen source transaction the outer writer falls back to canonical
app.transactions by tenant_id/account_id/external_id. p111_0019 also uses that
provider-independent predicate. Existing bank uniqueness starts with provider;
tenant/source/identity indexes do not contain the entire lookup predicate.
At6700 existing records, repeated absent-key scans accumulate within one100-row
page. This is the concrete missing access path addressed here; the next native
EXPLAIN and exact golden must validate the candidate rather than treating this
source analysis as measured success.

Root reserved additive migration0031 after P1-21's0030. New p124_0031_sync_lookup
adds only non-unique transaction_account_external_lookup on
(tenant_id,account_id,external_id) INCLUDE(id,source_revision). It adds no data
right, provider inference, deduplication rule, financial constraint or runtime
metadata format. Original constraints, immutable migrations, source/consent/claim
fences, bank writers and SQL/provider/task deadlines stay intact. Index downgrade
removes only this acceleration structure and preserves all source facts.

The same mandatory exact-one golden checks actual index key/include ordering,
validity, non-uniqueness and absence of predicates/expressions. At6000 records it
executes the fixed absent canonical lookup with EXPLAIN ANALYZE and asserts this
index is used. Output includes only the closed probe/index/node names, row count
and execution milliseconds; no raw plan expressions, literals, parameters,
financial records or identities. Root authorized this isolated synthetic probe.

The final protected financial fingerprint now pages250 UUID-ordered records per
statement, with an explicit41-page bound including the terminal empty page.
All10000 authorized rows still feed identical IDs, exact sums, events, version
and replay hash checks. One current-authority transaction spans those reads.
This removes the earlier unbounded10k per-row reconciliation SELECT without
raising the app1500ms or worker3000ms SQL deadlines. Both100-page bank replays
and their complete10000-record expectations are unchanged.

Required native upgrade/index/plan/10k-two-replay evidence remains pending;
no golden success is claimed from local source checks.

Local candidate checks: owned worktree import-prefix pytest of
tests/backend/unit/test_mock_scenarios.py:25 passed/4.17s, exit0. Ruff check,
Ruff format --check for0031/new golden and git diff --check pass, exit0.
Owned base does not contain the parallel0030 migration, so migration execution
belongs to root's combined source and has not been fabricated locally.

## Remaining native writer deadline: smaller bounded golden pages

Root reports candidate66283bb reached6000 rows and measured the new canonical
lookup as Index Only Scan/0.068ms, then failed SQLSTATE53100 under192MiB tmpfs.
Candidate68d77a2 with512MiB tmpfs/768MiB PG cap fails after63.43s at
replay0/page15: SQLSTATE57014, only worker.sync_commit in the closed function
chain, no disk-full error. These results prove use of the lookup acceleration,
but DO NOT establish that0031 solved every writer deadline or that golden passed.
The different worker page failure remains an explicit unresolved native result.

Root authorized a compatible golden-only PageRequest limit50. The exact10000
fixture now executes200 source pages for EACH of two full snapshots. The source
provider's100-row maximum, runtime configuration, source/consent/claim fences and
app1500ms/worker3000ms SQL deadlines are unchanged. This bounds one atomic page's
normalization/reconciliation/write work without retrying failed financial writes.
All10000 canonical/source IDs, exact minor-unit totals, revisions, creation-event
counts, zero update/removal effects, complete replay hash and actual Owner reads
remain mandatory; only the expected number of accepted checkpoints changes200.

Closed failure diagnostics now also extract identifier-plus-integer PL/pgSQL
function line locations from driver context. They still exclude statement text,
driver messages, bind parameters, secrets and identities. If a native deadline
persists, this identifies the actual statement boundary rather than claiming a
second index or changing immutable predecessors based on speculation. The safe
6000-row EXPLAIN remains and now occurs after zero-based page119. Native rerun
and final integrated regression remain required; this is not a completed task.

Local repeat: owned-source pytest test_mock_scenarios.py now26 passed/41.15s,
exit0, including the two complete50-row/200-page provider replays comparing all
10000 source records. Six AST-loaded closed-diagnostic checks cover safe function
line extraction, secret exclusion, missing/invalid SQLSTATE, cyclic exception
context and bounded line integers; exit0. Ruff check/format and diff checks pass.
The inherited Mock cursor scan contributes source-only replay CPU in this unit;
it is separate from the native PostgreSQL statement deadline and is not described
as its proven cause. No source/provider runtime behavior is changed in this fix.

## Actual native golden checkpoint — candidate 99f22bc

Coordinator reports native candidate 99f22bc passes the mandatory backend-golden
case in 462.98s (7m42.98s), exit0. The strict XML verifier records exactly one
named executed case and zero skips/omissions:
tests/backend/integration/test_mock_golden.py::test_ten_thousand_golden_pages_replay_keeps_ids_versions_events.
Retained native log: /srv/fincopilot/deployment-records/p124-final-golden.log.
This child agent records the coordinator's actual native result and has not
claimed another local/native execution or invented an unavailable shell command.
The coordinator owns the full invocation, source snapshot and integrated evidence.

All 10000 canonical/source IDs, exact signed USD minor-unit amounts/totals,
single source revisions/versions and 10000 creation events pass. Each of two full
source snapshots executes 200 pages of 50 records. The second replay retains canonical
IDs, bank versions, exact current-view fingerprint and financial totals, with
zero repeated creation/update/removal effects. Actual protected Owner reads,
historical issue checks and qualified unknown real-bank coverage remain active.
The earlier 15 actual PostgreSQL scenario cases also pass in the coordinator's
focused verification; this entry does not substitute for their source-bound log.

At 6000 records, the closed actual EXPLAIN probe observes the expected Index Only
Scan, zero returned rows for the synthetic absent key, and 0.053ms execution time.
The golden environment uses the coordinator's temporary 512MiB PostgreSQL tmpfs
and 768MiB memory cap on the existing platform. App 1500ms/worker 3000ms SQL limits,
provider/worker task limits, strict 600s golden-profile bound and all financial
assertions remain unchanged. DB-down checks report readiness 503 and liveness 200;
owned-resource cleanup passes. No real-provider, customer-data or production
readiness claim follows from this synthetic result.

All failed candidates above are preserved: first oracle/proof assumption errors,
the initial undisclosed transient, ab3048d's replay0/page67 deadline,66283bb's
53100 capacity failure after its0.068ms lookup, and68d77a2's replay0/page15
deadline. The new pass verifies the complete50-row configuration at99f22bc; it
does not retrospectively turn any failed candidate into successful evidence.

No closure/status promotion is made here. At this checkpoint the coordinator is
running the full combined worker suite (519 cases), hosted OIDC and preview checks at 988b6fb under
the common native lock. Those are in progress, not claimed passing. Their final
combined-source results, documentation/manifest reconciliation and task closure
remain outstanding. This is a report-only checkpoint; no source, schema, runtime,
test criteria, infrastructure, provider rights, push/merge or deployment changes.


## Verified combined source and delegated closure

Closure mode: implementer_verified under [STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md).
Verified implementation/harness revision: `4ee0c060127f8053dfa18cdc135666b23ab7b955` on
`codex/p1-21-24-integration`, basefc54fd8. Product API/web/locks/migrations are
byte-identical to testedce60c0d; only harness/preview fixture/documentation changed
after that checkpoint. No unresolved departure from the approved bounded plan or
new approval remains. Earlier pending/failing checkpoints above are history.

Actual final evidence:

- Full Linux units784pass/50.61s atce60c0d, zero skips; Ruff and mypy137modules pass.
- `scripts/verify-workers.py`:524 actual restricted PG/RabbitMQ/worker cases pass
  in1002.27s at4ee0c06; zero skips, strict named evidence and installed-source
  fingerprint verified. This executes every integration case except the separate
  exact golden and supplies the full combined regression. Earlier current600s and
  worker900s aggregate failures remain failed attempts, not re-labelled passes.
- Focused45PG/65.60s includes18usage,17lifecycle,4worker authority and6HTTP resource/
  cleanup cases, zero skips. The reproduced metadata503 becomes expected404 with
  SQL/lock/pool limits unchanged.
- Exact10000/two200-page golden passes462.98s at99f22bc; all identities, money,
  versions, events and replay hash verified. Its writer/test/oracle/migrations
  remain unchanged in the final source.
- Real Keycloak forced reauthentication/signed auth_time/one-use job/mobile and
  all prior Owner/recipient/A-B/CSRF/registration/logout/TTL flows pass atce60c0d.
  Strict preview12/12 passes1.1min at664d2c3;118web unit tests and production build
  remain applicable to identical production frontend/client inputs.
- Clean migration1/2.22s without optional worker role; genuine privacy dump/restore
  prepare1/5.42s plus suppress/restore/replay/verify pass. Legacy0006 recovery
  checkpoint1/1.33s and protected0031 upgrade/idempotence, owner/ACL/data/RLS pass.
  Owned database-loss503readiness/200liveness and all resource cleanups pass.
- Full task secret deltafc54fd8..4ee0c06 has zero findings with unchanged detector;
  adjacent generic-key and synthetic-canary negatives still reject. Repository
  syntax/link/hygiene739files passes. Final closure metadata is checked separately.

Native logs: `/srv/fincopilot/deployment-records/p12124-long-workers.log`,
`p12124-session-guard.log`, `p124-final-golden.log`, `p12124-guarded-identity.log`,
`p12124-final-preview.log`, `p12124-v2-recovery.log`, `p12124-source-quality.log`.
Operational focused helpers are recorded above; full standard harnesses remain
reproducible from the repository. No Actions/main push/application deployment or
new provider/worker activation was performed. Phase1 remains open with23 closed
steps/26 visible and an unapproved numerical mandatory denominator. P1-26 still
requires independent phase acceptance; P1-25 is eligible on a fresh request.


## Final metadata verification and roadmap publication receipt

Completion source0e854a5f1645d36e54122ccafadfce09a87d33d6 passes native
`p12124-completion-check.py`:39 progress/publisher tests and12subtests/5.03s;
repository unittest125cases/2.588s, OK with one Windows-current-user-DPAPI case
omitted on Linux; OpenAPI equivalence and739-file syntax/link/hygiene pass. Full
fc54fd8..0e854a5 secret delta has zero findings, unchanged adjacent canary/generic
key negatives pass. Product inputs equal tested4ee0c06. Manifest23completed/26,
unknown denominator/percentage, P1-25ready/unstarted, P1-23pending and independent
P1-26 are consistent. All31 immutable migration hashes verified.

Standing roadmap-only authority was applied through the existing operation/sync
locks, archive/rollback and actual deployed-reader validation. Initial invocation
passed a short hash and failed the exact40-character revision assertion before
any lock/write; the corrected full reference succeeded without changing a guard.
At2026-12-08T18:37:34.225374Z, source0e854a5 replaced ancestor5d6ed79: live reader
confirms Phase1/P1-24,23closed/26visible, mandatory/percentage unknown, stale=false;
canonical HTTPS/roadmap200. Six healthy service IDs/images/start times and release/
deployment markers are exactly unchanged. Application remains P1-19 release
review-20261207-p119-91255b1/schema0028, with no application/provider/worker rollout.
Protected prior metadata and receipt:
`/srv/fincopilot/deployment-records/p12124-metadata-0e854a5f-publication`.
Actual log: `p12124-metadata-fullref.log`; completion log:
`p12124-completion-check.log`. This receipt resolves earlier final-metadata-pending
notes. The receipt-only documentation commit does not change the published source
or implemented/tested product. No GitHub push, main merge, Actions or fourth task.


## Maintainer acceptance and publication authorization — 2026-12-08

Maintainer accepted the delivered batch at revision9812b5426a3750977b536f11c3b7efbb08b258e4 and explicitly authorized push, main integration and deployment to fincopilot.rootnode.cv preserving review/synthetic. Historical implementation/test evidence and limitations above remain unchanged. Publication is separate from task acceptance; its actual outcome belongs in the new publication receipt. P1-23 and P1-25 are separately authorized next work, not included in this accepted runtime release.
