# P0-07 — CR-0001 financial domain remediation

Status: `completed`; maintainer accepted on 2026-12-03.

## Acceptance amendment — 2026-12-03

Maintainer: «Пронимаю. Закрывай p0-07 и cr0001», accepting the preceding review
handoff. Accepted 269-file snapshot digest:
`ae5f1a0b7efd10014c37079e4282d3ece1e5cf9cce8a5a6b19f4dde6d9cb849b` (base `0ed9df8`, branch `cr-0001/p0-07`).
The exact review snapshot and evidence remain immutable outside the repository.
See [closure record](../CR-0001_CLOSURE.md) for separate explicit CR closure,
prerequisite/evidence mapping, limitations and handoff. Acceptance records the
maintainer's decision, not agent self-approval. No implementation changes or new
runtime tests are made by this metadata amendment. Manifest: 7 completed / 9 pending;
P0-08 not started. Shared cutover remains separately gated.

The following implementation submission and historical checkpoints are preserved
as evidence of their respective times; pending-review statements below are
superseded by this amendment and the closure record.

Branch: `cr-0001/p0-07`. Current implementation base:
`0ed9df8591a9ec47ffd9f6ebe20eb9126ce5238c` (authorized GitHub checkpoint).
Original task-start base13853e0 and blocked checkpoint remain historical below.
Implementation revision: uncommitted source pinned by separate immutable receipt;
no self-referential source hash, PR/CI run or new push is claimed.

## Selection and pre-implementation reconciliation

Maintainer accepted06 with «Все ок. Едем дальше» against261-file digest
`f84c58ed90f2ff657c6ff7f9fb003e41c71af012b004809a7a15c364c4a3a307`.
03/06 hard dependencies are accepted; the explicit «Реализуй p0-07» resumes the
same task, not another phase. Verified clean Git checkpoint plus own namespace
work, instructions/approved CR0.1/ADR014, task/phase/roadmap, lifecycle/execution/
planning protocols, actual financial/workspace/session code and dependency reports.
No conflicting worktree/agent claim; no delegation. Previous06 checks are baseline
history, not proof of07 completion. Preserve original07 report and all prior receipts.

Reuse pure Money/domain models, sign/currency/null/provenance semantics, source vs
interpretation, revisions, row locks, optimistic preconditions, exact numeric sums,
deferred constraints and consistent one-statement detail. Those five domain Python
files and six applied predecessor migrations remain unchanged. Adapt only tenant
identity/authorization/lineage/namespace and their contracts; no provider SDK or UI
financial engine. The deployed original07 stack is deliberately untouched.

## Implementation plan and delivered components

1. Added provider_namespace.py plus typed explicit legacy-map validation: complete
   connection IDs match authoritative tenant roots; namespace UUID and configuration
   identities cannot alias tenants/configurations. Only mock/synthetic and bounded
   opaque non-secret configuration references; no first-party default, inferred
   upstream profile, email/name matching or membership enrollment.
2. Appended p0cr_0007 after0006. Locked workspace/membership/financial tables;
   preflight mapping and historical actor memberships before updates; backfilled
   tenant roots from immutable reviewed workspaces. All8 financial tables have
   NOT NULL immutable tenant roots, compound existing parent/target/revision/
   currency relations, historical tenant actor FKs and tenant/source indexes.
   Existing FKs are preserved and tenant-paired from the actual fixed predecessor
   schema. Missing/ambiguous lineage fails; inactive membership may retain history
   without granting active access. New provider_namespaces is SELECT-only to app.
3. Replaced financial RLS with active-tenant/member AND original source Owner rules;
   never OR-added a permissive policy. Runtime remains non-superuser/non-owner/
   non-BYPASSRLS with no direct financial INSERT/UPDATE/DELETE. Root/namespace
   reassignment is forbidden by DB triggers and narrow app privileges.
4. Replaced all6 SECURITY DEFINER writers, private helpers and deferred validators
   with fixed qualified SQL/search paths and explicit tenant+actor+Owner lookups,
   same-tenant destinations, scoped retries and row locks. Dropped old connection
   (uuid,text) overload; new (uuid,uuid,text) requires active explicit namespace.
   Account/source/balance ingestion rechecks/locks namespace availability. Tenant/
   membership locks serialize revocation with authorized writes. Namespace revoke
   stops ingestion but does not remove independent Owner history/decision access.
   Private helper/trigger execution remains revoked; only scoped fixed writers
   are granted to app. No runtime backdoor, privilege regrant on old schema or flag.
5. Adapted finance repository to VerifiedTenantTransaction and06 WorkspaceScope;
   full tenant scope/lifetime is checked, queries bind tenant explicitly as well
   as source projection/RLS. HTTP uses005 browser transaction/session lock through
   commit with cookie-only active tenant, generation and fresh write CSRF/Origin.
   Global bearer identity is not a financial service grant. Account/Transaction/
   Balance DTOs include tenant_id; typed client regenerated offline. Classification/
   allocations still cannot assign actor/tenant or mutate bank facts. Consistent
   detail snapshot and exact large-money strings are preserved.
6. Moved all original financial assertions from historical0005 onto current0007,
   using explicit test-owned tenant/namespace setup and the actual app factory.
   Added A/B same-actor/configuration collisions, admin/foreign-source/list/count/
   aggregate/HTTP/mutation denial, stale scopes/session proofs, compound FK and
   immutable roots, missing-context/foreign-root privileged writers, namespace
   revoke, membership revocation ordering and preserved-history checks.
7. Added actual protected pg_dump/restore of a representative0006 synthetic DB
   into a separate fresh owned DB, upgraded only that restored copy to0007, compared
   all original fields/IDs/history/nulls and exact USD/EUR totals, verified runtime
   RLS and original source checkpoint unchanged. Archives are0600 inside owned
   tmpfs, never source/logs/shared storage; cleanup removes only nonce-owned resources.
8. Extended real hosted Keycloak/BFF browser workflow with scoped financial reads,
   -9007199254740993 exact JSON amount, null available/observed balance, user-confirmed
   classification preserving source, A/B switching/admin denial and logout/expiry.
   Financial seed control is test-only, nonce/owner guarded, and executes fixed
   writers under fincopilot_app; no management product endpoint or fake inference.

## Schema, migration, compatibility and recovery

Old p007_0004 and0005/0006 are immutable. New connection uniqueness is
(tenant, provider_namespace, provider, preserved actor namespace, external_id).
Old actor UUID/external IDs are not relabelled as an upstream profile. Account/
transaction globally unique parent UUID keys remain compatible and additionally
have tenant-consistent FKs. All allocation destinations/active pointers/source
versions/classifications/balances are tenant-paired. Money needs no tenant field.

Guarded CLI adds explicit --financial-namespace-map and expand target0006. Private
JSON is bounded, exact-shaped and validated against authoritative locked roots.
No default namespace is selected for a nonempty DB. Historical connection,
allocation/classification actors need retained tenant membership evidence; missing
membership stops migration instead of blanket grants. Existing deferred trigger
checks are flushed before ALTER and preserved, never disabled. Transactional
failure rolls back; retry needs corrected reviewed evidence. Applied0007 rerun is
a no-op, not portability/remapping. Destructive downgrade refuses; use reviewed
forward repair or protected restore with matching schema/application images.

Representative source includes personal/business Owner/entity metadata, USD source
-120000→-130000, historical business allocation/user classification, EUR -3300,
huge9007199254740993/null balance and original dates/provenance/revisions. JSON
snapshots exclude only the newly added scope columns and compare all prior fields.
Wrong owner/duplicate/missing map, wrong tenant namespace and orphan historical
actor are rejected with schema/head/data rollback and no implicit enrollment.

No shared snapshot, shared restore, cutover, resize, public access, realm change or
ongoing backup was performed. The separate [cutover proposal](../../../infrastructure/CR0001_CUTOVER_PLAN.md)
requires concrete maintainer approval and target-specific protected snapshot/restore
before any shared migration. Fixture recovery proof is not that deployment approval.

## Test evidence

VM source checkout, isolated labelled PostgreSQL17.12/Redis and Keycloak26.8.2;
Python3.12, Node24.22.3, pnpm10.34.9, uv0.13.12, pinned unchanged lockfiles.
Runtime roles in application tests are actual non-bypass fincopilot_app. Fixture/
DDL/restore maintenance is explicitly operator-controlled, never product permission.

| Command/check | Exit/result | Evidence and limits |
|---|---|---|
| make verify |0;231 tests |150 backend units,41 safety,40 web; lint, strict mypy37 modules, TS, offline locks, actual OpenAPI/client checks pass |
| python3 scripts/verify-backend.py (final2) |0;57 current,1 clean,1 recovery |59 executions plus protected pg_dump/restore/re-upgrade and stopped-owned-DB readiness503/liveness200 |
| python3 scripts/verify-tenant-identity.py |0 |Actual hosted OIDC/PKCE/registration/stable principal/no enrollment; Owner workspaces, financial API positive/negative above, revoke/suspend/stale/TTL/logout/replay |
| python3 scripts/verify-tenant-frontend.py |0;6 Chromium cases |14 shells, two themes,320/390/1440, keyboard, malicious/late/actor/history/expiry/two-tab/failed-signout regressions |
| Production Next/API review image builds |0 |Separate test-only tags/fingerprints; live image tags untouched; identical verified web artifact reused |
| Node --check and generated private-control compile |0 |Browser script and generated fixture syntax checked without credential output |
| Final source/manifest/hygiene/live audit |Final receipt |269-file source; known predecessor/domain/report preservation and6 completed/1 review/9 pending graph checked; shared original runtime verified separately |
| CI/PR, dedicated future test-security target |Not run/unavailable |No hosted CI or full P0-11/P0-14 acceptance/certification claimed; actual scoped negative tests above run locally |

Private sanitized success logs and source/index/worktree/receipt are retained on
control host and VM deployment-records/cr0001-p007-review. Original failed development
logs are not passing evidence: pending-trigger ALTER was corrected by constraint
flush; old test fixture import/INSERT columns were adapted without weakening their
assertions. After final passes no unrelated retesting or scope expansion is claimed.

## Original acceptance and WL evidence

| Requirement | Actual implementation/evidence |
|---|---|
| P0-07-TEST-001 / WL13 |Actual concurrent scoped import retries yield one UUID; A/B and independent same-tenant namespaces keep separate IDs |
| TEST-002/003 / WL12/16 |Exact -120000=-90000+-30000; invalid -130000 total/currency/sign/float rejects atomically, earlier state retained |
| TEST-004 |Parallel incompatible finalizations/source corrections preserve one valid revision and exact conservation |
| TEST-005/006 |Frozen Money exact0.10+0.20=30 minor units; float/bool/overflow/implicit FX/mixed currency denied |
| TEST-007/008 / WL14 |User classify/allocation preserves source; material source revisions reopen old split with full history; metadata-only corrections preserve valid decisions |
| TEST-009 / WL05/07/08/15 |Accountant/household/destination/admin never grant personal source access; Unified restricted to one tenant and source permission; same actor A/B cannot replay scope |
| TEST-010 |Null available/observed values stay unknown; debt/credit are distinct from cash; huge exact strings survive DB/HTTP/restore |
| WL01/02/03/04/09/10 |Verified cookie tenant/generation/CSRF, no fallback/default, forged/stale/lifecycle denial, actual roles/RLS/pool cleanup/revocation ordering |
| WL11/14 |Raw other-tenant account/version/classification/balance/allocation parent links reject23503; root reassign23514; unscoped/missing context writer calls deny42501 |
| WL17/18 |Nonempty and empty upgrades, rollback/retry, all IDs/prior fields/history/USD/EUR totals and pg_dump/restore/re-upgrade verified |
| WL19/20 |Accepted theme/tenant-state reset and unsafe/flag denial suites rerun; flags/branding cannot create source permissions or unavailable capabilities |
| Independent critical07 acceptance / CR closure |Pending; implementation evidence is not formal acceptance or gate closure |

## Documentation lifecycle and planning

Updated actual financial ER/dictionary/identity/repository/API/error/session/source
contracts, generated OpenAPI/TS client, ADR004/007 implementation amendments, workspace/
tenant security and financial migration/recovery runbooks, future provider/jobs/
consent handoff, tests/scripts READMEs, source availability/roadmap/manifest/report.
ADR014 remains accepted authority; old Proposed ADR/history is not silently promoted.
Scoped access-control equivalents are WORKSPACE_ACCESS/TENANT_FOUNDATION and financial
architecture contracts; full security/retention/incident/CI packs remain P0-11/14.

Added proposed shared cutover plan with owner/target/capacity/approval/protected
snapshot/restore/maintenance/image/guard/rollback gates. No shared action is granted
by that proposal. Existing P0DOC product/design/glossary broader proposals and
PLAN-01..08 remain proposed; glossary financial terms were updated within07 only.

Current independent acceptance6/16; projected7/16 if07 accepted. No50%/75% or phase
closure milestone. Phase1 specified/unreconciled/no approved pack,2/3 provisional,
4–8 concepts; existing downstream ADR014 amendments/planning proposals reused.
Provider08/seed10/jobs12/demo15 must consume the verified tenant+namespace/source
contract, not legacy global authorization. No other task/phase implemented.

## Review limits and next safe action

Synthetic-only; no live provider, full pending-to-posted matching, bank integration,
analytics/financial dashboard, tax decision, consent/sharing workflow, worker, AI,
partner management/domain/SSO/commercial feature or public access. Namespace availability
is not consent or legal ownership. Future real financial data requires its own gates.

Shared original07 API/web/realm/DB/data remain unchanged at4GiB/20GiB/private access;
ongoing backups remain deferred. Independent07 acceptance against the exact sealed
source and explicit authorized CR closure are required before a new08 invocation.
Shared snapshot/restore/cutover approval remains separate. No self-acceptance,
automatic phase completion, deployment or new GitHub push. Broader goal remains
cleared; this invocation stops at07 review.

---

## Historical blocked checkpoint (preserved)

# P0-07 — CR-0001 recovery checkpoint

Status: `blocked` after approval of reconciliation0.1. No P0-07 code work is
authorized by the current P0-03 invocation. Preserve the original
[P0-07 review](P0-07_REPORT.md) and217-file receipt
`1637be83215d0affa2bf3e1b993916a5f9b9fa0e006d35c9be02293a90aa62bc`.
This is an unaccepted implementation returned for amendment, not an invented
completed→reopened transition or loss of the original financial work.

Blocked by independently accepted CR-remediated P0-03/04/05/06 and integrated
tenant-aware financial scope in the [approved plan](CR-0001_RECONCILIATION.md).
Existing applied p007_0004, source facts, exact Money, history, signed/currency/null
semantics, atomic split constraints, source disclosure rules and tests remain intact.
No shared migration, tenant backfill or new financial tests run by this checkpoint.

Safe recovery: after revised prerequisites are independently accepted, transition
through ready/in_progress, implement only P0-07's approved tenant schema/namespace/
repository/writer changes, prove original/WL/upgrade/recovery invariants and submit
a new revision for independent review. Shared cutover and explicit CR closure are
separate gates. Do not dispatch P0-08 from historical P0-07 review evidence.


## P0-06 source handoff (not prerequisite acceptance)

03/04/05 remediation is independently accepted;06 workspace adaptation is in
progress on `cr-0001/p0-06`. Its report and explicit source receipt will pin the
review submission.07 remains blocked until independent06 acceptance/new invocation.
0006 adds immutable workspace tenant roots and reviewed complete mapping, rejects
cross-tenant legacy account/connection and allocation links, replaces workspace
RLS and revokes EXECUTE on all six old financial writers. Old financial code,
SQL migration history and pure domain are preserved. Financial HTTP remains501.

07 must use005 browser tenant transaction through commit and06 verified workspace
scope (never legacy user-only authorization), append a new migration after0006,
add tenant-consistent financial references/provider namespaces, replace hardened
writers/helpers and audit inherited SELECT/trigger policies before regranting any
runtime capability. Retire the separate historical0005 regression profile only
when all its original assertions run against the new financial implementation;
never remove or weaken those invariants. Extend explicit mapping/member/history
and failure/recovery evidence; integrated protected snapshot/restore/cutover and
CR closure still need separate recorded approvals. No shared mutation by06.
