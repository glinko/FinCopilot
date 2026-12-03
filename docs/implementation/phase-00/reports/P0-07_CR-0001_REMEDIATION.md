# P0-07 — active CR-0001 remediation

Status: `in_progress`. Branch `cr-0001/p0-07`; base HEAD
`13853e0fe993e641083920753cc0eac24c24d9b6`; implementation commit pending.

## Current selection and independent acceptance

Maintainer accepted06 with «Все ок. Едем дальше». Verified all261 source hashes,
receipt digest `f84c58ed90f2ff657c6ff7f9fb003e41c71af012b004809a7a15c364c4a3a307`
and original staged patch before editing. Single local worktree, no agent delegation.
03 and06 hard dependencies now accepted.06 receipt records220 aggregate tests,
33 current DB cases,15 historical financial cases,1 clean install case,6 synthetic
Chromium cases and actual hosted OIDC/workspace workflow. These remain baseline
results, not fresh07 results. Resume07 only;08 remains pending/gated.

## Pre-implementation reconciliation and plan

Keep pure Money, immutable reported facts, revision semantics, exact numeric sums,
null balances, idempotency and row locking unchanged. Applied migrations0001–0006
and original07 report are immutable. Current source head0006 closes old finance
writers and HTTP routes; installed shared image/DB remains original p007_0004.
Legacy finance.py/routes/authorization use actor-only scopes and cannot be un-gated.
Do not add an adapter/default tenant or reuse an AuthorizedScope across tenants.

1. Append0007 after0006. Tenant roots on all eight financial tables derive from
   the already reviewed workspace mapping; validate every source, parent, target
   and historical actor membership. Preserve all existing IDs/fields/revisions.
   Missing/ambiguous lineage or actor evidence rejects the entire upgrade.
2. Add compound tenant+object/parent/currency/revision FKs, tenant-local external
   identity uniqueness, indexes and immutable tenant associations. Introduce only
   the minimal verified mock provider namespace (environment/config reference),
   retaining original actor/external IDs; no SDK, provider call or secret storage.
3. Replace all six privileged writers/helpers and review deferred triggers, fixed
   search paths, PUBLIC/app privileges, retry identities and revocation locks.
   Explicitly verify tenant+actor+Owner on every source/destination/return path.
   Regrant only reviewed scoped signatures; no callable old unscoped overload.
4. Adapt finance repository and HTTP to005 browser transaction through commit,
   06 WorkspaceScope lifetime/tenant+actor, explicit SQL tenant filters and fresh
   session generation/CSRF. Additive DTO/client updates; no financial dashboard.
5. Bring all original financial assertions from the separate0005 profile onto
   current tenant implementation. Add same-actor A/B, other-user/admin, raw RLS,
   compound-link, idempotency namespace collisions, stale scopes, concurrency,
   rollback/pool reuse and source privacy cases under the non-bypass runtime role.
6. Rehearse empty install and nonempty verified upgrades with financial snapshots,
   exact per-currency totals, historical allocations/classifications/null balances,
   failure/retry and restore evidence. Shared data copy/cutover remains prohibited
   until the concrete protected snapshot/restore procedure is approved and proved.
7. Regenerate schema/client, run full relevant checks/hosted regression, preserve
   documentation and source receipt, stop at independent07 review. CR closure is
   a separate recorded decision; do not select08 or deploy automatically.

## Documentation lifecycle and rolling-wave planning

Update ADR007/004 implementation amendments, financial ER/dictionary/security/API/
migration runbooks, provider namespace handoff, generated contracts, tests/scripts,
README/ROADMAP/phase manifest and this report. Reuse accepted ADR014 and existing
Phase1–3 tenant amendments. Product/design/glossary and PLAN-01..08 proposals remain
proposed; no new commercial/retention/provider/security policy is self-approved.

Current accepted mandatory tasks6/16; projected7/16 if07 accepted. No50%/75% or
phase-closure milestone. Phase1 specified but unreconciled/no approved task pack;
Phase2/3 provisional,4–8 concepts. No future phase execution is authorized.

## Recovery checkpoint and evidence limits

Completed: exact06 acceptance/source/index verification, task/dependency selection,
financial schema/routes and gate inspection, scoped implementation plan above.
No07 schema/financial code changes, migration or new07 test results yet. Next safe
step: inspect complete six writers/repository/legacy fixtures and implement the
additive0007 schema with explicit verified namespace/actor lineage validation.
The previous blocked checkpoint below is historical, superseded only by this new
maintainer authorization. No shared stack mutation or protected backup performed.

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
