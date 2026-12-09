# P2-03 — Financial metric catalog and independent golden fixtures

## Status and assignment

Status: completed; closure_mode: implementer_verified. Explicitly assigned parallel independent P2-03 slice after
P2-01 closure; final equivalence with the separately implemented P2-02 contract
was checked by the coordinator in the integrated evidence below. No phase acceptance or deployment is implied.
Base81cc99ffd592f9af2b27a158ba74df024bb9d3f7, clean isolated worktree
`C:/Users/admin/.codex/worktrees/p203-catalog/FinCopilot`, branch
`codex/p2-03-metric-catalog`. Original/older cleanup worktrees are preserved.

## Pre-implementation audit and plan

Read effective AGENTS0.5 and step/advisory amendments, execution, documentation
and planning protocols, P2-03, Phase2§§2.5/2.8/2.13/2.21.1, the assigned test
matrix and accepted ADR024/025/026. P2-01 is verified at9aca5c8; P2-02 executes
independently and does not yet establish final interface equivalence. Existing
Money/SourceFacts provide bounded integer amounts, string JSON, exact source
normalization and date-only fields; reuse them without another monetary engine.

Create only the required architecture catalog, a pure immutable definition
registry, independently stored synthetic golden JSON and focused unit tests.
Pin the20 phase metric IDs and separate authorized recipient contribution
definition. Define inclusion/exclusion, basis/sign/status/date/currency/scope,
required source/decision/authority evidence and future consumer ownership. These
are definitions and fixture oracles, not implemented P2-07/P2-12 calculators,
authorization, persistence, coverage producer or freshness thresholds.

Recipient values retain signed exact eight-field negative expense allocations,
per currently verified business/currency; display is their positive magnitude,
with raw signed evidence preserved. Root checked the actual0025 expense-only<0
grant fence and pinned `granted_business_expenses`, version1, runtime reference
`granted_business_expenses_v1`. No positive grant, source account/category/balance
expansion or income/profit/cash claim is introduced. Main liquidity excludes every future
inflow and requires reliable available cash; unknown remains null/not_ready.
ADR024/025 resolved these decisions; no new financial policy is introduced.
Coordinate reporting-basis labels and recipient contract with root before closure.

## Baseline and validation

Owned Python uses `C:/Users/admin/FinCopilot/.venv/Scripts/python.exe` with
`apps/api/src` and `packages/financial-domain/src` first on sys.path.
Baseline `pytest -q tests/backend/unit/test_financial_domain.py tests/backend/unit/test_normalization.py`:
98passed/3.03s, exit0. Python3.12.13. No SSH, native/load/provider, SDK/API,
schema, broker, external service or deployment operation is run by this lane.

## Documentation impact and rollback

| Trigger | Document | Action | Status |
|---|---|---|---|
| Required metric semantics/golden definitions | docs/architecture/FINANCIAL_METRIC_CATALOG.md | create | done for owned slice |
| Assigned task evidence/handoff | this report | create | current; final integration pending |
| No API/storage/access change | API/client/security/retention/migration docs | no_change | assessed; existing boundaries retained |
| Shared task coordination | manifest/roadmap | root-owned | serial integration |

Rollback removes only additive definitions/tests/docs; no source data or applied
migration changes. Future consumers must use current P2-02 scope/evidence and
P2-13 metric-specific coverage rules; fixture booleans never confer authority.

## Rolling-wave planning and handoff

At the assigned source P2-01 is the sole completed task in the52-step manifest.
This slice's closure would add one only after verified integration; concurrent
P2-02 results are separate. ROADMAP retains an unapproved mandatory denominator;
no percentage or50%/75% milestone is asserted from52 listed tasks.
Phase3 broader authoring remains deferred under the maintainer's current
sequencing; accepted ADR024 Phase4 predictive boundary and ADR025 later access/
operations stages remain intact. No Phase3/4 implementation or new task is added.
P2-07/08 consume the metric definitions; P2-11/12 consume occurrence/liquidity
vectors and implement their complete algorithms later; P2-13 supplies coverage
policy; P2-15/24 verify actual API/UI/integrated results. P2-52 stays independent.

## Implemented source and actual checks

Five additive owned files: architecture catalog, pure `metric_catalog.py`,
`test_metric_catalog.py`, independently stored `phase2_metric_golden_v1.json`
and this report. All20 phase metric IDs plus the separately approved recipient
definition pin basis, input/date/status/sign/currency/scope, required revision/
authority evidence, inclusions/exclusions and future consumer task. Immutable
registry lookup rejects unknown IDs/bases; the date-only helper rejects datetime
coercion and invalid half-open periods. Existing Money and source models remain
unchanged. The registry stores requirements; it grants no authority and performs
no provider, repository, API, calculator or persistence operation.

The independent JSON stores literal expected inputs/results for the ten-record
phase ledger, alternate account/purpose axes, per-owner snapshots, USD/EUR,
large exact amounts, date boundaries, refund-only negative net spending,
unresolved/pending/removed identities, recurring states, restricted recipients
and primary/conditional liquidity reference traces. Tests reconcile independent
arithmetic and actual Money/date/registry behavior. They do not establish future
P2-07/08/12 outputs or authorization/coverage from synthetic flags.

| Case / check | Actual command (owned sys.path prefix above) | Exit | Result |
|---|---|---|---|
| Initial new contracts | pytest -q tests/backend/unit/test_metric_catalog.py |0|13pass/0.25s |
| Final F2-006/023/026/052 +MET-01 scoped to definitions/reference, and existing money/normalization | pytest -q tests/backend/unit/test_metric_catalog.py tests/backend/unit/test_financial_domain.py tests/backend/unit/test_normalization.py |0|112pass/2.06s, including14new cases |
| Type validation | python -m mypy --platform linux packages/financial-domain/src |0|10source files pass |
| Style | python -m ruff check plus format --check on the new source/test modules |0|no errors;2already formatted |
| Patch integrity | git diff --check |0|pass |
| Real P2-02 contract equivalence | coordinator integrated check |not_run|pending; no local substitute claimed |
| PostgreSQL/broker/browser/provider/load/Actions/deploy | not invoked |not_run|no persistence/API/identity/provider change in this pure slice |

One intermediate local run after adding refund-only coverage had111pass/1failure
(NameError): three recipient assertions were accidentally inserted into the new
refund test. They were restored to their recipient test; final112pass retains
every assertion and unchanged financial expectations. Initial Ruff also caught
the misplaced names. No failure is rewritten as a passing run.

## Financial/security review and remaining handoff

No float money, implicit FX, source mutation, additional financial grant, hidden
recipient field, new freshness age, current-only liquidity fallback or expected
income in the main estimate is introduced. Known zero and unknown remain
distinct. Source-current/decision/source-generation/evidence requirements remain
explicit; private canonical contribution identity is not exposed in recipient
projections. Identical visible data with distinct proven IDs remains distinct;
same-key conflict/revocation vectors require withholding/denial. Their actual
database enforcement belongs to P2-02's independently executed evidence.

No migrations/API/SDK/lockfiles/shared P2-02 files or coordination artifacts were
edited. No data migration or rollback recovery is required for additive pure
definitions. Required owned documentation is present. Final source integration
must revalidate four basis literals and recipient metric/version/sign/overlap
contract against actual P2-02 before the coordinator records step completion.
Status remains in_progress until that check; this lane does not self-accept the
phase or start another task. No unresolved new semantic question remains after
the coordinator's actual grant/sign pin.

## Coordinator integration evidence

Base81cc99ffd592f9af2b27a158ba74df024bb9d3f7; integration branch
`codex/p2-02-03-analytics-foundation`. Root integrated owned catalogue8d9fb27 as
a4af1b2, with P2-02 function-only scope work and separately written tests. No shared
migration/domain file was edited concurrently. The user authorized parallel steps
where feasible; the bounded batch stops after P2-02/03, not Phase2 as a whole.

Actual current-contract inspection confirms Owner request bases account_activity,
economic_purpose,cash_movement plus separately restricted recipient_contribution;
the registry has exactly these four. `granted_business_expenses` version1 resolves
to actual SQL metric `granted_business_expenses_v1`. Actual restricted PostgreSQL
at8447eb8 passed all22 analytics cases (30 with existing regressions), including
-12000/-3000 current selected expense portions =>15000 positive magnitude,
duplicate contribution once, hidden/private remainder excluded and stale authority
denied. This proves the delivered P2-02 boundary, not future calculator outputs.

On existing Linux host at84524f1017737937232d9f786ed2e43b8b27f813:
`python -m pytest -q tests/backend/unit` => exit0,889passed/65.47s including all14
catalogue cases; `python -m mypy apps/api/src packages/financial-domain/src` =>
exit0,145source files; `python scripts/export-openapi.py --check` => exit0;
Ruff check API/domain/backend => exit0. New pure catalogue/test/JSON bytes are
unchanged since that actual full run. Existing32 historical migrations and APIs
are preserved; this slice itself has no migration or transport.

Independent test agent manually reconciled literal golden arithmetic and source
metric definitions without changing catalogue files: no confirmed defect found.
The SQL/contract agent independently reviewed P2-02 runtime integration; its
restricted field/sign/current-authority behavior is compatible with these definitions.
These are agent reviews, not invented maintainer or independent phase acceptance.

F2-006 and MET-01 map to complete immutable registry + literal historical/reference
arithmetic; F2-023 to separate USD/EUR groups; F2-026 to date-only half-open periods
without timezone coercion; F2-052 to string Money above2^53 and explicit bounded
overflow. Pending/removed/unresolved, refunds and primary/conditional future traces
pin later acceptance oracles without claiming P2-04–12 algorithms exist. No float,
implicit FX, current-only liquidity fallback, expected-income primary estimate or
source fact mutation is introduced.

Documentation actions: create catalogue and golden fixture; update this report,
P2-03 spec, manifest, README, Phase2 reconciliation, ROADMAP and public metadata
serially with root. Scope architecture links the delivered definition contract.
Security/privacy/retention/provider/SDK/OpenAPI/lockfiles need no semantic update.
Future P2-07/08/11/12 consumers must independently implement their full algorithms
and revalidate actual scope/evidence/coverage; no production or hosted claim follows
from fixture flags. Broader Phase3 authoring and PLAN-04-001 stay deferred; no
50/75-percent milestone or approved mandatory denominator is inferred.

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
