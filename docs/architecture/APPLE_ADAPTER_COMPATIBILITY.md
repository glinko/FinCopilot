# Apple broker compatibility review for Keycloak 26.8.2

2026-12-16 · FinCopilot baseline `804b8f4` · [P2-46 scope](../implementation/phase-02/P2-46_APPLE_SIGN_IN_INTERNAL_INTEGRATION.md) · [integration preparation](../implementation/phase-02/SOCIAL_INTEGRATION_PREPARATION.md)

**Keep Apple disabled. Reject unmodified 1.18.0 for the isolated integration.**
The upstream version range includes our runtime. The candidate cannot target
the required private test issuer by configuration and conflicts with our
validation and logging requirements. This is a static review only. It does
not establish binary compatibility, provider behavior or completion of P2-46.

## Isolated adapter selected on 2026-12-16

[ADR-035](../decisions/ADR-035-isolated-apple-broker.md) authorizes the
[owned factory](../../infrastructure/keycloak-revocation/src/main/java/cv/rootnode/fincopilot/OwnedAppleFactory.java)
for private tests only. It compiles against the exact 26.8.2 issuer jars
and adds no third-party binary or hosted endpoint. The first-party bridge
terminates the provider form POST. The native issuer receives its own state
and an opaque handle for the private exchange. See the [runbook](../development/IDENTITY.md#apple-fixture-diagnostics-p2-46)
and [results](../implementation/phase-02/reports/P2-46_REPORT.md). Rebuild
and repeat the browser and signature checks on every issuer upgrade.
The external candidate assessment below remains historical.

## What was checked

The [installed catalog](IDENTITY_PROVIDER_COMPATIBILITY.md) has no Apple broker.
The [candidate's compatibility table](https://github.com/klausbetz/apple-identity-provider-keycloak/blob/1.18.0/README.md#compatibility)
pairs Keycloak >= 26.7.0 with adapter >= 1.18.0. The public repository was
unarchived at inspection. The [release](https://github.com/klausbetz/apple-identity-provider-keycloak/releases/tag/1.18.0)
was published 2026-11-27. This indicates recent activity, with no assurance
of support for future private SPI changes. Tag `1.18.0` resolved to
`0bb814e63f8765720d071e99e9bc85855e228a2a`. The [release API](https://api.github.com/repos/klausbetz/apple-identity-provider-keycloak/releases/tags/1.18.0)
reports SHA-256 `f9ebd7f211dbadf6816b3291aced0f5e9cee2fd136145ce052c57ca84696380c`
for `apple-identity-provider-1.18.0.jar`. No binary was downloaded or verified.

The [source tree](https://github.com/klausbetz/apple-identity-provider-keycloak/tree/0bb814e63f8765720d071e99e9bc85855e228a2a)
uses [Apache-2.0](https://github.com/klausbetz/apple-identity-provider-keycloak/blob/1.18.0/LICENSE)
and [Gradle](https://github.com/klausbetz/apple-identity-provider-keycloak/blob/1.18.0/build.gradle)
with Java 17 source compatibility and no Maven POM. Core, server SPI, private
SPI and services are compile-only against 26.7.0. The runtime supplies them.
Service descriptors register a social provider factory and identity mapper.
The OIDC constructor, callback, default scopes, identity extraction, external
exchange and token validation hooks inspected in [26.8.2](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/broker/oidc/OIDCIdentityProvider.java)
have corresponding source signatures. The upstream JUnit tests cover account
linking, retries and exchange parameters. A clean compile, provider discovery
and broker flow on our pinned distribution remain unverified.

## Contract findings

- **Client binding.** The [provider](https://github.com/klausbetz/apple-identity-provider-keycloak/blob/1.18.0/src/main/java/at/klausbetz/provider/AppleIdentityProvider.java#L208-L224)
  delegates browser identity extraction to Keycloak and overrides the one-argument
  token validator with `super.validateToken(encodedToken, true)`. In the
  [pinned OIDC implementation](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/broker/oidc/OIDCIdentityProvider.java)
  that boolean means `ignoreAudience`. It suppresses the configured client
  audience and issued-for checks there. Issuer, lifetime and signature
  validation alone do not prove the required client binding. Require explicit
  checks against one configured Services ID and negative tests before adoption.
- **Isolation and callback.** The [constructor](https://github.com/klausbetz/apple-identity-provider-keycloak/blob/1.18.0/src/main/java/at/klausbetz/provider/AppleIdentityProvider.java#L45-L60)
  fixes authorization, token, JWKS and issuer URLs to Apple. The
  [form POST endpoint](https://github.com/klausbetz/apple-identity-provider-keycloak/blob/1.18.0/src/main/java/at/klausbetz/provider/AppleIdentityProviderEndpoint.java)
  verifies the authentication session via state. Private endpoints and
  cross-site cookies remain unproven. The endpoint logs invalid state and,
  at debug level, identity details. The provider logs the upstream token error
  body in `sendTokenRequest`. Require sanitized error categories only.
- **Custody.** [Signing code](https://github.com/klausbetz/apple-identity-provider-keycloak/blob/1.18.0/src/main/java/at/klausbetz/provider/AppleIdentityProvider.java#L181-L196)
  resolves a vault reference with a literal configuration fallback. It handles
  PKCS#8 material in-process and sets an ES256 client assertion with a 180-day
  lifetime. A reference alone does not guarantee protected signing or rotation.
  Require synthetic keys only for fixtures and prove expiry, rollover and
  failure when the signer is unavailable. Never place a private key in a realm export.
- **Identity.** Disable token exchange, optional email linking, automatic
  profile merges and social token persistence. Preserve [ADR-033](../decisions/ADR-033-isolated-broker-linking.md)
  and the existing owned fixture's UUID guard. Apple requires a separately
  scoped opaque subject with immutable issuer and developer/client grouping.
  A relay address or first-login form data cannot establish account continuity,
  access or membership. FinCopilot continues to trust Keycloak only.

## Recommended next work

Evaluate a first-party Keycloak adapter or a reviewed upstream revision with
the above changes before approving code installation. Use fixed private
endpoints and synthetic keys. Test distinct HTTPS sites with form POST,
SameSite cookie handling, nonce, state, replay, cancellation, wrong client,
unknown keys, relay changes, missing repeat claims and distinct subjects with
identical email. Keep linking explicit with fresh proof on both sides and
preserve last-method protection. Reserve [Apple web provisioning](https://developer.apple.com/help/account/capabilities/configure-sign-in-with-apple-for-the-web/)
(primary App ID, linked Services ID, domain, return URL, team and key owner)
and actual hosted proof for Phase 3 SOCIAL-APPLE-L2.

## Reproduction

Read-only PowerShell commands used for source and metadata comparison,
condensed for repeatability. Compare the returned revision and release digest
with the pins above before relying on the assessment.

```powershell
$repo = 'klausbetz/apple-identity-provider-keycloak'
$api = "https://api.github.com/repos/$repo"
git ls-remote --tags "https://github.com/$repo.git" refs/tags/1.18.0
(Invoke-RestMethod "$api/git/trees/1.18.0?recursive=1").tree.path
(Invoke-RestMethod "$api/releases/tags/1.18.0").assets | Select-Object name,digest
$src = "https://raw.githubusercontent.com/$repo/1.18.0"
foreach ($file in 'README.md','build.gradle','LICENSE') { curl.exe -fsSL "$src/$file" }
foreach ($type in 'AppleIdentityProvider','AppleIdentityProviderEndpoint','AppleIdentityProviderConfig','AppleIdentityProviderFactory') {
    curl.exe -fsSL "$src/src/main/java/at/klausbetz/provider/$type.java"
}
curl.exe -fsSL https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/services/src/main/java/org/keycloak/broker/oidc/OIDCIdentityProvider.java
```
