> Subsequent maintainer acceptance: «Все ок. Едем дальше»,261-file source
> digest `f84c58ed90f2ff657c6ff7f9fb003e41c71af012b004809a7a15c364c4a3a307`.
> The original review report below and sealed receipt remain historical evidence.

# P0-06 — CR-0001 workspace isolation

Status: `review`; independent review pending. Branch `cr-0001/p0-06`,
base HEAD `13853e0fe993e641083920753cc0eac24c24d9b6`; no implementation commit.

## Selection and pre-implementation reconciliation

Maintainer accepted05 with «Все ок. Продолжай». Verified exact256-file manifest
`f42c1f0c711b90af6bf39cbbf2c1abc687b894959bf1ed3f4d9e20f48c4906e9`, original
staged patch and sole worktree before edits. Reopen06 only; preserve historical06
report, applied migrations and private source receipts. Dependency05 accepted;
03/04 contracts and005 session transaction seam inspected. Read AGENTS/CR/accepted
architecture/task/lifecycle/execution/planning and workspace/identity contracts.
Prior baseline05:216 aggregate,44 isolated PG/Redis,6 synthetic Chromium cases and
actual isolated hosted OIDC workflow. These are historical, not new06 results.

Reuse UUIDs/types, Owner matrix, deferred Owner FK, unverified business metadata,
bounded pagination, settings versions and source privacy. Adapt workspace service
to VerifiedTenantTransaction, compound tenant FKs and within-tenant Unified.
Legacy finance context is not a fallback. Use005 browser transaction through commit.

## Implementation plan, migration and recovery

Append0006 after0005. Empty install needs no mapping. Nonempty upgrade requires a
complete explicit reviewed workspace UUID→tenant UUID/owner UUID map and existing
tenant memberships. Missing/extra/conflicting mappings fail before backfill; never
infer email/name, auto-enroll or default first-party. Lock tables, preserve IDs,
backfill three tables, enforce compound FKs/non-null/immutable roots and replace
old permissive policies. Test rollback/retry, clean creation and data preservation.

Keep finance HTTP501; revoke six old runtime SQL writers until07 replaces their
unscoped internals. Financial reads inherit workspace RLS; test denial. Preserve
finance source/domain/applied SQL. Run original financial HTTP/SQL assertions in
a separate0005 regression profile with test-only legacy workspace fixture, followed
by new06 tests on a fresh database. This is historical financial evidence only,
not tenant-aware financial acceptance. No product runtime bypass/test flag.

Reconnect existing selector/forms with immutable tenant+session-generation proof,
fresh CSRF on writes, short deadlines, epoch/unmount clearing and stale-result
rejection. Tenant switch clears data/drafts. Admin/flags grant no foreign access.
Run original06 scenarios and new actual-role cross-tenant/constraint/pool/race tests,
unit/type/lint/client/build and isolated hosted workspace browser workflow.

## Documentation impact assessment

Update workspace API/security/development/ADR005, tenant/identity availability
handoff, generated OpenAPI/client, frontend/tests/scripts, README/phase coordination,
ROADMAP and this report. Root gate and historical reports/migrations preserved.
Existing P0DOC product/design/glossary proposals remain proposed; no redesign.

## Rolling-wave planning assessment

Phase0 only;5 accepted mandatory slices/16, projected6/16 if06 accepted. Historical
original-scope acceptance separate. No50%/75%/closure milestone. Phase1 specified
but unreconciled/no approved pack;2/3 provisional,4–8 concepts. Existing PLAN-01-001
through PLAN-08-001 pending. Provider/metrics/export/job handoffs retain ADR014.

## Continuation checkpoint

No conflicting worktree/agent claim observed. Backend/UI/migration are implemented.
Actual current PG/Redis tests passed33, legacy financial15, clean install1.
Final make verify passed220 cases after UTF-8 labels were repaired. One new
test URL matcher was corrected. Two hosted attempts failed before browser startup
because the extended script redeclared a variable; renamed it and added Node
syntax preflight before creating any resources. The hosted retry passed actual OIDC/workspace/tenant security checks.
These failed attempts are not counted as successful browser evidence.
Synthetic browser run found a lost failed-signout alert when the whole shell
remounted. Moved tenant workspace provider inside the protected content boundary,
preserving shell/signout state while clearing tenant workspace forms and data.
Final code/synthetic/hosted regression batch passed after that fix.
Read-only shared audit passed; next safe action is independent06 acceptance
against the immutable source receipt, not another implementation task.
Shared runtime remains original07, seven services, p007_0004,4GiB/20GiB/private.
Ongoing backups deferred; approved protected snapshot/restore and independent
integrated07 acceptance required before shared cutover.07 blocked,08 gated.
Stop06 at independent review; no broader goal restart or automatic phase work.

## Test and acceptance evidence

Implementation checks complete; independent06 acceptance pending. See final evidence below.


## Implemented boundary and changed components

New workspace_authorization.py carries full verified TenantScope/lifetime in its
internal WorkspaceScope. Service queries bind tenant+actor explicitly; Owner-only
policy is reused without expanding delegated permissions. Workspace DTOs (including business workspaces)
and scope response carry tenant_id, but request bodies forbid assignment. Existing
routes/pagination/UUID/type/settings versions are retained. Workspace routes now
require cookie-only browser_tenant_transaction, exact tenant/generation and fresh
CSRF under its session lock; finance HTTP remains501.

New additive p0cr_0006 adds NOT NULL tenant roots to three workspace tables, compound
workspace/member/tenant-user/canonical-owner/business-type constraints and immutable
root triggers. Existing constraints/indexes/UUIDs/metadata survive. Old permissive
policies are replaced, not OR-combined.0005 and all four earlier migrations remain
byte-identical. Runtime SELECT/column privileges and ENABLE/FORCE RLS are retained;
no superuser/BYPASSRLS, new role, DELETE or administrative product API is introduced.
All six old financial writer privileges are revoked; no new overload/regrant exists.
Old financial SELECT policies inherit tenant-aware workspace RLS. Full finance
schema/writer remediation stays07, not hidden inside06.

Migration CLI adds explicit guarded expand target0005 and private bounded map-file
input. Missing/duplicate/extra/wrong-owner maps or missing membership evidence fail
before tenant columns/backfill. Existing financial account↔connection and historical
allocation links cannot split into different tenants. The migration locks workspace,
membership and all eight financial tables against concurrent legacy writes. Mapping
must cover every actual workspace exactly; no implicit first-party/blanket enrollment.

The representative upgrade creates legacy personal/business roots, Owner/member/
entity metadata, an exact negative ledger with correction and historical business
allocation/classification, and9007199254740993/null balance fields. It rehearses
failed map/membership/cross-tenant-link rollback/retry, verifies the entire original
workspace JSON (minus new tenant field) and all eight financial snapshots unchanged,
then removes only its fixtures. A separate empty database proves clean head install.
No protected shared snapshot/restore/cutover is claimed; those remain07 gates.

Frontend reuses existing forms/selector, safe themes and generated client. A keyed
TenantWorkspaceProvider exists only beneath verified tenant state; tenant changes
unmount records/drafts, abort reads and invalidate late results. Immutable actor/
tenant/server-generation/version proof is passed on every request; mutation first
compares a fresh session snapshot and CSRF. Foreign-tenant DTOs reject; stale
mutation completion cannot navigate after its provider is gone. No persistent
selection/token cache, default enrollment, new visual identity or financial UI.

Verification harness explicitly separates historical0005 financial assertions
(test-only legacy workspace SQL setup and financial router fixture) from current
actual application tests on0006 and an independently recreated empty install.
No runtime flag, superuser application test or financial privilege regrant is used.

## Documentation lifecycle actions

| Trigger | Paths | Action/state |
|---|---|---|
| Tenant workspace API/DTO/proofs | docs/api/WORKSPACES.md, TENANTS.md, CONVENTIONS.md, openapi.json; generated client | Updated; generation verified offline |
| Compound FK/RLS/source privacy | docs/security/WORKSPACE_ACCESS.md (current scoped access-control equivalent), TENANT_FOUNDATION.md; ADR005 | Updated; ADR014 architecture unchanged |
| Legacy mapping/recovery/test profile | docs/development/WORKSPACES.md, TENANT_FOUNDATION.md, IDENTITY.md | Updated; shared cutover still prohibited |
| Frontend state/forms/availability | web README, docs/development/FRONTEND.md, docs/design/UI_FOUNDATION.md | Updated; existing P0DOC proposals retained |
| Quarantined finance handoff | docs/api/FINANCIAL_DOMAIN.md,07 remediation checkpoint | Updated;07 acceptance not claimed |
| Commands/current state | root/API/client/tests/scripts READMEs, ROADMAP, phase README/manifest/approval, this report | Updated within06; review state pending checks |
| Product/Phase1–8 scope | Vision/accepted ADR014/amendments/roadmap proposals | No new product change; PLAN/P0DOC items remain proposed |

No policy/financial semantic/provider/retention approval is invented. Full P0-11
security pack and future white-label commercial capabilities remain their approved
later scope. Owner-deferred ongoing backups are not overridden.


## Verification evidence — final submission checklist

Environment: existing isolated synthetic VM resources, Python3.12/Node24.22.3,
pnpm10.34.9/uv0.13.12; pinned PostgreSQL17.12/Keycloak26.8.2. No CI/PR/commit
or shared deployment is claimed. Private sanitized logs live in deployment-records
and will be copied into the immutable06 receipt on submission.

| Check | Actual result |
|---|---|
| `make verify` (verify-final2 log) | Exit0;220 cases:139 backend units,41 repository/infrastructure safety,40 web; lint, strict mypy35 modules, TS, offline locks, OpenAPI/client all pass |
| `python3 scripts/verify-backend.py` | Exit0;33 current0006,15 historical0005 financial,1 separate empty-install check;49 executions plus stopped-test-DB readiness503/liveness200 |
| `python3 scripts/verify-tenant-frontend.py` (frontend-final) | Exit0;6 Chromium cases,14 routes, two themes,320/390/1440, keyboard, malicious/late/actor/history/expiry/two-tab/failed-signout; mobile screenshot inspected |
| Production Next standalone build | Passed in fingerprint-bound test image; exact same production image reused for final browser suites |
| `python3 scripts/verify-tenant-identity.py` (hosted-final2) | Exit0 after shell-boundary correction; actual hosted login/registration/selection, four workspace types/instances, Unified/settings/versions/drafts/cross-tenant denial, revoke/suspend/TTL/logout/replay all passed |
| Read-only live audit, source preservation and final manifest | Passed: seven healthy original07 services,24 API/5 domain files unchanged, original tags, DB p007_0004/no tenants/zero transactions, loopback-only, no test resources; final manifest/seal records identify exact source |

Development failures were resolved, not counted as passes: test URL matcher omitted
query parameters; Windows default decoding corrupted Unicode labels; two hosted
scripts failed syntax before browser startup due to a duplicate variable; synthetic
two-tab signout alert was lost when shell remounted. Fixes: explicit UTF-8 restoration,
script syntax preflight, distinct variable name, safe aborted-proxy handling and
workspace-only content remount. Final results above supersede those attempts.

## Original06 and CR acceptance mapping

| Requirement | Implementation/validation |
|---|---|
| TEST-001/002 atomic Owner, personal/household/two business | Real DB rollback/deferred Owner constraint and current service tests; hosted creation/metadata workflow |
| TEST-003 selector | Tenant-scoped generated client, server scope resolution, hosted switch/Unified/settings |
| TEST-004 foreign user | Owner/RLS/service object/list/patch tests; tenant admin still denied foreign metadata |
| TEST-005 household/Accountant privacy | All four delegated roles deny, source permission independent of attribution; finance unavailable |
| TEST-006 Unified | Within one tenant only, explicit unauthorized subset rejects whole request; same actor A/B scope reuse denied |
| TEST-007 pool reuse | Same backend PID across commit/rollback/actors; no user/tenant leakage; revoked membership blocks new transaction |
| WL05/06/07/08/09/10/17/18 applicable06 scope | Compound FKs/root immutability, tenant/user proofs, no admin bypass/default, raw missing-scope denial, revocation ordering, safe branding and failed migration/retry/history preservation |
| Independent06 acceptance | Pending maintainer/reviewer against sealed source; no self-acceptance |

All original financial assertions are retained on historical0005; financial tenant
references/namespaces/writer acceptance remains07, never inferred from those tests.
Full protected shared snapshot/restore and integrated cutover evidence is deferred
to the approved07 gate, not waived or claimed complete.

## Remaining limits and handoff

Only Owner workspace operations, synthetic data, operator-enrolled tenants. No
invitations/delegation, consent engine, provider calls, financial UI, tenant portability,
partner management/domains/SSO, billing, paid/live services or public exposure.
Tenant membership history is retained; no unapproved deletion/retention promise.
POST creation remains non-idempotent: reload after timeout before retrying.

07 must consume verified workspace_authorization.WorkspaceScope and005 browser
transaction through commit, append after0006, implement financial compound parents/
targets/provider namespaces and hardened scoped writers before any regrant. Carry
all original financial assertions onto the new schema and add full WL/recovery
coverage. Original finance/domain/authorization, five prior migrations, seven old
reports and root AGENTS gate remain unchanged. Source/index evidence is preserved.

Next safe action after submission: independent06 acceptance of exact sealed source.
Only a new authorized invocation may select07 after that acceptance.08 stays pending
behind integrated07 acceptance and explicit CR closure. Broader goal remains cleared;
no unattended continuation, phase closure, shared migration or backup service.


## Review outcome

Submitted for independent06 review, not self-accepted. The261-file receipt, source
archive, original index/worktree patches, final logs and runtime audit are retained
privately on the control host and VM `deployment-records/cr0001-p006-review`.
Source manifest digest is external to avoid a self-referential report hash.
No commit/push or shared runtime change;05 acceptance is recorded separately.
