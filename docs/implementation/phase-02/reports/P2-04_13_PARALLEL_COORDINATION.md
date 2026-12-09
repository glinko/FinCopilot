# P2-04 / P2-13 — bounded parallel coordination

Status: completed; closure_mode: implementer_verified. Base51a9c43066bb9e2f103b21a31129167641fc41a3; integration
branch codex/p2-04-13-analytics-model in the separate p20413-integration worktree.
The maintainer accepted P2-02/03 and explicitly requested parallel development.
This authorizes this bounded pair, not a phase/task chain, app deployment, main
merge, infrastructure/provider activation or load testing. Original dirty checkout
and all earlier worktrees are preserved. No new credentials are needed.

## Pre-implementation reconciliation and ownership

Actual effective AGENTS0.5, advisory dependencies, step-completion policy,
execution/documentation/planning protocols, accepted CR closure, Phase2 task
specifications/matrix, accepted ADR024/025/026, Phase1 handoff and current P2-02/03
reports inspected. P2-02 internal scope/evidence functions and P2-03 immutable
registry are implemented/verified and now maintainer-confirmed. Actual889Linux
units,35PG scope/race/rollback cases, clean/recovery/privacy restore and unchanged
OpenAPI precede this batch. Baseline61 attribution/quality/catalogue unit cases
actually passed in the separate test worktree using Python3.12.13,0.78s,exit0.

P2-04 owner: economic links worktree; migration0034 only, new relationship service,
model/docs and own report. P2-13 owner: readiness worktree; migration0035 only if
needed after0034, current BankPage optional evidence bridge and new trusted Mock
reader/readiness/coverage modules, docs and own report. Separate test agent owns
new test files and independent contract/review checks. Root owns old0033 rollback
test adaptation, native verification, manifest/harness/roadmap and serial integration.
No concurrent shared migration/API/client/lockfile edits. No agent uses SSH.

P2-04 reuses canonical identity and source authorization; economic links must
never recreate pending-to-posted bank identity. Current provider contracts contain
no explicit economic source linkage, so source identity proof/heuristic similarity
cannot auto-confirm economic meaning. No new external provider capability is
invented to make a positive auto path; actual manual Owner lifecycle and conditional
source-verification gate are the assigned model, future matching is P2-05/06.

P2-13 reuses qualified Phase1 Policy/readiness and actual bounded acquisition.
Sync completion, local writes, page exhaustion or min/max dates alone cannot
establish complete history. Current actual Mock SyncBatch declares a bounded
one-day snapshot: a producer may attest only that exact interval, after successful
verified ingestion of every relevant page/account with current source generations.
Hosted providers remain unknown absent their separate actual capability proof.
There is no accepted numeric freshness default; the existing contract explicitly
requires chosen positive versioned ages and rejects implicit24/48/72h rules.
A concise async question is pending on a trusted server profile with no default;
age-dependent code/closure waits for the actual answer. Independent producer and
model work may proceed; elapsed time is not an answer or a blocker to P2-04.

## Validation, migration and documentation plan

Run independent unit/reference cases, actual scoped PG CAS/overlap/refund and
source/permission/consent races, trusted coverage acquisition/generation/freshness
negatives, clean/upgrade/recovery/privacy checks, relevant existing financial and
sync regressions. Preserve SQL budgets and source-bound sanitized receipts. No
load, external provider experiment or customer data. Existing0033-only function
rollback test must exercise only its sealed two-function DDL at newer heads,
leaving later tables/data and revision ledger untouched; its earlier full0033→0032
actual receipt remains historical proof. All33 old migration fingerprints stay
unchanged; new fingerprints only after real successful verification.

Create/update required relationship/readiness contracts, task reports/specs,
manifest, README/reconciliation/roadmap/public metadata in scope. Evaluate export,
erasure/revocation/restore for first new persisted entities, not only later P2-21/22.
Actual API/client equivalence should remain unchanged for these internal services.
No numeric mandatory denominator/percentage or phase acceptance is inferred.
Phase3 broad authoring and Phase4 predictive specification proposal retain their
existing deferrals/owners; no50/75-percent milestone is invented from52 listed tasks.
Stop after this pair at verified closure or the actual unresolved decision.

## Actual pre-change database baseline and harness coordination

Atc83c4bde3ea9f46d0d013fc703704fe2c0604719, existing real PG/Redis task profile
exited0:35passed/53.42s, no skips; adapted sealed0033 function-only rollback
proved with revision ledger unchanged. No broker scenario was run by that DB-only
profile. Private source-bound receipt is in deployment-records/p20413-baseline-
evidence-c83c4bd. Owned test resources were removed; live review untouched.

The readiness bridge changes the real sync writer, so the next bounded regression
profile must also run actual broker-backed initial/incremental/reconciliation,
attribution, data-quality and privacy cases. Root adds an opt-in verify-workers.py
--task-checks profile using the exact existing real PG/RabbitMQ harness and fixed
SQL/task/process budgets; default full workers is unchanged. Static reviewed112
legacy identities plus35 baseline identities are enforced with zero skips before
new task cases are added. The repeated-erasure authority-rollback fault runs last.
This is not a load or exhaustive full-worker regression claim.

Local harness validators/export controls:27passed,101subtests,2.01s. An initial
attempt loaded an external JSON case inventory, which correctly failed the frozen
standalone validator (no __file__). Inventory is now literal in the source-bound
validator; no receipt/provenance guard was relaxed. The new native profile remains
not_run until recorded below. Independent agent reviewed the root rollback change
and found no confirmed defect; its actual PG execution is the baseline above.

Native preflight243394e refused the new worker export profile before any build or
container action because the exporter allowlist had not included its exact name.
Added that explicit profile and a dedicated real sanitizer/custody-name regression;
all strict counts/identities/no-skip/source binding remain mandatory. This failed
preflight is not a broker test result. The current task profile still has147 cases
before new implementation-specific tests are integrated.

## Native progress before final repin

Actual worker baselinef7565a961e83788b465efc44d78fd10d471881b1:147passed/260.74s,
zero skips, strict workers-task-checks receipt retained under
p20413-worker-baseline-evidence-f7565a9. Actual PostgreSQL/RabbitMQ and112 existing
attribution/quality/sync/reconciliation/privacy cases ran; no load profiles.

First new-schema task run2e0fe6e249884c5fa408294fb99230095a7754c5 applied through
p213_0035 and passed34 predecessor cases, then failed at the first new refund
case: test used non-existent Transaction.amount. Five new integration test files
had9 such references; fixed to actual Transaction.facts.normalized() while
preserving independent literal expected money and all assertions.34passes/1failure,
49.23s,exit1; no new-task PG acceptance is inferred. The next migration profile
was not started after that failure. New schema clean/recovery remain pending.

Independent counterpart reviews: P204 owner reviewed P213 actual source/ACL/
generation/lock graph; P213 owner reviewed P204 Money/conservation/CAS/authority/
privacy/reset. No confirmed source defect remains from those reviews. These are
agent reviews only. Targeted local new units61passed/2.29s; root mypy --platform
linux actually checked151sourcefiles on Windows, exit0, and full API/domain/backend
Ruff passed. Native Linux full quality is still required. Exact new profiles now
require65 DB cases or177 broker-backed cases, including30 new task cases and the
source/reset/away-back regressions. No skip/fake provider proof/SLA is allowed.

Actual new-schema run860650fdd29b9a7557a147a7b2f67269bab4a8cc reached54passes
(34 predecessor checks,15 new conservation/ACL and5 privacy/export/race/erasure),
then reset failed: test line76 expected deferred23514, received42702 AmbiguousColumn.
A secondary fixture FK teardown error followed the unreset dataset.54passes,
1failure/1error,94.69s,exit1; later history/reconciliation cases and migration
profiles were not run. New reset's connection_ids variable and explicit SQL aliases
remove the whole-row/variable ambiguity; no expected assertion, guard, batch limit
or deadline was relaxed. Next complete65-case native run is required.

Run502fa8ae632477cdeb598fa89fb3a77e670e93ff: reset assertions now passed
(deferred23514,128+2 batches, original finalizer, other-data preservation) and the
canonical pending/posted body passed.56passing phases,1teardown error/100.81s,
exit1: the new source fixture removed reconciliation roots before the case's
canonical links. Fixed with the existing owned-tenant child-first cleanup helper;
no scenario assertion or product access was changed.

Rundc674ccdc250f970a7b6e415be32b31a771a68c4:56cases passed cleanly, then first
positive history read failed with AmbiguousColumn in analytics_history_evidence
line10. Its local revision hash variable conflicted with an unqualified revision
ORDER BY. Qualified both source-choice/route lookups; no provenance, clock, policy
or expected result changed.65-case task and migration rerun remains required;
no usable-completeness or full P2-13 closure is claimed from the failing run.

Runf30fcd6d399b7bedf76dc8a0c7152ddd21a87b02 reached58passes/100.33s, then
failed the absent-attestation reason assertion. The first real3-page Mock proof
and immediate new-run invalidation now passed; a bare source correctly returned
unknown but the reader overwrote its precise unattested reason with source_changed.
Reader now preserves stored reasons while forcing inconsistent evidence unknown;
the changed-attestation oracle accordingly checks exact inconsistent, retaining
all null-interval/clock and genuine source_changed assertions. Missing metadata
never becomes proof, and source corrections remain source_changed. Exit1 is
retained; later cases/migration profiles were not run. No policy/default age,
financial calculation, capability or assertion admission was relaxed.

A documentation-only profile proposal arrived with a CP1252 dash in one Markdown
file. Root recovered intended text and normalized UTF8/LF; all new text files are
UTF8-decodable. This did not affect the native SQL source, but final hygiene must
validate the corrected documentation. The freshness choice is still pending.

Run050fe41d635eaa96c6f3d34e80d056b2935dd6a0:61passes/109.77s,1failure,
exit1. Real full/partial/new-run/unattested/inconsistent/current-Owner+consent
history cases passed. The private-producer negative then hit the existing stronger
boundary: app lacks worker-schema USAGE, so resolving a private regprocedure for
has_function_privilege raised42501 instead of returningfalse. Test now inspects
ACL via the existing migration observer and separately requires actual app call
42501; no schema grant is added. Correction/away-back/P125 still awaited at this
failed source. Optional task-check profiles now collect all failures instead of
stopping at the first, retaining identical SQL/process budgets, exact mandatory
identities and fail-closed export; default full harness behavior stays unchanged.


## Successful native checkpoint and profile-contract correction

At25e8f17798593a075c3d285c98b7494287332365 actual isolated Linux task checks
passed65/116.30s, exit0, zero skips. Source-bound sanitized receipt:
`/srv/fincopilot/deployment-records/p20413-task-evidence-25e8f17`.
The same source passed clean migration1/2.90s, genuine protected legacy restore
and upgrade/idempotence/ACL/RLS checks1/1.35s, and actual privacy restore
checkpoint1/6.76s plus suppression/restore verification. Those existing restore
fixtures do not claim newly seeded nonempty economic/history-proof backups.
Receipts: `p20413-migration-evidence-25e8f17`.
Actual Linux full units950/64.86s; repository167/9.921s with one Windows-only
omission; mypy151sourcefiles; Ruff, format208 plus94 unchanged legacy, hygiene,
syntax and actual OpenAPI equivalence all passed, exit0. No broker/load verdict
is inferred from this DB-only profile. Final additional contracts still need repin.

Re-audit corrected the early signoff interpretation: accepted DATA_QUALITY and
FINANCIAL_BROWSER already authorize explicit immutable versioned policy with
no age defaults. Routine implementation needs no new approval. The unanswered
question is optional later Sandbox configuration, not a current blocker; no
user answer, operational numeric age or provider SLA is claimed. The final
contract/tests use named synthetic profiles only, leaving product ages unset.

Independent final source review found a real P2-04 lifecycle read race: the
relationship header was read before waiting on the tenant mutex, permitting a
concurrent review to commit before the old header returned. d9e74e1 acquires
that existing mutex before first header SELECT in economic_value/current.
This is a pre-seal compatible fix, not a modified previously applied migration.
Actual reader/review serialization must pass on final source. P2-13 pending
collection likewise reuses existing actual status/date evidence only when the
verified selection explicitly includes pending; old posted quality stays intact.

Local root after internal profile integration:66 focused units/1.49s and
28 evidence/export tests plus101subtests/2.71s passed. A root editing helper
used a default Windows decoder for one existing UTF8 test file and stopped;
only the expected profile count remained old, so one assertion failed180vs177.
Explicit UTF8 edit restored the correct new count; all28 then passed. No
admission threshold, assertion semantics, mandatory identity or skip rule changed.


## Integrated source and actual broker-backed verification

Integrated implementation/test source: `bdec9b2341760f84042e44539f5b4e3af4e0eb72`, branch
`codex/p2-04-13-analytics-model`, isolated `p20413-integration/FinCopilot`.
`python scripts/verify-workers.py --task-checks --evidence-dir
/srv/fincopilot/deployment-records/p20413-worker-evidence-bdec9b2` exited0:
**187passed/371.28s, zero skips** on actual isolated PostgreSQL/RabbitMQ.
The strict source-bound sanitized receipt includes all75 mandatory scoped task
identities plus112 prior attribution/quality/sync/reconciliation/privacy cases.
Installed source hashes matched. Owned test services were removed; live review
was untouched. This is the bounded relevant regression, not the default full
worker suite or load testing. Final migration/quality/secret checks still await
completion before the delegated step closure below.

Final additional readiness paths reuse actual current producers: exact Owner
selection and separate pending/posted observations; current recipient_summary
for selected eight-field grants, including overlap withholding and revoke.
The blanket pending/recipient-unavailable assumptions were removed where real
existing evidence was available. Future economic interpretation/recurrence/planning
calculators remain their assigned consumers; no fake proof or numeric default.
Independent final reviews found no remaining confirmed source defect after the
relationship mutex correction and these applicability fixes.


## Verified step closure and final handoff

Status: completed; closure_mode: implementer_verified under
[STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md). Implemented/tested
revision `bdec9b2341760f84042e44539f5b4e3af4e0eb72`. All assigned scope and mandatory checks now conform to
the accepted plan/ADRs; no unresolved material decision remains. Early pending
signoff/native-check statements above preserve history and are superseded by
this actual integrated evidence. No human or independent phase acceptance is claimed.

Actual isolated Linux commands at that clean source, all exit0:

- `python scripts/verify-workers.py --task-checks --evidence-dir /srv/fincopilot/deployment-records/p20413-worker-evidence-bdec9b2`:187passed/371.28s, zero skips; exact75-task plus112 predecessor cases, real PostgreSQL/RabbitMQ, installed-source audit and owned cleanup.
- `python scripts/verify-backend.py --isolated-only --migration-checks --evidence-dir /srv/fincopilot/deployment-records/p20413-migration-evidence-bdec9b2`:clean1/2.95s, recovery1/1.77s, privacy checkpoint1/6.00s plus genuine protected0006 dump/restore/upgrade to0035, idempotence/ACL/RLS and actual suppression/verification phases. Existing restore scenarios are not relabelled as newly seeded nonempty relationship/history-proof backup vectors.
- `python scripts/ci-check.py python`:978units/64.18s without skips;167repository tests/3.750s with one Windows-only omission;22Proxmox and26infrastructure tests;153sourcefiles mypy; Ruff, format214files plus94unchanged legacy, offline lock consistency and full hygiene/syntax passed. This reuses the existing compatible Linux3.12.3 operator venv; database/broker tests use the pinned3.12.16 test image. No interpreter/runtime change is made.
- `python scripts/export-openapi.py --check`:actual API schema unchanged, exit0. No HTTP/UI/client change, new browser flow or expanded recipient fields requires fabricated new E2E evidence.
- Existing checksum-installed Gitleaks, redaction100%, range51a9c43..bdec9b2:zero findings; the unchanged scanner's adjacent generic-key and synthetic-canary negative controls also passed. This is no new CVE/container-scan or production-readiness claim.

Sanitized worker, three migration and978-unit evidence pairs were separately
reverified with `verify_saved` against the exact clean source. Unit export is
truthfully labelled local_report_validated_against_checkout after this actual
owned execution, not arbitrary imported XML. Private unit receipt directory:
`/srv/fincopilot/deployment-records/p20413-unit-evidence-bdec9b2`.
New0034/0035 migration fingerprints are sealed after actual successful checks;
all33 earlier migration bytes/pins remain unchanged. Forward repair or protected
restore preserves history; no SQL deadlines are increased.

Documentation impact is completed: contracts, privacy/classification/retention,
source reports/specifications, manifest, README/reconciliation/ROADMAP and public
metadata align. Only P2-04/P2-13 advance. Phase2 remains in_progress:5 closed of52
listed steps,47pending, no approved mandatory denominator/percentage or phase
closure. P2-05/06 and later consumers must revalidate actual source/authority and
implement their own calculations; they are not dispatched by this closure.
Operational metric ages stay unconfigured; named test ages establish neither
Sandbox defaults nor provider SLAs. Hosted source coverage needs actual adapter
proof in P2-25/29. Phase3 broad planning, Phase4 proposal, load/1M, provider,
commercial/privacy and P0 security follow-ups retain existing owners/conditions.
No push, main merge, Actions, new infrastructure/provider activation or app
rollout. Published application remains b055940/schema0032 review/synthetic;
roadmap-only publication is recorded separately below.


Final metadata Windows precheck: hygiene/syntax905text files passed. The focused
progress/publisher run had31passes,1failure and14platform omissions/22.56s:
review-sync requires native fcntl, unavailable on Windows. No lock emulation,
assertion relaxation or passing Linux claim is made from that result. The actual
Linux978-unit run already passed this path; final metadata is rerun on Linux
before roadmap publication. The exact phase2 manifest/public projection check
confirmed only P2-01/02/03/04/13 completed and unchanged prior acceptance.


## Final metadata verification and roadmap publication

Metadata source `350d8124f087333adad6da1c7dda34d1008f4613` changes only documentation,
acceptance metadata and two new migration fingerprints relative to tested bdec9b2;
API/domain/test/harness bytes are unchanged. Actual final Linux rerun exited0:
167repository tests/3.584s (one Windows-only omission),29progress units/8.56s,
format212files plus94unchanged legacy,905-file hygiene/syntax, actual OpenAPI
equivalence and redacted incremental Gitleaks with zero findings. The Windows
fcntl limitation is therefore covered by actual Linux execution without emulation.

Published2026-12-09T04:22:01.032192+00:00 (Dec8,23:22 America/New_York).
Receipt: `/srv/fincopilot/deployment-records/p20413-step-metadata-350d8124-publication/receipt.json`.
Previous source49550ad; only P2-04/P2-13 advance, both tied to actual bdec9b2.
Actual deployed API parser/read_snapshot accepts Phase2/checkpointP2-13,5closed
of52listed and unknown mandatory denominator/percentage; stale=false and
canonical HTTPS200. Prior Phase0/Phase1 and P2-01/02/03 acceptance is preserved.
All six service container IDs, image digests, start times and healthy states,
release/deployment marker bytes remain unchanged: applicationb055940/schema0032,
review/synthetic. No app rollout, worker/provider activation, Actions, push or
main merge. The assigned pair ends here; later work requires the next invocation.
