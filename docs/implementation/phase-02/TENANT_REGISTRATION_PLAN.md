# PLAN-TENANT-REG-001 — Tenant-branded registration and enrollment

Date: 2026-12-08. Status: English reconciled Phase02 planning input under
[ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md).
Supersedes proposed Phase01 placement in the local source draft; Phase01 is not
expanded. [Source fingerprints](SOURCE_PLANNING_INPUTS.json) identify that draft.
No registration method, provider or release is claimed implemented by this plan.

## Tenant meaning and existing foundation

A tenant is an organization and isolation boundary, distinct from a customer's
Personal/Household/Business workspaces. First-party FinCopilot is an explicit
tenant. Customer signup does not automatically create a tenant or expose other
customers' finances. Brand, product configuration, dashboard presentation and
financial permissions/consent are independent.

Reuse the verified issuer/BFF/session, immutable local issuer+subject identity,
tenant selection/generation, RLS, source grants and consent. Generic development
login/register is not branded enrollment or proof of phone/social support.
Inspect current code/configuration and actual identity runtime at P2-38; the old
isolated harness version and static realm JSON do not prove shared runtime or
grant authority to change it. Existing password-reset/delivery limitations remain
until actual implementation evidence. No realm-per-tenant architecture is chosen.

## Delivery stages and task mapping

| Original stage | Phase02 task | Outcome / completion scope |
|---|---|---|
| A | P2-38 | Actual contracts, reuse/gaps, trust/role/consent/delivery matrix and unresolved material decisions |
| B | P2-40, with P2-49 | Published public branding, bound authentication intent and safe entry UI |
| C | P2-41 | Closed/invite/approval/open-customer explicit enrollment, atomic membership and owned-context provisioning |
| D | P2-39, P2-42, P2-43 | Genuine email/phone verification and recovery through captured delivery and real owned internal services |
| E | P2-44–47 | Trusted common broker/linking plus three distinct provider-specific L0/L1 internal slices |
| F | P2-41, P2-50 | Truthful first-run destination and allowed templates without changing global user presentation preference |
| G | P2-51, P2-23/24, P2-52 | Level-scoped integration, security/privacy/upgrade/runbooks and independent phase review |

Begin L0/L1 without external SMTP/SMS accounts. Later Phase03 MAIL-01 adds real
rootnode.cv email, SMS-L2-01 adds actual SMS, and SOCIAL-GOOGLE-L2,
SOCIAL-APPLE-L2, SOCIAL-FACEBOOK-L2 prove actual provider applications independently.
Phase07 MAIL-02 selects/transitions to the approved production domain and validates
release. All five real methods plus recovery/linking/enrollment are required for
the whole parent feature, not for the explicitly bounded internal Phase02 slices.

## Public brand and authentication intent

Expose only published versioned display name, safe platform-owned asset references,
validated tokens, support/legal URLs and safe method descriptors. Private drafts,
members, internal configuration/IDs, secrets, billing and contact directories stay
protected. Do not change the authenticated settings route into a public endpoint.

Validate asset type/size/SVG/URL/contrast and reject executable styling, remote
fetch/SSRF and arbitrary template paths. Published assets are immutable/versioned;
preview is scoped, short-lived and synthetic. No implicit tracking pixels.
Public caches contain no personalized state; protected callbacks/pages prevent
secret leakage through logs, referrers, analytics or cache.

Bind tenant, policy revision, browser attempt and expiry server-side. Preserve
trusted issuer, nonce/state/PKCE and exact approved callbacks; clients cannot pick
issuer/broker/credentials/return URL. Recheck current tenant/policy at callback and
join. Suspension/unpublish invalidates stale attempts. Vendor-hosted screens may
retain provider/app identity; do not falsely promise tenant-owned provider UI.

## Enrollment, membership and onboarding

Reconcile exact values for closed, invite-only, approval-required and open-customer
policy before writer/migration; invite-only is the safe unpublished default.
Global identity registration is not tenant admission. Require verified identity,
current published policy, explicit join intent, Origin/CSRF, current generations
and a least-privilege transactional writer. Never expose generic membership CRUD.

Purpose/contact/tenant/minimum-role-bound invitations are random, single-use,
short-lived capabilities with protected verifier storage, not analytics URLs.
Prefetch GET cannot consume a privilege-changing acceptance. Approval requests
have bounded queues, authorized reviewers, explicit states/reasons and immutable
subject binding. Reviewers cannot grant roles they do not hold authority to issue.

Enforce tenant/user uniqueness and atomic invite consume/membership transitions.
Membership, intended owned empty-workspace provisioning and notifications use
separate recoverable idempotent states/outbox. No extra grants after crash/retry.
Capture minimum terms/privacy version acceptance; marketing and financial-data
consent are separate. [USR-03/19](USER_STORY_TASK_MAP.md) additionally require the
versioned tenant analysis agreement under [ADR-027](../../decisions/ADR-027-tenant-staff-analysis-access.md):
explicitly disclose identified human account and transaction review by tenant
administrators and authorized specialists, not only anonymous statistics. P2-38
defines and P2-41 records the customer's own affirmative acceptance with tenant,
document/version/content digest and timestamp, refusal/withdrawal consequences
and effective state. No staff acceptance for a customer, legacy acceptance
backfill or permission inferred from bank OAuth, identity or marketing. Current
agreement and source/provider/purpose rights must intersect every staff read;
administrator role supplies all eligible own-tenant account/transaction scope
without an extra analyst role. See [analysis plan](TENANT_ANALYSIS_ACCESS_PLAN.md).
Recovery never clears tenant suspension or restores grants.
Membership suspension, financial erasure and global identity deletion are distinct;
no bank/history transfer across tenants. Do not add permanent member removal to
the ADR-025 Phase02 deactivation/reactivation scope.

## Email, phone and recovery contracts

Passwords and hashing stay in the approved identity provider. Preserve existing
UUID and compatible development username login. Email signup verifies contact
before admission based on it; user input is not proof. No heuristic Gmail dot/plus,
display-name/domain identity merge. Verify/reset/change actions have purpose,
audience/browser bounds, TTL, atomic consume, enumeration resistance, resend caps
and explicit confirm semantics. Captured notices prove only synthetic behavior;
real sender, bounce/delivery/key rotation and rootnode.cv setup are MAIL-01.
For owned synthetic L1 email-contact verification only, accepted
[ADR-029](../../decisions/ADR-029-sandbox-email-verification-semantics.md) permits
explicit confirmation in another browser and idempotent already-verified
information; resend does not promise immediate revocation of an earlier signed
action before expiry. Other verify/reset/change/phone/sensitive-action contracts
retain their accepted one-use, browser and revocation requirements.

Phone-only signup must not invent an email or treat a mutable E.164 contact as
canonical identity. Select a supported maintained verifier/identity extension in
P2-38; if none is approved, P2-43 L1 remains blocked, not passed by a form fake.
Initial source suggestions (six random digits, at most five-minute TTL, five tries,
at least sixty-second resend cooldown) are proposals to pin in versioned policy,
not an adopted assurance guarantee. Reissue invalidates old challenges without
resetting aggregate contact/account/IP/device/tenant/global failure budgets.
No durable plaintext OTP, shared fixed runtime code or unprotected low-entropy
verifier. Simulate pumping/guess/replay/concurrency without sending SMS.

Account/contact change and recovery need an existing authenticator or independent
preconfigured recovery proof; possession of a reassigned number cannot recover a
stranger's identity. Phone-only financial/sensitive use needs separately verified
recovery/step-up without forcing a fabricated email. SMS alone is not sufficient
administrator/sensitive-action assurance. No KYC or bank-consent claim follows.
Delivery receives minimum recipient/template data, no financial payload. Pin
contact masking/encryption, retention, audit and restore consequences before code.

## Google, Apple, Facebook and linking

The application trusts its approved issuer; provider-specific upstream protocols
terminate inside the verified broker. Do not assume every provider has the same
OIDC wire contract. Verify compatibility, support/licensing and key lifecycle on
the actual pinned runtime before implementation. No arbitrary shared-realm upgrade.

Google fixtures cover external subject, nonce/audience/issuer and unavailable email;
email/domain claims never grant membership. Apple fixtures cover private relay,
missing repeated name/email, callback/cookie assumptions and signing-key lifecycle;
no relay parsed as a real address. Facebook fixtures cover app-scoped subject,
protocol/token verification, minimal permissions, cancellation/revocation/missing
email and test versus published availability. No friends/posts/advertising scopes.

Linking requires fresh current-account proof and new-authenticator proof with
transaction-bound state and unique external-subject association. Matching verified
email is not automatic linking, tenant admission or financial import. No automatic
merge of occupied accounts; retain UUID/membership/history. Unlink cannot remove
the last verified method/recovery option. No social tokens in financial DB/browser
storage. Real provider buttons remain hidden/disabled until actual configuration
and readiness; isolated test broker fixtures are never presented as hosted proof.

## Acceptance catalogue and readiness

TR-01–24 are preserved in English below. [Assignment/evidence levels](TEST_ACCEPTANCE_MATRIX.md)
distinguish required Phase02 internal tests from named later L2/L3 proof. Missing
external credentials cannot turn an L1 result into a real-provider pass. Genuine
internal verifier incompatibility remains an actual blocker to its assigned slice.

| Case | Scenario | Required evidence | Level |
|---|---|---|---|
| TR-01 | Published branding for two tenants | Correct public logo/tokens/legal/method descriptors before login; unknown, closed and suspended tenant handled without private metadata. | L1 |
| TR-02 | Public projection and hostile input | No private settings/members/users; reject unsafe assets, injection, Host/issuer/redirect substitution. | L1 |
| TR-03 | Email registration to authorized destination | Signup, genuine identity-side verification, explicit join, owned empty workspace, branded destination and repeat login. Phase02 captured delivery is labeled L1; real delivery is separate. | L1/L2 |
| TR-04 | Real phone delivery and identity | Actual approved SMS delivery, E.164 handling, phone-only identity and stable local UUID; capture alone never passes this L2 case. | L2 |
| TR-05 | Actual Google sign-in | Owned approved Google hosted application flow through trusted broker, explicit join and authorized destination; internal stub is not this evidence. | L2 |
| TR-06 | Actual Apple sign-in | Hosted flow, private relay, missing repeat claims, redirect/cookie behavior and signing-key lifecycle on a verified supported broker. | L2 |
| TR-07 | Actual Facebook sign-in | Hosted flow with approved app/protocol; cancel, missing email and revocation distinguished from fixture-only coverage. | L2 |
| TR-08 | Enrollment policies | Closed/invite/approval/open policies, explicit consent and approve/reject/revoke; customer membership never grants staff/admin authority. | L1 |
| TR-09 | Invitation negative paths | Wrong actor/tenant/contact/role, expiry/replay/revocation denied; scanner prefetch GET does not accept an invitation. | L1 |
| TR-10 | Concurrent provisioning | Enroll/callback/retry/crash yields one membership and intended workspace, recoverable receipts, no extra financial grants. | L1 |
| TR-11 | Policy and lifecycle race | Changed policy/tenant/actor between begin, callback and join prevents stale authorization. | L1 |
| TR-12 | Link/unlink protection | Same email with different subject never auto-links; current identity plus new authenticator proof, uniqueness/conflict and last-working-method protection. | L1/L2 |
| TR-13 | Challenge abuse | Guess/replay/resend/expiry, aggregate failure budgets and SMS-pumping simulations remain bounded under concurrency. | L1 |
| TR-14 | Recovery and contact change | Reassigned number, lost methods, reauthentication/step-up, session invalidation and protected notices preserve identity and tenant restrictions. | L1/L2 |
| TR-15 | Tenant and financial isolation | Real RLS/API/browser/cache/export/worker negatives across tenants and actors lacking effective agreement/role/source staff-read authority; eligible administrator positives are required by TAA-01; stale tabs cleared. | L1 |
| TR-16 | Separate lifecycle operations | Membership suspension, scoped erasure and global identity deletion cannot touch foreign tenant/bank data; queued work cannot revive access. | L1 |
| TR-17 | Outage and partial failure | Delivery/issuer outage, denied consent, closed enrollment and partial provisioning show truthful retry without fail-open, mock or demo fallback. | L1/L2 |
| TR-18 | Accessible branded UX | Mobile/keyboard/screen reader and two-brand contrast; errors and destination respect global CLASSIC/MODERN user choice. | L1 |
| TR-19 | Migration and compatibility | Clean/nonempty upgrade preserves UUIDs, subjects, memberships and compatible existing username login. | L1 |
| TR-20 | Secrets and contact minimization | No OTP, token, invitation URL or contact PII in unapproved logs/analytics/screenshots; no financial payload to delivery vendors. | L1/L2 |
| TR-21 | Actual delivery operations | Approved sender/relay behavior, quotas/bounce/cost caps, key rotation and per-method recovery runbooks; mock receipts cannot pass actual delivery. | L2 |
| TR-22 | Server-enforced configuration | Tenant method and dashboard/capability restrictions enforced by consumers/API; hiding a button is insufficient. | L1 |
| TR-23 | Identity is not bank authorization | Membership/contact verification gives no bank consent, KYC, financial MFA or admin bypass; exact Money and source rights preserved. | L1 |
| TR-24 | Controlled release | Separate activation/security/operational evidence; disable enrollment/method safely without deleting users; production release is not inferred from L0/L1. | L3 |

Use synthetic fixtures, actual restricted PostgreSQL, real owned identity/BFF/browser,
versioned fixtures and source-bound commands/exit codes. Protect contacts/codes,
clear only nonce-owned resources, verify clean/nonempty upgrades and privacy/restore.
Independent phase acceptance and separate infrastructure/release authority remain.
