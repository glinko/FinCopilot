# P0-04 — Frontend Foundation Report

Status:`completed`. Maintainer accepted P0-03/P0-04 in chat on2026-12-02 UTC:
«Принял. Продолжай». Reviewed167-file manifest digest:
`17d1dc698d0426435dc63aea149433c3b31c6c87a1e67114a452c17679847e06`.
The immutable accepted manifest/archive is retained outside Git. Historical review
evidence below is preserved; implementing-agent self-acceptance is not asserted.
Base HEAD:`13853e0fe993e641083920753cc0eac24c24d9b6`; branch:`phase-00/p0-04`.
No commit exists because Git author identity is still unset. Existing accepted
P0-01/P0-02 work and P0-03 review snapshot are preserved, not reset or accepted
by this task. Windows source/VM checkout remain the documented project paths.

## Selection, baseline and plan

Maintainer set the active goal to finish the first phase. Pending clarification,
this is treated as the current Phase0 foundation, not authorization for Phase1.
P0-04 is independently eligible through accepted P0-01. P0-03 remains in review;
its125-file immutable review manifest digest is
`8a749b8d48215548e1fca124c55ab786bd53439019ef6b3f43889974baa27fad`.
The typed API seam can be reused as an unaccepted integration candidate without
claiming authentication/workspace functionality or bypassing any hard dependency.

Read task/phase/AGENTS, execution/planning/document lifecycle, roadmap and relevant
reports/contracts. No frontend or accepted UI exists to replace. Root pnpm and
generated client exist; backend75 unit/integration tests and real health/ready,
DB-loss/contract/OIDC/persistence checks passed. The VM has about2.57GiB available
RAM/11.81GiB free disk after API deployment. No other agent/task owner is active.

Implement Next.js/React/TypeScript route shells, Tailwind and shadcn-compatible
accessible primitives, explicit unavailable/empty/loading/error/synthetic states,
typed client boundary, desktop/mobile navigation and safe disabled settings/
identity shells. Use neutral provisional UI tokens; no final brand, analytics,
account grants, bank connection, password collection or AI flow is invented.
Pin compatible dependencies, test components and real browser navigation/focus/
mobile/error recovery, build within compact resources and deploy only through
the existing loopback gateway. No public card/route or unrelated service change.

## Documentation impact and planning

Required: frontend/UI READMEs, root commands, UI route/design-convention map,
frontend setup, Proposed ADR-003, this report/manifest/ROADMAP and integration
runbooks. Existing API/client contracts remain authoritative. P0DOC-001 is revisited:
the existing phase navigation/scope is sufficient for these shells; consolidated
product decisions remain proposed before real onboarding/workspace flows. Broader
design-system documentation is proposed when primitives grow beyond this small
provisional foundation; no accepted identity is implied by implementation tokens.

Phase0:2/16 accepted; P0-03 review does not count. P0-04 acceptance alone projects
3/16, both review tasks would project4/16. No50%/75%/closure threshold. Retain
PLAN-01-001/PLAN-02-001, no future phase/pack implementation. P0DOC-002 receives
actual frontend build/runtime evidence before P0-11; no resize is inferred.

## Implemented components and versions

Real packages `apps/web` and `packages/ui` use the shared root pnpm lock. The
Next App Router provides all14 documented route shells and8 primary navigation
destinations. Desktop sidebar/mobile inline menu, active-route state, skip link,
visible focus, labelled controls and responsive layouts are implemented. The
workspace selector and identity/account/privacy actions remain explicitly disabled;
no route is presented as authenticated or server-authorized.

Shared Button uses Radix Slot/class-variance-authority/Tailwind in a source-owned
shadcn-compatible structure. System fonts and Lucide icons avoid external font or
image requests. Neutral presentation tokens and route/state rules are documented
in `docs/design/UI_FOUNDATION.md`, with Proposed ADR-003. No final brand is accepted.

The generated API client is the sole metadata data-access boundary. A valid
foundation response yields an honest empty state; malformed/network/upstream
failures yield a fixed error and retry, never fake/demo fallback. Onboarding's
sample layout is visibly synthetic and contains no financial records. There are
no balances, fake charts, account records, prompt inputs, banking or LLM calls.

Pinned from official package/registry metadata: Next16.4.6, React/DOM19.3.1,
Tailwind/PostCSS integration4.3.5, PostCSS8.5.34, Radix Slot1.5.0, CVA0.7.1,
Lucide1.86.0, web TypeScript6.0.3, ESLint9.39.5/config-next16.4.6,
Vitest5.1.2/jsdom31.0.1, Testing Library React16.3.3/DOM10.4.2/user-event14.6.14/
jest-dom8.0.0, Playwright1.65.2, Prettier3.10.1. Type definitions match React19
and Node24.19.4. Node24.22.3 Alpine image is pinned by inspected digest.
The API generator independently retains TypeScript5.9.3 for its declared peer
range; both tool versions coexist legitimately in the single frozen root lock.

## Build, deployment and network boundary

The standalone image builds with frozen pnpm dependencies, one build CPU,
Webpack memory optimization and768MiB Node heap. API/web builds execute
sequentially; TypeScript and library declaration checks remain enabled.
Docker ignore/COPY rules exclude actual environments, keys, Git, virtualenvs,
node_modules and artifacts. The image receives no build secret. Runtime uses
non-root Node, read-only root, dropped capabilities, bounded tmpfs and256MiB cap.

Web stays on the private internal bridge. The existing Caddy gateway adds only
VM127.0.0.1:13000; its sole new upstream is `web:3000`. Browser `/api/v1/*` traffic
uses a fixed private rewrite to `api:8000`, with no arbitrary upstream or public
secret. SSH tunnel local3000→VM13000 is documented. No Portal card, DNS, public
route, router, NAT or existing external-access policy is changed.

No database migration, auth cookie/token handling or financial semantics changed.
The P0-03 API/client implementation is preserved; compatible shared Make/Compose/
gateway extensions passed combined regressions. `make down` retains data volumes.
Rollback can remove/replace only the reviewed web runtime/gateway listener while
preserving API/identity/data and existing policies; no schema reset is involved.

## Actual test and visual evidence

Final successful commands returned exit0. All UI/fixtures are synthetic; no real
user/account/financial data is present.

| Test / criterion | Command or actual method | Result |
|---|---|---|
| P0-04-TEST-001 | Real Chromium at1440px,390px,320px; screenshot capture |No horizontal overflow; mobile menu exposes8 routes and navigates correctly; synthetic label visible on mobile |
| P0-04-TEST-002 | Browser visits all14 route shells; Future/Accounts/login assertions |All200 with headings; unavailable states explicit, login action disabled, no localStorage entries |
| P0-04-TEST-003 | Real Tab/Enter, computed focus outline, skip-to-main and associated privacy labels |First focus reaches skip link; visible outline; Enter focuses main; disabled controls have accessible labels |
| P0-04-TEST-004 | `make build`; web lint/typecheck; combined `make verify` |Standalone builds complete with full type checks; no lint errors/warnings after PostCSS export fix; Python/client/web types and frozen locks pass |
| P0-04-TEST-005 | Component test and real browser intercept metadata503 with synthetic private-detail canary, then retry actual API |Sanitized error displayed, private detail absent, recovery reaches empty state through actual API rewrite |
| Combined regression | `make verify` on VM |80 tests passed:39 existing safety,32 backend units,9 web component/client tests; Ruff/mypy/ESLint/both TypeScript tools/locks/OpenAPI drift checks pass |
| Actual browser suite | `make test-browser` |4 Chromium scenarios passed in8.3s; covers all14 routes, responsive navigation, focus/labels and failure/recovery |
| Live stack regression | `make verify-infra` with web deployed |Seven healthy active containers, actual3 loopback bindings, private network/profile/role/credential boundaries, OIDC protocol, restart/marker persistence and guarded unavailable reset all pass |
| Private access | Control-host TCP checks to VM13000/3000, temporary owner-key web tunnel |Direct LAN access fails; tunneled Today HTML200 contains synthetic label; temporary tunnel closed |
| Visual review | Rendered desktop1440×1000 and mobile390×844 full-page screenshots opened and inspected |No clipping/overlap, coherent hierarchy, readable text/focus and persistent preview labels; no mock financial values |

Screenshots are in ignored `artifacts/frontend/today-desktop.png` and
`today-mobile.png` on the VM, copied to the control host's private task QA folder.
They contain synthetic preview content only; no trace/video or customer data.
This is basic navigation/accessibility evidence, not complete WCAG certification.

Initial failures/findings were corrected rather than hidden:

- ESLint10 conflicted with current Next plugin peer ranges; pin9.39.5. Its
  upstream deprecation is visible, not suppressed or misrepresented as production
  hardening. Future compatible plugin/tool upgrades need renewed evidence.
- Next16.4 URLPattern declarations failed strict TypeScript5 library checking.
  Pin web TypeScript6.0.3 (compatible with typescript-eslint); retain generator5.
  No skipLibCheck/ignoreBuildErrors workaround was used. The reproduced issue is
  documented [upstream](https://github.com/vercel/next.js/issues/99631).
- Mobile initially hid the desktop synthetic badge; add a persistent mobile
  synthetic-preview strip and verify it at390/320px.
- The fourth browser test initially matched both application alert and Next's
  route announcer. Its selector now identifies the actual error alert by content;
  full final browser suite passes, including real retry. No application failure
  was relabelled a pass.

The inherited backend test client still emits the previously documented
Starlette/httpx deprecation warning. No full identity/workspace/financial,
real provider, native mobile, CI/PR or production result is claimed.

## Security, privacy and accessibility assessment

No passwords, banking credentials, tokens or public secret environment are
collected/injected/stored in web. No localStorage token strategy, unsafe external
HTML or caller-selected proxy target is implemented. Privacy selectors explicitly
say “Not configured” and submit/store no consent. A disabled workspace selector
is not an access grant. All routes are honest preview shells, not authorization
guards. P0-05/06/11 must implement actual identity/access/consent boundaries.

The API failure canary is never rendered. Data access stays behind generated
types; financial calculations remain Python domain work. Next telemetry is
disabled. Runtime requests stay on the internal bridge; browser assets/fonts
are local. Basic response headers, labels, active-route markers, focus, reduced
motion and inline mobile navigation are provided. Future form/chart/data flows
need their own accessibility and server authorization evidence.

Playwright installed70 required browser/font/library packages on the authorized
Ubuntu development guest (0 upgrades/removals, about299MB installed), plus its
versioned Chrome Headless Shell159.0.8154.6 (build1255) and FFmpeg helper. No new
public daemon/listener, GPU client, shared service or unrelated project test was
introduced. The final listener inventory contains SSH/local DNS and only the
three intended loopback gateway ports. VM size/backups remain owner-approved.

## Resource evidence and remaining limitations

During a real Next build a07:07 UTC sample showed2140MiB MemAvailable; this is a
point observation, not measured peak or a concurrency benchmark. No OOM was
observed. After final stack restart at07:17 UTC: web37.54MiB, API73.35MiB,
gateway9.957MiB, Keycloak398.9MiB, RabbitMQ77.12MiB, Redis5.965MiB,
PostgreSQL31.18MiB. Web cap256MiB; all seven runtime caps2752MiB and4.5vCPU quotas
share the unchanged4vCPU guest. Actual CPU demand is scheduled by that guest;
quotas are limits, not reserved cores or throughput promises.

Guest MemAvailable2581MiB, no swap; root available9,341,939,712 bytes (about8.70GiB).
Docker reported9 images/7 active,2.575GB image storage,2.709GB build cache
(1.995GB reclaimable) and3 retained named data volumes/79.73MB. No global
prune, resize, backup or shared-host change was performed. Later workers, large
datasets, repeated cache growth and concurrent workloads still need measurement
and the P0-11 risk register under P0DOC-002. Current build/runtime fit does not
establish complete Phase0/production capacity.

## Documentation gate and planning handoff

Required frontend/UI/root setup, route/state/accessibility map, Proposed ADR-003,
client/backend/infrastructure integration docs, tests/workspace docs and roadmap
are updated. Original vision, phase requirements and execution/privacy/financial
invariants remain unchanged. Independent review must verify the final snapshot.

P0DOC-001 remains proposed before real product/onboarding/workspace choices.
P0DOC-002 receives frontend/build/browser evidence, with worker/concurrency still
unverified. New P0DOC-003 proposes `docs/design/DESIGN_SYSTEM.md` before the small
provisional component set grows; scope is reviewed tokens/variants/responsive/
accessibility/financial-display rules, not automatic brand acceptance. This is
non-blocking for the foundation and is recorded in ROADMAP/UI_FOUNDATION.

Phase0 remains2/16 independently accepted; P0-03 and P0-04 review do not count.
Accepting either alone projects3/16, both4/16. No50%,75% or closure milestone;
PLAN-01-001/PLAN-02-001 remain sufficient. No Phase1 task pack or execution starts.

## Acceptance mapping and next safe action

| Criterion | Evidence / state |
|---|---|
| Route shells build |Both successful standalone builds, actual14-route browser test |
| Navigation/basic accessibility |Actual desktop/mobile/keyboard/focus/labels tests and visual review |
| Honest demo/unavailable states |Disabled future actions, synthetic labels, empty/error/demo tests; no records/analytics |
| Typed API seam |Generated client and fixed same-origin rewrite; real failure/recovery and combined drift/type checks |
| Required documentation/report |Runbooks/UI map/ADR/root/package/test/roadmap updates |
| Independent acceptance |Pending; implementing agent stops at review |

P0-05/06/15 receive shell components, route/state conventions and typed API seam.
They must add real identity/workspace/authorized-data behavior before enabling
actions. Commit metadata remains pending legitimate author configuration; no
identity, push, PR or task acceptance is fabricated. Source snapshots preserve
review boundaries despite the uncommitted shared checkout.

Next full task P0-05 requires independent acceptance of both P0-03/P0-04.
No remaining full implementation task is eligible with the current accepted
dependency set. The phase-completion goal remains unfinished; review is a real
dependency gate, not evidence that Phase0 is complete.
