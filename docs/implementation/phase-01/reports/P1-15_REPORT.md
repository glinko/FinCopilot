# P1-15 — FinGoal enrichment

Status: completed, implementer_verified under STEP_ACCEPTANCE_POLICY. Verified
sourceb106f1b0d8d99bf42826cf3d995189bcbd2e58d8. Explicit continuation after accepted
P1-14 main integration and successful review/synthetic deployment. Base: eef4c36,
branchcodex/p1-15-fingoal-enrichment; one implementation task, no subagents. User transfer
artifacts and historical branches/worktrees preserved.

## Audit, baseline and plan

P1-11 and P1-13 are implemented/accepted; current bank/source/version and canonical
identity guards are verified atf13a2e569 with529 units/339 real PG/broker cases.
Current task baseline: Windows selected client/sync/provider tests exit0,68 pass.
Reuse fixed Quiltt version/selected FinGoal DTOs, exact bank facts, actual Owner/
consent/Profile inventory proof, append-only route/enrichment storage and outbox.
Bank-only acquisition stays independent of enrichment availability.

Implement a bounded prepare/read/commit service, explicit local embedded-enrichment
route choice, immutable result revisions and scoped history. Recheck current
source, route, canonical/local bank revisions and normalized bank identity before
adopting results. Confirmed transaction aliases may carry original source results
to a canonical transaction only with both source authorities and equal bank facts.
No new direct FinGoal submission, background consumer, public write API or upstream
setting change. Append0023; all22 predecessor migrations remain immutable.

Use only selected category, recurring, tags and provider wrapper time. Confidence,
merchant/model version and unselected fields stay unknown. State completeness is
coverage of selected fields, not proof of the provider's whole processing status.
Profile insights are not requested: their field/rights contract is unverified;
subset-authorized scopes must never obtain Profile-wide behavioral attributes.
P1-16 owns internal taxonomy; this task preserves raw provider evidence and never
overwrites bank facts, allocations or user-confirmed classifications.

Official Quiltt FinGoal guide and GraphQL reference checked2026-12-07. Existing
P1-02 actual owned synthetic experiment verified168 FinGoal records/categories,
144 tagged records and no supplied confidence; recurring remained null. Add opt-in
current selected-schema/contract verification using existing protected Sandbox
configuration; never treat historical/live-unavailable evidence as a fresh pass.

## Documentation/planning

Maintain FINGOAL_ENRICHMENT field/rights and lifecycle contract, provider note,
source/API handoff and task report/manifest. Fourteen steps are closed, no approved
mandatory denominator or phase acceptance inferred. PLAN-02-001/PLAN-03-001 retain
future reconciliation: Phase2 consumes qualified enrichment and P1-16 taxonomy;
no raw tags imply business purpose/deductibility or advertising rights. Current
main Actions quality/PG jobs pass; security history and hosted repository-snapshot
follow-ups remain explicit in the P1-14 publication receipt, outside this step.

## Evidence, closure and handoff

The attempt states below are historical. The final verified result and closure
at the end govern current status; no earlier failed/cancelled run is relabelled.

Windows baseline selected provider/client/sync tests:68 passed, exit0. Candidate
0b91e4f initial native Python check stopped at an evidence-fixture expectation
still counting68 broker cases; the new alias scenario makes69. Fixed the expected
count and retained fail-closed full-worker requirements in6ecb81b. Native Python
quality/format/mypy/repository/infra checks then pass,549 units without omissions.
Native actual PG/broker/migration profiles are still running; no pass assumed.

Fresh Windows Sandbox SDK/normalizer experiment2026-12-07:

- Verified current key's Environment/mode/version and Dashboard Sandbox FinGoal
  Enabled. Existing verified Connector permits Mock Data and balances/transactions
  only, no Account Numbers. No upstream setting/key/production change.
- Created exactly two fresh owned empty Profiles, journaled encrypted before POST;
  connected only A through Mock-only Connector. Actual new selected schema and
  transaction read returned category/tags, recurringNULL, hence partial. Wrapper
  time preserved; repeated results and normalized bank identity identical.
- First probe's negative branch accepted any ProviderError; this was insufficient
  to prove denial. Both Profiles' Sessions revoked/401, deletion completed and
  eventual404/404 confirmed; encrypted journal removed. The first negative result
  is not retained as conclusive authorization evidence.
- Tightened the probe to accept only explicit denial or successful null result.
  A second owned pair exposed actual GraphQL HTTP200 NOT_FOUND/pathtransaction,
  null transaction. Arbitrary errors stay invalid; exact scoped response now maps
  to denied. Seven regression modes cover outage/path/missing-key/foreign-Profile/
  mixed-error/partial-data controls. Windows selected unit regression59 passed;
  ruff and Linux-platform mypy108 modules pass, exit0.
- Strict repeat experiment after the client fix exits0: schemaverified, partial,
  categorypresent, tagssupplied, recurringabsent, repeatstable, bankidentityequal,
  crossprofiledenied. No Profile Insights, confidence, direct submissions or
  refresh. Live SDK observation and offline actual DB persistence are separate
  evidence, not a claimed live provider-to-database E2E.
- Second pair deletion/revocation succeeded;410/410 and410/404 were recorded as
  pending, not complete. Final purge check exits0 with404/404; encrypted journal
  removed only then. All four owned Profiles are purged, both pairs' old Sessions
  denied, both loopback harnesses stopped. No other Profile/resource was changed.

Documentation assessed at planning and implementation: new selected field/rights
contract, provider note, storage/acquisition handoff and security/access/consent/
classification/retention/threat additions. No new purpose, right, retention period,
public API/OpenAPI surface, dependency, architecture or deployment policy. No ADR
change required. Phase2/3 planning proposals remain; no denominator/phase approval.

Candidate6ecb81b native backend exits0: current283 pass/69 exact broker-only
omissions (including the new confirmed-alias scenario), clean1/recovery1; protected
0006→0023 dump/restore/upgrade/idempotence/owner/ACL/data/RLS and stopped-DB503/live200
pass. Owned test containers/network removed; application untouched. Full worker
profile is running. Final candidatebd34791 adds the strict observed NOT_FOUND
normalization, seven negative wire modes, four direct-writer/consent-race cases,
removed/no-network coverage, current alias account-proof equality and docs; these
changes require final current-source validation before closure.

Final SQL/security/migration/worker and revision checks remain pending. No step
completion or phase acceptance claimed yet.

### Subsequent candidate evidence

Worker6ecb81b stopped with254 pass/1 failure in278.56s: the new alias scenario
successfully linked/read/stored/corrected bank versions, then its synthetic
profile-revocation fixture tried changing status without increasing generation.
The native identity guard correctly rejected23514. Fix5b00a9b increments generation
with revocation; no guard or assertion weakened. Candidate7e5959d native quality
passes556 units, current288/69 exact broker omissions, clean1/recovery1 and protected
restore/DB-loss probes. Its owned backend child exited0; the dispatcher was stopped
only after cleanup and before rerunning the already-known stale worker fixture.
The dispatcher's resulting shell exit1 is cancellation, not a passing worker run.

Final implementation62af9b9b22bf34a4f86efc7493e3659b5da1c7bf includes that fixture
fix and hashes typed observation timestamps by epoch so equivalent timezone
representations replay once. Its native Python/quality stage exits0:556 units,
no omissions; all format/mypy/repository/infra checks pass. Unchanged Gitleaks
policy/canary passes; taskeef4c36..62af9b9 delta exits0 with zero findings. Existing
full-history findings remain. Final current/clean/recovery/workers are in progress.

Windows OpenAPI check exits0, unchanged actual schema; repository hygiene exits0,
629 text files/no findings. Windows projection regression cannot run its Linux
fcntl scenario (10 pass/1 unavailable-by-failure); publisher unittest17 collected,
14 platform omissions. These are not integration passes. Native556 includes the
Linux projection test; final committed projection/publisher verification remains.

### Current final verification checkpoint

Actual database/financial core62af9b9: final backend exits0, current288 pass/69
enumerated broker omissions in355.55s; clean1/recovery1; protected0006→0023 restore,
idempotence, owners/ACL/data/RLS and stopped-DB503/live200 pass. Full cleanup done.
After its child exited0, a serialized source handoff checked that only the Quiltt
client, enrichment reader and their unit file differ at
b106f1b0d8d99bf42826cf3d995189bcbd2e58d8: malformed wire/schema responses now stay
failed, whereas known selected-schema absence is unsupported. The database core,
migration, integration tests and harnesses are byte-identical. Latest native
quality exits0,557 units without omissions; Windows selected60 and mypy108 pass.
Protected source mapping is p115-step-handoff.json; no source changed during a
running backend check. The worker starts only after the handoff/quality completes.

Worker4 could not start: another existing operation obtained the shared VM
verification lock between stages. No test was run or passed in that attempt.
The bounded worker5 wrapper waits for the same lock without changing/terminating
its owner, then executes the unchanged full357-case profile againstb106f1b. No
lock/test/timeout policy bypass. Six application services remain healthy. Final
worker and committed-metadata evidence are pending; task staysin_progress.

## Final verified result and delegated closure

Full native worker run againstb106f1b exits0:357 passed in639.39s, zero omissions,
xfails or substitutions. Installed enrichment/provider/worker/telemetry hashes
match that checkout. The unchanged fail-closed evidence validator verifies all
required cases, including the new confirmed-alias/current-bank/source-revocation
scenario. Only nonce-owned test resources were removed; live services untouched.

| Command / environment | Tested revision | Actual result |
|---|---|---|
| `.venv/bin/python scripts/ci-check.py python`, native Linux VM | b106f1b | exit0;557 units, zero omissions; ruff, format, mypy108, repository/infrastructure gates pass |
| `python3 scripts/verify-backend.py --isolated-only`, native isolated PG/Redis | 62af9b9 | exit0;288 current/69 exact broker omissions, clean1/recovery1; protected0006→0023 restore/upgrade/idempotence/owner/ACL/data/RLS, stopped-DB503/live200 pass |
| `python3 scripts/verify-workers.py`, native isolated PG/Redis/RabbitMQ | b106f1b | exit0;357/357, no omissions;639.39s under original900s budget |
| `.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_enrichment.py tests/backend/unit/test_quiltt_client.py`, Windows | b106f1b | exit0;60 passed |
| `.venv/Scripts/python.exe -m mypy --platform linux`, Windows | b106f1b | exit0;108 modules |
| `.venv/Scripts/python.exe scripts/export-openapi.py --check` | source62af9b9; routes unchanged atb106f1b | exit0; actual schema unchanged |
| `scripts/experiment-fingoal-sandbox.py` start/serve/observe/cleanup/purge-status with both explicit guards, Windows | selected client15e1a0e; later error-only refinement unit-verified | exit0 strict actual selected-schema/partial/category/tags/repeat/bank-identity/cross-Profile control; four owned Profiles purged/404, old Sessions401 |

Database/enrichment core, migration, integration tests and verification harnesses
are identical between62af9b9 andb106f1b; only reader/client failure discrimination
and its unit test changed. Latest557-unit quality and the full357-case installed
worker profile verify the final source. No failure or old source is presented as
an actual successful final-source run. Original600s backend/900s worker budgets,
scanner policy and financial/access assertions remain unchanged.

Acceptance mapping:

- TEST-001 / F1-019/020: actual permitted Sandbox selected fields, partial/unknown
  preservation, schema absence versus malformed failure, pending/unsupported/
  failed/removed states, replay/concurrency/equivalent timezones, late records,
  stale bank/route/generation rejection and independent bank import pass.
- TEST-002 / F1-022: actual cross-Profile NOT_FOUND denial; exact Profile inventory
  fence; Profile Insights explicitly unsupported; confirmed user category and
  original bank facts preserved. No guessed confidence/model/merchant/tax treatment.
- TEST-003 / F1-032: actual wrong Owner/tenant/direct DML denial, revocation during
  read, current source/alias identity proof, canonical revision fencing and
  history denial after incoming Profile revocation pass. Invalid direct fixed-
  writer payloads roll back before run/result/outbox; duplicate results emit once.

Changed source: bounded `enrichment.py`; additive0023; existing Quiltt client,
reader/runtime wiring; fixed worker source audit/evidence roster; owned opt-in
Sandbox probe; unit/PG/alias tests. Required provider/storage/acquisition/security/
consent/classification/retention/threat docs are maintained. No new public API,
dependency, raw provider archive, data purpose, upstream setting or ADR change.

All22 predecessor migration hashes and original formatting-debt mappings remain
unchanged. Pin0023 after this verification. Rollback is protected restore or a
reviewed forward repair preserving financial/enrichment history. No demo reset,
new infrastructure, customer data or production provider authority.

No unresolved departure/question remains for this approved step. Close as
implementer_verified, not human/independent phase acceptance. Fifteen Phase1
steps closed; no approved mandatory denominator or phase acceptance inferred.
P1-26 remains independently reviewed. P1-16 is next only on a fresh invocation:
stable taxonomy/unknown fallback and an explicit classification-precedence
decision; provider labels must never erase user/accountant correction rights.
P1-18 owns delivery, P1-19 qualified completeness/freshness, P1-20 public UI/API,
P1-21 scoped deletion/export/restore suppression. Profile Insights, upstream causal
alignment, external-import entitlement and production/commercial/data-use rights
remain unverified; no automatic re-enrichment or paid refresh is activated.

Accepted P1-14 history is already merged/pushed to main and deployed asb5fd5c6,
schema0022, review/synthetic; [publication receipt](../../review-environment/P1-14_PUBLICATION_RECEIPT.md).
P1-15 is local source work in this invocation. No P1-15 push/main merge/Actions or
application rollout. Latest main workflow47833010129 still has passing quality/PG
jobs and failed security/hosted-identity jobs; inherited follow-ups remain distinct
from these successful task checks. Only the standing progress-metadata refresh
follows closure; it is not application/provider activation or phase promotion.

## Shared checklist integration and metadata publication

Financial implementationb106f1b was verified as above; committed closureea26035
passed102-file format/108 unchanged debt, unchanged scanner/canary and zero new
Gitleaks delta findings. Native committed projection/publisher regressions passed
28 tests/12 subtests. Safe YAML/status/path/DAG checks confirmed16 Phase0 and15
Phase1 completions, P1-16 pending/P1-26 independent,23 actual migration pins and
unchanged original debt. These checks did not claim application deployment.

Initial metadata publication stopped before writing: its exact-image guard
detected the newer independently accepted checklist release8e9ca1c. Another
maintainer-approved roadmap-maintenance workflow had published that release
at15:16:44Z, retaining schema0022. Actual source/release markers and its receipt
confirm this; actual Settings stillreview/synthetic. No rollback/overwrite was
attempted, and the initial progress/sync-state files were left unchanged.

Integrated the already accepted checklist baseline6837ec9 (approval846b2fb,
release8e9ca1c) locally into this feature branch. Three documentation/curation
conflicts retain both its explicitly approved public_task_phases=[0,1] and P1-15
completion; public_pack_phases=[0] remains, so no numerical denominator/phase
approval. The new checklist, actual newer runtime and daily documentation upkeep
are preserved. Current top-level docs were reconciled; the newly appeared
untracked HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md and two initial transfer
artifacts are untouched/uncommitted. No main merge/push of that separate release
or P1-15 is implied. Financial code/migrations/integration tests remain exactly
b106f1b; only the already accepted progress API/exporter/UI baseline is integrated.
Fresh combined projection/quality checks and compatible metadata refresh follow.

### Combined verification and actual metadata receipt

At merged source87107e29397b4c58d70c097f75f3b1c2ab78425d:

- Native `scripts/ci-check.py python`: exit0,568 units without omissions; format
  102 checked/108 unchanged debt, mypy/repository/infrastructure gates pass.
- `pnpm --filter @fincopilot/web test`: exit0,17 files/97 tests.
- `pnpm --filter @fincopilot/web typecheck`: exit0. The API/progress exporter/UI
  and their tests are byte-identical to the accepted checklist baseline6837ec9;
  the financial modules, migrations, integration tests and harnesses are unchanged
  from fully verifiedb106f1b. No unnecessary financial-suite replay was substituted
  for this source comparison or the new relevant tests.
- Unchanged secret scanner/canary and full taskeef4c36..87107e2 commit delta:
  exit0,zero new findings. Existing full-history/main CI follow-ups remain.
- Native committed projection/publisher regressions: exit0,39 tests/12 subtests,
  zero omissions. Phase1 lists26 tasks with15 verified completions and null
  mandatory/progress; P1-15 selected, P1-16 pending/P1-26 independent. Counting
  inventory[0] and separately approved task visibility[0,1] are retained.

Published only progress.json/sync-state.json at
2026-12-07T15:40:44.932162Z, source87107e2, previous8e9ca1c. Actual deployed API
parsed staged bytes and read the new live snapshot: Phase1/checkpointP1-15,
26 listed/15 completed, stale=false, no percentage. Canonical HTTPS/roadmap/200
with normal TLS verification. Existing operation→sync locks, protected prior pair,
atomic replacement and rollback were used. Exact six service IDs, images/start
times and release/deployment marker hashes are unchanged. Runtime remains the
independently accepted8e9ca1c/p114_0022 review/synthetic release, not P1-15 code.
Its actual Settings confirm review/synthetic. No bank DB read/write, migration,
app restart, new probe, provider/worker activation or schedule change in this
metadata refresh. No new authenticated browser journey claimed.

Protected recovery pair/minimal receipt:
deployment-records/p115-87107e29-publication/. All owned verification processes
and Sandbox harnesses finished; other workflows and all three unrelated untracked
files are preserved. The combined source is locally committed; no P1-15/main
push/merge or new Actions run. This ends exactly one verified implementation step.
