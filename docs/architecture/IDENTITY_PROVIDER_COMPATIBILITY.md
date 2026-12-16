# Identity provider compatibility and capture boundary

Status: P2-38 source and upstream compatibility audit, 2026-12-12. Audited base:
`c268f7acf83c3fc512a9b2ea3d49b0d6b9ec3270`. This document implements the
compatibility reconciliation required by [ADR-026](../decisions/ADR-026-phase-02-registration-and-tenant-management.md)
and [P2-38](../implementation/phase-02/P2-38_IDENTITY_ENROLLMENT_AND_MANAGEMENT_CONTRACTS.md).
It does not activate a method, change a shared issuer, approve an extension or
establish external delivery. Actual P2-38 runtime results belong to its
[report](../implementation/phase-02/reports/P2-38_REPORT.md); a planned probe below
is not a passing test.

## Pinned implementation and identity continuity

Both [Compose](../../compose.yaml) and the isolated
[identity verifier](../../scripts/verify-tenant-identity.py) select:

`quay.io/keycloak/keycloak:26.8.2@sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3`.

This is the source image pin, not proof of the image currently running in the
shared review environment. This audit performs no shared-runtime inspection,
configuration update, credential read or installation. The owned isolated probe
must bind its actual version and available providers to the tested source.

[Settings](../../apps/api/src/fincopilot_api/settings.py) allow the exact local
development issuer and the established HTTPS review issuer; their fixed private
discovery/token/JWKS routes are selected by environment. Browser input cannot
select another issuer. The confidential BFF keeps code exchange, PKCE, state,
nonce, audience/signature checks and opaque cookie sessions authoritative.
Upstream social protocols terminate at a verified identity broker, not at a new
financial-app callback or provider-selected issuer.

[Identity mapping](../../apps/api/src/fincopilot_api/identity.py) keys the local
UUID by the exact issuer and subject. Username, email, E.164 number, provider
display name and tenant brand never replace that key. Legacy UUIDs, issuer/
subject values and memberships must survive upgrades and later method linking.
No contact-based account merge, fabricated email or realm-per-tenant migration
is introduced here.

[OIDC verification](../../apps/api/src/fincopilot_api/oidc.py) takes an email from
the current access token only when `email_verified` is the boolean `true`.
However, an existing `app.users.email` value is retained when a later verified
identity supplies no verified email. Consequently `Principal.email` is stored
contact metadata, not proof that the current contact is verified or that a
particular enrollment/recovery action is authorized. Later enrollment must use
fresh trusted issuer evidence bound to the current subject and intended action;
it must not promote a cached email into verification evidence. Updating this
contract does not silently clear legacy contact metadata or grant membership.

## Compatibility and evidence matrix

“Available” below describes the pinned upstream distribution or source seam.
Only an actual owned-runtime observation establishes what is installed; only a
completed method-specific flow establishes functional L1 evidence.

| Method / property | Observed repository behavior | Pinned upstream compatibility | Current evidence and next owner |
|---|---|---|---|
| Legacy username/password | Hosted Keycloak form, existing synthetic username and app issuer+subject mapping. No app password database or app password grant. `configure-oidc.py` explicitly keeps `registrationEmailAsUsername=false`. | Standard username/password authentication remains available. | Existing isolated OIDC login/registration evidence is preserved in P2-31. P2-38 reruns the intended current source; P2-42 must retain username compatibility when adding email verification. |
| Login by email | Static realm sets `loginWithEmailAllowed=true`. The app still maps the resulting issuer+subject; email is not a unique app identity. | An allowed login identifier does not itself verify possession or enroll a customer. | Source configuration only for this identifier option; no new email-verification, contact-change or email-login flow is claimed by this audit. |
| Email verification | No SMTP configuration or capture resource appears in the static realm/harness. The synthetic demo's seeded `emailVerified=true` is fixture setup, not a challenge result. | Keycloak supplies issuer-side verify-email required actions and SMTP delivery. | Compatibility is available; actual capture and normal action-token completion remain P2-39/P2-42. Current registered email input alone does not pass those steps. |
| Password reset / email change | Static realm and `configure-oidc.py` keep `resetPasswordAllowed=false`; no app-owned reset endpoint, OTP engine or capture exists. | Issuer reset-credential and required-action flows are the integration point. | Normal reset and independent recovery/session effects require P2-39/P2-42 evidence. Enabling a realm flag or finding a factory is not reset completion. |
| Phone-only registration / recovery | App requests `openid email`; no phone verifier, SMS authenticator, phone credential writer or approved extension is configured. | The upstream authenticator catalog includes generator OTP, not a verified SMS registration/recovery implementation. A phone attribute or claim mapper supplies no possession proof. | **P2-43 L1 remains unavailable until a maintained compatible identity-side verifier and independent recovery contract are selected and approved.** L0 contracts and P2-38 reconciliation can proceed; a form or synthetic `verified=true` cannot substitute. |
| Google | No configured upstream Google instance or application credentials are part of this source fixture. | A Google social factory is included in the pinned upstream catalog. | Installed factory observation is only compatibility. P2-44/45 own isolated broker/linking tests; SOCIAL-GOOGLE-L2 owns actual hosted provider proof. |
| Facebook | No configured upstream Facebook instance or application credentials are part of this source fixture. | A Facebook social factory is included in the pinned upstream catalog. | P2-44/47 must exercise its actual distinct protocol contract internally. SOCIAL-FACEBOOK-L2 remains separate; a generic OIDC stub cannot prove Facebook wire compatibility. |
| Apple | No Apple factory, adapter or configured upstream instance is present in repository configuration. | The pinned upstream social factory list contains no Apple implementation. A generic OIDC factory alone does not prove Apple compatibility. | P2-46 needs a reviewed compatible broker/adapter and Apple-specific L0/L1 fixtures; SOCIAL-APPLE-L2 requires its own hosted application/key proof. No extension is installed or selected here. |

The upstream evidence for email is the pinned
[administration guide](https://www.keycloak.org/docs/26.8.2/server_admin/#configuring-email-for-a-realm)
and [SMTP sender implementation](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/email/DefaultEmailSenderProvider.java).
The [authenticator catalog](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/resources/META-INF/services/org.keycloak.authentication.AuthenticatorFactory)
and [social factory catalog](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/resources/META-INF/services/org.keycloak.broker.social.SocialIdentityProviderFactory)
are versioned distribution evidence, not claims about an uninspected shared
runtime. Absence of a selected phone/Apple implementation is a concrete method
limitation, not a reason to block unrelated P2-38 contracts on external secrets.

Apple-specific future tests must preserve the distinction between the one-time
`user` object and ID-token claims. Apple's
[web authorization documentation](https://developer.apple.com/documentation/signinwithapple/configuring-your-webpage-for-sign-in-with-apple)
describes form-post callbacks and the first-authorization-only `user` object;
later authorization can omit that object while still including email in the ID
token. Test missing optional claims without inventing an address or parsing a
private relay into an underlying address. The adapter must also cover state,
callback/cookie handling and its approved signing-secret/key lifecycle. Apple's
[token endpoint](https://developer.apple.com/documentation/signinwithapplerestapi/generate-and-validate-tokens)
requires a client secret during code exchange; this document supplies no such
credential or hosted readiness verdict.

## Email action-flow capture point

The preferred P2-39 seam is a protocol-compatible SMTP capture bridge **inside
the separately approved, nonce-owned test environment**. Keycloak still creates
and verifies its normal email action tokens, owns passwords, enforces its action
state and presents the normal verification/reset screens. The bridge replaces
delivery transport only. It must not issue identity tokens, set `emailVerified`,
complete a required action administratively or turn a capture receipt into
membership. There is no parallel financial-app password/OTP verifier.

This recommendation does not authorize a new service. P2-39 must obtain the
explicit isolated resource/configuration approval required by the
[mock plan](../implementation/phase-02/REGISTRATION_MOCK_DELIVERY_PLAN.md) before
starting a bridge or enabling issuer email actions. No shared realm, public SMTP
port, external sender, domain, DNS or outbound mail is changed at P2-38.

The later bridge and test harness must:

- Restrict the transport destination to the approved owned private endpoint;
  external SMTP/API/DNS delivery and fallback to a real sender remain disabled.
- Bind capture retrieval to run, actor, intended tenant/action, recipient alias
  and current harness authority. A shared issuer message is not presumed to carry
  the app's tenant intent: that binding must already exist independently.
- Keep bounded, expiring synthetic link/code content in protected ephemeral
  storage. Never place it in ordinary application tables, access logs, metrics,
  screenshots or exported test artifacts. Save minimized outcome evidence only.
- Complete the captured link through the normal issuer flow; test wrong purpose,
  browser/recipient substitution, expiry, replay, resend and concurrency. A bridge
  accepting SMTP proves capture, not verifier consumption or delivery to a person.
- Verify the issuer's actual resend/action-token/recovery behavior instead of
  asserting that transport idempotency invalidates an issuer token. Required
  semantics that differ from the actual issuer need an explicit reviewed solution.
- Prove mode separation, protected TTL/size limits and nonce-owned cleanup before
  first use. A real-provider error must not enable capture, and production
  configuration must reject test delivery/issuer capabilities.

Completing password recovery or contact verification never accepts a tenant
invitation, clears a tenant suspension, restores a revoked grant, establishes
bank consent or supplies financial-action assurance. Existing separate proof and
permission checks remain authoritative.

## Minimal owned-runtime compatibility probe

Extend the existing isolated `scripts/verify-tenant-identity.py` carrier rather
than adding an unrelated issuer or inspecting private shared configuration.
The proposed read-only observation is:

1. Reuse its source binding, exact project/nonce and container/image ownership
   checks. Obtain an administrator access token for this disposable issuer only,
   using its existing private bootstrap context; keep it in memory with bounded
   requests and no redirects, proxies, raw bodies or credential output.
2. GET the fixed `/admin/serverinfo` endpoint. Project only
   `systemInfo.version`, closed factory-presence booleans and normalized provider
   IDs. The [pinned implementation](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/services/resources/admin/info/ServerInfoAdminResource.java)
   combines general/social entries in `identityProviders`; inspect that field
   rather than assuming the separate social list is the whole catalog. Never
   persist system properties, startup paths, memory/host details or raw SPI data.
3. GET fixed realm authentication provider/required-action endpoints and the
   realm's current public configuration projection. Check the actual installed
   username/password, reset-email/reset-password, `VERIFY_EMAIL` and
   `UPDATE_PASSWORD` seams; observe `oidc`, `google`, `facebook`, and whether any
   Apple/phone/SMS implementation is actually present. Runtime absence is an
   explicit compatibility result, not a fabricated functional pass.
4. Record exact effective registration/login/verification/reset booleans,
   `smtp_configured` only, configured upstream count and closed known provider
   IDs. Do not export SMTP values, client secrets, provider configuration, user
   records or action links. Distinguish factories available from instances
   configured and methods functionally exercised.
5. Require the actual version to match 26.8.2 and preserve the existing real
   username login, signup-with-zero-memberships, OIDC/session and financial
   negatives. Do not enable reset, send mail, create an upstream provider or
   install an extension as part of this probe. Save only source-bound sanitized
   compatibility results in the existing evidence/report path.

The normal protected admin API and the catalog endpoint are observation tools,
not new product management authority. An inaccessible or unexpected catalog must
be reported honestly; it does not justify querying arbitrary hosts or substituting
static catalogs for the intended actual-runtime result.

## Evidence levels and concrete handoff

| Level | Permitted claim | Required follow-up |
|---|---|---|
| L0 | Typed method/purpose/selection and identity-continuity contracts, source/upstream compatibility audit and bounded fixture negatives. | No real contact verification, captured recovery or hosted social completion claim. |
| L1 | Actual owned issuer/BFF/PostgreSQL/Redis/browser observations and method-specific internal flows, with protected capture where needed. | P2-39/42 supply email capture and normal verification/reset; P2-43 needs its real selected verifier; P2-44–47 need actual internal broker adapters and cases. A catalog observation alone is only compatibility evidence. |
| L2 | Separately authorized actual sender/SMS service or hosted social application with owned recipients/accounts and method-specific receipts. | MAIL-01, SMS-L2-01, SOCIAL-GOOGLE-L2, SOCIAL-APPLE-L2 and SOCIAL-FACEBOOK-L2 remain distinct early Phase 3 obligations, including TR-04/05/06/07/21 portions. |
| L3 | Independently reviewed release configuration, security/privacy/operations and approved production identity/delivery readiness. | Phase 7 / TR-24; never inferred from a successful synthetic run or missing external credentials being deferred. |

Provider credentials are not needed to finish the current compatibility contract.
They become relevant only to their explicitly assigned real integration. Phone
and Apple implementation choices remain visible technical handoffs; this document
does not choose a new verifier, third-party package, paid service or assurance
policy. Existing identity, tenant, workspace, financial source and consent
boundaries remain separate throughout.

## Actual current owned L1 catalog result — 2026-12-12

The source-bound run at `ae840d68a80ef8ebdaf1a1d63db5643ac3cc9fa3` executes the read-only catalog probe against the nonce-owned pinned issuer and separately completes actual legacy username/OIDC and management browser checks. This is installed-catalog/configuration evidence, not actual email/SMS/hosted social verification. Shared issuer/configuration remains untouched. Exact closed result and external-method boundaries are retained in [P2-38 evidence](../implementation/phase-02/reports/P2-38_EVIDENCE.json).

```json
{
  "actual_external_delivery_or_provider_login_verified": false,
  "apple_factory_present": false,
  "configured_external_identity_providers": 0,
  "facebook_factory_present": true,
  "google_factory_present": true,
  "legacy_username_configuration_compatible": true,
  "normal_email_action_handler": true,
  "normal_password_reset_handler": true,
  "phone_or_sms_verifier_catalogue_present": false,
  "reset_password_enabled": false,
  "scope": "owned-L1-installed-catalog-only",
  "smtp_configured": false,
  "version": "26.8.2"
}
```

## P2-43 disposable verifier amendment

The earlier catalog snapshot still describes the unmodified distribution.
[ADR-032](../decisions/ADR-032-sandbox-phone-verification.md) selects the
first-party fincopilot-phone authenticator only in the pinned disposable
26.8.2 issuer. The default configuration never enables the verifier. The
private test uses a single closed tenant, OIDC code flow and PKCE, the
existing BFF audience and active-session checks, and a signed session note
for this instance. It requests only openid. A marker from another run, a
normal token without that proof, or an attempted public brand substitution
fails. No normal deployment advertises this method.

Run the isolated probe with `python scripts/verify-tenant-identity.py --phone-lifecycle`
on the approved verification host under its exclusive lock. Do not combine it
with a hosted provider run, email capture, or a public issuer. The parent
generates the keys and receives aggregate outcomes. No operator reads codes.
See [P2-43 evidence](../implementation/phase-02/reports/P2-43_REPORT.md)
for the actual level reached.

## P2-44 internal broker compatibility

[ADR-033](../decisions/ADR-033-isolated-broker-linking.md) covers a single
disposable Keycloak JVM. The local issuer remains fincopilot-dev. Its
dedicated owned-oidc instance accepts one private synthetic upstream. The
second realm is a test provider with no independent application or tenant
authority. The BFF cannot accept that realm's tokens. Only the existing
confidential BFF callback and the broker's fixed upstream callback are used.
The issuer validates the upstream code flow, signature and state. The test
asserts nonce, PKCE, expected client and redirect on both browser hops.

Run `python scripts/verify-tenant-identity.py --broker-lifecycle` on the
approved verification host. The exclusive mode generates disposable secrets
and accounts, including an account with only the prelinked method. It checks
the installed provider, the browser lifecycle and restricted application
reads. Its read-only database assertions return booleans only. On failure
preserve the sanitized stage, verify removal of the nonce-owned stack and
start with a fresh run. No manual login, copied provider tokens, account
console or independent deployment is required.

The [source-bound report](../implementation/phase-02/reports/P2-44_REPORT.md)
records the actual checks. The generic fixture supplies no Google, Apple or
Facebook wire evidence. P2-45 through P2-47 each require distinct provider
behavior. No permanent realm, public login choice or cloud redirect is enabled.
