# P0-05 — Identity & Authentication Report

Status:`completed`. Maintainer accepted the concrete P0-05 change set in chat:
«Принял. Продолжй»,2026-12-02 UTC. Reviewed180-file source manifest digest:
`fe17cbe06f97968e9585b4f4b33659cc5d708380926d0454170f831f25da45b0`.
The original review snapshot/receipt remains preserved outside Git. Evidence below
describes that submission; historical pending-review wording is superseded here.
Branch:`phase-00/p0-05`; base HEAD:`13853e0fe993e641083920753cc0eac24c24d9b6`.
Implementation commit pending legitimate author identity. Windows source and
`/srv/fincopilot/source` remain the existing working checkouts; prior source/
index/worktree checkpoints preserved. No other agent/task owner is active.

## Selection, acceptance and pre-implementation audit

Maintainer explicitly accepted P0-03/P0-04 and resumed development. Accepted
aggregate167-file digest is recorded in their reports. P0-02/03/04 are verified
hard dependencies, not merely manifest flags. On11:09 UTC all7 containers were
healthy, MemAvailable2511MiB and root about8.8GiB free. The existing API/typed
client, roles/migrations, Redis, private Keycloak and UI are reused. Existing
80 unit/safety/component tests,4 PostgreSQL tests,4 browser scenarios and actual
protocol/DB-loss/drift/role/persistence checks form the baseline.

There is no identity table/auth dependency/session store yet. The public test
OIDC client uses code/PKCE but is not application authentication; registration
is disabled and UI routes are explicitly unprotected previews. Initial accepted
realm/client/users and private environment must be preserved while adding the
reviewed BFF configuration. No production identity/provider resources are needed.

Original AGENTS, vision/phase requirements, execution/planning/document lifecycle,
relevant ADRs and API/UI contracts were inspected. User resumption resolves the
prior review blocker; any later blocked audit starts fresh. The goal tool's
status is user-controlled and is not silently rewritten to claim completion.

## Plan, auth contract and scope

Use FastAPI as an OIDC BFF: confidential client, authorization code/S256 PKCE,
one-time state bound to an HttpOnly transaction cookie, nonce and signed ID-token
validation. The backend independently validates API **access** tokens (issuer,
audience, RS256 signature/expiry/iat/jti/subject/authorized party/token kind);
ID tokens cannot be used as API access tokens. Controlled fixed-endpoint JWKS
cache/rotation must fail closed and rate-limit refresh on unknown kids.

Browser receives an opaque HttpOnly/SameSite cookie, not JWTs or localStorage.
Server-side Redis sessions encrypt token/CSRF payloads with a generated per-env
key and bounded TTL; discard refresh tokens. Use Origin + per-session CSRF proof
for cookie-authenticated unsafe actions. Logout deletes the local session and
denies its access-token jti until expiry; provider RP logout uses client ID and
fixed redirect, avoiding ID-token hints in URLs. Document SSO/MFA/revocation limits.

Provision internal UUID by unique immutable `(issuer, subject)` with concurrent
first-login safety; email is optional verified metadata and never merges users.
Add only the user migration; workspace/banking permissions remain absent. Implement
real `/api/v1/users/me`, protected API dependencies and server-checked app routes,
provider-hosted login/register/logout/session expiry and safe UI errors.

Canonical dev app origin will be `http://localhost:13000`, matching the existing
VM loopback gateway and browser tests; IdP remains localhost18080. Add a separate
managed confidential `fincopilot-bff` client and API audience; keep the original
public protocol-test client. Exact callback/logout redirects replace wildcards
for the real BFF. Existing localhost3000 preview-only tunnel docs are reconciled.
No public route, new identity provider, custom password handling, real customer
data, workspace rule, paid resource or unrelated GPU/service change is included.

## Verification plan and documentation impact

Test real hosted login/registration and /users/me; wrong issuer/audience/signature,
expiry/ID-token misuse, unknown-key refresh/rotation/outage, concurrent mapping,
same-email distinct subjects, CSRF, state/nonce/redirect attacks, logout/session
expiry and protected route/API rejection. Use generated in-memory signing keys/
tokens for negative cases and actual PostgreSQL + Keycloak for integration.
Do not persist/log browser tokens, passwords or failing auth-page snapshots.

Required in scope: Proposed ADR-008 and authentication/session/threat assumptions,
API/auth/setup/realm/UI contracts, migration and exact test evidence, root commands,
this report/manifest/ROADMAP. Broader P0-11 security/retention/MFA/production policies
remain explicit future work. P0DOC-001/003 product/design proposals do not block
this identity seam; new auth boundary is documented before implementation.

## Rolling-wave planning and recovery checkpoint

Phase0:4/16 accepted;5/16 projected if this task is independently accepted. No50%,
75% or closure milestone. Phase1 baseline and Phase2 draft remain future planning
under existing PLAN-01-001/PLAN-02-001. No new phase or pack implementation.
P0DOC-002 receives actual auth/session resource risks under its existing owner.

The preceding sections preserve the pre-implementation plan. Final implementation
and actual evidence follow; no independent acceptance is inferred from tests.

## Implemented scope and changed boundaries

- `oidc.py`: fixed internal discovery/token/JWKS transport, canonical signed claims,
  RS256 key/document/cache/refetch bounds, PKCE, ID-token nonce/subject/party/hash
  validation. ID tokens cannot authorize API requests. Static failure categories
  and callback stages contain no tokens, claim values or provider exception text.
- `sessions.py`/`auth_routes.py`: encrypted Redis pending transactions/sessions,
  one-use browser-bound state, opaque HttpOnly cookies, Origin/CSRF checks, local
  logout/jti denial and fixed provider logout. No refresh token persistence.
- `identity.py` and migration `p005_0002`: unique immutable issuer/subject to UUID,
  concurrent first-login safety, optional verified email, no email merge/roles.
  `/users/me` is real; workspaces require authentication but remain501.
- Next server layout, SessionGuard, hosted login/register links and SignOut:
  protected shells, no-store session checks and explicit hidden/unavailable state
  on outage/expiry. Rewrites use fixed private BFF/API origins. Browser receives
  neither JWTs nor server secrets. User/password forms are provider-hosted.
- Guarded environment extension, managed-client configurator, generated API/types,
  dependency locks, CLI/root targets, unit/integration/real-browser checks and docs.
  API adds Authlib1.9.10, PyJWT2.15.1, cryptography51.0.0 and httpx2 2.17.0.
  Old dev-only httpx is replaced by the runtime's httpx2; API-client/Next TS pins
  and existing PostgreSQL/queue/GPU/other applications are unchanged.

The existing environment was atomically extended without changing its prior
credentials/instance. Repeated configure/check passes without key rotation. The
live realm was partially extended, preserving existing keys/users/public fixture.
BFF has exact callback/logout URIs, PKCE, API-only access audience, no implicit,
password/device/service-account/offline flow, and no role-derived app permissions.
Only basic/email plus protocol scopes are linked; unnecessary profile scope is
omitted. Master administrator credentials/tokens are operator-only, never injected
into API/web or stored in a configurator file.

## Contracts, migration and recovery

[Identity runbook](../../../development/IDENTITY.md) specifies endpoints, exact
two-port owner SSH tunnel, canonical localhost13000/18080, allowed returns, cookie
flags, CSRF, provider/MFA/revocation limits and recovery. [API conventions](../../../api/CONVENTIONS.md)
and actual generated OpenAPI/TypeScript reflect401/503/authenticated501 contracts.
`p005_0002` upgrades `p003_0001` additively and is the actual live head. Fresh and
repeated migration, DML grants and version-table/DDL restrictions passed. No
financial tables or workspace grant is added. No destructive downgrade is supplied.
Older code can coexist with the added table but cannot claim authenticated app
behavior; recovery requires an explicitly reviewed preserved-source/environment/
realm plan. No volume deletion, data reset, new public listener, resize or backup.

## Actual verification evidence

All commands ran on the designated VM in `/srv/fincopilot/source`, using pinned
Python3.12/Node24.22.3/pnpm10.34.9/uv0.13.12 and synthetic data only.

| Check | Command / artifact | Exit | Actual result |
|---|---|---|---|
| Baseline/regressions | `make verify` |0|100 tests:7 repository +22 Proxmox safety +12 stack safety +50 backend +9 frontend; Ruff/ESLint/strict mypy16 modules/client+web TS/frozen offline locks/schema drift passed |
| Protocol/config | `make configure-identity`; `make configure-oidc`; `python3 scripts/configure-oidc.py --check` |0|Atomic extension/idempotence and live managed redirects, secret, scope links, audience mapper and registration policy verified |
| API contracts | `make generate-api-client`; `make check-api-client` within verify |0|Actual offline OpenAPI and generated TypeScript agree; no hand-authored schema |
| Real isolated persistence/auth | `make test-integration` final run |0|7 tests passed in5.63s; source hashes inside test image checked before pytest |
| DB loss | Same harness stops only its disposable PostgreSQL |0|Bounded sanitized readiness503 and liveness200; owned containers/network removed; live DB untouched |
| Runtime build/migration | `make build`; `make migrate`; `make up` |0|Sequential API/web standalone builds, guarded head applied and7 services healthy |
| Infrastructure regression | `make verify-infra` |0|Actual ports/private networks/limits/roles/cache/broker/public fixture PKCE, signature and table persistence across7-service restart; reset refused without deletion |
| Hosted identity/UI | `make test-browser` |0|Actual Chromium hosted demo sign-in and synthetic registration, fixed UUID on repeat,11 anonymous route denials, callback replay/CSRF denial, logout, replayed cookie denial, open-tab cookie expiry and owned Redis TTL expiry |
| Authenticated UI regression | Four Playwright scenarios inside identity harness |0|All14 route shells,1440/390/320 layout/navigation, keyboard/focus/settings labels, sanitized metadata failure/retry |
| Runtime/source audit | Private `audit-p005.py` / deployment receipt |0|7 healthy/no OOM, current API/web platform manifests,16 installed Python file hashes and12 package versions match source/pins; health/ready200, anonymous me401, login200, protected Today307 to login |
| Manifest/hygiene | Safe JSON-schema YAML parse with installed js-yaml4.3.2, schema/ID/path/status/reference/DFS checks; repository check/syntax |0|16 unique acyclic tasks; only intended state transitions;180 text source files/no skipped binaries before final report sealing |

| Mandatory scenario | Evidence |
|---|---|
| P0-05-TEST-001 |Real hosted login to `/users/me`; signed JWT + real PG/Redis integration tests the Bearer and cookie branches returning the same principal |
| P0-05-TEST-002 |Unit negative issuer/audience/signature/expiry/kind/party/subject/jti/time bounds; ID-token misuse401; bounded/rotating/offline JWKS; malformed provider documents fail closed |
| P0-05-TEST-003 |12 concurrent first-provision requests return one UUID/row on actual PostgreSQL |
| P0-05-TEST-004 |Different subjects and issuers sharing email remain distinct UUIDs; actual authenticated API returns separate principals |
| P0-05-TEST-005 |PKCE/nonce/state binding, one-use callback replay, arbitrary returns/mode and cross-origin/missing CSRF rejected |
| P0-05-TEST-006 |Actual provider/local logout, stolen cookie denial, signed Bearer denial after same-session logout, browser-cookie expiry and forced TTL expiry of only owned session; UI/API fail closed |

### Failures found and resolved, not counted as passes

Initial configurator used the wrong administrator username; corrected to the
existing `fc-dev-admin`. A misplaced new-test cleanup failed, was corrected and
retested. Transport originally assigned every source file mtime0; an equal-size
edit reused an obsolete BuildKit context entry. The private sync now updates
timestamps and the harness verifies test source hashes before running; final
runtime source/package/platform audits independently confirmed current artifacts.
A redundant harness invocation was stopped; verification now has a nonblocking
operator lock for its shared image/compact resources.

Initial real login was rejected at access validation because the BFF lacked its
required basic scope link. The dedicated client-scope Admin API fixed this;
client representation PUT alone did not change existing links. Configured scopes
are checked as sets, audience mapper configuration as required fields (provider
adds defaults). No issuer/token/subject validation was weakened. The protected
shell keyboard test now waits for the verified shell; the expiry test uses the
newly signed-in tab. All failures preceded the final successful evidence above.

## Acceptance, security/privacy review and limitations

Provider-hosted registration/sign-in, backend verification/identity mapping,
unauthorized fail-closed behavior, migration, logout/expiry/CSRF/cookie tests and
required documentation have actual evidence. Reviewer acceptance remains pending.

No password system, email identity merge, self-assigned role, workspace/banking
permission, refresh/browser JWT store, open redirect, arbitrary issuer/key URL,
customer financial data, telemetry, external AI, production provider, unrelated
project test or public exposure was introduced. Test secrets/signing keys live in
memory; hosted credentials/cookies use captured pipes. No provider forms, failing
screenshots, browser storageState, raw callback URLs or token traces are saved.
The registration QA user is removed by exact random username/provider UUID and
issuer/subject; other users stay intact. Screenshot fixtures show synthetic shells.

| Limitation / exception | Owner / next action |
|---|---|
| Private loopback HTTP, trusted co-located localhost services/operator; Secure cookie unit-tested for TLS but no production TLS deployment |P0-11/production deployment review |
| Absolute cookie TTL<=300s, no refresh; idle open tab display may lag by15s poll +4s network bound/browser scheduling; API validates every request |Documented development session contract; future refresh needs separate threat review |
| Logout invalidates local cookie/jti; other sessions and provider administrative revocation are bounded by access expiry/15s tolerance, not instantaneous backchannel logout |P0-11; provider confirmation can be cancelled leaving SSO active but local session gone |
| Provider OTP/WebAuthn capability is not enforced MFA/step-up policy; email delivery/recovery disabled |P0-11/production identity decisions |
| Authentication is not tenant authorization; workspace/financial/privacy controls remain unavailable |P0-06/07/11; never infer grants from UUID/email/token roles |
|4GiB/20GiB compact guest; backups deferred by explicit owner choice |Preserve sizing and waiver; measure worker/concurrent loads before capacity claims |
| Working source has no implementation commit or push; legitimate author identity remains unset |Review exact private source manifest/archive; do not invent an author or acceptance |

Point-in-time12:04 UTC runtime audit: MemAvailable2407632KiB (~2351MiB),
root free6188892160 bytes (~5.76GiB). API92.31MiB/256MiB, web55.05/256,
Keycloak456.8/1024, gateway25.38/64, PostgreSQL38.77/512, RabbitMQ79.03/512,
Redis8.426/128. This is a snapshot during verification, not a peak/load benchmark.
No OOM or public/network policy change was observed.

## Documentation impact and downstream handoff

Required in-scope checks passed: new Proposed ADR-008 before implementation and
IDENTITY runbook; updated SECURITY, API/client contract, root/package/setup/UI/
infrastructure/test docs, ROADMAP, manifest and this report. Original AGENTS,
PROJECT_VISION, foundation phase and execution/planning/lifecycle rules stay intact.
No speculative production architecture or future-phase pack was implemented.

P0DOC-001 product decision-log and P0DOC-003 consolidated design-system proposals
remain before substantive workspace/product UI expansion; this task reuses the
existing required hosted-auth seam. P0DOC-002 receives measured identity/session/
compact-resource/MFA/revocation limitations for P0-11 risk consolidation. Phase1
and Phase2 planning remain under PLAN-01-001/PLAN-02-001; no threshold is reached:
4/16 tasks accepted,5/16 only if an independent reviewer accepts this task.

P0-06 receives stable Principal UUID, optional email, protected API dependency and
server-checked UI seam; it must add authorization itself. P0-07/11/15 receive the
actual schema/session/error contracts and explicit limitations. Scope does not
include creating workspaces, resetting data or beginning another task.

## Review outcome and next action

P0-05 is `review`, not `completed`. ADR-008 is Proposed, not self-accepted.
Current source archive/manifest and binary staged/worktree patches are preserved
outside Git on control/VM under the P0-05 review checkpoint. Exact receipt digest
is external to the report to avoid a self-referential source hash. All earlier
accepted/review snapshots remain preserved. No commit hash is invented.

Independent maintainer review/acceptance of this concrete change set is the next
gate under AGENTS.md section4 and the execution protocol. Do not auto-start P0-06
or claim the Phase0 objective complete. The prior P0-03/04 review blocker was
resolved by the maintainer; this is a new review handoff, not a repeated old blocker.
