# P2-21 — Event consumers, invalidation and rebuild

Maintainer acceptance — 2026-12-11: explicitly accepted P2-21 and assigned P2-22.
Accepted delivery143c7c805185eaa1e0635d20f30cb30a043338a1; fully tested
implementation43f21993bca6bac126de1417b59346f1a509c86a and its receipts below
remain unchanged. Load remains deferred. No phase acceptance or deployment.

## Status, scope and ownership

Status: completed. Closure mode: implementer_verified under
[STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md). Explicit maintainer
assignment after P2-19 acceptance; the actual ADR-028 decision is accepted.
Implemented and fully tested source: `43f21993bca6bac126de1417b59346f1a509c86a`
(R17, schema49). Current Linux evidence:1741 Python units and464 real PostgreSQL/
RabbitMQ scenarios, zero skips; static/repository checks, clean/upgrade/recovery/
protected restore and actual OIDC/browser checks all pass. The evaluated-plan
supplement also passes both actual cases. See the source-bound
[final evidence](P2-21_SERVICE_EVIDENCE.json). Final documentation, manifest,
public-source metadata and immutable-migration seals are a later metadata-only
commit; they do not substitute another implementation for the tested source.
R15 and metadata-only receipts remain explicitly historical baselines. Earlier
failures and measured repairs remain below; none is relabeled as a passing run.
No unresolved task decision remains. No phase acceptance or deployment is claimed.
Branch:codex/p2-21-event-rebuild; worktree:
C:/Users/admin/.codex/worktrees/p221-events/FinCopilot. Base22a4a51a36e7eb0e54b033233166198ce0165bc3; clean initial status. Parent P2-19 source/history,
main and original dirty checkout are preserved. No push/merge/deployment/phase
acceptance or infrastructure change. Load/1M remains maintainer-deferred.

Root coordinates contracts, migrations, shared source/schema/harness files,
reports/manifest and source-bound validation. Contracts, tests and authority
agents first performed disjoint read-only audits. Implementation ownership is
assigned explicitly before shared changes; heavy native checks stay serialized.

## Audit, reconciliation and baseline

Read effective agent/advisory/step/execution/documentation/planning policies,
mission, roadmap, current phase/reconciliation/task/matrix/story scope, dependency
reports and actual event/analytics/recurrence/insight/privacy code. Foundation
CR-0001 remains closed; tenant/source/consent independence remains mandatory.

Reuse: existing transactional reference-only outbox, fenced claims/leases and
receipt worker; current canonical Python calculators, protected recurring/insight
stores, query-first Owner/recipient cache validation, actual staff authority,
privacy suppression and recovery. No active financial cache currently exists.

Gaps: receipt completion does not calculate metrics; missing dirty generations,
derived-input event hooks, bounded maintenance/reconciliation and actual background
recurrence/insight integration. Revocation/deletion events can be suppressed by the
old proof contract, so immediate invalidation must be atomic in their mutations.
Date corrections require both old/new periods; conservative workspace-wide
invalidation avoids putting financial dates in broker payloads. Output refreshes
must not endlessly dirty their own input generation.

P2-49's full brand/policy/preset publication is absent, not an automatic sequencing
block. Actual tenant/settings/member/presentation-rollout versions can be wired
now; future publication emitter integration remains explicit, never fake L1 proof.
At dispatch, independently authorized service-context delegation needed the
bounded decision in [ADR-028](../../../decisions/ADR-028-sandbox-analytics-job-authority.md),
then proposed and subsequently accepted below. Metadata/human-context work was
already authorized at that historical checkpoint.

Actual Windows baseline, current API/domain PYTHONPATH and existing Python3.12:
`python -m pytest -q tests/backend/unit/test_domain_events.py tests/backend/unit/test_worker.py tests/backend/unit/test_analytics_scope_contracts.py tests/backend/unit/test_recurring_series_invariants.py tests/backend/unit/test_insight_rules.py`:
exit0,94 passed in6.72s. This is not database/broker, future implementation or load
evidence. Existing worker-task390 profile omits `test_domain_events.py`; final
inventory must explicitly include event/transport and new rebuild cases.

## Implementation plan

1. Record actual P2-19 maintainer acceptance without rewriting its verified source.
2. Add atomic metadata generations/dirty scopes for current source, decisions,
   coverage/planning, grant/staff and configuration/lifecycle changes. Preserve
   global user presentation choice. Use additive migrations after p219_0044;
   all46 existing sealed bodies remain immutable. Root serializes numbering.
3. Integrate durable current-state notices, bounded reconciliation and actual
   protected recurrence/insight refresh, using existing exact engines. Add no
   raw/financial broker payload, generic callback or Owner impersonation.
4. Implement the separate limited service authority only after ADR-028's real
   decision; retain original receipt-role financial denial. No staff/recipient
   background expansion or provider/paid/runtime activation.
5. Test observable dirty/rebuild/publication effects plus independent current
   exact money/full-recompute agreement, duplicate/order/restart, old/new dates,
   source correction/removal, protected choices, ready coverage and revocation
   races. Include clean/upgrade/protected restore with quarantine before serving.
6. Run relevant full scoped regressions and source/secret/contract checks, update
   documentation/manifest/progress and close only with actual current evidence.

## Contracts, privacy and rollback assessment

No financial formula, source fact, automatic confirmation, external provider or
numeric freshness default changes. New metadata/authority must join existing
export/erase/reset/restore lifecycle. Restore quarantine runs even if external
journal head matches. Full rollback/forward-fix depends on final additive objects;
never reset a non-demo database or rewrite applied history. At dispatch no new
schema had been implemented or verified; the additive45/46 evidence below records
subsequent actual work and the remaining clean/recovery checks.

## Initial documentation impact assessment (historical)

| Trigger | Action / paths | State |
|---|---|---|
| Explicit preceding acceptance | P2-19 report/public source metadata | Recorded actual maintainer acceptance at base22a4a51 |
| Durable event/rebuild contract | DOMAIN_EVENTS, ANALYTICS_SCOPE_AND_EVIDENCE, ANALYTICS_INVALIDATION_AND_REBUILD | Implemented current slice; autonomous-job decision visible |
| Service authority | ADR-028, access/consent/threat/privacy and worker docs | Proposed decision; no service-role implementation; current metadata boundaries documented |
| Metadata stores/recovery | Classification/retention/privacy/worker/threat docs and45/46 evidence | Documented; final full migration/restore evidence pending |
| Closure and developer commands | This report/evidence, manifest, README/ROADMAP/phase README/progress | Pending current verification |

## Historical rolling-wave planning at dispatch

Dispatch baseline had22closed/27pending/3partial out of52 listed steps; the
current P2-21 claim yields22completed/26pending/4in_progress.
Projected after this one completed step:23closed/26pending/3partial; not current
completion. Mandatory denominator/percentage remains unapproved/null. No mandatory
50/75% milestone is inferred from listed counts. Broad Phase3 authoring and load/1M
remain deferred; existing PLAN-04-001 records the missing downstream specification
proposal. No next-phase execution or new task graph is authorized. Assess new
generation/service interfaces for later P2-22/24/49/51 without implementing them.

## Dispatch evidence checkpoint (historical)

F2-018/019/021/035/044/045/046/053, HIST-02, RECIP-02, OCC-01 and scoped TA-18 L1;
USR-07/09/12 and OPD-25 lifecycle criteria. No requirement is marked passed by an
agent summary or by comparing two no-op fresh reads. At dispatch: audit/baseline
and concrete bounded delegation proposal; implementation/native proof pending.

## Initial independent implementation checkpoint (historical)

Migration45 and current-Owner wrappers/coordinator are implemented, pending native
verification. Private FORCE-RLS workspace/configuration generations invalidate
actual input mutations atomically; old/new scope union, binding-only readiness,
run/connection scope resolution and explicit manual command receipts participate.
Automatic recurring/insight outputs do not dirty their own input generation.
The original fixed event consumer remains unchanged; a closed wrapper records
opaque current notices after its delivery checks. The transport role gets no
financial table access. All46 previously sealed migration bodies are unchanged.

Owner rebuilds use the existing insight/recurring producers under one savepoint.
Exact query/policy/clock-bound checkpoints are current-authorized, generation-CAS
fenced and metadata-only; duplicates do not deliver a captured financial response.
The final fresh completion locks selected metadata epochs, rechecks the digest
and publishes only after current derived effects. Root reviewed the coordinator;
its author does not supply independent-review evidence for their own code.

Restore rotates the private epoch and clears completions/notices even with an
unchanged external suppression head. A restored timestamp cutoff refuses old
event notice repinning. Existing suppression replay and staff quarantine remain.
Bounded erase removes scoped completions/notices even for a workspace with no
transactions; export includes only the requester's completion ID/time and selected
workspace, not private hashes, other workspaces or worker metadata. Real lifecycle
evidence is still pending; source inspection alone does not mark these checks passed.

Three agents coordinated disjoint authority, coordinator and test files. The
contracts agent independently reviewed migration45/invalidation/restore code and
reported no blocking defect after scope/CAS fixes; their coordinator read-through
is explicitly self-review. Root additionally found the empty-workspace privacy
erasure gap and required the bounded wrapper before native verification.

Actual local current checks (Windows Python3.12, explicit current API/domain path):

- `python -m pytest -q tests/backend/unit/test_analytics_rebuild.py`: exit0,
  35passed/2.68s.
- `python -m pytest --collect-only -q tests/backend/integration/test_analytics_rebuild.py`:
  exit0,17collected/1.53s at that checkpoint; this is collection, not PG execution.
- `python -m pytest -q tests/repository/test_ci_pytest_evidence.py tests/repository/test_pytest_evidence_export.py`:
  exit0,31passed/105subtests/2.68s before the new rebuild diagnostic profile.
- Authority-owned Python files: source-resolved MyPy and Ruff/check/format passed;
  root-owned harness Ruff passed; one formatting finding was corrected. These
  checks are not the final integrated Python/native evidence.

The strict scoped harness now retains the formerly omitted12 DB/7 broker domain
event cases. New rebuild cases and their exact inventory are being added; a
`backend-rebuilds` diagnostic receipt cannot replace the complete task profile.

ADR-028 remains proposed and the actual asynchronous maintainer question remains
pending. Read-only bridge audit identified why this is a real new authority:
canonical definer collectors need job-bound argument guards in addition to RLS;
raw subject resolution must never trust Owner/tenant hint fields; automatic
history needs separate executor provenance. None of that service role/context
is implemented or implicitly approved. No autonomous background discovery or full
P2-21 completion is claimed by this independent metadata/Owner checkpoint.

Integrated local pre-native checkpoint: exact rebuild collection is19, backend
scoped inventory309 and worker scoped inventory428; the19 actual collected names
equal the closed evidence inventory. All46 sealed predecessor bodies retain
their normalized SHA256. Current harness/export negative checks pass33tests and
109subtests/3.90s; new lifecycle diagnostics cannot substitute for full task proof.
Current coordinator/invalidation MyPy passes2source files; relevant changed files
pass Ruff and formatting. Repository syntax/hygiene scan exits0 with no errors.

`python -m pytest -q tests/backend/unit` on Windows exits1:1669passed,
11skipped,2failed/173.28s. The two actual failures require Linux `os.O_NOFOLLOW`
and `fcntl` (`test_portal_content`/`test_progress_snapshot`), outside this step's
implementation. No assertion/platform guard was weakened; run the complete
current suite on the established Linux test host. These results are not a green
full unit receipt and the platform skips are not passing evidence.

Native diagnostic r1 at13b95c1 exited1/268.79s before implementation checks:
root's new `rebuilds` profile was passed literally as the test-schema selector,
whose actual fixture accepts only current/clean/recovery. Fixed the harness to
map this diagnostic to current while retaining distinct exact backend-rebuilds
evidence. Both optional restricted-role startup branches include it. The contracts
agent independently reviewed the remaining plumbing without finding another
defect. Original failed source/log/status remain private; no passing receipt was
exported. SQL deadlines, assertions and evidence inventories were not weakened.

## First native evidence — independent authorized slice (historical)

Frozen Linux source:b78bfd8d1fffe20db1818c188473b04f92555edf.
Source digest:10d6268f8f373e0ad758eaffddd20d9d8efffd8230a4de0cd5813498ba979b46.
Existing dev host only; fresh nonce-owned synthetic PostgreSQL/Redis resources,
restricted app/worker logins, pinned Docker/Python3.12 source and locks. No live
environment file, hosted bank data, deployment or infrastructure resize. Tests
stay serialized by the established backend verification lock.

| Actual command | Exit / observed result |
|---|---|
| `python scripts/verify-backend.py --isolated-only --rebuild-checks --evidence-dir <private-dir>` | 0; exact19cases,0skips,142.54s pytest /192.87s harness; fresh strict source-bound receipt verified |
| `python scripts/ci-check.py python` | 0/144.89s;1682units passed/107.23s,0skips; MyPy197files; Ruff;300formatted files checked with93 unchanged debt files;46 sealed bodies unchanged; repository172/proxmox22/infrastructure26 unittest cases passed |

The Linux run resolves the actual Windows-only O_NOFOLLOW/fcntl failures without
changing assertions or treating skips as success. Private r2 status and strict
`backend-rebuilds` XML/receipt retain the actual source binding and counters;
private raw diagnostics are not copied into the repository. Strict receipt XML
SHA256:b613baa5f8b7a32ffbf39c0998816bcd942dc8a7ed83e0cee2795317f730d5bd.
Inventory SHA256:73fc0c8f73e5072c2c5167ba4173c84817f410159ee0e3705c24f45db2f3a00d.

The19 actual scenarios verify persisted ready recurring-price insights against
independent6000/7500/1500USD minor-unit expectations and canonical recomputation;
correction/removal and both affected date windows; protected category/series
override/dismissal; actual late-write rollback and observed database revocation
blocking; partial/stale history and clock-policy conflict; one pending-to-posted
settlement; recipient15000-minor deduplication/eight-field minimization/revoke;
staff source-right withdrawal; restricted-role duplicate notices; equal-head
restore/cutoff; actual empty-workspace erase and minimized encrypted export.

Full scoped worker/regression, clean/upgrade/protected restore and actual OIDC
are now running on this same frozen source; they are not yet marked passed.
ADR-028 remains pending, so even passing these independent checks does not prove
an autonomous financial worker or establish complete P2-21/phase acceptance.

R3 test-only extension: review found that the19-case proof did not directly toggle
current tenant settings/operator availability and assert the new hook linkage.
The existing metadata case now exercises actual guarded tenant_settings
INSERT/UPDATE and the existing presentation availability writer, rejects prior
completed requests and preserves separate principal CLASSIC/MODERN choices and
their revisions/timestamps across disable/reenable. It restores the test's
global rollout state in finally. The closed19identities are unchanged. No runtime,
migration, financial engine, schema or test-harness code changed from b78bfd8;
new assertions require a fresh r3 diagnostic rather than being attributed to r2.
This verifies current controls only, not future P2-49 publication producers.

## Historical metadata-only requirement traceability and completion limits

New test names below refer to `tests/backend/integration/test_analytics_rebuild.py`.
R2 proves the original19cases; R3 adds configuration assertions to the existing
metadata case without changing identities or runtime. Do not promote pending R3
or the running full regression to passing evidence. The current traceability is
component evidence, not closure of the autonomous-job requirement.

| Requirement | Observable new evidence / composition | Limit |
|---|---|---|
| F2-018 | `test_actual_source_change_denies_old_rebuild_and_resolves_stale_insight` removed variant: removed source absent, exact -12000 current sum, old request denied, bank digest unchanged by rebuild | Actual Owner-triggered reconciliation |
| F2-019 | Corrected-source/date movement cases plus existing relationship invalidation/reconciliation cases in the scoped regression | New19 alone do not independently exercise a confirmed relationship mutation |
| F2-021 | `test_rebuild_preserves_manual_category_series_override_and_dismissal` | Actual category/override/dismissal protection; no new provider experiment |
| F2-035 / OCC-01 | `test_planning_settlement_generation_rebuild_preserves_one_canonical_occurrence`; existing planning amount-correction/manual-unmatch/concurrent-settlement cases compose the wider matrix | No double future deduction; old full race evidence is not attributed to the new single case |
| F2-044 | Corrected/removed-source, two-period movement and `test_late_checkpoint_failure_rolls_back_all_actual_derived_writes` | Real persisted insight changes/rollback, not two no-op fresh reads |
| F2-045 | Ready insight/canonical recomputation, metadata-only duplicate and restricted notice duplicate; full regression adds existing actual reordered broker receipt cases | Receipt/Owner components; autonomous financial job not implemented |
| F2-046 | Actual revocation denial, observed DB blocking, late CAS rollback and staff source-right withdrawal | Human-context race; not a delegated service-context proof |
| F2-053 | Duplicate/rollback/notice cases plus existing dispatcher crash and actual persistent queue/lost-ACK worker cases in full regression | Receipt-substrate restart only; full autonomous rebuild-job requirement remains open pending ADR-028 |
| HIST-02 | Partial backfill/clock-policy/stale-source cases with finite trusted Mock coverage; existing history/source-age/interval-gap cases compose comparisons | No hosted-provider completeness or numeric product SLA |
| RECIP-02 | Actual15000-minor once-counted contribution/eight-field projection/revoked cached summary; existing unproven-overlap and recipient source guards | No recipient service job or wider fields |
| TA-18 L1 | Equal-head epoch rotation, old event cutoff, current revoke/private-scope cases; R3 adds actual settings/operator-rollout hook assertions | Future P2-49 publication/preset/enrollment producers absent, not passed |

All mapped story ACs retain full-story delivery with their owning UI/statistics
tasks. No story state is changed to delivered by this backend lifecycle slice.

| Criterion ID | P2-21 component and remaining boundary |
|---|---|
| USR-07-AC1 | Partial/stale history invalidates ready evidence; actual quality UI/browser/provider freshness is not established by the new19 |
| USR-07-AC2 | Incomplete backfill withholds the prior ready insight while preserving bank facts; no invented complete history |
| USR-07-AC3 | Duplicate canonical rebuild/notice does not duplicate or rewrite source facts; no new hosted outage or browser proof |
| USR-09-AC1 | Current Owner/tenant/private-scope guards; foreign actor cannot inspect the generation/receipt |
| USR-09-AC2 | Existing scoped/Unified/liquidity composition preserves ownership; new recipient lifecycle stays within its eight-field grant |
| USR-09-AC3 | Old requests/cached recipient results fail after revocation; client switching/clearing remains UI composition |
| USR-12-AC1 | Current actual protected category/series override/dismissal case; historical taxonomy cases are reuse references, not current428 evidence |
| USR-12-AC2 | Current rights/private-scope/CAS rollback preserve prior valid state; no new review-error UI |
| USR-12-AC3 | Current corrections/removals and both date windows converge through the canonical producer with source digest preserved |
| OPD-25-AC1 | Private metadata/duplicate/export do not deliver cached finance; no new operator statistics projection/UI |
| OPD-25-AC2 | Request/query/policy/generation fencing only; cohort, differencing and neighboring-filter protection are not implemented here |
| OPD-25-AC3 | FORCE RLS/transport denial/minimization are lifecycle components; no operator aggregate or protected statistics collector delivered |
| OPD-25-AC4 | Current consent/revoke/restore/erase/export lifecycle component; no production retention or statistical anonymity claim |

## Full regression r2 failure and focused repair

`python scripts/verify-workers.py --task-checks --evidence-dir <private-dir>` at
b78bfd8 exits1:426passed,2failed/1230.63s pytest,1294.51s harness. No successful
worker receipt is exported. Migration/restore and actual OIDC stages were not
started because the sequential verification stopped at this failure.

1. `test_contribution_batches::test_actual_full_window_batch_equivalence_preserves_cross_batch_graph_and_exact_revision`
   fails in the unchanged legacy100 reference read, before the bounded25 current
   producer, with mapped FinancialConflict. Its actual SQLSTATE is not known from
   that sanitized result; timeout/resource contention is not asserted as fact.
   A bounded test-only context-chain diagnostic now reports only SQLSTATE/fixed
   function names/selection count, preserving the one100-record legacy call,
   current25 batches, exact JSON/digest assertions and all existing SQL limits.
2. `test_reconciliation::test_scoped_reference_constraints_and_concurrent_parent_deletion`
   awaited a signal placed after the first source DELETE. The new atomic
   workspace epoch correctly fences that DELETE before this old staging point.
   The test now signals before mutation, captures both backend PIDs and requires
   real `pg_blocking_pids` evidence within the existing0.7s observation bound.
   Exact final SQLSTATE23503 and the preserved source row assertion remain.
   This adapts synchronization and strengthens observed blocking; no production
   constraint, migration or timeout changes.

The diagnostic profile is now closed26cases:19rebuild +6contribution parity +the
one scoped-FK concurrency case. Its strict inventory/export tests pass33tests/
109subtests; actual26-case collection passes. It remains a diagnostic subset,
never substituted for the complete428-case worker regression. R3 was prepared
but not executed; the next frozen carrier includes these focused repairs and
the current configuration assertions. All application/migration code remains
byte-identical to b78bfd8; no ADR-028 authority is implemented.

R4 at82780c0 exits1/214.25s: actual25passed,1skipped/172.77s. The exact26-case
guard rejected the profile and exported no passing receipt; Python/full worker
were not launched. All19 current rebuild/configuration cases and6parity cases
ran successfully, including the unchanged100-source legacy comparison. This
does not identify the original full-run FinancialConflict's SQLSTATE or prove
that full regression is green.

The skipped FK case inherited `test_workers.service` solely for a sync config;
that fixture starts a real broker and deliberately skips outside its harness.
The FK case now has a dedicated guarded DB-only reference_source: actual
restricted worker login/nonce principal, existing source lifecycle/sync generator,
current tenant/Owner/instance checks and child-first cleanup. It creates no queue,
process, new role or simulated successful bank call. Original broker fixtures and
their skip rules remain unchanged. Fixture closure confirms no service/broker
dependency for this DB constraint case. Next native run must pass all26 without
an omission; no skip is waived. Runtime and migration remain unchanged.

Read-only follow-up also confirms legacy100 remains reachable through income
proofs and recurring snapshots; it is not declared deprecated/test-only. No
speculative calculator/refactor, function replacement, retry or timeout increase
is made without the actual failure diagnosis. Full scoped regression remains
required after the focused source/fixture repair.

## Confirmed legacy read deadline and compatible guard consolidation

R5 at76b448a exits1/189.38s:19passed,1failed/148.57s, then maxfail stops the
remaining diagnostic cases. Safe diagnostics now establish SQLSTATE57014 for
the100-source reference, with verify_tenant/economic_snapshot/contribution_source/
contribution_inputs in the fixed function chain. The newly isolated FK case was
not reached in this attempt; its successful execution is not claimed.

Source audit finds at least six repeated tenant/root checks per single-workspace
source before repeated related endpoints. Existing tenant indexes already match
the exact predicates. Migration45 adds no read trigger or per-source work to the
legacy query. Timeout placement in verify_tenant is a cumulative statement limit,
not proof that a missing tenant index or that one function alone caused it.

Smallest compatible repair: additive46 replaces only analytics_owner_authority.
It retains the initial reconciliation mutex/current tenant verification, exact
input validation, sorted workspace iteration, explicit workspace Owner and Owner
membership row locks, consent lock, all proof fields and SHA calculation. The
two nested helpers repeat those same checks/locks; their duplicate execution is
removed, and the explicit consent predicate includes their exact existing
phase0-synthetic-v1 policy requirement. No principal, role/grant, bank field,
formula, cache/GUC, consent purpose, duration or SQL deadline changes. No broader
collector/attribution optimization is included. Missing predecessor function
fails migration before CREATE OR REPLACE could create a default-PUBLIC function.

The contracts agent independently compared SQL literals: the only predicate
delta is the existing policy condition, alongside removal of redundant calls;
all root locks and proof bytes remain. New actual PG parity tests compare the
sealed0033 and current46 bodies under the real Owner context: valid single/multi/
reordered/duplicate/100-entry scopes, exact digest, OID/ACL/security/search_path,
cross-tenant/other Owner/no consent/unsupported policy, revoke and regrant.
Privileged temporary function swaps are guarded to the owned nonce database and
always restore current46; they grant no additional role. Actual test results
are pending, not inferred from source review or collection.

The sealed0033 DDL roundtrip now reapplies the actual46 forward definition before
asserting every original all-function/ACL/data fingerprint exactly. Legacy37/36
roundtrips preserve that unrelated current guard unchanged; head allowlists are
explicitly46. All46 previously sealed migration bodies remain immutable.
Current closed diagnostics28 =2authority +19rebuild +6parity +1FK; backend task311
and worker task430 keep every prior required identity and add the two new cases.
Collection28 passes and the strict evidence/export negative tests pass33tests/
109subtests. Native functional/migration/identity proof must be refreshed at46.
ADR-028 remains pending and no autonomous financial service authority exists.

R6 at11a5c9cde2e1451535babb38946c225ee57bc262 (digest
c94cf001a9297d9542e3e679bb5a7d1a9b93187890e04dc65e6099b93c3ca3d0):
strict28-case diagnostic passes0skips/167.33s test,443.83s full stage. This includes
old/current exact authority proofs/privileges/denials, current settings and
principal preferences, unchanged legacy100 raw parity, bounded25 producer, real
scoped FK blocking/23503, lifecycle/restore/export and all19rebuild cases. The
strict receipt is source-validated; XML SHA256
7df5008367d5cbaec16a51f42650e341a8c3a23cb6175ca8e2e4f89ef5036029,
inventory SHA256 ec4c99576b28571d7554c698deb8028c88120e8f02278a0065c508429d02456c.
Current Python stage passes0/155.22s:1682units/113.65s with0skips; MyPy198source
files, Ruff,302format-checked files/93unchanged debt,46sealed bodies unchanged,
repository172/proxmox22/infrastructure26 unittest cases. Full430-worker returns
429passed/1failed in1226.95s test/1286.76s stage: the unchanged legacy100 comparison
still raises SQLSTATE57014 in contribution_inputs. The observed FK case and all
other429 cases pass, but no successful full receipt is exported. Sequential
clean/upgrade/protected restore/actual OIDC stages were not started. Neither a
full-regression pass nor a full P2-21 completion is inferred from focused results.


## Private source hydration repair after full R6 regression

Migration47 replaces only private contribution_source with its original
attribution_snapshot result, avoiding economic_snapshot fields discarded by that
caller. Existing reconciliation mutex/current tenant and complete Owner/consent
roots remain; an authorized selected source header is locked FOR UPDATE before
unchanged attribution_snapshot hydration. Returned id/workspace/account/currency
are checked against that locked header, and historical aliases still fail40001.
No general immutable-header assumption is made. The existing attribution chain
and current source authority remain; no new route/profile lock is claimed.

The public legacy100 and bounded25 parent bodies, formulas, direct-call denial,
OID/ACL/search_path and all SQL/lock deadlines remain unchanged. Upgrade and exact
legacy-body downgrade require the existing private function before replacement;
no new objects, roles, grants, cache, GUC, source facts or retry are introduced.
The contracts agent independently reviewed SQL and actual lock/attribution chain.

Two real app-context parity tests compare original37 and current47 raw frames and
current exact window revisions for confirmed refund, pending/removed and corrected
source facts, preserving bank digests. Negative cases cover actual historical
alias, other Owner/tenant, unselected scope/account/currency and current consent;
private direct invocation remains denied. Guarded temporary function swaps always
restore47 and assert private metadata plus unchanged public100/25 definitions.
Existing sealed37/36 roundtrip tests reapply47 before their original full schema/
ACL/data comparison; every original assertion remains. Current explicit head47
allowlists retain only actual supported prior revisions.

Closed diagnostic inventory is30, backend task313 and full worker432; every
previous identity is retained. Local evidence/export tests pass33tests with
109subtests. Native47 checks, full workers, clean/recovery and actual identity
remain pending. ADR-028 is still proposed; no background financial service
principal or autonomous producer is implemented or claimed.


R7 atc7adfb842b29bfbb07c45863565b23076b8b9de3 (source digest
125d5887bc8bbe0c26445271eef259a33505a0d690bf411b98063414486fe056)
returns exit1/194.71s:2passed,1failed/13.76s, maxfail stops remaining27.
Both46 authority tests pass; the new private-source positive comparison calls the
current producer with a pending source while its selection excludes pending by
default. The real application correctly denies this scope. This is a new fixture
selection mismatch, not a successful source-parity or performance result. The
positive test must explicitly select pending while retaining original raw,
revision, bank digest and privilege assertions. No runtime authorization is
weakened, no old test is removed, and no successful receipt is exported. Python
and full worker/migration/identity stages did not run at R7.

Read-only final audits confirm all prior accepted inventory identities retained
(backend278→313, workers390→432), exact current collection30/313/432 and no missing
fixture definitions. Membership revocation invalidates the recipient business
scope and actual projection readers immediately recheck membership; Owner-only
account-activity checkpoints do not grant that recipient access. No extra source
financial epoch or new migration is necessary for that independent audience.
The empty-workspace erasure test positively proves an existing completion is
removed and a sibling is retained. It does not alone prove deletion of a
pre-existing notice, because no notice is created in that empty workspace.


## R8 current source-bound results and remaining supported-path defect

Frozen source:3dff2045f3a9c5f73e606da7ed4217b31876c073; source tree digest:
902e4ed1da84cfd3499b99e68ec6a9ee37c8f6eb645fb8b74810ebfb6f2632c7.
Existing isolated Linux dev test environment, current API/domain source path;
review deployment is untouched. No load/1M, GitHub Actions, push, merge or deploy.

- `python scripts/verify-backend.py --isolated-only --rebuild-checks --evidence-dir <private-dir>`:
  exit0,30passed/180.35s,0skips,248.24s complete stage; strict source-bound receipt
  verified. This includes unchanged legacy100 equivalence in this diagnostic
  context, old/current guard/source parity, protected manual decisions, current
  configuration, lifecycle and actual concurrent FK blocking.
- `python scripts/ci-check.py python`: exit0/174.27s. Actual1682units/113.11s,
  0skips; MyPy199source files, Ruff,304format-checked files with93unchanged
  approved legacy-debt files and applied migration immutability; repository172,
  proxmox22 and infrastructure26 unittest cases pass.
- `python scripts/verify-workers.py --task-checks --evidence-dir <private-dir>`:
  exit1/1348.49s complete stage;431passed/1failed in1273.69s. Every previous case
  remains selected; no successful full worker receipt is exported. The sole
  failure is the same unchanged100-source legacy comparison, SQLSTATE57014.
  Current diagnostic subset is not a substitute for this failed full profile.

The sanitized R8 context chain is finance_lock_transaction_pre_reconciliation,
finance_lock_transaction, attribution_lock, economic_snapshot, economic_value,
contribution_inputs, selection count100. This locates cumulative statement-budget
exhaustion in a relationship-value path, not proof that its innermost indexed
lookup is slow. Source47 avoids discarded fields for contribution_source; the
unchanged economic_value still builds current relationship proof snapshots.
The fixture defines six links encountered at both endpoints. Individual costs,
lock waits, planner behavior and accumulated-fixture effects are not yet measured.
Existing exact tenant/id, version, membership/consent and source/target indexes
were inspected; no missing-index cause is established.

Independent reviewers confirm this reference is not obsolete/test-only: current
income proofs and recurring snapshots can reach100 sources. Its exact graph,
raw JSON, digest, Money, negative cases and1500ms/1000ms statement/lock limits
must remain. No retry-until-green, speculative index or next guard replacement
is made. All431 other actual cases pass, including the new source/Owner tests and
observed FK/23503 repair, but full functional/deadline evidence remains incomplete.

## R8 remaining decisions and bounded handoff (historical)

1. At this R8 checkpoint, maintainer answer for proposed ADR-028 was pending. Existing transport
   role cannot read financial data; metadata/Owner implementation does not grant
   or simulate autonomous service authority. Resolve the actual service access
   contract before the affected implementation. AGENTS.md section12 applies.
2. Before a further SQL repair, obtain one bounded timing/wait/plan diagnosis on
   the same100-source/six-link graph, comparing fresh and representative existing
   test state. Observe only fixed function names, counts, elapsed times, SQLSTATE
   and wait types; no query text, financial values or source identifiers in public
   evidence. Measure current public relationship reads and normal25 batches,
   retain the original100 query and original deadlines. A failed test must remain
   failed even when extra diagnostics succeed. Do not start another full20-minute
   run without a measured compatible candidate.
3. Independent clean/upgrade/protected-restore and actual OIDC checks run on the
   same frozen R8 source. Record their separate actual outcomes below. They do
   not close either the failed full regression or the absent autonomous producer.

Status remains in_progress, not implementer_verified/completed/review-ready.
P2-49 future publishers and load/1M remain documented follow-ups, not invented
mandatory sequencing barriers. No next task or phase is dispatched by this run.


## Independent R8 migration/recovery and identity environment evidence

`python scripts/verify-backend.py --isolated-only --migration-checks --evidence-dir <private-dir>`
passes exit0/224.11s at the same frozen3dff204 source. Strict backend-clean,
backend-recovery and backend-privacy-restore receipts each contain one actual
passing case,0skips (pytest3.39s/1.90s/22.91s). The full harness also completes its
owned dump/restore, presentation/privacy suppression replay and cleanup flows;
this successful stage is independent of the failed worker profile.

The first actual identity invocation exits1/0.22s before resources/browser:
existing2GiB minimum free-disk guard refuses startup. Own obsolete source copies
are removed only after exact clean Git/ancestor/retained-bundle checks; original
source commits, all bundles and private failure logs remain reproducible. Two
unused disposable P2-21 test images are removed by exact image ID only after
no-container-reference and installed current47 source hash verification. No
shared deployment image/container/volume or global Docker prune is touched.
Free disk becomes2281111552bytes, above unchanged2147483648byte guard.

The subsequent isolated identity attempt exits1/265.48s with browser failure;
the backend-only checkout has no installed Playwright dependency, confirmed by
ERR_MODULE_NOT_FOUND on a captured import (no raw failure payload printed).
The existing P2-19 dependency installation has identical pnpm-lock.yaml and both
root/web manifests. Its verified web node_modules is linked as a locally ignored
test dependency; no package, browser, product source, lock or assertion changes.
The exact dependency link is the only local ignore addition; source binding
again requires a clean checkout. The browser import now exits0. A separate
identity-after-dependency run records its own result, preserving both earlier
failed invocation logs/statuses. No OIDC pass is inferred from environment repair.

Local current `python scripts/export-openapi.py --check` exits0: exported schema
matches actual backend. Repository syntax/hygiene exits0/no errors (1154text and
6binary/large files at that checkpoint). No HTTP surface/client regeneration is
needed for these internal functions. Documentation now explicitly distinguishes
metadata45 forward repair from46/47 exact function-body rollback.


## Maintainer approval and full bounded service implementation

On2026-12-11 the maintainer answers the exact pending ADR-028 question:
“Да, ограниченный Sandbox-контекст по ADR-028”. ADR status is now accepted within
its existing synthetic-only bounds. Earlier pending statements describe their
historical checkpoints; no production/deployment/provider or phase acceptance
is inferred. Full P2-21 continues with three agents and root coordination.

The pre-service R8 identity-after-dependency run passes exit0/479.24s. Actual
Keycloak OIDC/PKCE, registration/no enrollment, A/B selection/stale-proof/CSRF,
Owner/recipient/admin isolation, personal/household/two-business/Unified scopes,
settings/drafts/scroll, all-phase progress/feedback, Modern persistence/parity/
protected fallback, logout/Redis TTL and fresh privacy reauthentication/export
flows complete. Source binding remains clean and unchanged3dff204. The retained
[metadata baseline evidence](P2-21_METADATA_BASELINE_EVIDENCE.json) separates these
actual successes and all earlier failures; it explicitly records failedfull432.
This is a pre-service baseline, never final service or task completion evidence.

New ownership: authority agent owns additive48 registry/enrollment/job/claim/
verified-service context; contracts agent owns additive49 closed minimal readers,
scoped canonical body adapters and automatic executor provenance plus necessary
shared Python readers; tests agent owns new service unit/integration tests and
one bounded legacy timing diagnostic. Root owns human context's compatible read
alias, separate worker/config/policy runner, isolated harness bootstrap, shared
head/inventory integration, documentation and final source-bound checks. Applied
45/46/47 and predecessor history remain unchanged. No concurrent migration edits.

The genuine service context is not a VerifiedTenantTransaction or human Principal;
human require_scope always denies it. Service has no canonical table SELECT/DML,
only fixed minimum-column read operations and protected automatic writers. Normal
human actor getter remains null; authorizer/actual executor/job are explicit.
Ordinary source changes invalidate attempts; Owner/consent/source-right/principal/
restore changes irreversibly quarantine enrollment. No new service is activated
on the shared review deployment. Load remains deferred.

## Current service implementation checks and independent review

Current local Linux-target MyPy checks all205 API/domain source files with exit0;
Ruff also exits0. This is static evidence, not native service execution.
The new authority/context unit suite passes52 cases. A Windows full unit run
initially had eight failures and21 fixture errors: service-reader integration
exposed outdated fake-context/scalar monkeypatch seams, while two failures use
POSIX-only APIs. Compatible test seam repairs preserve production guards and
negative assertions; the affected contribution/recipient/window/job selection
then passes78 cases. Native Linux full unit verification remains required.

Independent review finds and fixes a service INSERT defect: explicitly allowed
support plans are evidence-only, so a new plan insight must match the actual
evaluated plan before hydration or persistence. Existing-row and finish checks
remain. A separate review finds bounded discovery starvation behind an unknown
policy or failing grant; fair metadata discovery and terminal generation handling
are being implemented and require actual limit-one recovery evidence.

The opt-in legacy timing diagnostic reuses the unchanged100-source/six-link graph.
Its first setup fails before tests because a copied test file is unreadable by the
container's non-root user; the original failure is retained. After correcting only
that test-file mode, a separate run exits0: one case26.78s, full stage77.39s.
The original100-source public SQL calls take704ms and749ms; six individual public
link reads take10–14ms each, and25-source batches133–319ms. SQLSTATE is00000.
This diagnostic does not generate a functional-profile receipt or change the
failed full regression. The stack alone does not prove a particular guard/index
cause. The unchanged full100-source assertion now records failure-only elapsed
time and fixed-table row/dead-row/analyze metadata, without values, SQL parameters
or identifiers, so a repeated failure can distinguish accumulated test state.
No additional SQL timeout, success warming or retry-until-green is introduced.

## Frozen full-service candidate for native verification

Schemas48/49, service readers, canonical runner and durable transport are frozen
after independent cross-review. New planning INSERTs reject support-only plans;
generation-terminal checks cover already-issued sibling claims, including the
Repeatable Read snapshot-before-lock-wait race. An unchanged-value grant row
update provides the atomic MVCC fence without changing authority/input epochs.
Fair cursors and closed terminal failure markers prevent poison-prefix starvation.
Root also continues the remaining discovered page after scoped scheduling errors;
infrastructure/publication errors still reach the caller.

Actual local checks at this candidate: new job unit59passed/3.04s; repository
evidence guards33passed/109subtests; MyPy Linux target205sources exit0; Ruff exit0;
OpenAPI actual-schema check exit0; hygiene1166text/6binary exit0. These are not
native service/SQL results. Collection verifies31 DB service cases and one actual
broker/process case, with no missing fixture closure. Strict current inventories
are345 backend-task,464 worker-task and61 rebuild diagnostics; all prior required
identities and zero-skip enforcement remain. Native execution is the next check.

First full-service native candidate920b02a (R9, digest
7ce26c8ae4dd5b42e68a00f6932d20359c793ac020ad93d5b75a9dbd214eec1a)
fails rebuild diagnostics:24passed/1failed in145.23s; stage297.18s, exit1.
The new enrollment SQL reports AmbiguousColumn: local `accounts`/`workspaces`
arrays collide with implicit table-row names. Explicit table aliases and qualified
columns fix the unreleased48 draft; financial predicates remain. Earlier applied
45/46/47 bodies remain unchanged. The next diagnostic collects all61 cases rather
than stopping at the first failure, and retains closed function/error-class
summaries without SQL parameters. No mandatory assertion or deadline is relaxed.

R10 at5653f37 (digest383630a15689781355f5521af1a49878885901ecc01c92008f81a6dcb4bbb35c)
collects all61 cases:55passed/6failed in311.54s; stage538.55s, exit1.
Enrollment, actual service context, support-plan denial, fair discovery, terminal
generation and the waiting-RR fence now pass. Four new test expectations are
incorrect: the existing public `_deliver` contract deliberately withholds every
captured non-data-quality insight pending a complete canonical reevaluation.
Production delivery remains unchanged. Corrected tests assert that public
withholding, inspect the actual committed record through the existing guarded
Owner SQL read before any human producer, require equal current evidence/exact
6000-to7500/1500 facts, and then retain full human recomputation parity. The
broker test uses the same stronger committed-record proof.

One publication-race helper expires its5s entry wait while computing the full
service result. That one producer gets an explicit12s entry wait; default5s,
actual blocking observation0.7s, SQL1500ms, lock1000ms and Celery15/20s limits
remain. The remaining second refresh after manual category/series/dismissal
changes needs a concrete cause. A failure-only diagnostic records only domain
exception class, SQLSTATE and fixed function names through its hidden context;
no production change is inferred from a truncated traceback. R11 retests all61.

R11 at9d2a63f (digest5775caecfde344a288701d9fe007c286ed15abde3ff5d0510913404b0e7ca856)
returns60passed/1failed in342.31s, stage382.71s, exit1. The four corrected
committed-result proofs and actual publication/revocation race pass. The
protected second refresh also passes without a production change; its earlier
failure is retained and no unproven cause is claimed. Sole current failure:
partial-history background recomputation maps FinancialConflict to a sanitized
TransientFailure. Exact underlying SQLSTATE is not available from that trace.
Before another full pass, R12 records one bounded case with a closed exception
chain/function/SQLSTATE diagnostic, unchanged assertions and no retry. This
diagnostic cannot generate a functional-profile receipt. All original full
failures remain visible. Architecture/event/scope documents now reference the
accepted service decision rather than incorrectly calling it proposed.

R12 one-case diagnosis at0c57ff0 (digest0272725eeca773d65e1a9e30642e2a824830d811f15227b1cfb985f114a97e73)
passes exit0, stage99.82s, with unchanged production code/assertions. The private
patched selector/harness hashes are retained separately; it emits no functional
receipt. An isolated pass does not establish the cause or repair the failed full
profile. The next actual check uses the complete464-case worker profile with
the closed diagnostic retained under representative accumulated test state.

Independent collection audit verifies all464 actual unique identities, zero
missing fixtures and exact manifest equality; the61 diagnostic identities are a
subset. Therefore a successful complete worker profile covers those diagnostics
without another redundant subset pass. Base22a4a51 inventories retain every
case: backend278→345, worker390→464, required480→543, lost0. Broker exception
catalog remains81; the scoped FK case is mandatory DB evidence.

The aggregate worker process budget becomes1800s with a2100s owned-runner
lifetime. This accommodates the measured growth from432cases/1273.69s and
30diagnostic cases/180.35s to61/342.31s plus the real worker-process scenario.
SQL1500ms, lock1000ms, Celery15/20s, retries, assertions and resource quotas are
unchanged. Closed failure summaries retain original reference timing/table
counts and job exception/SQLSTATE/function metadata before cleanup. Independent
clean/recovery and identity checks still run if the worker stage fails; they
cannot turn that failure into complete-task evidence. No load check is added.

## R13 full native outcomes and bounded R14 corrections

Frozen9cf429e has digest2a6ec6c4acf02d53903dbdce3044616cf3ebf6f26c7f293d374974971f30f843.
Python exits0/181.40s with1741passed/0skips and all static/repository checks above.
Workers exit1/1482.03s:460passed/4failed in1414.33s. The unchanged supported
Legacy100 reference passes; no legacy SQL repair is inferred or attempted.
Failures are the positive service job, initial corrected/partial-history jobs,
and actual broker child startup. Earlier targeted protected/manual/revocation
cases now pass. Current full output retains all failures; no successful full
worker receipt exists.

The child `-c` probe imports the trusted test policy from the integration test
module. A separate fresh-process import check proves pytest adds that directory
only to its own sys.path, while the child environment lacks it. R14 explicitly
prepends the resolved test-fixture directory to child PYTHONPATH, preserving
runtime paths. Actual child imports/listener installation then pass. Failure-only
startup diagnostics expose return code/closed exception names, never raw logs.
The private service SQL listener observes every analytics-login engine, including
the child, without changing queries/errors; it emits only SQLSTATE and allowlisted
operation/function/class names. Sentinel-value smoke confirms no SQL/parameters/
exception messages are emitted. Assertions and individual timeouts remain.

Independent migration stage exits1/88.78s: clean1passed/3.61s, recovery1passed/
2.99s; subsequent verify_restore database ACL equality fails before privacy
restore. Concrete bootstrap cause: analytics gets CONNECT on the source but
the recovery restore branch grants only app CONNECT. R14 conditionally mirrors
CONNECT for the already-existing analytics role, preserving exact ACL comparison,
PUBLIC revoke and absence of an unneeded receipt-worker grant. No48/49 source
or verify_restore assertion changes are made for this environment defect.

Identity exits1/0.37s before browser/resources: free disk1975111680bytes is below
the unchanged2147483648byte minimum. Five own obsolete source checkouts (R6,
R9–R12) are removed only after clean Git, exact resolved path, ancestor and retained
bundle-head verification. All bundles and external private evidence remain.
Two unused test images are removed by exact ID/tags after zero-container-reference
checks and installed49 module SHA verification. No shared application image,
container or volume/global prune is touched. Free space becomes2353172480bytes.
Private cleanup records retain targets, source/image hashes and before/after size.

R14 first runs exactly31 DB plus one real broker job case using a private,
source-hashed diagnostic selector and unchanged services/guards. It cannot emit
a464-case functional receipt; full verification follows an actual measured fix.

R14 diagnostic at185c137 returns30passed/2failed in255.75s. The actual broker
process now completes commit-before-ACK loss, duplicate delivery, replacement and
dirty-generation recovery. Both remaining failures have measured SQLSTATE57014
inside recurring_put. Closed function chains show repeated analytics_job_current
through identity/tenant verification, authority/history/economic/recurring
snapshots and recurring_read; no monetary payload/SQL parameters are retained.

R15 changes only the two private48 subject/tenant identity getter bodies. They
require actual service login and RR, then project DB-issued UUIDs from the indexed
real backend/transaction context; absent/null denies42501. They do not authorize
finance and receive no new EXEC privilege. Independent49 audit verifies39
adapters,15 readers and3 wrappers guard before financial queries; preguard
declaration defaults are identity metadata only. Full operation Current checks,
principal/grant/claim/lease/sibling/source generation validation, open rights
locks and final/deferred CAS remain unchanged. This removes redundant full
checks from nested identity resolution, preserving signature/STABLE/OID/ACL and
normal human getters' null result for the service. The actual negative loop also
requires42501 for direct private-getter calls. Ruff/format/MyPy pass; speed and
remaining functional behavior are not yet claimed before the same32 native cases.

R15 atb43805f, digestba612f0d326a48cfa1c1ebe2f97c4e6b02d1d7a8386dfb0da1dc9a5df4552e37,
passes all32 real DB/broker diagnostic cases in215.06s (stage455.97s, exit0).
The earlier R14 run returns30passed/2SQL-timeout failures in255.75s; this is a
functional comparison, not a stable capacity benchmark. Both direct private
getter calls still deny42501; committed canonical effects, manual protections,
revocation races, duplicate/dirty/restart recovery and bank digests pass.
No SQL deadline, worker retry or assertion is relaxed. The full464, native Python,
migration/recovery and actual identity checks now run on the same frozen R15
source. Any successful subset remains diagnostic-only until full evidence exists.

R15 complete worker profile passes464cases/0skips in1423.62s. Native Python
passes1741cases/0skips in113.96s (stage154.08s); all static/repository checks
remain green. Clean/upgrade/recovery/protected restore also pass. The bounded
test-image release verifies installed48/49 hashes, exact test-only tags and zero
container references before removal; disk rises2022993920→2229530624bytes,
above the unchanged identity admission guard. Actual OIDC is running on this same
frozen source. No earlier failed run is relabeled.

The existing other_plan permission case receives an additional positive branch:
confirmed plan-A occurrence2700USD is created before enrollment, all existing B
denial/zero-write assertions remain, then the genuine service executes evaluated
A and proves committed evidence/provenance, no new B and unchanged bank facts.
The none variant remains negative, with an added bank fingerprint. No testcase
identity, production source, migration, configuration, dependency or timing
changes accompany this supplement. Actual native results are pending. This
test-only change will be verified with its two existing parameter identities;
the full R15 implementation remains pinned to b43805f and unchanged.

R15 actual identity subsequently passes exit0/510.12s: all eight printed OIDC/
PKCE/registration/A-B/access/Modern/privacy/logout categories complete on the same
frozen implementation. The [R15 baseline evidence](P2-21_SERVICE_R15_BASELINE_EVIDENCE.json)
retains its successful464/1741/migration/identity receipts and all prior failures.

R16 supplementary allowed-plan case at68a6c3a fails42501 in16.93s, before any
planning result is published. This is an actual missing allowed path: canonical
liquidity selects the plan's one actual workspace kind from an enrolled unified
query. The old exact-view predicate rejects that safe narrowing. The original
fixture currency is fixedUSD; nullable-currency narrowing is also a valid version
of this same canonical path. The none variant is not reached by that first-fail
diagnostic, so no two-case pass is claimed.

R17 changes only48 selection validation. Unified may narrow to one actually
selected workspace's real kind; a specific-kind grant cannot change kind or
widen. Fixed currency remains exact; an unspecified currency can narrow only
when all explicit distinct requested accounts exist in the current tenant,
requested enrolled workspaces and matching currency. No silent mixed-account
omission is allowed. Current rights/grant/claim/lease/generation, account/workspace
subsets, approved periods/bases/pending limits and all closed financial guards
remain. Independent contracts review confirms49 readers match these constraints;
no49/Python/ACL change is needed. This refines a subset of already authorized
facts and does not add a data grant or change a financial formula.

The existing other_plan case retains B42501/zero writes and adds wrong-kind/
wrong-currency42501 checks. A separate explicit nullable-currency grant performs
one actual personal/USD read-only selection and rejects EUR without writes;
the original fixedUSD grant then performs the required full A calculation.
All inputs precede claims; source banks, B and manual/provenance invariants remain.
Test identities/counts and SQL/worker deadlines are unchanged. Ruff/format/MyPy
and fixture collection pass; actual current two-case and full evidence follows.

R17 actual two-case supplement passes2/0skips in18.74s, including real complete
plan A2700USD, protected current evidence, actual job/principal/claim+null actor
history, B absence, unchanged source-bank fingerprint, valid nullable→personal/
USD selection and both wrong-kind/EUR denials. Source/tests/ADR final read-only
review passes. The complete implementation is now changed relative to R15, so
the full native Python,464-case worker, migration/restore and OIDC checks run
again at the same frozen43f2199; no baseline/source evidence is substituted.


## Final current-source closure — 2026-12-11

Actual full native R17 source:43f21993bca6bac126de1417b59346f1a509c86a.
The frozen source binding, strict XML inventory/receipt hashes, sanitized stage
log hashes and original failed carriers are in
[P2-21_SERVICE_EVIDENCE.json](P2-21_SERVICE_EVIDENCE.json). No successful subset,
baseline or agent statement replaces current full-profile evidence.

| Actual command on the existing isolated synthetic Linux test host | Exit / evidence |
|---|---|
| `python scripts/ci-check.py python` | 0;1741units/0skips in115.48s; MyPy205sources, Ruff/format, repository172, bootstrap22 and infrastructure26 checks pass |
| `python scripts/verify-workers.py --task-checks --evidence-dir <private-dir>` | 0;464real DB/broker cases/0skips in1425.86s; strict source-bound inventory and receipt verified; includes all61 rebuild diagnostic identities |
| `python scripts/verify-backend.py --isolated-only --migration-checks --evidence-dir <private-dir>` | 0; clean, recovery and privacy-restore profiles each1pass/0skips (3.86s/2.06s/20.24s); real upgrade/ACL/protected-restore verification passes |
| `python scripts/verify-tenant-identity.py` | 0; actual isolated Keycloak/OIDC/PKCE and registration, explicit A/B, Owner/Unified/current-rights, snapshot/feedback, recipient/privacy, Modern and logout/replay/TTL checks pass |
| Existing two-case evaluated-plan diagnostic, source-pinned R17 | 0;2passed/0skips in18.74s; complete plan-A effect, support-B denial, valid scope narrowing and wrong-kind/currency denial |
| Windows current API/domain environment: `python scripts/export-openapi.py --check` | 0; actual schema unchanged; no generated-client update required |

The first R17 identity attempt exits1/307.66s before any browser assertion:
the disposable Keycloak is running but unhealthy; PG/Redis/web are healthy,
API is still starting, exit0/OOMfalse. No Keycloak/healthcheck source changed
from the accepted base; no resource, deadline or assertion is altered. One
fresh source-identical identity-only retry passes the actual browser suite.
The final evidence records `source_identical_stage_recovery`, the unchanged
source binding, original failed full-attempt status/log hash, retry result/log
hash and closed startup observations. The original full-attempt status remains
incomplete; it is never rewritten to PASS. The exact initial startup cause is
unproven, and no capacity/performance conclusion is inferred from a retry.

All stages use current frozen source, restricted real logins, disposable nonce-
owned databases/queues/realm, exact locks and existing resource limits. Test-only
image release is bounded by exact tags, installed48/49 hashes and absence of
container references. The running review application, its data and environment
are untouched. SQL1500ms/lock1000ms and worker15/20s deadlines remain unchanged.
The longer aggregate464-case process budget does not alter those limits.

A supplementary Windows repository run recorded172tests with2errors and21skips:
its formatting fixture needs this worktree's missing `.venv/Scripts/python.exe`.
It is not passing evidence. The full current Linux stage runs the same172
repository checks successfully with its real workspace environment; no fixture,
assertion or platform guard was weakened to hide the Windows limitation.

### Final task-level requirement evidence

The full464 inventory supplies all existing cases below on R17, in addition to
the new real job effects. Names use `tests/backend/integration/` modules.

| Requirement | Actual composed evidence |
|---|---|
| F2-018/044 | `test_analytics_rebuild` actual corrected/removed source, both date windows and late-checkpoint rollback; `test_analytics_jobs` dirty-source discovery corrected/removed/partial-history variants update/withhold actual saved insights and preserve bank facts |
| F2-019 | Current economic-relationship source-revision and transfer source-correction tests invalidate links/exclusions without rewriting allocation/source history; generation-fenced jobs cannot publish the prior selection |
| F2-021 | Current spending later-enrichment/manual-category test plus service refresh preserving confirmed category, series override and dismissal history |
| F2-035/OCC-01 | Actual rebuild settlement generation; current planning pending-to-posted, amount correction/manual unmatch, one-posting/two-occurrence denial and simultaneous one-CAS-winner cases preserve one canonical occurrence and no double future deduction |
| F2-045 | Service committed SQL proof/executor provenance and independent6000/7500/1500USD minor-unit expectations precede canonical Owner recomputation; dirty discovery, old/duplicate hints and actual domain-event reorder converge |
| F2-046 | Actual queued service read/publication denial after revocation, publication/revocation blocking, late-generation rollback and deferred-commit-without-checkpoint rollback; existing Owner/staff/recipient current-rights cases pass |
| F2-053 | `test_analytics_jobs_workers::test_actual_analytics_worker_process_persistent_restart_duplicate_and_dirty_recovery`: real broker/prefork process, commit-before-ACK loss, duplicate delivery, replacement and dirty-generation recovery; existing event crash/lost-ACK cases compose transport evidence |
| HIST-02 | Actual partial-history/clock-policy/support-history denial plus current acquisition, route-away-and-back, consent, interval-gap, unknown/future/stale metric-readiness cases; no new provider completeness/SLA claim |
| RECIP-02 | Actual15000-minor once-counted/eight-field minimized recipient projection and immediate revoke; current unproven-overlap withholding and changed grant/consent/source/member cached-selection denial; no recipient service job |
| TA-18 L1 current interfaces | Equal-head restore epoch/cutoff, old service claim/re-enrollment denial, source/configuration/rights generations and actual settings/presentation-rollout hooks. Future P2-49 publication/preset producers remain a named integration follow-up, not claimed implemented |

USR-07-AC1/2/3: current readiness timestamps, incomplete-history withholding,
duplicate/restart convergence and unchanged bank facts. USR-09-AC1/2/3: current
tenant/Owner/source consent, exact enrolled accounts/workspaces, ownership/Unified
composition, minimized recipient projection and revoked cached-selection denial.
USR-12-AC1/2/3: protected manual decisions, atomic version/late-checkpoint rollback,
and both-period correction/removal through one canonical calculator. These are
the assigned lifecycle components; no whole-story/UI/provider acceptance is added.

OPD-25-AC1/2/3/4: opaque/minimized metadata, query/policy/generation fences,
FORCE-RLS and separate closed minimum service collectors, explicit enrollment/
consent plus revoke/export/erase/quarantine. Operator statistics UI, cohort/
differencing controls and statistical anonymity remain their owning tasks; they
are not delivered by this backend lifecycle component.

### Documentation, preservation and next-task handoff

Architecture/event/scope/service-job contracts, accepted ADR-028, worker runbook,
threat/data-classification/retention/privacy lifecycle and README were updated
with the implementation. Current closure updates only P2-21 in the manifest,
the report/evidence, roadmap/phase README and public progress source. Five new
verified migration bodies45–49 are sealed; all46 predecessor seals are preserved.
No existing applied migration is rewritten. Forward-fix/protected restore remains
the recovery path; no destructive downgrade or non-demo reset is introduced.

Manifest now23completed/26pending/3in_progress of52 listed steps. Mandatory
denominator/percentage stays unapproved/null; no50/75% gate is invented. Phase3
authoring, load/1M and capacity conclusions retain their maintainer deferrals.
The future P2-49 publication integration, whole-phase presentation/security
assessment and real provider/production readiness remain visible. No monetary
cache or captured financial job result is exposed: reads remain current-query
authorized and stale saved non-quality insight payloads remain withheld.

Follow-on privacy/integration work may reuse the current hooks, but must inspect
actual source/consent and derived/export/restore boundaries. No scheduler, shared
worker activation, other task implementation, push, merge, Actions, deployment,
production service or phase acceptance is authorized by this closure. Normal
step completion applies because approved scope, accepted decision and all current
mandatory task evidence are resolved. Stop after P2-21.

### Final metadata checks

After the full source-bound checks, only documentation/public-source metadata,
the manifest/evidence and new immutable-migration hashes change; actual source,
test, harness, infrastructure, README and lockfile paths remain byte-identical
to tested43f2199. The final metadata validator exits0: all52 unique phase tasks,
existing specification/completed-report paths, actual cross-phase dependency
references and acyclic graph,23/26/3 counts, all46 unchanged predecessor seals
and five new normalized hashes are verified. Public checkpoint is P2-21 with
no invented mandatory percentage.

Windows Python3.12, explicit UTF-8 and current API/domain paths:
`python -X utf8 scripts/check_repository.py --syntax` exits0,1168text files
scanned/errors[]. `git diff --check` exits0. Actual `review-sync.generate` and
`ProgressSnapshot.validate_consistency` exit0 on the closure working tree:
phase2/checkpointP2-21/23closed/mandatorynull. This is an offline schema/source
projection check; it publishes nothing. After committing these metadata,
verify generation again against the explicit committed source.

The supplementary Windows roadmap-publisher unittest command exits0 but executes
only3of17cases and skips14platform-specific cases. It is not represented as
17passed or as Linux evidence. The current full native Python stage already
ran the repository suite in its supported environment. The contracts agent's
final read-only docs/evidence audit confirms source bindings, original failed
identity attempt versus successful retry, scope, counts, seals and follow-ups.
