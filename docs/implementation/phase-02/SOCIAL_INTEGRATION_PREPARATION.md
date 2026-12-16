# Social sign-in integration preparation

Updated 2026-12-16. [Google](reports/P2-45_REPORT.md) and [Facebook](reports/P2-47_REPORT.md) passed internal checks. [Apple](reports/P2-46_REPORT.md) now has standalone verification in progress. The original plan follows.

Prepared 2026-12-15 on 04aeca59a1eba3b8a7f5370295ebcc948f16225a.
The maintainer accepted [P2-44](reports/P2-44_REPORT.md). This is a planning
and offline test change. P2-45, P2-46 and P2-47 remain pending. No hosted
client, secret, package, DNS, deployment or issuer change was made.

## Implementation order

1. Start with [Google](P2-45_GOOGLE_SIGN_IN_INTERNAL_INTEGRATION.md).
   Use the built-in OIDC verifier against an owned, Google-shaped test
   issuer. Exercise the real BFF and explicit customer admission. Keep the
   P2-44 generic fixture as a regression. Do not relabel its results.
2. Review the Apple adapter and prepare independent Meta OAuth fixtures in
   parallel. Give each fixture its own alias, issuer/client settings, keys,
   tests and disposable data. Serialize changes to the shared verifier,
   policy resolution, schema, browser launcher and VM. Keep one manifest
   assignment per implementation change.
3. Integrate [Apple](P2-46_APPLE_SIGN_IN_INTERNAL_INTEGRATION.md) and
   [Facebook](P2-47_FACEBOOK_SIGN_IN_INTERNAL_INTEGRATION.md) independently.
   An Apple adapter decision need not hold up Facebook.
4. Hosted provider checks remain SOCIAL-GOOGLE-L2, SOCIAL-APPLE-L2 and
   SOCIAL-FACEBOOK-L2 in Phase 3. Real delivery, bank authorization and
   production activation are separate decisions.

## Common changes to design before implementation

| Current behavior | Required change and evidence |
| --- | --- |
| [P2-44 service](../../../infrastructure/keycloak-revocation/src/main/java/cv/rootnode/fincopilot/OwnedBrokerService.java) checks one alias and canonical UUIDs. [Authenticator](../../../infrastructure/keycloak-revocation/src/main/java/cv/rootnode/fincopilot/OwnedBrokerAuthenticator.java) and template also select one alias. | Keep that guard for the generic fixture. Resolve each new alias against immutable issuer-side configuration. Preserve external IDs as case-sensitive, bounded, opaque strings. Never parse as numbers or UUIDs, normalize, truncate or match by email. Scope Google by issuer, Apple by configured issuer and developer/client grouping, Facebook by app. Never repoint an alias to a different authority. Test collisions across aliases and client changes. |
| The [browser scenario](../../../apps/web/tests/broker-lifecycle.mjs) expects a specific local OIDC redirect, nonce, PKCE and prompt. | Share local BFF checks. Split upstream browser drivers by protocol, including callback method and cookie assumptions. Do not add a user-selectable issuer or accept an external token at the API. Keep the local issuer and subject as the only financial identity. |
| [Auth routes](../../../apps/api/src/fincopilot_api/auth_routes.py), [brand model](../../../apps/api/src/fincopilot_api/public_brand.py) and [SQL resolver](../../../apps/api/src/fincopilot_api/migrations/versions/p240_0056_public_brand.py) only resolve username/password. | For a provider-specific branded journey, use a server-bound method, published tenant revision, purpose and browser transaction. Check readiness and tenant allowlist on entry and callback, including the method actually used. Reject a changed method, stale revision or disabled tenant before joining. Never pass a social assertion as a password login. If extending SQL, create a new migration and exercise clean and nonempty upgrades, keep 0056 intact. |
| [Admission](../../../apps/api/src/fincopilot_api/customer_enrollment.py) requires a current verified local email. The disposable broker requires an existing account for linking. | A linked subject can authenticate without an upstream email. Use the current local verified contact and explicit P2-41 confirmation for an eligible join. If the local proof is missing, keep the session unenrolled and route to separate verification. Never synthesize an email, use a cached principal, infer staff rights or auto-create membership. First social-only signup without a local method needs a separate recovery decision. |
| [ADR-033](../../decisions/ADR-033-isolated-broker-linking.md) covers a single synthetic upstream in one disposable JVM. | Preserve two fresh proofs, explicit confirmation, atomic uniqueness, old-session revocation, last-method protection and rollback. Verify concurrent linkage, cancellation and stale forms. Material changes to the approved issuer configuration, authority, credential handling or third-party installation require a scoped decision before activation. |

## Provider fixtures and exit cases

Use synthetic keys generated per run. Never send a request to a real provider
during these tests. Allow only the owned callback and backchannel. Check the
outgoing request and persisted result, including absence of upstream tokens
in browser storage, logs and financial data.

### Google — R2-GOOGLE-01

The [pinned Google adapter](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/social/google/GoogleIdentityProvider.java#L41-L64)
sets real endpoints and defaults to openid, profile and email. A URL override
alone is unsuitable for isolation. Use a test-only OIDC instance and check
the [Google OIDC contract](https://developers.google.com/identity/openid-connect/openid-connect).
Request openid and email for contact cases, omit profile, offline access and
unrelated APIs. Later verify the actual adapter independently.

- Accept a valid code with matching issuer, signature, audience, authorized
  party where applicable, expiry, state and nonce. Keep sub stable on email
  change. Include a long digit string with leading zeros.
- Reject wrong client, issuer, key, nonce, expired token, cancellation and
  replay. Test missing or unverified email, same email with a different sub,
  and a matching hd with no membership. Verify joining and policy withdrawal
  on the real internal enrollment path.

### Apple — R2-APPLE-01

The [installed catalog](../../architecture/IDENTITY_PROVIDER_COMPATIBILITY.md)
has no Apple provider. Evaluate a pinned first-party issuer adapter against
[the external candidate](https://github.com/klausbetz/apple-identity-provider-keycloak#compatibility).
The candidate documents versions from 1.18.0 for Keycloak from 26.7.0 and
expects raw signing key material in client configuration. That is a review
item, not compatibility evidence. Check license, maintenance, pin and digest,
dependencies, private endpoint support, key custody and rotation, disable
automatic linking and any unnecessary token exchange. Install nothing until
the issuer and secret-handling decision is recorded.

- Exercise an HTTPS cross-site form POST at the broker, state and nonce
  binding, SameSite behavior, replay, cancellation and wrong audience.
  Two localhost ports alone cannot prove cross-site browser behavior.
- Separate the first authorization's user data from verified claims. Test
  missing name and email on repeat, relay and changed address with stable sub,
  another sub with the same address, expired client assertion, signing-key
  rotation and unknown issuer key. Never infer a real contact from a relay.
  See [Apple web sign-in](https://developer.apple.com/documentation/signinwithapple/configuring-your-webpage-for-sign-in-with-apple).

### Facebook — R2-FACEBOOK-01

The [pinned Facebook adapter](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/social/facebook/FacebookIdentityProvider.java#L35-L90)
uses OAuth and predefined public endpoints and profile fields. Use an
isolated OAuth fixture with separate authorization, token, inspection and
profile responses. Do not model a Facebook access token as a Google ID token.
Check the [Meta login flow](https://developers.facebook.com/documentation/facebook-login/guides/advanced/manual-flow).

- Compare validated app ID and user ID with the intended app and profile ID.
  Keep IDs opaque and app-scoped. Test wrong app, mismatched profile, expired
  or revoked token, refusal of email, partial permissions and cancellation.
- Keep the profile to the needed identifier and optional email. No friends,
  posts, ads or offline token store. Verify removal and reauthentication after
  revocation. Preserve local history and independent recovery.

## Later operator handoff

No credentials are needed for the internal work. Do not register placeholder
callbacks. Obtain the final exact HTTPS broker return URL from the approved
deployed issuer for each alias. The existing application callback belongs to
the BFF and is not the upstream return URL.

| Hosted check | Inputs when authorized |
| --- | --- |
| Google | Dedicated web OAuth client and test audience, client ID, secret reference, exact authorized redirect and owned test account. |
| Apple | [Apple Developer web setup](https://developer.apple.com/help/account/capabilities/configure-sign-in-with-apple-for-the-web/), eligible primary App ID with Sign in with Apple, linked Services ID, domain and return URL, Team ID, Key ID, protected signing key reference and rotation owner. |
| Facebook | Development app with Facebook Login, app ID, secret reference, exact valid OAuth redirect and authorized test account. Verify allowed permissions and revocation handling before publication. |

Keep secrets in approved storage. Do not paste credentials into tickets,
chat, test vectors or documentation. Rollback of this preparation removes
only test and documentation changes. The shared service is unchanged.

## Offline evidence

Windows project virtual environment, base 04aeca59. The existing subset
passed 506 tests. Added [14 boundary checks](../../../tests/backend/unit/test_social_integration_boundaries.py)
for release state, method binding, upstream issuer and opaque bearer rejection,
verified local contact and identity continuity. The combined selection passed
520 tests, exit 0. No provider behavior or hosted readiness is inferred.

```powershell
$env:PYTHONPATH="$PWD/apps/api/src;$PWD/packages/financial-domain/src"
python -X utf8 -m pytest -q --tb=short tests/backend/unit/test_identity_enrollment_contracts.py tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_capture_lifecycle.py tests/backend/unit/test_customer_enrollment_contracts.py tests/backend/unit/test_public_brand_contracts.py tests/backend/unit/test_public_brand_routes.py tests/backend/unit/test_identity.py tests/backend/unit/test_phone_capture_contract.py tests/backend/unit/test_identity_catalog_probe.py tests/backend/unit/test_branded_auth.py tests/backend/unit/test_credential_revocation_transport.py tests/backend/unit/test_revocation_fail_closed.py tests/repository/test_keycloak_revocation.py tests/backend/unit/test_identity_broker_fixture.py tests/repository/test_broker_lifecycle.py tests/backend/unit/test_social_integration_boundaries.py
ruff check tests/backend/unit/test_social_integration_boundaries.py
```
