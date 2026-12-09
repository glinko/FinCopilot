# P2-07 — Spending and category analytics

## Status and review
Status: completed; closure_mode: implementer_verified. Verified implementation/test revision: 15067dbaee2cad72c6e3c51b11a2895ba763e8b6. Bounded parallel batch P2-06/P2-07 explicitly authorized by the maintainer's continuation with parallel tasks when technically possible. Normal step closure uses STEP_ACCEPTANCE_POLICY only after current evidence; no phase acceptance implied.

## Git and environment
Base bcd8839725cc75cd07a9d93614cdfdfc3b370340, branch codex/p2-06-07-economic-spending, isolated C:/Users/admin/.codex/worktrees/p20607-integration/FinCopilot. Original dirty C:/Users/admin/FinCopilot untouched. Main ccbeb12, live application b055940/schema0032 review/synthetic unchanged. Root baseline actual Windows Python3.12 explicit current PYTHONPATH: metric_catalog, transfer_matching_invariants, economic_relationship_contracts 88passed/2.51s exit0. Independent tests baseline 88passed/4.25s exit0. No current-batch PostgreSQL evidence yet.

## Pre-implementation audit
Read applicable AGENTS, execution/step/advisory/documentation/planning policies, CR-0001 closure, vision/roadmap, phase2 specification and reconciliation, assigned specifications/matrix and P204/P205/P213 reports and accepted scope/taxonomy/attribution/privacy contracts. Reuse canonical Money, currentOwner, actual source snapshots and protected classifications, P204 relationship CAS/history/capacity, P205 per-leg settlement semantics, P202 restricted eight-field recipient and P213 actual history evidence. Compatible additions only; no new source store, issuer, role, consent purpose, transport, provider, UI or implicit freshness SLA.

## Continuation / coordination
Root owns migration0037, both backend input/services, readiness producer seam, shared docs/manifest/harness and only native SSH operator. Pure P206 agent owns only economic_contributions.py in p206-contribution-domain; pure P207 agent owns only spending_analytics.py in p207-spending-domain; independent test agent owns four NEW unit/PG test files in p20607-independent-tests. All pinned to same base, serialize integration. Cross-review after source pin. No concurrent migration/shared-doc/lock/client edits.

## Implementation plan and scope
Pin pure typed contribution API before independent consumer implementation. Separate current-period contributions from existing selected relationship proof outside period; never broaden account/workspace/consent rights. Signed exact parts reconcile to source; manual current decisions are not duplicated by matching; partial remainder unresolved; stale/candidate links never become confirmed proof. No category inheritance from a hidden original. Bounded current collector, explicit versioned refund lookback, no automatic confirmation. P207 consumes these results, uses actual allocations without prorating ambiguous portions, exact currency groups/median, and source-bound current history readiness. Unknown/partial is not complete or zero. Restricted recipient reuses current granted-only projection, never source expansion.

## Contracts, migrations and rollback / forward-fix
New0037 additive scoped helpers/index only; preserve all36 applied migrations byte-for-byte. No persistent contribution/cache state or backfill. Conditional optional-worker revocation compatible clean DB. Supported downgrade removes only0037 objects; protected upgrade/privacy restore revalidated. Freeze fingerprint only after actual checks. SQL/process deadlines unchanged.

## Test evidence and acceptance
Pending new independent literal/negative/concurrency tests, actual isolated restricted PostgreSQL plus existing worker/broker regression, clean/upgrade/privacy restore, units/types/repository/format/hygiene/OpenAPI and secret checks. Never report collection as execution or skip as pass. Load/1M remains explicitly deferred on existing weak hardware. Record actual commands/source/exits and retain failed trials.

## Documentation impact assessment
Create focused ECONOMIC_CONTRIBUTIONS/SPENDING_ANALYTICS architecture contracts and reports; update existing readiness/economic/scope docs, task manifest/README/ROADMAP/reconciliation and actual public metadata/evidence inventory. Review security/access/retention docs: no new rights, data fields, duration or external flow. OpenAPI/client unchanged if internal-only plan holds. No speculative documentation module or material policy change.

## Rolling-wave planning assessment
Phase2 actual6 verified steps of52 listed at entry; mandatory denominator/percentage unapproved. Projected8 if both complete is not current acceptance. No50/75milestone asserted. Preserve Phase3 broad-authoring deferral, Phase4 proposal and outstanding provider/commercial/privacy/P0-security/load follow-ups. No future phase execution.

## Handoff / stop
Stop after this bounded pair, actual decision/blocker or phase gate. No push, main merge, Actions, app deployment, infrastructure or provider activation in this invocation. Existing automatic metadata-only roadmap refresh authorization applies after verified closure; preserve runtime/release markers and snapshot prior acceptances. Final results pending.

## Integrated checkpoint before native consumer checks

P206 pure source3465836/613d108 integrated93f1873/f5f492e; P2071833157 integrated
3d654a9. Independent29economic+24spending tests integratedc1a3be6/e5f6a59;
actual combined with existing readiness81passed/0.77s, repeated81passed/0.52s
exit0. Root3new/changed service/readiness files targeted mypy passed after fixing
Pydantic Literal constructor typing and redundant cast; full Windows mypy has
26POSIX-onlyerrors in5existingfiles,161fileschecked, exit1. Actual Linux remains
required, not substituted with a platform flag. Hygiene923textfiles passed; Ruff
all backend/domain/tests passed. No current PG consumer pass is claimed here.

Cross-review found and repaired actual edges: nonrefund paired proof must use
requested current-period IDs (only refund has selected out-of-period exception);
explicit matched refund portions may be smaller than a credit; unknown-purpose
activity must remain visible under selected target filters; current personal
purpose without allocations is valid rather than requiring fabricated rows;
pending purpose filters preserve actual personal/current allocation amounts and
explicit unknown-target reasons. Two initial independent economic tests exposed
capacity rejection and an impossible unknown one-sided financing fixture; capacity
now rejects malformed proof, and the fixture uses actual supported paired evidence
while retaining the unknown one-sided negative. First spending run20passed/2failed
found unrelated basis/currency proof handling; fixed without weakening assertions.
Pure pending patch initially failed mypy tuple-shape inference in its owner lane,
then corrected629acbe; root current2files mypy passed. Failed trials are retained.

Root inspects actual closed scopes/ACL/current consent/canonical/proof and no
additional confirmed defect remains in static cross-review; this is not independent
phase acceptance or real database evidence. New8PG cases collected only. Source
migration trialc99404a runs on existing native isolated resources while remaining
Owner/recipient scenarios are independently authored. Earlier36migration bytes
remain untouched. No load or hosted customer/provider readiness claim.

## First native migration trial and final producer pin

Atc99404aae4eca250456227152afec43c34384e8f actual existing Linux Python3.12.3,
verify-backend.py --isolated-only --migration-checks exited0: clean1/3.34s,
protected0006restore/current0037upgrade1/1.92s, privacy checkpoint1/5.25s plus
actual suppress/verify restore and sanitized outage503/liveness200. Source-bound
private migration receipts/logs are under /srv/fincopilot/deployment-records/
p20607-migration-evidence-c99404a and p20607-migration-c99404a.log. This is a trial
before later consumer/purpose fixes; final complete source must be revalidated.
Test resources are nonce-owned, synthetic, existing configured dev VM only.
Read-only resource discovery:5925MiB total,4375MiB available,6150MiB free disk;
operatorPython3.12.3, pinned imagePython3.12.16. No sizing change or load claim.

Final static review additionally reproduced an actual legacy writer allowing
confirmed purpose inconsistent with finalized allocation purposes/selected target
kind. Shared pure purpose_current now enforces current purpose agreement; P207
withholds economic-purpose assignment for contradiction while account/source
facts remain unchanged. Root P213 reuses the SAME predicate, not a second money
engine or fictitious allocated flag. Selected target context type is checked only
through already authorized current Owner workspace metadata; no hidden target
lookups/grants. New independent real-writer negative covers this normalization.
A new target_kinds type annotation initially failed targeted mypy; corrected to
explicit dict[UUID,str], then2files passed. Current5changed/new producer files
mypy pass; backend/domain/test Ruff pass, targeted81unit/0.70s pass. Remaining
native consumer regression, final unit additions and receipt verification pending.

## Final pre-native freeze

Independent final new unit set62passed/0.59s; cross-review re-execution62/0.57s.
Root current combined readiness/economic/spending90passed/0.67s. Actual22newPG
identities collected (10economic,9Owner spending including two legacy parameters,
3actualrecipient) in0.84s; collection is NOT execution. Static exact evidence
inventory now requires112task /224worker-broker identities; no skips/thresholds
relaxed. Validator16+evidence-export12repository tests passed. All36sealed
migrations compared byte-for-byte to acceptedbcd8839 and fingerprints, passed.
Hygiene926textfiles and backend/domain/test Ruff passed; producer5files mypy passed.

The final new empty-needs_review pure test first failed61pass/1fail because its
unfiltered E oracle incorrectly expected a targeted-view zero. Corrected BOTH
approved views: unfiltered known expense stays exactly1000 in UNKNOWN purpose,
no personal attribution/complete total; selected Personal target view has gross0
and unresolved1000. No source or assertion threshold was changed to hide this;
052c929 now verifies both contracts. This is a missing-filter oracle correction,
not a product regression or a new broad financial semantics decision.

All producer/test ownership lanes frozen after source-bound static review with no
remaining confirmed issue. Full native current-source check is next; task status
stays in_progress until actual evidence and documentation close. Existing load,
provider/commercial/P0security and phase-review boundaries remain unchanged.

## First complete native consumer trial — retained failure

Source4816d26c5eb1c7f190134da7b591411426707419 on actual Linux:
verify-backend.py --isolated-only --migration-checks exited0: clean1/3.15s,
protected0006upgrade1/1.42s, privacy checkpoint1/4.93s plus real suppress/verify
restore and outage checks. verify-workers.py --task-checks exited1:223passed,
1failed in400.55s, no accepted strict worker receipt. Python/OpenAPI/scanner
stages did not run after this failure. Private log p20607-worker-4816d26.log
and migration source-bound evidence retained, never relabeled successful.

Only failed case: unknown_owner_related_and_unselected_original expected an
EMPTY refund-candidate list. After the approved explicit partial-credit policy,
a selected posted -800 debit is a valid REVIEW-ONLY partial candidate for the
+3000 credit, independent of the unselected -10000 purchase. Static trace plus
actual nonempty result exposed the obsolete magnitude assumption; it did not
prove a hidden source grant. Corrected875ad26 now asserts the EXACT visible UUID,
selected account, -800Money, refund target, no auto-confirmation/header, no hidden
purchase/account IDs, stable cursor, unchanged unresolved contributions,
hidden-proposal denial and unchanged bank hash. No product code, access/financial
assertion, threshold or timeout changes. One early test edit selected the wrong
identical assertion, Ruff detected undefined names, corrected before integration.
Ruff/10case collection pass; full actual native current-source rerun required.

## Final native verification and closure

All selected current-source checks actually passed at
15067dbaee2cad72c6e3c51b11a2895ba763e8b6, native Linux operatorPython3.12.3,
locked testimagePython3.12.16, existing dev VM only. Root5producer files and
independent cases conform to the approved current task plan. No unresolved
material question/deviation remains. Closure uses STEP_ACCEPTANCE_POLICY;
this is implementer_verified, not independent Phase2 acceptance.

An initial SAME15067 migration attempt passed clean1/3.21s then failed between
profiles with the existing sanitized 'Local command unavailable or timed out'
message. No failed SQL assertion or exact host-command identity was retained.
Read-only resource discovery showed4375MiB available/6108MiB disk free/load0.28;
no hardware root cause is claimed. One bounded retry with private closed action/
elapsed diagnostics, SAME source and UNCHANGED command/SQL deadlines passed.
No harness/product source or infrastructure settings were modified for the retry.
Failed attempt p20607-migration-15067db.log is retained; do not call it passed.
If this preparation failure recurs, retain action timers for its actual cause.

| Check | Exact command / artifact | Exit | Actual result |
|---|---|---|---|
| Migration/recovery | scripts/verify-backend.py --isolated-only --migration-checks --evidence-dir <private> | 0 | clean1/2.83s; protected0006restore/current0037upgrade1/1.75s; privacy checkpoint1/5.64s plus actual suppress/verify restore and outage503/liveness200 |
| Current PG/broker | scripts/verify-workers.py --task-checks --evidence-dir <private> | 0 | 224passed/393.79s, ZERO skipped; includes all22new economic/Owner/recipient cases and prior202 |
| Units | scripts/ci-check.py python (pytest -q tests/backend/unit --junitxml=artifacts/ci-unit.xml) | 0 | 1091passed/67.50s, ZERO skipped; includes62independent new unit cases |
| Types/style | same actual Linux python pipeline | 0 | mypy161files; Ruff; format226files plus94unchanged legacy; immutable36migrations |
| Repository/infra | same pipeline unittest discoveries | 0 | 167repository/14.352s (ONE existing Windows-only omission),22bootstrap/0.010s,26infrastructure/0.426s; no mandatory backend/broker omission |
| API compatibility | scripts/export-openapi.py --check | 0 | actual OpenAPI equivalent; no new route or generated-client change |
| Scanner self-test | ci-check.verify_secret_scanner(existing checksum-installed gitleaks) | 0 | public hash allowed, adjacent generic key and synthetic canary rejected |
| Secret diff | gitleaks git --redact=100 --no-banner --log-opts=bcd8839..15067db --report-format=json --report-path=<private> | 0 | zero findings; thresholds/configuration unchanged; not a CVE certification |

Private records: /srv/fincopilot/deployment-records/p20607-{migration,worker,
python-quality,openapi,scanner-self-test,secrets}-15067db-r1.log;
corresponding migration-evidence,worker-evidence,unit-evidence-15067db-r1.
Retained sanitized XML/receipts were independently verify_saved checked at clean
EXACT15067 HEAD BEFORE any closure metadata edit. Strict counts1091/224/1/1/1,
zero omissions, validatorSHA256
bd6c41f1677086590319dac345f5b811405ccd1d14daa7e7518b851524dbb116.
No receipt rewritten/reused from a failed or older source. Native artifact and
source identity, installed worker/module hashes and exact testcase sets pass.

## Acceptance evidence

| Criterion | Actual evidence |
|---|---|
| F2-006 assigned spending golden | actual ten-record source fixture: gross135000/refunds20000/net115000; source context and economic-purpose axes reconcile independently, no transfer/loan/card-settlement duplication |
| F2-014/F2-015 | actual later-month return yields gross0/refunds20000/net-20000 in its confirmed category; prior purchase/source dates/hash unchanged |
| F2-020 | real7000business/3000personal split conserves10000; unique transaction and real allocation counts; no guessed proration for mixed economic slices |
| F2-021 | actual enrichment commit after current manual category preserves confirmed equipment category and1000spending; source hash unchanged |
| F2-022 | actual unknown-purpose/unresolved and legacy purpose/target contradictions remain explicit; pending current personal retains500separate without posted spending; stale/candidate meaning is not promoted |
| F2-023 | actual USD/EUR groups remain separate; EUR9007199254740993 exact string minor units; independent overflow rejects without clipping/floats |
| RECIP-01 | actual granted120+30USD totals150USD, duplicate delivery once; exact eight-field items and allowed merchant/date/business/currency groups, no original amount/account/category/remainder |
| RECIP-02 | actual guarded derived-overlap fault withholds totals; current revoke denies old selection, independent30USDgrant remains; Owner cannot impersonate recipient |
| Actual completeness | two real Mock acquisition runs/current manual personal proof + explicit fixture-only profile give complete118500 only inside verifiedDAY for A/E; unconfigured/wider history stays qualified/withheld, no caller complete flag |

## Documentation and rolling-wave closure

Required documentation gate passed: new ECONOMIC_CONTRIBUTIONS/SPENDING_ANALYTICS,
updated economic/readiness contracts, README, task reports/manifest, ROADMAP,
Phase2README/reconciliation and public progress. Review of access/threat/data
classification/consent/retention/provider docs finds no new right, role, consent
purpose, retention duration, persistent derivative, external destination or
provider capability. Existing privacy export/erase/restore controls are reused;
OpenAPI/client unchanged. All36old migrations unchanged; new0037fingerprint sealed
only after successful actual checks. No accepted ADR or policy superseded.

Both assigned steps close; Phase2 remains in_progress:8verified of52listed,
44pending, unapproved mandatory denominator/percentage stays null. No50/75%or
phase acceptance is inferred. Existing Phase3 broad-authoring deferral, early
access/operations handoff and Phase4 proposal remain unchanged. No more planning
pack or unrelated legacy writer/security refactor is introduced.

Handoff: P208 can consume typed signed financing/income/transfer/refund/unresolved
parts and literal eligible cash, preserving current source/authority and separate
currency/ownership. P209/P210 and API/UI/cache/derived-data consumers keep their
own scope and reauthorization; observed subsets/recipients never become complete
bank history. Saved reports are not grants. Unsupported automatic economic-link
issuer, operational age configuration, provider/commercial/privacy/P0security
follow-ups and explicitly deferred load/1M testing retain their existing owners.
Index EXPLAIN is tiny-fixture capability evidence, not latency/load proof.

Original dirty checkout remains untouched; no push/main merge/Actions, app rollout,
live financial/provider processing or infrastructure change. Application remains
b055940/schema0032 review/synthetic. Stop after this bounded two-step batch.
Metadata-only roadmap refresh follows under its existing authorization, with
actual publication receipt to be appended separately.

## Final metadata checks and actual roadmap publication

Metadata0a9da0ccfefd8a75562b6d9df0d3a8dbdfe434d8 changes ONLY the nine scoped
documentation/public-projection/manifest/new0037-fingerprint files after actual
tested15067db. API/domain/migrations/test/harness bytes remain unchanged.
Final actual Linux checks all exit0:167repository/10.058s (one existing Windows-only
omission),29progressunits/8.17s,225formatfiles+94unchanged legacy,926-file hygiene,
OpenAPI equivalence, redacted incremental Gitleaks zero findings and committed
snapshot generation. Prior acceptances and the existing CR list preserved exactly.

Published2026-12-09T14:08:42.434968+00:00 (Dec9,09:08 America/New_York).
SnapshotSHA256c5fc4b62e0389cbc38fec2927c1e4bf2a87e2756a72f7032aecb631ba66d823d.
Private actual receipt:
/srv/fincopilot/deployment-records/p20607-step-metadata-0a9da0cc-publication/receipt.json.
Previous84077c4e; ONLY P2-06/P2-07 advance, tied to actual15067db. Deployed API
parser and actualread_snapshot report Phase2/checkpointP2-07,8closed of52listed,
mandatory/progress null, stale=false; canonical HTTPS200. P0/P1 and all other P2
acceptances unchanged. All six runtime container identities/images/start times/
healthy states and release/deployment marker bytes unchanged; applicationb055940/
schema0032 review/synthetic. No application rollout, Actions, push or main merge.
The publication is metadata only, not proof of new deployed financial processing.

Root handoff: codex/p2-06-07-economic-spending in isolated
C:/Users/admin/.codex/worktrees/p20607-integration/FinCopilot. Stop after this
verified bounded pair; next invocation may select P2-08 under current contracts.
