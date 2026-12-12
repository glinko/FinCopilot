# P2-38 — Identity, enrollment and platform management contracts

Status: in_progress. Full approved L0/L1 continuation after accepted P2-31 and
its completed review/synthetic publication. Base:
`c268f7acf83c3fc512a9b2ea3d49b0d6b9ec3270`; branch
`codex/p2-38-identity-contracts`; initially clean worktree
`C:/Users/admin/.codex/worktrees/p238-contracts/FinCopilot`.

## Selection and pre-implementation reconciliation — 2026-12-12

The first eligible resumable partial contract is P2-38. Its earlier P2-15 slice
is retained below and is not full completion. P2-01/02, current issuer+subject,
OIDC/BFF session, selected-tenant/P2-31 member versions and P2-15/22 customer
analysis/source rights are actual implemented dependencies. P2-41 still needs the
published-policy/enrollment primitives this contract defines. Pending P2-23 full
integration includes future management/provider producers and deferred load;
P2-32 recipient/capture depends on the current identity/enrollment contract.
Only P2-38 is selected; no future feature implementation is included.

Reuse identity UUID/issuer+subject, pinned issuer, state/nonce/PKCE, BFF cookie/
generation/CSRF, existing tenant/source/staff predicates and protected recovery.
Portal project roles, tenant administration and technical operations are not
platform management authority. The missing management seam is implemented as a
minimal explicit manual capability grant, not a new global JWT role.

## Plan and coordinated ownership

- Contract agent owns append-only `p238_0053_platform_management.py` after0052
  and the focused identity/enrollment/management architecture contract. Preserve
  all54 sealed predecessor migrations. No shared migration edit or current seal.
- Test agent owns new restricted PG management scenarios and typed contract units;
  current source/financial/consent and genuine identity tests remain mandatory.
- Identity compatibility agent audits pinned actual issuer/broker/email capture/
  phone/Apple support and L0/L1 versus future L2/L3 evidence without activation.
- Root owns typed contracts, minimal management API/service, OpenAPI/client,
  restoration hook, shared strict harness, documentation/status and integration.

A grant is manually enrolled only by protected maintenance authority, against an
existing canonical user, current synthetic environment/instance and exact platform
or tenant scope. Capabilities are separately named registry_read,
tenant_lifecycle, first_admin_bootstrap and configuration_publish. The current
step implements only an own-context verifier/read, with current browser identity,
source-bound grant revision and transaction locks. No registry, lifecycle,
bootstrap, publication or enrollment writer/UI is introduced early. Those are
P2-40/41/48/49 consumers. Ordinary signup/admin/portal/operator role gives none.

Enrollment policy, bound public-auth intent, purpose-limited delivery ports and
truthful method-readiness contracts have explicit validation/expiry/unknown
states, without dispatching messages or replacing the identity password/verifier.
Select the actual existing identity-side email action capture point; do not claim
phone/Apple compatibility or external delivery from a mock form. Missing future
provider configuration is recorded at its actual evidence level.

## Validation, migration and recovery plan

Baseline: run current focused identity/staff/tenant units using the existing
Python3.12 environment, then new typed/unit and actual restricted PG positives,
role/scope/instance/revocation/direct-RLS/financial-denial and serialization races.
Clean and nonempty upgrade preserve users/subjects/membership and exact financial
records; actual old username OIDC/browser remains compatible with no automatic
admission. Restore quarantines management authority before admission and requires
fresh protected manual enrollment. Forward repair or protected recovery only;
revoking a management grant never deletes finances, ownership or identity.

No current task tests are claimed by this plan. Root serializes heavy real
issuer/database/browser profiles on existing nonce-owned synthetic resources.
SQL/worker/scanner deadlines and strict inventories are retained. Load/25k/1M
stays maintainer-deferred. No shared issuer/SMTP/SMS/social application, production
activation, new infrastructure or deployment of P2-38 is authorized.

## Documentation and rolling-wave planning assessment

Read actual instructions, execution/documentation/step/planning policies, vision,
phase/pack/spec, ADR014/025/026/027 and registration/management/mock plans. Update
architecture, identity/access/data-classification/retention/privacy/threat docs,
API/client/report/manifest and progress within this approved scope. The grant is
protected administrative metadata, independently revoked/quarantined; no new
production retention term, contact directory or workspace-erasure entitlement.

Current listed states:25 completed,25 pending,2 partial out of52. Projected full
P2-38 closure:26 completed,25 pending,1 partial. The mandatory denominator and
percentage are unapproved/null, so no50/75% milestone is inferred. Phase3 broad
authoring/load remain deferred; retained targeted access/operations plans and
Phase4 PLAN-04-001 are unchanged. Define handoff only, no future-phase coding or
acceptance. Actual material compatibility/authority conflict would be escalated;
already approved separate manual management authority needs no duplicate consent.

## Historical bounded P2-15 prerequisite slice

# P2-38 — Authority and agreement contracts: bounded P2-15 prerequisite slice

Status: **in_progress — partial only**. The maintainer explicitly authorized the
minimal P2-38/P2-31/P2-41 parts needed for P2-15 in parallel, with separate reports
and without closing these entire steps. This is that authorization, not a new
phase, deployment or full-task-completion claim. Integration branch
`codex/p2-15-analytics-api`, base `c7acfbe8803e706dfaaa00d450dc7b3e14ed4b25`.

## Reconciliation and implemented scope

ADR-027 separate staff authority matrix, Sandbox agreement document/version/digest, current source/consent/generation fences and minimized read audit. Identity enrollment, broader platform-management and production assurance remain outside this slice.

Current Owner financial consent and tenant metadata privileges are reused only
for their actual purpose; they do not substitute for customer human-review
agreement or source rights. New isolated authority functions preserve Owner RLS,
separate recipient projection and non-impersonation. Only synthetic Mock source
rights can be established; no claim of hosted provider or production entitlement.
One owner coordinates migration0042; all earlier migrations stay immutable.

## Evidence and lifecycle

Current implementation and actual source-bound verification are tracked in the
[P2-15 integration report](P2-15_REPORT.md). Tests are pending at this initial
checkpoint. No actual DB/API/identity/browser test is claimed by creating this
report. The new state must participate in existing erasure/export/restore/reset
controls without a new retention SLA. Database rollback is forward repair or
protected restore, preserving historical consent/audit records; no destructive
rollback of accepted history is authorized.

## Remaining work and handoff

This limited interface does not complete the full P2-38 specification or its
story map. Keep remaining enrollment/management/UI and final integrated requirements
visible and revalidate this seam at the next task continuation. P2-15 receives only
this verified contract after its current native checks pass. No phase acceptance,
load testing, external service activation, push/main merge or deployment is included.

## Verified prerequisite handoff

Actual minimum implementation source `0c3dbc0525680d873a1645d0922c45b90f703cd2` passes the P2-15 native
1566unit/361restricted PG-RabbitMQ regression and clean/upgrade/protectedrestore,
including actual customer authority, scoped delegation/read/races/audit and
same-head restore quarantine. Full source-bound receipt custody and failed
attempts are in [P2-15](P2-15_REPORT.md). Those receipts prove only the listed
minimum slice here. **P2-38 remains partial in_progress**; no full-step acceptance,
UI/enrollment/management completion or phase approval is asserted.

## Current local implementation checkpoint

Actual baseline: `python -X utf8 -m pytest -q tests/backend/unit/test_identity.py tests/backend/unit/test_staff_routes.py` — exit0,58passed/20.04s. New contract/route units43passed/7.46s. Full Windows unit run exits1:1800passed,2failed,11skipped/223.07s; failures are existing POSIX `os.O_NOFOLLOW` and `fcntl` dependencies, not reported as a Linux pass. Mandatory source-bound Linux checks remain pending. Initial strict-evidence unit run19cases had2failed exact counts after adding9management IDs; only expected counts were advanced357→366 and476→485. Rerun19/19 and exporter14/14 pass, including replacement/skip/substitution negatives. Required inventory becomes564; no old identity/broker exception is removed.

The default host pnpm shim unexpectedly entered dependency restoration rather than generation. Both local commands were interrupted; no type/generation pass is attributed to them. Lockfiles and dependency manifests remain unchanged. Direct pinned-library offline generation succeeds with the existing host Node22; final runtime/type/build verification uses the actual pinned Linux Node24.22.3/pnpm10.34.9. Existing shared native dependencies are reused without a new installer.

Source preflight found/fixed an early diagnostic-path reference and the exact pinned issuer reset-email handler ID (`reset-credential-email`). These are preserved as preflight corrections, not passing actual issuer evidence. The new full SQL-dump management restore helper is wired prepare→dump→revoke→restore→restored→ordinary privacy replay→verify. All real PG/identity/browser/restore outcomes are still pending. No P2-38 completion or shared activation is claimed.

## R1 frozen diagnostic preparation

Configured Linux-target MyPy passes214sources. Offline generated client matches OpenAPI, and direct TypeScript client checking exits0. Current focused contracts/routes/privacy-admission/API checks77passed/17.81s. Ruff/check/format and diffcheck pass on25 changed unsealed Python files; no sealed migration is reformatted. The exact new management context metadata route is exempt from financial quarantine, while its unknown children remain quarantined; no management prefix or financial exemption is added.

Corrected both issuer probe preflight issues before any native attempt: the exact reset-credential-email ID and explicit NoRedirect. Renamed the catalog-only username field to configuration_compatible; actual login/UUID preservation is separate real browser/DB evidence. All dependency manifests/locks remain byte-identical to the base. This frozen candidate starts an actual28-case management/member/privacy/DDL diagnostic, not a full-profile receipt. Full native static, real identity/catalog/browser, migration/management restore and485PG-broker validation remain pending.

## R1 actual PG diagnostic and R2 syntax correction

Frozen R1 `a38e0da` builds the isolated test image and reaches actual PostgreSQL. The28-case diagnostic exits1: all28cases error in common migration setup (`psycopg.errors.SyntaxError`),26.86s pytest time. No test body or full-profile pass is claimed. The new environment predicate used an unparenthesized CASE inside a PL/pgSQL IF; wrapping that CASE matches accepted0011/0024 syntax. Only the unsealed0053 expression is changed; all54 predecessor seals remain unchanged. The next source repeats the actual diagnostic and still requires full mandatory native evidence.

## R2 actual diagnostic/static results and R3 recovery compatibility

Frozen R2 `faa460e658607a3a5e9b2c911b6a8021a2e7002b` passes the exact28-case actual management/member/privacy/DDL diagnostic with no skips. All current Linux static stages pass:531frontend,1815Python units,214MyPy sources, types/style/OpenAPI/client and repository checks. The carrier is deliberately stopped at the before-identity boundary with exit78; no complete/full-profile pass is claimed for R2.

A source comparison found a real compatibility gap: accepted `replay_authority` and prior staff/analytics quarantine allow the protected postgres recovery operator, while the new management hook initially omitted it. R3 adds only that existing recovery role to the unsealed new function; manual enrollment/revoke remain migrator-only and no EXECUTE privilege is added. Current owned bootstrap uses fincopilot_admin/migrator; no separate actual postgres-login result is claimed. The full final frozen source must repeat current mandatory checks.

Fourteen completed reproducible API compiler-cache records were reclaimed under the existing resource/operation locks, with immutable images, volumes and steady containers unchanged; free space increased2779832320→4124123136 bytes. Source and dependency checkouts are retained. Current SQL/worker/scanner/time/resource gates remain unchanged. Any release of the obsolete unused R2 test image records its actual prior source binding rather than pretending it contains R3.

## R3 original identity failure and bounded unchanged-source retry

Frozen R3 `03f59cfcdd76249374f99108f8d37bc8fc11ec9c` passes the current
static stages: 1,815 Python units, 531 frontend tests, MyPy 214 sources,
types/style/OpenAPI/client and repository checks. The actual owned Keycloak
26.8.2 catalog probe succeeds. The first complete carrier then exits 1 at the
existing P2-17 Unified browser scenario, before the new management flow:
balances returns 200, but cashflow repeatedly returns 409; no request abort or
server 5xx is recorded. Its restricted PostgreSQL diagnostic includes statement
timeout and `app.contribution_batch_inputs`. The rendered conflict hides the
report correctly; the later heading wait ends with TimeoutError. The absent
spending request is expected because this consumer reads balances and cashflow.
No complete identity, management-browser or full regression pass is claimed for
this attempt. Its original status and log remain immutable private evidence.

One bounded retry runs the same frozen source after checking current host
resources, reusing source-matching production images. There is no source/input,
SQL limit, browser assertion, application-memory or shared-runtime change.
The retry must itself pass all identity checks before frontend browser,
migration/restore and the complete PG/RabbitMQ profile can produce final evidence.
If the same failure recurs, it remains a concrete unresolved defect rather than
being waived or retried indefinitely.

## R3 retry outcome and compatible caller repair

The one same-source retry exits 1 at 287.71 s during disposable issuer startup:
PostgreSQL/Redis/web are healthy, Keycloak remains unhealthy and API is still
starting; no OOM is recorded. No browser or new management pass is attributed
to it. All six shared review services remain healthy. The original carrier and
this distinct failure remain private evidence; neither is discarded.

For the concrete original Unified cashflow deadline defect, the current caller
now requests at most 10 output IDs per SQL statement instead of 25. It retains
the entire selected ID set, relationship graph, source order, exact amounts,
common verified transaction and final digest/fences. The SQL helper and its
25-ID limit are unchanged; SQL1500 ms/lock1000 ms and browser assertions stay
fixed. Existing whole-window/cross-batch/failure tests are adapted to the new
caller boundary without weakening SQL-limit negatives. This small prerequisite
repair is required to verify the existing flow that precedes P2-38; it is not a
new analytics task or a capacity claim. Current architecture notes and installed
backend source audit include the caller bound. A new frozen revision must repeat
all mandatory checks; independent stages will retain their results even if an
identity stage fails, without converting an incomplete carrier into a pass.

Current local compatible-repair checks: `python -X utf8 -m pytest -q
tests/backend/unit/test_contribution_batches.py
tests/backend/unit/test_identity_enrollment_contracts.py
tests/backend/unit/test_platform_management_routes.py
tests/backend/unit/test_privacy_admission.py` exits 0, 81 passed in 10.62 s.
Ruff check and format checks exit 0. Three added unit cases cover new 10/11
boundaries and final authority loss; expected full Linux unit inventory is 1,818,
which still requires actual current-source evidence. Contract peer finds no
financial/access semantic change; real Unified, restore and full PG checks are
still required. No shared infrastructure settings or timer changes were made.
