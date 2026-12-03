# CR-0001 reconciliation — white-label readiness and tenant isolation

> Subsequent decision: revision0.1 approved by the maintainer. See [approval record](../CR-0001_APPROVAL.md) and [current P0-03 remediation](P0-03_CR-0001_REMEDIATION.md). The audit and pending fields below are preserved historical evidence; implementation/CR closure remains pending.

**Plan revision:** 0.1, 2026-12-02. **Status:** awaiting maintainer approval.
**Auditor:** Codex; implementation agent, not an independent acceptance reviewer.
**Base:** `phase-00/p0-07`, HEAD `13853e0fe993e641083920753cc0eac24c24d9b6`.
**Development baseline:** all existing P0-01–07 implementations, preserved in place.
**Formal state:** P0-01–06 `completed`, P0-07 `review`, P0-08–16 `pending`.
**Decision / approved revision / independent reviewer:** pending.

This is a documentation-only audit and candidate remediation plan. It neither
accepts P0-07 nor reopens any task. The maintainer's description of implementation
completion establishes the development baseline; it does not supply the missing
revision-bound independent acceptance. P0-08 is the next scheduled task, **not an
eligible dispatch** while the CR gate or P0-07 acceptance is outstanding.

## 1. Baseline, authority and evidence

### 1.1 Discovery and preservation

The source is `C:/Users/user/FinCopilot`, not the unrelated `gpu` checkout. The VM
source is `/srv/fincopilot/source` on `fincopilot-dev`. Both remain on the branch/HEAD
above. There is one registered local worktree; no conflicting development process
was observed during this audit. No agent was delegated. The worktree contains the
existing staged/untracked implementation aggregate; it is not represented by HEAD
alone. No commit, author identity, push, merge, reset, deployment or task transition
was manufactured. Preserve the current index as well as working/untracked files.

The immutable P0-07 review manifest contains217 files, digest
`1637be83215d0affa2bf3e1b993916a5f9b9fa0e006d35c9be02293a90aa62bc`.
All217 VM source hashes matched it during the audit. Before the coordination notice,
the only changed local baseline path was the explicitly authorized AGENTS gate.
Existing source, applied migrations, seven historical reports and their receipts
remain intact. The resulting audit changes are listed in §9. No CR document or gate
was deployed to the VM; this run changes local documentation only.

The request packet was absent locally. It was retrieved read-only through the GitHub
connector from `glinko/FinCopilot`'s default `main` branch and added at its nine
previously absent paths. Nothing was fetched/merged over the implementation checkout.
Packet documents remain **Proposed**, with their original contents and blob identities
recorded in Appendix A. A proposal is not an accepted architecture or provider right.

Read root AGENTS, request/start documents and all seven linked packet documents;
the execution, documentation lifecycle and phase planning protocols; project vision
(particularly13–16); relevant Phase0 models/security/API/ADR/test/DoD sections;
all16 task specifications and seven actual reports; relevant Phase1–3 provider,
scope, analytics, expense-disclosure and migration contracts; existing ADRs,
runbooks, code, migrations, generated contracts and tests. There is no nested
FinCopilot AGENTS override. The startup record does not authorize other projects.

### 1.2 Acceptance ledger

| Task | Evidence actually found | Acceptance interpretation |
|---|---|---|
| P0-01 |75-file manifest `d79ce79be893c3aacf94560650b707be8ef90f391ed87ed8fe0939395ce67f5e`; report records maintainer chat acceptance |Accepted original repository scope |
| P0-02 |90-file accepted manifest `6b0bc83e85717ab8c8bab974e575a12fae0edd1ee99c48178a9ccee3e4763fef`; report records acceptance |Accepted compact synthetic infrastructure scope |
| P0-03/04 |P0-03 review125-file digest `8a749b8d48215548e1fca124c55ab786bd53439019ef6b3f43889974baa27fad`; accepted combined167-file digest `17d1dc698d0426435dc63aea149433c3b31c6c87a1e67114a452c17679847e06` |Accepted original backend/frontend scope, not CR amendments |
| P0-05 |180-file accepted digest `fe17cbe06f97968e9585b4f4b33659cc5d708380926d0454170f831f25da45b0`; report records acceptance |Accepted original global OIDC/BFF identity scope |
| P0-06 |196-file accepted digest `dc66b04822f2938fca08299dd61905e0a5d0660ee6df54c4118e6720cb360421`; report records acceptance |Accepted original Owner/workspace isolation scope |
| P0-07 |217-file review digest above; report and manifest explicitly `review`; no subsequent independent acceptance record |Implemented/deployed original model; acceptance pending and evidence insufficient for CR tenant scope |

Source manifests/receipts are outside Git under the operator deployment records and
control task directory. P0-05/06 `accepted-source` aliases exist on the control host;
the VM retains equivalent `review-source` manifests with identical digests, verified
here. This naming difference does not manufacture a missing approval. Historical
reports carry the chat decisions, not independent CI/PR signatures. Preserve both.

All nine existing numbered ADR files still say Proposed/pending review. Task chat
acceptance does not justify silently relabeling their independent decision status.
Reconcile this documentation debt during approved integration/independent review.
ADR-006/009/011/013 are reserved by the Phase0 ADR catalogue despite absent files.
**Recommend ADR-014** for the tenant decision, subject to approval; do not take
ADR-013, which is reserved for initial provider selection.

### 1.3 Current implementation inventory

| Component | Inspected implementation / evidence | Reuse and missing boundary |
|---|---|---|
| Repository/toolchain |Root uv/pnpm workspaces/locks, Makefile, hygiene/safety scripts, API/web Dockerfiles |Reuse monorepo, pins and build tooling; no product forks |
| Identity |`identity.py`, `oidc.py`, `sessions.py`, `auth_routes.py`, `p005_0002_identity.py` |Stable issuer+subject UUID, signed-token checks, hosted code/PKCE, encrypted short Redis BFF sessions, CSRF/logout; no organization membership or active-tenant context |
| Request/session |`database.py`, `authorization.py`, `workspace_routes.py`, `finance_routes.py` |Explicit transactions, bounded pools, rollback teardown and parameterized user GUC; misleadingly named `TenantTransaction` has only session/user_id |
| Workspace |`workspaces.py`, `p006_0003_workspaces.py`, provider/forms/selector UI |Atomic Owner membership, business type FK, stable UUIDs, settings versions, source authorization; no tenant parent |
| Finance |Pure package and `finance.py`, `finance_contracts.py`, `p007_0004_finance.py` |Exact Money, immutable source history, independent decisions, idempotency/optimistic locks, eight financial tables, exact-set triggers; no organization boundary |
| DB security |Actual catalog plus source migrations |11 protected tables ENABLE/FORCE RLS (3 workspace +8 financial); app non-superuser/non-bypass/non-owner; financial SELECT +6 fixed writers, no direct financial DML |
| Frontend/state |WorkspaceProvider, SessionGuard, workspace forms/client, fixed tokens/global CSS, generated client |`no-store`, request generations, focus/session revalidation and responsive shell reusable; no tenant-aware identity/cache/state or configurable tenant theme |
| Redis/non-DB |Session keys `fc:<instance>:auth:<kind>:<digest>`; local RabbitMQ |Identity auth/revocation is platform-scoped; no implemented financial cache, tenant lock namespace or jobs |
| Workers/CI/security |`workers/README.md`; no worker package or `.github/workflows`; only workspace access security document |No Celery worker, automated CI, consent/audit-event implementation or final threat model; these are pending task deliverables, not regressions |

### 1.4 Read-only runtime and test observations

On2026-12-02 about17:24–17:30 UTC, SSH inspection used PostgreSQL's existing local
socket as `fincopilot_migrator`, `psql -X -w -v ON_ERROR_STOP=1`, inside **BEGIN READ
ONLY / COMMIT**. No env file, token, password, session payload or private financial
row was retrieved. Queries read guard, version, table/policy/function/role metadata
and counts only. No migration, fixture insert, backup or infrastructure restart ran.

Observed: guard=`development/synthetic/fincopilot-dev`; head=`p007_0004`; seven
running healthy services. `users=1`; workspaces, memberships, business_entities
and all eight financial tables each have0 rows. No `tenant_id` column exists in
`app`. Thus there is no populated shared financial ledger to infer a backfill from
today, but empty financial tables do not prove future migration correctness.
Identity metadata was deliberately not inspected; operator classification and an
explicit enrollment/mapping decision remain prerequisites before copying data.

Actual `fincopilot_app` and migrator flags: not superuser, BYPASSRLS, CREATEDB or
CREATEROLE. The migrator owns the app tables and has an explicit trusted maintenance
policy. It is not a tenant/platform administrator role exposed to the product.
All six financial writers are SECURITY DEFINER, owned by migrator with fixed
`pg_catalog,pg_temp` paths; generic helpers/trigger functions are not executable by
the app. These trusted functions must be audited separately from ordinary RLS.

| Audit command / scope | Exit / actual result |
|---|---|
| Git status/HEAD/branch/worktree discovery; old source manifests/hash comparison |0; preserved implementation baseline and historical receipts identified |
| Read-only catalog/guard/count/function/role queries above |0; current head/roles/RLS and absence of tenant columns verified |
| `PYTHONDONTWRITEBYTECODE=1 uv run --frozen --no-sync pytest -q -p no:cacheprovider tests/backend/unit` on VM |0;117 passed in7.68s |
| `pnpm --filter @fincopilot/web run test` on VM |0;11 passed,4 files |
| Safe `js-yaml` JSON_SCHEMA parsing of current manifest and in-memory candidate graph |0;16 unique tasks, current and proposed hard/combined-start graphs acyclic; candidate not persisted |
| Final local `python -X utf8 scripts/check_repository.py`, diff/preservation/blob checks |0;227 text files, no hygiene/link/heuristic-secret errors;215 baseline paths unchanged, only AGENTS/ROADMAP updated;9 packet blobs match GitHub; old AGENTS instructions retained |

The P0-07 report records the earlier169 aggregate unit/safety/component passes,
29 isolated real PG/Redis cases, stopped-test-DB scenario, runtime hashes/pins,
infrastructure restart and hosted browser regressions. Those records were inspected;
they are **historical original-scope evidence**, not fresh CR or cross-tenant results.
The DB integration, build, hosted registration/logout and restart suites were not
rerun during this audit: no code changed and they mutate test resources or live
synthetic identity/runtime state. New WL tests do not exist and are not passed.

## 2. Gap analysis and P0-07 adaptation

These are new CR requirements against a functioning workspace baseline, not evidence
of an observed cross-tenant breach. Two organization records do not exist today;
no attack fixtures or financial rows were inserted to simulate them in the live DB.

| Finding | Actual path/behavior | Required adaptation / risk |
|---|---|---|
| CR-G01: organization root missing |No tenants, tenant_memberships or tenant_settings |Explicit first-party and second synthetic tenant; membership/lifecycle and safe configuration; no null/magic/default tenant |
| CR-G02: user-only context |`TenantTransaction`, `AuthorizedScope`, `check_scope` compare user only; GUC is `fincopilot.user_id` |Verified immutable tenant+actor+scope/generation context; same person in A/B must not reuse A's scope in B |
| CR-G03: identity grants absent |OIDC validates global identity; sessions have token/CSRF/jti/expiry but no active organization |Explicit membership enrollment, selection, suspension/revocation and switch policy. Login/email/host/branding is not enrollment |
| CR-G04: Unified is global to owner |`resolve_scope` collects all workspaces owned by user |Limit every list/object/aggregate/mutation and Unified to exactly one verified tenant plus existing Owner checks |
| CR-G05: FK integrity is not tenant integrity |Account connection FK is `(connection_id,provider)`; allocation destination independently references workspace UUID |Same actor owning spaces in future A/B could link a connection/account or exact allocation across them; same-tenant DB constraints and source/target checks required |
| CR-G06: source namespace too narrow for organizations |Connection UNIQUE `(provider,namespace,external_id)`, namespace derived from global user UUID |Same person/external ID cannot be independently represented in A/B or different verified mock connector namespaces; add tenant + verified provider environment/config namespace without changing stored source IDs |
| CR-G07: RLS lacks tenant/membership lifecycle |Owner policies reference `authenticated_user_id()` only |Combine active-tenant/member check with existing Owner rule; wrong/missing tenant must deny even when user owns both sides |
| CR-G08: privileged writer bypass risk |`finance_require_owner` and6 writers execute under maintenance owner's ALL policy |Explicit active tenant/member and same-tenant checks in every writer/helper, before lookup/return; RLS additions alone cannot fix them |
| CR-G09: stale UI and configuration |Workspace state keyed by workspace/identity only; SessionGuard deliberately preserves same-version drafts while verifying |Clear tenant-sensitive state/drafts on tenant change, reject late responses, bind requests/mutations to context generation; add validated theme seam without redesign |
| CR-G10: non-DB scope not yet defined |Platform auth Redis prefix; no jobs/data caches |Keep truly global auth state global, scope future financial caches/locks/idempotency/jobs by verified tenant and authorization; no blanket Redis rename |
| CR-G11: recovery prerequisite absent |Owner deferred backups; downgrade refuses destructive history removal |Obtain specific synthetic migration backup/restore approval and prove recovery before shared-DB changes; no automatic override of prior decision |

### 2.1 Retain the financial core

Reuse `money.py`, deterministic validation and economic semantics unchanged: signed
int64 minor units, explicit USD/2 and EUR/2 support, no floats/bools, overflow,
implicit rounding/FX or mixed-currency math, canonical string JSON and exact Decimal
parsing. Money itself does **not** need a tenant field; access roots/references do.
Preserve negative outflow/positive inflow and original provider sign representation.

Reuse source facts vs classifications; confidence/null handling; independent source,
allocation and classification revisions; confirmed-user precedence; metadata-only
correction behavior; material amount/removal reopening; snapshot idempotency/null
available/credit-not-cash semantics. Reuse row locking, expected generations,
`IS DISTINCT FROM` null rejection, atomic set/header/entries, exact numeric sums,
deferred constraints and one-statement consistent detail. Add tenant checks around
these controls; do not replace them with UI validation or a second financial engine.

### 2.2 Proposed schema mapping (new migrations only)

Recommendation: explicit `tenant_id` on all existing workspace/financial rows, with
compound parent/target FKs. This small schema has multiple access roots and privileged
writers; explicit uniform keys are easier to audit than a mixture of parent-derived
exceptions. A proven equivalent design may be approved, but is not silently substituted.

| Existing entity | Proposed tenant-consistent relationship; preserved identity |
|---|---|
| `users` |Remain minimal global issuer+subject identity; no duplicate per-tenant users or email linking. Own-identity bootstrap stays separate from financial context |
| `workspaces` |Non-null immutable tenant root; UNIQUE `(tenant_id,id)`; preserve global UUID, type, owner and settings version |
| `memberships` |Keep actual table name. Bind workspace and user to same tenant through tenant_memberships; keep Owner/deferred canonical-owner FK and unsupported-role denial |
| `business_entities` |Tenant+workspace+business-type FK; preserve UUID, metadata and unverified status |
| `connections` |Same-tenant workspace and verified mock provider-namespace reference; keep UUID, external ID and original actor namespace |
| `accounts` |Tenant+connection/provider FK and tenant+source-workspace FK; connection and source spaces may differ **within** tenant with independent authorization |
| `transactions` |Tenant+account+source-workspace+currency lineage; preserve canonical UUID/external ID and all three generations/pointers |
| `transaction_versions` |Tenant+transaction+source+currency FK; current-source revision FK includes tenant; preserve every reported fact/date/status/source sign/revision/time |
| `allocation_sets` |Tenant+transaction/source version lineage, actor reference and stable header UUID/revision; keep exact historical source amount |
| `transaction_allocations` |Tenant+set/source/currency FK **and** tenant+destination-workspace FK; keep entry UUID/ordinal/purpose/amount; exact conservation unchanged |
| `classifications` |Tenant+transaction/source revision FK, valid historical actor relationship; tenant+effective-pointer lineage; preserve provenance, confidence and decisions |
| `balance_snapshots` |Tenant+account/source/currency/account-type FK; preserve UUID/ref and all nullable amounts/times; no fabricated cash |

New minimal roots: `tenants`, `tenant_memberships`, `tenant_settings`. Recommend a
small `provider_namespaces` relation owned by the P0-07 identity seam (reviewed exact
name), containing only synthetic mock tenant/environment/configuration namespace
references. It gives connection references a DB-enforced tenant parent before P0-08;
it is not a provider SDK, secret store, profile lifecycle or premature gateway.
Keep the existing connection actor namespace; never relabel it as a verified upstream
profile. P0-08 extends this seam, not a parallel configuration system.

Add connection uniqueness such as
`(tenant_id,provider_namespace_id,namespace,external_id)` with verified provider,
environment and connector identity in the referenced namespace. Remove the old
global-user connection uniqueness **only after** replacement validation: leaving
it would still reject legitimate A/B duplicates. Account/transaction uniqueness
can retain compatible existing globally unique parent UUID keys and additionally
use tenant-consistent compound references. Do not merge by amount/date/merchant,
rewrite external IDs or assume one provider profile per user/workspace/tenant.

Workspace membership requires a tenant membership record, not an always-active FK:
revocation must remain possible without deleting history. Active status is checked
at use. Historical financial actors may need retained inactive membership evidence;
never grant current access merely because an actor appears in history. Ambiguous
actors/mappings fail migration rather than being repaired with blanket membership.
No new consent/grant/transfer/expense/tax/AI tables are implemented by this plan.

### 2.3 Policy and runtime contracts to approve

1. Retain verified OIDC identity and the current role restrictions. An authenticated
   identity may have zero, one or several explicitly authorized tenant memberships.
   A new login with none gets no workspace or first-party fallback. Existing demo
   enrollment needs an approved explicit allowlist/flow, not email/domain inference.
2. Resolve exactly one active tenant from a selector and authoritative membership.
   Bootstrap only the caller's minimal eligible memberships/config metadata through
   a narrow policy/query. Tenant admin has no customer workspace rights. Do not expose
   all users/organizations to solve membership lookup or create recursive RLS.
3. Extend transaction context with tenant+actor; bind both via parameterized
   transaction-local `set_config(...,true)` inside the protected transaction.
   Missing/malformed/mismatched context fails closed. Repositories check both
   context identities and include tenant predicates as well as source scope.
4. Replace/alter original application policies with tenant **AND** Owner/membership
   predicates. Adding a permissive tenant policy alongside old Owner policies would
   combine with OR and is unsafe. Retain narrow write-column rights, no tenant/owner
   reassignment and no app membership in the maintenance role.
5. Recheck tenant and membership lifecycle in all6 writer functions and helpers;
   tenant-qualify every source/target lookup, immutable link and idempotency result.
   Review hardened paths, qualified SQL, error sanitization and revoked PUBLIC grants.
   Revoke/drop obsolete callable signatures at cutover: old overloads must not remain
   an unscoped write path. Deferred triggers and composite FKs protect all relationships.
6. Define consistent membership/tenant suspension vs writer locking so a revocation
   transaction cannot complete while a later unauthorized writer commits. Lock/recheck
   boundaries and permitted race outcomes need real PG tests, not cached role claims.
7. Bind BFF active selection/context generation to current server membership and
   revalidate each protected request. Reject mismatched selectors/token/session scope;
   do not invent a tenant claim in existing global Keycloak tokens. Rotate/invalidate
   switch-sensitive CSRF/state and prevent a delayed A form from writing in B.
8. Preserve global login state, JWKS cache and global token revocation where truly
   tenant-independent. Tenant-derived financial keys require tenant/actor/permission
   scope/version. Changing logout/revocation keys to tenant-only must not revive the
   same global bearer token in another tenant. No financial cache exists to replace.
9. Tenant switch clears sensitive stores, rendered records, form drafts and in-flight
   generations; same-tenant verification may preserve valid drafts as today. API
   errors remain sanitized404/403 according to the approved convention, with no
   foreign IDs/counts/config in responses. Frontend guards remain UX controls.
10. Safe theme settings are bounded display text, local approved asset IDs and known
    validated color/design tokens/feature keys. No arbitrary HTML/JS/CSS, remote-logo
    fetch, unsafe URLs or user-supplied issuer. Platform availability, authorization
    and consent are checked independently of flags. No lending or payments toggle.

## 3. Impact and proposed transitions for all Phase0 tasks

Impact labels below are report labels, not manifest states. Proposed transitions
require approval and occur **sequentially for the authorized task**, not as a reset
of all historical acceptance. All original tests remain acceptance obligations.

| Task / current state | Classification | Exact repair or reuse / affected paths | Proposed state and dependency action | Independent review / regression |
|---|---|---|---|---|
| P0-01 completed |documentation_only; compatible_reuse |Reuse layout/locks/hygiene/financial rules. Gate installed in AGENTS; register approved CR/ADR/docs later |Keep completed; no implementation reopening or dependency change |Maintainer reviews gate/docs diff and preserved baseline |
| P0-02 completed |needs_revalidation; compatible_reuse |Keep Compose/private network/DB roles/limits/SSH. Verify role grants/recovery test environment and disk for migration |Keep completed; no new VM/DNS/resize. Backup approval is a migration prerequisite, not fabricated prior infrastructure acceptance |Read-only role/health evidence now; recovery/persistence/role regression after approved changes |
| P0-03 completed |needs_remediation |Add tenant foundation/context/lifecycle primitives and minimal schema, bootstrap policy, bounded config reads; `authorization.py`, DB/DI/errors/OpenAPI and tests |On authorization completed→reopened→in_progress→review→independently completed; retain hard/start `[P0-01,P0-02]` |Context/missing selector, errors, pool cleanup; review minimal schema/primitives separately from final financial integration |
| P0-04 completed |needs_remediation |Extend WorkspaceProvider/SessionGuard/client with tenant-generation seam and safe first-party/second theme; preserve UI/components and unavailable states |Same authorized remediation lifecycle; propose adding P0-03 to hard/start dependencies for backend config/context contract |Two themes, no injection/flag privilege, cache/in-flight switch and responsive/accessibility regressions |
| P0-05 completed |needs_remediation; compatible_reuse |Reuse OIDC/issuer+sub/PKCE/cookies/CSRF; add explicit enrollment/tenant selection, session lifecycle and revocation integration |Same lifecycle; keep hard/start `[P0-02,P0-03,P0-04]` |Multi-membership, forged selector/mismatch, suspend/revoke, no admin finance; actual hosted identity regression |
| P0-06 completed |needs_remediation |Tenant-bind workspaces/memberships/business entity; atomic Owner/compound FKs/RLS and tenant-local Unified; preserve UUIDs |Same lifecycle; keep hard/start `[P0-05]` |DB/UI/API object/list/count/aggregate/mutation/pool denial including one user in A/B; original Owner behavior |
| P0-07 review |needs_remediation; blocked promotion |Preserve pure core; extend8 tables/references, provider namespace, repositories,6 writers/helpers/triggers, DTOs and migration tests |After approval review→blocked pending prerequisite acceptance; then ready→in_progress→review→independently completed. **Not completed→reopened:** no recorded original acceptance. Keep hard/start `[P0-03,P0-06]` |All original financial tests plus applicable WL-01–20, representative legacy upgrade/recovery and independent CR review |
| P0-08 pending |amend_pending; blocked dispatch |Tenant-aware typed provider context/config reference/registry/Mock isolation; no external calls |Keep pending and hard/start `[P0-07]`; require explicit recorded CR closure as additional gate |WL-21 and contracts from revised accepted P0-07 |
| P0-09 pending |amend_pending |Research white-label/embedded rights, disclosures, namespaces, deletion, billing/subprocessor limitations as verified/unknown/unsupported |Keep pending; hard `[P0-01,P0-08]`, start `[P0-01]`; preliminary work only if separately assigned |WL-22; vendor selection remains provisional absent evidence; no paid/live pilot |
| P0-10 pending |amend_pending |Extend six original personas with two tenant fixtures, one shared identity explicitly enrolled in both, valid namespace collisions and scoped seed/reset |Keep pending; hard/start `[P0-07,P0-08]` |WL-23; deterministic outputs/retry; no real data or cross-tenant reset |
| P0-11 pending |amend_pending; preliminary review needed |Threat/data/access/consent/retention/audit/support/offboarding docs and enforcement must cover tenant boundary |Keep pending; retain all original hard/start dependencies. Authorize an early **bounded review** if needed; do not make final P0-11 a P0-07 prerequisite |WL-05/09/26 plus original consent/audit/race tests; final evidence after P0-12/13 integration |
| P0-12 pending |amend_pending |Verified service tenant/purpose, same-tenant references, lock/retry/idempotency scope and transaction reset; no end-user impersonation |Keep pending; propose append P0-07 to hard/start `[P0-02,P0-03]` |WL-24, runtime role, crash/retry/revoke; no worker implementation exists to reopen |
| P0-13 pending |amend_pending |Extend allowlisted logs/correlation/audit scoping, bounded metrics and privacy tests; no tenant/customer labels or public monitoring |Keep pending; hard/start `[P0-03,P0-12]` unchanged |WL-25; use actual future worker/config data flows |
| P0-14 pending |amend_pending |Create planned pipeline, not repair a nonexistent workflow; add tenant fixture/PG role/upgrade/UI/security checks and private caching policy |Keep pending; original hard list and start `[P0-01]` unchanged |WL-26; no early final-acceptance dependency back to P0-07 |
| P0-15 pending |amend_pending |Integrate two organizations/themes/financial histories and authorized first-party UX; label synthetic data; preserve original E2E obligations |Keep pending; existing dependencies unchanged |WL-27 plus original consent/demo/worker/infrastructure/E2E |
| P0-16 pending |amend_pending |Review original25 DoD criteria, tenant DoD/WL catalogue/ADR/current receipts and downstream handoff |Keep pending; hard/start `[P0-15]` unchanged |WL-28; separate CR, Phase0 closure and Phase1 authorization |

Changing the new scope does not prove the old implementation was defective. Reopened
P0-03–06 retain their original acceptance ledger; they obtain new acceptance for
the added tenant obligations. If evidence of later P0-07 acceptance appears, inspect
its exact revision/scope and propose the appropriate reopening instead of guessing.

### 3.1 Exact candidate manifest deltas — not applied

Keep `schema_version:1`, IDs/order/status vocabulary and denominator16. No new
implementation IDs or task renumbering are recommended. Candidate dependency values:

```yaml
# After approval only; both dependency lists change for these two tasks.
P0-04:
  dependencies: [P0-01, P0-03]
  start_dependencies: [P0-01, P0-03]
P0-12:
  dependencies: [P0-02, P0-03, P0-07]
  start_dependencies: [P0-02, P0-03, P0-07]
```

All other dependency/start lists remain exactly as now. P0-07 already transitively
depends on P0-01–06, so no redundant backward edge is needed. P0-11/14 retain their
late dependencies; adding them before P0-07 would create cycles. Safe parser and
DFS validated both current and candidate hard/combined-start graphs without writes.

On each authorized remediation, propose its manifest `report` pointer becomes
`reports/P0-03_CR-0001_REMEDIATION.md` (analogously P0-04/05/06/07). Each new report
must link the original report/receipt, new approved scope and its revision-bound
review. Leave original report files unchanged. Create the new report before its
new status/pointer is used. Pending-task report paths remain unchanged. Do not
instantiate empty remediation reports/specs or statuses during this audit.

## 4. Architecture decision and minimum scope for approval

Recommend proposed ADR-014: one shared application/database, explicit tenant roots,
compound constraints/RLS and scoped non-DB resources, using the current modular
monolith. Amend tenant-related portions of ADR-004/005/007/008/010; retain their
financial/identity/infrastructure core. The supplied temporary ADR remains Proposed
until its reviewed number/scope is accepted. Per-tenant database/schema deployments
remain a possible future enterprise option; product forks and a premature routing
platform are unnecessary for this synthetic foundation.

Decisions the maintainer must approve for this specific plan revision:

| ID | Recommendation / decision required |
|---|---|
| CR-D01 |Approve shared-DB tenant boundary, global issuer+subject identity, explicit first-party tenant and independent synthetic tenant, no cross-tenant Unified/links |
| CR-D02 |Approve targeted P0-03–06 remediation and P0-07 review return, report pointers and two dependency deltas; preserve original acceptance |
| CR-D03 |Approve per-request verified active membership, no default tenant, explicit enrollment/switch and no admin financial bypass; review revocation/commit locking and session-switch semantics |
| CR-D04 |Approve explicit tenant columns/compound FKs on11 protected tables and minimal mock provider namespace relation; preserve all source identities and financial logic |
| CR-D05 |Approve bounded brand/config reads and two synthetic themes, local approved assets/known flags; tenant management writes remain unavailable until audit/authorization controls exist |
| CR-D06 |Separately approve synthetic migration backup + restore rehearsal, protected storage/retention and a maintenance cutover; prior backup deferral is not automatically revoked |
| CR-D07 |Approve staged prerequisite/interface reviews followed by integrated P0-07 acceptance and explicit gate closure; no partial tenant capability deployment |
| CR-D08 |Authorize integration of required docs/ADR/task amendments/downstream proposals; vendor rights, partner operations and production launch remain separate approvals |

Minimum foundational work: roots/memberships/lifecycle; verified selection; workspace
and financial isolation; two synthetic tenant contexts; safe brand seam; relevant
original/WL regression and migration recovery evidence. Tenant configuration and
enrollment may be operator-managed synthetic fixtures; no self-service administration
or arbitrary financial support access is required. Material control changes need
traceable sanitized evidence. Full consent/audit event/observability deliverables stay
with P0-11/13 and must be completed before Phase0 closure; foundational CR closure
does not claim them implemented. If HTTP administrative writes are added earlier,
their audit and least-privilege controls become prerequisites, not deferrable flags.

Defer custom domains/DNS/TLS, partner SSO, billing/usage pricing, partner portal,
SDKs, data portability, live banking, AI processing, lending/payment operations,
full shared-account grants and full provider lifecycle. No new VM, public service,
paid resource, license, security certification or commercial/legal claim is needed.

## 5. Backward-compatible migration and recovery plan

**No migration has been written or run by this audit.** Current immutable linear
history is `p003_0001 → p005_0002 → p006_0003 → p007_0004`. Keep all four applied
files byte-for-byte. Append coordinated CR migrations after p007_0004; candidate
names/revisions are not reserved until the approved implementation starts.

### 5.1 Preflight and mapping

Before persisted changes, recheck heads/hashes, environment guard, roles, locks,
source/app version and classification. Obtain operator attestation of synthetic
scope and explicit source-to-tenant/enrollment mapping. Today financial/workspace
tables are empty and one global identity exists: do not use that fact to create an
automatic membership for every identity. Existing global users can remain unenrolled.

For representative legacy fixtures and any intervening data, map each workspace to
an approved explicit first-party tenant only when provenance confirms it. Propagate
tenant through connection/account/transaction/version/decision/snapshot lineage.
Validate connection workspace vs account source workspace, allocation destinations,
all historical actor relationships and current pointers. Mixed/ambiguous components,
unknown classification or inconsistent lineage halt the migration with sanitized
diagnostics; no email/name-based guesses, split-history relocation or blanket grants.
Preserve existing authorized relations without promoting Accountant/Admin to Owner.

### 5.2 Expand, backfill, validate and enforce

1. Produce a recoverable approved logical synthetic snapshot and test restoration
   in a separately guarded disposable environment. Keep credentials out of dumps,
   reports and source; retain artifacts only under approved protected storage/policy.
   Never copy the live `.env` or modify its guard to bypass a test harness.
2. Append minimal tenant/membership/config schema and reviewed helper/context primitives.
   Add nullable tenant columns/compound parent indexes for a controlled transition.
   Preserve global PKs and original source/history columns. Sequence migrations across
   tasks under the existing migration lock; do not create branches with conflicting heads.
3. Backfill from the approved mapping with idempotent mismatch detection. Record
   sanitized pre/post counts and stable-ID/source-fact digests. Keep actor history even
   when its membership is inactive; never infer current privileges from history.
4. Add/validate compound FKs, source/current/effective/active pointers, same-tenant
   allocation targets, membership lineage and external identity constraints. Replace
   the connection uniqueness only after new namespace keys are checked. FK/CHECK
   `NOT VALID` can support staged validation; UNIQUE constraints require their own
   valid indexes, not a fictitious UNIQUE NOT VALID workflow. Given this small guest,
   bounded ordinary index builds during approved maintenance are the default proposal;
   concurrent-index operations require separate transaction/lock planning if justified.
5. Enforce NOT NULL/immutable tenant ownership and tenant+existing-permission RLS,
   writer contracts, narrow grants and removed legacy call signatures. Revocation
   must not fail because a historical membership reference requires an active status.
   Run all invariant/concurrency/role tests before tenant functionality is exposed.
6. Cut over only the reviewed matching API/web/contracts after prerequisite and P0-07
   acceptance. Use an approved maintenance interval for protected operations if old/new
   versions cannot coexist safely. Do not let old user-only code serve tenants or add
   a default-first-party compatibility path. Preserve OIDC identity UUIDs/cookies'
   security semantics; invalidate/re-enroll old context sessions explicitly if needed.
7. Remove transition-only paths later only after evidence and approval; expand the
   existing migration runner's head/readiness expectations, not its guard bypasses.

P0-03 may publish additive context/types/bootstrap interfaces against the verified,
unchanged global identity contract already present in the frozen baseline. P0-04/05/
06 wire and validate them in order; P0-07 applies the financial contract. This is a
staged interface/remediation acceptance sequence, not a claim that all financial
isolation works before P0-07. Do not add P0-05→P0-03→P0-05 dependency cycles or
deploy incomplete tenant capabilities between slices. If a slice cannot be coherent
under these boundaries, stop for a revised split rather than widen its scope silently.

### 5.3 Preservation, rehearsal and failure handling

Record and compare, separately for current facts and historical versions: row counts,
ordered canonical-ID digests, provider/account/external namespace identity, owner/
membership edges, source sign/date/status/amount/currency/exponent, nullable balance
values/times, provenance/confidence, source/allocation/classification generations,
decision headers/entries and pointer lineage. Use exact numeric totals grouped by
currency and relevant account/source; do not mix currencies or count source+allocations
as independent money. Validate every finalized set, unresolved/review states and old
allowed/denied access. Reports contain counts/digests, not financial payloads.

The existing upgrade fixture preserves only a P0-06 user/workspace/Owner sentinel
before adding P0-07. Extend it with a **nonempty p007 legacy ledger**: multiple
workspaces/users, cash/debt snapshots with nulls, both currencies, pending/removed
facts, user-confirmed plus suggested classifications, source corrections, finalized
and invalidated split histories and boundary int64/string values. Empty live tables
are not a substitute. Also exercise clean full-chain installation, retry/idempotence,
ambiguous mappings, deliberate constraint failure and recovery from interruption.

Use transactions where supported so failures roll back, retain failed validation
evidence and rerun safely after a reviewed fix. Partial expand steps remain inaccessible
to tenant operation until enforcement/cutover succeeds. Prefer forward fixes preserving
history; restore only from an approved proven snapshot with explicit operator decision
and reconciliation of any post-snapshot writes. Do not claim destructive tenant/history
downgrades are safe. Backups were previously deferred: **no shared-DB migration/cutover
until CR-D06 is approved and exercised**. Source implementation/testing in isolated
synthetic resources can be separately authorized without overriding that deployment gate.

## 6. Ordered remediation and independent acceptance

Effort is a planning range in engineer-days, not a date/budget promise: docs/review
1–2; P0-03 foundation2–4; P0-04 theme/state2–4; P0-05 membership/session2–4;
P0-06 workspace/RLS2–4; P0-07 finance/migration3–6; independent integrated review/
recovery1–3. Total roughly13–27 engineer-days with one engineer, prompt reviews,
synthetic-only data and the existing stack. Shared DB/cutover approval or unexpected
legacy ambiguity can add waiting/rework. No paid staffing or infrastructure is authorized.

| Order | Authorized work and gate | Required output / stop |
|---|---|---|
| 0 — this audit |Read code/evidence, install persistent gate, report candidate plan |This report and preserved baseline; stop for maintainer approval |
| 1 |After explicit revision-bound approval, integrate approved authoritative specs/ADR/task amendments and proposed manifest/report-pointer changes |Reviewed traceability, current acyclic graph, named scope/owners, recovery decision; no blanket status reset |
| 2 |Authorize one P0-03 remediation slice |New tenant/context primitives, minimal storage/bootstrap, tests/report; independent review before dependent remediation |
| 3 |Authorize P0-04 remediation after accepted P0-03 |Safe brand/state/client seam, tests/report; independent review |
| 4 |Authorize P0-05 remediation after its reaccepted prerequisites |Explicit membership/selection/session lifecycle, hosted regression; independent review |
| 5 |Authorize P0-06 remediation |Tenant workspace/Owner/Unified/RLS/FK/mapping behavior, negative/pool tests; independent review |
| 6 |Resume P0-07 only after all revised prerequisite contracts are accepted |Preserved exact financial core with tenant-aware schema/writers/repositories, full applicable tests, migration/recovery evidence, current report/client/docs |
| 7 |Independent reviewer validates exact integrated revision, then maintainer/authorized reviewer records CR closure |P0-07 accepted for revised scope; separate explicit gate-closure evidence; no self-acceptance |
| 8 |Normal invocation may select P0-08 once all conditions in §9 are true |Tenant-aware provider abstraction task only; no automatic multi-task execution |

P0-11 threat/access review may be separately assigned as bounded preliminary work
alongside these stages. It must not be marked completed early or become a cyclic
hard dependency. P0-09 preliminary research, P0-13/14 preliminary planning and other
independent work require their normal authorization; this run dispatches none. All
schema and shared client integration is serialized; no parallel task ownership or
separate orchestration service is proposed.

## 7. Required regression and isolation evidence

Every WL test below is **not run / not implemented for CR-0001**. Similar original
unit/workspace tests are reusable fixtures, not equivalent tenant evidence. Preserve
original task IDs/tests, parameterize their fixtures with verified tenant context
when required, and retain all original assertions rather than replacing them.

| WL ID | Owner / required evidence | Checkpoint |
|---|---|---|
| WL-01 |P0-03 missing tenant prevents all protected financial operations |Before revised P0-07 review |
| WL-02 |P0-05 forged host/header/path/token/session tenant mismatch; uniform non-leaking errors |Before review |
| WL-03 |P0-05 same verified identity explicitly enrolled in A/B selects one; no combined access |Before review |
| WL-04 |P0-05 active request/session after suspension/revocation, including race outcomes |Before review |
| WL-05 |P0-05/06 tenant/platform admin lacks customer financial access; no role escalation |Before review |
| WL-06 |P0-06 atomic tenant workspace+Owner creation; forged parent/member rejected |Before review |
| WL-07 |P0-06 get/list/search/count/aggregate/write isolation, even for same identity owning A/B |Before review; paths not implemented remain unavailable, not fabricated |
| WL-08 |P0-06 Unified restricted to active tenant plus real workspace permissions |Before review |
| WL-09 |P0-06/07 real app role missing/wrong tenant reads and direct writer/DML/WITH CHECK denial |Before review; SQL functions and all11 protected tables |
| WL-10 |P0-03/06 same pooled connection A/B/none after commit/rollback/error/nested/concurrent work |Before review |
| WL-11 |P0-07 direct cross-tenant account/connection/transaction/version/classification/balance/header/pointer FK rejection |Before review, including trusted fixture constraint tests independent of service validation |
| WL-12 |P0-07 cross-tenant destination rejects whole set; same-tenant -120000=-90000+-30000 succeeds |Before review; previous valid set unchanged on failure |
| WL-13 |P0-07 eight-way duplicate import and correction races; independent valid tenant/provider namespaces coexist |Before review |
| WL-14 |P0-07 tenant/owner reassignment or bank-fact rewrite denied; immutable history/provenance preserved |Before review |
| WL-15 |P0-07 same-tenant personal→business attribution still grants no personal source access |Before review; second-tenant ownership never relaxes it |
| WL-16 |P0-07 exact decimal/int64/JSON, float/currency/sum/sign/null generation/concurrency/null balance/credit regressions |Before review; original35 pure and13 contract cases plus DB cases retained |
| WL-17 |P0-06/07 fresh and nonempty representative p007 upgrade, stable IDs/counts/totals/history/access |Before review |
| WL-18 |P0-06/07 ambiguous mapping abort; transactional failure/retry; approved restore and forward recovery |Before review/cutover; backup prerequisite explicit |
| WL-19 |P0-04 cache/in-flight/draft isolation on switch, browser back/multi-tab/expiry; two safe themes/defaults |Before review in this recommended scope, no deferral requested |
| WL-20 |P0-04/05 flags do not grant access/enable unavailable functions; malicious brand payloads rejected |Before review in this scope |
| WL-21 |P0-08 shared Mock contract tests with verified tenant/config/context, unknown/mismatched refs denied |P0-08, not claimed at P0-07 |
| WL-22 |P0-09 verified/unknown/unsupported white-label rights and provider namespaces/disclosures |P0-09; unresolved rights block live pilot |
| WL-23 |P0-10 deterministic A/B fixtures, scoped repeated seed/reset and multi-membership |P0-10 |
| WL-24 |P0-12 wrong-tenant job, context cleanup, retry/lock/idempotency isolation and revoke-before-commit |P0-12/11 integration |
| WL-25 |P0-13 tenant-scoped audit/log access and redaction through normal/failure paths; bounded metrics |P0-13/11 |
| WL-26 |P0-11/14 runtime not superuser/owner/BYPASSRLS, CI runs all applicable negative suites |Role property before P0-07; full automated CI/security gate at owning tasks |
| WL-27 |P0-15 real E2E two brands/accounts/histories plus denied cross-tenant attacks |P0-15 |
| WL-28 |P0-16 original and revised DoD, current independent acceptance/recovery/closure/handoff |Phase0 closure |

Use existing `make verify`, `make test-integration`, `make build`, guarded `make
migrate`/`up`, `make verify-infra` and `make test-browser` in appropriately isolated
environments after authorization. The dedicated `make test-security` is currently
unavailable; do not claim it passes. P0-11/14 must implement/integrate its actual
equivalent. Tenant tests require real PostgreSQL app credentials, not SQLite,
superuser-only results, mocked RLS or dashboard rendering. Missing tenant GUC with
a valid user GUC, and same user authorized in both A/B, are essential negative cases.

New isolation/failure tests also cover obsolete SQL overloads and permissive-policy
OR mistakes, source access vs destination permissions, selector races/late POSTs,
configuration mass assignment, membership revocation locks and no existence leaks
through errors/counts. No payload/token/cookie storageState or private rows in reports.
CI redaction/secrets/dependency/container gates remain P0-14 work; no workflow exists
to claim a green hosted run today.

## 8. Documentation lifecycle and downstream planning

### 8.1 What this audit changes

Only the requested gate in AGENTS, an active coordination notice in ROADMAP, the
nine exact proposed packet files and this report are added/updated locally. Root
AGENTS was already31815 normalized UTF-8 bytes. The gate was kept concise with
references, preserving every prior instruction; both LF and possible CRLF encoding
were checked against a32KiB budget (no `project_doc_max_bytes` override was found).
Exact sizes are recorded in the external audit receipt. Further root
expansion needs deliberate consolidation under review, not truncation or a hidden
configuration override. The full supplied rule/procedure remains in the linked packet.

### 8.2 Updates required after scope approval

| Trigger / authoritative artifacts | Required approved integration and owner |
|---|---|
| Product/tenant distinction |Update PROJECT_VISION13–16 and affected model/security sections; integrate approved strategy, not pricing or a live partner launch |
| ADR and architecture |Assign ADR-014; reconcile existing Proposed decision statuses and relevant ADR-004/005/007/008/010 portions; merge canonical architecture into MULTI_TENANT_ARCHITECTURE plus existing financial contract/ER |
| Phase0 authoritative scope |Amend0.3–0.4,0.7–0.11,0.13,0.15–0.18 and task P0-03–16 requirements/tests/DoD with CR IDs; preserve original test IDs and invariants |
| Manifest/pack |Integrate only approved two dependency deltas, sequential transitions/current amendment report pointers and README gate; preserve schema1/IDs/history |
| Runtime/API/domain docs |Update README, package/API-client docs, FINANCIAL_DOMAIN, WORKSPACES, IDENTITY, infrastructure and development runbooks; regenerate OpenAPI/TS from implemented routes only |
| Financial vocabulary |Extend existing GLOSSARY with tenant vs workspace, namespace, tenant membership vs financial permission. ROADMAP's P0DOC-004 still says Proposed despite the implemented glossary: flag factual debt, reconcile without erasing the old proposal |
| Security controls |P0-11 owns THREAT_MODEL, DATA_CLASSIFICATION, ACCESS_CONTROL, CONSENT_MODEL, DATA_RETENTION, INCIDENT_RESPONSE, COMPLIANCE_CHECKLIST and risk register; add tenant/admin/support/revocation/backup threats before relevant implementation |
| UI/design |Amend current UI_FOUNDATION/state conventions for safe tenant theme/switch seam; P0DOC-001/003 consolidation stays a proposed bounded follow-up, not a new redesign |
| Provider/worker/observability |P0-08/09/12/13 own verified provider namespace, contracts/questions, service principal, message/cache/idempotency/audit and telemetry scope documentation |
| Acceptance and closure |Keep original reports/receipts unchanged; current CR remediation reports identify exact tested/reviewed revision. Record separate P0-07 acceptance and CR closure |

Do not leave the packet as a competing permanent specification after approval;
integrate the accepted requirements into authoritative files and retain the packet
as proposal/history with links to decisions. No such material integration or
manifest/spec rewrite is approved or performed by this initial report.

### 8.3 Phase0–8 impact and planning register

Historical original-scope acceptance is6/16 (37.5%); P0-07 acceptance alone would
project7/16 (43.75%). Neither is CR acceptance progress. Once revised scope/tasks
are approved/reopened, recalculate current accepted coverage without erasing
original approvals. The denominator remains16 in this proposal. No50%/75%/closure
milestone is claimed. **Material architecture change triggers downstream assessment
now**, regardless of percentage. Reuse existing PLAN-01-001 through PLAN-08-001.

| Phase / proposal | Verified readiness / material impact | Action and decision owner |
|---|---|---|
| 0 / CR-0001-PLAN |Active pack,16 tasks; tenant foundation absent |Approve this plan/ADR/task amendments and reaccept affected scope before dispatch; maintainer |
| 1 / PLAN-01-001 |Detailed specification exists, no implementation pack |Amend provider profiles/config, authorization, webhook mapping, sync/consent/revoke/delete/enrichment with tenant scope and verified rights before pack approval; no global user→profile assumption |
| 2 / PLAN-02-001 |Provisional analytics specification, no pack |Extend authorized scope and metric/cache/transfer/recurrence lineage to one tenant; no cross-tenant matching or aggregates, preserve currency/null/duplicate rules |
| 3 / PLAN-03-001 |Provisional expense specification, no pack |Tenant-consistent candidates/allocation/evidence/exports/accountant grants; retain source privacy and pinned revisions/rules |
| 4 / PLAN-04-001 |Concept; no standalone specification/pack |Carry tenant forecast/scenario/reserve/savings scope to next drafting trigger; no cross-tenant digital twin or lending |
| 5 / PLAN-05-001 |Concept; no standalone specification/pack |Require scoped retrieval/tools/prompts/conversations/output caches and purpose consent; no shared private training/context |
| 6 / PLAN-06-001 |Concept; no standalone specification/pack |Draft commercial branding/entitlement/metering/billing direction only when authorized; flags cannot create permissions or release unavailable modules |
| 7 / PLAN-07-001 |Concept; no standalone specification/pack |Add controlled B2B2C pilot/provider/legal/privacy/security/incident/offboarding/recovery gates; no legal/compliance determination here |
| 8 / PLAN-08-001 |Concept; no standalone specification/pack |Defer full onboarding/SSO/API/SDK/dedicated storage/portability until pilot evidence and separate scope approval |

No new Phase9/lending phase or speculative empty phase documents are created.
Phase1/2 are the immediate next/next-plus-one lookahead; broader impacts are persistent
planning obligations. The pre-existing optional product/design proposals remain;
the tenant vocabulary and privacy requirements themselves are mandatory in the
approved contracts. Plan approval is neither Phase1 execution nor production approval.

## 9. Risks, decision record and safe continuation

| Risk / blocker | Severity / evidence | Required action / owner |
|---|---|---|
| Same identity can span future organizations but current GUC/RLS/writers see user only |Critical for CR; CR-G02/04/07/08 structural findings |Approve and independently validate tenant+existing-permission contract before any tenant capability/provider dispatch |
| Cross-tenant connection/account/allocation references can satisfy old owner/exact-sum checks |Critical for CR; compound tenant FKs absent |P0-06/07 DB constraints,6 writers and privileged triggers plus direct-SQL negatives |
| Backup/restore not established; current backups expressly deferred |High migration blocker |CR-D06 operator approval, protected storage/capacity and restore rehearsal before shared writes |
| Source not committed, author identity unset; receipts outside Git |High reproducibility limitation |Review exact preserved snapshot; maintainer later supplies legitimate commit/review process, no invented identity/push |
| VM source remains the frozen pre-CR checkpoint |Gate exists in authoritative Windows checkout/coordination docs only; no remote audit deployment |Do not dispatch a separate VM-side continuation using old instructions; integrate reviewed gate/docs before resuming that checkout |
| ADR formal decision fields remain Proposed |Governance gap predating CR |Accept/update decisions explicitly at identified revision; do not infer all ADR approval from task flags |
| No current tenant tests, worker/CI/consent/audit implementation |Known pending scope |Tests and staged owners above; never label historical workspace tests as WL passes |
| UI race/admin configuration/bootstrap policy could enlarge access |High during remediation |WL-02–10/19/20, config allowlist, lifecycle checks, no implicit admin finance |
| Compact4GiB/20GiB guest; future test/backup/index/worker load unmeasured |Operational constraint |Sequential rehearsal and measured headroom; no resize/prune/new infrastructure by this plan |
| Provider white-label rights unknown |Future live-use blocker |P0-09 evidence/qualified contract review; mock-only work cannot establish rights |

### Maintainer approval and recovery checkpoint

- Decision: **pending**; approve/refine plan revision0.1 against its external audit
  manifest/receipt and the preserved217-file development baseline.
- Required scope decisions: CR-D01–08, including any explicit exception or separation
  of source remediation from backup/cutover authorization.
- Task transitions/dependency changes: proposals only, §3.1; current manifest bytes
  and statuses unchanged. No task automatically reopened or accepted.
- Next safe action now: maintainer review of this concrete plan. A generic continuation
  before approval remains audit/report only under the installed AGENTS gate.
- After approval: one authorized eligible remediation per invocation, starting with
  approved docs/graph integration then P0-03; preserve independent review boundaries.
- Independent reviewer, accepted revision, exceptions, P0-07 acceptance and CR closure
  reference/date: **not recorded**. This generated report cannot fill those fields.

P0-08 may proceed only when: (1) this scope/ADR/spec/dependency reconciliation is
explicitly approved at a current revision; (2) required P0-03–06 remediation is
independently accepted; (3) revised P0-07 implementation and applicable original/
WL/migration/recovery checks pass; (4) updated authoritative docs/client/manifest and
current independent P0-07 acceptance identify the tested revision; (5) maintainer or
authorized independent reviewer explicitly records CR closure; and (6) the normal
P0-08 invocation/dependency/resource gates are satisfied. A task flag, green unit
run, this audit, or approval to implement remediation alone cannot close the gate.

Append the future approval/closure here or in a linked immutable decision record;
do not replace the historical audit findings with a claim they were always satisfied.

## Appendix A — supplied packet provenance

Retrieved from GitHub `glinko/FinCopilot`, default `main`, during this audit. Git blob
SHAs identify the exact proposal documents; they are not implementation commits or
proof that the mutable remote branch remains unchanged. Existing local files were
not replaced. See [request](../../../../WHITE_LABEL_CHANGE_REQUEST.md) for navigation.

| Path | Git blob SHA |
|---|---|
| WHITE_LABEL_CHANGE_REQUEST.md |4b1555d8e8558def9020d34ba0fd47504e09b754 |
| CODEX_WHITE_LABEL_START.md |e5ca620f2c8b03e91a92fcf4650f552df6290967 |
| docs/product/WHITE_LABEL_STRATEGY.md |b41e7b6ceae078f4acb239f37d4cf88d273eb637 |
| docs/architecture/MULTI_TENANT_ARCHITECTURE.md |2de14c7aa9b85f7e467129bcd7c66ce72003c951 |
| docs/decisions/ADR-PROPOSAL-CR0001.md |f6aa8ee488f0f2a100cf95c89bb3ff86223a0abd |
| docs/implementation/phase-00/WHITE_LABEL_RECONCILIATION_PROTOCOL.md |176dac87548747e12bb2b5c33c309fd230693684 |
| docs/implementation/phase-00/WHITE_LABEL_TASK_AMENDMENTS.md |a160372eea62e9a76e5ffa6d12bd78f9eee72310 |
| docs/implementation/phase-00/WHITE_LABEL_RECONCILIATION_TEMPLATE.md |7369121b357953d03f060aa6923781f7f0de0d5d |
| docs/implementation/WHITE_LABEL_ROADMAP_IMPACT.md |59861987a8de412cf7b8114e192a13ed63b9fe89 |

## CR-0001 approved amendment — 2026-12-02

Subsequent maintainer decision: «Подтверждаю. Продолжай». See [approval record](../CR-0001_APPROVAL.md), binding the original immutable report/source digests to that decision. The report above remains historical audit evidence. Approved integration starts with P0-03 only; P0-07 remains blocked and CR closure pending. No historical task implementation acceptance is fabricated.

## Foundational gate closure — 2026-12-03

The historical audit/proposal and prior amendments above remain preserved.
Maintainer accepted P0-07's sealed 269-file implementation and explicitly closed
CR-0001: «Пронимаю. Закрывай p0-07 и cr0001». See the
[revision-bound closure](../CR-0001_CLOSURE.md) and
[decision history](../CR-0001_APPROVAL.md) for prerequisite acceptances, regression/
recovery evidence, downstream responsibilities and shared-cutover limits.
Normal single-task dispatch resumes; this closure starts no subsequent task.
