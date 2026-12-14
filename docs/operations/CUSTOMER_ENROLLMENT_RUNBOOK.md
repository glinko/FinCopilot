# Customer enrollment — synthetic preview

Implementation candidate P2-40/41, not a deployed or accepted release. No actual
email delivery or production enrollment is enabled by these instructions.

## Default and activation boundary

Without `FINCOPILOT_CUSTOMER_ENROLLMENT_CONTROL_FILE`, enrollment is unavailable;
public immutable terms/privacy documents remain readable. A brand publication or
ordinary tenant administrator cannot activate delivery or create this operator
file. Current review configuration is not changed by adding the optional setting.

For an explicitly owned synthetic fixture only, use an absolute private regular
file, mode0600, owned by the API process, no symlinks/hardlinks. Its directory and
mount follow the existing private operator-file convention. Required fields:

```json
{
  "app_env": "development",
  "data_mode": "synthetic",
  "instance_id": "<this fixture's 32 lowercase hexadecimal characters>",
  "run_id": "<this owned fixture's UUID>",
  "master_key": "<independently generated 64 lowercase hexadecimal characters>"
}
```

Never use a BFF/issuer/provider/vault/cleanup secret for the master key. Startup
checks exact environment/instance, file ownership/type/size and key independence
before allocating clients. Missing/corrupt or explicitly selected unavailable
configuration fails closed. Runtime has no public key/configuration writer and
no external sender fallback. Captured invitation delivery needs its separately
constructed owned private DeliveryPort; the default service has no sender.

## Normal flow and recovery

1. A separately authorized platform publisher publishes a versioned public brand
   and customer policy. Public entry exposes only the allowlist; drafts and tenant
   membership/configuration stay protected.
2. The user completes normal identity-provider authentication/verification and
   returns through the browser-bound one-use BFF transaction. The callback grants
   no membership or financial access.
3. The user explicitly confirms current version/digest terms/privacy and joining.
   Fresh signed verified contact, current publication, lifecycle, generation and
   CSRF are checked server-side. Invitation capabilities are contact/tenant/purpose
   bound; GET/prefetch never consumes them. The fragment is cleared and retained
   only in component memory for an explicit POST. If authentication is needed,
   reopen the original invitation after signing in; never copy it into a return URL.
4. Open/invite membership grants only tenant_user plus the actor's own empty
   workspace atomically. Approval requests grant neither until current approval
   and another explicit finish action. Human financial review agreement, bank
   access, source rights, processing consent and marketing remain separate.
5. The user deliberately selects verified membership before entering Today. An
   existing deactivated membership cannot be resurrected by public joining.

Unknown write outcomes require checking the existing request/receipt and current
state; never issue a new invitation or replay an uncertain external delivery.
Expired/rejected eligible nonmember attempts can be replaced only with a new
explicit request/current CAS; revoked approval is not an automatic retry. Current
tenant administrators use confirmed customer-only decisions in organization
settings. The queue has real bounded25-row offset pages; a missing page is not an
empty queue, and stale tenant/session responses are hidden.

## Invitation custody and disposal

Tokens are random256-bit capabilities with a10-minute L1 lifetime. Ordinary APIs
return minimized state only, never contacts, links or decrypted tokens. Contact
matching uses a purpose-separated HMAC; the private outbox is independently
encrypted. Consume, revoke/reissue and recorded delivery outcomes clear content.
Unknown/sending delivery is not blindly retried. Logical expiry denies access;
it does not establish physical deletion. The private current-admin
`dispose_expired` operation erases at most32 expired encrypted contents per call.
The owned fixture must call disposal/verify its exact cleanup before teardown.
There is no new production physical-erasure schedule or retention promise.

Retain key/custody and durable receipt state together through an uncertain
operation; losing or replacing the key can invalidate matching/decryption.
Reconcile pending invitations and revoke them before planned key replacement.
No blind reset, legacy-contact identity merge or financial transfer is a recovery
procedure. Applied0056/0057 history should use a reviewed forward-fix, with source,
schema/key custody and owned restoration evidence recorded for the actual revision.

## Evidence limits

The explicit `python3 scripts/verify-tenant-identity.py --customer-enrollment`
mode uses the same approved isolated synthetic issuer/capture fixture. Genuine
email verification, password setup and fresh signed identity precede the complete
customer-admission browser carrier. It then runs the existing baseline regression;
recovery/revocation are explicitly not executed or accepted by this mode.
`--email-lifecycle` keeps its separate full recovery requirements. Do not combine
either mode with the provider fixture, capture-only mode or cleanup invocation.

The admission carrier may retain only its closed16-field nonsecret milestone in
a new owned mode0700 diagnostic directory and exclusive mode0600 file. No
identity/contact/password/token/invitation is recorded there. A subsequent
recovery failure retains the whole run's failure; the parent reports a completed
admission milestone only after private capture/log checks and exact resource
cleanup. Missing, malformed or unsafe evidence cannot become a passing result.
This separates technically independent task evidence without accepting a phase
or weakening recovery, SQL, consent or deployment requirements.

Current reports: [P2-40](../implementation/phase-02/reports/P2-40_REPORT.md),
[P2-41](../implementation/phase-02/reports/P2-41_REPORT.md),
[P2-42](../implementation/phase-02/reports/P2-42_REPORT.md). Kernel/unit or captured
delivery checks do not prove hosted banking, real contact ownership, external
delivery, full credential recovery or production readiness. P2-42 must prove
all-old-session revocation before claiming complete credential/contact recovery.

## Explicit human review decision and protected recovery

Organization membership confirms only preview terms/privacy. Registration also discloses identified tenant administrators and authorized specialists; their account/transaction review needs the customer's separate current agreement and source/processing rights. In Privacy & permissions → Data and access, the customer selects owned workspaces, dates and individual fields (nothing selected initially), then explicitly accepts or refuses the current version/digest. Acceptance requires its unchecked affirmation. Refusal replaces the old agreement and stops review under it; withdrawal remains separate from erasure, provider disconnection and previously released information. Stale/unknown results require a fresh server read, without automatic acceptance replay. No source rights, roles or marketing/bank consent are created by this UI.

Additive0058 adds private customer_enrollment_restore_quarantine to the existing offline protected replay_authority. It always runs, including an equal privacy-head restore: revoke pending invitations/pending or approved admission requests, clear encrypted invitation outbox contents and advance their revisions. Completed receipts, memberships, owned workspace and foreign financial facts are preserved. Restored pending requests cannot be automatically revived: reconcile/reapprove deliberately through protected supported operations before admitting a new attempt. Keep the service offline until replay/restore verification completes. The app and public roles cannot call this operator-only hook. Do not replace restore evidence with a successful fresh enrollment or relabel a SQL row-snapshot test as a full pg_dump test.
