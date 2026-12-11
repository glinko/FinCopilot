# P2-19 — Review inbox and recurring/commitment UI

## Status and authorization

Status: completed, closure_mode: implementer_verified under STEP_ACCEPTANCE_POLICY.
Implemented/tested runtime revision:4aaf45ab57fabaa466ede84ca5cb2f0e17d94ecd.
Continuation selected one approved Phase2 task after the
maintainer accepted P2-18/P2-20. Base913d12a7283572aed3a8f717a8267a08249a881c;
branch codex/p2-19-review-inbox, worktree
C:/Users/admin/.codex/worktrees/p219-review/FinCopilot. Clean initial Git status.
No push, merge, deployment, new infrastructure, load/1M testing or phase acceptance
is authorized by this continuation. Original dirty checkout and main preserved.

## Pre-implementation audit and plan

Read effective AGENTS/advisory/step rules, execution/documentation/planning
protocols, vision, current roadmap, phase pack/reconciliation, P2-19/matrix/story
map, accepted predecessor reports and actual interfaces. P2-04/10/11/15 are
completed; verify their current code rather than relying only on manifest flags.
Reuse FinancialBrowser(review)/TransactionInspector for protected category,
purpose and exact mixed allocations; shared presentation/draft and Owner scope
contracts; recurring series lifecycle and plans/calendar/occurrence HTTP APIs.
Gap: economic relationships have an internal protected lifecycle but no HTTP
consumer. Add a bounded closed DTO/Owner transport adapter without changing its
financial semantics, stored data, accepted authority or sealed migrations.

Extend the incumbent Review surface with relationships, recurring evidence and
planning commitments. Candidates and confirmed decisions stay distinct; explicit
confirmation, current evidence, CAS revisions and idempotent request identities
remain mandatory. Keep uncertain saves unconfirmed, preserve drafts, fence old
scope/denial/masking responses and reread canonical results after mutation.
Reuse existing exact Money helpers and server calculations. No payment,
notification, source-fact mutation, taxonomy replacement or client financial engine.

Root owns integration, commitments consumer/tests, generated clients, source-bound
checks and documentation. Contract agent owns new relationship adapter/tests.
Interface agent owns disjoint review-inbox files/tests. Shared files and heavy
native checks are serialized. No predecessor task is reopened and no other Phase2
step is implemented. Impeccable Operate guidance applies within current identity.

## Contracts, migrations and rollback

Initial plan: preserve45 sealed migration bodies and p216_0043; no schema/data
migration anticipated. The actual OIDC prerequisite defect below required the
additive p219_0044 read helper; this initial assumption is superseded, not a
maintainer restriction or an unchanged final-schema claim.
Adapter/client and UI additions can be rolled back together; existing confirmed
decisions and original facts remain in the canonical stores. New browser controls
only invoke already-approved internal or HTTP decision contracts.

## Test evidence

Baseline pinned Windows Node Vitest command:
`node apps/web/node_modules/vitest/vitest.mjs run --root apps/web tests/future-planning.test.ts tests/financial.test.ts`.
Baseline exit0:27 tests in the existing future-planning.test.ts file. The second named filter had no matching file. Required acceptance IDs F2-011/016/019/020/021/030/035/055,
REL-01/OCC-01/UI-01 and scoped MOD-04 plus USR-12/13/14/16 criteria are not yet
verified for this task. Plan unit/component, real PostgreSQL/access/races and
authenticated browser/rendered checks; exact commands/source/results follow.

## Documentation impact assessment

Update review presentation/API contracts, report, manifest, README/ROADMAP and
public source catalogue with actual final behavior/evidence. Relevant access,
privacy/retention and financial contracts assessed; no new rights, retention,
external provider or financial policy is planned. Document any compatible API
adapter explicitly; do not change accepted ADRs silently. No secrets/customer data.

## Rolling-wave assessment

21/52 listed steps closed,28pending,3partial at base. P2-19 completion would yield
22closed/27pending/3partial; this is projected, not current completion. Mandatory
denominator/percentage remains unapproved/null. Phase3 broad authoring and load/1M
remain maintainer-deferred; retained provisional Phase3/Phase4 forecasting scope
is unchanged. Independent Phase2 closure and next-phase authorization remain.

## Historical continuation checkpoint

Implementation, actual checks, rendered review and final documentation pending.
Normal eligible closure is implementer_verified under STEP_ACCEPTANCE_POLICY,
only after current evidence with no unresolved plan questions/deviations.

## Source-bound verification checkpoint — 2026-12-11

API carrier5a31f9ab323b864f0322ee1cb7dc1a9c43010de5 passed actual Linux
`python scripts/ci-check.py python` (1640 units, exit0,138.79s full stage) and
`python scripts/verify-backend.py --isolated-only --task-checks --evidence-dir <private-owned-directory>`
(exit0,272 restricted actual PostgreSQL cases,639.17s test time/916.69s stage,
no skipped cases). The exact task inventory includes seven new relationship HTTP
scenarios and preserved financial/access/settlement races. Database-loss checks
returned sanitized readiness503/liveness200; nonce-owned cleanup completed.
Original XML/receipt source identities remain in the protected operator records;
these are not relabeled as a later UI-source rerun. API/domain/worker/migration/
Python/integration/config/lock/generated-contract bytes were unchanged from this
carrier through390412f. The later additive batch repair changes backend inputs,
so these272 cases are historical rather than current closure evidence. Dedicated
worker/broker was not rerun at this checkpoint. Schema recovery is now required
for p219_0044. All45 pre-existing sealed migration bodies remain immutable.

Historical Windows full-unit run produced1625pass/11skip/3fail: the route
allowlist was collected before its additive update, while O_NOFOLLOW/fcntl cases
require Linux. Current targeted route/new-contract tests passed31; the actual
full Linux1640-unit run passes without those failures or skips. No assertion or
platform security requirement was weakened.

Browser attempt p219-ui-r4 atc18f6e4 failed:22 passed, six new Review assertions
failed and29 later scenarios encountered the terminated preview/setup failure.
Exact selector failures used getByLabel(exact) on native selects whose actual
accessibility names were present; tests now use exact combobox roles. Another
assertion expected an obsolete captured-evidence message and a wholly disabled
select, contradicting the approved ability to pause/dismiss/end. These assertions
were corrected, retaining disabled confirmation before explicit refresh, exact
CAS/write checks and all seven new scenarios/ten responsive snapshots. The
preview deadline remains unchanged. This failed attempt is not passing coverage.

Additional implementation review removed duplicate commitment heading IDs and
fixed closing an uncertain save: current inventory must now be reread before any
new edit. Tests prove the original draft survives failure, writes are not replayed
and new controls stay unavailable while that required read is pending. Calendar
ordering/overdue labels come from the prepared server calendar; outside-window
records are explicitly qualified, not called upcoming.

At this checkpoint candidate73849f1 was queued for fresh browser/Python/web/OIDC checks.
Scoped Impeccable source detection returned no findings; actual current rendered
review remains pending. No hosted services, realm, data or application were changed.

## Verified review checkpoint and prerequisite defect

At390412fe7cda28373af90896c1c501a652c160d8, actual Linux1640 units,494frontend
and57Chromium scenarios pass. All ten CLASSIC/MODERN320/390/768/1440/CSS200
renders were hash-verified and viewed by the two UI/test agents; root also viewed
Classic390. No captured-state visual blocker; inherited panel density/padding,
long mobile scrolling and global CSS200 header wrapping remain nonblocking.
This is Chromium/CSS zoom/accessibility-tree and keyboard evidence, not physical
Safari/native zoom or a spoken screen-reader/contrast measurement claim.

The actual OIDC run failed at its existing P2-17 Unified integration: balances200
in543ms, cashflow409 in3647ms, no client/server500 errors. The private minimized
PostgreSQL summary contains statement-timeout and the contribution_inputs /
contribution_source / economic_snapshot call chain; authentication/setup itself
had progressed successfully. The failed OIDC check is not passing evidence, and
no phase/task closure is inferred. The later copy-only candidatefb35f27 clarifies
that an omitted calendar record may be dismissed or beyond the horizon; the UI
must not invent the reason. Its queued verification stopped before running because
its prerequisite full OIDC attempt failed; it has no passing native evidence.

A compatible prerequisite fix is now being implemented: additive internal
p219_0044 read helper separates output IDs (<=25) from the full selected financial
window (<=100), retaining the complete transfer/refund/repayment graph. Simple
Python chunking was rejected because the sealed function uses selected IDs both
for output and relationship eligibility; it would silently lose cross-batch
links. The new helper must independently preserve all source/Owner/consent and
current-canonical guards, raw evidence, order, exact results and atomic failure.
No existing sealed body, SQL deadline, role/data right, retention or monetary
semantics may change. There are no new tables or backfill. This replaces the
initial no-migration implementation assumption; it is a compatibility/performance
repair of the required current analytics read, not a future feature or new phase.
Required proof now includes old/new SQL parity, cross-batch links and direct
negative permissions, plus clean/upgrade/protected restore and the full regression.
No failed attempt will be relabeled, and old source receipts remain historical
once relevant backend inputs change.

## Acceptance mapping (requires current final receipts below)

| Criterion | Implemented consumer and test assignment |
|---|---|
| F2-011 / REL-01 | Explicit candidate/rejected relationship UI; no heuristic auto-confirmation. `test_transfer_matching::test_ambiguous_candidates_page_by_visible_counterpart_without_auto_confirmation`, relationship HTTP tests and `test_economic_relationship_invariants::test_rejection_survives_reproposal_and_auto_attempt`. There is no verified source-link issuer; positive automatic confirmation is unsupported, not a simulated passing integration. |
| F2-016 | Exact positive matched amount in `review-inbox.test.ts`; actual HTTP parallel partial refunds and contribution partial/multiple-refund scenarios prevent purchase overmatching. |
| F2-019 | Current ID/revision/evidence reread before CAS, conflict draft retained. `test_relationship_http::test_actual_source_correction_invalidates_confirmation_and_stale_review_is_atomic`. |
| F2-020 | Existing TransactionInspector/PurposeEditor, exact allocations and retained422 draft. Current mixed spending/allocation PG scenarios and `test_attribution::test_invalid_split_and_target_leave_previous_valid_state` / `test_atomic_mixed_review_preserves_bank_category_economic_and_tax`. |
| F2-021 | `test_spending_analytics::test_actual_later_enrichment_cannot_replace_the_current_manual_spending_category`; browser legacy-category change preserves original source facts and invalidates current sibling proof. |
| F2-030 | Cadence/evidence/source range and explicit local refresh separate from captured reads. Actual monthly recurring persistence and lifecycle HTTP capture/CAS/incompatible-delivery tests. |
| F2-035 / OCC-01 | Existing planning pending-to-posted, canonical aliases, amount changes, manual unmatch, one-payment/one-occurrence and concurrency tests. UI shows pending/unverified cash reflection and never deducts a second amount; uncertain save is not replayed. |
| F2-055 / UI-01 | Seven new browser scenarios, named regions/fields/status/table, keyboard section/review/scroll interactions and ten both-mode320/390/768/1440/CSS200 captures. Unit/view tests cover loading/empty/partial/stale/denied/conflict/uncertain/late-response recovery. No spoken screen-reader, native Safari/zoom or measured contrast claim. |
| Scoped MOD-04 | Same Review component tree/contracts in CLASSIC/MODERN and explicit Owner workspace for Unified. Whole-phase all-route parity stays with P2-24/51/52. |

Story criteria (actual catalogue IDs use USR, despite the task's generic STORY label):

- **USR-12-AC1/2/3:** protected manual categories; authorized CAS correction with
  conflict explanation/draft retention; source-preserving history plus browser
  sibling invalidation/calendar reread. Durable event/rebuild remains P2-21.
- **USR-13-AC1/2/3:** existing transfer/card-payment/financing contribution
  producers; explicit source identities and candidate uncertainty; unknown
  owner/reimbursement semantics never promoted to proven income/expense. The new
  batch parity case preserves cross-batch transfer/card/reversal and refund proof.
- **USR-14-AC1/2/3:** exact atomic mixed splits and preserved prior state; Owner/
  source/consent access independent of attribution; no deductibility inference or
  mutation of source category/economic/tax facts. Restricted attribution tests
  are included in the fresh worker-task profile, not claimed from backend-task
  cases that do not collect that entire module.
- **USR-16-AC1/2/3:** inferred recurrence distinct from confirmed commitment;
  unknown amount/date retained; explicit editable planning/CAS identities. Only
  local existing planning endpoints, with no payment or external reminder channel.

The source audit found no additional mandatory test implementation gap. This map
assigns evidence; it does not turn queued or failed executions into passes.

## First batch-repair native attempt

At dcc6441419e3e87ea3fb553c885388c9d9afacd6, `p219-api-r2` actual backend-task
execution failed (exit1,938.05s full stage):272 passed and6 setup errors in704.53s.
All six new cases failed before executing their assertions: imported fixtures
were missing their module-local dependency fixtures. Collection-only checks had
not detected this setup gap. The source audit also found that the imported
reconciliation fixture unnecessarily depended on broker-only setup; it must use
the existing DB-only trusted-history source instead so the backend profile cannot
silently omit the case. These are test wiring fixes, with the canonical alias
writer and all negative assertions retained. No SQL timeout or migration changed.

The failed profile is not a passing exact278 receipt. Its owned resources were
cleaned up and the queued downstream verifier stopped without starting. The fresh
final plan uses the strict390-case worker-task profile: it contains every278
backend-task identity plus attribution/sync/privacy/broker regressions. Running
both overlapping full profiles again is unnecessary; no mandatory case is dropped.
Clean/legacy upgrade/protected restore, Python, actual OIDC, browser, web and
source/secret checks remain required for the fixed source.

Rerun carrier:01088cc3d933e9f1fdd98aa1eb2019faec75be12, source digest
1711e74b76ff7780fa0a16e283346553a2eb72de16d7bdf555e89d32d62a2aab.
Its frozen Linux checkout is `/srv/fincopilot/p219-api-r3-verification`, with
protected status/log/receipt prefixes `deployment-records/p219-api-r3` and
`deployment-records/p219-final-r2`. The first runs strict390 worker-task checks,
then clean/recovery/privacy restore and Python. The queued second runs only after
all first-stage checks succeed, then actual OIDC, browser/web/scanner/hygiene and
fresh rendered preservation. Neither a queue nor a stage in progress is a pass.

The01088cc worker attempt failed (exit1,1096.47s stage):388 passed/2 failed in
1011.14s, with no skipped cases. The parity test timed out in its borrowed,
unbounded source-fingerprint join before reaching the old/new comparison; this
does not establish a failure of the new batching helper. The alias test found no
imported transaction: its borrowed source reader chose the first UUID-ordered
account while supplying USD facts, but the trusted Mock fixture also has EUR.
Account order is not a currency contract. Fix only these test helpers with
explicit nonce/tenant/workspace/accounts and the actual selected USD source;
retain all fact/version fingerprints, IDs and negative assertions. Four new
permission/selection/revocation/late-failure cases ran successfully within the
failed profile, but it is not a passing exact390 receipt.

A separate `--isolated-only --contribution-checks` profile now collects exactly
the six new identities, rejects omissions/extras/substitutions/skips, and exports
only `backend-contributions` receipts. Negative validator/export tests prove that
this diagnostic subset cannot stand in for full278/390 evidence. The full worker
regression still must pass after targeted diagnostics; no deadline or mandatory
inventory is reduced. The existing broker warning tail is not the cause of these
two identified test failures.

Focused `p219-api-r4` at94e4a27201d25001a586d40ede0679bbabe5e716 failed first
(exit1,56.37s stage;1 failure/16.33s before fail-fast), again in the test's raw
RLS fingerprint join, before old/new comparison. The remaining five were not run
in that attempt. The final fingerprint is an explicitly scoped immutable-fact
audit through the existing migrator connection: read-only, verified synthetic
instance/nonce tenant/Owner workspace/accounts, unchanged1500ms query deadline,
all expected headers and all source versions. This is not application-access
proof; actual old/new SQL, permissions, source selection and revocation scenarios
still use the restricted application role. No product role/permission changed.

Current candidate4aaf45ab57fabaa466ede84ca5cb2f0e17d94ecd (digest
735cf02c82b327274b1c7d25c3dc917fcaec33c502314d622a3d906f85c2c687)
passed all6 strict native contribution diagnostics in38.91s (93.90s full stage),
no skipped cases. Exact raw SQL/result/digest parity includes100 sources,
cross-batch graph, source correction and protected decisions. Canonical-only
positive control and nonoutput-alias denial pass. Database-loss readiness503 /
liveness200 and owned cleanup pass. Original receipt is protected under
`deployment-records/p219-api-r5-contributions/backend-contributions`.
This six-case diagnostic is not closure by itself. The same frozen candidate is
now scheduled for actual OIDC first, then strict390 worker regressions,
clean/upgrade/privacy restore and Python, followed by browser/web/source checks
under `p219-final-r4`. Final completion remains pending those results.

Actual OIDC at the same4aaf45a candidate passed (exit0,664.72s stage): real
Keycloak OIDC/PKCE/registration and A/B sessions, current CSRF/scope/role/source
denials, Owner/recipient/Unified and separate currencies, Modern persistence and
canonical transaction parity, fresh privacy proof/export/revocation. This includes
the previously failing Unified integration. The statement and lock deadlines and
browser assertions are unchanged. Only nonce-owned identity resources were
removed; shared realm/users/database/runtime were untouched. Full worker,
migration/Python and final browser/web closure checks are still pending.

At4aaf45a the strict full worker-task profile passed390 cases in935.04s
(exit0,995.59s stage), zero skipped/omitted cases. All278 backend-task identities
are present plus the112 attribution/sync/privacy/broker regressions. The original
sanitized XML/receipt is under `deployment-records/p219-api-r5-workers` and was
revalidated against the same clean frozen source. Only nonce-owned test resources
were removed. Migration/recovery/Python and browser/web checks remain pending.


## Final verified result and closure — 2026-12-11

All required current-source stages pass at4aaf45ab57fabaa466ede84ca5cb2f0e17d94ecd.
[Machine-readable evidence](P2-19_NATIVE_EVIDENCE.json) records the original source
digest, sanitized profile/XML/log hashes and fresh stage identities. Earlier
failed or superseded receipts remain historical; no original receipt is retargeted.

| Actual command on the existing isolated Linux environment | Result |
|---|---|
| `python scripts/verify-backend.py --isolated-only --contribution-checks --evidence-dir <private>` | Exit0; exact6 cases,38.91s test/93.90s stage; no omissions. |
| `python scripts/verify-tenant-identity.py` | Exit0; real Keycloak/PKCE/registration/A-B/Owner/recipient/Modern/privacy and previously failing Unified;664.72s stage. |
| `python scripts/verify-workers.py --task-checks --evidence-dir <private>` | Exit0; exact390 cases,935.04s test/995.59s stage; no skips. Includes all278 backend-task identities. |
| `python scripts/verify-backend.py --isolated-only --migration-checks --evidence-dir <private>` | Exit0; clean, nonempty0006 upgrade/recovery, protected privacy/presentation full restore and post-restore suppression;218.16s stage. Bounded DB-loss readiness503/liveness200 pass. |
| `python scripts/ci-check.py python` | Exit0;1647 backend units in102.58s,140.93s full stage; actual Ruff/Mypy/repository/infrastructure unittest checks and format295 files,93 unchanged legacy-debt files,46 sealed migrations. |
| `python scripts/verify-tenant-frontend.py` | Exit0;57 actual Chromium scenarios, ten current responsive/CSS200 captures;172.84s stage. |
| `python scripts/ci-check.py web` | Exit0;494 frontend cases plus Node browser contracts, lint/types, actual OpenAPI/client regeneration checks and production build;265.25s stage. |
| Existing `verify_secret_scanner` default-detector/canary controls | Exit0;1.97s. |
| `gitleaks git --redact=100 --no-banner --log-opts=913d12a..HEAD --report-format=json --report-path <private>` | Exit0; findings[] for the current task range;0.82s. |
| `python scripts/check_repository.py --syntax` | Exit0;2.87s. |

Environment: existing compact Linux VM, Python3.12, pinned Node24.22.3/pnpm10.34.9,
nonce-owned synthetic containers, frozen locks and explicit current-source
PYTHONPATH. Heavy checks serialized; no live .env/customer records, shared realm
or application data were used or changed. Current API and UI checks share the
same clean source binding. The six diagnostic cases overlap390, not extra unique
regressions; this is the strict task profile, not a claim that every unrelated
predecessor/import/load profile was rerun.

All ten current PNG source/SHA/bytes/dimensions were verified. Interface agent
actually viewed5 CLASSIC, test agent5 MODERN; root additionally viewed Classic390.
No blocking captured-state finding. Inherited copy/panel density, long mobile
pages, native plan-select truncation at320 and CSS200 header wrapping remain
nonblocking. Skip link/fixed navigation/table partial edges reflect retained
keyboard/anchor/scroll state. This is not physical Safari/native browser zoom,
spoken screen-reader, contrast certification or load evidence.

The acceptance mapping above is now backed by the current receipts within its
defined scope. The immutable-fact fingerprint is a guarded read-only test audit
using the existing migrator at1500ms, not proof of application access; actual
financial SQL/Owner/consent/negative/race operations remain the restricted app
role. Exact money/currency/conservation, source revisions, protected confirmations,
canonical identity and no partial delivery remain intact. No verified provider
auto-confirm issuer, new financial role/right, consent/retention rule, external
processing, payment or notification is introduced.

## Documentation, recovery and handoff

Updated actual API/schema/client and Review/presentation contracts, economic
contribution batching contract, strict diagnostic developer command, this report
and source-bound evidence, manifest, README/ROADMAP/phase README and public source
catalogue. P2-18/P2-20 maintainer acceptance retains its earlier verified scope.
No accepted ADR or financial/retention/provider policy was superseded.

Schema head is p219_0044;45 earlier sealed bodies are unchanged. Apply its additive
read helper before deploying the new caller. There are no new tables/backfills.
For rollback, restore the previous API/client/UI together before optionally
dropping0044's helper to p216_0043; canonical source and decision history remain.
Clean, supported legacy upgrade and protected restore are actually verified.

Phase2 source count is22completed/27pending/3partial of52 listed steps. The
mandatory denominator/percentage remains unapproved/null; no mandatory50/75%
milestone is inferred. Broad Phase3 authoring and load/1M retain the maintainer's
deferrals; existing PLAN-04-001 records the downstream specification follow-up.
No new phase baseline or acceptance is granted. P2-21 owns durable event/rebuild
and distributed invalidation; this step closes only its local browser consumers.
Whole-phase MOD-04 parity and Phase2 closure remain independent tasks/review.

No unresolved implementation question or plan deviation remains. P2-19 closes
implementer_verified within the approved plan. Final source-catalogue validation
is recorded separately below. This invocation stops after this one step; the
original dirty checkout, main, hosted review/synthetic runtime and existing
infrastructure are preserved. Push, main merge and deployment were not performed.


## Documentation candidate verification

Unpublished documentation candidate ac7335f60c65a5433dbd7ab310a3d726f13f8c45
passed29 native progress tests, actual atomic catalogue generation
(Phase2/P2-19,22completed/27pending/3partial, mandatory/progress null) and hygiene.
Its default history secret scan flagged six actual SHA-256 log checksums beside
API/secret-like dictionary labels. These are verified hashes of protected
operator logs, not credentials. The record now separates carrier, stage and
explicit sha256 fields; values remain unchanged. No scanner rule, threshold,
allowlist or ignore was changed. The original failed candidate bundle/status is
retained in private operator records; only this wholly-owned latest unpublished
documentation commit is amended, with all runtime/test input bytes preserved.
Fresh catalogue/hygiene/default-history scanning must pass for its replacement.


## Successful documentation closure verification

Replacement source1005d2e57070a0a91625b60742d326a3973b5339 passed29 native
progress-snapshot tests, actual atomic catalogue generation, repository hygiene
and the unchanged default history scan (findings[]). Catalogue is Phase2/P2-19,
22completed/27pending/3partial; mandatory/progress null. Runtime/API/domain/tests/
configuration bytes are identical to the fully verified4aaf45a source; all original
runtime receipts retain that source. No hosted catalogue or application was
published. This last annotation changes only report/evidence; its final source
receives fresh catalogue/hygiene/secret validation under the protected
`deployment-records/p219-docs-r3-status.json` receipt, without relabeling the
original1005d2e proof.


## Maintainer acceptance — 2026-12-11

The maintainer explicitly accepted P2-19 carried by 22a4a51a36e7eb0e54b033233166198ce0165bc3 and assigned
P2-21 under the current plan, with subagents and load tests still deferred.
This accepts the existing verified P2-19 scope and preserves its original
4aaf45a runtime and documentation receipts. No phase acceptance, publication,
deployment or new load result is inferred.
