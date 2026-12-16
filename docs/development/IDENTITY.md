# Development identity and sessions

**CR-0001:** the setup below is historical runtime guidance. Current source has
accepted P0-05 tenant sessions and P0-06 workspace remediation; do not build/up/migrate
it into the shared stack.
Use the isolated review command at the end. The original P0-07 runtime/realm/data
stay unchanged until06/07 integration, independent acceptance and recovery/cutover.

P0-05 implementation accepted by the maintainer; [task evidence](../implementation/phase-00/reports/P0-05_REPORT.md).
[ADR-008](../decisions/ADR-008-identity-and-sessions.md)
records the proposed architecture and threat assumptions. This is synthetic,
private development identity, not production security/MFA approval.

## Operator setup

On the designated VM, after synchronizing reviewed source:

```sh
make configure-identity
make configure-oidc
python3 scripts/configure-oidc.py --check
make install
make build
make migrate
make up
make verify
make test-integration
make test-browser
```

`configure-identity` atomically extends the original mode0600 environment only
after host, volume/network/container ownership and database-instance checks.
Existing passwords, instance ID and data stay intact. It generates independent
BFF/session keys, refuses partial/unknown environments and never rotates keys
on repeat. New bootstrap environments already contain both keys. Recover a lost
environment from its original secrets; do not regenerate over existing volumes.

`configure-oidc` uses the existing operator-only Keycloak administrator in memory
to partially update development registration policy and provision only marked
`fincopilot-bff`/`fincopilot-api` clients. It refuses unmanaged client-ID collisions.
Existing realm keys, demo user and public `fincopilot-web` protocol fixture remain.
No administrator token/password file is created. Repeating the command preserves
credentials; `--check` detects configuration/secret/audience drift without writes.

From the owner's computer use a foreground SSH tunnel:

```sh
ssh -N -L 13000:127.0.0.1:13000 -L 18080:127.0.0.1:18080 fincopilot-dev
```

Open **http://localhost:13000/login**. Both exact local ports are required for
the browser issuer/callback. `127.0.0.1` or another port is not the canonical app
origin. The old localhost3000/31300 preview tunnel is insufficient for identity.
No LAN/public application port, DNS, Portal or external-access policy is added.
Sign in as the existing synthetic `demo` user with its operator-held password,
or use provider-hosted registration with synthetic data. No custom app password
form/storage exists. Email delivery/recovery is disabled; registration email is
unverified and is not copied into the app until the provider verifies it.

## Protocol and API contract

The confidential BFF uses authorization code + S256 PKCE. Redis holds a five-minute
encrypted pending transaction: random one-use state, nonce, verifier, allowlisted
return path and a hash of the HttpOnly transaction cookie. GETDEL consumes state
atomically; a different browser, missing nonce or reused callback fails closed.
Redirects are exact `/api/auth/callback` and `/login` on the canonical origin.
No caller chooses an issuer, token URL, key source or arbitrary return URL.

FastAPI fetches discovery/JWKS/token data using fixed private Keycloak URLs and
checks canonical issuer/endpoints. Access tokens require RS256, bounded RSA keys,
signature, issuer, API audience, expiration/iat, bounded lifetime, subject/jti,
authorized party `fincopilot-bff` and token kind `Bearer`. ID tokens are separately
verified for the BFF audience, subject, nonce, authorized party and optional
access-token hash. An ID token is never an API credential. JWKS documents are
bounded64KiB/20 keys, cached300s with serialized refresh and a30s minimum retry.
Expired unverifiable keys/provider outage fail closed; there is no caller key URL.

| Endpoint | Behavior |
|---|---|
| GET `/api/auth/login` | Hosted sign-in; `mode=register` selects hosted registration; allowlisted `return_to` |
| GET `/api/auth/callback` | One-use exchange/verification; creates internal user and opaque session |
| GET `/api/auth/session` | Cookie-only current user, CSRF proof and absolute expiry; no-store |
| POST `/api/auth/logout` | Requires exact Origin + per-session X-CSRF-Token; deletes cookies/session and locally denies jti; returns fixed provider logout URL |
| GET `/api/v1/users/me` | Validated cookie or Bearer access token; returns internal UUID and optional verified email |
| `/api/v1/workspaces` |Auth plus P0-06 Owner membership/RLS; see [workspace API](../api/WORKSPACES.md) |

API errors use the existing static envelope/request ID. Raw tokens, claim values,
provider exceptions, passwords and callback URLs are not logged or reflected.
Ambiguous cookie plus Authorization, duplicate Authorization or invalid credentials
are rejected. CORS permits only the canonical origin, without cross-origin cookie
credentials. Unsafe cookie-authenticated actions require CSRF defenses.

## Storage, expiry and authorization boundary

Migration `p005_0002` adds only `app.users`: UUID, immutable issuer/subject pair,
optional verified email and creation timestamp. The pair is unique; concurrent
first sign-ins return one UUID. Different subjects/issuers sharing email remain
separate identities. Email, browser input and token roles grant no workspace or
banking permission. Workspace handlers enforce [P0-06 authorization](../security/WORKSPACE_ACCESS.md).
Runtime has DML only; the migration owner controls schema/version metadata.

The browser receives a random256-bit host-only `fc_session` cookie: HttpOnly,
SameSite=Lax, Path=/, maximum300s. Secure is set for TLS origins; production startup
is rejected. The HttpOnly transaction cookie has the same flags. No JWT/refresh
token enters browser storage, page props or URLs. Redis keys hash the cookie;
Fernet encrypts access-token/CSRF records with a separate generated per-env key.
Session TTL is the lesser of300s and access-token expiry. No refresh token is kept
or used. Expiry requires another hosted sign-in; the provider may reuse its SSO.

Server layouts verify sessions before returning protected shells. Client guards
verify on mount/focus/pageshow/visibility and every15s (4s network bound), hiding
content when unverifiable. Idle open-tab display can lag expiry by up to19s plus
browser scheduling; hidden/frozen tabs recheck on resume. API requests always
revalidate immediately. A client guard is not an authorization boundary. Future
server data loaders must use authenticated APIs independently of layouts.

Logout immediately removes the local session and stores a jti denial for remaining
token lifetime plus15s clock tolerance. Replayed cookies and that token are denied
by this API. RP logout uses client ID and exact post-logout redirect without an
ID-token URL hint; Keycloak may ask for confirmation. Cancelling provider logout
leaves provider SSO active, while the local app session is already invalid. Other
independently issued sessions/tokens remain valid until their own expiry; provider
administrative revocation is not instant offline JWT revocation (up to315s access
validation tolerance; cookie sessions expire by300s). Backchannel logout,
introspection and refresh require a separately reviewed extension.

Keycloak supports OTP/WebAuthn, but this dev flow does not require MFA or implement
step-up assurance. P0-11 owns production MFA/revocation/retention decisions. HTTP
is permitted only on private loopback through owner SSH; localhost ports share
cookie scope and the co-located IdP/operator are trusted. Production needs reviewed
TLS/domain/secret management and security policies. Session encryption does not
protect against an operator with both runtime key and Redis data. Backups remain
deferred by the owner; do not claim durable identity recovery.

## Verification and recovery

`make test-integration` uses disposable PostgreSQL/Redis for clean/idempotent
migration, privileges, transaction teardown, concurrent identity/email separation,
encrypted session/local revocation/expiry and DB loss. It does not reset live data.
`make test-browser` uses actual hosted demo login/registration with Chromium,
protected routes, callback replay, CSRF, local/provider logout, repeat UUID and
an owned session's forced Redis TTL expiry. It runs the four authenticated shell
regressions and checks an already open tab after browser-cookie expiry. Only the random registration identity and owned QA session are
removed. Passwords/cookies travel in captured process pipes; no storageState file,
trace, failing screenshot, provider HTML or raw browser exception is persisted.
The screenshot regression captures only synthetic app shells.

This migration is additive. An older API can remain deployed with the extra table
but must not be exposed as authenticated functionality. No automatic downgrade or
identity deletion is provided. Recovery requires preserving the original realm,
database and private environment; removing identity data or changing issuer/client/
session keys requires an explicit reviewed recovery plan and invalidates sessions.

## CR-0001 active tenant sessions

See the current [tenant/session API contract](../api/TENANTS.md). Global issuer+
subject identity, code/PKCE/state/nonce/JWKS and short opaque encrypted sessions
are reused. Login/registration never enroll or select a tenant. Enrollment is
operator-managed synthetic fixture data only; no HTTP administration is added.
Browser selection requires current CSRF and generation. Session records add a
nullable active tenant and its authoritative versions, plus a random256-bit
session generation. Selection/invalidation rotates generation/CSRF without
extending absolute session lifetime or changing the opaque global cookie.
Legacy records without the new fields require login again; do not reset data.

Server code obtains a transaction-scoped advisory lock derived from instance and
opaque cookie, rereads authoritative encrypted Redis state, validates identity/
revocation/generation, then takes tenant/membership share locks. Keep this context
through operation commit. Switch/logout wait for prior scoped operations; a request
with an old generation cannot run after accepted switching. Bounded DB lock waits
fail503. No Redis lease can expire underneath a committing SQL operation. Selection
changes contain no financial SQL writes; Redis CAS preserves remaining TTL and
never recreates an expired/deleted session. A failed/ambiguous network response
requires a fresh session read, not an unconditional retry. Redis/backend/DB outage
fails closed. Existing offline access-token/provider revocation bounds still apply.

Tenant/version invalidation clears active selection, retains global identity and
rotates proofs. Tenant admin has no financial bypass. Bearer/API identities retain
only global identity/eligible-metadata behavior; scoped service identities are
unavailable pending an independently authorized credential/scope design. No host,
email, role, feature or JWT tenant claim grants a tenant. Only pinned local authority
transports are accepted by browser session operations; forwarded host is not trusted.

The frontend uses the server generation in its scope keys, posts only on explicit
selection, and rechecks actor/generation/active tenant around settings reads. It
may resume an already explicitly selected server tenant, never a default/list-first
one. Cancellation/epochs, unmount-on-revalidation, safe themes and no browser token
storage are preserved. Cross-tab reset hints occur before and after selection and
logout. Client events/polling cannot retroactively retract previously served data;
the server checks every new operation. A failed logout clears UI immediately but
must not be described as successful credential revocation until the server confirms.

The API session cache retains at most three connections. Short concurrent browser
reads wait up to one second for a free Redis connection instead of failing
immediately when all three are busy. Persistent exhaustion still fails closed;
socket/connect deadlines remain one second, SQL/lock limits are unchanged.
The single lifespan client owns and closes its pool. No extra command retry,
session refresh, enrollment, cookie/generation/CSRF or permission rule is added.
Hosted checks cover parallel session reads and reject every browser API5xx,
including background UI requests. Real-cache integration cases verify temporary
contention, unchanged200/404/409 outcomes, bounded503 and cancellation recovery.

Run sequentially on the designated Linux VM:

```sh
python3 scripts/verify-tenant-identity.py
python3 scripts/verify-tenant-frontend.py
```

The hosted review script creates a nonce-owned disposable PG/Redis/Keycloak/API/web
stack. Fresh secrets remain in mode0600 temporary env/realm files and process pipes; the isolated
realm has only synthetic users. API/web test tags are separate from live tags. Only
its gateway publishes random loopback ports; a loopback HTTP proxy preserves the
canonical browser URL/origin/issuer while forwarding exclusively to those ports.
Before credentials are entered, probes at both canonical origins prove that this
proxy is active; unknown targets/CONNECT requests are denied. Cookies and redirects
are handled by Chromium without a second API-request cookie jar.
Unknown outbound requests are denied. This changes test transport, not application
issuer/CSRF/redirect validation, and does not join or mutate the shared realm/DB.
Temporary operator controls verify exact project/nonce before enrollment/revocation/
suspension/owned-session expiry. These are test-only controls, not HTTP product APIs.
Cleanup removes only that run's resources. No trace/video/credential screenshot or
storage-state file is saved. The synthetic frontend preview remains separate UI
contract evidence. A passing harness verifies its executed scenarios; source-bound
task/phase reports preserve acceptance evidence. It grants no deployment or new
provider/data-use authority.

## Phase02 registration/management planning amendment

ADR-026 places registration/enrollment and captured delivery in Phase02 P2-38–47/51. Inspect actual issuer/verifier/broker compatibility before configuration. No shared issuer change or external SMTP/SMS/OAuth setup is authorized by planning; the English registration/mock plans define evidence levels and later providers.

See [ADR-026](../decisions/ADR-026-phase-02-registration-and-tenant-management.md). Implementation and release gates remain separate.

## Isolated social login checks (P2-45 and P2-47)

[ADR-034](../decisions/ADR-034-isolated-social-brokers.md) applies only to
the owned disposable Linux verifier. With the P2-44 dependencies installed,
run these separately in a dedicated verification checkout. The machine lock,
disk and ownership checks of the existing verifier still apply.

```sh
uv run --frozen --no-sync python scripts/verify-tenant-identity.py --broker-lifecycle
uv run --frozen --no-sync python scripts/verify-tenant-identity.py --social-google
uv run --frozen --no-sync python scripts/verify-tenant-identity.py --social-facebook
```

Each social run selects exactly one fixed local provider. The private HTTP
fixture has no published port. Only its authorization form is routed through
the private browser gateway. Keycloak uses the private network for its client
requests. Run credentials are generated locally. Never enter hosted credentials
or point this fixture at a shared issuer. The social test stack selects
identity-brokering-api:v2 and disables session token storage. Google also
disables sending the ID token on logout. See the pinned
[session setting](https://github.com/keycloak/keycloak/blob/26.8.2/server-spi/src/main/java/org/keycloak/models/IdentityProviderModel.java)
and [OIDC session handling](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/broker/oidc/OIDCIdentityProvider.java).

Only the owned API receives FINCOPILOT_SANDBOX_SOCIAL. A tenant-bound login
requires fc_local_password in the signed ID token to match the current
transaction nonce. The local password action alone sets that note. No public
brand method, financial identity, schema, client contract or hosted issuer
changes. The second browser run uses P2-41 synthetic tenants and explicit
customer confirmation. Check BROKER_VERIFIED for the selected provider,
issuer_storage_verified, method_denied and explicit_join, then verify cleanup.
Treat any missing evidence as incomplete. Teardown uses the existing disposable
project ownership guard. No separate migration or shared rollback is needed.

## Apple fixture diagnostics (P2-46)

From a checkout with the locked Python environment, web dependencies and Chromium:

```sh
python -m pytest -q tests/backend/unit/test_owned_apple.py
python scripts/verify-apple-browser.py
```

The second command opens a temporary loopback listener. A fresh Chromium
process maps two different .invalid sites to loopback and pins the generated
TLS test key. No persistent browser profile or machine trust change is required.
The expected result is APPLE_POST_BROWSER_OK. Only the browser transport
is exercised. The Python provider tests separately cover signed grants.
These standalone checks issue no application session.

For the [ADR-035](../decisions/ADR-035-isolated-apple-broker.md) integration,
use the same disposable Linux environment and preflight as the Google and
Facebook checks. Run each mode separately. No Apple account or hosted key
is used. Keep the shared portal disabled for Apple.

```sh
export PATH=$HOME/.local/bin:$PATH PYTHONPATH=$PWD/apps/api/src:$PWD/packages/financial-domain/src
.venv/bin/python scripts/verify-tenant-identity.py --social-apple
```

Require BROKER_VERIFIED with provider apple, cross_site_post,
callback_replay_denied, relay_continuity, issuer_storage_verified,
method_denied and explicit_join. Check successful teardown as a separate
condition. A false apple_factory_present describes the stock Apple factory.
The dedicated factory has ID fincopilot-apple. The issuer probe checks the
single selected provider and the browser uses it.

The browser proxy handles HTTPS only for the fixed broker and provider
test sites. The private bridge maps the cross-site form POST to a single-use
local authorization handle. The native callback receives the handle and
the original Keycloak state. It never receives the Apple form or upstream
code in the query. Token exchange uses the matching verifier and a short-lived
ES256 client assertion. The public key registration is idempotent for a
single signer. Restart the whole fixture to change signers. Do not reuse
a previous issuer with new credentials or redirect a test alias to Apple.
