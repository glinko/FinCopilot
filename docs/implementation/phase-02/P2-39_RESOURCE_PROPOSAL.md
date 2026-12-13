# P2-39 — Proposed private capture resource

Status: **maintainer-approved scope; owned carrier verified and cleaned; task and narrow ADR-029 maintainer-accepted**. Date: 2026-12-12.
Prepared against main `e485daa2e1bc33568ae90c90ff3f20c27eba6550`.
This document preserves the concrete launch proposal and its approval. Actual
source-bound runs, failures and cleanup are recorded in the task report; approval
alone is not a verifier result or task completion.

## Authority and exact scope

The [P2-39 specification](P2-39_MOCK_DELIVERY_AND_PROTECTED_TEST_INBOX.md),
[mock plan](REGISTRATION_MOCK_DELIVERY_PLAN.md) and accepted
[identity compatibility contract](../../architecture/IDENTITY_PROVIDER_COMPATIBILITY.md#email-action-flow-capture-point)
require scoped approval before starting a protocol capture resource or enabling
issuer email actions. [Infrastructure Gate B](../INFRASTRUCTURE_BOOTSTRAP.md#gate-b--provisioning-approval)
requires a concrete resource/access/rollback plan before that action. Implementing
and reviewing the proposed code and L0 tests can proceed before launch approval.

The requested action is limited to adding **one temporary capture component** to
the existing nonce-owned L1 identity test fixture on the existing development VM.
Reuse that fixture's approved pinned Keycloak, BFF/API, PostgreSQL, Redis, browser,
source ownership checks, private network and verification lock. This is not a new
VM or a new shared environment. The root implementer must check current resource
headroom before launch and serialize the run with existing heavy verification.
Load/capacity testing remains deferred.

The proposed component accepts synthetic email from that run's issuer through a
fixed internal SMTP destination, and exposes only a private test-harness control
pipe. Keycloak remains the genuine normal email-action sender and verifier; the
component captures transport instead of sending externally. SMS is a delivery-port
simulation only at this step; no phone verifier is selected or claimed.

## Resource and network limits

| Item | Proposed limit or boundary |
|---|---|
| Additional component | One nonce-labeled capture process/container belonging to this fixture only |
| Memory / CPU | Hard maximum 64 MiB / 0.25 CPU; incremental estimate, not measured capacity |
| Message size | At most 64 KiB per complete message; reject oversized input before unbounded buffering |
| Capture count | At most 32 registered leases and 32 recorded delivery entries per component/run, including consumed/expired metadata; fail closed when full |
| Logical message lifetime | Positive, at most 600 seconds and never beyond the request's remaining lifetime; reads fail immediately on expiry |
| Storage | Process memory only for message bodies; no message files, application tables, persistent volume or backup |
| Inbound SMTP | Fixed internal fixture address/port only, authenticated with a random per-run secret |
| Harness control | Direct private process pipe; a control socket, if used internally, remains in an owned private directory with restricted permissions |
| Host exposure | No host TCP listener, published port, public inbox route, reverse proxy or ingress change |
| Outbound delivery | No external SMTP, HTTP/API, recipient DNS/MX lookup, forwarding or fallback |
| External services / costs | None; no provider account, external recipient, paid send or new package/service activation |

At the maximum message count and size, raw stored messages are bounded to 2 MiB;
the 64 MiB process cap includes metadata and parser/runtime overhead. Parsing,
connection count, command lengths, authentication attempts and wait durations must
also be bounded in reviewed code. Exceeding a limit returns a truthful refusal or
unavailable outcome; it does not expand the allocation or discard another run's
active capture to report a false success.

The current `CaptureConfig.max_records` bounds both leases and delivery entries.
Expiry/consume clear secret content but retain bounded metadata tombstones until
close, so new request IDs, reissues or purges do not replenish the run's budget.
Capture registration/retrieval requires current private authority and an exact
binding; a transport receipt is neither that authority nor a verifier result.

Network configuration uses only the existing fixture's private internal network.
The capture component performs no outbound network or resolver operation. Required
issuer/database/Redis traffic remains real internal traffic. A fixed internal
SMTP endpoint is not permission to accept a caller-selected hostname, perform a
recipient-domain lookup or contact an external relay.

## Secret and authority boundaries

The trusted harness creates random, short-lived run authority and separate SMTP
credentials. They are passed through restricted fixture configuration/private
pipes, never a public URL, command argument, normal console output or report.
No universal code, fixed runtime challenge or user-ID authorization header is
introduced. A pre-authentication harness actor is an opaque test-attempt binding,
not a fabricated authenticated application principal.

Before an issuer action, the harness registers an exact binding for run, harness
actor, tenant, intended purpose, recipient reference, attempt and browser/current
harness generation. The issuer's synthetic recipient alias must already match
that binding. The protocol's alias-to-binding registration is immutable for the
run; it cannot be rebound to a different actor, tenant, purpose or attempt after
messages have been accepted. SMTP headers, email subject, guessed object IDs, loopback access,
tenant administration or platform-management authority cannot substitute for it.
Unknown or ambiguous bindings are rejected, not assigned to a default tenant.

Capture retrieval repeats current authority, exact binding, expiry and revocation
checks. A private pipe can carry secret content only to its authorized harness
consumer; it must not be forwarded to tool output or ordinary test logs. Ordinary
receipts contain bounded delivery metadata/status, never addresses, verification
links, codes or SMTP bodies. The harness follows the normal issuer action in
memory, with recordings/traces and sensitive screenshots disabled. Tests inspect
logs/artifacts for leakage without printing the matched secret.

Failure simulation is trusted fixture configuration: bounded delay/drop/failure,
rate-limit and unknown outcomes. Idempotency and aggregate issue/failure budgets
survive a new request/attempt within the bounded run. A selected real adapter's
missing configuration or error never activates capture. Production-mode negative
tests must reject capture, private inbox and test issuer configuration; those
tests do not activate a production environment.

## Genuine verifier semantics remain open until observed

Capture is not proof of contact ownership, verifier completion, tenant enrollment,
financial access or actual message delivery. The component cannot mint identity
tokens, set `emailVerified`, consume actions administratively, create a second
password/OTP verifier or bypass the existing OIDC/state/nonce/PKCE/session rules.

MR-04/MR-05 require explicit distinction between capture-access restrictions and
issuer action-token behavior. The pinned Keycloak 26.8.2 source has resend
cooldown and generates another verification token; the inspected resend path
does not explicitly revoke the earlier token. The verification handler also
supports confirmation in another browser and inherits a repeatable-token default.
Source inspection is a reason to probe these behaviors, not a substitute for
actual owned-runtime evidence or permission to change them.

References: [normal verification sender/resend](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/authentication/requiredactions/VerifyEmail.java),
[verification handler](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/authentication/actiontoken/verifyemail/VerifyEmailActionTokenHandler.java),
[base action-token handler](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/authentication/actiontoken/AbstractActionTokenHandler.java),
[email cooldown](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/authentication/requiredactions/util/EmailCooldownManager.java).

The first approved L1 run must observe wrong/expired/reused actions, resend,
concurrency and another-browser behavior through the normal issuer. Removing an
old capture entry, refusing a stale harness lookup or shortening capture retention
does not invalidate an already retrieved issuer token. If genuine issuer behavior
conflicts with the required contract, record the result and obtain the actual
scoped decision before changing accepted identity semantics or adding an issuer
extension. Do not manufacture a passing MR-04/MR-05 result. The registration plan's
suggested phone TTL/attempt/cooldown values remain unadopted proposals.

P2-39 owns the delivery/capture seam and its assigned L0/L1 checks. Full published
enrollment, email recovery/contact change and genuine phone verification remain
P2-41/P2-42/P2-43; this proposal neither implements nor accepts those steps. No ADR
or accepted assurance policy changes here.

## Validation and cleanup for the proposed run

Before starting, review the prepared SMTP/control/capture code, bounds, ownership
checks, exact temporary issuer configuration and L0 results. The approval question
must identify this document and the reviewed source; approval covers only the
listed temporary resource and owned fixture configuration.

The actual run must verify authenticated SMTP capture, exact scope isolation,
wrong-authority/direct-guess negatives, no outbound delivery or DNS, expiry,
capacity/idempotency/concurrency, deterministic failure handling, no secret
leakage and normal issuer consumption. Capture alone must leave verification and
membership absent. Preserve existing genuine OIDC/BFF, legacy identity, financial
consent and RLS checks. Keep source-bound minimized receipts and distinguish L0,
internal L1 and later external L2/release L3 evidence.

The component must perform expiry/run-deadline cleanup while idle as well as on
an operation. Logical read expiry is immediate. The component-owned cleanup task
uses a tick of at most one second, so expired secret references are cleared with
at most one tick of scheduling grace while the event loop is operating. An
idle-expiry test must demonstrate that this does not need another capture/read;
run shutdown also cancels active protocol handlers and clears alias, request,
authority-scope and inbox state. This is an internal fixture cleanup bound, not a
physical zeroization guarantee, a production retention SLA or revocation of a
secret already retrieved by an authorized consumer. The core's lazy purge alone
must not be reported as automatic idle cleanup.

On success or failure, stop only the component and fixtures whose labels, nonce,
source and private directory ownership match the run. Revoke private harness
authority, close pending work and discard the in-memory capture. Restart begins
with an empty store; no backup restores captures. Delete only the owned temporary
control/configuration directory under the existing harness cleanup rules. Never
reset the shared database/realm, delete another run's files or use global prune.
Record cleanup outcome independently from test success.

Rollback is removal of this owned temporary component/configuration and return to
the previous fixture with SMTP/capture disabled. No schema/data migration, shared
realm rollback, public DNS/SMTP change or modification of the current review
release is proposed. Launch remains pending the explicit scoped approval.

## Reviewable source prepared before the launch question

Runtime and tests are frozen at `c4809e41bd86bdb7c19f8f75331256da41301308`. Actual native L0 checks pass1933Python units with zero skips, MyPy216sources and repository/style checks. The code/proposal received contract/test review; no remaining concrete implementation defect is currently reported. This evidence does not authorize or prove a listener/resource launch. The maintainer question requests only the scope above; no affirmative answer is recorded yet.

## Explicit launch authorization — 2026-12-12

The maintainer replied: «принято. разрешаю временный перехват». This approves exactly the single temporary64MiB/0.25CPU internal capture component, bounded lifetime/store, private control, no host/public ports or external sends and nonce-owned cleanup described above. It supersedes historical pending-approval text in this document/report. It does not accept P2-39, change genuine issuer token semantics, authorize shared review SMTP, real delivery, resource resizing or load testing. Implementation resumes without another confirmation of this same scope. Actual source/image/environment/resource checks still precede launch, and successful integration/cleanup must be observed rather than inferred.

The first owned run actually launched this component and received normal issuer
SMTP. Its normal verification callback wait failed; partial results and verified
fixture removal are retained in the task report/R1 evidence. A local follow-up
candidate handles genuine confirmation/continue screens and completes remaining
assigned transport checks within the same approved resource bounds. No shared
release or infrastructure allocation has changed.

Current harness ordering performs the explicit capture case after original
catalog/transport checks, restores the issuer and removes the component, then
runs the unchanged default browser baseline. This avoids waiting for unrelated
UI checks before diagnosing a capture failure. Both parts remain mandatory for
a passing carrier; no resource, public scope, verifier or timeout change follows.

Assignment clarification: P2-39 must complete genuine email action verification,
stable issuer identity and no implicit membership. Full fresh email/password
signup/login is P2-42 scope, not a new resource-approval gate. The observed owned
form has username/email but no password fields; record that limitation rather
than fabricate credentials. All assigned verifier negatives, original full
legacy OIDC regression and approved resource/cleanup bounds remain mandatory.

Final owned R8 source `36c8077` passes actual capture/issuer/transport and unchanged
browser regression,2079 Python/zero skips and20 Node contracts. All component,
controller and fixture cleanup plus six original shared service health checks
pass. See [strict evidence](reports/P2-39_EVIDENCE.json). No persistent capture
resource, public listener or shared SMTP configuration remains. Current task
review is solely the actual MR-04/MR-05 choice in proposed ADR-029; this resource
approval is already resolved and must not be requested again.
