# ADR-029 — Owned Sandbox email verification semantics

Status: **Accepted by the maintainer.** Date: 2026-12-12.
Scope: P2-39 actual L1 email-verification compatibility only. The maintainer
explicitly accepted this decision and P2-39: «да. принимаю. продолжай».
This decision narrowly amends the email-contact MR-04/MR-05 requirements below.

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
secret-log guard during cleanup. Cleanup itself passes. The owned logging fix was
verified in R8 at `36c8077dc5ffa6d3ef2807dfce4ad62fe716bb76`: all carrier stages,
2079 Python tests, secret checks and cleanup pass. R7 remains a failed historical
run; acceptance does not relabel it. See the source-bound P2-39 report/evidence.

Before this accepted amendment, MR-04 required changed-browser/reused challenges
to be denied; MR-05 required old-challenge invalidation. A transport bridge cannot revoke a signed issuer
token by deleting its capture. Do not fabricate stronger verification or silently
weaken those requirements. The narrow compatibility decision is recorded below.

## Accepted narrow decision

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

MR-04/MR-05 are amended for this specific L1 email-contact case in the mock
plan/matrix/task documents. Stronger challenge semantics remain for other
methods/actions. Original source-bound failures and follow-ups are preserved.
Current mandatory P2-39 transport, access, lifecycle and regression checks pass.
The maintainer separately accepted P2-39 in the same reply; neither that step
acceptance nor this decision accepts Phase 2 or authorizes deployment.

## Alternative and rollback

If strict old-email-token revocation and same-browser rejection are required,
retain the current requirements and design an explicitly reviewed genuine
identity-side solution. Do not add a financial-app password/OTP engine or hide
old messages to simulate revocation. Other independent tasks keep advisory
sequencing under the maintainer continuation policy.

The narrow MR-04/MR-05 requirements decision is resolved. Recording acceptance
changes no runtime, shared realm, resource allocation, public SMTP or external
service. Stronger production email assurance remains a separately reviewed future
decision if required; no immediate old-email-token revocation is promised here.
