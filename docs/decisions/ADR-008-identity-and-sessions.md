# ADR-008 — OIDC BFF identity and sessions

Status: Proposed. Date:2026-12-02. Independent review/revision: pending.

## Context and alternatives

P0-05 requires hosted OIDC, backend access-token validation, immutable identity,
protected routes and secure sessions. A browser token store would expose bearer
tokens to JavaScript and require a separate reviewed persistence/threat design.
The existing private FastAPI/Redis/Keycloak stack supports a server-side BFF.
Custom passwords or a new provider are outside scope.

## Proposed decision

Use a confidential code/S256 PKCE client with one-time cookie-bound state and
nonce, fixed canonical browser issuer/origin and fixed internal token/JWKS
transport. Validate signed ID tokens only for the RP login result; the resource
API accepts independently validated access tokens with its own audience/token
kind, never ID-token substitution. Bound JWKS size/cache/refetch/rotation and
reject unverifiable tokens on outage or invalid claims.

Give the browser only an unpredictable HttpOnly host-only SameSite=Lax cookie.
Encrypt server-side token/CSRF records in Redis, use short absolute session TTL
bounded by access-token expiry, and discard refresh tokens. Origin + CSRF proof
protect unsafe cookie-authenticated actions. Logout deletes/denies the local
session/token before provider logout. No localStorage or custom password flow.

Identity is an internal UUID unique on issuer/subject. Verified email is optional
metadata, not a lookup/merge key. Authentication grants no workspace/bank role.
Server-checked Next routes and API dependencies enforce current session validity;
client guards only improve expiry/outage UX.

## Threat assumptions and consequences

Prevent login CSRF/code injection with PKCE/state/nonce and exact redirects;
prevent token substitution/algorithm confusion with fixed key source, RS256,
issuer/audience/authorized-party/type/lifetime checks. Never trust roles supplied
by a browser or infer ownership from email. Database uniqueness handles races.
Cookie theft remains bearer-session theft until expiry/revocation; Redis/root
operators and this private development host are trusted. Encryption does not
protect an operator holding both process key and session data.

HTTP is restricted to the owner-key/loopback development environment; TLS origins
require Secure cookies and production startup remains unsupported. Localhost
ports share a cookie host, so IdP/app are trusted co-located development services;
production requires a separately approved TLS/domain/security deployment.
Provider SSO logout may require confirmation and external revocation is not
instant offline-JWT revocation; document exact tested bounds. MFA is provider
capability, not an asserted/enforced application policy until security review.

No final production secret/retention/MFA/compliance approval follows from this ADR.
Revisit under P0-11 or when adding refresh, backchannel logout, production identity
or other clients. This proposal records authorized task choices, not self-acceptance.

## CR-0001 approved amendment — 2026-12-02

Tenant-related scope is amended by accepted [ADR-014](ADR-014-tenancy.md) and the [CR approval](../implementation/phase-00/CR-0001_APPROVAL.md). Preserve all compatible original decisions and historical Proposed/review status; this amendment does not self-accept implementations. Use explicit tenant plus existing permissions, additive migrations and reviewed cutover; no first-party fallback, implicit admin finance, cross-tenant links or infrastructure expansion.

### P0-05 implementation amendment

Retain global OIDC/JWKS/identity/revocation. Add explicit browser tenant selection,
server-side membership versions and opaque session generation, fresh revalidation,
proof rotation without TTL extension, and serialization of switching/logout/scoped
operations through DB transaction locks plus Redis CAS. No caller selector/domain/
claim is a grant. Login has no default/enrollment; bearer/service identities have
no tenant-session fallback. Current source gates old user-only financial/workspace
HTTP paths until06/07. No migration, deployment or financial semantics change.
See [identity runbook](../development/IDENTITY.md#cr-0001-active-tenant-sessions).
This records the authorized implementation for review, not independent acceptance
of this slice or historical ADR status.

## P0-11 compatible privacy integration

The existing BFF/tenant-generation/Origin/CSRF transaction also governs explicit
synthetic consent list/grant/revoke. This adds no alternative identity or role
model. Consent is checked independently of active membership and source Owner.
The privacy UI invalidates local/cross-tab protected views on revocation or an
uncertain mutation response; the server rechecks the corresponding authority.
See [privacy contract](../development/PRIVACY.md). Historical Proposed status and
production identity/MFA/revocation gates are preserved, not self-approved here.
