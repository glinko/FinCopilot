# P0-03 — CR-0001 tenant foundation remediation

> Accepted by maintainer: «Все ок. Продолжай»,2026-12-02. Reviewed239-file digest `311109593d291b6eba278d25e7ddf2bd21b968b959259787ca8142b63497bfbb`. Original review receipt/archive is preserved; pending wording below describes that historical submission. Current implementation acceptance is completed for this slice, not overall CR closure.

Status: `review`; independent implementation acceptance pending.
Branch: `cr-0001/p0-03`; base HEAD `13853e0fe993e641083920753cc0eac24c24d9b6`.
Authority: [CR approval](../CR-0001_APPROVAL.md), user «Подтверждаю. Продолжай».
Preserved baseline: approved227-file audit manifest
`8b4c471d8daa625750d2c2a0a10e06743448eb630dad06447667e7a03c15d621`.
Original [P0-03 report](P0-03_REPORT.md) and all P0-01–07 receipts remain unchanged.

## Pre-implementation reconciliation and plan

Verified exact227-file approval snapshot, one owned worktree, no conflicting source
edit; live seven services remain healthy. Reuse pinned stack, global Principal,
transaction/session/pool/error/CSRF/client tooling and non-bypass runtime. P0-01/02
are accepted dependencies; no new infrastructure is needed. Accepted original P0-05
issuer+subject identity is a frozen reused input, not a backwards dependency on its
future tenant-session remediation. Original P0-06/07 authorization is user/workspace
only and cannot yet satisfy organization isolation. No source/data/migration reset.

Before code: integrate approved authoritative docs and two dependency deltas; record
ADR-014, this report and P0-07 blocked recovery. Then add one migration after p007_0004
for tenants/memberships/safe settings, first-party root without automatic enrollment,
FORCE RLS/narrow app read grants and fixed membership-verification helper with row
locks. Add immutable verified context/scope lifetime and bounded metadata/config
read APIs using existing authenticated identity. No tenant-management writes.

Use a new context type beside the old workspace transaction helper until P0-05/06/07
wire the accepted contract. New metadata is not financial access. Do not claim the
old financial routes/RLS are tenant-aware or enable/deploy the partial tenant stack.
P0-04 supplies brand UI; P0-05 session selection; P0-06 workspace schema; P0-07 financial
schema/namespace/writers and integrated tests. Full WL-01/02/05/09–18 evidence remains
an integrated acceptance requirement, not a fabricated P0-03 success.

Test the new roots/context with real isolated PostgreSQL app role: missing/wrong
context, same actor in A/B, unsupported enrollment/admin privilege, lifecycle/scope
generation, row-lock/revocation ordering, direct grants, pool commit/rollback/error/
nested/concurrent reuse and expired context objects. Test metadata auth/config
validation and existing regressions. Extend upgrade rehearsal with nonempty p007
facts/decisions/balance before the additive foundation migration. Generate/check
OpenAPI/client offline. Never apply this migration to the shared live DB in this run.

## Documentation and planning assessment before code

Required current docs: accepted ADR/architecture, tenant backend/API/security contract,
task amendments and manifest, approved phase0/vision and Phase1–3 boundary amendments,
runbooks/client and report. Preserve original task IDs/tests and historical reports.
No Phase4–8 empty specs; existing planning proposals carry downstream requirements.
Historical accepted original scope is6/16; P0-03 revalidation means current amended
scope cannot count it until independent acceptance. No50%/75%/phase closure claim.

## Implemented components and approved documentation integration

Original completed P0-03 was reopened and put in progress under the explicit CR
approval; this submission now requests independent review of the added scope.
The approved documentary integration adds ADR-014/approval evidence, amends the
authoritative vision, relevant Phase0 sections/all16 task specs, Phase1–3 tenant
contracts and original relevant ADRs by additive notes. Proposed packet documents
link the adopted authority rather than silently compete with it. No Phase4–8 empty
specifications or future implementation was created. The original P0-01–07 reports
and all4 applied migration files remain byte-identical to the baseline receipts.

Manifest schema1/16 IDs are preserved. Only authorized P0-03 remediation and P0-07
blocked recovery change status/report pointers; P0-04 and P0-12 receive the approved
hard/start dependency additions. Other tasks retain historical original-scope state,
not new tenant acceptance. Both hard and combined-start graphs are acyclic.

New `tenancy.py` and `tenant_routes.py` expose a typed actor/tenant/version scope,
active transaction lifetime, fixed verifier and two bounded own-metadata reads.
Authentication reuses existing Principal/OIDC/BFF. The verifier checks authoritative
active tenant/membership and holds shared locks until commit/rollback; suspension/
revoke cannot commit through a held context. No tenant, membership or settings HTTP
write/enrollment/role-escalation route is registered. Unknown/foreign context404,
anonymous401, missing typed selection cannot open a transaction. A valid user with
no memberships gets an empty chooser, not first-party enrollment.

`p0cr_0005` appends3 roots: tenants, tenant_memberships, tenant_settings. It creates
one explicit first-party tenant/settings without enrolling any existing identity.
All3 have ENABLE/FORCE RLS and app SELECT only; maintenance remains migration-owned.
Minimal own-membership/eligible tenant metadata bootstraps without financial access;
settings additionally require selected tenant GUC. Fixed actor/tenant UUID helpers
deny malformed/missing GUCs, and fixed SECURITY DEFINER predicates/verifier avoid
recursive RLS using the trusted migration boundary. PUBLIC execution is revoked;
the version/immutable-key trigger is not app-callable. Trusted lifecycle/config
updates increment authoritative versions. App role stays non-owner/non-super/non-bypass.

Settings accept plain bounded display text, optional existing built-in orbit mark,
three exact hex colors matching current first-party CSS defaults and only strict
boolean workspace_management metadata. Unknown modules, credentials/issuers, URLs,
executable content and arbitrary CSS are rejected. This is configuration metadata,
not a permission, consent or availability switch for legacy financial operations.

The existing `authorization.TenantTransaction` remains explicitly labeled a legacy
workspace boundary; it is not an unscoped fallback for the new VerifiedTenantTransaction.
No old workspace/financial behavior is declared tenant-aware. That wiring belongs to
P0-05/06/07. New source has20 OpenAPI path templates and generated TypeScript DTOs;
legacy financial contracts and exact domain source remain unchanged.

## Migration, regression and security evidence

All commands below used the existing pinned VM toolchain in `/srv/fincopilot/source`.
No lock/version upgrade, new service/port, live seed/reset or shared migration ran.

| Command / evidence | Actual outcome |
|---|---|
| `ruff check apps/api/src packages/financial-domain/src tests/backend`, `uv run --frozen --no-sync mypy` |Pass; one import-order fix adopted after hash check; strict typing32 source files |
| `uv run --frozen --no-sync pytest -q tests/backend/unit` |138 passed;21 new tenant configuration/selection cases plus original117 |
| `make generate-api-client` / generated JSON+TS adoption |Offline generation,20 actual registered paths; source/generated drift checks pass |
| `make verify` |190 aggregate cases:138 backend,41 repo/VM/stack safety,11 web; Ruff/ESLint/types/offline locks/generated-contract checks all pass |
| `make test-integration` |37 real isolated PG/Redis cases passed in10.64s; original29 retained plus8 tenant cases |
| Stopped isolated test database scenario |Bounded sanitized readiness503, liveness200; only owned test containers/network removed |
| Nonempty supported upgrade fixture |P0-06 user/workspace/Owner and P0-07 correction/split/classification/null+large balance data preserved exactly across new migration and repeated migrate; no automatic membership |
| Live readonly audit after isolated checks |Original24 API +5 financial-domain installed file hashes exact against P0-07 snapshot;7 healthy/no OOM; DB stillp007_0004, no tenant schema,0 transactions; health/ready200, new metadata route404 |

The first isolated migration attempt failed because SQLAlchemy interpreted a colon
in a JSON literal as a bind parameter. The new unapplied migration now constructs
that object with jsonb_build_object; the full37-case rerun passed without bypassing
constraints or fixtures. This never touched shared data. Imports were sorted without
suppression. Failed attempts are not represented as passes.

Tenant integration cases prove: minimal own metadata/no default enrollment; same
actor legitimately in A/B cannot use B scope/settings within A; closed context objects
cannot be reused; malformed/missing actor/tenant GUC exposes no settings; new roots
have FORCE RLS/no runtime DML/ownership; tenant-admin metadata membership grants no
write role; revoked/suspended membership rejects a new context; old membership version
rejects after reactivation; both membership revocation and tenant suspension block
on the held context; the same physical pool connection survives outer/nested rollback,
commit and concurrent A/B calls without GUC leakage; invalid settings/reassignment/
duplicate membership fail DB constraints; real signed-test-JWT HTTP metadata calls
enforce identity/membership and never enroll/write. JWT fixtures are isolated tests,
not a claim of new hosted tenant-session validation.

| WL contract | Honest checkpoint |
|---|---|
| WL-01/09/10 |Foundation typed-context,3 new table policies, lifecycle and physical pool evidence passed; full financial endpoint/table integration remains P0-06/07 |
| WL-02/03/04/05 |Metadata selector/dual membership/lifecycle/readonly admin foundations tested; active BFF token/session switch and customer financial negatives remain P0-05/06/07 |
| WL-17 |Nonempty legacy data preservation when adding roots passed; tenant backfill/compound financial FK migration is still future P0-06/07 work |
| WL-18 |No live backup/restore/cutover was performed; concrete recovery procedure and integrated rehearsal remain mandatory before shared migration |
| WL-19/20 |Brand/feature validation portion passed; two rendered themes, stale UI/CSRF/session generation and unavailable-feature enforcement are future P0-04/05/06 integration |
| WL-11–16/21–28 |No new full-scope success claimed; original financial tests retained, remaining controls assigned by approved plan |

Live root disk free4046606336 bytes (~3.77GiB) at the post-check observation. This
is a point-in-time reading, not a capacity/load benchmark. Existing4GiB/20GiB/private
settings and owner-deferred ongoing backups are preserved. No installed runtime image
changed. New source and test-image headp0cr_0005 intentionally differs from livep007_0004.

## Recovery, limitations and dependent-task handoff

Automatic downgrade refuses tenant identity/history removal; use a reviewed forward
fix/approved restore procedure. New migration/code is verified only in owned disposable
synthetic resources. Do not run shared make migrate/up or serve the partial source
against the live DB to reconcile heads. First-party ID is a normal generated UUID,
not an authorization exception or default. Operator-managed fixtures are not a partner
administration product. New tables/roles do not verify legal ownership or data rights.

P0-04 receives bounded tenant metadata/settings DTOs and existing color/mark defaults;
it must add safe UI generations/themes. P0-05 receives fixed membership verifier and
scope versions for explicit BFF selection, CSRF/revocation and no implicit enrollment.
P0-06 must tenant-bind Owner/workspace policies and flags without losing source privacy.
P0-07 must tenant-bind all8 financial tables/namespace/6 writers and prove integrated
financial/tenant/upgrade/recovery invariants. Service jobs and consent/audit/CI stay
with their owning tasks; no final security or commercial/provider readiness follows.

Required in-scope docs were created/updated with evidence: ADR-014/approval and
canonical architecture, root/phase/task/roadmap amendments, TENANTS API,
TENANT_FOUNDATION development/security contracts, package/client docs and glossary.
Broader P0DOC-001/003 product/design consolidation remains proposed, not a hidden
redesign. Material phase impacts reuse PLAN-01-001..PLAN-08-001; no percentage milestone
or future-phase execution is asserted. The report and source receipt preserve the
original historical approvals while requesting current-scope implementation review.

## Independent review and continuation gate

Implementation is ready for review, not self-accepted. Exact source manifest/archive,
staged/worktree patches and private receipt identify this submission independently
of unchanged Git HEAD; no author/commit/push was invented. Original receipts remain.
After maintainer acceptance against that source, a new authorized invocation can
select/reopen P0-04 under the approved CR sequence despite its historical completed
flag. Do not skip P0-04/05/06 on old acceptance. P0-07 remains blocked and P0-08 gated.
