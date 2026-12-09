# P2-26 — Shared presentation and principal preference

Status: completed; closure_mode: implementer_verified, 2026-12-09.
Verified implementation/test revision: `dde832c670ed580e3c3f1c332031125af4b0607c`.
Explicit maintainer assignment: approval of the proposed P2-26 independent
dashboard foundation. Closure follows [STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md).
No phase acceptance, main integration, application publication or MODERN activation.
Source handoff uses a separate feature branch under the maintainer's existing
GitHub publication instruction; it does not authorize merging or deploying it.

## Baseline and ownership

Base `48aabe422ed669af5dd5ada5c3b973d299e0c54d`, including c280381 and the
approved criterion map. Branch `codex/p2-26-presentation-preference`, isolated
worktree `C:/Users/user/.codex/worktrees/p226/FinCopilot`. Original main checkout
is clean at f1e96af and remains untouched. P2-12/P2-14 are owned by the other
active agent. P2-01/02 completed reports and actual identity, principal mapping,
session/CSRF, tenant boundaries and shared generated-client conventions inspected.

Reuse: immutable issuer/subject principal ID and users.created_at, current session
authentication and CSRF, PostgreSQL/RLS, design system and generated API client.
Adapt: additive current-principal metadata route and Settings control. Missing:
actual MODERN implementation belongs to P2-27, so runtime availability stays off.
No financial API, calculation, source permission or producer change is needed.

## Plan and contracts before implementation

1. Add an independently named migration `p226_pref1` after sealed p214_0040.
   Serialize neighboring migration integration and reverify the resulting chain.
   Once sealed, retain both parents/bodies and add an empty reviewed merge revision
   if necessary; never reparent an applied/sealed migration.
2. Persist only current principal choice, CAS revision and modification time.
   A separate migrator-controlled singleton records immutable first-availability
   cutover and current availability. Initially disabled with no cutover. Compare
   principal creation to that cutover, never tenant membership or browser clocks.
3. Read/update/reset own preference through authenticated, principal-bound
   metadata APIs. Reset removes choice but retains revision to prevent ABA writes.
   Mode fallback never overwrites stored choice or grants financial access.
4. Add shared presentation/navigation contracts and a safe Settings editor using
   the existing API/design system. No browser storage of money/preferences, no
   invented MODERN screen. Provide explicit unsaved-draft save/discard/cancel
   coordination for the later shell consumer; preserve current links and filters.
5. Verify pure contracts, API/auth/CSRF, real PostgreSQL CAS/RLS/defaults, clean
   creation/upgrade/recovery, frontend states/late-response handling and build.
   Use isolated resources and the existing host lock; never reuse review data.

## Privacy, recovery and documentation impact

Preference is global identity metadata, not a workspace financial derivative.
Workspace erasure/reset must not erase another context's global preference.
Self-service read is its export; reset clears explicit choice without a retained
choice history. Future approved identity deletion cascades the preference.
Global identity deletion remains outside ADR-025. Protected database backup and
restore include preference/cutover; no stronger erasure/backup guarantee is added.
Forward-fix only, or protected compatible restore; disabling MODERN preserves
explicit choices and the original cutover. No binary attachment changes.

Required documentation: focused presentation contract, API/client, access/data
classification/retention, MODERN plan, task report and manifest. Shared roadmap
updates must be append-only/scoped so neighboring P2-12/14 evidence is preserved.
Policies: DOCUMENTATION_LIFECYCLE and PHASE_PLANNING_PROTOCOL inspected.

## Planning assessment

Phase2 has 12/52 listed completed steps at this base, not a verified mandatory
percentage; this task is in_progress, no extra completion is counted. No 50/75%
threshold or phase closure. Phase3 provisional document and Phase4 PLAN-04-001
remain; broad authoring is deferred by maintainer instruction. P2-15/16/27/50
consume shared contracts later, retaining their own API/browser acceptance.
USR-17-AC1–3 apply; TAN-05 remains a draft, not newly approved requirements.

## Initial recovery checkpoint (historical, before implementation)

Initial Git status clean; origin/main pinned; worktree created successfully.
No implementation test has run yet. Baseline and actual results will be appended.
Native environment discovery read-only: approved fincopilot-dev reachable, toolchain
present, about 5.8GiB disk free. Neighboring p21214 verification directory exists;
no access to its files or mutation. No shared workload started.

Acceptance: pending current source-bound evidence. Missing checks remain not_run;
no step closure or self-approval of phase/deployment is claimed.

## Implementation checkpoint and actual interim checks

Implemented additive principal-only migration/functions, authenticated GET/PATCH,
strict revision/identity binding, generated OpenAPI/TypeScript and Settings editor.
Shared DTO/view proof checks retain href/filters and data identity with explicit
draft decisions. Financial calculations, source grants and P2-12/14 producers
are untouched. MODERN activation remains off. Native test resources use the shared
operator lock and generated isolated credentials, never the review environment.

Actual interim results (not final source-bound acceptance):

| Check | Observed result |
|---|---|
| Baseline identity/tenancy/settings | 48 passed /15.46s |
| Initial new Python units | First collection failed on an incorrect httpx import; corrected to the repository's httpx2. A test fixture then lacked app.state.oidc; fixture corrected. 15 new cases passed |
| Full backend unit baseline with new endpoint | 1389 passed, 1 failed /110.44s: the explicit offline API inventory needed the new route. Inventory updated without weakening its exact-set assertion |
| Full frontend | 147 passed across23files /64.87s; includes13 presentation cases |
| Final Button/style adaptation | 13 targeted presentation cases passed /2.55s |
| Mypy | All179source files pass |
| ESLint | Pass with one unchanged review-profile.mjs unused-variable warning. New effect initialization was moved to a cancellable scheduled request, with request-counter cleanup |
| Hygiene | Local check_repository.py exit0,1012text files,6binary/large skipped; git diff --check exit0 |
| Real PostgreSQL/broker | In progress; no passing result claimed yet |

The first web type check ran before generated schema creation and identified the
missing types; the next required typed header parameters. Both were corrected in
the actual generated-client integration, not suppressed. Initial checks and
diagnostics remain private under deployment-records/p226-* on the approved host.

DDL regression guard reconciliation: the new migration only creates two metadata
tables and three new functions; it does not modify prior financial functions,
indexes, ACLs or privacy wrappers. The owned0033/0036/0037 round-trip tests now
explicitly allow p226_pref1, while retaining all body/ACL/data equality and timeout
assertions. First native preflight was started before this guard extension and
must not be mislabeled as the final verified candidate.

### Retained first real PostgreSQL/broker result

The initial native preflight finished with296passed/3failed in766.20s. All five
new presentation cases executed successfully against restricted real PostgreSQL;
only the three reviewed schema-head guards above failed before their DDL. This
is **not** passing full regression evidence. Owned test resources were cleaned;
the private log remains p226-workers-preflight.log. Source was the original
uncommitted native preflight, not final candidate1524882. The passing guards and
full frozen candidate must be rerun before completion.

Candidate1524882 records the implementation and guard adaptation. A following
candidate adds explicit worker ACL assertions and the new p226 migration pin,
preserving all40 previous pins and every formatting-debt entry. No scanner,
deadline, financial assertion or accepted prior task state is weakened.

### Candidate transfer/format correction

The first clean-source binding stopped safely: Windows git archive exported CRLF
for some text files, so the native staged tree did not match candidate19cfcb2.
No checkout/passing receipt was claimed. Its attempted Python quality stage then
failed the format ratchet: an operator stdin formatter had used Ruff's default88
instead of this project's100-column configuration. The operator helper now passes
the actual pyproject.toml; text export is normalized before Git-tree equivalence.
These corrections change formatting/transport only. All41 migration pins remain
unchanged. Final checks use a newly committed, clean source, not relabeled19cfcb2.

At clean909a2b8 the format ratchet passed264files with93unchanged legacy files.
Repository evidence-validator tests then correctly rejected the new registry's
short classname (it must be tests.backend.integration.test_presentation), before
financial execution. Fixed the prefix, raised exact fixture counts182→187 and
294→299, and added a negative check for omission of each new identity. Full/source
profile checks, skip policy and every original identity remain mandatory. This
failed quality attempt is retained; it is not passing909a2b8 evidence.

At cleaneaddf92 the complete Python stage passed:1390units/76.55s, strict zero
skips,179mypy modules,264formatted files/93unchanged debt;168repository tests
with the existing Windows-only DPAPI omission, plus bootstrap/infrastructure.
Before expensive queued integration, a read-only review found the newly extended
identity script left tenantB selected before the original tenantA workspace test.
Only this run's queued parent shell was stopped during its web quality child;
no worker/DB test had started. The web child was allowed to finish before source
updates. The fixture now returns to A and refreshes active proof, preserving the
original version-conflict assertions. The candidate is refrozen for final checks;
no outer-pipeline success or final browser pass is inferred from eaddf92.

## Final verification and closure

All final runtime checks passed on clean, frozen **dde832c**. Native Linux
toolchain is the repository's locked Python3.12/uv0.13.12, Node24.22.3/pnpm10.34.9.
No dependency/lockfile change. All41 migration pins verify, including the40
unchanged predecessors; p226_pref1 is sealed. Only the approved task closes.

| Check / actual command | Exit | Actual result |
|---|---|---|
| `.venv/bin/python scripts/ci-check.py python` | 0 | 1390units/68.12s, zero skips; strict XML validated;179mypy modules;264formatted files and93unchanged debt;168repository checks(one existing Linux omission of a Windows-only DPAPI case),22bootstrap and26infrastructure checks |
| `.venv/bin/python scripts/ci-check.py web` | 0 |147Vitest cases/53.57s, ESLint(no new warnings), web/client types, generated API/OpenAPI drift checks and production Next build pass |
| `scripts/verify-workers.py --task-checks --evidence-dir <private>` | 0 |299actual PostgreSQL/RabbitMQ cases/767.72s, exact required identities, zero skips; installed presentation/worker source hashes match |
| `scripts/verify-backend.py --isolated-only --migration-checks --evidence-dir <private>` | 0 | Clean1/3.06s, real0006upgrade/recovery1/1.80s, privacy prepare1/17.21s; actual protected dumps/restores, suppress/verify, IDs/history/nulls/currency totals/owner/ACL/RLS and DB-loss readiness503/liveness200 pass |
| New presentation restore hooks in that same owned profile | 0 | Explicit MODERN choice, revision1, modification time, legacy CLASSIC default and first-availability cutover survive the full real pg_dump/restore; workspace suppression does not erase global identity metadata |
| `scripts/verify-tenant-identity.py` | 0 | Actual isolated Keycloak OIDC/PKCE, individual identity, CSRF/stale/foreign denial and real financial/portal/privacy regressions. New Settings save/reload and A/B preference continuity pass; new invalid-CSRF/stale-revision/foreign-principal writes are denied |
| `scripts/verify-tenant-frontend.py` | 0 |13actual browser scenarios, including new presentation controls at320/390/768/1440px, persistence after tenant switch/reload, and retained product/roadmap draft/DOM/scroll regressions |
| Pinned Gitleaks8.30.1, redacted incremental Git scan48aabe4..dde832c | 0 | No findings; this is not a new whole-history/dependency/container scan |

The first frozen native worker invocation after web build was refused before
execution because Next generated five standard lines in tracked next-env.d.ts.
Only that exact reviewed generated delta was restored to its committed contents;
no application implementation was altered. The failed log and empty export
directory remain historical. The `-r2` worker/migration/browser pipeline then
returned0 in full. Future operators should inspect/restore only this known
generated declaration after host builds and confirm clean Git before strict
source-bound export; never discard an unexpected diff.

Private custody: `/srv/fincopilot/deployment-records/p226-unit-dde832c`,
`p226-workers-dde832c-r2`, `p226-migrations-dde832c-r2` and corresponding
`p226-final-*-dde832c[-r2].log`. All five successful receipt/XML pairs were
verified with `pytest-evidence-export.py:verify_saved` against the unchanged
frozen native Git source before metadata edits. Export files are0600 in0700
directories; diagnostics/credentials are not copied into the repository.

| Profile | Cases/skips | Sanitized XML SHA256 |
|---|---|---|
| unit |1390/0|7fefe0650c853b4675cfc2d92c5e8ad2837bc0efa6b578f60b868e061ace4d1d|
| workers-task-checks |299/0|0dc6d64af08264de5c5c2ad7c5b335844e6b160fc2985d81565664e4f7bcecf7|
| backend-clean |1/0|2ce427c4f52e3570471b6be4e72c152ff315c579e86c0f78d8f4cfadd7e99b55|
| backend-recovery |1/0|0c4adf1bdcd14ec7c56e5e1b10506ae8902f9093efd7ca209e9963a61a11b32e|
| backend-privacy-restore |1/0|fea1630a8f22f1fece14cc906f58ceff5142053fece2c6822177576bdc1a4d86|

## Acceptance evidence — bounded P2-26 delivery

| Criterion | Actual evidence / boundary |
|---|---|
| PREF-01 | One principal row across actual A/B sessions and devices, other principals retain their own state; no tenant override or role grant |
| PREF-02 | Deterministic boundary/explicit precedence units and actual SQL first cutover/disable/re-enable tests; joining tenants cannot change users.created_at |
| PREF-03 | Real competing CAS writes, reset tombstone/ABA rejection, denied runtime/worker activation/raw access, failed-save and late-reply browser/unit cases; saved MODERN survives fallback |
| PRIV-01 | Current-principal read/reset, lifecycle contract, forced RLS/private functions and full real restore sentinel. Global identity deletion remains outside ADR-025 |
| MOD-02 | Shared existing DTO identity/exact amount/canonical resource/data revision contract; no second engine/API/store. Integrated financial screen parity remains the actual P2-16/27/50 consumer obligation |
| MOD-03 | Shared live authority+data revision checks, save/discard/cancel/failure paths and unchanged canonical href/filters; Settings and existing authenticated draft/scroll browser regressions pass |
| USR-17-AC1–3 | P2-26 shared preference/contracts portion verified; the whole story is not declared delivered before actual CLASSIC/MODERN consumer integration. TAN-05 remains a discussion draft |

## Final documentation, security and planning assessment

Required docs are complete for this step: architecture/API/generated client,
access/classification/retention/threat boundaries, MODERN handoff, README/roadmap,
own report/manifest and sanitized customer progress. Existing source consent,
finance/portal roles and producer reports/migrations are unchanged. No provider,
external notifications, worker activation, new cloud service or infrastructure.

At this branch's verified baseline, closure changes only P2-26:13of52listed steps
completed, no approved mandatory percentage, no50/75% milestone or phase closure.
Phase3/4 planning gaps and deferrals remain as recorded above. Last remote main
observation remains48aabe4; its P2-12pending/P2-14in_progress flags do not describe
the other agent's unpushed progress. Do not overwrite that agent's work or statuses.

Known limits/owners: MODERN rendering and activation P2-27; actual analytics
transport/financial screens P2-15/16–20; tenant presets P2-50; broader privacy and
offboarding under their approved tasks. Load/1M, full dependency/container scans
and inherited security follow-ups are unchanged/not rerun, never reported passed.

Integration handoff: serialize shared app router/OpenAPI/client/manifest changes.
If P2-12/14 introduces another migration head, retain both sealed histories and
add a reviewed empty merge revision, then rerun combined migration/restore and
affected regressions before deployment. Keep MODERN disabled until its actual
consumer is ready. No automatic next task, main merge or review rollout.

### Completion metadata validation and handoff receipt

Metadata candidate5db9faf changes only five approved documentation/projection/
manifest files after tested dde832c. All application, migration, test, harness,
generated client and dependency bytes are identical to the frozen tested source.
Actual metadata verification:29progress units/8.75s, syntax/link hygiene and
git diff --check pass. A new private committed snapshot validates all nine phases,
checkpointP2-26 and13of52listed completions; mandatory denominator/percentage stay
null. It points P2-26 acceptance to actual tested dde832c. The snapshot was generated
only in protected deployment-records, never published to the live portal.

The final report receipt is documentation-only. Source is handed off through
`codex/p2-26-presentation-preference` in the existing GitHub repository, without
main merge, deployment, source rewriting or automatic consumer dispatch. Hosted
Actions results, if triggered by branch publication, are separate from the actual
native results above and are not predeclared successful.
