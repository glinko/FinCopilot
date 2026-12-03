# P0-04 — CR-0001 frontend tenant boundary

> Accepted by maintainer «Все ок. Продолжай»,2026-12-02, against251-file digest `c7d1cffb66f46f0640656a30b04e0e26191d2568466a6b9dfffeb1679d891b21`. Preserved external receipt/archive identifies the reviewed source. Pending wording below is historical; this acceptance is for P0-04 only, not CR closure.

Status: `review`; independent acceptance pending. Branch `cr-0001/p0-04`,
base HEAD `13853e0fe993e641083920753cc0eac24c24d9b6`.

## Selection, acceptance and baseline before code

Maintainer accepted P0-03 remediation with «Все ок. Продолжай». Its239-file
snapshot `311109593d291b6eba278d25e7ddf2bd21b968b959259787ca8142b63497bfbb`
was verified exact before edits. P0-01 and revised P0-03 are accepted prerequisites.
The approved CR queue explicitly authorizes reopening historical completed P0-04
for this slice; no other task is reopened or implemented. Preserve all worktree/
index changes and prior receipts/reports. No legitimate Git author/commit is invented.

Read gate/approval/reconciliation, task/architecture, lifecycle/planning, frontend
contracts/source and relevant prior evidence. Existing frontend uses generated client,
React state/request generations, fixed safe CSS, protected SSR/session shell and
user-only WorkspaceProvider. P0-03 exposes authenticated eligible tenant/config reads
but no active BFF tenant session or tenant-aware workspace API. Reuse framework,
navigation/components/identity and P0-03 DTOs; do not duplicate auth or finance engines.
Baseline evidence:190 aggregate tests,37 isolated PG/Redis,20 OpenAPI paths; live
P0-07 unchanged. Revalidate current frontend baseline on VM before changed tests.

## Implementation plan, scope and documentation before code

Add a same-origin typed tenant metadata client with strict runtime config validation,
bounded safe themes and scoped query keys. Add a per-mounted-session controller with
request cancellation, monotonic generations, identity/tenant/version binding and no
persistent storage. Switching/reverification/logout/revocation/error removes old
theme/content/drafts; obsolete responses cannot reappear. Do not create a global cache.
Use the existing shell and a small labeled Organization selector, first-party defaults
and second synthetic theme. Preserve all navigation/accessibility/unavailable states.

Only metadata is enabled. Protected new-source layouts must not call legacy global
workspace list/create/edit APIs: keep those components intact behind an unavailable
integration gate until P0-05/06/07 independently wire the accepted server contract.
Flags never release that gate or create financial permission. Current tenant choice
is local metadata selection, not a claimed BFF tenant switch or grant. Do not deploy
this partial stack or change live DB/images/identity/ports/domains/size/backups.

Test config injection/unknown flags/contrast, same actor A/B, slow late responses,
cleared local drafts/cache keys, revoked/failed/expired/identity-changed metadata and
session guards. Run meaningful component/controller and actual Chromium synthetic
contract-preview cases at desktop/mobile, then lint/types/build/appropriate regression.
Preview fixtures must be explicitly synthetic, isolated and incapable of banking or
financial writes; no hosted tenant acceptance claim. Document exact evidence and
remaining P0-05/06/07 integration rather than reporting all WL tests complete.

Required docs: frontend tenant/state/theme/API handoff, UI foundation, ADR-003 amendment,
runbook/tests/README/manifest/approval/roadmap and this report. Existing P0DOC-001/003
broader product/design consolidation stays proposed; no redesign/new brand decision.
Material downstream impacts continue PLAN-01-001..PLAN-08-001. Historical acceptance
does not count as revised tenant readiness; no50%/75% or closure milestone is asserted.

## Implemented components and modified files

- `apps/web/src/lib/tenants.ts`: generated DTOs/client, same-origin no-store reads,
  strict runtime page/settings/identity validation and bounded contrast-safe themes.
- `tenant-controller.ts`: session-local store, abort/deadline/generation handling,
  actor/tenant/version-bound scope keys, fresh pagination, no implicit selection.
- `tenant-events.ts`, `components/tenant-provider.tsx`: shared per-tab reset channel,
  metadata chooser, scoped theme, unmounting boundary and non-bypassable availability
  gate. Reset messages contain only a literal invalidation hint.
- Protected layout, AppShell and SessionGuard: reuse existing SSR/BFF check, navigation,
  brand and logout. Unmount old state during re-verification; clear before logout
  network operations. Remove the legacy global WorkspaceProvider from this layout.
- Onboarding/workspace-settings routes: preserve forms/components but never mount
  them until their independently accepted tenant-aware integration. Honest copy and
  unavailable state; no financial input/write is added.
- CSS: labelled44px native chooser, safe scoped variables, wrapping and existing
  desktop/mobile layout. Shared UI primitives/framework/locks stay unchanged.
- Three new unit fixture/test files plus existing navigation-test adaptation;
  dedicated Playwright config/fixture/spec and `scripts/verify-tenant-frontend.py`.

## Contracts, migrations and recovery

No API/OpenAPI/generated declaration, backend, financial model, migration, role,
grant or shared DB change. All accepted P0-03 implementation source is reused.
No default tenant is invented and no tenant is silently enrolled. Client scope
is an invalidation discriminator, never an authorization credential. Complete
server active-tenant/session and workspace/financial isolation are P0-05/06/07.

No deployment occurred, so there is no data rollback. Keep the live P0-07 runtime
while revising/reviewing this source. A future forward fix must preserve the same
invalidation and availability gates. Shared cutover still requires the separately
reviewed protected recovery procedure and independent integrated P0-07 acceptance.
Never apply partial migrations, reset data or rewrite historical migration files.

## Test evidence

Baseline: `pnpm --filter @fincopilot/web test`, exit0,11 historical tests on VM.
Changed-source frontend lint/types pass;36 component/controller/client tests pass.
All commands run from `/srv/fincopilot/source` on the designated VM with pinned
Python3.12.3, Node24.22.3, pnpm10.34.9 and uv0.13.12; no dependency updates.

| Test ID / check | Exact command / artifact | Exit | Actual result |
|---|---|---|---|
| P0-04-TEST-001/002 | `python3 scripts/verify-tenant-frontend.py` | 0 | Six Chromium scenarios, all14 routes;320/390/1440px,8 navigation links, both themes, explicit unavailable UI |
| P0-04-TEST-003 | Same preview, responsive/keyboard scenario | 0 | First-focus visible skip link, focusable main, native labelled selector and disabled consent controls |
| P0-04-TEST-004 | Same preview (`docker build -f apps/web/Dockerfile -t fincopilot-web-tenant-test:dev .` internally); `make verify` | 0 | Production Next standalone build succeeds with types enabled; ESLint/TypeScript, Ruff/mypy32 files, offline locks and generated contracts pass |
| P0-04-TEST-005 | Same preview, malicious/denied metadata and recovery scenario | 0 | Fixed sanitized error, theme/content removed, retry recovers; no private details or outbound request |
| WL-19 frontend portion | Unit controller/boundary tests plus preview late-response, history/identity/expiry and two-tab scenarios | 0 | Scoped keys/drafts/inflight isolation and two safe themes; first-party defaults reset correctly |
| WL-20 frontend portion |14 malicious config cases, feature-true gated component, preview workspace routes/settings rejection | 0 | No executable config or permission/availability from flags; zero legacy/financial fixture requests |
| Full regression | `make verify` | 0 |215 tests =138 backend +41 repository/VM/stack safety +36 web;20 OpenAPI paths unchanged |
| Real DB integration | Not rerun in this frontend-only slice | — | Accepted P0-03 receipt has37 isolated PG/Redis tests;56 backend/domain/test/contract files unchanged. This is retained evidence, not a new DB run |
| Visual review | Ignored `artifacts/frontend/tenant-{1440,390,320}.png` | — | Actual screenshots inspected on control host: chooser/navigation/content fit; disabled/unavailable states and synthetic label readable |
| Read-only runtime audit | External `cr0001-p004-final-runtime-audit.private.json` | 0 |7 healthy, no OOM, original API/web tags still match running images, original24 API +5 financial Python hashes verified; DB `p007_0004`, no tenant table,0 transactions, health/ready200, hosted tenants404 |

Final isolated run took20.3s for six Chromium cases. Preview containers and both
nonce-owned networks were removed. Shared bindings remain exactly loopback13000/
18000/18080. Final point measurement:2,362,768KiB available RAM and4,196,134,912
bytes free disk; no peak/concurrency benchmark is claimed. Build retains the
existing768MiB Node heap limit and sequential compact-VM procedure.

Final `make check` passes on251 text files. Independent JSON-schema-safe YAML
parse confirms schema1,16 unique tasks, valid specs/reports/references, no cycle,
only approved04→03 and12→07 dependency additions, and counts5 completed/1 review/
1 blocked/9 pending. Only P0-03's recorded acceptance and P0-04's authorized
reopening/review change statuses in this slice; dependency edges stay unchanged.

## Acceptance evidence (implementation versus formal decision)

| Criterion | Implementation evidence | Formal acceptance |
|---|---|---|
| All Phase0 route shells exist/build |14-route Chromium case and production build passed | Pending reviewer |
| Navigation/basic accessibility | Responsive/keyboard assertions plus screenshots passed | Pending reviewer |
| Honest demo/unavailable states | Synthetic labels, gated forms, zero forbidden API calls | Pending reviewer |
| Typed integration seam | Accepted P0-03 generated DTOs; strict runtime validators/controller | Pending reviewer; BFF integration belongs to05 |
| Report/docs/handoff | This report, runbooks, ADR amendment and coordination updated | Pending reviewer |
| Reviewed actual revision | External251-file manifest/archive/receipt, base HEAD and diff | Pending; no self-acceptance |

WL-19/20 frontend checks pass for this metadata-only submission. They do not
constitute full hosted tenant/session/financial acceptance. P0-05 must verify the
integrated BFF switch/expiry/CSRF protocol; P0-06/07 must prove server data isolation.

Meaningful failure/fix record: initial unit run had34 pass/2 fail because creating
a second local BroadcastChannel sender invalidated the switching tab too. Reuse
one subscribed per-tab channel;36 tests then passed. First isolated preview refused
Docker's `:0` unpublished internal-only binding and cleaned up. Add a separate
owned web loopback bridge, keeping API only on the private internal network.
The first browser run passed5/6; the sign-out assertion ambiguously matched Next's
route announcer. Restrict the assertion to the actual sign-out alert and rerun.
Early tool invocation/PATH/formatter mistakes ran no application changes and were
corrected; they are not passing checks.

Unit coverage includes same actor A/B, scoped keys/generations, immediate content
and draft unmount, identity changes during settings reads, denied/expired metadata,
strict-mode restart,4s deadlines even when abort is ignored, late-response discard,
paginated refresh and14 malicious config cases. Preserved global form tests test
isolated legacy components only; those forms are not reachable in the new layout.

## Security, privacy and financial integrity review

Only metadata is enabled. Runtime validators reject remote logos, HTML/CSS/control
characters, arbitrary feature keys, wrong tenant/versions and unsafe/low-contrast
values. Brand text is escaped; only an existing local icon can render. Flags do
not activate unavailable workspace forms or confer financial access. No persistent
browser storage, authorization cache, credentials or customer financial data is added.

Every scope change clears the previous theme/content/items immediately. Abort plus
generation checks prevent old success/error from restoring state; the4s deadline
fails closed. Fresh identity checks bind metadata operations; focus/pageshow/visible
tab and15s polling revalidate. Other tabs receive only a reset hint. UI cannot erase
already served data or replace server authorization. The future BFF tenant-switch
protocol/CSRF/session generation and server financial authorization require their
own P0-05/06/07 tests before this stack can be deployed.

Preview runs use fake sessions and synthetic tenant metadata, no DB/IdP/provider
credentials, and reject attempted outbound browser requests. API/web containers are
non-root/read-only with caps dropped, bounded memory/tmpfs and a nonce-owned network.
Only web has a loopback bridge/published random127.0.0.1 port. There is no live
network join, shared tag replacement, provider call, finance write or secret artifact.
Browser traces/videos/credential storage-state files stay disabled. Synthetic
screenshots are ignored local artifacts, not screenshots of a real user session.

## Documentation impact assessment

| Trigger / evidence | Documents | Action / status | Owner / next gate |
|---|---|---|---|
| Tenant state/theme/client boundary | Frontend runbook, UI foundation, ADR-003 amendment, web/client READMEs | Updated within ADR-014 scope | Independent P0-04 review |
| Legacy source UI gated; runtime unchanged | Workspace access contract foreword, frontend/root READMEs | Updated; preserve historical description | P0-05/06/07 integrated review |
| Isolated synthetic preview | Scripts/tests READMEs, this report | Updated commands, isolation and evidence limitations | P0-04 reviewer |
| Accepted03/current04 coordination | CR approval, manifest, Phase0 README, ROADMAP | Updated without graph/schema/reset changes | Maintainer acceptance |
| Broader product/design consolidation | P0DOC-001/003 in ROADMAP | Remain proposed; current provisional UI contract suffices | Maintainer before new product/UI flows |
| Financial/backend/tenant architecture | Existing accepted ADR-014/API/domain/migration docs | No change needed: contracts unchanged | P0-05/06/07 own their additions |

Required in-scope document changes are included; independent documentation gate
review remains pending. No broader product identity, role, legal, retention or
commercial decision is made. Original reports/acceptance archives remain intact.

## Rolling-wave planning assessment

Inspect HEAD plus approved CR plan0.1 and accepted239-file P0-03 baseline. Phase0
only; manifest has5 completed,1 review04,1 blocked07 and9 pending tasks. Historical
original-scope acceptance remains6/16; historical05/06 completion does not prove
revised tenant readiness. P0-03 revised acceptance is recorded against its actual
digest, P0-04 acceptance is not inferred. Projected04 acceptance is not current
completion or a50%/75%/phase-closure milestone.

Phase1–3 tenant amendments and PLAN-01-001..PLAN-08-001 impact proposals remain
unchanged. Phase1 pack/closure authorization is absent; Phase2 provisional contracts
need later reconciliation. This UI slice introduces no new downstream financial
semantics or phase pack. P0DOC-001/003 remain optional proposals; P0-07 integration
and CR closure remain hard dispatch gates. Keep4GiB/20GiB/private access and
owner-deferred ongoing backups; no infrastructure expansion/exposure is authorized.

## Handoff and independent review

P0-05 is next only after independent P0-04 acceptance and a new invocation. It must
implement the verified active-tenant BFF/session contract, fresh per-request identity
and membership checks, switching/CSRF/session invalidation and hosted tests. It must
not infer a grant from this client chooser or re-enable global workspace fallback.
P0-06 reconnects workspace/provider/forms under tenant authorization; P0-07 integrates
financial data/constraints/RLS and recovery. Retain original tests and add regressions.

P0-07 remains blocked, P0-08 gated. No self-acceptance or partial tenant deployment.
Reviewer must assess the sealed actual source/diff, evidence and documentation,
including metadata-only limitations and deferred integrated identity/financial gates.
No commit/push/PR/reviewer approval is fabricated. Legitimate author is still unset;
HEAD/index/unrelated work are preserved, and external manifests identify the source.

Review outcome: pending independent maintainer/reviewer decision.

Review checkpoint:251 LF-normalized source files are sealed externally under the
control host's private `fincopilot-cr0001-p004` directory and VM
`/srv/fincopilot/deployment-records/cr0001-p004-review`. The receipt binds the source
manifest digest/archive, preserved index/worktree patches and runtime audit. Prior
P0-03/audit/history archives are retained. Use this checkpoint rather than unchanged
HEAD alone to identify the exact reviewed implementation.
