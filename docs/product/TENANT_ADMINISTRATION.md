# Tenant administration: approved product scope

Decision ID: TENANT-ADMIN-2026-12-08

Decision date: 2026-12-08 (America/New_York)

Status: **Product scope approved by the maintainer; implementation pending.**

The original 2026-12-08 scope approved management of tenant participants, tenant
roles, invitations and organization settings with a metadata-only boundary.
The **2026-12-09 maintainer amendment** below supersedes that absolute financial
exclusion for the planned staff-analysis path. Existing implementation and closed
acceptance evidence remain unchanged. New technical documentation and dashboard
copy for this scope use English; imported approved story text keeps its original language.

## Current product amendment — 2026-12-09

[ADR-027](../decisions/ADR-027-tenant-staff-analysis-access.md) records the explicit
decision: Tenant Administrator sees **all eligible accounts and all transactions
of customers of its own tenant by administrator role**, without another analyst
self-grant. Each read still requires active membership, selected tenant, effective
customer analysis agreement and source/provider/purpose rights. No impersonation,
cross-tenant access or RLS bypass. Administrator delegates narrower Statistics
Analyst, Account Reviewer and Transaction Analyst profiles, each with distinct
dashboards. Administrator dashboards appear first in the left role accordion.

P2-38/31/15/34/50 implement the contracts, delegation, explicit read ports and
workspaces; P2-41 owns customer acceptance, P2-21/22 lifecycle and P2-24/51
integration. [Current story/criterion mapping](../implementation/phase-02/USER_STORY_TASK_MAP.md)
is authoritative for delivery. Membership and settings endpoints remain minimal;
their metadata does not become a raw financial payload. Platform Operator retains
separate authority and gains no global raw customer browser. The Owner-restricted
runtime remains the actual baseline until the new path is verified.

Authority: [ADR-014](../decisions/ADR-014-tenancy.md),
[access controls](../security/ACCESS_CONTROL.md) and
[tenant architecture](../architecture/MULTI_TENANT_ARCHITECTURE.md).
Delivery planning: [PLAN-TENANT-ADMIN-001](../implementation/TENANT_ADMINISTRATION_PLAN.md).

Accepted overview: [dashboard reference and implementation handoff](../design/mockups/README.md)
(maintainer acceptance, 2026-12-08); [standalone preview](../design/mockups/role-dashboards.html).
Use the Tenant administrator example within this scope; participant/invitation
changes there are local simulations, not financial grants or implemented APIs.

## 1. Original management endpoint scope (retained)

`tenant_admin` administers one explicitly selected organization. Reuse the current
tenant roles `tenant_admin` and `tenant_user`; this decision does not introduce a
custom role designer or rename workspace roles.

Every operation requires a verified identity, active tenant, current active
`tenant_admin` membership and fresh server-side authorization. A person who is
also a financial Owner uses that separate permission in a separate financial
context. Management endpoints do not inherit that Owner authority. The new
ADR-027 analysis destinations use explicit staff-read authorization instead.

| Capability | Approved scope | Data boundary |
|---|---|---|
| View participants | Bounded, paginated directory of the selected tenant's participants | Minimum administration identifiers, display name, tenant role, membership status and revision; no financial-workspace inventory |
| Manage participation | Activate/deactivate tenant participation through supported lifecycle transitions | No global identity deletion, workspace ownership transfer or financial-data erasure |
| Manage tenant roles | Assign or revoke `tenant_user` / `tenant_admin` within the selected tenant | Cannot assign platform/operator, portal-project, workspace or source permissions |
| Manage invitations | Create, list, resend, cancel and inspect bounded invitation status | Only this tenant's invitations; no global user search or membership discovery |
| Manage organization settings | Edit the organization display name and supported safe branding settings | Existing validated settings allowlist; no executable content, remote assets, credentials or identity-provider configuration |
| View administrative history | See minimum events necessary to explain these administrative actions | Dedicated tenant-scoped administrative projection; not a general financial, user-security or operator event feed |

Administrative history is a required accountability mechanism for the approved
management actions. Its exact schema, retention and projection remain part of
technical planning. The existing own-user audit API is not silently broadened.

## 2. Original metadata endpoint exclusions and continuing prohibitions

The original metadata-only management endpoints do not return other participants' accounts,
balances, transactions, merchants, categories, allocations, financial reports,
source connections, grant inventories, personal consents or financial exports.
Hidden objects must not be disclosed through counts, search, errors or audit links.
These endpoint restrictions do not prohibit the separately authorized ADR-027
account/transaction readers; the earlier blanket role-level exclusion is superseded.

An administrator cannot impersonate another user; grant consent on their behalf;
connect, repair or refresh their bank; change financial classifications; transfer
workspace ownership; issue source-sharing grants; or erase their financial data.
Existing limited recipient projections retain their independent ADR-021/022 gates.

No cross-tenant administration, aggregation, matching or linking is introduced.
Tenant creation, suspension/closure of the entire tenant, platform operations,
billing, paid entitlements, custom domains, SSO configuration and arbitrary feature
activation are outside this decision. A display setting cannot release a feature.

## 3. Required lifecycle and security behavior

These are implementation requirements, not statements about current endpoints.

1. **Server authority:** validate current tenant/admin/session generations on every
   read and write. Browser mutations use existing Origin/CSRF protections. IDs,
   email addresses, domain names, presentation modes and cached roles grant nothing.
2. **Bounded delegation:** only tenant-scoped roles may be assigned. Revoked or
   demoted administrators cannot use old requests, invitations or cached views to
   recover privileges. Exact role-change policy is reconciled before coding.
3. **Last administrator:** prevent removal, deactivation or demotion of the last
   active tenant administrator, including concurrent requests. Authorized recovery
   requires a separate audited operator process, not a hidden product bypass.
4. **Participation is not ownership:** prefer membership lifecycle state changes
   over destructive removal where references must remain. Loss of participation
   invalidates access according to existing source/session/worker checks; it never
   reassigns ownership, restores consent or deletes financial records. If an action
   needs an Owner transfer or offboarding decision, fail with a safe conflict and
   hand off to that separate process without exposing financial details.
5. **Invitations:** bind each invitation to one tenant, intended recipient, allowed
   role, issuer and expiry. Acceptance requires verified recipient identity and
   explicit action. Email is a delivery address, not the canonical identity key;
   retain issuer/subject identity mapping. Tokens are unpredictable, protected,
   single-use and absent from logs/audit. No implicit enrollment follows from login.
6. **Invitation races:** cancel/resend/expiry, issuer privilege loss, concurrent
   acceptance and existing membership must have defined atomic outcomes. Resending
   invalidates replaced capabilities. Acceptance rechecks current tenant and issuer
   authority; role assignment is not trusted from a client or stale invitation.
7. **Settings:** reuse existing versioned validation and supported local branding
   assets. Do not accept arbitrary CSS/HTML/JS, URLs, secrets, issuer configuration
   or unknown feature keys. Concurrent edits preserve the last valid state.
8. **Audit and privacy:** record actual actor, tenant, action, target reference,
   outcome and time with minimum necessary metadata. Never log invitation tokens,
   raw email content, financial values or provider payloads. Separate administrative
   directory/audit permissions from the current own-user security audit.
9. **Least privilege:** retain non-bypass runtime roles, FORCE RLS, narrow writers,
   tenant-consistent references and explicit revocation ordering. No generic table
   write privilege or platform credential is given to the product administrator.
10. **Data minimization:** do not expose global login history, credentials, other
    tenant memberships, personal profile fields or a contact directory beyond what
    tenant administration needs. Directory contact fields and retention require an
    explicit technical contract before implementation.

## 4. Tenant dashboard and English copy

The initial administration surface is separate from financial Today and system
operations. A person sees it only with current administration permission; switching
to it never changes or grants roles. CLASSIC/MODERN are presentation choices only.

| Area | English labels and initial content |
|---|---|
| Context | `Organization`, selected organization name, `Tenant administrator` |
| Overview | `Active participants`, `Pending invitations`, `Administrative activity` |
| Participants | `Participants`, `Tenant role`, `Status`; `Change role`, `Deactivate participant` |
| Invitations | `Invite participant`, `Pending`, `Accepted`, `Expired`, `Canceled`; `Resend`, `Cancel invitation` |
| Settings | `Organization settings`, `Display name`, `Branding`, `Save changes` |
| Accountability | `Administrative activity`, actor/action/time and authorized target references |

Use fictional fixtures such as Northstar Demo, Alex Demo, Sam Demo and
`invitee@example.invalid`. Counts and histories must derive from the same fixture.
Do not add total balances, bank-connection counts, spending, financial health
scores or participant financial drill-downs to this management overview. The
separate ADR-027 analysis destinations in the role sidebar do provide the approved
eligible customer account/transaction browser; this original overview restriction
must not be read as a blanket role-level denial.

Every screen includes loading, empty, stale, denied, validation conflict and error
states. Stale/unknown counts do not become zero; writes wait for fresh authority.
Role loss, tenant switch or session change clears protected records and drafts;
late responses cannot restore the previous scope. Confirm destructive participation
changes in plain English and explain their organization-access effect without
promising ownership transfer or data deletion. Support keyboard, screen readers,
responsive layout and visible focus. All labels, messages and synthetic examples
in the implementation handoff are in English.

## 5. Current baseline and acceptance boundary

At inspected main `fc54fd83b2dd0c4229a1d6393d0d4d14a736d328`, tenant metadata/settings
reads and current tenant-role context exist. The tenant API has no participant,
invitation, role or settings write routes; membership/configuration changes use
separate trusted maintenance. Neither P1-20's financial browser nor the progress
portal's administrator role implements this product-administration scope.

This decision authorizes documenting the product requirements. Proposed delivery
stages still require reconciliation and a reviewed, explicitly authorized task
pack before implementation. No existing step is reopened or counted complete by
this document; deployment and production use retain their own gates.

## Phase02 review choice

[ADR-025](../decisions/ADR-025-phase-02-review-decisions.md) limits Phase02 member
lifecycle to deactivation/reactivation with existing last-admin, source/consent
and ownership invariants. No permanent removal or identity/financial ownership
transfer. Invitations use isolated delivery capture; rootnode.cv sending is
early Phase03 MAIL-01 and production-domain transition is Phase07 MAIL-02 under
the [delivery register](../implementation/FUTURE_ACCESS_AND_OPERATIONS_DELIVERY.md).

## Phase02 registration/management planning amendment

Phase02 P2-49/50 adds delegated safe published brand/configuration/preset controls under ADR-026; current basic P2-33 settings do not silently become public or gain platform entitlements. Platform lifecycle/first-admin authority is P2-48, separate from own-tenant role and financial grants.

See [ADR-026](../decisions/ADR-026-phase-02-registration-and-tenant-management.md). Implementation and release gates remain separate.
