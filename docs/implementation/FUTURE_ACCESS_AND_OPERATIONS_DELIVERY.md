# Delivery register — family access, mail, operations and advanced preferences

Date: 2026-12-08. Authority: [ADR-025](../decisions/ADR-025-phase-02-review-decisions.md).
Status: maintainer-requested placement of future work; no implementation pack,
task acceptance, resource provisioning, mail sending or phase execution approval.

## Earliest coherent delivery sequence

| Reference | Phase and stage | Prerequisite interfaces | Required outcome |
|---|---|---|---|
| MAIL-01 | Phase03 early access/operations stage, after P3-02 and before HH-01 invitation delivery | Accepted P2-32 capture/lifecycle, verified identity and protected sender configuration | Operator-configured real delivery using rootnode.cv; secret storage, template/link safety, delivery/retry/dedup/rate controls and authorized smoke |
| HH-01 | Phase03 early access/operations stage, after P3-02 and MAIL-01 | Accepted P2-02/16/22/32 and recipient/identity/source/consent contracts | Household owner invites family member with whole-Household read or edit; grant/revoke, shared review/planning, deduplication and full privacy/security tests |
| OPS-UI-01 | Phase03 early access/operations stage after P3-02; technically independent of HH-01 | Accepted P2-35 manual grant model and P2-36/37 console | Protected platform-owner-authorized operations grant-management UI; fresh assurance, environment/capability limits, revocation, audit and bootstrap recovery |
| AI-REVIEW-01 | Phase05 scoped financial review/category assistance stage, before enabling automatic application | Accepted economic relationship/category/revision contracts, ADR-011, approved AI rights/consent | AI proposes checks/classifications with evidence; deterministic money/access/revision validation, protected user decisions and auditable correction/undo; any auto-apply policy separately reviewed |
| MAIL-02 | Phase07 controlled-beta release preparation, before real-user invitation delivery on production domain | MAIL-01, selected production domain and approved sender/identity configuration | Migrate configurable sender/allowed link domains, verify deliverability and security/DNS policy; preserve outstanding invitation meaning or replace safely; no test-domain fallback in production |
| HH-02 | Phase08 platform expansion, advanced household access stage | Verified HH-01 whole-Household grants | Optional per-account/per-dashboard restrictions, explicit semantics for totals/evidence and backward-compatible migration; no accidental widening of existing grants |
| PREF-ORG-01 | Phase08 platform expansion, advanced user preferences stage | P2-26 global principal preference and privacy lifecycle | Optional per-organization override, clear global fallback and override reset; preserve user defaults and independent tenant/source authorization |
| LIQ-ADAPT-01 | Revisit after Phase02 source-specific available/pending evidence; schedule only on separate authorization | P2-12 strict available-cash baseline and actual upstream timing/hold proofs | Conditional per-source current-to-available adaptation with exact adjustments; never a global current-balance fallback or inferred spendability |

P3-02 is an existing provisional contract/reconciliation task. MAIL-01, HH-01 and
OPS-UI-01 are named delivery stages to map into the later Phase03 pack; they are
not dispatched P3 task IDs, and do not renumber P3-01–17. Phase03 pack preparation
must include their workload, concrete tests and closure coverage. No need to wait
for all business-expense algorithms before these independent interfaces are ready.

## Registration actual-provider follow-ups after ADR-026

Phase02 P2-38–51 delivers the internal mock-first scope. Full real registration
requires these separate early Phase03 stages after P3-02/current-source review.
No new Phase03 pack/task IDs or provider activation is created here.

| Stage | Prerequisites | Actual evidence |
|---|---|---|
| MAIL-01 expanded consumer coverage | P2-39/42 and existing P2-32 invitations | Approved rootnode.cv email delivery, verified sender/owned recipient, recovery/bounce/quotas/cost/security; TR-03/14/17/20/21 and MR-17/18 L2 portions |
| SMS-L2-01 | P2-39/43 verifier and independent recovery | Actual approved SMS sender/owned numbers, transport/abuse/cost/recovery/rotation; TR-04 and related L2 cases |
| SOCIAL-GOOGLE-L2 | P2-44/45 and approved real test app | TR-05 actual hosted Google broker/enrollment plus linking/revocation |
| SOCIAL-APPLE-L2 | P2-44/46 and verified compatible broker/domain/key | TR-06 actual hosted callback/relay/repeated claims/key lifecycle |
| SOCIAL-FACEBOOK-L2 | P2-44/47 and approved real app/protocol | TR-07 actual hosted permission/cancel/revoke/enrollment |

Internal completion does not mark these cases passed or the five-method parent
proposal complete. Provider unavailable/configuration missing stays explicit;
normal phase/credential/paid/service authority remains. TR-24 L3 remains Phase07.
OPS-UI-01 still manages operations enrollment in Phase03; P2-48 only bootstraps
tenant administrators under separate platform tenant-management authority.

## Household and operations acceptance minimums

HH-01 must test owner/read/edit/foreign/revoked roles, single-use invitations,
read-only write denial, source-owner consent, same-tenant boundaries, joint-source
deduplication and exact Money, concurrent edits, grant downgrade, queued work,
cached totals/evidence, export/erasure/restore and authenticated UI. Whole-Household
means all authorized data in that Household, not every private account owned by
the inviter. Contributor consent cannot be supplied by another member.

OPS-UI-01 must not let ordinary operations readers, tenant admins or portal admins
grant themselves authority. Define who receives enrollment-management capability,
current step-up/assurance, last-authorized-manager recovery, grant race handling,
immutable attribution and negative tests before coding. No financial access,
impersonation or arbitrary command/SQL control follows from this UI.

## Mail setup and domain transition

MAIL-01 selects and verifies the actual SMTP/service interface, rootnode.cv sender
ownership, allowed callback/link hosts, credential custody, safe templates, replay/
resend handling, delivery-status retention and cost/abuse caps before sending.
The current instruction schedules this work; it does not authorize sending mail,
buying a service, changing DNS or exposing infrastructure now. Keep domain/provider
configuration separate from application code and credentials out of public records.

MAIL-02 selects the production domain when known; no invented production hostname.
Validate SPF/DKIM/DMARC and domain/link ownership against the then-current service
contract, configure/test the release, and retain a truthful recovery procedure.
No current production compliance or deliverability claim is made.

## Scope control

Phase02 keeps capture-only invitations, membership deactivation/reactivation,
manual operations enrollment, existing-authority Household reads and global mode
preference. AI is not a Phase02 dependency. Future UI customization never grants
financial access. Detailed later-phase specifications and independent phase gates
remain required; no speculative empty phase packs are created by this register.
