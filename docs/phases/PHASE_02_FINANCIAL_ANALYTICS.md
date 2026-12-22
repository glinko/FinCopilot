# Phase 2 — Core Dashboard & Financial Analytics

**Project:** Financial Copilot — Unified Personal and Small Business Financial Intelligence  
**Version:** 0.5 — P2-01 accepted-predecessor reconciliation, 2026-12-08
**Status:** Current-source reconciliation in P2-01; step/phase authority remains explicit
**Target market:** United States  
**Dependencies:** Phase 0 — Product & Technical Foundation; Phase 1 — Financial Data Foundation  
**Next phase:** Phase 3 — Business Expense Intelligence & Tax Readiness  
**Suggested repository path:** `docs/phases/PHASE_02_FINANCIAL_ANALYTICS.md`

Current implementation inventory: [52 steps](../implementation/phase-02/README.md),
[schema-1 manifest](../implementation/phase-02/implementation.yaml) and
[provisional reconciliation](PHASE_02_RECONCILIATION.md). The maintainer requested
the same public checklist format as Phases00/01. P2-01 is explicitly assigned
after independent acceptance of Phase1/P1-26 at26c49d2; all later steps remain pending.
Visibility is not denominator/phase/pack acceptance or execution authorization.
MODERN and Quiltt MX/Finicity are included in this Phase02 plan; accepted Phase01
work is not reopened or expanded. Further Phase03 documentation work is deferred
until Phase02 development; its existing provisional document is retained.

> This specification preserves the product intent and engineering direction while preceding implementation may still be changing. It is not a frozen implementation contract. Proposed module names, schemas, routes, task dependencies, algorithms and thresholds must be reconciled against the actual repository and verified behavior before coding. The financial, privacy and security invariants are mandatory; deviations require an explicit reviewed decision, not silent weakening of requirements.

## 2.0. Mandatory pre-implementation reconciliation

### 2.0.1. Instructions for Codex and maintainers

Before writing implementation code:

1. Read `AGENTS.md`, `PROJECT_VISION.md`, the current Phase 0 and Phase 1 documents, completion reports, accepted ADRs, open issues and test results. Locate documents by contents if paths changed.
2. Inspect the current branch, working tree, commit SHA, package versions, application modules, migrations, API contracts, authorization and consent model, worker configuration, event catalog and frontend components. Preserve unrelated changes.
3. Run the existing required tests using synthetic data. Record the commands and results, including failures and unavailable dependencies. A feature mentioned in a specification is not evidence that it exists or works.
4. Trace an authorized financial record from account connection through normalized transactions, source revisions, classifications, allocations and internal events to existing UI/API consumers. Verify currency and balance semantics.
5. Identify implemented functionality that can be reused, partial functionality to extend, compatibility issues, missing prerequisites and unsafe behavior. Do not create duplicate data stores, taxonomies, financial-domain models, identity systems or financial-provider integrations.
6. Create `docs/phases/PHASE_02_RECONCILIATION.md`, record the baseline SHA and revise this specification and the issue/task dependency graph before implementation.
7. Obtain a maintainer decision for material changes in product scope, financial semantics, access boundaries, external processing, persistence or architecture. Routine naming and interface adaptations may be documented and applied without introducing a new architectural direction.

### 2.0.2. Reconciliation matrix

| Area | Design expectation | Actual behavior / evidence | Gap and action | Status |
|---|---|---|---|---|
| Workspace and account grants | Separate ownership, access and attribution | ADR-014/021/022; verified tenant transaction and resolve_scope; Owner source reads versus8-field recipient projection | Reuse source checks; P2-02 defines derived authority under ADR-025 | Reuse/adapt |
| Canonical transactions | Stable internal IDs and source revisions | finance/reconciliation and immutable transaction_versions; pending/posted corrections and explicit removals verified | Reuse; economic relationships belong to P2-04, not canonical identity merging | Reuse |
| Money and dates | Exact amounts, explicit signs, currencies and date semantics | Domain Money/SourceFacts and normalization; exact minor units and currency/exponent; date-only versus timestamp preserved | P2-03 pins metric/golden semantics; no FX or float | Reuse |
| Balance snapshots | Account-specific current/available semantics and freshness | P1-14 snapshots and P1-19 quality; null available stays unknown | P2-12 uses known available cash; LIQ-ADAPT-01 remains separate | Reuse/adapt |
| Categories and enrichment | Versioned mappings, preserved user decisions | P1-15/16 immutable enrichment and protected manual category/purpose decisions | Reuse; new analytics never overwrites confirmed interpretation | Reuse |
| Allocations | Exact reconciliation; explicit cross-workspace disclosure | Atomic signed allocation conservation; source ownership and grants independent | ADR-025 permits future derived projection totals only, not wider source reads | Reuse/adapt |
| Transfer candidates | Existing evidence and candidate lifecycle | attribution.candidates/review_transfer; proposals do not establish economic classification | P2-04/05/06 add economic relationship model, evidence and review states | Missing future slice |
| Pending, removed and duplicate records | Reconciled by Phase1 | P1-13 explicit correction/removal and confirmed identity links with stable source facts | Reuse; uncertain similarity never merges or proves deletion | Reuse |
| Data quality and history coverage | Readiness contract with warnings | data_quality.evaluate caps25 accounts/100 current headers; financial_history.page caps25; bounded_local_window | P2-13 adds generation-bound coverage proof; samples cannot establish completeness | Compatible adaptation |
| Events and workers | Reliable delivery and idempotency | P1-18 version1 reference-only envelopes, transactional outbox, actual broker crash/replay/revoke tests | P2-21 authorized re-read/invalidation; no default worker activation | Reuse/adapt |
| Consent, deletion and export | Scoped processing and lifecycle controls | P1-21 protected export/erasure and genuine restore; review activation off, repeated-erasure replay quarantined | P2-22 extends lifecycle to derived stores; preserve explicit unresolved stages | Reuse/adapt |
| Existing UI and API | Reusable transaction browser and workspace selector | P1-20 financial browser/BFF, P1-23 manual source, generated OpenAPI/client and CLASSIC shell | P2-15-20/26-27 add real analytics/shared CLASSIC-MODERN; no demo arrays | Reuse/adapt |
| Provider and derived-data rights | Permitted analytics and retention | Recorded synthetic Sandbox and minimal managed FinGoal fields; broad rights/commercial/live coverage remain unknown | P2-25/28-30 prove affected hosted capabilities separately; internal analytics makes no provider calls | Qualified follow-up |
| Sandbox completion | Phase1 mandatory gates evidenced | Maintainer accepted P1-26/Phase1 at26c49d2 with retained limits and load deferral; published b055940/0032 review/synthetic | Use accepted synthetic foundation; do not relabel as full hosted Sandbox/production readiness | Accepted scope |

The report must distinguish observed repository behavior from proposed changes. Record relevant file paths, test names, ADRs, migration revisions, impact, owner and verification procedure. For breaking changes include compatibility, migration/backfill and rollback plans. Identify which Phase 2 tasks can proceed independently of blockers.

**Reconciliation gate:** implementation may start only after the report, revised specification, scope decisions and task dependencies are recorded and reviewed. Missing mandatory Phase 1 functionality must be fixed as a targeted prerequisite, not concealed by a competing implementation. Synthetic-data work may proceed within an approved boundary. Never mark this phase complete while a mandatory dependency is unresolved.

### 2.0.3. Roadmap alignment and explicit scope decision

The maintainer resolved the baseline Safe to Spend placement question on
2026-12-08: baseline calculation in Phase 2, forecasts and scenarios in Phase 4.
[ADR-024](../decisions/ADR-024-phase-02-04-planning-boundary.md) records the accepted
scope decision and PROJECT_VISION is aligned. The staged boundary is:

- Phase 2: deterministic historical analytics, confirmed transfer/refund handling, recurring-pattern detection, user-confirmed obligations, a short-horizon conservative planning estimate and simple rule-based insights.
- Phase 3: advanced cross-account business expense discovery, evidence, reimbursements, tax readiness and accountant exports.
- Phase 4: predictive income/expense models, probabilistic cash-flow forecasts, scenario simulation, advanced bill prediction, business runway and Financial Digital Twin. Reuse the Phase 2 calculation contracts rather than build a second financial engine.
- Phase 5: AI explanation and conversational tool access; no LLM dependency for Phase 2.

Baseline placement is accepted; do not ask the resolved question again or silently
defer the whole estimate to Phase 4. The detailed calculation, recurrence,
eligibility, freshness and UI contracts remain subject to repository reconciliation.
This decision does not approve the full Phase 2 specification/pack, authorize
execution or change independent phase acceptance and deployment gates.


### Maintainer review decisions — 2026-12-08

[ADR-025](../decisions/ADR-025-phase-02-review-decisions.md) records all ten answers.
The [test matrix](../implementation/phase-02/TEST_ACCEPTANCE_MATRIX.md) assigns
concrete cases to all52 tasks. Household keeps existing authority in Phase02;
recipient totals use only current eight-field grants; deterministic-only source
links can auto-confirm; primary Safe to Spend excludes future income and requires
known available cash; preference is principal-wide; invitations use capture only;
membership deactivation/reactivation and protected manual operations enrollment
remain the Phase02 scope. Verified unsupported PLD-03 is a valid investigation
result, not a waiver of hosted route/security evidence. The
[delivery register](../implementation/FUTURE_ACCESS_AND_OPERATIONS_DELIVERY.md)
places targeted follow-ups in early Phase03/05/07/08 without creating new packs.

### Registration/management amendment — 2026-12-08

[ADR-026](../decisions/ADR-026-phase-02-registration-and-tenant-management.md)
keeps Phase01 unchanged and expands this draft to52 steps. P2-01–37 retain IDs;
P2-38–51 add L0/L1 registration and tenant management; closure is P2-52.
English [registration](../implementation/phase-02/TENANT_REGISTRATION_PLAN.md),
[mock delivery](../implementation/phase-02/REGISTRATION_MOCK_DELIVERY_PLAN.md) and
[platform management](../implementation/phase-02/TENANT_MANAGEMENT_PLAN.md)
plans supply concrete scopes and TR/TA/MR catalogues. Their old Phase01 placement
is not adopted. Scope/evidence levels are not silently converted into real delivery.

Phase02 supplies published brand/auth intent, explicit verified customer enrollment,
captured email/phone verification/recovery, isolated provider-specific broker flows,
platform tenant lifecycle/bootstrap, versioned publication and approved presets.
No customer finance follows from management authority, template or membership.
Global principal presentation preference remains authoritative. Phase03 early
MAIL/SMS/SOCIAL L2 stages prove actual delivery/providers; Phase07 owns controlled
release and production sender-domain transition. Full real five-method support
remains a parent-proposal obligation, not a claim of Phase02 mock completion.

## 2.1. Product objective and user experience

Phase 2 is the first substantial customer-facing intelligence release. It transforms normalized financial records into understandable, auditable answers about the user's current financial position and recent behavior.

The central question is **How am I doing financially, and what explains it?**

Primary outcomes:

- Understand current observed cash, liabilities, income, spending and cash movements without maintaining a spreadsheet.
- Know why spending changed and identify major categories, merchants and recurring charges.
- Distinguish money earned or spent from money moved between accounts, borrowed or repaid.
- See personal, household and each business context separately, with an authorized unified overview.
- Recognize upcoming commitments, possible subscription increases and potential short-term cash shortfalls using available evidence.
- Correct categories, resolve ambiguous movements and inspect the transactions supporting every material figure.
- Know when information is missing or outdated rather than receiving falsely precise conclusions.

The user should not have to understand our schema, data providers, accounting terminology or statistical methods to benefit. Progressive disclosure is required: a concise answer first, details and evidence on demand.

## 2.2. Scope and priorities

| Capability | Priority | Boundary |
|---|---|---|
| Financial metric definitions and exact calculations | Required | One authoritative analytics service |
| Personal, household, business, unified dashboards | Required | Respect ownership and disclosure boundaries |
| Spending composition, trends and comparisons | Required | Comparable periods and coverage warnings |
| Income and historical cash-flow analytics | Required | Distinct from business profit and taxable income |
| Transfer, card payment and refund reconciliation | Required | Preserve underlying facts and user review |
| Recurring payment and subscription detection | Required | Observed patterns, not guaranteed obligations |
| Review inbox and basic correction feedback | Required | Reuse Phase 1 classification/allocation UI |
| Data quality, freshness and evidence drill-down | Required | Unknown is never silently replaced with zero |
| Deterministic financial insights | Required | No LLM or financial product promotions |
| User-entered bills, income expectations and reserves | Required for planning estimate | Minimal planning inputs, not a full budgeting platform |
| Baseline Safe to Spend and business available-cash estimate | Phase 2 placement accepted by ADR-024; detailed contracts remain provisional | Short horizon, conservative, explainable |
| In-app upcoming payment calendar | Required | Candidate vs confirmed clearly labeled |
| Sankey, heatmap and advanced chart layouts | Optional | Core tables and charts first |
| Custom category budgets, goals, CSV summary export | Optional | Reuse existing permitted data controls |
| Automatic subscription cancellation or moving money | Excluded | Read-only banking |
| Tax deduction decisions, receipt OCR, full bookkeeping | Deferred | Phase 3 or later |
| ML forecasts, scenario simulations, AI chat, push marketing, XP | Deferred | Phases 4–6 |

Use Sandbox and synthetic data for this phase. Production access to real customer financial data remains gated by provider approvals, security and legal readiness. Do not add a new provider API or refresh bank data merely because the dashboard opens.

## 2.3. Dependencies and architectural contracts

Consume the authorized internal contracts established in Phase 0–1:

| Contract | Minimum verified inputs |
|---|---|
| Accounts / ownership | Canonical ID, account type, legal/declared ownership, usage, currency, connection |
| Authorization | Workspace memberships, account grants, explicit allocation disclosure, allowed purpose |
| Transactions | Canonical ID, revision, signed amount, currency, effective date, status, source |
| Economic classification | Income, expense, transfer, refund, financing, owner movements, unknown |
| Categorization | Internal category and mapping version, source, review status |
| Allocations | Signed allocation amounts, target context and revision, exact reconciliation |
| Balances | Current/available/limit semantics, as-of date, provider and freshness |
| Enrichment | Permitted merchant data, recurring hints, classification evidence |
| Readiness | Coverage, freshness, reconciliation and authorization issues |
| Events | Transaction/account/balance updates, classification changes, consent and deletion |
| Privacy | Retention, exports, revocation, scoped sharing and deletion |

An analytics read model is allowed, but it must be derived and rebuildable. Canonical records remain the source of bank facts; no shadow ledger may become an independent source of truth. Provider-enriched tags are evidence, not verified purpose or permission.

## 2.4. Logical architecture

```mermaid
flowchart TD
    A[Phase 1 canonical financial data] --> B[Authorized scope resolver]
    Q[Data quality and coverage] --> B
    B --> C[Economic activity and relationship resolver]
    C --> D[Financial metric engine]
    C --> R[Recurring pattern engine]
    R --> P[Planning inputs and commitments]
    D --> S[Conservative liquidity estimator]
    P --> S
    D --> I[Rule-based insight engine]
    R --> I
    S --> I
    D --> V[Analytics query service]
    I --> V
    P --> V
    S --> V
    V --> UI[Today, Understand, Review and Future preview]
    E[Domain events and outbox] --> W[Idempotent projection workers]
    W --> D
    W --> R
    W --> I
```

These are logical modules inside the existing modular monolith and background worker system, not a requirement to introduce microservices. PostgreSQL and existing financial repositories remain the initial data platform. Use SQL for aggregation where appropriate, and typed domain functions for exact arithmetic, relationship semantics and planning. Cache or materialize only where measured performance warrants it.

Do not place financial formulas in React components. Frontend renders server-calculated values, explanations and evidence. Client-side formatting must not silently convert large exact integers into imprecise numbers.

## 2.5. Financial semantics and invariants

### 2.5.1. Separate views of the same records

A bank transaction is a source observation. It is not necessarily an economic purchase, revenue, profit or a movement of available cash. Maintain distinct analytical dimensions:

| Dimension | Meaning |
|---|---|
| Source account cash movement | Observed movement on a particular account |
| Economic activity | Spending, income, refund, financing or transfer |
| Purpose allocation | Personal, household, specific business, unresolved |
| Ownership | Entity that owns or controls the underlying funds |
| Liquidity | Cash available within the permitted financial context |
| Liability movement | Debt increase, repayment or adjustment |
| Evidence and review status | Confirmed, inferred, unresolved or excluded with reason |

Phase 2 introduces two separate aggregation axes: **account-based** reporting (where money actually moved) and **purpose-based** reporting (what the activity was for). A business purchase paid with a personal card belongs to the personal source account's activity and to the attributed business spending report, if permitted and confirmed. It does not become a second purchase. Views must clearly label the selected axis. Never add the two axes together.

### 2.5.2. Required invariants

- Use minor units or exact decimal arithmetic per the accepted Phase 0 money contract; never use binary float for money calculations. Store rates/ratios with explicitly defined precision.
- Never aggregate different currencies into one number without an approved FX conversion methodology; initial USD-first UI may group other currencies separately.
- A canonical transaction or allocation is counted at most once within a metric's scope and basis.
- Posted spending is the default historical basis. Pending items are shown separately; removed/superseded records do not contribute to current aggregates.
- A pending authorization replaced by a posted transaction is not counted twice. No secondary identity engine should bypass Phase 1 reconciliation.
- Internal transfers do not create consolidated income or expense. Cross-entity transfers remain visible at entity level and are not automatically tax events or owner distributions.
- Credit card purchases count as economic expenses; card repayments are debt settlement, not another expense. Cash-based reports still include the payment when cash leaves a checking account.
- Loan proceeds are financing inflows, not ordinary income; principal payments are financing outflows, not operating expenses. Split principal/interest only when evidence supports it.
- A refund reduces the appropriate spending measure when reliably classified; it is not new earned income. Preserve the actual refund date and linked purchase when known.
- Unknown types, unconfirmed transfer candidates and unresolved allocations must remain visible; do not force ambiguous items into income or expense or silently omit their financial effect.
- User-confirmed decisions are preserved through enrichment updates unless the underlying revision invalidates them; then request review and preserve history.
- Access rights, attribution, legal ownership and spending availability are independent. An allocation does not grant access to the original personal account.
- Every aggregate must reconcile to the eligible records under its stated definition, period, scope, currency, revision and quality state.

### 2.5.3. Example: one purchase, two report perspectives

A $120 business purchase on a personal credit card, later paid from personal checking, yields $120 of business-attributed spending if confirmed, no new economic expense on repayment, and a $120 personal checking cash outflow on payment. It does not reduce business bank cash at purchase time. If the business reimburses the owner later, that is an additional cash movement and a relationship to review, not another $120 operating expense. Phase 3 adds full reimbursement workflow; Phase 2 preserves evidence and avoids premature classification.

## 2.6. Analytics scope, authorization and ownership

The 2026-12-08 [end-user context contract](../product/END_USER_ACCESS.md) consolidates
Personal, Household, Business and Unified data/actions/limits. Reconcile its
[PLAN-END-USER-001 mapping](../implementation/END_USER_ACCESS_PLAN.md) with existing
P2-01/02/15/16/17 and integration/privacy work before pack approval. This records
context boundaries, not new household sharing, recipient roles or execution
authorization. Current source APIs remain Owner/consent-bound; the narrow actual-
recipient ADR-021/022 path stays separate. Household relationship and business
attribution do not grant source access. Unified remains a computed same-tenant
authorized selection, with writes resolved to an exact permitted resource.

The future tenant-staff read path is explicitly authorized by
[ADR-027](../decisions/ADR-027-tenant-staff-analysis-access.md) and section 2.15.6;
admin role covers eligible own-tenant account/transaction scope under customer
agreement and source rights. This does not widen the current Owner or narrow
recipient resolver, nor change accepted P2-02 evidence.

### 2.6.1. Scope contract

Illustrative internal request:

```json
{
  "view": "business",
  "workspace_ids": ["ws_business_a"],
  "basis": "economic_purpose",
  "period": {"start": "2026-11-01", "end_exclusive": "2026-12-01"},
  "timezone": "America/New_York",
  "currency": "USD",
  "include_pending": false
}
```

The server must resolve the requested scope against current identity, membership, grants, disclosure permissions and processing purposes. A user-provided workspace or account ID is not authorization. Use an explicit authorized-scope object for repository queries and worker tasks. Unauthorized IDs are rejected or handled according to the established API policy; never leak their existence or aggregates.

### 2.6.2. Modes and aggregation policies

| Mode | Allowed output | Prohibited inference |
|---|---|---|
| Personal | Authorized personal cash, debt, spending, obligations | Business cash is available to the individual |
| Household | Joint and explicitly shared items, counted once | Each member can see every private account |
| Business | Entity cash, revenue-like inflows, operating outflows, confirmed allocations | Bank movements establish accounting profit or deductible expenses |
| Unified | Authorized side-by-side views and de-duplicated observed totals | Consolidated cash can be freely spent across entities |

Joint accounts must not be duplicated when two members have separately authorized
access under an approved sharing/identity contract; this requirement does not
implement general household sharing. Do not combine private account balances
into business or household views merely because a transaction is shared. A scoped
business disclosure shows only its explicitly approved fields. The current
[ADR-021](../decisions/ADR-021-limited-business-projection.md)/[ADR-022](../decisions/ADR-022-business-projection-read-surface.md)
recipient projection is exactly id, business_id, amount_minor, currency,
currency_exponent, date, merchant and purpose=business; category, source account,
full source amount, personal remainder, balances and notes are excluded. Expanded
fields or analytical inclusion need a separate reviewed scope/provenance contract.

In unified reports, preserve entity-level cash movements and identify cross-context flows. A transfer eliminated from consolidated economic metrics may still be present in both entities' liquidity reports. If only one side is visible, do not retrieve or reveal the other side without authorization. Use an unresolved or known-external label based on permitted evidence.

## 2.7. Transfer, card payment and refund matching

### 2.7.1. Purpose

Phase 1 provides candidates and canonical transaction reconciliation. Phase 2 extends this into economic relationship resolution. It must not repeat Phase 1 identity matching or mutate bank facts.

```mermaid
flowchart TD
    A[Canonical posted transactions] --> B[Candidate generation within authorized scope]
    B --> C[Evidence and constraints]
    C --> D{Sufficient verified evidence?}
    D -->|Yes| E[Confirmed economic relationship]
    D -->|No| F[Review candidate]
    F --> G[User confirms or rejects]
    E --> H[Metric contribution policy]
    G --> H
    H --> I[Rebuild affected reports]
    J[Source revision changes] --> K[Revalidate links]
    K --> C
```

### 2.7.2. Candidate generation and evidence

- Start with existing provider classifications, explicit relationship IDs and Phase 1 transfer candidates where available.
- Restrict candidate generation to authorized records. Matching amount, opposite sign, currency, compatible account types, a configurable date window and transfer descriptions are evidence, not proof.
- Use indexed searches by scope, currency, amount and date; avoid a quadratic all-history scan.
- Default matching window may be three business days for evaluation, but settlement behavior must be tested and the window configurable. Longer delays, weekends and fees may require review.
- Do not auto-match equal amounts alone; multiple plausible counterparties, partial transfers, fees and cross-currency movements remain review candidates unless explicit evidence supports a more complex relation.
- Establish and validate precision on labeled synthetic fixtures before enabling any automatic confirmation. Initially permit auto-confirmation only for deterministic verified relationships; heuristic scores rank candidates for review.
- Preserve rejected matches to prevent repetitive suggestions unless relevant source facts change.

### 2.7.3. Relationship model (adapt existing tables)

```text
financial_relationship
    id, type, status, revision
    source_transaction_id, source_revision
    target_transaction_id, target_revision (nullable)
    matched_amount_minor, currency
    evidence_codes, method_version
    confirmed_by, confirmed_at
    created_at, updated_at
```

Relationship types may include `internal_transfer`, `credit_card_payment`, `refund`, `reversal`, `financing`, `owner_transfer_candidate`, `reimbursement_candidate`. Use existing Phase 1 enums where applicable. Statuses: `candidate`, `confirmed`, `rejected`, `invalidated`, `needs_review`. Never allow a confirmed relationship to consume the same amount twice. Multiple partial refunds may link to one purchase, but their cumulative matched value cannot exceed the supported original purchase amount without explicit adjustment evidence. One-to-many transfers are optional; do not force them into a one-to-one model.

Store provenance, confirmation authority and current revisions. When a linked record changes or is removed, atomically invalidate affected derived contributions, re-evaluate evidence and request review if needed. Preserve confirmed classification only if still valid. No deletion of genuine source records to simplify reports.

### 2.7.4. Reporting policy

| Activity | Economic income | Economic spending | Account cash movement |
|---|---|---|---|
| Salary received | Include | No | Include |
| Purchase from checking | No | Include | Include |
| Purchase on credit card | No | Include | No checking cash movement |
| Confirmed internal cash transfer | No | No | Both cash sides; net zero in combined cash scope |
| Card repayment | No | No | Cash outflow on paying account; liability decreases |
| Loan proceeds | No, show financing | No | Inflow |
| Loan principal repayment | No | No, show financing | Outflow |
| Documented interest/fees | No | Include according to classification | As observed |
| Confirmed purchase refund | No | Offset spending | As observed |
| Uncertain transfer / income / financing | Unresolved bucket | Unresolved bucket | As observed |

A card payment may be recognized as settlement from reliable one-sided evidence, but the missing counterparty must not be fabricated. The UI must distinguish economic activity from literal bank postings. If payment type or direction remains unresolved, keep it in an unresolved bucket and qualify affected totals.

## 2.8. Financial metric catalog

All public metrics must have a stable ID, versioned definition, inputs, exclusions, scope, currency, date basis, data quality rules, formatting and evidence query. Store these definitions in `docs/architecture/FINANCIAL_METRIC_CATALOG.md` and a tested domain registry.

| Metric ID | Definition / treatment |
|---|---|
| `observed_cash_current` | Sum latest valid current balances of unique cash asset accounts, grouped by currency and owner |
| `observed_cash_available` | Sum reported available cash where semantics and coverage are known; no credit capacity |
| `observed_liabilities` | Outstanding debt for known debt accounts, normalized to positive obligation amounts |
| `observed_net_position` | Known assets less known liabilities only, with coverage; not full net worth |
| `economic_income` | Recognized posted earned/operating income plus separately labeled other income per policy |
| `gross_spending` | Recognized posted expense amounts before refunds, positive display magnitude |
| `spending_refunds` | Recognized purchase refunds within the report period, positive magnitude |
| `net_spending` | Gross spending less refunds; can be negative in a period |
| `economic_surplus` | Economic income minus net spending; not accounting profit or cash retained |
| `cash_inflows` | Observed increases in cash asset accounts; financing and transfers included by basis |
| `cash_outflows` | Observed decreases in cash asset accounts; positive display magnitude |
| `net_cash_movement` | Cash inflows minus cash outflows for the selected scope |
| `financing_inflows` / `financing_outflows` | Recognized loan proceeds and financing flows, separately reported |
| `cross_context_transfers` | Authorized flows between financial contexts, separately labeled |
| `unresolved_activity` | Signed or direction-separated amount and count not yet classified |
| `pending_activity` | Active pending records only, separate from posted totals |
| `recurring_commitments` | Confirmed and inferred recurring occurrences shown separately |
| `safe_to_spend_estimate` | Conservative short-horizon personal liquidity estimate (2.13) |
| `business_unallocated_cash` | Context-specific short-horizon operating cash estimate, not distributable cash |

Do not call a business cash surplus profit. A savings rate may be optional only after defining income and expense coverage, denominator and treatment of transfers, debt and refunds. Return undefined when the denominator is zero or not meaningful. Never compare percentages with a zero baseline as infinite growth; show absolute change and a clear label.

### 2.8.1. Time and period semantics

Use half-open date ranges `[start, end_exclusive)` in the workspace reporting timezone. A provider's date-only field stays a date; never reinterpret it as midnight UTC and shift it into another day. Timestamp-based events use the established conversion policy. Document selected effective-date precedence for pending, posted and manual records. Support month-to-date, previous month, last 7/30 days and custom dates. Compare equal elapsed periods for month-to-date (e.g. Nov 1–15 vs Oct 1–15); disclose different calendar lengths when comparing full months. Snapshot balances use their own as-of timestamps, not transaction-date filters. Avoid implying synchronized balances across accounts with different as-of times.

### 2.8.2. Example metric response

```json
{
  "metric_id": "net_spending",
  "definition_version": "1",
  "value_minor": "342000",
  "currency": "USD",
  "currency_exponent": 2,
  "basis": "economic_purpose",
  "status": "ready_with_warnings",
  "period": {"start": "2026-11-01", "end_exclusive": "2026-12-01"},
  "generated_at": "2026-12-01T15:00:00Z",
  "coverage": {"status": "partial", "authorized_accounts": 3, "included_accounts": 2},
  "warnings": ["One authorized account lacks complete history"],
  "data_revision": "opaque_revision",
  "evidence_ref": "scoped_opaque_reference"
}
```

All examples are internal proposals, not existing API contracts. Choose string-encoded minor units if required by the existing API precision policy. Evidence references must be resolved with current authorization, not bearer access by possession alone. If reports change between aggregate and drill-down, show revision change and offer refreshed results; never pretend the evidence corresponds to an older total.

## 2.9. Spending analytics and visualizations

### 2.9.1. Spending breakdown

Support category/subcategory totals, merchant-level totals, purchase frequency, typical transaction amount, daily/weekly/monthly trends and personal/business allocation filters. For each group return gross spend, refunds, net spend, count and coverage. Unknown categories and unresolved purposes remain explicit buckets. Category group counts should not be summed as unique transactions when a transaction is split; provide unique transaction counts and allocation counts separately.

Example (synthetic, no refunds):

| Category | Amount | Share |
|---|---:|---:|
| Housing | $1,710 | 38% |
| Food | $810 | 18% |
| Transport | $675 | 15% |
| Shopping | $540 | 12% |
| Bills | $450 | 10% |
| Other | $315 | 7% |
| **Total** | **$4,500** | **100%** |

Use a donut only for nonnegative composition with a meaningful denominator, such as gross spending. If net categories are negative due to refunds, prefer diverging bars or a table. Explicitly label the chosen metric. Rounding of displayed percentages must not change the underlying amounts.

### 2.9.2. Comparisons and explanations

For each comparable period compute current and previous amounts, absolute change, relative change when defined, count change and major merchant/category contributors. Decompose the change using stable IDs and the same classification policy. Separate newly connected accounts, missing history, category corrections and one-off purchases from genuine changes in observed spending. Do not claim spending decreased if fewer accounts were connected or history is incomplete. A comparison can be shown as partial with an explicit scope and no definitive trend conclusion.

Example: net food delivery spending rose from $295 to $460 (+$165, +55.9%). The explanation must link the two evidence sets and specify the periods. Do not infer emotional state, medical condition or intent from spending patterns.

### 2.9.3. Required charts

| Visualization | Required functionality |
|---|---|
| Category donut or bar | Select category, drill down, accessible table |
| Period spending bars | Compare equivalent periods, show partial coverage |
| Income versus spending | Separate financing and unresolved items |
| Cash-flow history line/bar | Observed cash movement; distinguish balance snapshots |
| Merchant ranking | Amount, frequency, date range, evidence |
| Business cash flow waterfall/table | Operating, financing, transfers, unresolved flows |
| Upcoming commitments calendar/list | Confirmed and inferred occurrences differentiated |

Sankey diagrams, weekday heatmaps and advanced patterns are optional. A Sankey should show an explicit source and destination accounting basis with reconciled totals; do not pretend all spending was funded by that month's income if debt or opening balances contribute. All charts need keyboard access, textual summaries, currency labels, non-color-only legends and responsive layout.

## 2.10. Income, cash flow and business analytics

### 2.10.1. Income analysis

Recognize salary/payroll, contractor income, business receipts, other confirmed income and unknown inflows as separate categories. Exclude transfers, refunds and loan proceeds from earned income. An incoming P2P payment or cash deposit is not automatically revenue. Provide income sources, frequency, historical range, variance and observed payment dates. Irregular income is explicitly flagged; a past deposit is not a promise of future income.

### 2.10.2. Historical cash flow

Cash flow measures changes to cash asset accounts. Credit card and loan balances are obligations, not spendable cash. Transfers between included cash accounts cancel in net movement but remain traceable. Transfers to accounts outside the scope remain real movements for that scope. A balance chart uses actual balance snapshots and displays gaps rather than inventing daily balances. If reconstructing historical balances is later supported, label derived estimates and reconcile against known anchors; this is not required in Phase 2.

Show opening and closing observed cash when comparable snapshots exist. A mismatch between snapshot delta and observed net cash movement becomes a reconciliation warning, not a synthetic balancing transaction. Explain differences that may result from pending items, incomplete coverage, account changes or timing without assuming the cause.

### 2.10.3. Business workspace dashboard

Show available business cash by currency, observed receipts, operating outflows, financing flows, cross-entity movements, known liabilities, upcoming commitments and confirmed business-attributed purchases paid from other accounts. Keep account-basis cash movement separate from economic-purpose spending. Use a cash-based analytics label; do not present P&L, GAAP statements, taxable income, payroll calculations or accrued receivables from incomplete bank data.

Illustrative business cash summary:

| Item | Amount |
|---|---:|
| Available business cash | $12,400 |
| Known upcoming operating commitments | $5,100 |
| User-designated tax reserve | $2,200 |
| Minimum additional operating buffer | $2,000 |
| Estimated unallocated cash (assuming no overlap or intervening inflows) | $3,100 |

The reserve is user-designated, not a calculated tax obligation. The resulting amount is not automatically available for owner withdrawal. If reserves overlap or are already excluded from available cash, count them only once.

### 2.10.4. Unified view example

```mermaid
flowchart LR
    P[Personal cash: $5,850] --> U[Authorized observed cash: $18,250]
    B[Business cash: $12,400] --> U
    P --> S[Personal planning estimate]
    B --> O[Business operating cash estimate]
```

Present personal and business liquidity side by side; do not create a combined spendable balance. Show the sum only if currencies, account identity, authorization and ownership labels are valid. A consolidated total is informational, not permission to move money or net out legal entity obligations.

## 2.11. Recurring payment and income detection

### 2.11.1. Objective

Identify recurring patterns in the existing normalized data: subscriptions, rent, utilities, insurance, installments, payroll and recurring client payments. Provide a useful inventory and upcoming payment calendar without treating a statistical pattern as a contractual obligation.

Use permitted recurring indicators already received in Phase 1 as additional evidence. Do not make new direct provider requests. Reuse a verified provider-supplied recurring series if present, but validate scope, identity, current status and classification before including it in a report.

### 2.11.2. Detection pipeline

```mermaid
flowchart TD
    A[Posted eligible transactions] --> B[Merchant and counterparty grouping]
    B --> C[Exclude or isolate transfers and refunds]
    C --> D[Candidate cadence and amount analysis]
    D --> E[Evidence and coverage evaluation]
    E --> F[Recurring series candidate]
    F --> G[User confirmation or correction]
    G --> H[Calendar and planning inputs]
    I[New transactions or corrections] --> E
```

Initial deterministic approach:

1. Group by authorized financial context, currency, direction, normalized merchant/counterparty and compatible account/source history. Do not group unrelated customers or businesses.
2. Select eligible posted transactions. Exclude duplicate and superseded records, and isolate repayment or transfer streams from expense subscriptions. A recurring card payment may be a real cash commitment, but is not a subscription expense.
3. Evaluate weekly, biweekly, semimonthly, monthly, quarterly and annual cadences using date gaps and calendar alignment. Semimonthly payments are not biweekly payments. Account for month-end and weekend shifts.
4. Estimate typical amount, amount variation, most recent occurrence and next expected date range from observed data. Prefer robust medians and date tolerances; distinguish fixed and variable payments.
5. Require enough observations and relevant coverage. Start with three compatible observations for ordinary inferred recurring series; two observations or a provider hint may create a low-evidence candidate. Annual recurrence often needs longer history than available and must remain tentative unless user-confirmed.
6. Evaluate ambiguity: duplicate merchants, same-day purchases, separate subscriptions under one merchant, price changes and payment-method migration. Do not merge distinct subscriptions automatically.
7. Persist candidate evidence, cadence, status and methodology version. Rank candidates for review and expose uncertainty rather than uncalibrated probabilities.
8. Re-evaluate on meaningful transaction changes and at a controlled scheduled cadence. Keep manual confirmations, exclusions and corrections unless underlying evidence becomes incompatible; then flag for review.

### 2.11.3. Data contract

```json
{
  "series_id": "series_001",
  "workspace_id": "ws_personal",
  "kind": "subscription_candidate",
  "direction": "outflow",
  "merchant_id": "merchant_001",
  "currency": "USD",
  "cadence": "monthly",
  "typical_amount_minor": 1599,
  "amount_range_minor": {"min": 1299, "max": 1599},
  "next_expected_date_range": {"from": "2026-12-10", "to": "2026-12-13"},
  "observations": 5,
  "evidence_level": "moderate",
  "status": "inferred",
  "method_version": "1",
  "last_observed_date": "2026-11-11"
}
```

Proposed series states: `inferred`, `confirmed`, `paused`, `dismissed`, `possibly_inactive`, `ended`, `needs_review`. Separate detection confidence from confirmation status. A missing payment is not proof of cancellation. Mark a series potentially inactive only when coverage and elapsed time support it; do not represent it as canceled without evidence or user confirmation.

### 2.11.4. Recurring payment UI

| Merchant | Observed frequency | Typical amount | Next expected | Status |
|---|---|---:|---|---|
| Internet service | Monthly | $75 | Dec 8–10 | Confirmed |
| Streaming service | Monthly | $15.99 | Dec 10–13 | Inferred |
| Electric utility | Monthly | $142 | Dec 15–20 | Variable estimate |
| Car insurance | Monthly | $185 | Dec 4 | User-confirmed |

The screen shows total monthly equivalent for comparable active expense series only, while excluding transfers and financing settlement from subscription totals. Annualized costs use the correct cadence (weekly x 52, biweekly x 26, semimonthly x 24, monthly x 12; disclose approximation and variable amount assumptions). A monthly equivalent is not a statement of actual historical spending. Show observed spend separately.

Support confirm, edit, dismiss, set expected date/amount, mark ended and inspect evidence. Do not cancel subscriptions or contact merchants on the user's behalf.

## 2.12. Planning inputs and upcoming commitments

The baseline planning feature needs explicit, limited inputs that cannot reliably be derived from bank data alone. Do not require users to complete a long questionnaire before showing historical analytics. Request only missing inputs necessary for the selected estimate.

### 2.12.1. Planning context

| Input | Meaning |
|---|---|
| Planning horizon | User-selected end date, initially up to 30 days |
| Eligible cash accounts | Authorized cash assets available to this specific owner/context |
| Protected reserve | User-specified minimum balance or incremental reserve, with explicit semantics |
| Known commitments | Bills, essential expenses, debt payments and other required outflows |
| Expected income | User-confirmed amount and date; not guaranteed |
| Reserve purpose | Emergency, operating, tax, goal or other user-designated reserve |
| Recurring candidate | Inferred future item, not automatically a confirmed commitment |
| Coverage attestation | User confirms or flags missing accounts, bills and expected spending |

Use the existing settings, recurring series and financial goal models where available. Distinguish a minimum balance floor from cash already set aside or excluded. Prevent duplicate reserve deductions. A minimum operating buffer should not be combined with an emergency reserve belonging to a different entity.

### 2.12.2. Commitment and settlement handling

A future occurrence must have its own stable ID, expected date or date range, amount or range, currency, context, origin, confirmation status, source revision and settlement relationship. A user-confirmed occurrence is not a guarantee of bank settlement. When a matching posted or pending item arrives, reconcile the occurrence so it is not counted again. When the payment amount changes, flag the mismatch. Allow user override and preserve audit history.

Credit card payments need particular care: spending analytics recognizes the purchases; cash planning recognizes the actual expected cash payment. Do not deduct both purchases and the scheduled statement payment from current cash unless each represents a distinct future cash obligation. A card's current debt, available credit and statement payment are not interchangeable. If due dates or required payment amounts are unavailable, request user confirmation; never guess a minimum payment as fact.

### 2.12.3. Calendar requirements

Display observed, confirmed upcoming, inferred upcoming, overdue/unmatched and settled occurrences distinctly. Date ranges are shown as ranges; unknown dates are not fabricated. Include a list view and accessible details. Clicking an occurrence opens its source, assumptions and review actions. No external push notification is necessary in Phase 2; in-app warnings are sufficient.

## 2.13. Baseline Safe to Spend and operating liquidity estimate

### 2.13.1. Product boundary

The estimate answers: **Based on the cash and commitments currently known, how much discretionary cash could be allocated now without crossing the selected reserve floor during the planning horizon?**

This is deterministic planning support, not a guarantee, credit decision, investment recommendation or complete financial forecast. Do not infer an individual's ability to spend from business cash, credit limits, future business revenue or incomplete account coverage. Use an explicit planning context and clearly expose assumptions. Phase 4 extends this contract with uncertainty scenarios, statistical forecasting, business runway and what-if analysis.

### 2.13.2. Starting cash and pending transactions

Use eligible authorized cash with reliable known available-balance semantics and
age. Current cash alone is not a Phase02 fallback. Unknown/unreliable available
cash withholds the estimate while observed balances/history remain accessible.
Reliable available zero is known zero. Pending holds already reflected in available
cash are not deducted twice. LIQ-ADAPT-01 is a separately reviewed future per-source
adaptation after actual timing/hold evidence; no generic conservative guess.
Exclude credit capacity, inaccessible assets, restricted funds and other entities' balances.

Starting cash must not include unconfirmed inflows. A pending credit is not available cash until supported by the balance semantics or confirmed settlement.

### 2.13.3. Time-ordered calculation

For each currency and eligible context:

```text
B0 = eligible starting cash after valid non-overlapping adjustments
Primary B(t) = B0 - required outflows through t
Conditional B(t) = B0 + separately selected user-confirmed future inflows through t - required outflows through t
R(t) = protected minimum reserve at t (not already excluded from B0)
H(t) = B(t) - R(t)
minimum_headroom = min(H(t)) over the initial time and all event boundaries
safe_to_spend = max(0, minimum_headroom)
shortfall = max(0, -minimum_headroom)
```

A proposed immediate cash purchase decreases headroom at every subsequent event boundary. Therefore the minimum headroom, not merely the end-of-horizon balance, determines the conservative estimate. Use precise event ordering when available. For obligations and uncertain income on the same day, evaluate outflows first unless reliable timing establishes otherwise. For date ranges use conservative timing (earliest required outflow, latest eligible inflow). The primary calculation excludes all future inflows, including user-confirmed expected income. An optional separately labeled conditional calculation may include user-confirmed expected income with explicit dated assumptions; it never replaces the primary result. A future paycheck must not cover an earlier shortfall in the calculation.

Required outflows include known obligations, estimated essential spending supplied or confirmed by the user, and debt cash payments. Model commitments already reflected in starting cash only once. Include no future event after the horizon. If horizon is invalid, inputs conflict or necessary information is unavailable, return a structured `not_ready` state rather than a fabricated number.

Illustrative pseudocode (adapt to the approved money and time types):

```python
def estimate_liquidity(starting_cash, reserve_floor, events):
    # Primary events exclude every future inflow. A separate conditional call
    # uses its explicitly selected confirmed-income events and assumptions.
    balance = starting_cash
    min_headroom = balance - reserve_floor
    for event in order_conservatively(events):
        if event.is_already_reflected:
            continue
        balance += event.signed_cash_amount
        min_headroom = min(min_headroom, balance - reserve_floor)
    return {
        "unallocated_minor": max(0, min_headroom),
        "shortfall_minor": max(0, -min_headroom),
        "ending_cash_minor": balance,
    }
```

The actual implementation must additionally validate scope, money/currency, consent, freshness, planning coverage, event identity, reserve overlap, revisions and time-dependent floors if supported. Pseudocode is a mathematical illustration, not a complete production implementation.

### 2.13.4. Examples and test vectors

**Example A — no expected income before next payday.** Available cash $2,850, known upcoming commitments $1,608, additional reserve $500, 11 days remaining. Minimum headroom is $742, assuming commitments and reserve are non-overlapping and essential spending is covered by the specified commitments. Optional daily allowance is $67.45, rounded down in cents so total allocation does not exceed $742. The daily average is not a guarantee that any individual daily purchase is affordable.

**Example B — early cash shortfall hidden by the ending balance.** Starting cash $500, reserve $100, a bill of $600 tomorrow and a confirmed expected paycheck of $1,000 in three days. After the bill the balance is -$100, reserve headroom is -$200, and the separately labeled conditional ending balance with the expected paycheck is $900. The primary no-future-income ending balance is -$100. Safe to Spend is $0, shortfall against the reserve floor is $200, and the nominal cash shortfall is $100. Do not call the reserve shortfall an overdraft.

**Example C — mixed finances.** Personal cash $500, business cash $12,000. Only the eligible personal $500 can enter the personal estimate, regardless of unified cash totals. A possible owner distribution is not included without a user-confirmed lawful transfer assumption; Phase 2 does not recommend or execute the distribution.

**Example D — pending already reflected.** Current cash $1,000, available cash $900, pending debit $100 already included in available cash. Starting cash is $900, not $800. If provider timing is unknown, record the ambiguity and apply the readiness policy.

### 2.13.5. Readiness and response

| Status | Behavior |
|---|---|
| Ready | Show estimate, horizon, reserve, assumptions and data as-of time |
| Ready with warnings | Show clearly conditional estimate only if warnings do not invalidate the core inputs |
| Not ready | Withhold the estimate and request specific missing information or reconnection |
| Unknown | Show available observed cash separately; never show it as safe-to-spend |

Critical blockers include revoked grants, materially stale or unknown balances, unsupported currency/balance semantics, unresolved duplicate cash accounts, missing known near-term obligations or invalid planning context. Starting freshness thresholds should be configurable and justified in reconciliation; use Phase 1 quality contracts rather than a separate global freshness rule. Partial historical coverage alone does not invalidate a user-confirmed short-horizon plan, but uncertainty about obligations must remain visible.

Response fields include scope, currency, horizon, estimate, shortfall, minimum cash balance, minimum headroom date, included commitments, excluded accounts, pending adjustment policy, reserve treatment, income assumptions, no-future-income result, freshness, readiness and evidence refs. If estimate is withheld, value is `null`, not zero. Zero is a valid computed result.

### 2.13.6. UI example

```text
TODAY / PERSONAL
Estimated available to spend until Dec 12: $742
Known cash:                               $2,850
Known required payments:                  $1,608
Protected reserve:                          $500
Next expected income:              Not included
Balance last updated:                     3h ago
[See assumptions] [Review commitments]
```

Business uses analogous wording: **Estimated unallocated operating cash**. No personal/business combined Safe to Spend. The business amount is not an accounting profit figure or an assurance that money is distributable.

## 2.14. Deterministic Financial Insight Engine

### 2.14.1. Objective

Create a rule-based, explainable insight layer that can later be consumed by the AI Copilot. An insight is a supported observation with relevant context and an optional low-risk next action, not a generic recommendation or a judgment of the user's behavior.

| Rule | Required evidence | Example output |
|---|---|---|
| Category spend increase | Comparable periods, sufficient coverage, meaningful absolute and relative change | Food delivery spending rose by $165 |
| Merchant price increase | Comparable recurring series and amount history | Internet payment increased by $15 |
| Recurring payment discovered | Recurrence candidate with adequate evidence | This payment may recur monthly |
| Upcoming confirmed commitment | User-confirmed occurrence or supported due date | Insurance is expected in three days |
| Potential cash shortfall | Ready planning estimate, dated minimum headroom | Known bills may exceed available cash before payday |
| Unusual transaction | Adequate comparable history and robust baseline | This purchase is larger than typical in this category |
| Income pattern changed | Relevant income stream and coverage | A usual payment has not appeared yet; it may be delayed |
| Unresolved money movement | Transfer candidate or ambiguous flow | Review this transfer to improve your reports |
| Account usage mismatch | Existing Phase 1 flag or user-confirmed purpose | Review a possible business purchase on a personal card |
| Data stale or partial | Current readiness issue | Recent purchases may be missing |

Account usage mismatch is a lightweight review prompt, not the advanced candidate classifier or tax-readiness engine from Phase 3. Use neutral wording, avoid guilt and avoid sensitive inferences. Do not describe an unusual transaction as fraud; direct the user to verify it with their bank if concerned. Do not infer that a missing paycheck was lost, or that a price change is necessarily a permanent contract change.

### 2.14.2. Rule contract and evidence

```json
{
  "insight_id": "insight_001",
  "rule_id": "recurring_price_increase",
  "rule_version": "1",
  "scope_id": "ws_personal",
  "status": "active",
  "priority": "informational",
  "title_key": "recurring_price_increase.title",
  "facts": {"old_amount_minor": 6000, "new_amount_minor": 7500, "currency": "USD"},
  "evidence_refs": ["scoped_ref_1", "scoped_ref_2"],
  "data_revision": "opaque_revision",
  "created_at": "2026-12-01T15:00:00Z",
  "expires_at": null
}
```

Templates localize messages and interpolate verified facts. Rule thresholds are versioned configuration with labeled synthetic tests. Start conservatively (e.g. category increase exceeding both a configured absolute and relative threshold), tune against representative cohorts and do not treat thresholds as universal financial advice. Evidence queries must be authorized at generation and delivery time. Rule execution must not require sending transactions to an LLM.

### 2.14.3. Lifecycle and relevance

Deduplicate by rule, scope, relevant source IDs and comparison period. Update or resolve stale insights when evidence changes; do not repeatedly show the same dismissed suggestion without meaningful new facts. Provide dismissal, snooze (optional), helpful/not helpful and review actions. Cap the daily dashboard list at a small number of meaningful items, prioritize data integrity and possible cash shortfalls over discretionary-spending commentary. Users can inspect the full list. Sensitive insight content must not appear in unauthenticated notifications or shared workspaces without permission.

Measure insight precision, evidence consistency and usefulness before adding engagement mechanisms. Do not optimize for user anxiety, app time, more alerts or lower essential spending.

## 2.15. Dashboard and user flows

The maintainer accepted [DESIGN-DASHBOARDS-2026-12-08](../design/mockups/README.md)
as the English overview reference; [open the standalone preview](../design/mockups/role-dashboards.html).
Use its Personal/Household/Business/Unified examples and separate tenant/system
administration views during reconciliation and existing EUSR/TADM/SADM task
mapping. Preserve the exact limited-recipient screen and all role/coverage/action
boundaries. Local review selectors and simulated mutations are not production
authorization logic. This design acceptance does not approve the Phase 2 pack,
alter task counts or enable unimplemented capabilities.

### 2.15.1. Today

The first screen prioritizes context and clarity: workspace selector, data freshness, key cash/expense metrics, optional planning estimate, upcoming commitments and a short list of actionable insights. A user without linked accounts should see an informative empty state and demo option, not zero-valued financial health metrics.

Illustrative layout:

```text
Financial Copilot                       [Personal v]
Last update: 3 hours ago                 [Accounts]

Available cash              $2,850
Estimated safe to spend       $742  [How calculated]
Upcoming obligations        $1,608
Protected reserve             $500

Income and spending (selected period)    [Details]
Upcoming: car insurance $185              [Calendar]
Insight: Internet bill increased $15     [Evidence]

Today | Understand | Review | Future | Accounts
```

Business Today replaces personal spending allowance with observed business cash and optional unallocated operating cash, shows receipts, operating spending, commitments and unresolved activity. Unified Today presents each authorized context separately and a clearly labeled observed total if valid. Do not use a single health score as a substitute for these facts.

### 2.15.2. Understand

Provide date range, currency, workspace and account filters, and a visible account-basis/economic-purpose toggle where relevant. Show spending by category and merchant, income sources, comparisons, actual cash movement, refunds, transfers and unresolved items. Every chart supports a drill-down to the existing transaction browser using the exact metric definition. Show pending items separately and provide a consistent filter reset.

### 2.15.3. Review

Extend Phase 1 review instead of creating a competing queue. Required review types: ambiguous economic classification, transfer candidate, refund relation, unknown category, changed allocation, recurring candidate and existing account-usage mismatch. Display evidence, uncertainty and actions: confirm, reject, correct, defer. Support undo or versioned correction where compatible with the existing domain model. Never reveal unshared counterpart transaction details. Phase 3 adds receipts, business-purpose evidence and accountant workflows.

### 2.15.4. Future preview

Show upcoming calendar, known income and required payments, user-provided reserves and baseline short-horizon cash plan. Clearly distinguish observed history from projected amounts. Do not ship predictive promises, AI scenarios or probability bands in this phase. The baseline estimator is required by ADR-024; when inputs are insufficient show a truthful unavailable state, not a calendar-only scope substitution.

### 2.15.5. Interaction and accessibility

[CLASSIC/MODERN design system](../design/DESIGN_SYSTEM.md) and
[MODERN delivery plan](../design/modern/IMPLEMENTATION_PLAN.md) define one shared
financial/API/component foundation. Maintainer default decision, 2026-12-08:
new users enter MODERN after availability; existing users retain CLASSIC unless
they explicitly switch. P2-26 defines the principal-wide persisted preference and exact cutover/privacy contracts;
P2-27 delivers Present/Past after the first useful Classic slice. P2-16–20 extend
shared verified capabilities to both presentations; advanced scenarios/AI remain
in their later phases. Mockup source M0–M4 labels are not repository phase IDs.

Use the existing design system and mobile-responsive web shell. Support keyboard navigation, focus management, screen readers, readable number formatting, accessible alternatives to charts and high contrast. Never communicate financial risk solely with red/green. No sensitive information in URL query strings, analytics trackers or client error reports. Workspace changes cancel or invalidate previous requests and clear scope-sensitive client state before displaying the next workspace.

For each screen implement loading, empty, partial, stale, authorization denied, connection repair, retry, and full data states. A failed API response must not render as $0 or empty transaction history. Provide synthetic demos for all six Phase 0 personas.

Use the [English end-user copy and context matrix](../product/END_USER_ACCESS.md)
for Personal, Household, Business and Unified. Preserve period/currency/basis,
freshness, authorized coverage and permitted calculation evidence; do not enable
unimplemented sharing/export/erasure or expose hidden-source names/counts. EUSR
references map existing proposed P2 work and are not extra dispatched task IDs.

### 2.15.6. Tenant administration and separate analysis workspaces — updated 2026-12-09

The original 2026-12-08 metadata-only administration decision is amended by
[ADR-027](../decisions/ADR-027-tenant-staff-analysis-access.md). An active Tenant
Administrator has read access by role to **all eligible customer accounts and all
transactions within its selected tenant**, without an extra analyst self-grant.
Every read intersects effective customer analysis agreement, source/provider/
purpose rights and current membership/role generations. No cross-tenant access,
Owner impersonation, widened recipient envelope or RLS bypass. Current Owner-only
source behavior and closed task evidence remain unchanged until this explicit
staff authorization path is implemented and verified.

P2-38 defines role/agreement/data contracts, P2-31 scoped delegation, P2-15 staff
read APIs, P2-34 management and distinct specialist workspaces, and P2-50 the safe
role/dashboard catalogue. Administrators delegate Statistics Analyst (protected
aggregates), Account Reviewer (accounts without implicit transaction feed) and
Transaction Analyst (scoped transactions). The left sidebar has expandable tenant
role groups, administrator dashboards first, with dashboards/tools per group.
Expansion neither assigns roles nor changes data purpose. Platform Operator and
technical operations remain separate scopes with no implicit raw financial access.

P2-41 discloses identified human account/transaction review and records the
customer's actual versioned agreement action; no admin acceptance or legacy
backfill. P2-21/22 own lifecycle/invalidation integration, enforced already by every
first reader. P2-24/51 verify positives, negatives and races. Management directory,
settings and audit endpoints stay minimized; confidential analysis and protected
statistics use their separate authorized paths. CLASSIC/MODERN remain presentation
choices under ADR-025's principal-wide preference, not roles or grants.

[Accepted story/criterion mapping](../implementation/phase-02/USER_STORY_TASK_MAP.md)
is the current handoff into the unchanged 52-task pack. No closed step, P2-11 or
P2-14 is reopened or given new requirements by this amendment. New customer/live
provider use, deployment and independent phase acceptance retain separate gates.

### 2.15.7. Separate system administration track — 2026-12-08

Carry [SYSTEM-ADMIN-2026-12-08](../product/SYSTEM_ADMINISTRATION.md) and
[PLAN-SYSTEM-ADMIN-001](../implementation/SYSTEM_ADMINISTRATION_PLAN.md) into Phase 2
reconciliation alongside tenant administration. Reuse P0-13/P1-22 technical
diagnostics; do not duplicate the observability stack or route operations through
financial Owner/source APIs. Scope the console by separately granted operations
principal, environment and capability. No tenant/portal role implies this access.

The proposed console covers sanitized technical health/events, incidents,
runbooks, approved tenant operations metadata and measured usage/cost provenance.
Financial data, participant directories, source/consent inventories, impersonation,
shell/SQL and protected backup contents are excluded. Conditional job/queue/policy
controls require a reviewed action catalog; deployment, infrastructure, paid usage
and tenant lifecycle retain separate authorization. Use English UI and explicit
stale/unknown/denied/uncertain-action states.

SADM references are planning slices, not approved P2 IDs. Assign the reviewed
scope during pack preparation without changing accepted task states or progress
counts. No full Phase 2 approval or system-console execution is granted here.

## 2.16. Analytics data model and persistence

Extend the Phase 0–1 data model; names below are provisional. Reuse existing `transfer_candidates`, `classifications`, `allocations`, `review` and event tables where applicable.

| Logical entity | Purpose |
|---|---|
| `financial_relationships` | Confirmed/candidate economic relationships and evidence |
| `relationship_members` | Optional multi-record relationship membership, matched amounts |
| `recurring_series` | Recurrence evidence, cadence, status and user overrides |
| `recurring_series_members` | Source transactions, revisions and inclusion status |
| `planned_occurrences` | Expected dated inflows/outflows, settlement and confidence |
| `planning_contexts` | Horizon, owner context, currency and eligible accounts |
| `reserve_targets` | User-defined protected reserve semantics |
| `analytics_metric_definitions` | Versioned metric registry if persistence is necessary |
| `analytics_projections` | Optional rebuildable aggregates with scope/version metadata |
| `analytics_projection_state` | Processing checkpoints and dirty ranges |
| `insights` | Supported observations and lifecycle |
| `insight_feedback` | Dismissal and usefulness feedback, minimal metadata |

Prefer code-based metric definitions over a mutable database registry unless actual requirements justify a table. Avoid storing a permanent copy of transaction descriptions in every insight or projection. No new external storage or vector database is required. Index by scope, currency, date, transaction status, account ID and relevant relationship keys as permitted by the existing authorization strategy.

Projection versions must carry source revision, metric definition version, classification version and affected time range. If authorization changes, a cached projection becomes unusable immediately regardless of its freshness. User deletion and retention rules apply to derived data, evidence references, feedback and cache entries, not just original transactions.

## 2.17. Backend API specification

Use the existing REST/OpenAPI conventions and typed client generator. Endpoint names are proposals; adapt to existing routes rather than breaking consumers. All report endpoints enforce authorized scope and currency semantics server-side. Period bounds, page sizes and expensive query filters must be validated.

| Method | Proposed endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/analytics/overview` | Mode-specific summary and readiness |
| GET | `/api/v1/analytics/spending` | Category/merchant totals and trends |
| GET | `/api/v1/analytics/income` | Income sources and observed patterns |
| GET | `/api/v1/analytics/cashflow` | Cash movement and observed balances |
| GET | `/api/v1/analytics/comparison` | Comparable-period changes |
| GET | `/api/v1/analytics/evidence/{ref}` | Paginated authorized supporting records |
| GET | `/api/v1/analytics/readiness` | Capability-specific data quality |
| GET | `/api/v1/relationships` | Transfer/refund candidates and confirmed links |
| POST | `/api/v1/relationships/{id}/confirm` | Confirm supported relationship |
| POST | `/api/v1/relationships/{id}/reject` | Reject candidate |
| GET | `/api/v1/recurring` | Recurring series inventory |
| PATCH | `/api/v1/recurring/{id}` | Confirm, correct, dismiss or end series |
| GET | `/api/v1/planning/commitments` | Calendar occurrences |
| POST | `/api/v1/planning/commitments` | Create manual planned occurrence |
| PATCH | `/api/v1/planning/commitments/{id}` | Edit/settle/cancel manual occurrence |
| GET | `/api/v1/planning/context` | Current scoped planning configuration |
| PUT | `/api/v1/planning/context` | Update context, reserves and horizon |
| POST | `/api/v1/planning/estimate` | Calculate baseline liquidity from current validated inputs |
| GET | `/api/v1/insights` | Active and historical authorized insights |
| POST | `/api/v1/insights/{id}/feedback` | Dismiss, useful/not useful or snooze if supported |

Use optimistic concurrency for confirmations, edits and planning inputs. Idempotency keys are required for retryable mutations where duplicate effects are possible. The backend never exposes provider secrets or raw bank payloads. Use a structured response envelope for status, coverage, warnings, currency, data revision, generated time and metric definition version. Do not leak private account identifiers in errors or evidence routes.

`POST /planning/estimate` is a calculation against validated planning inputs; it does not authorize a purchase or execute a transfer. No side effects except permitted operational metadata and optional scoped result caching. Use existing transaction mutation and classification routes rather than create duplicate endpoints.

## 2.18. Events, jobs and consistency

### 2.18.1. Event consumers

Consume the Phase 1 event catalog or equivalent accepted contracts. Relevant changes include `transaction.created`, `transaction.updated`, `transaction.posted`, `transaction.removed`, `transaction.enriched`, `transaction.classified`, `transaction.allocated`, `balance.updated`, `account.usage_changed`, `consent.revoked`, `financial_data.deleted`, sync completion and data quality changes.

Proposed new domain events: `financial_relationship.changed`, `recurring_series.changed`, `planned_occurrence.changed`, `planning_context.changed`, `analytics.projection_updated`, `insight.created`, `insight.resolved`. Verify naming conventions and add only necessary events. Use references and versions, not complete financial payloads.

```mermaid
flowchart TD
    A[Phase 1 events] --> B[Idempotent consumer]
    B --> C[Resolve scope and affected period]
    C --> D[Invalidate affected projection]
    D --> E[Recompute from canonical facts]
    E --> F[Verify data and authorization revision]
    F --> G[Commit projection and outbox event]
    G --> H[Refresh insight and recurring views]
    I[Consent revoked or data deleted] --> J[Immediately deny access]
    J --> K[Purge scoped projections and jobs]
```

At-least-once delivery, retries and out-of-order events must not duplicate metrics or restore deleted data. Recompute from canonical current facts rather than apply unsafe unversioned deltas. For changed dates, invalidate old and new periods. For refund links and transfer reclassification, invalidate all relevant authorized groups, not just the transaction that triggered the event. For classification taxonomy updates, plan a versioned backfill. Reconciliation workers must not bypass consent or permissions.

### 2.18.2. Execution strategy

Initial implementation: indexed on-demand queries and deterministic calculations; background jobs for recurrence discovery, larger rebuilds and insight rules. Introduce incremental projections only if query performance or consistency requirements warrant them. Use existing Celery and broker configuration, durable outbox, bounded retries, locking/fencing and coalescing. Periodic reconciliation must repair missing event effects. A job checkpoint is not advanced before durable commit.

Suggested queue names: `analytics.rebuild`, `analytics.recurring`, `analytics.insights`, `analytics.maintenance`. Adapt to existing queues; do not create a separate deployment per queue by default. Schedule a bounded daily reevaluation of upcoming patterns and freshness, not frequent repeated scans of unchanged histories.

## 2.19. Security, privacy and trustworthy analytics

- Enforce scope at API, service, repository, worker, cache and evidence retrieval boundaries. Existing RLS is defense in depth, not a replacement for explicit authorization.
- Cache keys include authorized scope, identity or equivalent safe permission fingerprint, grant revision, metric/version, date period, currency and data revision. A shared cache must never expose a personal total to another household member.
- Revalidate authorization before committing work and before returning results. Revocation immediately blocks access even when asynchronous purge is still underway.
- Do not expose restricted data through aggregate subtraction, filter combinations, counts, previews, exports, error messages or metric drill-down. Only aggregate authorized data; do not reveal a whole-account total to someone with a single disclosed allocation.
- Use approved data handling, encryption, secret management, audit logging and backup policy from previous phases. No financial values, merchants, raw payloads or sensitive identifiers in unapproved logs/telemetry.
- Existing deletion and export workflows must include derived analytics, planning inputs, relationships, recurrence records and insights. Restore procedures must reapply applicable deletions/revocations before serving restored data.
- No new external AI calls, advertising profiles, data sale, money movement or account credentials collection. Review provider contractual permission for analytics and derived-data retention before real-data use.
- Use synthetic data in CI, demos and load testing. Production is a later gate; Phase 2 completion is not certification of financial accuracy or legal compliance.

Tax-specific treatment remains Phase 3. Business purpose and spend categorization do not imply deductible expenses. The dashboard must not describe cash surplus as taxable income or a tax reserve estimate as a tax obligation.

## 2.20. Data quality and analytics readiness

Extend, do not replace, Phase 1 `AnalyticsReadiness`. Each metric declares prerequisites; the output may be ready, ready with warnings, not ready or unknown. Show the actual reporting scope, per-account freshness, history coverage and unresolved items as appropriate.

| Metric | Critical readiness concerns | Failure behavior |
|---|---|---|
| Spending breakdown | Date coverage, posted status, duplicate resolution | Partial label or withhold affected totals |
| Period comparison | Comparable accounts, dates and taxonomy | No definitive trend if not comparable |
| Observed cash | Known balance semantics, identity, currency | Show known subset with explicit coverage |
| Cash-flow history | Known cash accounts and period history | Partial activity, no fabricated balance series |
| Recurrence | Enough observations and relevant coverage | Candidate/unknown, no guaranteed next bill |
| Planning estimate | Eligible balances, obligations, reserve, date and overlap semantics | Withhold when critical inputs are missing |
| Business spending | Valid attribution and scoped disclosure | Unresolved amount shown separately |

Freshness and completeness are independent. An account synchronized an hour ago may still lack historical coverage. Track unknown account coverage and incomplete balance snapshots. Avoid an overall score that conceals a critical missing input. A metric can be correct for the observed subset while unsuitable for an all-finances conclusion.

## 2.21. Testing strategy and reference scenarios

All tests should be reproducible against synthetic fixtures. Reuse Phase 0–1 personas and provider lifecycle scenarios. Add labeled truth data separate from what the application sees. Test exact contributions to each metric, not only rendered values.

### 2.21.1. Golden financial fixture

All values USD, posted, within the same reporting period, with confirmed classifications and relationships unless noted.

| Record | Source account | Signed amount | Interpretation |
|---|---|---:|---|
| Salary | Personal checking | +4,800 | Personal income |
| Client payment | Business checking | +7,000 | Business revenue |
| Personal to business | Personal checking | -1,000 | Cross-context transfer |
| Transfer receipt | Business checking | +1,000 | Cross-context transfer |
| Laptop | Personal credit card | -1,200 | Confirmed business equipment |
| Groceries | Business credit card | -150 | Confirmed personal spending |
| Card payment | Business checking | -500 | Card settlement |
| Card payment receipt | Business credit card | +500 | Card settlement |
| Refund of equipment | Personal credit card | +200 | Linked business spending refund |
| Loan proceeds | Business checking | +2,000 | Financing inflow |

Expected combined economic income: $11,800. Gross spending: $1,350. Refunds: $200. Net spending: $1,150 ($1,000 business, $150 personal). Economic surplus: $10,650, not profit or cash retained. Personal checking net movement: $3,800. Business checking net movement: $9,500. Combined observed net cash movement: $13,300, including $2,000 financing inflow. The transfer cancels across the combined cash scope; the card payment affects cash but is not an additional economic expense. If a restricted viewer sees only an approved business allocation, their report must not reveal the full personal account data or unrelated activity. All example totals require the exact defined scope; compare alternative scopes explicitly.

### 2.21.2. Mandatory test catalog

| ID | Scenario | Expected result |
|---|---|---|
| F2-001 | Personal mode | Only authorized personal records and metrics |
| F2-002 | Business A vs Business B | Independent balances, spending and grants |
| F2-003 | Repeated references to one verified authorized canonical account | Count once in an authorized aggregate; no new family-sharing writer or synthetic grant treated as implemented sharing. |
| F2-004 | Shared allocation from private account | Only approved details disclosed |
| F2-005 | Unified view | Separate ownership and no combined spendable cash |
| F2-006 | Golden financial fixture | All expected totals reconcile exactly |
| F2-007 | Credit card purchase and repayment | Single economic expense, cash settlement visible |
| F2-008 | Confirmed internal transfer | No extra economic income or spending |
| F2-009 | Cross-entity transfer | Entity-level cash effect retained |
| F2-010 | Equal amounts at same merchant | Genuine purchases preserved |
| F2-011 | Ambiguous transfer candidates | No unsupported auto-confirmation |
| F2-012 | Missing counterpart | No invented record or private data leak |
| F2-013 | Loan proceeds and principal | Separate financing flows |
| F2-014 | Refund in later month | Refund recognized in its own period |
| F2-015 | Refund exceeds current gross category spending | Negative net amount shown correctly |
| F2-016 | Partial refund and multiple refunds | No overmatched amount |
| F2-017 | Pending replaced by posted | No double counting |
| F2-018 | Removed transaction | Affected metrics and links updated |
| F2-019 | Confirmed relationship source revision changes | Revalidate and invalidate as necessary |
| F2-020 | Split mixed transaction | Allocations sum exactly; no duplicate economic activity |
| F2-021 | User-confirmed category survives enrichment | No silent overwrite |
| F2-022 | Unknown economic type | Visible unresolved contribution |
| F2-023 | Multiple currencies | Separate groups or unsupported total |
| F2-024 | Missing available balance | Unknown, not zero or assumed spendable |
| F2-025 | Credit limit | Never included in cash reserve |
| F2-026 | Date-only transaction across time zones | Reporting date preserved |
| F2-027 | Month-to-date comparison | Equivalent elapsed periods |
| F2-028 | Previous period zero | Relative change undefined, absolute shown |
| F2-029 | New account or partial history | Trend not falsely presented as comparable |
| F2-030 | Monthly recurring subscription | Candidate with evidence and cadence |
| F2-031 | Biweekly vs semimonthly income | Correct distinction or ambiguity |
| F2-032 | Variable utility bills | Range and uncertainty shown |
| F2-033 | Same merchant, two subscriptions | No automatic unsupported merging |
| F2-034 | Missed recurring payment with stale connection | No claim of cancellation |
| F2-035 | Confirmed bill settles | No double counting in future commitments |
| F2-036 | Planning example A | $742 estimate; $67.45 daily average |
| F2-037 | Early shortfall then paycheck | $0 estimate, $200 reserve shortfall |
| F2-038 | Business cash with low personal balance | Personal estimate excludes business cash |
| F2-039 | Pending hold already reflected | No duplicate adjustment |
| F2-040 | Overlapping reserve | No duplicate reserve subtraction |
| F2-041 | Unknown critical planning input | Estimate withheld, value null |
| F2-042 | Same-day uncertain income and bill | Conservative order used |
| F2-043 | Price increase insight | Exact change and authorized evidence |
| F2-044 | Insight evidence deleted or corrected | Insight invalidated or updated |
| F2-045 | Duplicate/out-of-order event | Same final metrics as full recomputation |
| F2-046 | Permission revocation during rebuild | Results inaccessible; no prohibited persistence |
| F2-047 | Cache collision across workspaces | No leakage |
| F2-048 | Evidence request after grant revocation | Denied even with previously issued reference |
| F2-049 | Data deletion and restore workflow | Derived data does not reappear unlawfully |
| F2-050 | Failed financial API response | Error/partial state, not fake $0 |
| F2-051 | Chart and table drill-down | Same metric revision and contributions |
| F2-052 | Large exact monetary values | No float or frontend precision loss |
| F2-053 | Duplicate job delivery and worker restart | Rebuild safely converges |
| F2-054 | Sensitive values in logs/traces | Absent from unapproved telemetry |
| F2-055 | Keyboard/screen-reader chart and review | Equivalent accessible workflow |
| F2-056 | Primary estimate versus optional confirmed-income calculation | Primary excludes every future inflow; conditional result is separate, dated and assumption-labeled, with no earlier shortfall covered by later income. |
| F2-057 | Insight dismissal and repeated events | No duplicate resurfacing without changed evidence |
| F2-058 | Unsupported business profit claim | Cash reports not labeled profit or taxable income |

ADR-024 requires the Phase02 baseline; ADR-025 pins primary no-future-income and strict available-cash behavior. Do not defer these tests or functionality without a later explicit superseding scope decision. Optional capabilities require their own tests if implemented.

### 2.21.3. Performance and regression

Use synthetic datasets including 25,000 transactions in one profile and 1 million total across isolated profiles, as suggested by Phase 1. Evaluate typical overview, filtered breakdown, evidence pagination, recurrence rebuild and concurrent event bursts. Set provisional internal targets of P95 below 500 ms for a common warm overview on documented test hardware and below 1 s for typical breakdown queries; benchmark cold paths separately. Never compromise exactness, authorization or freshness disclosure to reach a latency target. Record dataset, hardware, concurrency, query plans, cache state and measurement methodology. Optimize with indexing and bounded queries before introducing materialized projections.

## 2.22. Observability and product metrics

Instrument the existing stack with aggregated operational measurements: report latency, error rates, projection age and lag, rebuild failures, readiness states, relationship review counts, recurrence confirmation/rejection, evidence lookup failures, stale insight invalidation and authorization-denial counters. Use bounded labels such as metric type or outcome; do not put user IDs or financial details in metric labels.

Product success measurements: time to first useful dashboard after linking, drill-down success, user correction and review completion rates, precision of automatically confirmed relationships on labeled datasets, recurring candidate confirmation, insight usefulness, and planning estimate availability for eligible contexts. Track false matches, withheld estimates and data coverage as quality indicators, not problems to hide. Separate personal/business cohorts and avoid collecting unnecessary financial details in product analytics. Actual cohort targets require beta evidence; this phase establishes instrumentation and definitions.

## 2.23. Suggested source and documentation structure

```text
apps/api/src/financial_copilot/
  financial/                 # Existing canonical domain, reused
  analytics/
    scope.py
    metrics.py
    spending.py
    income.py
    cashflow.py
    comparison.py
    evidence.py
    readiness.py
    projections.py
  relationships/             # Extend existing transfer/reconciliation module
    matching.py
    review.py
    contributions.py
  recurring/
    detection.py
    cadence.py
    series.py
    review.py
  planning/
    commitments.py
    reserves.py
    liquidity.py
  insights/
    contracts.py
    rules/
    lifecycle.py
  events/                    # Existing outbox and consumers
  privacy/                   # Existing lifecycle extended to derived data
apps/web/                    # Existing shell and financial screens
workers/                     # Existing background tasks
packages/api-client/         # Regenerated from accepted OpenAPI
```

This is a logical module map, not a required relocation of existing code. Reuse whichever module owns the relevant contract. Add the following documentation (adapt paths):

```text
docs/phases/PHASE_02_RECONCILIATION.md
docs/phases/PHASE_02_FINANCIAL_ANALYTICS.md
docs/architecture/FINANCIAL_METRIC_CATALOG.md
docs/architecture/ECONOMIC_RELATIONSHIPS.md
docs/architecture/RECURRING_DETECTION.md
docs/architecture/BASELINE_LIQUIDITY_ESTIMATE.md
docs/architecture/ANALYTICS_READINESS.md
docs/architecture/INSIGHT_RULES.md
docs/phases/PHASE_02_COMPLETION_REPORT.md
```

## 2.24. Architecture Decision Records

Use available ADR numbers from the actual repository, including active branches;
do not assume ADR-001 through ADR-025 are all accepted. ADR-024 below is the actual
accepted phase-boundary decision. Other numbers remain provisional placeholders,
not reserved identifiers or evidence of acceptance.

| ADR / planning reference | Decision |
|---|---|
| [ADR-024](../decisions/ADR-024-phase-02-04-planning-boundary.md) | Accepted baseline planning in Phase 2, predictive forecasts/scenarios in Phase 4; detailed contracts still require reconciliation |
| [ADR-027](../decisions/ADR-027-tenant-staff-analysis-access.md) | Maintainer-approved tenant staff analysis access; technical implementation pending |
| Planning reference (unnumbered) | Account-basis versus purpose-basis financial analytics; no ADR number reserved |
| ADR-028 | Metric catalog, exact money and period semantics |
| ADR-029 | Economic relationship matching and review policy |
| ADR-030 | Recurring detection evidence and confirmation lifecycle |
| ADR-031 | Time-ordered conservative liquidity estimation |
| ADR-032 | Scoped evidence and derived-data access |
| ADR-033 | Query-first analytics and optional rebuildable projections |
| ADR-034 | Deterministic insight rules and uncertainty policy |

Each ADR records alternatives, decision, consequences, compatibility, validation and review triggers. Do not duplicate or overwrite an existing accepted ADR. Record implementation deviations and maintain backward compatibility where appropriate.

## 2.25. Implementation tasks for Codex

Each task must be small enough to review independently, use existing module boundaries, and produce code, tests and documentation. Dependencies below are provisional until reconciliation. Complete the reconciliation gate before authorizing implementation tasks. Security and financial invariants are acceptance requirements for every task, not final cleanup.

| ID | Task | Dependencies |
|---|---|---|
| P2-01 | Repository reconciliation and roadmap decision | Phase 0–1 |
| P2-02 | Authorized analytics scope and evidence contracts | P2-01 |
| P2-03 | Financial metric catalog and golden fixtures | P2-01, P2-02 |
| P2-04 | Economic relationship model and review states | P2-02, P2-03 |
| P2-05 | Transfer and credit card settlement matching | P2-04 |
| P2-06 | Refund, financing and unresolved contribution policies | P2-04 |
| P2-07 | Spending and category analytics | P2-03, P2-05, P2-06 |
| P2-08 | Income, balances and cash-flow analytics | P2-03, P2-05, P2-06 |
| P2-09 | Comparable period and merchant trend analytics | P2-07, P2-08 |
| P2-10 | Recurring series detection and evidence | P2-05, P2-06, P2-08 |
| P2-11 | Planning inputs and commitments calendar | P2-02, P2-10 |
| P2-12 | Baseline liquidity and Safe to Spend | P2-08, P2-11 |
| P2-13 | Analytics readiness and data-quality extensions | P2-02, P2-03; early coverage producer/contracts, integrated consumer regression in P2-23/24 |
| P2-14 | Deterministic insight rules and lifecycle | P2-09, P2-10, P2-13 |
| P2-15 | Analytics API and typed frontend contracts | P2-07–P2-14 |
| P2-16 | Personal and household Today dashboards | P2-15 |
| P2-17 | Business and unified dashboards | P2-15, P2-16 |
| P2-18 | Understand charts and evidence drill-down | P2-15 |
| P2-19 | Review inbox and recurring/commitment UI | P2-04, P2-10, P2-11, P2-15 |
| P2-20 | Future preview and planning explanations | P2-11, P2-12, P2-15 |
| P2-21 | Event consumers, invalidation and rebuild | P2-04, P2-07, P2-08, P2-10, P2-14, P2-49 |
| P2-22 | Privacy lifecycle and derived-data security | P2-02, P2-15, P2-21, P2-49 |
| P2-23 | Observability, performance and regression testing | P2-15, P2-16, P2-17, P2-18, P2-19, P2-20, P2-21, P2-22, P2-27, P2-30, P2-34, P2-37, P2-25, P2-51 |
| P2-24 | End-to-end synthetic demo and integration tests | P2-16–P2-23 |
| P2-25 | Plaid Sandbox integration: direct and through Quiltt | P2-01, P2-02 |
| P2-26 | Shared presentation contracts and mode preference | P2-01, P2-02 |
| P2-27 | MODERN Present and Past desktop and mobile | P2-26, P2-15, P2-16 |
| P2-28 | Quiltt MX and Finicity Sandbox capability contracts | P2-01, P2-02 |
| P2-29 | Quiltt MX and Finicity connect and canonical ingestion | P2-28 |
| P2-30 | MX and Finicity hosted Sandbox evidence and handoff | P2-29, P2-15 |
| P2-31 | Tenant participants and tenant-role management | P2-01, P2-02 |
| P2-32 | Tenant invitation lifecycle | P2-31 |
| P2-33 | Organization settings and administrative history | P2-31, P2-32 |
| P2-34 | Tenant administration dashboard | P2-31, P2-32, P2-33 |
| P2-35 | System operations grants and technical projections | P2-01, P2-02 |
| P2-36 | Sanitized incident workflow and operations audit | P2-35 |
| P2-37 | System administration console | P2-35, P2-36 |
| P2-38 | [Identity, enrollment and platform management contracts](../implementation/phase-02/P2-38_IDENTITY_ENROLLMENT_AND_MANAGEMENT_CONTRACTS.md) | P2-01, P2-02 |
| P2-39 | [Mock email and SMS delivery with protected test inbox](../implementation/phase-02/P2-39_MOCK_DELIVERY_AND_PROTECTED_TEST_INBOX.md) | P2-38 |
| P2-40 | [Published tenant brand entry and bound authentication context](../implementation/phase-02/P2-40_PUBLIC_TENANT_BRAND_AND_AUTH_CONTEXT.md) | P2-38, P2-49 |
| P2-41 | [Verified customer enrollment, approval and first-run onboarding](../implementation/phase-02/P2-41_CUSTOMER_ENROLLMENT_AND_ONBOARDING.md) | P2-38, P2-39, P2-40 |
| P2-42 | [Email registration, verification and recovery with captured delivery](../implementation/phase-02/P2-42_EMAIL_REGISTRATION_AND_CAPTURED_RECOVERY.md) | P2-39, P2-41 |
| P2-43 | [Phone registration, verification and recovery with captured delivery](../implementation/phase-02/P2-43_PHONE_REGISTRATION_AND_CAPTURED_RECOVERY.md) | P2-39, P2-41 |
| P2-44 | [Social identity broker, linking and recovery contracts](../implementation/phase-02/P2-44_SOCIAL_BROKER_LINKING_AND_RECOVERY.md) | P2-38, P2-41 |
| P2-45 | [Google sign-in contract and isolated broker integration](../implementation/phase-02/P2-45_GOOGLE_SIGN_IN_INTERNAL_INTEGRATION.md) | P2-39, P2-44 |
| P2-46 | [Apple sign-in contract and isolated broker integration](../implementation/phase-02/P2-46_APPLE_SIGN_IN_INTERNAL_INTEGRATION.md) | P2-39, P2-44 |
| P2-47 | [Facebook sign-in contract and isolated broker integration](../implementation/phase-02/P2-47_FACEBOOK_SIGN_IN_INTERNAL_INTEGRATION.md) | P2-39, P2-44 |
| P2-48 | [Platform tenant lifecycle and first-administrator bootstrap](../implementation/phase-02/P2-48_PLATFORM_TENANT_LIFECYCLE_AND_BOOTSTRAP.md) | P2-38, P2-39, P2-31, P2-32 |
| P2-49 | [Versioned brand publication and tenant capability policies](../implementation/phase-02/P2-49_BRAND_PUBLICATION_AND_CAPABILITY_POLICIES.md) | P2-38, P2-48, P2-33 |
| P2-50 | [Approved dashboard widget catalog and tenant presets](../implementation/phase-02/P2-50_DASHBOARD_CATALOG_AND_TENANT_PRESETS.md) | P2-49, P2-15, P2-26, P2-27, P2-34 |
| P2-51 | [Registration and tenant-management integration and readiness](../implementation/phase-02/P2-51_REGISTRATION_MANAGEMENT_INTEGRATION_AND_READINESS.md) | P2-22, P2-42, P2-43, P2-45, P2-46, P2-47, P2-48, P2-49, P2-50 |
| P2-52 | Completion review and Phase 3–4 handoff | P2-24 |

The [manifest](../implementation/phase-02/implementation.yaml) is the coordinated
draft graph: P2-23 also verifies P2-25/27/30/34/37, P2-24 integrates that complete scope,
and P2-52 is listed last as independent closure after P2-38–51 registration/management. The maintainer reassigned the
former P2-25 closure via P2-38 to P2-52 and allocated P2-25 to Plaid Sandbox integration;
P2-26–37 retain their IDs. Detailed specs exist for all52 steps. SADM-04 repair controls remain conditional
on a separate approved action catalogue, not an empty checklist task. Phase02 code
is not authorized by this documentation preparation.

P2-25 follows the [Plaid integration specification](../implementation/phase-02/P2-25_PLAID_SANDBOX_INTEGRATION.md), including QMF-01–18 parity and separate direct/Quiltt credential evidence.

P2-28–30 use the [MX/Finicity plan](../implementation/phase-02/QUILTT_MX_FINICITY_SANDBOX_PLAN.md):
original stages A–F and QMF-01–18, independent per-upstream hosted proof, default-off
Sandbox rights and costs, existing protected acquisition/storage/lifecycle and
selected FinGoal. MX Enrichment remains disabled. Configured integrations and
original Mock acceptance are not evidence of actual MX/Finicity app readiness.

### Task-level implementation requirements

**P2-01 — Repository reconciliation**

- Inspect prior implementation and verify tests. Produce the reconciliation report, revised specification, ADR decisions and blocker list.
- Acceptance: actual evidence is recorded, accepted ADR-024/025 decisions are applied without reopening their resolved scope, and mandatory prerequisites are reviewed.

**P2-02 — Authorized analytics scope**

- Implement or extend scope resolution, authorized repositories and scoped evidence references. Test household, business and partial allocation access from day one.
- Acceptance: unauthorized account/transaction IDs and shared allocation bypass attempts are denied; no cross-scope cache or evidence leakage.

**P2-03 — Metric catalog and golden fixtures**

- Define exact money, date and status policies; create the metric registry and documented reference fixtures. Reuse Phase 1 money types and normalization.
- Acceptance: golden fixture expectations and metric inclusion/exclusion definitions are independently testable.

**P2-04 — Economic relationship model**

- Extend existing relationship/transfer candidates with lifecycle, evidence, revision and confirmation constraints. Add minimal migrations and review service.
- Acceptance: invalid, overlapping and unauthorized links are rejected; source facts remain unchanged.

**P2-05 — Transfer and card settlement**

- Implement indexed candidate detection, deterministic confirmed relationships and review fallback. Handle one-sided evidence and cross-context transfers without fabricating counterparties.
- Acceptance: card payments and confirmed internal transfers do not inflate income or spending; ambiguous candidates are not automatically merged.

**P2-06 — Refund and financing policies**

- Implement refund matching, current-period refund contribution, financing separation and unresolved activity. Preserve unsupported owner-transfer and reimbursement classifications for review.
- Acceptance: refunds, principal, loan proceeds and unknown flows are handled according to the metric catalog and reconcile to evidence.

**P2-07 — Spending analytics**

- Implement category, merchant, period and allocation breakdowns. Separate gross, refunds and net. Preserve unknown buckets and exact totals.
- Acceptance: all eligible contributions reconcile; pending and removed records follow documented policy; currency isolation passes.

**P2-08 — Income, balances and cash flow**

- Implement income sources, unique account balances, liabilities, observed cash movement and historical snapshot views. Avoid unsupported profit and net-worth claims.
- Acceptance: golden fixture and account/purpose basis tests pass; credit capacity and business cash never enter personal liquidity.

**P2-09 — Comparisons and merchant trends**

- Implement equivalent-period comparisons, absolute/relative changes and evidence-based contributors. Detect incompatible coverage and zero denominators.
- Acceptance: a new account, missing history or changed classification does not generate a misleading definitive trend.

**P2-10 — Recurring detection**

- Build cadence inference, merchant grouping, evidence evaluation and candidate state management. Respect user corrections and data coverage.
- Acceptance: labeled monthly, biweekly, semimonthly, variable and ambiguous series are handled correctly; unknowns remain explicit.

**P2-11 — Planning inputs**

- Implement confirmed/manual occurrences, expected income, eligible accounts, reserve semantics and settlement matching. Reuse existing goals or commitments where appropriate.
- Acceptance: planned obligations can be reviewed and settled without duplicate future deductions; scope is validated.

**P2-12 — Baseline liquidity estimate**

- Implement the time-ordered minimum-headroom algorithm and no-future-income sensitivity. Handle pending balance semantics and missing input abstention.
- Acceptance: all 2.13 examples and corresponding tests pass; no combined personal/business spending figure. ADR-024 keeps this deterministic baseline in Phase2; predictive extensions remain Phase4. Insufficient inputs require truthful unavailability, not deferral of the estimator.

**P2-13 — Readiness extension**

- Add metric-specific prerequisites to existing readiness contract. Define partial, stale, unknown and blocked responses.
- Acceptance: critical missing data prevents unsupported estimates, while valid observed subsets remain accessible with warnings.

**P2-14 — Deterministic insights**

- Implement documented rules, verified template parameters, evidence links, deduplication, priority, dismissal and invalidation.
- Acceptance: insights match exact analytics, stale evidence removes or updates insights and no LLM or external data disclosure is required.

**P2-15 — API contracts**

- Extend existing API, pagination, response envelopes, optimistic concurrency and generated clients. Document evidence references and data revisions.
- Acceptance: API contract tests and typed client generation pass; unauthorized scopes and invalid request parameters are denied.

**P2-16 — Personal/household dashboard**

- Build Today using actual API results, including coverage, freshness, optional planning estimate and insights. Reuse workspace selector and design system.
- Acceptance: mode switching and loading, partial, empty, stale and error states work without fabricated values.

**P2-17 — Business/unified dashboards**

- Build business cash and spending views, separate financial contexts and de-duplicated observed totals. Label cash-based metrics and allocations.
- Acceptance: two businesses remain isolated; a unified owner view never implies free movement of business funds.

**P2-18 — Understand and drill-down**

- Implement category and merchant charts, comparisons, income and cash flow, filters and evidence browsing. Provide accessible table alternatives.
- Acceptance: report totals and evidence reconcile under identical scope/version; filter changes cannot leak prior scope results.

**P2-19 — Review and calendar UI**

- Extend the existing transaction review workflow with relationship, recurrence and unresolved classification actions. Build the upcoming commitments list/calendar.
- Acceptance: confirmed/rejected decisions persist, affected analytics refresh, and inferred versus confirmed commitments are clear.

**P2-20 — Future preview**

- Provide the baseline short-horizon plan, assumptions, reserve and minimum headroom explanations; with the required ADR-024 baseline estimate.
- Acceptance: no statistical forecasts or AI scenarios are presented as implemented; all displayed estimates expose assumptions.

**P2-21 — Events and rebuild**

- Integrate existing durable event infrastructure. Invalidate affected periods and scopes, re-evaluate recurring series and insights, and reconcile after failures.
- Acceptance: repeated/out-of-order events and worker restarts converge to the same current metrics as full recomputation.

**P2-22 — Privacy and derived-data security**

- Extend revocation, deletion, export and restore controls to new entities, caches, evidence and queued jobs. Perform targeted threat-model updates throughout development.
- Acceptance: revocation during calculation, cache retrieval after permission changes and derived-data deletion tests pass.

**P2-23 — Observability and performance**

- Add bounded metrics, instrument latency and readiness, inspect query plans, run synthetic load and fault scenarios. Document measured results.
- Acceptance: benchmarks are reproducible, limitations are documented and no financial data leaks into telemetry.

**P2-24 — Integration and demonstration**

- Validate all six Phase 0 personas, including multiple businesses, household access, mixed accounts, financial stress and irregular income. Run full regression and accessibility checks.
- Acceptance: mandatory tests pass in the approved environment; unresolved external dependencies and synthetic-only limitations are explicit.

**P2-25 — Plaid Sandbox integration**

- Verify supplied Sandbox credentials directly, hosted Plaid through Quiltt and whether the same supplied pair can actually be used in Quiltt Sandbox. Keep managed-key success separate from supplied-key evidence.
- Apply QMF-01–18 connection/data/lifecycle/security parity, including source revisions, classifications/allocations, protected canonical ingestion, duplicate-route selection, privacy and owned cleanup; see the dedicated task spec.
- No credential values, production fallback or invented hosted result; missing provider capabilities require explicit findings and reviewed disposition.

**P2-38–51 — Registration and platform tenant management**

- Deliver the14 dedicated step specs and level-scoped TR/TA/MR/R2 tests. Keep public
  customer enrollment, authenticated tenant administration, first-admin bootstrap
  and technical operations distinct. No broadening of accepted source APIs.
- Verify actual owned internal identity/BFF/DB/browser and protected capture;
  genuine verifier incompatibility remains a blocker to that slice. Mock transport
  cannot set verification flags or become a public inbox.
- Require atomic published configuration, real non-bypass RLS, safe assets,
  current-capability invalidation, global preference precedence and migration/
  privacy/recovery evidence. No implicit provider or paid-service activation.
- Record named actual L2/L3 future tests without claiming them passed by L0/L1.

**P2-52 — Completion and handoff**

- Produce the completion report, verified test evidence, accepted ADRs, API and metric contracts, and Phase 3–4 dependency map.
- Acceptance: all mandatory Definition of Done items have evidence and no mandatory blocker is hidden by a placeholder or skipped test.

### Recommended implementation sequence

```mermaid
flowchart TD
    A[P2-01 Reconciliation] --> B[P2-02 and P2-03 Scope and metric definitions]
    B --> C[P2-04 to P2-06 Economic relationships]
    C --> D[P2-07 to P2-09 Historical analytics]
    C --> E[P2-10 Recurring detection]
    E --> F[P2-11 Planning inputs]
    D --> G[P2-12 Baseline liquidity]
    F --> G
    D --> H[P2-13 and P2-14 Readiness and insights]
    G --> H
    H --> I[P2-15 API]
    I --> J[P2-16 to P2-20 UI]
    H --> K[P2-21 Events and rebuild]
    J --> L[P2-23 and P2-24 Validation]
    K --> L
    B --> S[P2-22 Security and privacy throughout]
    S --> L
    L --> M[P2-52 Completion]
```

Build a vertical slice first: one authorized synthetic personal workspace,
normalized posted records, exact spending/income, evidence and a simple dashboard.
Prepare shared presentation contracts alongside it, then deliver MODERN Present/
Past without waiting for every Classic screen. Provider and separately authorized
admin tracks may proceed only through their own assigned tasks and real interfaces.
The older diagram summarizes the original analytics track; use the expanded
manifest for all37 steps and final integration/closure. No parallel execution is
granted by a graph or checklist.

Do not estimate calendar duration until P2-01 verifies existing code, tests and team capacity. Record an estimate and risk ranges in the revised task plan. Development with synthetic data should not be blocked by production provider approval unless the required capability cannot be represented accurately in Sandbox.

## 2.26. Definition of Done

[Maintainer amendment, 2026-12-21](PHASE_02_RECONCILIATION.md#phase-2-exit-scope--2026-12-21).
Direct Plaid including PLD-03/09 and load measurement move to Phase 3.
The maintainer subsequently accepted P2-30 for observed MX and Finicity imports, replay and cleanup. The remaining Quiltt proofs move to Phase 3. Read the original checklist with these scope decisions. Functional tests and observability stay in Phase 2.

The phase is complete only when every mandatory item has a corresponding test, demonstration, reviewed document or other verifiable evidence. The approved reconciliation may change scope, but must explicitly record deferred items and their downstream owner. Do not mark tasks complete based on generated code alone.

- [ ] Phase 0–1 repository reconciliation completed and baseline SHA recorded.
- [ ] Phase 2 specification, roadmap boundary and task dependencies updated and reviewed.
- [ ] Existing architecture and accepted ADRs reused or explicitly revised.
- [ ] Mandatory prerequisite defects fixed or phase status remains blocked.
- [ ] One authoritative financial metric catalog exists with versioned definitions.
- [ ] Exact money, currency, dates and transaction status policies verified.
- [ ] Authorized personal, household, business and unified scope resolution works.
- [ ] Account ownership, financial attribution and access grants remain independent.
- [ ] Joint and duplicate-connected accounts are not counted twice when identity is confirmed.
- [ ] Confirmed internal transfers do not inflate consolidated economic totals.
- [ ] Credit card settlement does not duplicate purchase expenses.
- [ ] Refund, financing and unresolved activity policies implemented and tested.
- [ ] Relationship revision, confirmation and review lifecycle works.
- [ ] Spending breakdown and merchant analytics reconcile to evidence.
- [ ] Income and observed cash-flow analytics reconcile to evidence.
- [ ] Business reporting is clearly cash-based and not labeled profit or taxable income.
- [ ] Comparable-period rules and partial coverage behavior are implemented.
- [ ] Recurring patterns detected with documented evidence and uncertainty.
- [ ] Recurring series user confirmation, correction and dismissal work.
- [ ] Upcoming commitment calendar distinguishes confirmed and inferred items.
- [ ] Required baseline and time-ordered shortfall implemented: main excludes future income, known available cash required, separately labeled conditional calculation verified.
- [ ] Personal planning excludes business cash and credit capacity.
- [ ] Pending transactions, settled commitments and reserves are not deducted twice.
- [ ] Unknown critical inputs withhold unsupported estimates.
- [ ] Deterministic financial insights match exact calculations and evidence.
- [ ] Insight deduplication, dismissal and invalidation work.
- [ ] Personal/household Today and business/unified dashboards operate on authorized data.
- [ ] Understand charts support accessible tables and evidence drill-down.
- [ ] Review workflow reuses prior classification and allocation contracts.
- [ ] All supported screens handle empty, stale, partial and error states accurately.
- [ ] API definitions and generated typed clients are current.
- [ ] Events, replay and rebuild converge without duplicate metric contributions.
- [ ] Consent revocation immediately blocks derived-data access.
- [ ] Data export/deletion includes relevant new derived records and caches.
- [ ] Cross-workspace, shared allocation and evidence security tests pass.
- [ ] Synthetic demos cover all supported financial contexts.
- [ ] Mandatory test catalog passes, except explicitly approved and documented scope deferrals.
- [ ] Performance and observability results recorded with reproducible methodology.
- [ ] No production financial data used in CI or demonstrations.
- [ ] Provider contractual restrictions and production blockers documented.
- [ ] Phase 2 completion report and Phase 3–4 handoff reviewed.

- [ ] Restricted recipient totals reconcile only granted contributions; hidden fields/cash and uncertain overlaps are not inferred.
- [ ] Global principal mode defaults/persistence/fallback and shared CLASSIC/MODERN capability parity pass.
- [ ] Direct Plaid, Quiltt-Plaid, MX and Finicity required functional routes have separate actual Sandbox proof; PLD-03 disposition and other limitations are truthful.
- [ ] Capture-only invitations, membership deactivation/reactivation and last-admin races pass; administrator all-eligible-own-tenant account/transaction reads and agreement/role/source/cross-tenant isolation pass TAA-01–08.
- [ ] Protected manual operations enrollment, bounded technical projections/incident console and absent unimplemented controls pass.
- [ ] All52 step mappings and the complete test matrix have current evidence, including trusted coverage, privacy/restore and future delivery handoff.

- [ ] Phase01 scope/acceptance remains unchanged; new registration and management work is in P2-38–51.
- [ ] Published public brand, bound authentication context, customer policies and first-admin bootstrap retain independent authority.
- [ ] Email/phone L1 uses real internal verifier/BFF/DB/browser with protected capture, recovery, concurrency and abuse checks.
- [ ] Google/Apple/Facebook have distinct verified L0/L1 broker contracts and no fake hosted readiness.
- [ ] Platform tenant lifecycle, atomic brand/capability publication and catalog presets preserve finance/privacy and global preference.
- [ ] P2-51 and integrated P2-24 evidence cover every required internal TR/TA/MR/R2 case; actual future L2/L3 ledger retained.

**Sandbox completion is not production authorization.** The subsequent controlled-beta phase must verify live institution coverage, provider permissions, legal requirements, operational readiness and security controls before exposing real customer financial data.

## 2.27. Phase 2 to Phase 3 and Phase 4 handoff

```mermaid
flowchart TD
    A[Canonical financial data from Phase 1] --> B[Phase 2 metric and relationship engine]
    B --> C[Authorized dashboards and evidence]
    B --> D[Phase 3 business expense intelligence]
    D --> E[Confirmed purpose, evidence and reimbursement context]
    B --> F[Phase 4 predictive intelligence]
    E --> F
    G[Phase 2 recurring and planning contracts] --> F
    B --> H[Phase 5 AI tool contracts]
    F --> H
```

Phase 3 must reuse Phase 2 economic metrics, relationship matching, review interface, categories, scoped evidence, readiness and events. It adds expense candidate intelligence, documentation, reimbursement review, mixed-use evidence and tax readiness. It should not create a separate transaction list or competing spending totals. Existing provisional `PHASE_03_BUSINESS_EXPENSE_INTELLIGENCE.md` must be reconciled against actual Phase 2 implementation before coding.

Phase 4 must reuse Phase 2 cash-flow history, recurring series, commitments, reserve semantics, planning context and minimum-headroom contracts. It adds statistical forecasting, scenario comparison, irregular income models, uncertainty estimates and business runway. Phase02 baseline contracts/test vectors are mandatory handoff; predictions/scenarios extend them in Phase04.

Phase 5 should use versioned, authorized internal metric/query tools. LLM outputs must not replace deterministic financial results. Preserve evidence and readiness in every tool response.

Required handoff package:

| Artifact | Contents |
|---|---|
| `PHASE_02_RECONCILIATION.md` | Baseline SHA, prior design vs actual, approved changes and blockers |
| `PHASE_02_COMPLETION_REPORT.md` | Final SHA, implemented capabilities, tests, known limitations, deferrals |
| Metric catalog | Versioned calculation definitions, exact examples, evidence query semantics |
| API contracts | Current endpoints, typed schemas, status and authorization rules |
| Relationship and recurring contracts | States, revisions, evidence, confidence and confirmation policies |
| Planning contracts | Inputs, assumptions, readiness, reserve and settlement semantics |
| Event catalog | Versioned change events and invalidation requirements |
| Security and privacy updates | Derived-data inventory, access, retention, export and deletion |
| Synthetic fixtures and golden results | Reproducible inputs and expected outputs for downstream regression |
| ADRs and migration notes | Actual decisions, compatibility and rollback/backfill requirements |

## 2.28. Expected outcome and final design notes

At the end of Phase 2, Financial Copilot should provide an understandable, functioning financial overview for personal, household, business and mixed financial lives. A user can see where money went, why an observed spending pattern changed, which transactions need review, and what recurring commitments are known. Where approved and supported by adequate inputs, a conservative estimate indicates how much cash may be unallocated within a short horizon.

The most important owned intellectual components created here are the Financial Metric Engine, Economic Relationship Engine, Recurring Pattern Engine, baseline Liquidity Engine and Deterministic Insight Engine. These convert provider-independent bank facts into understandable and auditable financial intelligence.

Key provisional decisions: query-first PostgreSQL analytics; two independent report bases; conservative relationship matching; deterministic recurring detection; short-horizon planning ahead of advanced forecasting; server-calculated metrics; reusable evidence and readiness contracts. The actual repository, provider agreements, supported data, performance benchmarks and approved ADRs may require adaptation. No repository implementation, Sandbox integration, security certification or live-data behavior is claimed to have been verified by this design document.

### Project references

- `PROJECT_VISION.md`
- `docs/phases/PHASE_00_FOUNDATION.md`
- `docs/phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md`
- `docs/phases/PHASE_03_BUSINESS_EXPENSE_INTELLIGENCE.md` (provisional downstream design)
- Current `AGENTS.md`, ADRs, migrations, OpenAPI and tests in the repository (mandatory review at implementation time).

**Phase 0 establishes the architecture. Phase 1 supplies reliable data. Phase 2 makes that data understandable. Phase 3 adds deeper business expense intelligence, and Phase 4 turns the observed financial picture into a predictive model.**

## CR-0001 approved amendment — 2026-12-02

Analytics scopes, derived metrics/caches, transfers/recurrence and source evidence must be tenant-bound as well as workspace/source authorized. No cross-tenant Unified, matching or aggregates, including a user enrolled in both. Preserve exact currencies/nulls/deduplication and reconcile against revised Phase1 before implementation. Authority: [CR approval](../implementation/phase-00/CR-0001_APPROVAL.md) and [ADR-014](../decisions/ADR-014-tenancy.md). Future-phase execution remains unauthorized.
