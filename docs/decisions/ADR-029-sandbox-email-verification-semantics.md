# ADR-029 — Owned Sandbox email verification semantics

Status: **Proposed; maintainer decision pending.** Date: 2026-12-12.
Scope: P2-39 actual L1 email-verification compatibility only. This document does
not change an accepted requirement until explicitly approved.

## Concrete observed difference

The owned source-bound R7 at
`31bada555d6fe01cc5506811938031dbda20e096` observes the genuine pinned
Keycloak26.8.2 verifier: after an actual cooldown and a different newly issued
email message, the OLD verification action still verifies the same issuer user.
Another browser verifies only after the normal explicit confirmation. Capture
alone remains unverified/unadmitted; no tenant membership is created. These are
actual partial L1 observations, not a complete-carrier or task acceptance claim;
remaining checks are recorded in the P2-39 report when finished.

R7 later completes all functional verification/transport probes but fails the
secret-log guard during cleanup. Cleanup itself passes. The owned logging fix is
being verified separately; this proposal does not waive that failed MR-16 gate.

MR-04 currently says changed-browser/reused challenges are denied; MR-05 requires
old-challenge invalidation. A transport bridge cannot revoke a signed issuer
token by deleting its capture. Do not fabricate stronger verification or silently
weaken those requirements. A genuine compatibility decision is needed.

## Proposed narrow decision

For owned synthetic L1 EMAIL CONTACT VERIFICATION, use the issuer's ordinary
purpose-specific, expiring signed actions:

- Resending obeys actual configured issuer cooldown and all existing aggregate
  fixture/transport budgets; it does not promise revocation of earlier signed
  email actions before their own expiry.
- Normal explicit confirmation may complete email verification in another browser.
  Reopening after verification may yield idempotent informational completion,
  without a new identity, membership or additional local authority.
- Wrong signature/purpose/issuer/expired actions still cannot establish
  verification. Capture reads still require exact current authority and
  run/actor/tenant/recipient/action binding. The capture result never verifies a
  user by itself.
- The effect is the same issuer subject's global contact-verification state.
  Existing OIDC, canonical identity, explicit tenant join/policy/browser binding,
  source consent, financial access and manual administrator authority are unchanged.

This is NOT passwordless financial-action assurance, automatic login/enrollment,
bank consent, KYC or real contact-delivery proof. Password reset, recovery, contact
change, phone/numeric OTP, unlink, administrator/sensitive step-up and deletion
retain their own accepted one-use/revocation/fresh-proof requirements. P2-42 must
still implement/prove its complete genuine email/password flow; P2-43 must select
a compatible phone verifier. No new production numeric limits or release approval.
The300/10-second fixture action TTLs and observed provider cooldown are test
parameters, not an adopted production policy.

An originally requested normal OIDC callback may still complete under the existing
state/PKCE/cookie/session checks. The decision adds no login shortcut: contact
verification or a capture receipt alone cannot manufacture an application session
or tenant/financial authorization. P2-39 observes such a callback if offered; it
does not claim the full new-user password flow owned by P2-42.

If approved, clarify MR-04/MR-05 for this specific L1 email-contact case in the
mock plan/matrix/task documents. Keep stronger challenge semantics for the other
methods/actions. Preserve original source-bound failures and follow-ups. All
remaining mandatory P2-39 transport, access, lifecycle and regression checks must
still pass; this decision is not task/phase acceptance or permission to deploy.

## Alternative and rollback

If strict old-email-token revocation and same-browser rejection are required,
retain the current requirements and design an explicitly reviewed genuine
identity-side solution. Do not add a financial-app password/OTP engine or hide
old messages to simulate revocation. Other independent tasks keep advisory
sequencing under the maintainer continuation policy.

Until approval, MR-04/MR-05 remain unresolved. The proposal itself changes no
runtime, shared realm, resource allocation, public SMTP or external service.
