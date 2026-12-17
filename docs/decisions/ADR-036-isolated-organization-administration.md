# ADR-036 — Isolated participant invitations and internal settings

Accepted by the maintainer on 2026-12-17 for P2-32 and P2-33 on the
disposable synthetic stack only. P2-34 links to these controls. No change
to shared review, public enrollment, production policy or external mail.

An active organization administrator may invite an ordinary participant.
Use the exact subject from the isolated issuer. Do not resolve the identity
for the sender. Capture delivery only in the authenticated recipient's
private inbox. Permit one pending invitation per recipient and organization
for 24 hours. Only the author can replace it after 60 seconds. Limit issues
and replacements together to 20 per organization per rolling 24 hours.
Any current administrator of that organization can cancel. On acceptance
recheck the issuer, subject, organization, current invitation and authority
under lock. Never reactivate an existing membership. Neither acceptance nor
administration grants a financial source, customer agreement or delegation.

An administrator can change the internal display name and choose a bundled
logo or the default. Bind updates to the observed revision and authority.
Keep public branding, enrollment, features and identity settings separate.

Keep only the operational invitation record and minimal administrative
history until the isolated environment is destroyed. Treat scoped subject
hashes as personal metadata. Never log capabilities, raw subjects or form
values. Record action, actor, time, revision and changed field names where
applicable. Do not retain prior free text in the settings journal. Deny
direct application table access. Recheck authority before showing history.
Quarantine pending invitations on recovery before enabling access.
This decision establishes no real-user retention or delivery policy.
