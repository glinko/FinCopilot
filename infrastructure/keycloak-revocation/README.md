# Owned credential-revocation issuer candidate

This is **only** the ADR-031 option-A isolated synthetic fixture artifact. It is
not installed in shared/default review or production issuers. Java contract
checks run in the compiler stage against the exact issuer's own jars; they do
not prove persistent-session, transaction/cache or concurrent-login behavior.
The CR-01–12 native matrix remains required before a revocation pass claim.

## Build and private fixture wiring

The root checkout is the build context; the Dockerfile is
`infrastructure/keycloak-revocation/Dockerfile`. No Maven or dependency download
occurs in a build step. The compiler copies all dependency jars from the pinned
Keycloak 26.8.2 image, compiles with `javac --release 21`, runs the assertion driver
and packages only the issuer classes and service descriptor. The final
stage adds that jar to the same pinned issuer, retaining its original runtime
user, entrypoint and command. The compiler and test classes do not enter it.

Compiler source: official Docker Hub `library/eclipse-temurin:21-jdk-noble`.
Its public registry index's Linux/amd64 child manifest was resolved as
`sha256:abf9481575ec50158e91bca2e040d1b2084a19d1489a8be3ec5867ecb24dc902`.
No local/VM image was pulled or built while preparing this candidate. Digest
pinning makes the selected image immutable even if the discovery tag changes.

Use only the opt-in owned image. Before issuer startup, set realm import:

```text
id = fc-<32 lowercase hex run nonce>
realm = fincopilot-dev
attributes["fincopilot.capture.instance"] = <same nonce>
```

Configure the discovered `events-listener` SPI provider
`fincopilot-credential-revocation` with these exact nonsecret values:

```text
KC_SPI_EVENTS_LISTENER__FINCOPILOT_CREDENTIAL_REVOCATION__ENVIRONMENT=synthetic-owned
KC_SPI_EVENTS_LISTENER__FINCOPILOT_CREDENTIAL_REVOCATION__INSTANCE_ID=<same nonce>
KC_SPI_EVENTS_LISTENER__FINCOPILOT_CREDENTIAL_REVOCATION__REALM_ID=fc-<same nonce>
KC_SPI_EVENTS_LISTENER__FINCOPILOT_CONTACT_NOTICE__ENVIRONMENT=synthetic-owned
KC_SPI_EVENTS_LISTENER__FINCOPILOT_CONTACT_NOTICE__INSTANCE_ID=<same nonce>
KC_SPI_EVENTS_LISTENER__FINCOPILOT_CONTACT_NOTICE__REALM_ID=fc-<same nonce>
```

The factory is global **in this opt-in image only**, avoiding dependence on the
realm's mutable `eventsListeners` list. Missing configuration, a different
Keycloak version or production-mode configuration stops factory initialization.
Master/unrelated realm events are ignored. The owned realm's ID, fixed name and
nonce attribute must agree before every sensitive event and again at prepare.
The fixture controller must independently prove image/configuration ownership;
this provider is not an authorization grant to modify any installed issuer.

The realm ID is exactly 35 characters, preserving the full run nonce within
the pinned [RealmEntity ID column's 36-character limit](https://github.com/keycloak/keycloak/blob/26.8.2/model/jpa/src/main/java/org/keycloak/models/jpa/entities/RealmEntity.java#L55-L58).
Longer legacy prefixes are rejected, not truncated; the realm name and nonce
attribute bindings remain unchanged. This corrects a concrete schema mismatch,
but does not establish the cause of an earlier native startup failure whose
issuer diagnostics were unavailable.

## Mutation and failure contract

- Successful user `UPDATE_CREDENTIAL` with exact `credential_type=password`,
  legacy `UPDATE_PASSWORD` and actual `UPDATE_EMAIL` schedule revocation.
  Error events, verification-message send and other credential types do not.
- Successful administrative USER update conservatively revokes sessions because
  the update can contain contact or embedded credentials. Administrative
  `users/<subject>/reset-password` ACTION and exact credential UPDATE/DELETE
  also revoke. Representations and contact/password values are never read.
  New users and execute-actions-email send requests do not themselves mutate
  credentials. An enabled alternative mutation surface still needs native event
  coverage proof; this catalogue is not a claim about arbitrary federation.
- A successful event initializes the native session providers and collects both
  bounded regular/offline sets before queuing any removal. It validates every
  returned realm/user and queues **all** removals in the active transaction,
  including the current same-user SSO when still staged. This occurs before the
  native persistent-session prepare drains its tasks. A matching authenticated
  action session receives the native `END_AFTER_REQUIRED_ACTIONS` note so normal
  completion cannot attach a replacement SSO to that old action flow. One late
  prepare per subject rechecks ownership and unchanged fault policy and removes
  pending authentication roots without retaining the current root. Duplicate
  successful events do not duplicate the operation. Native rollback, concurrent
  refresh and restart evidence is still required; queued tasks are not proof of
  successful persistent revocation.
- The isolated candidate permits at most 64 regular and 64 offline sessions per
  affected subject and 32 affected subjects per request. Overflow fails closed
  before removal, rather than silently ignoring sessions beyond a page. These
  are test-fixture bounds, not a production policy or session-count guarantee.
- Listener setup and prepare failure explicitly mark the issuer transaction
  rollback-only and throw only a fixed exception without original cause. This
  is necessary because native EventBuilder catches listener exceptions. No
  outbound webhook, backchannel delivery or logs are part of this policy.

Current-root removal may prevent continuation of the already-created login
callback. The owned browser must establish that the genuine mutation committed
and start a fresh ordinary OIDC/password flow; it must not synthesize a callback
or preserve the old session to hide a failure. Native evidence must establish
the exact prepare/commit/cache behavior and failure rollback. If it cannot,
stop the affected claim; option B is not silently adopted.

The BFF-side uncached standard introspection, strict token/audience binding and
fail-closed unavailable handling are separately owned integration changes. This
jar alone does not invalidate offline-validated JWTs in the app.

## Denial-only native rollback probes

The protected fixture operator may set the **exact owned realm's** attribute
`fincopilot.capture.revocationFault` to one of these two values:

```text
<same run nonce>:before_remove
<same run nonce>:after_remove
```

Removing the attribute restores ordinary behavior. An empty attribute, wrong
nonce or any other present value fails closed before removal; there is no
`skip`, `allow` or `off` attribute value. A private operator command named `off`
must remove the attribute, not write that string. The normal realm ID/name/nonce
checks still apply. No browser command, public endpoint, password body or caller
identity selects a probe. These controls remain isolated-fixture-only.

`before_remove` fails in the event handler after bounded readonly collection and
before queuing any session removal. `after_remove` fails in late prepare, after
regular, offline/current and pending-authentication removals have been requested.
Both take the same generic
exception and explicit rollback-only path as a real removal failure. Neither
can permit a credential mutation without its revocation policy.

The factory implements Keycloak's existing `ServerInfoAwareProviderFactory`.
The existing protected `/admin/serverinfo` provider `operationalInfo` contains
these five nonsecret string fields. Only the full isolated recovery run adds
the sixth field `refresh_overlap` documented below.

```text
policy_version = owned-credential-revocation-v1
before_remove_faults = decimal integer from 0 through 32
after_remove_faults = decimal integer from 0 through 32
failure_stage = one fixed owned event/prepare/intentional-fault stage, or none
failure_count = decimal integer from 0 through 32
```

Counters are atomic, monotonic and saturating for that factory process. They
advance only when the selected fault is actually reached, not when armed or
rejected as malformed. No subject, realm ID, nonce, contact, token, password or
event data enters them; there is no event logging or new HTTP endpoint. The
private operator can compare a one-step counter delta before and after a native
mutation attempt, then disarm in `finally` and use fresh ordinary old/new-password
OIDC logins to prove actual persistence/rollback. A counter proves hook execution,
**not** password rollback, successful revocation or transaction/cache atomicity.
Those remain native acceptance oracles. Logging a generic error alone cannot
pass CR-05, and revoked old sessions after a failed mutation are only fail-safe
invalidation, not proof the new password was committed.

The two failure fields describe only the last recorded listener failure and its
cumulative bounded count since factory process startup. They contain no exception
messages, identifiers or action data. `none` corresponds to zero failures; the
enum distinguishes event setup/removal/auth-note, prepare ownership/policy/root
cleanup and the two intentional denial hooks. A zero count does not prove the
native transaction committed or that another provider succeeded. The private
capture controller can read this closed projection before failed-run teardown;
the existing browser policy receipt and all revocation decisions stay unchanged.

## Old-address notice in the owned email fixture

The separately approved global `fincopilot-contact-notice` listener is confined
to this image. On a successful [UPDATE_EMAIL event](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/services/src/main/java/org/keycloak/authentication/requiredactions/UpdateEmail.java)
it keeps only one unambiguous old/new synthetic alias pair and subject in
transaction memory. Rollback discards that state. The native [action handler](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/services/src/main/java/org/keycloak/authentication/actiontoken/updateemail/UpdateEmailActionTokenHandler.java)
sets verification after raising the success event, so the observer checks
the committed user in a fresh transaction. It requires the same owned realm,
nonce, verified new alias and no pending email. A failed check suppresses
the send. The revocation listener stays independent.

Only the existing authenticated `capture:2525` configuration is accepted.
The observer uses Keycloak's email sender with the old synthetic address
and fixed text. No link, account identifier or new address is included.
Keep issuer event and SMTP failure logging suppressed in this fixture.
An attempted or ambiguous send is never retried. The private harness must
verify the captured message at the original actor's exact registered alias.
No external delivery, durable outbox or production notification is claimed.

## CR-06 password reset and refresh

The full isolated email lifecycle sets
`KC_SPI_EVENTS_LISTENER__FINCOPILOT_CREDENTIAL_REVOCATION__REFRESH_OVERLAP`
to the same instance nonce. Omit this setting for ordinary operation.
It is absent from the shared issuer and enrollment-only checks.

A single password event with multiple old sessions and no injected fault
can wait up to nine seconds between collecting sessions and removing them.
Only a successful refresh event for the same owned realm, subject, listed
session and BFF client counts. The observer keeps identifiers in memory
during the wait and drops them immediately afterwards. A timeout or
interruption cannot bypass removal. The private status is one of IDLE,
WAITING, MISSED and MATCHED. Only MATCHED can pass the final check.

The browser observes the exact native password POST and requests a refresh
through its private lease handle before waiting for the reset response.
The controller retains any new authority. A successful fresh password login
must precede the denial checks for every unexpired bearer, the held code
and the latest refresh credential. This tests one interleaving inside a
single disposable issuer. It does not prove all scheduling orders, new
login races, contact-change concurrency or persistent restart behavior.
