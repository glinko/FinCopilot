# INFRA-REVIEW-01 — background refresh regression remediation

Status: `review`; implementation evidence, not independent acceptance.
Branch `fix/review-background-refresh`, base
`6739c21cc0cb64b738adcfb0f2e8eec9dfca1a33`.
The maintainer reported periodic product-page flashes/scroll resets and roadmap
scroll/expansion resets after returning to a browser tab. This is a compatible
remediation within the existing review item, not a new Phase 0 task.

## Inspected baseline and plan

The public runtime is the independently source-accepted `80c5aa6`. Its immutable
checkout and applied migrations are preserved. Root AGENTS, execution/lifecycle
and phase-planning rules, review plan/manifest/report, source acceptance receipt,
tenant/session/workspace controllers, portal, and existing tests were inspected.
No P0 task is reopened or reset; P0-08 remains pending. Phase 0 remains 7/16
accepted mandatory tasks, below the next-phase planning trigger.

Code inspection found two independent causes: SessionGuard unmounted protected
children before every focus/pageshow session check; TenantController recreated
its scope and published loading on every healthy 15-second metadata check.
Workspace refresh also cleared its ready view. An existing focus test explicitly
required discarding a draft even when the same session was verified; that test
describes historical behavior and must be replaced by both preservation and
actual invalidation cases. No baseline browser reproduction is claimed here.

Discovery began on local `860e6c0`. A fresh authorized GitHub read/fetch found
PR #1 already merged by the maintainer into `cr-0001/p0-07` as `6739c21`.
Its source tree is byte-identical to `860e6c0`; no user edits were overwritten.
The fix moved to a separate branch based on that actual merge. Main is unchanged.

Reuse the existing session, scope proofs, APIs, design and manifests. Keep the
verified DOM during bounded routine checks of the same context; retain the exact
tenant scope only when actor, session generation, tenant/member/settings versions
and validated configuration match. Explicit tenant selection still creates a new
boundary. Observed identity/grant changes, logout/reset, malformed data, failed
checks and deadlines still clear protected state and discard late responses.
Refresh workspace/project grants and note lists after healthy session checks;
keep same-role drafts, filters, expansion and scroll. Clear notes on project-role
changes or failed grant refresh; invalidate per-note preview/history on version
changes. Server authorization and mutation proofs remain authoritative.

## Validation and publication gates

Add regression cases for stable DOM/drafts, healthy repeat checks, coalescing,
actual actor/context changes, denied/error/malformed/deadline checks, late
responses, workspace denial and project-role changes. Run complete frontend unit,
lint, type checks and production build; use an isolated loopback Chromium preview
for actual 15-second polling, tab-return, scroll and expansion checks. Synthetic
transport evidence must remain distinct from real OIDC/financial isolation proof.
Preserve human reviewer passwords and public service availability during checks.

No DB, backend, migrations, DNS, ingress policy, financial data, passwords or public
runtime changes are included. Reuse the existing reviewed release/recovery system.
Prior source acceptance covers only `80c5aa6`; publication of this candidate requires
independent source acceptance under AGENTS §4.7 and the controlled deployment gate.
No source or task self-acceptance is permitted.

Documentation impact: update this focused evidence record, link it from the main
report, maintain the current manifest, and document background-check semantics in
portal security/architecture and workspace security. Preserve historical reports
and acceptance receipts. Deployment and recovery procedures remain applicable:
frontend-only, same schema/API, rollback to the previous web image is compatible.

## Results

The production web image built successfully through the existing pinned Dockerfile
and production-source fingerprint guard. The final isolated Chromium UI run passed
all **8** scenarios, including two actual 15-second polling rounds, business form
fields, retained DOM identity and scroll within two pixels, roadmap phase/task
expansion, author filter/draft and tab return. Existing negative theme, foreign
scope, cross-tab reset, logout, actor change, history and expired-session cases pass.
These are explicitly synthetic transport checks, not hosted-authentication proof.

Initial new unit run: 63 passed, two failed. The note-failure case exposed a race:
a concurrent progress success could restore content after invalidation. Added an
access epoch and a current-request check before publishing late tenant settings.
The old late-response test was adjusted to use explicit reset/reload cancellation
instead of cancelling a routine check. The corrected intermediate run passed65.
Two browser iterations exposed obsolete DOM-removal assertions and ambiguous
Playwright label selectors, plus a missing explicit unavailable login route in the
UI-only fixture. Corrected fixture/tests; failures are preserved in private logs.
No security assertion was skipped or real login replaced by simulated acceptance.

Final `make verify` exited0 on fincopilot-dev: **177** backend unit tests,
**51** repository/Proxmox/infrastructure cases and **66** frontend unit tests
(294 total), mypy43 files, Python/web lint, both TypeScript checks, offline frozen
locks and generated OpenAPI/client comparison passed. The unchanged
`tests/review-profile.mjs:211` has one existing unused-variable warning, no lint
errors. Windows `python scripts/check_repository.py --syntax` also passed326 files.

The actual disposable Keycloak/PostgreSQL/Redis workflow exited0. It additionally
verified a real workspace-edit draft/DOM/scroll across32 seconds, roadmap
draft/expansion/filter/scroll after tab return, and actual project-role downgrade
without page reload. Existing PKCE/registration/CSRF/stale proof, A/B and Owner
scope, exact financial values/null balance, foreign/admin denial, membership
revocation/suspension, persistent feedback, logout/replay and real Redis expiry
checks passed. No human account, password, shared realm or review DB was used.

After final documentation/status updates, VM hygiene passed326 source files,
seven repository cases and four snapshot/reopened/staleness cases passed again.
`git diff --check` passed; server/domain/operator/infrastructure and Phase0 history
paths have no diff against the merged baseline. Final source revision is recorded
externally in the fix PR, avoiding a self-referential hash in this report.

Commands on the VM: `make verify`; the retained private resource wrapper
`python3 /srv/fincopilot/deployment-records/refresh-preview.private.py` and the same
command with `--hosted`. The wrapper invokes the existing
`scripts/verify-tenant-frontend.py` / `scripts/verify-tenant-identity.py` main
functions under both resource/operation locks. It temporarily stops only the
dedicated review scanner/timer for RAM and restores their prior state in finally;
uploads remain quarantined. Full logs are retained privately as `refresh-verify.log`,
`refresh-browser-final2.log` and `refresh-hosted.log`; earlier failed runs remain.
Test artifacts use synthetic inputs, without credentials or browser recordings.

Tested production web image ID:
`sha256:b7ddd14a066218bc3a3713148ba0848b1a5d483636f38ba0f881f93c35e0ad3c`.
The image fingerprint matches final application inputs; subsequent report-only
changes do not modify those inputs. All six existing public review services remain
healthy with unchanged uptime. Scanner, scan-queue and backup timers are active;
free disk is4,359,532,544 bytes at the post-check observation, above the existing
4GB floor. Dedicated temporary resources were removed; no shared service restart,
resize, broad prune, DB reset, credential change or public promotion occurred.

No public authenticated test of this new source, new source acceptance or final
task acceptance is claimed. No full financial DB-suite/restore rerun is claimed:
backend, operators and eight migrations are byte-unchanged; prior accepted evidence
is retained, and the real isolated financial/identity regressions above were rerun.

## Controlled publication and rollback handoff

1. Independent maintainer reviews the exact fix revision and its evidence in a new
   PR against the actual merged `cr-0001/p0-07` baseline. Source approval is distinct
   from final acceptance of INFRA-REVIEW-01. Do not reuse the80c5aa6 approval.
2. Preserve the existing read-only80c5aa6 operator checkout; prepare a separate
   immutable checkout/release record for the approved candidate and bind the tested
   web image by ID/fingerprint. The accepted API and all eight migrations remain
   unchanged. Keep current RootNode scope modes/expiry, DNS and other proxy routes.
3. Use the existing operation lock, capacity checks, short validated ingress
   maintenance503 receipt and verified consistent encrypted recovery procedure.
   Never deploy directly from the mutable source directory or overwrite dev state.
4. Run the guarded approved-revision deployment, same-schema compatibility checks
   and health/HTTPS/anonymous-denial smoke tests; publish metadata only on success.
   Recheck the reported UI scenarios against the published release with authorized
   reviewer access, without resetting any human password. Do not equate isolated
   browser proof with a new public authenticated test.
5. Atomically select the accepted immutable operator source for stable jobs and
   verify scanner/backup job guards after promotion. Preserve notes, blobs and data.
   If validation fails, restore the previous accepted web/config/release selection
   through the existing compatible rollback; no down-migration or DB reset.

This handoff uses the existing runbook and approval guards; it introduces no new
deployment system or external infrastructure change. Publication remains gated.
