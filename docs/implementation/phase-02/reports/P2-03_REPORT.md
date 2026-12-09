# P2-03 — Financial metric catalog and independent golden fixtures

## Status and assignment

Status: in_progress. Explicitly assigned parallel independent P2-03 slice after
P2-01 closure; final equivalence with the separately implemented P2-02 contract
must be checked by the coordinator. No phase acceptance or deployment is implied.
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
