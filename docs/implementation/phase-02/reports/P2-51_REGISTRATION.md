# P2-51 registration readiness and handoff

2026-12-17. Baseline 455b0c7b on codex/p251-readiness. This is the case index
for the [P2-51 report](P2-51_REPORT.md). That report owns current integrated
run results. Links below identify earlier source-bound evidence and tests
to repeat. Earlier passes do not certify a later checkout. No permission to
enable a method follows from this ledger.

[ADR-026](../../../decisions/ADR-026-phase-02-registration-and-tenant-management.md)
separates offline contracts (L0), real internal services with synthetic
identities (L1), approved external services (L2) and controlled release (L3).
For each L1 command use the owned disposable stack only, one mode at a time,
with `python scripts/verify-tenant-identity.py`. Preserve nonce-bound cleanup
and check service logs only through the harness. An omitted flag below means
the default financial and identity run.

## Methods

| Method and cases | Internal evidence to verify | Boundary |
|---|---|---|
| R2-AUTH-01, TR-19 | [Identity contracts](P2-38_REPORT.md), [issuer and capture](P2-39_REPORT.md), default login and backend migration checks. Check pinned issuer, factory inventory, original username login, stable subject and application UUID. | Contacts, selected brand and issuer identity do not themselves enroll a member. Test modules stay private. |
| R2-EMAIL-01, TR-03, MR-01/03/07 | [Email](P2-42_REPORT.md) and [explicit join](P2-41_REPORT.md). Use --customer-enrollment for signup, verification and enrollment. Use --email-lifecycle for reset, contact replacement, notices and old session denial. Use --email-action-expiry for expired actions. Verify branded continuation separately with public-brand.mjs and customer-enrollment.mjs. | Genuine internal verifier with captured links. The narrow enrollment command alone cannot establish recovery. No real mailbox receipt. |
| R2-PHONE-01, MR-02/04/05/11 | [Phone](P2-43_REPORT.md), --phone-lifecycle and test_identity_phone_capture.py. Verify private code capture, challenge consumption, cooldown, retries, replacement, independent recovery and prior session denial. JVM tests cover controlled clock and concurrent budgets. | Closed synthetic tenant. The correct outcome there is no membership. No open phone enrollment, real SMS, number ownership or carrier proof. |
| TR-12, MR-13 | [Broker](P2-44_REPORT.md), --broker-lifecycle. Check separate subjects with equal email, fresh proof for linking, conflict denial, alternative login before unlinking and session revocation. | Never deduplicate by contact or grant a workspace through a link. |
| R2-GOOGLE-01 | [Google](P2-45_REPORT.md), --social-google and test_owned_google.py. Check nonce, issuer, audience, cancellation, missing claims, S256 and explicit join. | Internal signed OIDC fixture only. |
| R2-APPLE-01 | [Apple](P2-46_REPORT.md), --social-apple and test_owned_apple.py. Verify form POST, state, one-use code, first and repeat claims, relay changes and synthetic client-key rotation. | Owned adapter required. No hosted Apple domain or key acceptance. |
| R2-FACEBOOK-01 | [Facebook](P2-47_REPORT.md), --social-facebook and test_owned_facebook.py. Verify app-scoped OAuth subjects, missing email, permission limits, wrong application, cancellation and revocation. | Internal OAuth fixture only. No real application approval. |

## Cross-cutting case index

| Cases | Verification target and evidence source |
|---|---|
| TR-01/02/18/22, R2-PRESET-01 | [Public branding](P2-49_REPORT.md), [presets](P2-50_REPORT.md), public-brand.mjs and --platform-registry. Verify the two public projections, hostile origins and inputs, keyboard and mobile paths, global preference across organization changes and API capability ceilings. Browser semantics alone cannot certify a human screen-reader review. |
| TR-08/09/10/11, MR-08/09/10, R2-MGMT-01 | [Enrollment](P2-41_REPORT.md), [participant invitations](P2-32_REPORT.md), [first administrator](P2-48_REPORT.md). Match test_customer_enrollment.py, test_organization_invitations.py and test_platform_management.py to the corresponding browser flows. Verify policy revisions, explicit POST, recipient binding, concurrency, single-use receipts, inactive memberships and absence of fallback authority. |
| TR-13/14, MR-04/05/07/11 | [Email](P2-42_REPORT.md) and [phone](P2-43_REPORT.md) own separate challenge and recovery semantics. Verify supersession, aggregate budgets, reauthentication, retained UUID, previous-contact notice and old credentials denied. Never infer recovered access from a capture receipt. |
| TR-15/16/23, MR-12 | [Privacy](P2-22_REPORT.md), test_staff_analysis.py, test_privacy_lifecycle_workers.py and platform registry plus default browser runs. Check tenant and account isolation, current consent, source scope and narrower delegated access, withdrawal, queued work and restore suppression. See the main report for actual staff and restoration coverage. Membership alone supplies no individual source consent, KYC or bank credential. |
| TR-17/20, MR-06/14/16 | test_identity_capture.py checks delayed, duplicate and failed attempts, expiry, private access, teardown and network denial. Pair with real owned issuer and private sink cleanup in each applicable L1 flow. Keep OTPs, contacts, links, raw responses, credentials and financial payloads out of artifacts. Internal issuer and database traffic is necessary. |
| R2-GUARD-01, MR-15/17/18 | Offline checks below. A missing or failed selected sender remains unavailable. Production configuration is currently unsupported in its entirety. No real adapter was constructed. |

## Current L0 evidence

Windows with the project virtual environment, API and financial-domain source
roots on PYTHONPATH. The baseline below without the final test file passed
110 cases. Adding [test_registration_readiness.py](../../../../tests/backend/unit/test_registration_readiness.py)
gave 125 passed, exit 0. Ruff check passed for that file.

```text
python -m pytest -p no:cacheprovider --tb=short -q tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_enrollment_contracts.py tests/backend/unit/test_settings.py tests/backend/unit/test_social_isolation.py tests/backend/unit/test_phone_capture_contract.py tests/backend/unit/test_registration_readiness.py
```

The new suite starts with valid development and review configurations.
Changing only the environment to production fails validation. An otherwise
authorized capture configuration fails for review and production. Review
rejects the development issuer, phone, broker, revocation switches and empty
identity keys. The same offline failure matrix checks both delivery modes
with protocol doubles and rejects mode substitution or a missing adapter.
The existing enrollment suite also raises an actual adapter exception and
asserts zero capture calls. This does not exercise a real sender or prove
delivery, credential rotation, DNS or a live release.

## R2-LEVEL-01 and remaining obligations

All of the following are outstanding. No L2 or L3 result is claimed.

- Early Phase 3 MAIL-01 and SMS-L2-01. Verify TR-04 and TR-21 with separately
  approved owned recipients, sender and relay authorization, cost ceilings,
  abuse limits, bounce handling, recovery and rotation. Repeat TR-03/14/17/20
  and MR-17/18 against actual adapters. Keep the same UUID, explicit join,
  verification and failure behavior across the transition.
- Early Phase 3 SOCIAL-GOOGLE-L2 (TR-05), SOCIAL-APPLE-L2 (TR-06) and
  SOCIAL-FACEBOOK-L2 (TR-07). Independently test hosted redirects, claims,
  cancellation, revocation, consent and recovery with owned applications.
  Recheck TR-12/14/17/20 per method. Do not reuse internal fixture trust.
- Phase 7 MAIL-02 and TR-24. Reconcile the approved production domain,
  verify production-only configuration and incident response, rehearse
  disabling a method without deleting users and require separate release
  approval. Maintain manual platform enrollment until specifically replaced.
