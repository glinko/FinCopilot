# End-user access: Personal, Household, Business and Unified

Decision ID: END-USER-2026-12-08

Decision date: 2026-12-08 (America/New_York)

Status: **Context and permission boundaries recorded on the maintainer's instruction.**

The maintainer requested English documentation and development planning for end-user
data, actions and restrictions across four financial contexts. This consolidates
accepted access rules and identifies planned analytics/UI; it does not authorize
new sharing, roles, production banking, implementation or deployment. All new
documentation, interface copy, examples and handoff labels for this scope are English.

Authority: [ADR-014](../decisions/ADR-014-tenancy.md),
[ADR-021](../decisions/ADR-021-limited-business-projection.md),
[ADR-022](../decisions/ADR-022-business-projection-read-surface.md),
[workspace access](../security/WORKSPACE_ACCESS.md),
[consent](../security/CONSENT_MODEL.md) and
[financial browser](../architecture/FINANCIAL_BROWSER.md).
Delivery: [PLAN-END-USER-001](../implementation/END_USER_ACCESS_PLAN.md).

Accepted overview: [dashboard reference and implementation handoff](../design/mockups/README.md)
(maintainer acceptance, 2026-12-08); [standalone preview](../design/mockups/role-dashboards.html).
Use End user with Personal, Household, Business or Unified; Business also has an
exact-field restricted-recipient example. These review controls grant no access
and do not expand sharing or approve the implementation plan.

## 1. Identity, context and permission are different

An end user is an authenticated person, not a new global role or permission enum.
Personal, Household and Business identify financial workspace contexts. Unified is
a computed authorized selection within one tenant, never a stored workspace,
legal owner or permission grant. CLASSIC/MODERN affect presentation only.

An operation must independently verify identity, selected active tenant/member,
current session/generation, the relevant workspace/source or explicit projection
permission, purpose consent and any required provider authorization. Ownership,
household relationship, employment, financial attribution and administrative roles
cannot substitute for those proofs. Tenant/system administration is governed by
its separate contract; an administrator's personal finance access grants no access
to other participants' finances.

## 2. Context matrix

The matrix describes target behavior subject to the current capability baseline
in section 6. A planned metric, shared view or action is not evidence it exists.

| Context | Available data | Actions with the corresponding actual permission | Restrictions |
|---|---|---|---|
| Personal | Authorized personal-source accounts, balance observations, transactions/history, own review decisions and qualified personal metrics | Browse/filter; review category/purpose; allocate to authorized targets; manage own permitted workspace/source/consent actions | Cannot include business cash as personal spending money, private household-member records or an ungranted business source |
| Household | Authorized household-source facts and only separately permitted shared records/projections; qualified household totals over the visible basis | Browse permitted household data; review/edit only records covered by actual write authority; manage one's own authorized contributions/source actions | Membership, marriage, invitation or joint economic ownership does not open another member's account or grant consent; broader shared editing requires a separate contract |
| Business | Authorized selected-business source facts and confirmed purpose allocations; for a recipient, only explicitly granted business projections | Source-authorized Owner reviews/classifies/allocates; recipient reads its allowed projection; qualified business analytics when implemented | A business allocation does not reveal the personal source; Accountant or employee status alone grants nothing; no automatic profit, reimbursement or deductibility conclusion |
| Unified | Authorized Personal/Household/selected Business contexts side by side; eligible deduplicated totals with scope/basis/currency/freshness | Select an authorized subset, compare and drill into permitted evidence; navigate to an explicit permitted source/target context before a write | Same tenant only; no new Owner, sharing or consent authority, source lookup from a projection, sum of different currencies, or freely spendable combined cash |

Household and Unified must identify incomplete authorized coverage without naming
hidden sources, counting inaccessible records or revealing other members' activity.
Do not label the visible subset as the entire household or all business finances.

## 3. Action authority

| Action | Required boundary |
|---|---|
| Create/select an own workspace | Existing supported onboarding/Owner contract under the selected tenant; creation does not enroll other people or grant processing consent |
| Edit workspace settings | Actual current Owner and versioned supported fields; no owner/type/tenant/role reassignment or organization-wide configuration |
| Read accounts, balances, history and quality | Current source authority and applicable consent; bounded server filtering/paging; projection recipients use their separate restricted route |
| Confirm category or purpose | Current source write authority, consent and independent source/decision revisions; user interpretation never edits bank amounts, dates, identity or ownership |
| Create/replace allocations | Current source and target authority, exact signed Money/currency conservation and atomic revision checks; attribution grants no target participant source access |
| Connect/import/repair/request synchronization | Own permitted source, actual implemented adapter/environment capability and current authorization/consent; no bank password collection, automatic paid refresh or provider activation by opening a dashboard |
| Disconnect or revoke own consent | Existing separately scoped lifecycle/consent controls; distinguish stopping acquisition, withdrawing processing, retained-history access and deletion; withdrawal can remain allowed after Owner loss without restoring reads |
| Read a limited business share | Actual recipient plus current grant/source/consent/membership proofs; read-only allowlist, no Owner impersonation, bank navigation or edit on the financial share surface |
| Export or request erasure | Only a separately implemented and authorized privacy workflow; recheck scope at execution/download, protect other people's data and report completion truthfully |
| Enter planning inputs or review analytics | Only implemented Phase 2 functionality with explicit context/metric/write policy; no new shared editing, tax determination, financial execution or forecast guarantee |

Unified does not introduce bulk classification, grants, destructive actions or
cross-context transactions. A write launched from an overview must resolve its
exact permitted resource and revisions using the existing API; no wildcard source
scope or client-supplied actor is accepted. Keep unsaved edits scoped to that
resource; follow current conflict/reload behavior without blind automatic retries.

### Limited business-recipient projection

Current clarification: ADR-022 financial share views remain read-only. Accepted
[ADR-023](../decisions/ADR-023-sandbox-privacy-lifecycle.md) separately permits a
protected eight-field recipient privacy export after current scope proof and real
action reauthentication. This is not full-source export or a share-page writer;
review publication still reports lifecycle action activation unavailable.

For existing ADR-021/022 synthetic shares, fields are exactly `id`, `business_id`,
`amount_minor`, `currency`, `currency_exponent`, `date`, `merchant` and
`purpose=business`. Source account/transaction/Profile IDs, full source amount,
personal remainder, other allocations, categories/tags, balances and notes are
excluded. No household projection or generic source grant is created by analogy.

Accountant membership alone gives no share. Grant creation/revocation remains
internal under the accepted contract; no end-user invitation, role enrollment or
sharing-mutation UI is authorized here. Recipient access does not require source
ownership and must never impersonate the Owner. Any broader field, recipient role,
household disclosure or sharing writer needs its separately reviewed scope contract.
ADR-025 specifically authorizes Phase02 granted-only derived totals under its
scope/provenance/deduplication rules; it does not expand the source read surface.

## 4. Financial and privacy limits

- Keep source facts, economic interpretation, legal ownership, account usage,
  allocation, permission and tax treatment separate. A business expense candidate
  is not automatically deductible, reimbursable, revenue or accounting profit.
- Use exact minor units/Decimal and explicit currencies. Do not sum currencies
  without an approved conversion contract or replace unknown balances with zero.
  Cash, available balance, credit capacity, debt and net worth are distinct.
- Count canonical facts/eligible allocation contributions once under a stated
  basis. Account cash movement and purpose spending are different axes; never add
  them together. A card purchase and its repayment are not two economic expenses;
  borrowing is not earned income. Uncertain relationships remain qualified.
- Joint-source deduplication requires verified identity and the separately approved
  sharing/access model. Do not merge accounts because name, amount or dates match.
  A hidden counterpart is not retrieved or exposed to complete a transfer.
- Cross-tenant Unified, grants, allocations and automatic matching remain denied,
  even if the same person belongs to both tenants. Organization selection never
  combines those financial contexts.
- Revocation, role/source changes and consent generations invalidate old reads,
  pending work and derived access according to existing contracts. Rejoining or
  regranting does not revive old shares, worker capabilities or stale UI responses.
- Disconnect, consent withdrawal, export, erasure, workspace closure and identity
  deletion are different actions. No privacy action may silently erase other users'
  records, transfer ownership or promise removal from backups before verified.
- No bank login credentials, money movement, investment execution, unapproved
  external AI processing, live-provider entitlement or administrative bypass.
  Planning estimates and future AI remain separate approved capabilities.

## 5. English dashboard contract

Show the selected organization, financial context, period, currency, reporting
basis, freshness and known limitations. A mode switch changes presentation/scope,
not authority. Display only permitted choices; do not use hidden workspace names
or counts to explain why access is missing.

| Context | English labels and emphasis |
|---|---|
| Personal | `Personal`, `Cash balances`, `Card debt`, `Income`, `Spending`, `Needs review` |
| Household | `Household`, `Authorized household view`, `Shared items`, `Coverage limitations` |
| Business | `Business`, selected business name, `Observed business cash`, `Business-attributed spending`, `Needs review` |
| Unified | `Unified`, `Included contexts`, `Reporting basis`, `By currency`, `Coverage limitations` |
| Restricted recipient view | `Shared business expense`, `Granted business portion`, `Read-only` |
| Common controls | `View transactions`, `How calculated`, `Review category`, `Review purpose`, `Save changes`, `Cancel`, `Reload current data` |

Use loading, empty, partial, unknown/stale, denied, revision conflict and failed or
uncertain action states. A failed request is not zero spending or an empty bank
history. Show calculation evidence only within permitted disclosure; if an
explanation would reveal a hidden source, use qualified permitted evidence instead.
Do not display working controls for unavailable analytics, sharing, export, erasure
or forecasts. Optional estimated spending capacity requires the approved formula
and readiness evidence; observed cash is not an unconditional safe-to-spend claim.

Synthetic handoff fixtures include Alex Demo (Personal), Demo Household and
Northstar Demo LLC (Business). A mixed $200.00 USD purchase from an authorized
personal source has a confirmed $120.00 business allocation and $80.00 personal
remainder. An explicitly granted recipient sees only the $120.00 business portion
and its allowed fields; the source amount, private remainder and account remain
hidden. Eligible contributions count once under the selected reporting basis.
Include mixed-currency, partial-coverage and revoked-access cases without real data.

Support responsive/keyboard/screen-reader interaction and visible focus. Changing
actor, tenant, workspace, consent/grant generation or permitted subset invalidates
affected data/drafts and rejects late responses. Healthy routine session checks
must not unnecessarily discard unchanged authorized work.

## 6. Current baseline versus planned behavior

At inspected main `2008b9d72556434a8f26e35aa197c8d0b9922ddc`, workspace creation/read/
patch uses current Owner authority; Personal/Household/Business types exist.
Unified scope computes permitted Owner workspace IDs in one tenant. It is not
proof that household multi-member sharing or full analytics aggregation exists.
General workspace Admin/Member/Accountant/Viewer access remains unsupported except
the explicit narrow Accountant projection. These historical roles are not newly
enabled by this document.

P1-20 provides local financial history/filter/review/quality and ADR-022 recipient
read/list source functionality. Provider activation and live deployment remain
separate. That source checkpoint predates accepted P1-21/22/24. At current planning
baseline1120246 those steps are completed and published at4895818/schema0031;
privacy action activation is still unavailable under its receipt. Other unmerged
work is not adopted as completed evidence here. Full financial dashboards/metrics remain Phase 2 work;
tax-readiness workflow is Phase 3 and predictive/AI capabilities belong to later
approved phases. No accepted step, manifest count or runtime permission changes.

## Accepted Phase02 review refinement and future Household

[ADR-025](../decisions/ADR-025-phase-02-review-decisions.md) authorizes separately
implemented restricted-recipient totals over currently granted eight-field
contributions, per business/currency and permitted date/merchant. No source,
category, balance, hidden remainder or whole-business completeness is disclosed.
All cached totals/evidence recheck current grant/source/consent and identity;
unresolved duplicate contribution identity withholds the affected total.

Household remains current-authority-only in Phase02. Early Phase03 HH-01 lets the
Household owner invite family with whole-Household read or edit. This does not
open private Personal/Business data outside that Household or let one contributor
supply another source owner's consent. Per-account/dashboard restrictions are
deferred to Phase08 HH-02; the full grant/revocation/privacy contract precedes code.
The mode preference is global to the authenticated principal in Phase02; optional
organization overrides are Phase08 PREF-ORG-01. See the
[future delivery register](../implementation/FUTURE_ACCESS_AND_OPERATIONS_DELIVERY.md).
