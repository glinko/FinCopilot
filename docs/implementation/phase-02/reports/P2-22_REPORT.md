# P2-22 — Privacy lifecycle and derived-data security

Status: completed. Closure mode: implementer_verified under
[STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md), after explicit P2-22
assignment and P2-21 maintainer acceptance. No unresolved current-scope decision.
Implemented and fully tested source: `b563599b2429b54004f91a53c005213e16e460a8` (schema p222_0051).
Current source passes 1,741 Python units, 509 frontend tests and 467 restricted
PostgreSQL/RabbitMQ scenarios, migrations/upgrade/recovery/protected restore,
actual OIDC/customer withdrawal and full frontend browser checks. Strict receipts
and actual stage/log hashes: [P2-22_EVIDENCE.json](P2-22_EVIDENCE.json).
Initial failures and diagnostic-only results remain historical below.

Base: 143c7c805185eaa1e0635d20f30cb30a043338a1; branch
codex/p2-22-privacy-lifecycle, worktree
C:/Users/admin/.codex/worktrees/p222-privacy/FinCopilot. Final documentation,
progress/manifest and two new migration seals are later metadata-only changes;
they do not replace the implemented/tested source above. Original checkout,
prior worktrees and accepted receipts are preserved. Load/1M remains deferred.
No push, merge, Actions, deployment, shared activation or phase acceptance.

## Audit and reconciliation

The planning and intermediate checkpoints below preserve the sequence of actual
findings and runs. Their pending/running statements describe those checkpoints;
the final verification and closure section records the completed outcome.

Read root, execution/documentation/planning policies, phase pack/reconciliation,
task/test/story maps and accepted ADR-023/025/027/028. CR-0001 remains closed;
tenant/source/consent are independent. Verify actual code/reports rather than
stale proposed/pending ADR headings. P2-21 evidence, including its initial failed
identity startup and source-identical successful retry, remains historical.

Reuse actual Owner scoped privacy actions/OIDC step-up, encrypted exports,
separate local/provider/backup stages, bounded erasure and suppression replay.
Existing migrations already extend relationships/recurrence/planning/insights,
staff/invalidation/service-job export, erasure/reset and restore quarantine.
Principal-wide preference uses self GET/null-choice CAS reset, survives source
financial erasure and is included in protected restore. All51 sealed migrations
remain immutable. No new global identity deletion or policy is required.

At baseline, the missing deliverable was customer access transparency and withdrawal over
actual `/staff-analysis/document`, `/authority`, `/audit`, `/agreement` APIs.
P2-15 delivered the approved bounded P2-38/31/41 prerequisite slice. Do not invent
an owner_only placeholder, Owner impersonation or another summary/grant API.
Existing tests lack composed multi-page mixed export and derived erasure with
planning/insight/staff/claimed jobs, another source and preference preserved.

Contacts/challenges/capture/enrollment/invitations/brand/preset producers are
absent. Retain explicit first-consumer lifecycle/MR-16/STAT-04 integration duties
in their owning P2-38/39/49/51 work; no imaginary stores, passing capture tests,
operator statistics or hosted evidence. Advisory P2-49 sequencing does not
prevent the technically independent current privacy slice.

## Plan and coordinated ownership

1. Record P2-21 acceptance and P2-22 claim without rewriting verified receipts.
2. Interface agent owns new DataAndAccess component/client/tests and Privacy-page
   import/render only: actual generated staff DTOs, current tenant/session,
   customer-only audit, exact revision-checked withdrawal. No acceptance, source-
   rights grant, delegation or new role. Reuse existing Owner privacy actions.
3. Backend agent owns only new mixed actual PG tests and local test helpers:
   paged minimized mixed export; scoped erase with other source/preference
   preserved and old claims denied. Root integrates closed evidence inventories.
4. Contracts agent owns privacy/classification/retention/threat docs and performs
   read-only independent source review. Root owns report/manifest/public metadata,
   shared harness/browser probes and all serialized native operations.
5. Run current unit/UI/type/style/contracts, real PG/broker and actual OIDC/browser
   checks. Preserve failures. Close only this verified step under existing policy.

## Actual baseline

Windows Python3.12 existing virtualenv and current API/domain PYTHONPATH:

`python -X utf8 -m pytest -q tests/backend/unit/test_privacy_lifecycle_contracts.py tests/backend/unit/test_privacy_admission.py tests/backend/unit/test_privacy_worker_guard.py tests/backend/unit/test_staff_routes.py tests/backend/unit/test_presentation.py`

Exit0:100passed/32.60s. Current unit baseline only; no DB/browser/load/future
provider/capture or final implementation evidence is claimed by this command.

## Documentation, planning, rollback and open evidence

Update actual privacy inventory/retention/classification/threat docs and customer
UI contract. No backend schema/client change unless a concrete need appears.
Synchronize report, manifest, roadmap/phase README and public progress source.
No new production retention, consent policy or offboarding scope is introduced.

Dispatch23completed/26pending/3partial of52; P2-22 claim yields23/25/4. Projected
one-step closure24/25/3. Mandatory denominator/percentage stays unapproved/null;
no50/75% milestone inferred. Preserve deferred load/broad Phase3 authoring and
existing downstream PLAN-04-001 proposal; no next-phase execution is authorized.

Initial assessment: no schema migration anticipated. The two concrete defects
discovered later required append-only migrations 0050 and 0051. Reverting UI never restores withdrawn
authority or erased data: server CAS/current-rights and protected recovery remain
authoritative. Document any real in-scope defect before repair; never modify
sealed history. Final source-bound results and criterion coverage are recorded below.

## Concrete in-scope withdrawal defect and minimal repair

Independent review found existing staff_agreement enumerates the current source
account inventory (limit101, rejects above100) for every action, including
withdraw. A later_sources=true accepted scope may grow above100 and prevent its
Owner from withdrawing. Current inventory is needed for accepting new access,
not revoking an already recorded grant. This violates the approved withdrawal
contract and is repaired within P2-22, without another consent-policy decision.

Contracts agent now owns append-only p222_0050 after p221_0049: preserve current
identity/tenant/Owner/document/input checks, request replay, recorded scope and
CAS; existing-agreement withdrawal updates only inactive state/revision/time,
using unchanged captured inventory/authority. Accept/refuse remain unchanged.
Backend agent adds actual small-to-101-account growth and denied/stale replay
checks. Preserve all51 predecessor seals. Forward repair/protected restore only;
no destructive downgrade or new production data operation is introduced.

## R1 native checkpoint and UI correction

Frozen49abfb05db770f727302e1936a4ad3327404095a, source digest
2c7ffb5ea137605d08e3ddd430cbacc353a1d631bf2584f1d0232ea3ed3153d8.
Existing Linux dev host only; verified unchanged pinned dependency manifests and
workspace package sources reuse existing installed dependencies without a shared
install. No application runtime or real data is accessed.

Targeted frontend privacy/client tests: exit0, three files passed (stage11.52s).
Actual new restricted PG diagnostic:3passed/0skips in39.41s, stage258.52s.
All three exact names match collection; private original/patched harness hashes,
log and status are retained. This subset exports no full-profile receipt.
It proves actual101-account withdrawal, paged mixed export and bounded scoped
erase with other facts/preference retained; it does not replace full regression.

Full R1 checks stop at frontend lint: browser-contracts exit0/0.27s, web lint
exit1/24.66s. The new component synchronously calls state-updating load from an
effect, violating the accepted React lint rule; cleanup also reads a changing
ref. Use the existing privacy-component owned initial timer and stable ref
cleanup pattern, with cancellation/current-request guards preserved. No lint
disable, assertion relaxation or unrelated existing warning fix is introduced.
No current full Python/467-worker/migration/OIDC/frontend result is claimed yet.

## R2 frozen integrated verification checkpoint (historical)

Current source582ea08096738c135946f2af4a2dc760625ec693 changes only the initial
UI load/cleanup plus historical report notes relative to R1. Native carrier
`p222-api-r2` runs against its clean detached checkout on the existing dev host;
private status is `deployment-records/p222-api-r2-full-status.json`. Keep one
serialized verification run; do not duplicate a running carrier.

Actual current static outcomes: browser-contracts0/0.32s, web lint0/25.64s,
client types0/5.65s, web types0/32.35s, full frontend0/106.00s (45files,
509tests/0skips, Vitest104.61s), actual OpenAPI0/5.79s and generated-client
check0/2.68s. Python stage0/148.18s:1741units/0skips in109.48s, MyPy206sources,
Ruff/format,172repository/22bootstrap/26infrastructure tests pass. Prior R1 lint
failure remains recorded; no rule or assertion is disabled.

Full467-case restricted PostgreSQL/RabbitMQ, migration/recovery/protected restore,
actual Keycloak/customer-withdrawal browser and full frontend-browser checks are
running, not yet passing evidence. The production web build is performed by the
actual isolated Docker runtimes from frozen source. Identical pinned existing
dependency manifests/package sources are verified before linking installed
dependencies; do not run a shared installer or duplicate a large host .next build.
No SQL/lock/task deadline or scanner threshold is relaxed. Load remains deferred.

## R2 full outcome and further in-scope corrections

Workers at582ea08 exit1/1550.22s:460passed/7failed in1485.95s. No successful
full467receipt is exported. All three new mixed tests pass. Seven failures stop
at intentional old-head guards in analytics_races, transfer_matching,
economic_contributions and analytics_authority (the latter also guards the
contribution-source parity cases). They still enumerate through0049 and reject
new0050. Review the owned0033/0036/0037 DDL and exact forward-restoration branches
before explicitly adding0050/0051; retain exact OID/ACL/data fingerprints and
never permit arbitrary future heads or skip a comparison. Root missed these
pins during first integration. Independent migration/browser stages continue,
but cannot turn this failed worker profile into passing task evidence.

Separate narrow read-only review found a concrete minimization gap: retained
multi-workspace staff agreements keep obsolete `connection:<erased UUID>` proof
keys after scoped erasure. Current readers require surviving workspace/account/
connection authority, state/export omit private proofs, and restore quarantines;
there is no demonstrated financial-access bypass. Those erased-source proof
coordinates are nevertheless unnecessary and lack an explicit retention purpose.

Append-only0051 removes only obsolete erased-source connection proof keys,
including captured-account fallback for existing post-parent demo cleanup.
Retained connection/account/workspace proofs and shared namespace generation
fences must remain unchanged; the actual mixed fixture shares a namespace across
erased and retained sources. The existing erasure testcase now inspects complete
private proof maps and both actual staff reads after erasure. No new namespace
policy, role, broader erase or speculative future producer is introduced.
0050 and all earlier applied bodies remain unchanged. New current verification
must cover this correction; earlier R1/R2 results remain their actual baselines.

R2 independent migration/recovery/protected-restore stage passes0/239.40s.
Identity exits1/0.22s at the unchanged2GiB disk-admission guard, before browser
resources/assertions. Full frontend preview exits1 with55passed/2failed (2.9m):
the explicit unexpected-request guard sees newly required existing staff document/
authority reads missing from its synthetic contract fixture. Add exact read-only
document/null-authority/empty-audit stubs with active tenant/generation checks;
retain the unexpected-request guard and assert the genuine no-agreement UI state.
Actual identity approval/withdrawal remains a separate real Keycloak check.

Only own superseded native R8/R13/R14/R16 source checkouts are reclaimed after
clean Git, exact resolved paths, ancestor and retained full-bundle HEAD proof.
Their small local artifacts are archived privately before removal; all bundles,
external logs/receipts and R15/R17 accepted baseline checkouts remain. Native
free space increases2265903104→2450706432bytes. No global image/volume prune,
shared source, runtime, realm, credentials or infrastructure size is changed.
Private cleanup record:p222-r3-old-owned-source-reclaim.json.

Frozen R3d9a8a458b9921ba000a18ee49d7a12081f268309 includes0051, strengthened
private-proof assertions, reviewed exact head/restore guards and installed-module
source audits. Ten targeted actual privacy/owned-DDL checks are running; this is
a diagnostic-only subset with no full-profile receipt. The frontend fixture fix
will be included in the next frozen full source, tested without disabling rules.

R3 diagnostic exits1/330.03s:8passed/1failed in51.43s; first-fail stops before
the tenth case. New private proof-map erasure and the first reviewed DDL/parity
cases pass. A fifth local head pin inside contribution_source.guard still requires
the0049 collector module's revision after its shared target guard was fixed.
Explicitly pin this independent source-primitive guard to reviewed0051 as well;
its current0049 function body, exact nonempty data/proof/OID/ACL comparisons and
rollback remain unchanged. Remaining0049 references identify legitimate current
collector module imports/restoration bodies or explicit reviewed head sets.
No passing10-case or full-profile claim is made for R3. R4 was prepared with
the browser fixture correction but not executed; the next candidate includes
the fifth guard repair.

## R5 frozen verification checkpoint (historical)

Sourceb563599b2429b54004f91a53c005213e16e460a8, digest
b301c27d67059655999346006a444be2b4c48e245e8fcf65723fc5fd577c702c.
Actual ten-case diagnostic passes10/0skips in54.57s (stage103.92s). It covers all
three current privacy scenarios plus every repaired owned-DDL/proof/ACL case;
private exact-name/XML/no-skip validation passes. It still exports no full-profile
receipt. No older R1/R2/R3 outcome is promoted to this result.

The complete current run is `p222-api-r5`, private status
`deployment-records/p222-api-r5-full-status.json`. Current web lint/client types/
web types pass again. The full wrapper now runs actual identity/frontend browser
after static checks and bounded unused test-image release, before the long467
DB/broker and migration/restore stages. This catches user-flow failures earlier;
mandatory profiles, assertions, deadlines and source binding are unchanged.
Do not duplicate a still-running carrier. Final current evidence is pending.

R5 full static checks pass:509frontend tests, actual OpenAPI/client, lint/types,
Python stage0/167.21s and bounded test-image release0/2.78s. Identity first exits
1/0.17s solely at the unchanged free-disk admission check, before any browser
assertion. Reclaim only six additional own superseded checkouts,15 redundant
full bundles and the completed current MyPy cache after exact clean-path/Git
ancestor checks and proof that retained R5 bundle contains complete history.
Preserve all unit/browser artifacts privately plus external logs/receipts and
named accepted baseline bundles. Free space1930522624→2334674944bytes; current
source, shared dependency/base directories and live runtime remain untouched.
Private record:p222-r5-superseded-reclaim.json.

The original full-status file remains incomplete with its failed disk stage.
Continue only remaining checks on byte-identical b563599 using separate
`p222-api-r5-resume-status.json`; never rewrite that original failure as PASS.
Actual real Keycloak/customer-withdrawal check passes0/438.42s, including retained
Owner access, recorded scope, actual withdrawal/reload and320/390/1440logical
viewport widths. This is Chromium, not physical Safari/device evidence. Full
synthetic frontend preview passes all57cases0/187.02s after exact fixture repair.
At this checkpoint, the full 467 DB/broker and migration/restore profiles were
still running. Both later completed successfully, as recorded below.

## Final current-source verification and closure — 2026-12-11

All results below belong to the implemented/tested source above. Failed R1 lint
and diagnostic-only subsets retain their actual source and limits; no old run is
relabeled as a full pass. The closed inventory retains all original cases and
adds three mixed privacy scenarios (backend 348, worker 467, required 546).
The first R5 identity attempt failed disk admission before assertions. After
reclaiming only verified superseded test resources, the remaining stages passed
on byte-identical source. The evidence assembly preserves that original failed
attempt and the separate successful continuation.

| Actual command on the existing isolated synthetic Linux host | Exit / stage seconds |
|---|---|
| `node --test tests/browser-contracts/tenant-progress.test.mjs` | 0 / 0.27s |
| `pnpm --filter @fincopilot/web run lint` | 0 / 26.11s |
| `pnpm --filter @fincopilot/api-client run typecheck` | 0 / 5.29s |
| `pnpm --filter @fincopilot/web run typecheck` | 0 / 36.97s |
| `pnpm --filter @fincopilot/web run test` | 0 / 107.97s |
| `python scripts/export-openapi.py --check` | 0 / 5.99s |
| `pnpm --filter @fincopilot/api-client run check:generated` | 0 / 3.08s |
| `python scripts/ci-check.py python` | 0 / 167.21s |
| `Exact unused owned test-image release with installed48/49/50/51 hashes and zero-container-reference checks` | 0 / 2.78s |
| `python scripts/verify-tenant-identity.py` | 0 / 438.42s |
| `python scripts/verify-tenant-frontend.py` | 0 / 187.02s |
| `python scripts/verify-workers.py --task-checks --evidence-dir <private-dir>` | 0 / 1586.42s |
| `python scripts/verify-backend.py --isolated-only --migration-checks --evidence-dir <private-dir>` | 0 / 218.21s |

Python: 1,741 units with zero skips, MyPy over 207 sources, Ruff/format and
172 repository/22 bootstrap/26 infrastructure checks pass. Frontend: 45 files,
509 tests with zero skips. Four strict source-bound PG receipts cover 467 worker
scenarios and one case each in clean, recovery and privacy-restore profiles.
New UI and backend use existing typed public contracts; actual OpenAPI/client
checks confirm no schema/client regeneration required. The real isolated runtime
performs the production Docker web build from frozen source. No redundant host
.next build or shared dependency installer is invoked. Identical existing pinned
manifests and unchanged workspace package sources were verified before linking.

SQL 1500ms/lock 1000ms, individual worker 15/20s, bounded retries, assertions and
scanner thresholds remain unchanged. Heavy checks stay serialized under the
existing backend-verification lock with disposable nonce-owned PG/Redis/RabbitMQ/
Keycloak resources. No customer data, credentials or raw financial payload is
exported into evidence. The shared review application is untouched.

### Requirement and user-story evidence

| Criterion | Current composed evidence and scope |
|---|---|
| F2-004 / RECIP-02 | Existing actual eight-field recipient projection, deduplicated totals/unproven-overlap withholding, revocation and foreign source/artifact denial in the full current profile; no source/amount/balance/category expansion |
| F2-046 | Current real staff and service-job publication/revocation lock races, queued denial and late-checkpoint rollback; current source/consent/generation fences remain before reads and writes |
| F2-047/048 | Current Owner/recipient evidence and scope/cache-key collision negatives; references are reauthorized, never bearer rights; no persistent monetary response cache added; new UI rejects foreign tenant/customer and obsolete replies |
| F2-049 / PRIV-01 / TR-16 | New actual mixed scoped erasure drains planning/insight/staff/invalidation/job descendants, denies an old claimed job and preserves other source facts/jobs/global preference; existing protected restore replays suppression and quarantines authority even at equal head |
| F2-054 / TR-20 current interface | Existing current redaction/observability/closed-broker contracts plus new private-error withholding and own-customer UI filtering; no external delivery vendor activated or financial payload sent |
| PREF-01 | Existing self preference read/null-choice reset, tenant/device continuity and protected restore; new mixed erasure explicitly preserves global principal preference |
| TAA-04/05/07 | Actual current document/version/digest/purpose, customer-owned state and audit; real browser-confirmed withdrawal/reload, exact CAS/Owner/document negatives and101-account growth regression; existing staff races/restore compose with this UI slice |
| USR-03-AC1/2/3, USR-19-AC1/2/3 | Current access terms identify human readers/purpose; customer agreement, source rights, processing consent, bank login, marketing and membership are separate. Current-owner withdrawal cannot accept/grant/delegate or modify another customer's rights. Complete registration/enrollment remains its owning task |
| USR-18-AC1/2/3, USR-20-AC1/2/3 | Existing scoped action proof/export/erase/status interface is retained; current mixed export proves full paged minimized metadata, foreign artifact denial and source preservation. UI distinguishes provider disconnect, processing, erasure, membership and identity; local success never fabricates provider/backup completion |
| OPD-25-AC1/2/3/4, draft TAD-16/TAN-06/TAN-08 | Current lifecycle/minimization/authority components only. No new operator statistics, staff dashboard, cohort/differencing control, administrator export or whole-story/draft acceptance is claimed |
| MR-16 / future STAT-04 and contact/capture/brand portions | No current delivery-capture or protected statistical collector producer exists. Their actual positive TTL/size/nonce/isolation/collector proof is not_run_absent_producer and remains explicitly assigned to P2-39/P2-35/P2-49 and integrated P2-24/51/52. This is current-interface scope under the advisory policy, not a fake passed capture test or waiver of first-consumer privacy |

### Implementation, documentation and handoff

Changed code is the new shared DataAndAccess component/scoped style/API adapter,
its tests and Privacy-page composition; existing Owner privacy actions remain.
New append-only 0050 fixes recorded withdrawal without recapturing a grown source
inventory, preserving current Owner/document/exact-scope/CAS/replay checks,
recorded account/proof metadata, function signature/OID/ACL and accept/refuse.
Append-only 0051 removes obsolete erased-source connection proofs while keeping
retained workspace/account/connection proofs and shared namespace generation
fences unchanged. The mixed erasure case compares complete private maps and
proves both surviving staff access and erased-source denial. All owned-DDL
roundtrips explicitly admit reviewed 0050/0051 and retain exact fingerprints.
Three new mixed PG cases plus exact inventory/exporter guards and actual browser
probes provide observable evidence. The updated threat/classification/retention/
privacy inventory and customer access contract document actual current stores,
global preference handling and separate operations with no new production term.

All 51 predecessor migration seals remain unchanged; verified 0050/0051 receive two
new normalized seals. Forward repair/protected restore remains the recovery path;
reverting the UI never restores withdrawn authority or erased facts. No global
identity deletion, permanent member removal or ownership transfer is introduced.

Manifest/progress now shows 24 completed, 25 pending and 3 in_progress out of 52 listed steps.
Mandatory denominator/percentage remains unapproved/null; no 50/75% gate invented.
Load/1M and broad Phase3 authoring stay maintainer-deferred; PLAN-04-001 and the
named future producer obligations remain. Future producers must integrate
minimal export/erase/restore/current-authority controls before first use. Stop
after this verified step; no next task, phase acceptance or runtime publication.

### Final metadata consistency

The contract agent's read-only review found no remaining defect or unresolved
decision in the implemented scope. A separate evidence/metadata review confirmed
the identical source bindings, four strict receipts and preserved failed history;
it found an obsolete current-task header in the root README. That header now
points to P2-22 and labels the earlier P2-19 checkpoint historical. These are
step-level checks, not independent Phase 2 acceptance.

After metadata updates, actual local checks passed:

- `python -X utf8 scripts/check_repository.py --syntax`: exit 0, no errors;
  1,179 text files scanned. This is repository hygiene, not security certification.
- `git diff --check`: exit 0.
- Safe YAML/path/cross-phase dependency validation: 52 unique Phase 2 tasks,
  24 completed/25 pending/3 in_progress, all report/specification paths valid.
- Migration digest validation: all 51 predecessor seals unchanged, both new
  normalized seals match the tested migration bytes.
- Offline `scripts/review-sync.py` `generate(...).validate_consistency()`:
  current_phase 2, checkpoint P2-22, 24 accepted steps, mandatory/progress null.
  No published snapshot or server state was changed.
- Compared runtime code, tests, scripts, packages and pinned dependencies against
  the tested revision: byte-identical. Final changes are documentation, manifest,
  progress metadata, migration seals and the source-bound evidence document only.

## Maintainer acceptance — 2026-12-12

The maintainer explicitly accepted P2-22 at606405a and requested the next
available Phase2 task with subagents, retaining deferred load tests. This records
acceptance of the verified source/evidence above; no new deployment or phase
acceptance is inferred.
