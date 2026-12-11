# P2-27 — MODERN Present/Past implementation

Status: completed; closure mode implementer_verified. Final native/rendered evidence is appended below. No phase acceptance,
hosted MODERN activation, push, main merge or deployment is claimed.

Base: `9d95ef9aca5febdb631c2efb63943b5f18ce7486`. Branch: `codex/p2-27-modern`.
Worktree: `C:/Users/admin/.codex/worktrees/p227-modern/FinCopilot`.
Assignment: maintainer continuation with parallel UI work and impeccable; root
coordinates P2-17 and all shared integration/manifest/report synchronization.

## Reconciliation and implementation plan

P2-15/16/26 are completed and their actual APIs/components exist. The first useful
MODERN Personal/Household Present/Past slice is explicitly independent of finishing
all CLASSIC contexts. Reuse DemoPanel/TodayOverview/TodayAnalytics and the existing
server-filtered/cursor history, TransactionInspector and category/purpose/allocation
writers. No second calculation engine, dataset, endpoint or provider integration.

Add principal-wide presentation coordination and navigation over the same stable
component tree. Canonical Today/Transactions/deep-detail routes remain. Guard
drafts with explicit save/discard/cancel, unchanged live source/scope proof and
expected preference revision. Tenant/session/principal invalidation stops late
reads/writes. Unavailable MODERN falls back to confirmed CLASSIC without rewriting
the saved preference; availability/cutover remain migrator-only and hosted-off.

Root owns app-shell/layout/section/Today integration, phase manifests and roadmap.
This branch owns new presentation provider/navigation/CSS, metadata gateway,
Settings integration and draft registration in existing history/detail/account
forms, plus local tests and this report. No migration is necessary for the UI;
the existing sealed presentation table/functions remain unchanged.

## Impeccable and surface brief

Used official impeccable v4.13.8, pinned upstream
fa4e80ba3158561eeb2d4db35b64c89c6f0885f1, Apache2.0, installed outside product
dependencies at C:/Users/admin/.codex/skills/impeccable. Inspected launcher and ran
context once from this worktree. It returned TARGET_SELECTION_REQUIRED for web/ui
and no context. Emitted its prescribed fallback message, did not retry/install
hooks, and read the established project/design/accepted overview/MODERN references
plus new-work/new-work-comp/operate/craft-floor. No unanswered product/brand facts
are invented or treated as a reason to restart an already approved design choice.

Mode: Operate. Audience: existing US-focused individual/household users reviewing
authorized records and confirming local financial decisions. Success: find Present,
Past and current scope immediately, retain exact facts/actions and draft state
across an explicit presentation change, and stay readable at320/390/768px and
desktop/200% zoom. Preserve tenant accent/ink/light canvas, system typography,
tabular money, familiar controls, visible focus and English product labels.
Use code-native navigation/layout with restrained color and clear chronology;
no new image assets, external fonts, generated comps or speculative AI/Future UI.
The fixed approved Present/Past architecture is extended, not a new visual-world
selection. First-viewport and responsive rendered review are coordinated by root.

## Implemented source and regression evidence

Initial clean base/branch verified. New principal-wide provider is independent of
tenant storage and never owns financial facts. It registers current view evidence
and existing form drafts; confirmed mode changes preserve child component identity,
canonical URL/search/fragment and loaded financial state. Root integrates this
provider and same-element chrome classes into the existing shell. Settings shares
the confirmed state and keeps its original edited revision for CAS.

History filters, category, purpose/allocation and account-usage edits participate in
Save/Discard/Cancel. Save invokes each existing validated writer; failed saves or
changed authority/evidence stop switching, with remaining edits retained for
verification. Unknown preference write outcomes require a read before retry, with
no write replay. Session invalidation aborts pending work and ignores late replies.
Metadata reads use the existing verification request queue and bounded GET-only
retry policy. Server fallback preserves saved MODERN choice and financial drafts.

Modern navigation uses canonical Present `/today`, Past `/transactions` and detail
routes. Existing API/Money/category/allocation renderers remain shared, with no
new financial calculation. Future is visibly unavailable. The responsive skin
preserves tenant colors, visible organization and scope controls, tabular amounts,
keyboard focus and horizontal table alternatives. Mobile navigation reserves safe
area space including the privacy footer. No new package/schema/migration or hosted
availability change is introduced. Rollback is the existing protected Classic
fallback, then reverting the shell/provider consumer; stored preference is not erased.

Windows local verification uses the pinned Node executable:
`C:/Users/admin/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe`
(`24.22.3`), with a separate offline frozen workspace install and no lockfile change.
Commands below run from `apps/web`; all final commands exit `0`:

```text
node node_modules/vitest/vitest.mjs run tests/presentation-mode.test.tsx tests/presentation.test.tsx tests/financial-browser.test.tsx tests/account-setup.test.tsx
  41 tests passed in 4 files (15 new mode/draft/navigation cases).
node node_modules/typescript/bin/tsc --noEmit
node node_modules/eslint/bin/eslint.js src/components/presentation-provider.tsx src/components/presentation-form.ts src/components/presentation-settings.tsx src/components/modern-navigation.tsx src/components/account-setup.tsx src/components/financial-browser.tsx src/components/transaction-inspector.tsx src/lib/presentation.ts tests/presentation-mode.test.tsx
node node_modules/prettier/bin/prettier.cjs --write [the above owned source/test files plus modern-presentation.css]
```

Initial focused checks had 40 passing cases; a stale Settings revision case and
focus restoration assertion were added for the final 41-case run. Initial lint
exposed React 19 render-ref inference on nested callback bindings; destructured
callback bindings and deferred evidence getters fixed the actual diagnostics,
without disabled rules. Final typecheck/lint are clean. No frontend unit fixture
establishes real provider/backend availability or full scope parity.

| Criteria | Local evidence and remaining integration proof |
|---|---|
| MOD-01/02 | One existing renderer/API tree, canonical paths and stable mounted form; selected financial history/editor regressions pass. Actual native cross-mode IDs/revisions/Money/action parity pending. |
| MOD-03 | Cancel/discard/save failure/changed evidence, unknown write outcomes, URL preservation, same DOM, stale Settings CAS and late session reply tests pass. Native scope/consent transitions pending. |
| MOD-04 | This approved first useful Present/Past slice reuses later context components. Whole Phase 2 integrated capability parity is not claimed; Future is explicitly unavailable. |
| UI-01 | Accessible labels, modal focus return and canonical keyboard links tested. Actual 320/390/768px, desktop/200% rendered checks pending root integration. |
| PREF-01/03 | Shared global Settings, cross-device revision protection, Classic fallback without overwrite and actor invalidation tests pass. Existing P2-26 PostgreSQL guarantees unchanged. |
| PREF-02 | Verified Classic and Modern server defaults render without writes; no cutover or availability activation. Real protected isolated cutover checks pending. |
| USR-17 | Same-scope/fact/action UI implementation and draft switch tests cover this slice; root records exact story-criterion/native evidence on the integrated revision. |

Root serializes native Docker, PostgreSQL, OIDC, browser and rendered checks. Those
checks are `not_run` in this child worktree and remain mandatory integration work,
not an exception or passing result. Native frozen pinned package checks are
authoritative. Hosted MODERN availability remains off, and load tests remain deferred
under the existing maintainer instruction.

## Documentation impact and planning

Create this report; update shared presentation/design contract compatibly for the
actual consumer and draft coordination. Root integrates manifest/README/ROADMAP
and exact tested revision. No auth/consent/financial semantics/retention/provider
contract or schema changes. P2-17 may extend Business/Unified concurrently through
the shared components; phase closure and broader Phase3 planning remain separate.
No new mandatory-percentage denominator or load-test success is inferred.

## Browser integration carrier

Added `apps/web/tests/tenant-preview/modern.spec.ts` with six isolated synthetic UI
scenarios: identical Present facts/stable DOM and canonical Past navigation;
320/390/768/1440px, keyboard and 200% zoom; transaction deep links and category
Save/Discard/Cancel with exact source/revision/Money preservation; category conflict;
saved MODERN/unavailable CLASSIC fallback; unconfirmed preference write without
replay; and unavailable source facts under a MODERN server default.

The shared preview fixture's empty unified-only history is supplemented by bounded
test-local Playwright financial route fulfillment. These routes assert expected
tenant/workspace/source/revision and CSRF before returning synthetic UI contracts;
they are not evidence of real provider/API writes or database isolation.
No shared fixture, service or runtime was changed or started by this carrier.

Local discovery command, from `apps/web`, exited `0` and listed all six scenarios:
`FINCOPILOT_TENANT_PREVIEW_URL=http://127.0.0.1:19327 node node_modules/@playwright/test/cli.js test --config playwright.tenant.config.ts modern.spec.ts --list`.
This is discovery only, not a passing browser run. Root runs the actual native
preview and supplies rendered artifacts for final inspection.


## Root integration corrections

Serialized integration worktree is codex/p2-17-business-unified at
C:/Users/admin/.codex/worktrees/p217-business-unified/FinCopilot. Carrier source
commits ee04081f3c82ff89ca26b33848906a3a79c20fae and
b2ae02dba9712bea90987cf8d578494e5d0bb34a were copied by owned file list;
no merge into main or deployment is inferred.

PresentationProvider now sits inside SessionGuard/outside TenantProvider; the
same AppShell/main/content children retain identity. A primitive-only client
heading avoids passing a server Section icon function through a client boundary.
Owner Business/Unified and grant-page renderers register current proof. Existing
financial form writers remain the sole validated submit/save path.

Review found an actual complete(true)/queued React revision race. Root added a
parent/child layout-commit barrier after each confirmed save/discard before proof comparison. A new
immediate requestSubmit/complete/setProof regression uses no artificial writer
delay and verifies the same input, committed new proof and no preference write.
Today also includes selected liquidity pending/error and returned evidence so a
presentation write cannot rely on an outdated estimate with unchanged plan ID.

USR-17-AC1/2/3 are the task's presentation integration mapping, subject to actual
native/browser evidence below. Future and later Phase2 features remain visibly
unavailable rather than fabricated. Hosted Modern availability stays off.


## Final source-bound verification and delegated closure

Status: completed. Closure mode: implementer_verified.
Final validation carrier: `9c3848d974c47bc3519dea1353697b5a33b8d07a`; native source digest
`ef4c71844a3ffa148f7c9d16bd464dc393c0535cba248016f3155ea3444fb367`. Application/scenario revision
`5c9f4c0fae2ac4edb2064f084adf946b67300389` was actually exercised for OIDC, web/build and 38 browsers;
those exact runtime and scenario bytes are unchanged in the final carrier.
Only two expected testcase counters in a repository control fixture changed.
Retained successes are explicitly marked in the native record with original
source binding and log hashes. Python, PostgreSQL and static checks ran fresh
on the final carrier. Closure follows
STEP_ACCEPTANCE_POLICY.md and the explicit maintainer parallel continuation.
No unresolved material question/deviation remains; this is not independent phase
acceptance or a deployment. [Machine-readable evidence](P2-17_27_NATIVE_EVIDENCE.json).

All checks used isolated owned synthetic resources on the existing dev VM,
with pinned Node24.22.3/pnpm10.34.9/Python3.12 and frozen locks. R13 actually ran
OIDC, web/build and the 38 browser scenarios. R14 changed only two expected
counters in a repository control fixture, verified every other application and
scenario source byte unchanged, then ran current Python/PostgreSQL/static gates.
The native record explicitly retains original source bindings and log hashes.

Failed records remain preserved. R1/R3/R4 exposed locator and post-reset fixture
assumptions; R2 exposed the actual frame-before-React-commit race. R5 correctly
denied a Unified selection containing a previously revoked source. The positive
case now uses a fresh synthetic Owner with exactly three authorized contexts.

R6–R8 exposed duplicate expensive report reads and the total analytics deadline:
spending returned HTTP200 after5657ms; cashflow was then cancelled. The consumer now
uses canonical nested spending from cashflow. Bounded current-version headers
avoid irrelevant detail hydration without changing source pagination or RLS.
R9 passed 258 PostgreSQL cases but the exact evidence registry correctly rejected
the two new unregistered names; both are now mandatory, with every old identity
retained. R10 exposed an extra direct helper GET/session bypassing the UI queue;
the scenario now observes the actual UI verification response instead.

R11 exposed the structural verification-queue failure in Salaried without HTTP 5xx.
Current client reservations wait for the running financial body and reserve each
complete metadata workflow. Admission is bounded at 15 seconds; the original 4-second
verification network deadline starts after admission. Without completed proof,
content is invisible/inert/aria-hidden after 4 seconds while DOM/layout/drafts stay
intact. Actual server proof is required before unmasking; actual denial still
clears authority. Readonly preference verification survives its own mask;
pending presentation writes are cancelled permanently and never auto-resumed.

R12 passed actual OIDC but stopped on a timer prefer-const lint error. R13 passed
OIDC, 305 frontend cases, build and 38 browsers, then repository controls exposed
two remaining old expected counters 256/368. R14 corrects them to 258/370 and
passes the validated current profile. No assertion, SQL deadline or financial
request deadline was weakened. Worker370 is a required inventory, not a run.

| Check / exact command | Exit | Actual result |
|---|---|---|
| `.venv/bin/python scripts/verify-tenant-identity.py` |0|Actual isolated OIDC/PKCE/registration, principal defaults/save/reload/fallback, canonical transaction parity, strict recipient summary/revocation, Salaried retention for 16 seconds and explicit post-reset Owner selection, two businesses/Unified/EUR, plus the same Unified DOM retained through focus and 16 seconds including a session poll; zero unexpected server5xx. |
| `.venv/bin/python scripts/ci-check.py web` |0|305 frontend cases/36 files; API/client/web types, lint, actual OpenAPI/generated client and production build. One pre-existing unused error-variable lint warning in review-profile.mjs retained. |
| `.venv/bin/python scripts/verify-tenant-frontend.py` |0|38 Chromium scenarios; exact large Money, denials/late reads, grants/duplicates/withheld/revoke, actual draft Save/Discard/Cancel and current responsive states. |
| Existing scanner-control verifier + `gitleaks git --redact=100 --no-banner --log-opts=9d95ef9..HEAD` |0|Controls passed; redacted findings[]; no threshold changes. |
| `.venv/bin/python scripts/check_repository.py` / source binding |0|Hygiene and exact source binding preserved; no tracked generated-file drift. |
| `.venv/bin/python scripts/ci-check.py python` |0|1598 current backend unit cases, repository/infrastructure checks, Ruff/format/mypy and frozen-lock validation. |
| `.venv/bin/python scripts/verify-backend.py --isolated-only --task-checks --evidence-dir /srv/fincopilot/deployment-records/p21727-r14-backend` |0|258actual current PostgreSQL task cases, including two new hydration/cursor/correction regressions; source-bound sanitized receipts retained. |

The financial domain, worker, migration and lock bytes are unchanged. The API
prunes ineligible detail hydration within the original bounded header window,
retains current-source/RLS/eligibility checks and versions the window digest.
Current Python and PostgreSQL checks were rerun after that compatible optimization. No applied migration, role, grant, source
fact, consent/retention/provider contract, SQL/pool/financial deadline or hosted
flag is altered. The explicit bounded verification admission/masking behavior is
documented in TODAY_PRESENTATION.md and PRESENTATION_CONTRACT.md; it never grants
authority from retained intent or stale data. After a saved draft, the provider waits for a real parent/child layout
commit, not a frame callback. A late save after unmount settles false without a
preference write; the 19-case mode suite includes this regression.

Rendered review: seven actual R13 Chromium captures at 320/390/768/1440 and CSS zoom 200%,
keyboard focus/navigation, exact huge Money and truthful unknown/partial/denied
states. The impeccable subagent reviewed full pages and initial viewports.
Physical Safari/native browser zoom and measured load/SLO claims were not made.
A Windows repository-harness preflight had two errors from its Linux-only
`.venv/bin/python` path (21 platform skips); no product assertion was relaxed.
The authoritative Linux repository controls subsequently passed with their
existing platform skip, followed by 1598 zero-skip backend unit cases. Broker
and recovery receipts remain historical: task/event/transport code is unchanged,
and no worker 370-case run is claimed. The changed Owner history reader has no
references in `workers/` or `apps/api/src/fincopilot_api/worker`; relevant current
Owner/recipient, race, HTTP and privacy behavior is in the 258-case PostgreSQL run.
Visible nonblocking follow-ups: narrow-page density, Classic filter affordance,
compact Future label and brand wrapping under CSS zoom 200%.

Migration/rollback: no migration, source fact rewrite, new grant or financial
state reset is required. A code rollback keeps protected Modern availability off;
existing preference data remains valid and versioned read caches are recomputed.
No cancelled editor save or preference write is automatically replayed.

### Documentation impact and handoff

| Trigger | Artifacts / action | Disposition |
|---|---|---|
| New scoped dashboard consumer | ANALYTICS_API.md, task report and tests |done; compatible API, no new semantics/schema |
| First shared presentation | PRESENTATION_CONTRACT.md, DESIGN_SYSTEM.md, UI_FOUNDATION.md, Modern plan and P2-27 report |done; same engine/DOM, safe drafts, hosted-off |
| Verified step closure | Manifest, phase README, ROADMAP and public progress catalogue |done; implementer_verified; 19 listed steps, checkpoint P2-27; runtime publication separate |
| Future phase readiness | Existing Phase3 provisional/Phase4 planning |assessed; no new cross-phase financial contract or approved mandatory percentage. Existing maintainer sequencing retained |
| Load/performance and visual refinements | Existing deferred benchmarks and later UI polish |deferred visibly; not passing evidence or a security/financial waiver |

No new credentials or maintainer action is needed for this batch. Next eligible
root continuation is P2-18; later Modern Future/whole-phase parity and partial
P2-31/38/41 remain with their own tasks. This run stops after the two authorized
steps. Main merge, push, deployment and hosted availability were not performed.


### Criterion-level evidence

| Criterion | Actual evidence / scope |
|---|---|
| MOD-01/02 | Actual Modern Present/Past and canonical transaction payload before/after mode switch; same source ID/revisions/Money. Browser confirms stable financial DOM, path/query/fragment and existing category writer. No alternate engine/store/provider call. |
| MOD-03 | Actual browser Save/Discard/Cancel and category409; real React commit barrier regression, failed preference writes/no replay, stale Settings CAS, authority/data/plan proof changes, late/unmounted save cancellation. |
| MOD-04 | Current Personal/Household/Business/Unified consumers share components; actual Business/Unified run in Modern. Future/advanced/later views remain truthful unavailable; wholePhase 2 integration remains mandatory at phase closure. |
| PREF-01 | Real authenticated principal preference, A/B context continuity and separate fresh users; no tenant override or browser preference storage. |
| PREF-02 | Actual operator-only isolated cutover: existing userClassic, new recipients/OwnerModern, explicit choice wins; no hosted flag changed. |
| PREF-03 | Actual save/reload, unavailablefallback preservingchoice/revision and re-enable; browser failedPATCH/CAS and unit actor/session/logout invalidation/late replies. |
| UI-01 | Current38 Chromium scenarios suite, viewed 320/390/768/1440 and CSSzoom200, visible scope/focus/disabledFuture and scrollable content/footer. Native browser zoom/physical Safari/load SLOs not claimed. |
| USR-17-AC1/2/3 | Implemented permittedClassic/Modern only; no permission expansion, identical current facts/context, responsive choice and no PROFESSIONAL promise. |

Changed UI groups: shared presentation provider/form coordinator/navigation/CSS;
principal Settings/gateway, stable AppShell/layout/primitive heading; existing
financial history/category/purpose/account editors and Today/context proof hooks;
unit and browser/nativeE2E coverage. No new API or migration.


### Final documentation verification

Documentation carrier `4297b80eee83d153f14a2db7ec99c15fedb318cf` was checked separately on the
existing Linux dev VM, preserving both frozen application/native evidence roots.
`python -m pytest -q tests/backend/unit/test_progress_snapshot.py` passed29/29
(exit0). The actual `review-sync.generate`/manifest validation returned phase2,
checkpoint P2-27,19completed/30pending/3partial, with mandatory/progress bothnull.
Specification/report paths, dependency references and the Phase2 DAG validated.
Repository hygiene and redacted `gitleaks git --log-opts=9c3848d..HEAD` passed0.
No snapshot was published to the running application.

A Windows attempt passed28snapshot cases but could not execute the POSIXfcntl
sync-lock case. That case was not mocked or skipped: the complete29-case suite
subsequently passed in Linux. This final note and its receipt entry only record
those results; application, catalogue and manifest inputs remain unchanged.


## Maintainer continuation after 3f22153

The maintainer explicitly accepted P2-17/P2-27 and requested continued parallel
development. Existing verified scope, historical evidence and hosted-off limitations
remain. This acceptance does not publish, merge or deploy the branch.
