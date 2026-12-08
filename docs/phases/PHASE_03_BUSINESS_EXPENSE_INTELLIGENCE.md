# Phase 3 — Business Expense Intelligence & Tax Readiness

**Project:** Financial Copilot — Unified Personal and Small Business Financial Intelligence  
**Version:** 0.1  
**Status:** Provisional design baseline; mandatory repository reconciliation before implementation  
**Target market:** United States  
**Dependencies:** Phase 0, Phase 1, Phase 2  
**Next phase:** Predictive Intelligence & Financial Digital Twin  
**Suggested repository path:** `docs/phases/PHASE_03_BUSINESS_EXPENSE_INTELLIGENCE.md`

Maintainer sequencing instruction, 2026-12-08: retain this existing provisional
draft; comprehensive Phase03 documentation/pack authoring starts later during
Phase02 development. The later maintainer review instruction explicitly adds the
bounded early access/operations stage below. It creates no Phase03 pack or
implementation authority.

> This document preserves the product intent and engineering direction of Phase 3. It is deliberately prepared before the preceding phases have been fully implemented and reviewed. Its proposed schemas, endpoints, task dependencies, module names and technology choices are not a frozen implementation contract. The actual repository, accepted architecture decisions, and verified behavior of earlier phases must be inspected before work begins. Update this document accordingly, with an explicit record of changes.

## 3.0. Mandatory pre-implementation reconciliation

The 2026-12-08 [end-user context contract](../product/END_USER_ACCESS.md) and
[PLAN-END-USER-001](../implementation/END_USER_ACCESS_PLAN.md) carry forward Business
and Unified access boundaries. Business attribution or tax-review purpose grants
no personal-source access and establishes neither deductibility nor reimbursement.
Existing ADR-021/022 recipient shares retain their exact eight-field read-only
projection; categories, files, exports, broader recipients or source navigation
require separate approved disclosure contracts. This handoff changes no Phase 3
execution/acceptance state or financial/legal approval requirement.

### 3.0.1. Instructions for Codex and maintainers

Before generating implementation code, read `AGENTS.md`, `PROJECT_VISION.md`, the current Phase 0–2 specifications and completion reports, accepted ADRs, migrations, domain models, API definitions, tests and deployment configuration. Locate the actual Phase 2 specification by repository contents rather than assuming its filename. Inspect the current branch and working tree; preserve unrelated changes. Record the baseline commit SHA and do not assume that a planned feature has been implemented merely because it appears in a prior specification.

Create `docs/phases/PHASE_03_RECONCILIATION.md` with the following matrix:

| Area | Earlier design expectation | Actual repository behavior | Evidence (file/test/ADR) | Gap or conflict | Proposed action | Status |
|---|---|---|---|---|---|---|
| Workspaces and entity ownership | Separate personal/household/business contexts | TBD | TBD | TBD | Reuse/adapt/block | Open |
| Account and allocation permissions | Attribution independent of disclosure | TBD | TBD | TBD | Reuse/adapt/block | Open |
| Transactions and revisions | Canonical provider-independent facts | TBD | TBD | TBD | Reuse/adapt/block | Open |
| Categories and classification provenance | Independent dimensions, versioned decisions | TBD | TBD | TBD | Reuse/adapt/block | Open |
| Transfer/refund/reimbursement handling | No duplicate economic events | TBD | TBD | TBD | Reuse/adapt/block | Open |
| Dashboard and review UI | Existing routes and analytics contracts | TBD | TBD | TBD | Reuse/adapt/block | Open |
| Events, workers and quality indicators | Reliable processing and readiness | TBD | TBD | TBD | Reuse/adapt/block | Open |
| Consent, deletion and storage | Scoped access and data lifecycle | TBD | TBD | TBD | Reuse/adapt/block | Open |
| Provider entitlements and licensing | Permitted enrichment and derived use | TBD | TBD | TBD | Verify | Open |

### 3.0.2. Reconciliation rules

1. Preserve the product vision and the financial, security and privacy invariants described here. Adopt actual repository interfaces and accepted ADRs wherever they meet those requirements.
2. Reuse working modules, migrations, UI components and tests. Do not create competing transaction stores, taxonomies, permission systems or reporting engines.
3. Resolve routine naming and interface discrepancies by updating this specification and its task plan before coding. Document the rationale and affected contracts.
4. If an earlier implementation violates a financial invariant, introduces a security issue, or cannot support a mandatory Phase 3 outcome, propose a targeted prerequisite fix with migration and regression tests. Do not silently accept an unsafe implementation as the source of truth.
5. Material changes in product scope, access boundaries, data collection, provider contracts or architecture require an explicit maintainer decision and, where appropriate, a new ADR. Do not silently rewrite accepted ADRs.
6. Preserve compatibility of existing interfaces where practical. For breaking changes, document consumers, migration/backfill, rollback strategy, and compatibility tests before implementation.
7. If Phase 2 is incomplete, do not implement duplicate substitutes for its missing core capabilities. Record blockers and isolate work that can proceed with approved synthetic contracts.
8. Never use real customer financial data in development, CI or demonstration fixtures.

**Reconciliation gate:** Phase 3 implementation may begin only after the baseline report, revised specification, task dependencies, and unresolved blockers have been recorded and reviewed. Work that is independent of a blocked prerequisite may proceed only within the documented boundary. Do not mark the whole phase complete while a mandatory prerequisite remains unresolved.

## 3.0.3. Early access and operations stage — maintainer review follow-up

After P3-01/02 current-source/domain/access reconciliation, deliver these named
stages before dependent shared-user features; map them to concrete tasks when the
Phase03 pack is prepared. Existing P3-01–17 IDs are unchanged; these are not new
dispatched IDs or accepted implementation.

| Stage | Dependency and outcome | Acceptance minimum |
|---|---|---|
| MAIL-01 | Reuse P2-32 captured lifecycle; configure real authorized rootnode.cv sender/delivery before HH-01 | Protected configuration/templates/link hosts, delivery/retry/idempotency/abuse caps, authorized synthetic recipient and honest failure states |
| HH-01 | After MAIL-01 and P3-02, Household owner sends same-tenant family read/edit invitations | Whole-Household scope only, verified recipient and source-owner consent; read-only write denial, revoke/conflict, joint-source deduplication, privacy/export/restore and real DB/browser negatives |
| OPS-UI-01 | After P3-02 and accepted P2-35/37, add protected operations grant-management UI independently of HH-01 | Explicit owner-authorized manager/assurance, grant/revoke/version races, audit, recovery and no tenant/portal/self-grant/finance bypass |

[ADR-025](../decisions/ADR-025-phase-02-review-decisions.md) and the
[delivery register](../implementation/FUTURE_ACCESS_AND_OPERATIONS_DELIVERY.md)
define these additions. No per-account/dashboard Household restriction initially;
HH-02 is Phase08. No SMTP/DNS/service change is authorized now. Add these scopes to
the eventual complete task graph, test catalogue and phase closure; the old
P3-01–17 table alone is not evidence that the expanded pack is ready.

### Actual registration providers after Phase02 internal acceptance

ADR-026 adds named early Phase03 SMS-L2-01 and SOCIAL-GOOGLE-L2/SOCIAL-APPLE-L2/
SOCIAL-FACEBOOK-L2 stages after P3-02 and accepted P2-38–51. MAIL-01 also serves
email signup/recovery from P2-42. Preserve the [future register](../implementation/FUTURE_ACCESS_AND_OPERATIONS_DELIVERY.md)
and [case-level ledger](../implementation/phase-02/TEST_ACCEPTANCE_MATRIX.md).
These stages require actual approved sender/owned recipients/provider apps and
hosted evidence; L0/L1 is not a pass. Map them into the later complete Phase03 pack
and closure without renumbering P3-01–17 here. Production TR-24/MAIL-02 stays Phase07.

## 3.1. Product objective

Phase 3 adds a business expense intelligence layer to the personal, household, business and unified financial experience. It helps freelancers, contractors, sole proprietors and small business owners understand how they use money across accounts and prepare better records for financial and tax professionals.

This is an additional differentiator, not a pivot into tax preparation or full accounting software. The product remains a financial understanding and decision-support platform.

The central question is: **What was this transaction actually for, regardless of which account paid for it?**

Primary user outcomes:

- Discover possible business purchases made from personal accounts.
- Recognize possible personal purchases made from business accounts.
- Allocate mixed-use spending across personal and authorized business contexts.
- Understand owner transfers, reimbursements and other movements that are not automatically revenue or expenses.
- Record business purpose and supporting evidence while it is still easy to remember.
- Prepare a clear, reviewable expense package for an accountant.
- Improve future account usage without automatically moving money or changing bank records.

## 3.2. Scope and priority

| Capability | Priority | Boundary |
|---|---|---|
| Cross-account expense candidate detection | Required | Explainable suggestions, not automatic tax deductions |
| Expense Review Inbox | Required | Confirm, reject, split, defer, correct |
| Business attribution and mixed allocations | Required | Extend existing canonical model |
| Business purpose notes and evidence | Required | Minimal structured context; secure receipt upload if approved |
| Account usage guidance | Required | Educational, user-controlled, no money movement |
| Reimbursement/owner-transfer review | Required | Link records and flag unresolved treatment, not bookkeeping entries |
| Business expense and tax-readiness summaries | Required | Separate confirmed and unreviewed amounts |
| Scoped accountant-ready export | Required | Entity/year scoped; explicit authorization |
| Tax category mapping | Conditional | Only for validated entity, jurisdiction and tax year |
| User-defined vendor rules | Required | Scoped, reversible and non-destructive |
| In-app accountant review | Optional | Only if roles and disclosure mechanisms are ready |
| Receipt OCR and item-level extraction | Optional | Behind feature flag and evidence review |
| User-defined tax reserve targets | Optional | Reuse Phase 2/4 goal and planning contracts |
| Accounting integrations, mileage automation, tax filing | Deferred | Later phases; no independent ledger in Phase 3 |

## 3.3. Dependencies and contracts

Phase 0 establishes identity, workspaces, authorization and financial invariants. Phase 1 provides normalized bank facts, provider-independent repositories, categories, enrichment, version history, allocations, synchronization, consent and data quality. Phase 2 provides financial analytics, transfer matching, spending reports and the existing transaction review experience.

Phase 3 must consume these through authorized internal interfaces only. No separate Plaid, Quiltt or FinGoal fetch is required. Any additional provider-derived feature must be permitted by the provider agreement and documented as a dependency.

Required verified contracts include:

- Stable canonical transaction/account identifiers and current source revision.
- Posted/pending/removed status, refund/transfer relationships, exact money and currency.
- Ownership, account usage, entity attribution, grants, and allocation integrity.
- Classification provenance and protection of user-confirmed decisions.
- Internal events or equivalent reliable change notifications, with idempotent consumers.
- Data coverage/readiness indicators and existing aggregation semantics.
- Data deletion, export, consent revocation and backup policies.

If the actual Phase 2 implementation already includes any Phase 3 functionality, extend and test it rather than reimplementing it.

## 3.4. Financial semantics and invariants

Financial facts, economic activity, allocation, and tax treatment are separate dimensions.

| Dimension | Example | Authority |
|---|---|---|
| Source account and ownership | Individual credit card | Authorized bank facts / verified account metadata |
| Account usage | Personal / mixed | User-confirmed designation |
| Economic type | Purchase, refund, transfer | Existing financial classification |
| Spending category | Computer equipment | Provider mapping or user correction |
| Transaction purpose | Business, personal, mixed, unknown | User or authorized reviewer |
| Business attribution | Business A | Explicit authorized allocation |
| Documentation status | Receipt missing | Evidence records |
| Tax review | Candidate, specialist review needed | Versioned guidance and professional review |

Non-negotiable rules:

- Keep original bank facts and provider revisions unchanged by user classification.
- Use integer minor units or the existing exact decimal money type; never binary floating point for financial arithmetic.
- Allocations must conserve transaction amounts in their original currency, including rounding and refunds. Use the existing canonical sign convention.
- A business expense paid personally does not transfer account ownership or grant access to the personal account.
- A business-card purchase may be personal; merchant category alone cannot establish its purpose.
- A user-confirmed business allocation is not a confirmed tax deduction.
- Reimbursements, credit card payments, owner transfers and refund activity must not create duplicate expense or income records. Respect Phase 2 economic classification and report scope.
- Unified analytics must not make business cash available for personal spending automatically.
- Different currencies must not be summed without an explicitly supported conversion method.

## 3.5. Logical architecture

The following are responsibilities, not required separate microservices. Map them to the actual modular architecture identified in Section 3.0.

```mermaid
flowchart TD
    A[Canonical transactions and revisions] --> C[Eligible transaction projection]
    B[Phase 2 economic and transfer classification] --> C
    D[Workspace context and permitted enrichment] --> C
    C --> E[Expense candidate engine]
    E --> F[Expense Review Inbox]
    F --> G[User-confirmed purpose and allocations]
    F --> H[Evidence and treatment review]
    G --> I[Business reporting projection]
    H --> I
    J[Versioned tax guidance] --> H
    I --> K[Business dashboard]
    I --> L[Scoped accountant export]
    I --> M[Future forecasting and AI tools]
```

The candidate engine proposes actions; only an authorized confirmation workflow updates user classifications and allocations. Use existing transaction and classification repositories for writes. Tax readiness should be a separate projection or review layer, not a mutation of bank facts.

## 3.6. Business context and onboarding

Extend the existing Business Workspace settings to collect only useful context:

- Business display name, industry/activity and optional description.
- Legal entity type and federal tax classification as independent optional fields; allow `unknown`.
- Reporting period, tax year/fiscal-year preferences where applicable, and reporting currency.
- User-defined business vendors, recurring subscriptions, and account-use preferences.
- Optional accounting method or tax professional involvement, without assuming that bank activity equals recognized accounting income or expense.

Do not require EIN, SSN, full account numbers, or tax documents to use expense intelligence. A user may operate more than one business, and an LLC label alone does not establish federal tax treatment. Only prompt for missing information needed by a specific feature.

## 3.7. Expense Candidate Detection Engine

### 3.7.1. Candidate types

| Candidate | Example | Suggested action |
|---|---|---|
| Business on personal account | Laptop on personal card | Confirm business, purpose, usage and evidence |
| Personal on business account | Family groceries on business card | Confirm personal use and flag treatment for review |
| Mixed-use expense | Phone or internet subscription | Confirm business-use basis and allocation |
| Ambiguous business attribution | Software vendor used by two businesses | Select correct entity or split across entities |
| Recurring business vendor | Monthly software service | Offer scoped vendor rule after confirmation |
| Missing documentation | Reviewed travel expense | Request relevant documentation |
| Potential reimbursement | Business transfer to owner after personal-card purchase | Link for review; do not count twice |
| Possible duplicate expense | Imported CSV and bank transaction | Refer to canonical identity/reconciliation mechanism |

### 3.7.2. Detection inputs

Use only data available within the user's authorized scope: normalized merchant/category, economic type, account usage, business context, applicable FinGoal tags, user-confirmed history, merchant aliases, recurring patterns and data quality. Provider categories and enrichment are evidence signals, not proof.

Start with explainable deterministic rules. Machine learning may be added later using a separately validated model. Do not require an LLM for this phase. Do not train models on customer records without an approved legal, consent and provider-data framework.

```text
For every eligible new or changed transaction:
  check current permissions and data quality
  obtain latest economic classification and source revision
  exclude removed, superseded and confirmed transfer-only records
  evaluate applicable rules against the authorized business context
  produce candidate type, reasons, missing facts and suggested action
  deduplicate against active review items for this revision and context
  persist candidate and publish a minimal internal event
  never overwrite user-confirmed allocations automatically
```

Pending transactions may be previewed as provisional, but must not be counted as finalized expense records. Do not infer a business purpose from payment location, time or merchant alone. Ambiguous results should be left unclassified rather than forced into a business category.

### 3.7.3. Explainability and confidence

Every candidate should include reason codes, human-readable explanation, transaction revision, rule version and missing information. Confidence may use qualitative levels initially (`low`, `medium`, `high`, `unknown`). Do not present an uncalibrated score as a probability or as confidence in legal deductibility. Evaluate precision, recall, coverage, abstention, and false-positive patterns against labeled synthetic and appropriately authorized validation data.

## 3.8. Expense Review Inbox

Integrate into the existing review workflow and navigation, rather than introducing a parallel application shell. Provide search and filters for entity, period, candidate type, source account (when visible), status and evidence gaps. Support keyboard-accessible and mobile-friendly review.

Example:

| Transaction | Source | Candidate | Review action |
|---|---|---|---|
| Adobe, $59.99 | Personal card | Possible business subscription | Confirm business / personal |
| Best Buy, $1,200 | Personal card | Possible equipment | Choose entity, purpose, usage |
| Internet service, $180 | Mixed-use account | Shared expense | Enter allocation basis |
| Publix, $185 | Business card | Possible personal purchase | Confirm and review treatment |

Review actions: confirm personal, confirm business, split, reject suggestion, assign another authorized business, add note/evidence, defer, mark for accountant review, undo or correct prior decision. Confirmation must display the transaction amount, selected entity and allocation effect. Bulk actions should be limited to compatible records, provide a preview and require explicit confirmation; do not bulk approve tax treatment.

```mermaid
stateDiagram-v2
    [*] --> Open
    Open --> Confirmed: User confirms purpose
    Open --> Rejected: User rejects suggestion
    Open --> Deferred: User defers
    Open --> SpecialistReview: Escalate
    Deferred --> Open: Resume
    SpecialistReview --> Confirmed: Authorized purpose review
    SpecialistReview --> Open: More information required
    Confirmed --> NeedsRecheck: Material source revision
    Rejected --> NeedsRecheck: Material source revision
    NeedsRecheck --> Open: Re-evaluate
    Open --> Superseded: Source removed or replaced
    Confirmed --> Superseded: Source removed or replaced
```

This state machine is conceptual; reuse existing review statuses. Keep purpose-confirmation status separate from evidence status and professional tax-review status. Source amount changes must invalidate stale allocations or require re-confirmation; merchant enrichment alone should not reopen confirmed purpose without material reason.

## 3.9. Mixed-use allocation and financial reporting

Use the existing allocation service. Allow amounts or percentages, multiple authorized businesses, and personal portions. Require the sum to match the original amount. Use deterministic integer rounding with a stable remainder rule, and validate at the database/service boundary. Confirming an allocation does not post any reimbursement or accounting journal.

Example: $180 internet payment from a personal account, with user-confirmed 60% use for Business A.

| Allocation | Amount | Basis |
|---|---:|---|
| Business A | $108 | User-provided business use estimate |
| Personal | $72 | Remaining portion |
| Total | $180 | Original posted transaction |

The $108 is confirmed business-purpose spending, not a guaranteed deduction. A subsequent correction from $180 to $190 must not silently preserve an invalid $180 allocation. A linked partial refund must reduce the appropriate expense without double counting; request review if the correct allocation cannot be inferred from confirmed evidence.

Reports must distinguish payment-source cash flow from expense-purpose analytics. The example above creates a $180 outflow on the personal payment source, $108 business-purpose spending and $72 personal-purpose spending. Consolidated reports count the underlying expenditure only once. The business-purpose report is not a bank cash-flow report, a general ledger, or a tax return.

## 3.10. Owner transfers and reimbursements

Consume Phase 2 transfer links and maintain optional review relationships to original expense records. Track proposed/confirmed relationship, amount, currency, parties, date, evidence and review status. Support partial reimbursements and multiple related payments; prevent overlapping confirmed relationships from double allocating the same amount unless explicitly modeled.

Example: a business owner purchases $500 of equipment from a personal card; the business later transfers $500 to the owner. The original purchase remains the expense candidate. The later transfer is a separate cash movement and a possible reimbursement, subject to confirmation and entity-specific treatment. Do not count $1,000 of business spending. Do not automatically label the transfer as salary, owner distribution, contribution, loan, or deductible expense.

Provide guidance to document the purpose, use a suitable account for future purchases, and discuss appropriate recording or reimbursement with an accountant. No automated bank transfers, bookkeeping journal postings, or retroactive changes to bank records.

## 3.11. Evidence and receipt management

Start with structured notes and evidence references. If secure object storage and its deletion lifecycle are available, implement receipt attachments in the same phase; otherwise document a prerequisite and defer uploads behind a disabled feature flag. A receipt reference without an uploaded file must be clearly identified as such.

Suggested fields: transaction/allocation reference, business purpose, documentation type, date, optional business-use basis, uploader, review status, and evidence revision. A receipt can cover multiple transactions and a transaction can have multiple receipts; linking is explicit and does not change financial totals. Avoid capturing third-party personal information unless necessary.

For uploads require authorization on every operation, size and type validation, content inspection and quarantine, malware scanning, encryption, private object storage, short-lived download URLs, and deletion propagation. Do not expose storage object keys directly as authorization credentials. Do not allow arbitrary remote URL retrieval. Never place receipt contents in logs, events, analytics telemetry or external AI prompts by default. OCR, if enabled later, produces suggestions that must be confirmed; it must not replace source amounts automatically.

## 3.12. Tax Readiness Engine

### 3.12.1. Product boundary

The engine helps users identify expenses that may warrant tax consideration and collect information for their tax professional. It does not determine final eligibility, calculate a tax return or guarantee tax savings. The distinction must appear in the UI, APIs, exports and future AI tool contracts, not merely in a disclaimer.

| Financial scenario | Guidance | Required caution |
|---|---|---|
| Work equipment | Record purpose, entity, receipt and business-use share | Capitalization, depreciation or other treatment may apply |
| Business software | Confirm business relationship and subscription purpose | Personal and mixed use must remain separate |
| Client meals | Record purpose and attendees as relevant | Restrictions and documentation requirements may apply |
| Vehicle expenses | Collect use basis and relevant records | Mileage and actual expense methods cannot be blindly combined |
| Home office | Prompt for appropriate business-use information | A home-related purchase is not automatically eligible |
| Personally paid corporate cost | Review reimbursement and entity treatment | Do not assume a personal deduction |
| Personal purchase on business account | Confirm personal purpose; exclude from business-purpose expense totals | Accounting/owner treatment needs review |

### 3.12.2. Rule catalog

Maintain a versioned, reviewable rule catalog. A rule provides narrowly scoped guidance, missing evidence prompts, conditional category mappings and escalation flags. No hard-coded universal deduction rates, automatic eligibility, or tax savings calculations in the MVP.

Illustrative rule metadata (not an approved legal rule):

```yaml
rule_id: equipment_review
rule_version: 1
jurisdiction: US-federal
tax_year: 2026
applicable_entity_tax_classes: [] # Populate only after expert review.
trigger: potential_business_equipment
required_context:
  - business_purpose
  - business_entity
  - business_use_basis
suggested_action: review_equipment_treatment
source_references:
  - https://www.irs.gov/publications/p334
  - https://www.irs.gov/publications/p583
approval_status: draft
```

An empty applicability list must never be interpreted as universally applicable. Activate only rules with explicit reviewed applicability, tax year, source references, approver, approval date and effective version. Unsupported years, entities, jurisdictions or missing prerequisites fall back to neutral recordkeeping guidance and specialist review. Rules must support deactivation and historical version references.

Optional Schedule C category mappings are permitted only for an applicable verified reporting context. Keep them independent from the spending taxonomy and final tax eligibility. A mapping is an organizational aid, not permission to claim a deduction. State and local tax rules are out of scope until specifically approved.

### 3.12.3. Tax review and documentation statuses

Use separate fields for purpose, evidence, and tax review. Proposed tax review statuses are `not_evaluated`, `candidate`, `needs_information`, `professional_review_required`, `professionally_reviewed`, and `excluded`. Adapt to existing contracts. A professional-review status requires an actual authorized review and provenance; it must not be produced by an internal heuristic or a user toggling a checkbox. Even professionally reviewed records remain subject to filing-year and case-specific review.

### 3.12.4. Official reference material

The following IRS resources establish the general recordkeeping and business/personal separation context. They are starting points for expert validation, not a complete ruleset. Verify the edition and applicability for the tax year before any release.

- [IRS Publication 334 — Tax Guide for Small Business](https://www.irs.gov/publications/p334) (2025 edition observed during design research).
- [IRS Publication 583 — Starting a Business and Keeping Records](https://www.irs.gov/publications/p583).
- [IRS Publication 463 — Travel, Gift, and Car Expenses](https://www.irs.gov/publications/p463) (2025 edition observed during design research).
- [IRS Recordkeeping](https://www.irs.gov/businesses/small-businesses-self-employed/recordkeeping).
- [IRS Topic 510 — Business Use of Car](https://www.irs.gov/taxtopics/tc510).

Before release with real users, obtain qualified US tax-professional review of all tax-facing wording, rules and category mappings, plus legal review of product claims and applicable data-processing obligations. Unapproved functionality remains disabled. Sandbox development can proceed using clearly marked illustrative guidance.

## 3.13. Business Expense Dashboard and actionable insights

Extend existing Phase 2 dashboards rather than creating independent analytics calculations. Provide entity and reporting period filters, source-versus-purpose breakdowns, review coverage, documentation status, cross-account spending and owner-transfer review. All totals are traceable to authorized records and disclose relevant coverage and freshness limitations.

Illustrative monthly view (posted purchases, one business, USD):

| Metric | Amount | Interpretation |
|---|---:|---|
| Confirmed business-purpose spending | $4,100 | $3,600 paid from business accounts + $500 paid personally |
| Unreviewed potential business spending | $780 | Separate candidate amount, not included above |
| Confirmed personal purchases on business accounts | $150 | Excluded from business-purpose spending |
| Confirmed business spending missing documentation | $650 | Subset of $4,100, not an additional expense |
| Confirmed tax deduction total | Not calculated | Out of scope |

Avoid adding overlapping metrics together. Candidates must not inflate confirmed totals. For a transaction with partial confirmed and unreviewed portions, use disjoint allocation portions or explicitly label overlap. Expose incomplete history and unknown purposes rather than treating missing records as zero.

Example insight cards:

- **Possible business expense on your personal card.** A $249 equipment purchase may relate to your consulting business. Review its purpose and supporting records.
- **Keep business and personal spending separate.** Three purchases you confirmed as personal were paid using your business card this month. Consider using a personal payment method for similar purchases in the future.
- **Prepare your records before tax season.** Five confirmed business purchases are missing documentation. Review these records with your accountant.
- **Recurring business expense paid personally.** You have confirmed this subscription as business-related in previous months. Consider using the appropriate business payment method or discussing reimbursement procedures.

An insight should include a reason, evidence scope, amount when verified, data timestamp, suggested action and a direct link to the review item. Allow dismissal and opt-out. Do not shame users, infer wrongdoing from commingling, or present the gross candidate total as money saved. Suppress duplicate notifications and sensitive lock-screen details. Reuse the existing notification subsystem if available; external push notifications are not a Phase 3 gate.

## 3.14. User rules and learning from feedback

User confirmations may propose a recurring vendor rule, but automatic future classification requires explicit permission. Rules should be scoped to an entity, account or other authorized context, with optional amount range and recurrence pattern. Keep merchant aliases separate from business ownership. A vendor used by multiple businesses must not be globally assigned to one business.

Show rule previews, provenance, last application, undo and disable actions. Do not overwrite manually confirmed decisions. Existing history is changed only through an explicit reviewed backfill, with preview and reversible classifications. Rules never determine legal tax eligibility. Persist feedback using the existing classification history, not a second behavioral profile store.

## 3.15. Accountant-ready reporting and export

Provide an export workflow even if direct accountant login is deferred. Export one authorized business entity and reporting period at a time by default. An all-business export requires explicit scope selection and must preserve per-entity boundaries. The export must be based on a consistent snapshot and include data coverage, generation time, rule/mapping versions, currencies and unresolved reviews.

Recommended CSV fields:

```text
transaction_reference,allocation_reference,transaction_date,currency,
source_account_label,merchant,expense_category,business_entity,
business_amount_minor,purpose_review_status,business_purpose_note,
allocation_basis,evidence_status,tax_review_status,tax_category_candidate,
rule_version,reimbursement_review_status
```

The export includes only permitted fields; for personal-source transactions disclose only approved business-relevant details. Do not include unrelated personal purchases, personal balances, full bank identifiers or provider tokens. Include separate confirmed-expense and candidate-review files or explicit disjoint status filters. Evidence files, if included, require an additional disclosure check. Protect against spreadsheet formula injection in untrusted strings without corrupting numeric fields.

Provide export preview, reauthentication where required, short-lived retrieval links, expiration, audit events, and revocation/deletion behavior consistent with Phase 1. A generated file cannot be remotely recalled once a recipient downloads it; disclose this where relevant. Do not market exports as certified accounting records or tax returns.

## 3.16. Authorization, privacy and compliance

Financial attribution never grants disclosure. A business member or accountant with access to Business A is not automatically allowed to see personal source transactions, other businesses, or personal bank balances.

```mermaid
flowchart LR
    P[Personal source transaction] --> A[Business allocation]
    A --> D[Explicit scoped disclosure grant]
    D --> V[Redacted Business A projection]
    V --> R[Authorized reviewer or export]
    P -. No implicit access .-> X[Other personal transactions and balances]
```

Enforce authorization server-side for reads, writes, searches, counts, aggregates, evidence downloads, exports, events and background workers. Reuse the existing permission model and enforce any additional allocation-level disclosure restrictions. Ensure that IDs, merchant-level aggregates, notifications and error responses cannot leak hidden source data. A user changing workspace membership or revoking permission must invalidate relevant caches and queued work, with checks again at commit or export delivery.

Data storage must remain limited to approved purposes and provider terms. Financial data, evidence, derived insights, and export artifacts must participate in the established deletion lifecycle. Tax recordkeeping retention needs and legal holds must be defined by qualified review; do not independently extend retention indefinitely. Real financial data and external AI remain subject to approved production controls. No data sale or advertising targeting based on expense candidates.

## 3.17. Proposed domain model extensions

The following names are illustrative. Reconcile with existing schema and services first; several may already exist in Phase 0–2.

| Logical record | Essential fields / responsibility |
|---|---|
| Business context | Workspace/entity, optional tax classification, reporting year/currency, activity |
| Expense review | Transaction reference/revision, candidate type, entity scope, reasons, status, review version |
| Existing transaction allocation | Exact amount, purpose, destination context, provenance |
| Evidence record | Allocation/transaction reference, note/type, optional secure attachment, evidence revision |
| Disclosure grant | Source/recipient scope, allowed fields/actions, expiry/revocation |
| Expense relationship | Original expense, refund/reimbursement/transfer, amount, status, provenance |
| User classification rule | Context, matcher, suggested action, permission, version, active state |
| Tax guidance rule | Year, jurisdiction, entity applicability, source, approved version |
| Tax review record | Allocation/revision, guidance version, status, missing context, reviewer |
| Report/export job | Authorized scope, snapshot reference, lifecycle status, expiration |

Uniqueness and idempotency constraints must reflect canonical identity and review scope. Review records reference current bank facts rather than duplicating them. Maintain auditable state changes and optimistic concurrency; financial corrections are atomic and publish domain events only after successful commit. Index tenant/entity, status, transaction and reporting period as justified by measured query plans. Use additive migrations where possible, backfill safely, and verify that Phase 2 totals are unchanged except where explicitly corrected.

## 3.18. API and internal events

Adapt routes to the actual API conventions. Do not replace existing classification or allocation endpoints if they already implement the required behavior.

| Method | Illustrative route | Purpose |
|---|---|---|
| GET | `/api/v1/expense-reviews` | Scoped review queue |
| GET | `/api/v1/expense-reviews/{id}` | Review details and reasons |
| POST | `/api/v1/expense-reviews/{id}/resolve` | Confirm, reject, split or defer |
| GET/PATCH | `/api/v1/businesses/{id}/context` | Optional business context |
| POST | `/api/v1/expense-reviews/{id}/evidence` | Add permitted evidence or note |
| GET | `/api/v1/businesses/{id}/expense-summary` | Entity-level expense projection |
| GET | `/api/v1/businesses/{id}/tax-readiness` | Recordkeeping gaps and candidate summaries |
| POST | `/api/v1/expense-relationships` | Confirm or propose a related movement |
| GET/POST | `/api/v1/expense-rules` | List/create user rules |
| PATCH | `/api/v1/expense-rules/{id}` | Update or disable a rule |
| POST | `/api/v1/businesses/{id}/expense-exports` | Create scoped asynchronous export |

API review mutations require an expected revision or equivalent concurrency guard and authorization for all destination workspaces. A review request should be idempotent under retry and atomic with confirmed classification/allocation updates. Return explicit validation errors when allocations do not conserve amounts or the source revision changed. Never accept a client-supplied tax approval or reviewer identity without server verification.

Consume existing events such as `transaction.created`, `transaction.updated`, `transaction.posted`, `transaction.removed`, `transaction.enriched`, `transaction.classified`, `transaction.allocated`, `account.usage_changed`, `consent.revoked` and transfer-confirmation equivalents. Proposed additional events: `expense_review.created`, `expense_review.resolved`, `expense_review.invalidated`, `expense_evidence.updated`, `expense_relationship.confirmed`, `tax_review.updated`, `expense_export.completed`. Use versioned minimal event envelopes, deduplicate, avoid self-triggering loops, and re-check access when consuming events. Add only events not already covered by repository contracts.

## 3.19. Background processing and operational monitoring

Use existing workers and event infrastructure. Trigger incremental candidate evaluation for relevant revisions; run bounded, resumable backfills for explicit date/entity scopes. Reprocess when a relevant rule or confirmed context changes, without undoing user decisions. Historical discovery should be opt-in or clearly explained during onboarding and should not overload the review queue.

Measure candidate processing lag, queue depth, failures, review conflicts, stale reviews, evidence scan failures, export latency, deletion backlog and rule version coverage. Avoid user identifiers and sensitive financial data in metric labels or logs. Any candidate-engine failure must not block normal bank synchronization or core personal finance analytics.

Product evaluation should track reviewed-candidate precision, missed candidates in labeled datasets, review completion, useful-versus-dismissed insights, time to prepare a business export, and repeat use. Distinguish actual reviewed amounts from estimates. Do not use theoretical tax savings as a success metric. Establish quantitative targets after synthetic evaluation and controlled beta evidence rather than claiming unmeasured accuracy.

## 3.20. Suggested implementation tasks for Codex

These are provisional issue groups; Section 3.0 must update dependencies, estimates and scope based on actual Phase 0–2 work. Each issue requires focused implementation, tests, documentation, and recorded evidence of completion. Security and financial-invariant tests accompany every relevant task rather than being deferred to the end.

| ID | Task | Deliverable | Dependencies |
|---|---|---|---|
| P3-01 | Repository reconciliation | Baseline SHA, gap matrix, revised spec, approved prerequisite decisions | Phase 0–2 |
| P3-02 | Domain and access contracts | Verify models, permissions, allocation/revision invariants, reporting contracts | P3-01 |
| P3-03 | Business context | Minimal settings and supported entity metadata | P3-02 |
| P3-04 | Candidate engine | Explainable rules, versioning, deduplication, abstention | P3-02, P3-03 |
| P3-05 | Review workflow | State machine, confirmation, correction and revision handling | P3-04 |
| P3-06 | Mixed allocation integration | Existing allocation service, rounding and scoped disclosure | P3-02, P3-05 |
| P3-07 | Expense relationships | Refund/reimbursement/owner-transfer review using Phase 2 links | P3-02, P3-05 |
| P3-08 | Evidence and notes | Structured evidence, secure attachment option and deletion | P3-05, P3-06 |
| P3-09 | User vendor rules | Scoped rules, feedback, preview, undo | P3-04, P3-05 |
| P3-10 | Tax readiness | Versioned draft guidance, evidence gaps, expert-review gate | P3-03, P3-06, P3-08 |
| P3-11 | Business report projection | Source-versus-purpose analytics, reconciled totals | P3-06, P3-07 |
| P3-12 | Review and dashboard UI | Integrated inbox, details, business insights, accessibility | P3-05, P3-08, P3-09, P3-10, P3-11 |
| P3-13 | Accountant export | Scoped snapshot, preview, CSV security and deletion | P3-08, P3-10, P3-11 |
| P3-14 | Events and background processing | Incremental evaluation, backfill, monitoring and retries | P3-04, P3-05 |
| P3-15 | Synthetic fixtures and validation | Expected results and adversarial edge cases | P3-02; parallel throughout |
| P3-16 | Security and regression review | Cross-workspace attacks, privacy lifecycle, Phase 2 regressions | All mandatory implementation tasks |
| P3-17 | Completion and handoff | Verified acceptance, updated docs, Phase 4 contracts | P3-16 |

Suggested execution order: reconcile and resolve prerequisites; implement a thin end-to-end review path on synthetic data; add robust allocation/relationship handling; extend evidence and rules; build reporting and export; harden security and run regression tests. Tax rules may remain draft while engineering tests proceed. Do not activate draft tax guidance for real customers.

## 3.21. Acceptance test matrix

Implement these tests against actual APIs, storage and permission mechanisms. Expected results are requirements, not completed test results.

| ID | Scenario | Expected outcome |
|---|---|---|
| B3-001 | Business software on personal card | Review candidate with explainable reasons |
| B3-002 | Personal purchase on business card | Review candidate, not automatic accusation or reclassification |
| B3-003 | Merchant used for personal and business purposes | No forced classification |
| B3-004 | Two businesses share a software vendor | Entity ambiguity remains visible |
| B3-005 | Confirm business purpose | Canonical bank facts unchanged; tax eligibility not automatically assigned |
| B3-006 | Reject business candidate | No inclusion in confirmed business expense total |
| B3-007 | Split $180 at 60/40 | Exact $108/$72 allocation |
| B3-008 | Split an indivisible cent | Deterministic rounding, conserved amount |
| B3-009 | Split across personal and two businesses | Exact sum and authorization for every destination |
| B3-010 | Allocation exceeds original amount | Atomic rejection |
| B3-011 | Unauthorized target business | Access denied, no side effects |
| B3-012 | Pending transaction becomes posted with a new amount | No duplicate; stale allocation requires review |
| B3-013 | Source transaction removed | Candidate and reporting projection invalidated |
| B3-014 | Partial refund of mixed expense | Correct net amount or explicit unresolved review |
| B3-015 | Personally paid expense reimbursed by business | Original expense counted once, reimbursement tracked separately |
| B3-016 | Partial or repeated reimbursements | No overlapping double allocation |
| B3-017 | Owner transfer with unknown purpose | Remains unresolved; not forced into revenue/expense |
| B3-018 | Credit card repayment | No new spending expense |
| B3-019 | Provider enrichment arrives after confirmation | User-confirmed purpose preserved |
| B3-020 | Same event delivered twice or out of order | No duplicate review or stale overwrite |
| B3-021 | User-defined vendor rule disabled | No new automatic rule applications |
| B3-022 | Rule applied to unrelated workspace | No cross-workspace effect |
| B3-023 | Rule backfill encounters confirmed classification | Confirmation preserved |
| B3-024 | Unsupported tax year/entity | Neutral guidance, no automatic eligibility |
| B3-025 | Draft rule exists in production configuration | Rule cannot activate |
| B3-026 | Receipt uploaded without permission | Access denied |
| B3-027 | Unsafe attachment or oversized file | Rejected or quarantined |
| B3-028 | Accountant accesses disclosed business allocation | Only allowed business fields visible |
| B3-029 | Accountant requests source personal balance/history | Access denied; no inference through aggregates |
| B3-030 | Permission revoked while export is generated | Delivery denied and artifact handled by lifecycle policy |
| B3-031 | Business export contains malicious merchant string | Spreadsheet formula injection prevented |
| B3-032 | Export for one business | Other business and personal-only records excluded |
| B3-033 | Candidate and confirmed reports | No overlap in additive totals |
| B3-034 | Stale or incomplete financial data | Readiness limitations displayed |
| B3-035 | Multi-currency expenses | Currency-separated totals or supported conversion |
| B3-036 | Delete source financial data | Dependent candidates, evidence, caches and exports handled |
| B3-037 | Two concurrent review actions | Revision conflict or serializable outcome |
| B3-038 | Candidate worker fails | Bank sync and Phase 2 reporting remain available |
| B3-039 | Unified view includes business expense paid personally | Economic expense counted once, cash ownership remains separate |
| B3-040 | Phase 0–2 regression suite | All mandatory existing tests pass; intentional changes documented |

Synthetic fixtures should extend existing personas: freelancer with mixed-use card; two separate LLCs; salaried user with side business; business owner with reimbursement; sole proprietor with partial refunds; household member without business permissions. Include unknown tax classification, duplicate transactions, missing receipts, stale data, and deliberately misleading merchant names. Store expected outcomes separately from detector inputs.

## 3.22. Architecture decisions and documentation

Create or update ADRs only where needed; use the next available identifiers rather than assuming prior ADR numbering. Candidate decisions include: expense purpose versus tax eligibility, allocation-level disclosure, review provenance and revisions, versioned tax guidance, receipt storage lifecycle, reimbursement relationship semantics, and reporting/export contracts.

Expected documentation (adapt paths to repository conventions):

```text
docs/phases/PHASE_03_BUSINESS_EXPENSE_INTELLIGENCE.md
docs/phases/PHASE_03_RECONCILIATION.md
docs/phases/PHASE_03_COMPLETION.md
docs/architecture/EXPENSE_INTELLIGENCE.md
docs/architecture/BUSINESS_REPORTING.md
docs/product/TAX_READINESS.md
docs/security/EXPENSE_EVIDENCE_AND_DISCLOSURE.md
```

Update OpenAPI, generated clients, migration docs, test instructions, and AGENTS.md only where new rules are needed. Maintain a concise changelog in this document: date, baseline SHA, section, reason, decision owner and test impact.

## 3.23. Definition of Done

### Engineering / Sandbox gate

- [ ] Phase 0–2 repository reconciliation completed and reviewed; specification updated with baseline SHA.
- [ ] All mandatory prerequisite gaps resolved or phase completion explicitly blocked.
- [ ] Personal, business and mixed-use detection works on authorized synthetic/sandbox data.
- [ ] Review queue supports explainable candidates, confirmations, rejections, splits and corrections.
- [ ] Confirmed decisions preserve bank facts and classification provenance.
- [ ] Financial amount, currency and allocation invariants are enforced.
- [ ] Refund, repayment, transfer and reimbursement semantics integrate with Phase 2 and avoid double counting.
- [ ] Business-purpose and payment-source reports are distinct, reconciled and traceable.
- [ ] User vendor rules are scoped, optional, reversible and cannot establish tax eligibility.
- [ ] Structured evidence/notes are supported; attachments either secured and tested or explicitly disabled.
- [ ] Tax readiness guidance is versioned; unsupported contexts and unapproved rules fail closed.
- [ ] Tax readiness outputs distinguish candidates, confirmed purpose, documentation and professional review.
- [ ] Business dashboards expose data coverage and actionable insights.
- [ ] Accountant-ready export supports correct entity scope, field permissions and safe CSV output.
- [ ] Cross-workspace authorization and consent revocation are tested, including background tasks and exports.
- [ ] Data deletion applies to derived records, evidence and export artifacts according to policy.
- [ ] Incremental processing, idempotency, retries and operational monitoring are verified.
- [ ] Synthetic fixtures and mandatory Phase 3 acceptance tests pass.
- [ ] Existing Phase 0–2 mandatory regression tests pass.
- [ ] Optional deferred features and external blockers are documented.
- [ ] Phase 4 handoff contains verified contracts and limitations.

### Production activation gate (in addition to engineering completion)

- [ ] Applicable provider terms and derived-data permissions verified.
- [ ] Tax-facing guidance, applicability and wording reviewed by a qualified US tax professional.
- [ ] Applicable legal, privacy and retention requirements reviewed.
- [ ] Production access controls, evidence/export storage and deletion security verified.
- [ ] Approved rule versions and feature flags configured; draft/unsupported rules disabled.
- [ ] Real-data validation conducted only under approved environment and authorization.

Engineering completion is evidence for Phase04 planning, not automatic execution
permission. Independent phase acceptance, current next-phase reconciliation/pack
and explicit execution authorization remain mandatory under AGENTS and the phase
transition policy, including synthetic/Sandbox work. Public production release is
separate; unresolved production gates retain disabled features and the Phase07 process.

## 3.24. Phase 4 and Phase 5 handoff

Deliver authorized internal contracts rather than exposing the underlying provider APIs. Phase 4 should consume confirmed business-purpose spending, separate payment-source cash flows, known recurring commitments, reimbursement review status, user-defined reserve targets where available, freshness and coverage. It must not treat unreviewed candidates as definite obligations or corporate cash as freely available personal cash.

Phase 5 may use scoped read tools such as `get_business_expense_summary`, `list_expense_review_candidates`, `explain_expense_candidate`, and `get_tax_readiness_gaps`. Names are illustrative; use actual service contracts. AI must distinguish facts from suggestions, explain uncertainty, never claim a deduction from merchant identity, and never change user classifications or access grants without explicit authorized confirmation. Do not duplicate calculation logic in the LLM.

Phase 6 may introduce optional engagement around reviewing transactions, improving documentation and keeping account usage consistent. Reward useful actions rather than the number or value of claimed deductions. Phase 7 must confirm legal, security and production requirements before real-user activation. Phase 8 may add accountant portals, accounting integrations or more advanced tax-related capabilities under separately approved scope.

## 3.25. Open decisions and change control

| Decision | Current baseline | Must be verified before implementation/release |
|---|---|---|
| Phase 2 completion | Not assumed | Actual code, tests and handoff |
| Storage and module names | Illustrative | Current schemas, migrations, ADRs |
| Tax jurisdiction | US federal guidance initially | Expert review, supported years/entities |
| Receipt uploads | Conditional | Storage security, provider and privacy terms |
| Professional review workflow | Export-first | Existing roles and disclosure implementation |
| Provider enrichment | Existing internal projection | Actual entitlements and derived-data rights |
| Candidate model | Rules first, no LLM dependency | Data availability and validation results |
| Accounting boundaries | No general ledger or tax filing | Any proposed expansion requires scope review |
| Effort and schedule | Uncommitted | Estimate after repository reconciliation |

This specification was drafted against `PROJECT_VISION.md`, `PHASE_00_FOUNDATION.md`, and `PHASE_01_FINANCIAL_DATA_FOUNDATION.md` as supplied for planning. No actual repository implementation or Phase 2 document was inspected. It therefore makes no claim that prior phases, provider integrations, tax rules or tests have been completed.

### Revision log

| Version | Date | Change |
|---|---|---|
| 0.1 | 2026-12-01 | Initial provisional Phase 3 design; mandatory reconciliation gate introduced |

### Expected outcome

At the end of Phase 3, Financial Copilot should help users understand the purpose of personal, business and mixed expenses, recognize potentially inappropriate account usage, preserve accurate financial attribution, and prepare better records for a qualified professional. It should provide this value without confusing expense recognition with tax deductibility or changing the original financial facts.

The essential continuity rule for this project is simple: **preserve the product intent, reconcile the design with actual implementation, and make every architectural change explicit, justified and testable.**

## CR-0001 approved amendment — 2026-12-02

Expense candidates, allocations, evidence files, exports, accountant grants and rule/review lineage must be tenant-consistent. A partner/admin role or business attribution grants no personal source access. Preserve pinned source/decision/rule versions and explicit field/purpose-limited disclosure. Reconcile against accepted predecessors; no new production or tax approval. Authority: [CR approval](../implementation/phase-00/CR-0001_APPROVAL.md) and [ADR-014](../decisions/ADR-014-tenancy.md). Future-phase execution remains unauthorized.
