# Identity delivery capture — P2-39

Status: implementation preparation; L0 checks and scoped resource approval are
tracked in [P2-39](../implementation/phase-02/reports/P2-39_REPORT.md). This is
harness-only synthetic transport, not a public inbox, contact verifier or deployed
sender. The shared review release remains P2-38.

## Reused contract and private authority

Reuse P2-38 DeliveryRequest/Result/Port and explicit adapter selection. Recipient
and content travel separately as SecretStr; ordinary results contain only request
identity, mode/outcome and bounded retry metadata. A selected real port with
missing configuration remains unavailable, with no capture fallback. No new
public API, frontend, dependency, financial table or migration is introduced.

CaptureConfig accepts development/synthetic/capture and an owned fixture only.
The protocol entry point must also check actual process environment and instance
nonce before binding. A random per-run capture capability, separate SMTP
credentials and exact current binding protect the private boundary. Bindings
include run, opaque harness actor, tenant, recipient reference, purpose, attempt,
browser digest, generation and positive bounded expiry. No tenant, platform or
technical role substitutes for this authority; pre-authentication harness actors
are not fabricated authenticated product principals.

CaptureInbox owns bounded memory, current checks, atomic idempotency and late
revocation fences. Request values are copied before awaited delay. Exact
concurrent duplicates share a pending result; conflicting reuse fails. Delayed
work rechecks authority/binding before capture. Read repeats exact binding and
currentness; consume/revoke/close remove usable content. Superseding an attempt
invalidates capture access only, never a genuine issuer token or BFF session.

The process has at most32 leases and32 delivery records for its entire run,
including expired/consumed tombstones. Purge/resend does not reset these transport
budgets; a product retry must not construct another inbox to manufacture capacity.
These are fixture transport bounds, not adopted authentication attempt guarantees.
Messages are at most64KiB, binding/access lifetime at most600seconds and never
beyond the run deadline. Component-owned idle cleanup/run shutdown is mandatory;
lazy refusal of expired reads alone is insufficient retention evidence. Actual
cleanup scheduling and its tests are recorded before any launch claim.

Trusted fixture simulation covers delay/drop/failure/rate-limit/unknown, never a
public tenant switch. A capture outcome is neither message delivery to a person,
verified contact, admission, bank consent, KYC nor financial MFA. Source facts,
exact Money, global user preference, independent agreements and RLS are unchanged.

## Proposed actual issuer boundary

The reviewable [resource proposal](../implementation/phase-02/P2-39_RESOURCE_PROPOSAL.md)
limits one temporary64MiB/0.25CPU component to the existing nonce-owned L1 fixture.
It uses authenticated internal SMTP with no host listener/ingress, and private
harness control. The issuer sends through a fixed internal destination; no relay,
recipient DNS/MX lookup, external API/SMTP or paid service exists at this boundary.
The alias is registered against one immutable exact binding before the action;
unknown/ambiguous/rebound aliases fail. Do not infer tenant or purpose from MIME
subject/headers. SMTP cannot itself attest an application enrollment intent.

The genuine pinned issuer creates/consumes verification challenges. No fixture
sets emailVerified, signs identity claims, supplies a universal OTP or implements
a financial-app password engine. Capture-specific replay/browser restrictions
must never be reported as stronger issuer guarantees. In Keycloak26.8.2 the
[base handler](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/authentication/actiontoken/AbstractActionTokenHandler.java)
allows repeated token handling, and the
[email action handler](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/authentication/actiontoken/verifyemail/VerifyEmailActionTokenHandler.java)
contains explicit alternate-browser confirmation. Actual MR-04/MR-05 issuer
resend/expiry/replay behavior remains an owned-probe question; no requirement is
silently relaxed. Later P2-41/42/43 owns full admission/recovery/contact flows and
a genuine phone verifier. Real email/SMS/hosted-provider proof remains L2.

## Lifecycle and evidence

No body/link/code/recipient/capability appears in ordinary logs, telemetry,
reports, screenshots, application tables, persisted message files or backups.
Only the current authorized private harness channel may receive secret content.
Keep bounded references in process memory, perform idle expiry and discard them
on revoke/close/nonce-owned fixture cleanup; do not promise physical memory zeroing
or a new production retention SLA. Restart starts empty, without restore replay.
No public inbox route or source export can expose another actor's capture.

L0 exercises actual transport state and protocol parser with in-memory fake
streams, not a launched SMTP server or actual verifier. L1 requires separately
approved actual owned issuer/BFF/PG/Redis/private capture and minimized source-bound
receipts, with real wrong-scope, no-egress, lifecycle and normal-verifier checks.
A failed/missing L1 check remains explicit. Production/review/mixed/test-instance
configuration must refuse activation; negative startup checks are not production
release proof. Return to the prior fixture by removing only journaled owned
component/configuration after revoking authority. No shared realm/data reset.

## Current prepared-source checkpoint

Source c4809e4 passes actual native L0 Python/repository checks:1933units, zero skips and MyPy216sources. [Minimized L0 evidence](../implementation/phase-02/reports/P2-39_L0_EVIDENCE.json) is explicitly not actual SMTP/issuer/L1 evidence. The private component has not started; the separate resource question remains pending. Runtime/tests in the local task remain frozen while only this checkpoint metadata is updated.

The maintainer subsequently authorized the single temporary component on
2026-12-12. The historical launch checkpoint above is superseded by the explicit
decision in the resource proposal. The owned identity verifier selects it only
with `--capture-delivery`, after the unchanged default catalog/browser regression.
Normal verification is still performed by Keycloak; configuration is restored
and the component removed on success or failure. Source-bound actual observations
belong in the task report and must distinguish a passing carrier from compliance
with every issuer-semantic acceptance criterion.

The current diagnostic ordering runs the explicit capture case after initial
catalog/canonical transport checks, then requires issuer restore and complete
component removal before the unchanged six-service browser baseline. Default mode
is unchanged. Both cases must pass for a successful carrier; the ordering change
does not bypass a baseline failure or supply identity/tenant authority.

P2-39 normal verification means actual issuer action completion, stable issuer
subject and no implicit tenant membership. A normal callback is checked if it
occurs; requiring a new user's password/BFF admission/repeat login belongs to
P2-42 and is not an extra capture gate. The owned fixture may fill only fields
actually presented by its genuine issuer. It may never invent credentials or set
verification administratively. Existing complete legacy OIDC/financial regression
remains mandatory, and real MR-04/MR-05 results retain their required decision.

Current source `36c8077` passes the complete owned R8 carrier and2079-unit suite;
[evidence](../implementation/phase-02/reports/P2-39_EVIDENCE.json) proves actual
protected transport, idle disposal, fault/abuse/config guards, normal issuer
behavior, unchanged browser baseline, clean logs and nonce-owned removal. Shared
runtime stays unchanged. The maintainer subsequently accepted narrow ADR-029
and P2-39 on 2026-12-12; the documented L1 email-contact exception preserves
other actions/methods and financial authority. Independent phase acceptance,
external delivery and deployment remain separate.

### P2-42 owned lifecycle restart

Only the disposable full email lifecycle carrier can exercise issuer
outage. The private supervisor retains the last two bearer controls in
memory after inbox cleanup. It rejects expired controls and clears both
on failure, completion or controller shutdown. The parent verifies the
exact container, project, nonce, realm and internal network before stop
and recovery. Browser inputs cannot name a service or request a restart.
No external mail is sent. See the [source-bound results](../implementation/phase-02/reports/P2-42_REPORT.md).

The owned login hook can seed one dormant session via the issuer's
session provider for the selected synthetic subject only. It attaches
no client and issues no token. The subject selector is removed before
confirmation and during fallback restoration. The normal BFF continues
to reject offline grants. These test hooks must stay off shared realms.
