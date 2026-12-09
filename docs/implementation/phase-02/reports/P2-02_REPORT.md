# P2-02 — Authorized analytics scope and evidence

Status: completed; closure_mode: implementer_verified. Scope: current-authority internal analytics selection and
non-capability evidence references; no new HTTP/UI/roles/worker/provider activation.
Maintainer accepted P2-01 at81cc99ffd592f9af2b27a158ba74df024bb9d3f7 and requested
continuation with parallel agents where feasible. This explicitly bounded batch
contains P2-02 and the independent pure P2-03 catalogue/oracle slice. It is not an
unbounded task chain; source/consent and exact-money invariants remain mandatory.

## Baseline and ownership

Base81cc99ffd592f9af2b27a158ba74df024bb9d3f7, clean integration branch
codex/p2-02-03-analytics-foundation at
C:/Users/admin/.codex/worktrees/p20203-integration/FinCopilot. Original checkout
and prior worktrees preserved. P2-01 already has853 actual Linux unit/165 repository
checks, DOC-01/02/03 audit and verified Phase2/P2-01 metadata publication. Actual
P1 financial PostgreSQL/broker/restore evidence remains source-bound, not rerun yet.
Runtime remains b055940/0032 review/synthetic. Load testing remains deferred.

Root owns Python analytics service, shared harness, manifests/roadmap and native
integration. Separate agent owns new function-only migration0033; another owns
P2-02 integration tests; P2-03 agent owns only pure registry/catalogue/oracle files.
No simultaneous migration/lockfile/API-client edits. Integration is serialized.
Independent contract audit found no new maintainer decision: ADR-025 already
authorizes limited derived recipient totals and current-authority Household.

## Reconciliation and plan

Read task/test matrix F2-001–005/047/048, HH-BASE-01, RECIP-01/02; actual scope,
finance/history/attribution, tenant and consent seams; accepted ADR-014/021/022/025,
P1-26 handoff and execution/documentation/planning policies. Reuse existing
Owner-only source repositories and the exact eight-field recipient projection.
Do not use requested IDs, cached DTOs or evidence references as authorization.

P2-03 is technically independent at its pure definitions/fixtures boundary;
shared bases and contribution sign/evidence conventions are explicitly pinned
before integration. It does not execute future spending/liquidity algorithms.

P2-02 adds frozen request/selection contracts, bounded local Owner records,
re-resolved evidence and cache-validation seams. Current tenant/actor/workspaces,
accounts, basis, period, currency and authority revision enter scope/cache keys.
Every read re-resolves actual current permission/consent; key possession is not
authority. No cache store or new retention policy is added.

Existing0025 permits several grant IDs for one actual canonical contribution;
deduplication by public grant ID is insufficient. New0033 fixed definer functions
privately verify/deduplicate selected contributions through existing actual-recipient
checks and hold current authority locks through commit. Return only permitted
projection fields and separately allowed business/currency/date/merchant derived
expense totals. Conflicting derivations of the same verified contribution withhold
the affected result, never infer identity from amount/date/merchant alone.
Actual source projections remain negative expense portions; derived positive
expense magnitude is versioned and is never called cash, profit or income.

## Tests and documentation

Run deterministic DTO/reference/registry tests, actual restricted PostgreSQL
Owner/recipient/foreign/revoked/concurrency checks, migration clean/upgrade/ACL
checks and relevant existing attribution/manual/privacy regressions. Record exact
commands, source, exit codes and failures. No load, live data or hosted provider
experiment. A browser is not evidence for an internal-only function; no route changes
are planned, and actual OpenAPI/client equivalence must remain unchanged.

Create focused analytics-scope architecture documentation; update this report,
task/manifest/README/roadmap and consumer reconciliation within scope. No new ADR
or phase promotion. Next-phase3 broad authoring and Phase4 prediction remain later
planning. The current52-step denominator remains unapproved, not an invented percent.

## Migration and rollback

Reserve only p202_0033 after immutable p123_0032. New functions only: no table,
source-data rewrite or privilege expansion on private tables. Existing32 migrations
and ADR-022 list/read endpoint stay unchanged. Downgrade drops only new functions;
current callers must be removed first. Prove clean/upgrade/negative ACL before
registering a new immutable fingerprint. No deployment is authorized by this batch.

## P2-01 maintainer acceptance

The current user explicitly accepted P2-01 at81cc99f. Its existing implementer
verification and source-bound publication stay preserved; this records the supplied
acceptance without relabeling its tests or claiming Phase2 acceptance.

## Integrated implementation and actual verification ledger

Python service `analytics_scope.py` and function-only `p202_0033_analytics.py`
are integrated serially with the test/catalogue agents. New immutable migration
fingerprint was recorded only after actual clean/upgrade/recovery passed; all32
historical fingerprints/files remain unchanged. No new source table, private DML,
role, HTTP route, generated client, browser token or provider call is introduced.
Bounded Money rejects recipient sum/group overflow rather than float/clamping.

Actual native environment: existing192.168.88.57, isolated nonce-labelled synthetic
PostgreSQL/Redis/broker profiles under the shared backend-verification lock. Operator
logs/receipts stay private in `/srv/fincopilot/deployment-records`; the live review
application remains b055940/p123_0032 and is never migrated by the test harness.

| Source/check | Exact command | Exit | Actual result |
|---|---|---|---|
|024d72f first task profile|python scripts/verify-backend.py --isolated-only --task-checks --evidence-dir /srv/fincopilot/deployment-records/p20203-task-evidence-024d72f|1|18passed/1failed; test fixture passed Workspace instead of UUID to consent revoke, so no consent was revoked. Both calls fixed with `.id`; production assertions retained. |
|8447eb8 full then-current task profile|python scripts/verify-backend.py --isolated-only --task-checks --evidence-dir /srv/fincopilot/deployment-records/p20203-task-evidence-8447eb8|0|30passed/48.67s; all22 analytics cases plus7 manual-import and1 repeated-erasure regression; no skips. |
|8447eb8 migration/recovery|python scripts/verify-backend.py --isolated-only --migration-checks --evidence-dir /srv/fincopilot/deployment-records/p20203-migration-evidence-8447eb8|0|Clean/idempotence1passed/3.41s; recovery1passed/1.29s; actual protected0006 dump/restore and upgrade to0033, owner/ACL fidelity, IDs/history/nulls/exact currency and RLS checks; privacy checkpoint1passed/6.01s and actual suppress/verify restore pass. |

Both native profiles verified exact image/source and removed only their owned
containers/network. Sanitized XML/receipts bind source8447eb8 and strict identities;
checkpoint XML alone is not represented as the subsequent restore proof.
Additional explicit read/revoke fencing, SQL ACL and rollback tests are tracked
below when their actual native execution finishes. Existing performance and1M
profiles remain not_run/deferred, never implied by these bounded checks.

Retained operator failures: a first Linux quality command used an incomplete
local venv link and could not import pytest/mypy/FastAPI. It did not execute those
tests. The ignored venv now points to the existing installed dependencies with
its pyvenv configuration and library path; current checkout source is explicitly
first in PYTHONPATH. A nonexistent formatting helper was corrected to the actual
`ci-check.py:check_format`; neither problem was hidden by skipping assertions.
The earlier Windows whole-API mypy invocation exposed Linux-only OS attributes in
existing code; actual Linux mypy is required and recorded separately.

## Acceptance-case mapping

- F2-001/002 and HH-BASE-01: real Owner Personal/Business/Household selection,
  wrong-kind/other-Owner/admin/foreign-tenant/account negatives; Household remains
  existing Owner authority only. No family invitation/writer is inferred.
- F2-003/005: repeated selected workspace/account IDs normalize once, canonical
  aliases are not alternate money; Unified keeps actual owner sources/currencies
  and exposes no combined freely-spendable cash.
- F2-004, RECIP-01/02: actual Accountant gets only selected current grants and exact
  eight fields. Signed -12000/-3000 expense portions produce positive15000 USD
  expense magnitude; inaccessible/private remainder contributes nothing. Same
  verified contribution counts once; faulted conflicting proof withholds totals.
  Same-looking distinct proven identities are not heuristically collapsed.
- F2-047/048: workspace/period/actor/query-bound references and cache keys deny
  foreign scope; corrected source or changed authority invalidates saved results.
  Cache validation rereads current authorized payload instead of returning caller
  supplied cached money. Consent/grant/membership revoke/regrant cannot revive it.

No new decision or plan deviation arose. ADR-014/021/022/025 remain applied.
Owner output is explicitly `bounded_local_window`; recipient output is only
`selected_grants_only`. This is not trusted full-period coverage (P2-13), active
cache invalidation (P2-21/22), public analytics transport (P2-15), family sharing,
external bank support, tax deductibility or a future calculator.

## Documentation and downstream handoff

Created `docs/architecture/ANALYTICS_SCOPE_AND_EVIDENCE.md`; coordinated the P2-03
catalogue/golden sign/basis/evidence boundary. Updated README, task specs/reports,
manifest, Phase2 reconciliation/README, roadmap/public description and pytest
operations harness notes. Existing ADRs, security/retention requirements, source
facts, OpenAPI/client, environment/deployment configuration need no semantic change.
No new retention or evidence expiry policy is inferred from non-capability IDs.

P2-04 receives the current-authority selection/ref contract; P2-13 must establish
complete period coverage. P2-15 and P2-21/22 must revalidate through this seam for
every future delivery and implement their full assigned transport/lifecycle checks.
Rollback removes callers first, then drops only the new0033 functions, preserving
all source data and0032 behavior. No app deployment, Actions run or next task starts
in this bounded two-step batch. Phase3 broad authoring stays deferred; Phase4's
missing detailed prediction pack remains PLAN-04-001. No50/75-percent milestone is
claimed from an unapproved mandatory denominator.

### Linux quality and independent review

At84524f1017737937232d9f786ed2e43b8b27f813, full units889pass/65.47s, repository
165tests/3.459s (one Windows-only omission), mypy145files, OpenAPI equivalence and
Ruff lint all exit0. New service/domain bytes remain identical in subsequent
race/ACL/harness commits. First full formatting check reported pre-existing
`scripts/review-source.py` formatting; reformatted only that helper and proved AST
equivalence. Whole repository format/hygiene then exit0 atd949a1c; no baseline
exception or threshold was widened.

Independent SQL agent reviewed Python scope/evidence/cache service; catalogue
agent reviewed SQL/Python and actual race proof; test agent reviewed catalogue
vectors. No confirmed product defect found. One confirmed harness-test defect
was repaired: negative strict collection fixtures retained7/9 counters after the
profile expanded, so they rejected counters before testing collection identity.
Counters now reflect actual fixture size, preserving missing/extra/substituted/
skipped negatives. Roundtrip inventory normalizes PostgreSQL's comma-space type
separator only; all historical function definition/security/owner/ACL hashes are
compared after downgrade/upgrade. This does not claim a whole-DB payload checksum.

Actual Linux CLI negatives (migration-checks withoutisolated, combinedtaskand
migrationflags) each exit2 before Docker. Windows cannot import Linux-onlyfcntl;
no Windows run is represented as native validation. An initial extended native
invocation was rejected because the operator parent itself held the sharedlock;
its empty evidence directory is not passing evidence. The harness now owns its
lock, with staging serialized before execution. No lock guard was weakened.

## Final verified closure

Implemented/tested integration revision: `d949a1ce9e4b4fc9ea53d8ad63fa9e2830882b3c`.
Final expanded native command:
`python scripts/verify-backend.py --isolated-only --task-checks --evidence-dir /srv/fincopilot/deployment-records/p20203-task-evidence-d949a1c-rerun`
exited0: **35passed/53.43s, zero skips**. All22 scope cases, two actual concurrent
read/revoke fences, two restricted SQL ACL cases, one0033→0032→0033 roundtrip and
all8 existing manual/privacy regressions executed. The strict source-bound receipt
and sanitized XML are retained in that exact private evidence directory.

Roundtrip preserves all app table schemas/counts/owners/RLS and prior function
definitions/security/config/ACL/owners, verifies the nonempty synthetic bank fact
and revalidates the prior authorized cache result after restore. It removes only
0033's two functions. This is not a full data-payload checksum or a load test.

Repository165tests (one Windows-only omission), full format and hygiene/syntax
also exited0 atd949a1c. Production Python/SQL/catalogue bytes match actual full
889-unit/145-file-type run84524f1 and real clean/recovery/privacy-restore run8447eb8;
new race/rollback tests have actual execution atd949a1c, not inherited evidence.
API schema remains equivalent and all old32 migrations remain byte-identical.

No unresolved scope/security/financial decision or departure remains. Both steps
conform to accepted ADR024/025/026 and the explicit bounded parallel request.
They close under `STEP_ACCEPTANCE_POLICY.md` as implementer_verified, not human
or independent phase acceptance. Phase2 stays in_progress; only3 of52 listed steps
are closed, mandatory denominator/percentage unknown. All49 later tasks stay
pending. Further load, hosted provider, production, commercial/privacy/security
follow-ups retain the accepted Phase1 owners/conditions. No new infrastructure,
Actions, push/main merge, app deployment or automatic P2-04 execution is claimed.

### Final metadata regression adaptation

The first Windows metadata/scoped run after recording completion had80passes,
three failures and14 Linux-publisher omissions: two tests retained P2-01/P2-02
pre-completion assumptions; the third requires Linuxfcntl. Updated the first to
verify the actual configured checkpoint is completed/accepted and the second to
construct an explicitly unaccepted fixture. No production guard was changed.
Final Linux rerun below is required; Windows omissions are not passing evidence.

## Final metadata verification and publication receipt

At source49550adecbe2175448bfbe8b476ee9340ee92aef, final Linux commands all exit0:
full backend units889passed/66.11s; repository165tests/3.189s (one Windows-only
omission); whole format194files, hygiene/syntax and actual OpenAPI equivalence.
Gitleaks scanned18 new commits in81cc99f..HEAD with100%redaction and no leaks;
private log/report retained underp20203-secrets-49550ad. This is a secret scan,
not a claim that pre-existing runtime vulnerability follow-ups are resolved.
Existing32 migration fingerprints remain unchanged; additive0033 is the33rd.

Roadmap metadata-only publication succeeded at2026-12-09T02:05:12.383816Z
(December8,21:05 America/New_York), source49550ad; SHA256
`df13bcd7c983f91445a9d5196efa7652a0871915dd354f4123f67e50611ccdef`.
Previous source58d253e; only P2-02/P2-03 accepted metadata advanced. Current
Phase2/checkpointP2-03,3 closed/52 listed,49pending; mandatory/progress remain null.
Actual deployed parser and normal reader accepted the frozen snapshot, stale=false;
canonical HTTPS `/roadmap/` returned200. All six container identities/images/start
 times and runtime release/deployment markers remained unchanged. Application
continues b055940/p123_0032 review/synthetic; this does not deploy0033 or new code.

Protected publication receipt:
`/srv/fincopilot/deployment-records/p20203-step-metadata-49550ade-publication/receipt.json`.
A root-owned frozen stdlib publisher enforced source ancestry, prior acceptance,
exact two-step advancement and runtime identity guards, with previous-pair rollback
on any failure. No Actions, source push/main merge, app rollout or load profile was
run by this invocation. Further work requires the next invocation; technically
independent candidates include P2-04 economic relationship state and P2-13 trusted
history coverage, which must precede complete/comparative analytics claims.
