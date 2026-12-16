# ADR-031 — Sandbox credential and contact revocation

Status: **Accepted for option A on the isolated synthetic test stand only.**
Authority: the maintainer explicitly approved option A; production and shared
issuer adoption remain outside that approval.
Scope: P2-42, owned synthetic issuer/BFF/browser integration, Keycloak 26.8.2.
The bounded pinned issuer extension and uncached online authorization dependency
below are authorized only for that owned isolated stand. No shared realm change,
deployment or production policy is authorized. The [implementation report](../implementation/phase-02/reports/P2-42_REPORT.md)
records later isolated results separately from this decision.

## Context and already approved behavior

[P2-42](../implementation/phase-02/P2-42_EMAIL_REGISTRATION_AND_CAPTURED_RECOVERY.md)
and [ADR-026](ADR-026-phase-02-registration-and-tenant-management.md) already
require genuine email/password registration, verification, recovery, contact
change and session invalidation. Passwords and signed actions remain at the
issuer; capture replaces delivery only. [ADR-029](ADR-029-sandbox-email-verification-semantics.md)
does not relax password-reset or contact-change revocation requirements.

The required security result is rejection of **every pre-change application
cookie and human-user bearer credential**, including another browser and the
browser performing the change, after the successful mutation commits. Dropping
the final browser callback or leaving the issuer logout checkbox unchecked must
not preserve old authority. Requests beginning authorization after that commit
must be denied; existing source/role/consent checks at protected writes and
commit remain required. This does not claim retroactive cancellation of a
response already sent or a distributed transaction across issuer and app DB.

The current app validates signed access tokens offline in `oidc.py`.
`sessions.py` stores encrypted, bounded browser records and revokes the current
cookie/JTI on local logout. It has no issuer-subject-wide security generation or
online issuer session check. Its short lifetime is not immediate revocation.
Fresh verified contact evidence must come from the freshly validated OIDC
identity, never a cached `Principal.email`, query hint or capture receipt.

## Verified pinned issuer capabilities

These are source observations, not native fixture test results:

- Native [UpdatePassword](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/services/src/main/java/org/keycloak/authentication/requiredactions/UpdatePassword.java)
  invokes other-session logout only for the submitted `logout-sessions` option.
  [AuthenticatorUtil](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/services/src/main/java/org/keycloak/authentication/AuthenticatorUtil.java)
  excludes the current authentication session. Its regular/offline compatibility
  branch is not a mandatory password-change policy. Likewise, the native
  [email action handler](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/services/src/main/java/org/keycloak/authentication/actiontoken/updateemail/UpdateEmailActionTokenHandler.java)
  logs out other sessions only when the signed action carries that choice.
- [Profile.java](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/common/src/main/java/org/keycloak/common/Profile.java)
  marks Workflows supported/default in this pin; describing it as preview would
  be inaccurate. However, its registered [event factories](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/model/jpa/src/main/resources/META-INF/services/org.keycloak.models.workflow.WorkflowEventProviderFactory)
  do not include credential/password/email changes, and its [step factories](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/services/src/main/resources/META-INF/services/org.keycloak.models.workflow.WorkflowStepProviderFactory)
  do not include user logout. Latest documentation must not substitute for this
  pinned catalogue. [Workflow event processing](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/model/jpa/src/main/java/org/keycloak/models/workflow/DefaultWorkflowProvider.java)
  also catches processing failures. No built-in workflow configuration identified
  here supplies the required synchronous fail-closed mutation policy.
- [Access-token introspection](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/services/src/main/java/org/keycloak/protocol/oidc/AccessTokenIntrospectionProvider.java)
  checks issuer signature, token/client validity, the current user session and
  current user validity. It requires the authenticated client in the token's
  audience. It can reject an old token after its issuer session is removed; it
  cannot make an otherwise surviving session disappear merely because a
  password changed. Backchannel notification alone also does not create that
  mutation policy or guarantee delivery.
- The [event listener interface](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/server-spi-private/src/main/java/org/keycloak/events/EventListenerProvider.java)
  runs within the issuer transaction and permits transactional persistence.
  Nevertheless, [EventBuilder](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/server-spi-private/src/main/java/org/keycloak/events/EventBuilder.java)
  catches listener exceptions. A listener throwing an exception is **not** proof
  that the credential mutation rolls back. Explicit rollback-only handling and
  actual rollback tests are necessary; the [transaction API](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/server-spi/src/main/java/org/keycloak/models/KeycloakTransaction.java)
  exposes that operation. Event details must not be logged or copied to the app.

## Two concrete alternatives

### A — Issuer session-removal policy plus ordinary introspection

Add a small version-pinned issuer extension for the owned realm. On successful
native password credential update/reset and actual email replacement, it removes
all of that exact realm/user's regular and offline sessions, including the
current SSO session, and invalidates pending authentications that could continue
old authority. It must not use `logoutOtherSessions`, depend on a checkbox,
browser callback or external notification, or perform password mutation itself.
Use the issuer's [session-provider operations](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/server-spi/src/main/java/org/keycloak/models/UserSessionProvider.java),
not direct writes into its tables. Successful event coverage, duplicate legacy
and current credential events, transaction rollback, persistent offline sessions
and concurrent login/refresh need native proof before this is a valid solution.
The supported mutation paths must be explicit; account-console, administrative
or broker paths cannot silently escape the rule if enabled in that realm.

The BFF/API performs bounded, uncached issuer introspection for every cookie and
human-user bearer authorization, in addition to existing signature/audience and
local revocation checks. `active` must be the boolean `true`; bind the result to
the already verified issuer/subject/token identity. A missing session, inactive
token or inconsistent result denies access; outage/malformed response is a
truthful unavailable response, never offline fallback. No positive cache window.
Add the confidential BFF client to the intended token audience rather than
enabling the introspection audience-bypass compatibility setting. Its ordinary
OIDC client credential is not an issuer administrator credential.

This is the smallest proposed architecture change: existing issuer sessions and
standard introspection remain the revocation authority. Costs are one online
check per authorization, issuer availability dependency, a maintained Java/SPI
artifact pinned and tested on upgrades, and deliberate fresh login after change.
Removal/commit/cache race behavior is an implementation risk to resolve, not a
capability already proved by reading the interface. If native tests cannot prove
the all-old guarantee, do not approve a weaker result under this option.

### B — Explicit transactional issuer security generation

Add an issuer-owned per-subject security generation changed atomically with each
successful password/contact mutation. Bind it immutably to an authenticated
issuer session and signed tokens at genuine authentication. Refreshing a token
from an old SSO session must not acquire the new generation automatically.
Before accepting any application credential, compare its signed/session-bound
generation with current authoritative issuer state. Fail closed for missing,
stale or unavailable state. A version-pinned issuer verifier can enforce this
inside introspection; the private [token-verifier extension point](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/server-spi-private/src/main/java/org/keycloak/protocol/oidc/verifier/TokenVerifierProvider.java)
exists, but its complete coverage and transactional storage must be implemented
and proved. Reading a mutable user attribute into the introspection response
without comparing the original credential generation would be unsafe.

This option makes the revocation boundary independent of session enumeration and
same-second token timestamps. It adds new identity state, concurrency/locking,
claim/refresh/verifier contracts, upgrade/restore rules and migration of existing
sessions. It is a larger material change; no new endpoint, database table or
mutable user-profile attribute is silently authorized by choosing to investigate
it. It still uses the native verifier and never puts administrator access or
password storage in the BFF. Old credentials missing the generation must be
rejected at rollout; they cannot be silently backfilled as current.

## Accepted bounded decision and approval boundary

Select **A as the bounded Sandbox implementation candidate**: the maintainer
authorized a maintained, pinned issuer extension and mandatory uncached
introspection on the isolated test stand. Preserve the full all-old requirement.
Option B needs a separate explicit selection if A's session/race tests fail;
there is no automatic fallback or hidden escalation to a new identity store.

The real decision is the introduction and maintenance of issuer-side code and
an online authorization dependency. It is not whether to honor already-approved
session invalidation, nor a new acceptance gate for routine P2-42 native signup,
capture, UI or recovery integration. Those independent portions and P2-40/P2-41
may continue with revocation evidence explicitly pending. This ADR does not
accept P2-42, change phase/deployment gates or amend production issuer policy.

Do not substitute a theme-hidden checkbox, client-supplied action status,
shorter JWT expiry, best-effort webhook, admin credential in the BFF, contact
matching, or local capture deletion for the selected security boundary.

## Closed acceptance matrix — planned, not executed

| ID | Owned scenario | Required observable result |
|---|---|---|
| CR-01 | At least two independent pre-change SSO/browser sessions and human bearer tokens | All work before mutation; after genuine reset commits every saved old cookie and token is rejected, including the initiating browser. |
| CR-02 | Same reset with logout option unchecked and final callback deliberately dropped | Same rejection; no callback, query parameter or browser acknowledgement drives revocation. |
| CR-03 | Genuine confirmed contact replacement with fresh reauthentication | Stable issuer subject/local UUID; all old credentials rejected; only fresh verified OIDC supplies new contact; memberships/financial grants unchanged. |
| CR-04 | Pending, wrong-purpose, expired, replayed or abandoned action | No successful credential/contact replacement and no invented success; correct native verifier semantics and capture budgets retained. |
| CR-05 | Native password policy rejection and injected extension persistence/removal failure | No committed successful mutation without its required revocation; actual old/new password/contact behavior proves rollback. Merely logging an exception fails this case. |
| CR-06 | Concurrent reset/contact action, old-session refresh/login and protected requests | No old authority survives the committed boundary; no fresh credential is laundered from an old SSO session. Existing current-role/source/consent commit checks remain. |
| CR-07 | Offline session/token and issuer restart | Persistent old authority cannot return after cache miss/restart; unapproved grant types are denied rather than omitted from the claim. |
| CR-08 | Introspection unavailable, timeout, redirected/malformed/oversized reply, wrong audience/subject/token | Access fails closed with bounded truthful errors; no cached/offline fallback or audience-bypass option. |
| CR-09 | Fresh native password login after change | New normal OIDC flow succeeds for same identity, old password fails, no automatic tenant/financial authority. |
| CR-10 | Extension absent/wrong version or realm policy missing | Owned readiness/deployment refuses the revocation-enabled flow; no silent unguarded configuration. |
| CR-11 | Another subject/realm plus existing tenant/source isolation | Its valid sessions remain valid; no broad realm logout, contact-based identity merge or administrator financial bypass. |
| CR-12 | Secret custody, notices and cleanup | Only existing private capture carries action/notice content; no password/token/contact in logs, screenshots or ordinary receipts; owned resources and original configuration restored. |

For A, CR-05/06/07 are the feasibility proof for native transactional session
removal, not deferred load testing. For B, also prove same-second successive
changes, concurrent generation increments, immutable old-session generation,
missing-generation rollout denial and restore without resurrecting old authority.
Record source/image/configuration pins and separate failed from passing runs.

## Consequences, rollback and reconsideration

The accepted isolated implementation must update the threat/access/session
contracts, fixture issuer build, bounded transport tests and actual owned
browser evidence together. Disabling
the new check while keeping a revocation-required flow available is not a safe
rollback: disable that flow and require fresh sessions instead. Shared/public
issuer changes and production rollout remain separately authorized.

Reconsider only with a newly pinned issuer's demonstrated built-in mandatory
mutation revocation, a proven simpler transactional hook, or native failure of
the chosen design. Feature marketing, an available logout endpoint and a green
UI flow alone do not establish this guarantee.

## 2026-12-15 · approved isolated previous-address notice

The maintainer approved a separate post-commit listener for the disposable
issuer only. Require a confirmed replacement, matching immutable subject,
verified current address, no pending replacement, owned synthetic aliases
and the private capture transport. Never forward a link or replacement
address to the previous contact. A rollback sends nothing. A failed or
unobserved capture cannot count as delivery and does not undo revocation.
No public issuer installation, external delivery or production use is approved.
