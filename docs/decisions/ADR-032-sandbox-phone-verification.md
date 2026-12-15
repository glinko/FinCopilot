# ADR-032 — Phone verification on the disposable issuer

Status: accepted by the maintainer for the P2-43 isolated test stand only.
Scope: one disposable synthetic Keycloak 26.8.2 realm and private capture.
No portal installation, external SMS, customer numbers, third-party extension,
new financial or administrative permission, production policy or load testing.

## Reason for a decision

[ADR-026](ADR-026-phase-02-registration-and-tenant-management.md) requires a
compatible identity-side verifier. [P2-38](../architecture/IDENTITY_PROVIDER_COMPATIBILITY.md)
found none installed. [ADR-029](ADR-029-sandbox-email-verification-semantics.md)
applies only to initial email verification. The issuer extension used by
[ADR-031](ADR-031-sandbox-credential-revocation.md) offers a build and test
pattern, not approval for a new authentication method.

## Accepted option A

Maintain a first-party extension pinned to the owned issuer version.
Run only in a nonce-bound disposable realm with a private test delivery
channel. Fail readiness on missing module, mismatched version, unstable
authority, missing policy or unavailable protected storage. Only explicitly
allowlisted synthetic E.164 numbers can receive challenges. The financial
application never handles passwords or decides whether an OTP is correct.

- Signup verifies possession and sets an issuer password. Login requires the
  password and a fresh bound phone challenge. Issue an opaque immutable subject,
  never an invented email or number-based subject. No automatic account merging
  or tenant join. Derive the tenant and current enrollment policy from the
  server-bound intent. A signed, audience-checked verified-phone result must
  bind to that intent and subject without copying the number into app records.
- Require independent recovery enrollment before access to financial or
  administrative actions. Use a high-entropy, single-use recovery key displayed
  once and confirmed, stored only as a protected verifier. Require fresh
  password and the independent key for sensitive step-up or contact change.
  Verify the replacement number before committing a change. Password recovery
  requires the pre-enrolled key and a new phone proof. Rotate the key with
  explicit confirmation. Without the required proofs deny automated recovery.
  A recycled or shared SIM alone cannot grant access. Never remove the last
  working method. Notify previous contact through private capture only.
- On credential change atomically invalidate prior challenges and sessions,
  including dormant sessions, using the owned revocation boundary. Fail closed
  on missing issuer authority. Do not restore consumed credentials from backup.

## Accepted v1 challenge limits

Six cryptographically random digits, valid for at most 300 seconds, at most
five failed attempts per challenge, and at least 60 seconds between sends
to a number. Enforce the following rolling 15-minute limits independently
across purposes, retries and resends. Count the first issue as a send.
Missing account at signup does not remove the other limits.

| Scope | Sends | Failed attempts |
|---|---:|---:|
| Contact or known account, each | 3 | 5 |
| Source IP or browser binding, each | 10 | 15 |
| Tenant | 30 | 60 |
| Entire owned realm | 60 | 120 |

Reserve all applicable budgets before delivery, including uncertain outcomes.
Atomically revoke the old challenge on reissue. Bind checks to realm, run,
tenant, subject or signup transaction, contact, browser, purpose and generation.
Require explicit submission and atomic one-use consumption. Do not disclose
whether an account exists. Keep attempt counters after consumption and resend.
Use separate run keys for keyed OTP verification, contact indexing and
authenticated contact encryption. No durable plaintext code. Limit the private
capture lifetime to the shorter of challenge and inbox deadlines. Purge expired
verifiers, retain rolling counters only for their window and destroy all
per-run keys, synthetic identity rows and inboxes on disposal. No cross-run
restore. Report aggregate outcomes only, with no contact, OTP or secret.

## Alternatives and rollback

A maintained third-party issuer extension would require compatibility,
licensing and data-flow review. Real SMS belongs to SMS-L2-01. If this
proposal is declined, leave the method unavailable and retain L0 tests.
Rollback disables the entire phone flow and disposes of the owned realm.
Never fall back to an unverified contact, demo principal or weaker login.
