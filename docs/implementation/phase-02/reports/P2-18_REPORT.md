# P2-18 — Understand charts and evidence drill-down

Status: completed. Closure mode: implementer_verified; final evidence below.
Base: `3f22153`; integration branch `codex/p2-18-20-interface-integration`,
worktree `C:/Users/admin/.codex/worktrees/p21820-integration/FinCopilot`.

## Authorization, audit and coordination

The maintainer accepted P2-17/P2-27 and requested parallel development where
technically feasible. P2-18/P2-20 are the bounded selected batch, independent
consumers of approved P2-15 interfaces. Main and the original dirty checkout are
preserved. No further task, publication, deployment or load test is inferred.

Reuse current Owner/recipient APIs, exact financial producers, transaction
history/detail, P2-16/17 scope/read lifecycle and P2-27 shared presentation.
Actual gap: generic history evidence uses a window digest distinct from the
economic-contribution source revision. Add a compatible source-revision-checked
read adapter before claiming same-version chart drill-down. No migration or
financial engine change is planned; sealed schema p216_0043 remains unchanged.

Understand agent owns new understand-prefixed files, its route and the grant
summary adapter in p218-understand; Future agent owns disjoint future-prefixed
files/route in p220-future. Contract agent owns the Owner evidence adapter/DTO/tests
in the integration tree. Root serializes generated clients, navigation, reports,
manifest/catalogue and resource-intensive tests. All start at3f22153; no prior
active claim existed. Both interfaces use Impeccable and the approved design brief.

## Plan, validation and acceptance

Deliver category/merchant/income/cash-flow charts and equivalent exact tables,
qualified comparisons, same-revision contribution detail, server-paginated
history/search and source/enrichment detail. Recipient views remain grant-only.
Baseline Windows command with pinned Node:
`vitest run --root apps/web tests/navigation.test.tsx tests/presentation-mode.test.tsx tests/context-dashboard.test.tsx`:
exit0,20 tests across2 existing files (the third path matched no file). No new
feature or native integration result is claimed by this baseline.

Test F2-027/028/029/051/055, RECIP-01/02, UI-01, relevant MOD-04 and assigned story
criteria with current source-bound results. Preserve null/zero, exact currency,
revision and scope/authority races. Final commands/results and criterion mapping
pending. Rollback removes additive consumers/read adapter; no stored data changes.

## Documentation and rolling-wave assessment

Root rules, execution/documentation/planning/step policies, current phase pack,
matrix, specifications, actual dependency reports/source and roadmap inspected.
Update affected analytics/UI contracts, reports, manifest, README/ROADMAP and public
catalogue with actual behavior.19 of52 listed Phase2 steps closed; mandatory
denominator/percentage unapproved/null. Projected21 after this batch is not current
completion. Broader Phase3 authoring and load/1M tests retain maintainer deferral;
Phase4 forecasting remains separate. No phase transition or duplicate proposal.

## Initial planning handoff (historical)

Implementation/source-bound tests, financial/access checks, rendered UI and final
documentation evidence pending. Normal closure follows STEP_ACCEPTANCE_POLICY;
phase acceptance remains independent. No secrets or real customer data permitted.

## Implemented scope and criterion evidence

Reuse one canonical cashflow DTO for category/subcategory/merchant/period spending,
income sources and cash movement, exact accessible tables and keyboard charts.
Filter/tab changes isolate pending requests; no duplicate financial engine or
combined-currency sum. Comparison metrics AND contributor rows open both periods'
records with their frozen canonical source revisions and exact server-pinned
previous query/scope, including its explicit compared account inventory. Source
amounts/provenance remain separate from interpreted report contributions.
The new current Owner metric-evidence endpoint is read-only and caps requests25;
changed amount/interpretation/consent/source proof conflicts or denies. Parent
reports clear before a failed child result can expose old facts. Pending retries
cannot revive denied response objects. History/server search/keyset/detail reuse
the existing protected readers. Recipient chart/table/evidence reuse only current
eight-field projections;120+30USD stays150, duplicates once, overlap withheld.

| Criterion / stories | Actual evidence in the complete run |
|---|---|
| F2-027/028/029 | Current PG period-trend producer regression plus browser common-elapsed MTD, zero-baseline undefined relative change and partial/new-history qualification. |
| F2-051; USR-08-AC1..3, USR-15-AC1..3 | Same DTO chart/table;7 real PG metric replay scenarios including classified large Money, both period queries, changed amount/interpretation and consent; browser current/prior contributor evidence and stale409 clearing. |
| F2-055/UI-01 | Keyboard charts, focus-return evidence, focusable overflow tables, actual320/390/768/1440 and CSS200% captures. Physical Safari and native browser zoom are not claimed. |
| RECIP-01/02 | Current recipient summary/RLS PG regressions plus browser dedup150, restricted fields and revoke; no Owner source expansion. |
| USR-10-AC1..3 / USR-11-AC1..3 | Existing server-paginated history/search and source-vs-interpretation detail; current browser server search/page/direct-detail denial; current API/DB regressions preserve bank facts and rights. |
| USR-13-AC1..3 | Canonical economic/cash producers and their current PG regression reused; financing/transfer/unresolved/refunds remain qualified. P2-19 owns further review actions. |
| MOD-04 task scope | Same current financial tree in CLASSIC/MODERN, draft Save/Discard/Cancel, scope and revision failures; whole-phase capability parity remains the phase integration requirement. |

Owned implementation carriers2823dfa/d14b430/569744a/4e305a9 and API carriers
5a918d9/bbccc4a were integrated by coordinated files, with root serializing shared
contracts/navigation/inventory. Read-only agent source reviews found and corrected
the evidence passive-effect gap, comparison drafts and two-sided replay gap.
No independent phase acceptance is claimed by these step reviews.


## Final source-bound verification

Status: completed. Closure mode: implementer_verified under
[STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md), within the approved
plan and maintainer-authorized parallel batch. No unresolved decision or deviation.
Implemented/tested revision: `4f8919f5a1d1e97af3ced2f413f4fa1bd736e81b`; source digest
`70d25fe050e21fb334fe816bbc6b1c79987ebbc02d5d44a9843653bf606392bc`. The later documentation carrier does
not change runtime code; its separate validation is recorded after this section.
Machine-readable [native evidence](P2-18_20_NATIVE_EVIDENCE.json) preserves each
stage, duration, source binding and failed predecessor attempts.

| Check / exact command | Exit | Actual result |
|---|---|---|
| `python scripts/ci-check.py python` |0|1615 backend units; strict evidence guard, no backend skips; Ruff/format/Mypy, lock, repository and infrastructure gates pass. Repository168 includes its one existing platform omission; it is not a passing omitted test. |
| `python scripts/ci-check.py web` |0|389 frontend tests; lint, types, OpenAPI/client drift and production build pass. |
| `python scripts/verify-tenant-frontend.py` |0|50 actual Chromium scenarios against the owned synthetic contract preview. This is UI evidence, not real API/RLS/provider proof. |
| `python scripts/verify-tenant-identity.py` |0|Actual isolated Keycloak/OIDC/session/tenant and synthetic financial flow regression; source application images, no live configuration change. |
| `python scripts/verify-backend.py --isolated-only --task-checks --evidence-dir <owned0700>` |0|265 actual restricted PostgreSQL task cases, exact identities with no skips/substitutions; source-bound XML/receipt verified by `pytest-evidence-export.verify_saved`. DB-loss readiness503 is bounded while liveness stays200; owned resources cleaned. |
| `ci-check.verify_secret_scanner`, pinned Gitleaks `git --redact=100 --log-opts=3f22153..HEAD`, `check_repository.py` |0|Scanner controls pass; findings[]; repository hygiene pass, not a security certification. |

Environment: existing Linux test VM, pinned Python3.12/Node24.22.3/pnpm10.34.9,
nonce-owned isolated synthetic services. Frozen checkout
`/srv/fincopilot/p21820-r6-verification`; protected logs/receipts use prefix
`/srv/fincopilot/deployment-records/p21820-r6`. No credentials or raw records enter
this report. SQL/lock/pool and browser/financial request deadlines are unchanged.
The expanded future worker inventory is377, not a claim that377 worker/broker
cases ran. Workers/events/transport, domain formulas, sealed45 migration bodies
and dependency locks are byte-identical to3f22153; prior worker/recovery evidence
stays historical. No schema or recovery-state change requires a migration here.

Local initial disk exhaustion interrupted formatting of three new owned backend
files and generated client output. They were reconstructed/regenerated and tested
again; pre-interruption passes were not used for closure. Only verified ignored
old build output was removed. A later transient staging failure preserved source;
serial commits and native checks followed. Original dirty checkout is preserved.
Prior native failures remain in the evidence record; none is relabeled a
successful run. Required gates are fresh or explicitly retained after checking
unchanged relevant code and scenario inputs, as detailed in the machine-readable
record. Original receipt/source identities are preserved; retained checks are
never called reruns.

## Documentation, planning and handoff

| Trigger | Paths / action | Disposition |
|---|---|---|
| New browser interfaces | `UNDERSTAND_PRESENTATION.md`, `FUTURE_PRESENTATION.md`, presentation/liquidity contracts | Updated to actual scope and lifecycle. |
| Compatible evidence transport | Analytics API/period contract, actual OpenAPI and generated TypeScript | Same-source replay and pinned previous query documented; no new grant or formula. |
| Verified step closure | Reports, manifest, README, ROADMAP, public progress metadata | Synchronized; separate Linux catalogue validation follows. |
| Authorization/privacy/retention | Existing ADR-021/022/023/024/027 and security boundaries assessed | No new role, source right, retention, external processing or provider activation. |
| Downstream planning | Existing Phase3/Phase4 roadmap proposals | Broad Phase3 authoring and load/1M remain maintainer-deferred; no phase transition. |

Phase2 now has21 of52 listed closed steps,28pending and3partial. The numerical
mandatory denominator/progress remains unapproved/null; no50/75% mandatory
milestone is invented. Phase2 acceptance remains independent. P2-19 is the next
ordinary UI candidate and must revalidate current contracts. This bounded batch
stops here: no push, main merge, runtime rollout, hosted MODERN enablement or
new provider experiment. The live review/synthetic release is unchanged.


## Component evidence provenance for the last layout-only correction

Actual backend265, Python1615 and OIDC runs belong to `p21820-r5` at
`0ac2897001f9efd0df9ab4b17462eb2eeb11d790`. Their original receipts and logs retain that source. The final
candidate changes only `understand-dashboard.css` and the existing browser layout
assertions: API/domain/Python code, fixtures, schemas, authorization/identity
implementation and scenarios, configuration, locks and sealed migrations are
byte-identical. The final verifier checks the exact two-path diff, revalidates the
saved R5 XML/receipt against its unchanged frozen checkout and records log hashes.
Web389, browser50 (including financial tokens on one line and keyboard table
scroll), current screenshots, scanner controls and hygiene are fresh for `4f8919f5a1d1e97af3ced2f413f4fa1bd736e81b`.
These retained component results are not falsely called final-candidate reruns.


## Documentation closure verification

Documentation candidate 834d74fdafe4e7d2ad428282c8c91826bd919dce passed29 native Linux progress-snapshot
tests, actual atomic catalogue generation, repository syntax/hygiene and Gitleaks
(findings[]). Catalogue: Phase2, checkpointP2-20,21completed/28pending/3partial,
mandatory/progress null. Runtime, API/domain and all test scenario bytes match
verified source4f8919f; this final annotation changes only reports/evidence.
Native record: /srv/fincopilot/deployment-records/p21820-doc-status.json.
The final annotated catalogue receives a fresh generation/hygiene/secret check.


## Maintainer acceptance — 2026-12-11

The maintainer explicitly accepted all delivered work and requested continued
development. This records acceptance of the completed P2-18 scope carried by
913d12a, retaining the original source-bound implementation/test evidence above.
No independent Phase2 acceptance, publication, deployment or load-test result
is inferred. P2-19 is selected separately under the continuation policy.
