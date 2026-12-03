> Subsequent independent acceptance: maintainer «Все ок. Продолжай»,256-file
> digest `f42c1f0c711b90af6bf39cbbf2c1abc687b894959bf1ed3f4d9e20f48c4906e9`.
> Original report below and sealed receipt remain historical evidence.

# P0-05 — CR-0001 active tenant sessions

Status: `review`; independent acceptance pending. Branch `cr-0001/p0-05`,
base HEAD `13853e0fe993e641083920753cc0eac24c24d9b6`.

## Selection and pre-implementation reconciliation

Maintainer accepted P0-04 with «Все ок. Продолжай». Verified its exact251-file
snapshot `c7d1cffb66f46f0640656a30b04e0e26191d2568466a6b9dfffeb1679d891b21`
and staged patch before edits. Dependencies02/03/04 are accepted. Reopen05 only
under the approved CR queue; preserve old05 report, applied migrations, snapshots,
index/worktree and financial data. Read root/CR/lifecycle/execution/planning,
approved architecture/identity/task/dependency reports and actual source/tests.

Reuse issuer+subject mapping, OIDC code/PKCE/state/nonce, fixed key transport,
encrypted opaque Redis sessions, CSRF/origin checks and explicit tenant DB verifier.
Existing sessions are global;04 is metadata-only. Legacy workspace/finance HTTP
routes remain user-only and cannot become a tenant fallback. No migration is needed
for the session slice. Current shared runtime remains original07 with no tenant
table; do not deploy/migrate/build over live tags, resize, expose or reset it.

## Implementation plan and documentation assessment before code

Add explicit POST selection/clear, with opaque session generation precondition and
CSRF, active tenant+membership versions in encrypted server session, fresh membership
and lifecycle checks, and no default/enrollment. Rotate generation/CSRF on selection
and invalidation without extending absolute login lifetime. Preserve global identity,
JWKS/revocation; bearer identities have no implicit tenant session/service grant.

Serialize session changes/logout and scoped operations with transaction-scoped DB
advisory locks, authoritative session reread and atomic Redis compare-and-replace
(preserve TTL, never resurrect deletion). Hold tenant/membership share locks through
each operation, compare versions and selectors, reject stale requests and return
sanitized errors. Expose a verified request-transaction seam for06/07; do not adapt
their financial schema/permissions here. Close old global workspace/financial HTTP
routes with an explicit unavailable gate while preserving their implementations and
historical router regression tests separately. This prevents a partial scope bypass.

Wire04's controller to the real selection/session-generation protocol; keep settings
validation, epoch/abort/draft reset and unavailable forms. No persistent token or
selected-tenant storage. Operator-managed explicit synthetic enrollment only; no
management HTTP writes, implicit email/domain grant or admin financial bypass.

Baseline215 aggregate +6 synthetic frontend Chromium cases;37 accepted isolated DB
tests retained. Re-run current relevant identity units before implementation. Add
real PG/Redis concurrency/revocation/session tests, preserve all old identity and
financial invariants, then hosted OIDC Chromium on owned disposable resources and
synthetic frontend regressions. Hosted fixture must not replace the shared runtime
or modify live realm/data; use isolated Keycloak/PG/Redis/API/web and canonical-origin
browser interception to private loopback ports if needed. No test secrets in output,
trace, screenshot or source. Verify exact resources/headroom before running.

Required docs: identity API/session/trust contract/runbooks/ADR-008 amendment,
tenant/financial availability handoff, frontend generation contract, tests/scripts,
README/ROADMAP/manifest/approval and this report. Broader P0DOC proposals and
PLAN-01-001..PLAN-08-001 remain pending; no future phase or custom SSO is authorized.

## Evidence and independent review

Implementation/checks ready for independent P0-05 review; no self-acceptance.06 requires a later accepted
submission/new invocation;07 remains blocked and08 gated. Ongoing backups remain
owner-deferred; shared cutover recovery/acceptance gates are unchanged.

## Implemented components and contracts

`browser_tenants.py` supplies strict selection/active DTOs, canonical browser
authority checks, advisory-locked Redis rereads and a verified request transaction.
`Sessions` adds encrypted active tenant/version/generation fields and atomic
compare-and-replace retaining TTL. `auth_routes.py` adds POST `/api/auth/tenant`
(UUID or explicit null, expected generation, exact Origin/current CSRF) and freshly
revalidated GET session; logout uses the same serialization. Failed/version-changed
membership clears selection and rotates proofs. Cookie/global identity remains
global; no new JWT, invitation, enrollment API or service grant is issued.

P0-03's existing verifier is factored into `tenant_context` for an already-owned
transaction while preserving its standalone manager/lifetime and missing-selection
guard. Session lock precedes tenant/membership locks; scoped operation holds them
through SQL commit. Redis selection changes contain no financial SQL writes.
New request transaction must be used directly by06/07, not nested with legacy scope.
DB lock waits remain bounded; lock timeout is503. Cached scope never grants access.

Settings HTTP now requires selected browser tenant, exact selector/path and session
generation; headers are in generated OpenAPI/TypeScript. Stale generation409,
foreign/missing scope404, missing browser credentials401, forged authority400.
Old CSRF403; unknown role/config fields422. Global bearer identity can read only
global identity/eligible metadata, not obtain active-tenant settings from a header
or arbitrary JWT tenant/admin claim. New source has21 OpenAPI paths.

The API app authenticates then gates workspace/financial routers501 until06/07.
Original modules, applied migrations and financial functions/data are preserved.
Two historical HTTP regression cases use a clearly test-only legacy router fixture
with all original assertions retained; actual product gate is separately tested
with tenant admin, arbitrary platform claim and valid selected context. There is
no runtime flag or deployed bypass. This preserves old contract evidence without
claiming those routers have already acquired tenant authorization.

Frontend controller compares actor/server-generation/active selection around
metadata reads, includes server generation in scope keys and posts only on explicit
selection. An already explicit server selection can resume on reload; no list-first
fallback. Old success/error/drafts/theme remain invalidated by local generations,
abort and unmount. Reset notifications occur before and after switching/logout.
Safe configuration validation and unavailable forms are retained; CSRF is used only
for its request, never saved in UI state/cache/storage. No browser JWT is introduced.

## Verification evidence (implementation versus acceptance)

Baseline identity units:18 passed before code. Final `make verify` passes216 cases
(138 backend,41 repository/VM/stack safety,37 frontend), including the new same-actor/
server-generation race. Real isolated PG/Redis44 pass plus stopped-test-DB503/200.
Actual hosted OIDC and six synthetic browser scenarios pass. All checks run on the
designated VM from `/srv/fincopilot/source`: host Python3.12.3, Node24.22.3,
pnpm10.34.9 and uv0.13.12; API/test image pins Python3.12.16. Dependencies/locks unchanged. No shared deployment or gate closure.

Observed failures and corrections: offline schema path assertion required the one
new auth route. Legacy router test fixture initially filtered route tags, but pinned
FastAPI includes nested `_IncludedRouter` objects; select those exact router objects
instead, retaining all historical HTTP assertions. Navigation fixture needed the
new session DTO fields. Corrected suites pass as above. Initial actual hosted run
failed at sign-in and was cleaned up; stage-specific diagnostics identified Keycloak `cookie_not_found` in the test
transport. Replace request-level interception with a guarded loopback HTTP proxy,
preserve separate Set-Cookie headers and let Chromium handle cookies/redirects.
Both origin probes pass before credentials are entered; the actual hosted flow
then passes. Protected temporary realm config uses explicit generated credentials.
One formatter-only sync conflict was proven/reconciled without losing local code;
an obsolete owned invocation was interrupted and cleaned up. No failed/unknown run
is reported passed.

Isolated hosted harness uses new Keycloak/PG/Redis/API/web/gateway resources with
fresh secrets in protected temporary env/realm files and labels, never shared environment/realm/data. Canonical browser
origins are retained through a guarded local HTTP proxy to owned random loopback ports;
unknown outbound requests abort. Operator fixture controls assert exact project/
nonce and support only synthetic enrollment/revocation/suspension/owned-session TTL.
Runtime review images bind production source fingerprints; test-script/doc changes
can reuse unchanged runtime code, with checkout tests/typechecks run independently.
No credentials/URLs-with-codes/raw exceptions/traces/video/hosted screenshots saved.

## Security, compatibility and remaining limits

No migration is added or edited. Original four applied migrations, pending03 tenant
migration, old01–07 reports and financial-domain code must remain hash-identical.
Legacy opaque sessions without new versioned fields require sign-in again on future
integrated cutover; no account/financial data or ongoing backup policy changes.
The shared runtime still has07 code/DB, deliberately unlike current source. No partial
deployment, public ingress, SSO/provider/domain, VM size or live data change.

Tenant membership/admin role, workspace permission and consent remain independent.
No customer financial endpoint is released by this slice. SQL setters/DB/Redis/root
operators and a compromised trusted backend remain outside the authentication
boundary. Local browser proof is not a durable permission. Already served data
cannot be retroactively erased; frontend hints/polling complement fresh API checks.
Failed logout is an error, not proof that credentials were revoked. Existing short
offline-JWT/provider revocation and TLS/MFA limitations remain documented.

Full tenant-consistent workspace/financial FKs, writers/RLS, provider namespace,
financial cross-tenant tests and shared migration/recovery are06/07 work.07 remains
blocked;08 cannot start until independently accepted integration and CR closure.

## Documentation lifecycle and phase planning

| Trigger | Documents / action | State / next owner |
|---|---|---|
| Active session/proof/locking contract | Identity runbook, tenant API/security/foundation, ADR-008 amendment | Updated; independent05 review pending |
| Frontend server generation | Frontend/UI foundation and web/client READMEs | Updated; retain04 design and guards |
| Unadapted router availability | API conventions/README, workspace/financial API and access forewords, report | Updated;06/07 must remove only after real adaptation |
| Isolated hosted/synthetic verification | Scripts/tests READMEs and this report | Updated with final evidence; independent review pending |
|04 acceptance/05 reopening | Manifest, approval record,04 foreword, Phase0 README, README/ROADMAP | Updated without other task/graph changes |
| Financial/identity invariants | Pure financial code, schema/migrations and issuer+subject mapping | Reused; no semantic change |
| Broader product/design/security documents | P0DOC-001/003 and P0-11 backlog | Remain proposed/owned by original tasks |

Phase0 only. Manifest5 completed/1 review05/1 blocked07/9 pending; historical
original-scope acceptance6/16 and revised03/04 acceptance are distinguished. Projected
05 acceptance is not current completion. No50%/75% or phase closure is reached.
Phase1–3 approved tenant amendments and PLAN-01-001..PLAN-08-001 remain current;
next-phase reconciliation/pack approval remains pending. No extra phase/spec/task
or new dependency is introduced. Existing optional product/design proposals do not
block this bounded session work; current hard gates cannot be waived.

## Final checks and original requirement mapping

| ID / check | Command / evidence | Exit | Actual result |
|---|---|---|---|
| P0-05-TEST-001 | `python3 scripts/verify-tenant-identity.py` |0|Real disposable Keycloak code/PKCE login, current principal/session, repeated subject maps to same UUID; hosted registration gets distinct UUID and zero memberships |
| P0-05-TEST-002 | `make verify`; `make test-integration` |0|Wrong issuer/audience/signature/expiration/type/key/ID-token substitution fail closed; authenticated HTTP/CSRF pipeline retained |
| P0-05-TEST-003/004 | Real PG identity race and same-email cases in integration suite |0|Concurrent first logins yield one principal; subjects/issuers with same email stay separate; no email/domain enrollment |
| P0-05-TEST-005 | Crypto/state unit cases plus actual hosted callback replay and unsafe return test |0|One-use browser-bound state/nonce/PKCE and pinned return/issuer behavior retained; replay401 and unsafe return400 |
| P0-05-TEST-006 | Actual hosted logout/replayed cookie and forced owned Redis TTL; PG revocation tests |0|Expired session/protected UI/API denied; logout deletes opaque session and revokes token; provider logout confirmation handled |
| WL-02/03 | Real PG/Redis plus hosted A/B session selection |0|Same actor, explicit membership, one active tenant, new proofs; missing/foreign/path/header/stale-generation/CSRF/Host/bearer ambiguity denied; arbitrary JWT/admin claims never grant scope |
| WL-04 | PG lifecycle/version tests and hosted revoke/suspend/expiry |0|Revocation, suspension and role-version change clear selected state/rotate proofs; global identity remains independent |
| WL-05/20 current05 scope | Actual app gate tests, hosted admin/feature and UI configuration regressions |0|Tenant/platform admin/true flag cannot open unadapted workspace/financial HTTP paths; no role/config writes or financial bypass |
| Serialization/TTL/CAS | `make test-integration` |0|Competing switches serialize, old proofs cannot overwrite; held scoped transaction completes before switch; TTL retained and CAS cannot resurrect logout |
| Full source regression | `make verify` |0|216 tests; lint/syntax/hygiene, strict mypy33 modules, client/web TS, frozen/offline locks,21-path generated OpenAPI/client match |
| Complete DB regression | `make test-integration` |0|44 real PG/Redis cases in10.71s, including original financial constraints/concurrency/exactness, nonempty07 upgrade and tenant metadata policies; stopped-test-DB readiness503/liveness200 |
| UI regression/build | `python3 scripts/verify-tenant-frontend.py` |0|Production Next build with types enabled;6 Chromium cases in20.5s covering14 routes,2 themes,320/390/1440px, keyboard, malicious metadata, stale replies, history/identity/expiry and two tabs |
| Visual inspection | Ignored synthetic `artifacts/frontend/tenant-{390,1440}.png` |—|Actual new-source screenshots inspected; layout/chooser/unavailable labels retained; no hosted credential screenshot |
| Runtime preservation | External `cr0001-p005-final-runtime-audit.private.json` |0|7 healthy/no OOM; original API/web tags match running images;24 API +5 financial installed Python hashes unchanged; DB `p007_0004`, no tenant tables,0 transactions, health/ready200, hosted tenant route404 |

Original seven acceptance criteria: provider-backed dev login/registration, immutable
verified principal, tested denial/session defenses, unchanged user migration/no source
credentials, documented logout/MFA/revocation limits, complete report/docs are ready
for reviewer assessment. **The seventh criterion, independent acceptance of this
actual source, remains pending.** The implementing agent does not mark05 completed.
WL-05 financial permission and complete tenant RLS/FK/writer evidence remain06/07;
current05 proves session boundary and denies unavailable legacy HTTP, not full finance.

All temporary containers/networks are removed. Shared listeners remain precisely
127.0.0.1:13000/18000/18080. Final point measurement:2,383,784KiB available memory,
4,140,703,744 bytes free disk; no peak/performance/capacity benchmark claimed. The
VM remains4GiB/20GiB. Ongoing backups stay deferred; no shared recovery/cutover is
performed. Success logs are restricted external test evidence, not credentials.

## Review checkpoint and handoff

Review exact source/manifest/archive and index/worktree diff against the accepted251-
file04 receipt, not unchanged Git HEAD alone. External review evidence is under the
control host's private `fincopilot-cr0001-p005` and VM
`/srv/fincopilot/deployment-records/cr0001-p005-review`. It binds256 LF-normalized
source files and preserves all prior receipts. Five migrations, seven original
01–07 reports and financial-domain code remain unchanged; no reset or rewritten
applied history. No commit/push/PR or legitimate author identity is fabricated.

06 may be selected/reopened only after independent05 acceptance and a later
invocation. It must use `browser_tenant_transaction` and current session/tenant
proofs, add compound tenant workspace ownership/membership constraints/RLS and
reconnect forms only after safe migration/negative tests. Do not remove the global
HTTP availability gate or fall back to legacy scope prematurely.07 must independently
integrate all financial relationships/writers/policies, protected recovery, full
regressions and acceptance.08 remains gated until separate CR closure. Original
financial semantics and read-only boundary persist after closure.

Broader P0DOC-001/003 product/design consolidation remains proposed, with current
contracts maintained. No new phase/pack/commercial right is accepted. This submission covers only05;
phase completion and automatic execution of another task are not authorized.

Review outcome: pending independent maintainer/authorized reviewer decision.

Final `make check` passes256 text files. Safe YAML parse validates schema1,16 unique
tasks, existing specs/reports/references, acyclic graph and only the two approved
CR dependency additions. Counts:5 completed/1 review05/1 blocked07/9 pending.
