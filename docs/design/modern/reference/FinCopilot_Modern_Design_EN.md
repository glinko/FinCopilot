# FinCopilot — Modern Design Implementation Specification

**An alternative presentation to the existing CLASSIC interface**  
Version 1.0, English Markdown edition — December 7, 2026

**Status:** proposed product and functional specification for implementation planning. This document does not establish that Modern has been implemented or authorize a repository change or deployment.

## Proposed decision

Add **Modern** as a second interface to the same financial system. Organize it around **Past, Present, and Future**. **Present is the default screen on ordinary entry into Modern.** Keep Classic available through a persistent interface switch.

| Perspective | User question | Primary content |
| --- | --- | --- |
| Past | What happened? | Transactions, historical events, categorization, review, and reports |
| Present | What do I have right now? | Accounts, observed balances, liquidity, assets, and liabilities |
| Future | What lies ahead? | Plans, forecasts, goals, scenarios, and risk indicators |

Copilot is contextual and accessible from every perspective. It explains evidence and proposes reviewable actions. Exact calculations and authorization remain in the shared server domain.

### Non-negotiable requirements

- A forecast never becomes part of an actual balance. A confirmed plan does not mean that a payment has been executed.
- Classic and Modern share canonical data, APIs, permissions, and business rules. A classification change must appear in both interfaces.
- Missing amounts and missing observation times remain unknown. Synthetic data must be visibly labeled.
- The ordinary financial interface remains usable when Copilot is unavailable.

The concept follows the complete referenced discussion and the subsequent document request. Repository findings are tied to the source snapshot identified below. [C1] [R1]

## Dashboard illustrations and direct links

**These are illustrative wireframes with synthetic values, not screenshots of a deployed Modern interface.** All visible text inside the images is in English. Click an embedded illustration to open its full-size PNG.

| Illustration | Full-size image | Specification section |
| --- | --- | --- |
| Desktop Present | [Open Present](assets/present.png) | [Present requirements](#dashboard-present) |
| Desktop Past | [Open Past](assets/past.png) | [Past requirements](#dashboard-past) |
| Desktop Future | [Open Future](assets/future.png) | [Future requirements](#dashboard-future) |
| Mobile Past / Present / Future | [Open mobile screens](assets/mobile.png) | [Mobile requirements](#dashboard-mobile) |
| Financial Event lifecycle | [Open lifecycle diagram](assets/lifecycle.png) | [Lifecycle requirements](#event-lifecycle) |
| Shared architecture | [Open architecture diagram](assets/architecture.png) | [Architecture requirements](#shared-architecture) |

For a compact visual index, see the [dashboard gallery](DASHBOARDS_EN.md). Keep the `assets/` directory beside this file when copying it into a repository. The relative links work when the Markdown and images are kept together; no public hosting or upload has been performed.

## Contents

1. [Reading guide, status labels, and priorities](#reading-guide)
2. [Verified repository baseline](#verified-baseline)
3. [Reuse boundaries and implementation readiness](#reuse-boundaries)
4. [Navigation and Classic / Modern switching](#navigation)
5. [Desktop Present](#dashboard-present)
6. [Desktop Past](#dashboard-past)
7. [Desktop Future](#dashboard-future)
8. [Mobile experience](#dashboard-mobile)
9. [UI states, accessibility, and design system](#ui-states)
10. [Financial Event model](#financial-event)
11. [Financial Event lifecycle](#event-lifecycle)
12. [Financial Timeline and plan-to-actual matching](#timeline)
13. [Forecasts, budgets, goals, and scenarios](#forecasts)
14. [Contextual Copilot](#copilot)
15. [Shared architecture](#shared-architecture)
16. [Existing APIs to reuse](#existing-api)
17. [Proposed API extensions](#proposed-api)
18. [Migration, compatibility, and rollback](#migration)
19. [Security and non-functional requirements](#security)
20. [Testing and Definition of Done](#testing)
21. [User stories and acceptance criteria](#user-stories)
22. [Implementation roadmap](#roadmap)
23. [Decisions and delivery risks](#decisions)
24. [Traceability to the original stories](#traceability)
25. [Sources and evidence boundaries](#sources)

<a id="reading-guide"></a>

## 1. Reading guide, status labels, and priorities

**Audience:** product owner, UX/UI designers, frontend and backend engineers, QA, and security engineers. The specification defines target behavior, an incremental first release, and observable acceptance criteria.

### Evidence labels

- **Verified in source:** implementation was inspected at the pinned commit. This does not establish deployed behavior or production readiness.
- **Recorded in a repository report:** a statement made by the project's evidence documents. It was not independently rerun while preparing this specification.
- **Proposed:** a requirement or design introduced by this specification.
- **Planned in the repository:** a task or architecture document exists, but its presence does not establish implementation.

### Priority and release terminology

| Label | Meaning |
| --- | --- |
| P0 | Required for a useful and safe first Modern release |
| P1 | A subsequent functional increment |
| P2 | An extension after the financial foundation and relevant controls are ready |
| M0 | Baseline audit, decisions, and implementation preparation |
| M1 | Modern Present and Past on shared financial infrastructure |
| M2 | Financial Events, a timeline, and manual planning |
| M3 | Forecasts, recurrence, scenarios, goals, and deeper analytics |
| M4 | Copilot and advanced input / small-business capabilities |

These priorities belong to this specification. They are **not** repository phase identifiers such as `P0-xx` or `P1-xx`. Releases express dependencies rather than committed calendar dates.

### Key terms

| Term | Meaning in this specification |
| --- | --- |
| Tenant | Organization context and isolation boundary |
| Workspace | A financial space within one tenant |
| Canonical record | The authoritative account or transaction identity, retaining source history |
| Financial Event | A product-level event that may represent a plan, observation, or financial change |
| Domain event | A technical message about a change; distinct from a Financial Event |
| BFF | Backend-for-frontend boundary used by browser sessions |
| RLS | Database row-level security |
| CAS | Revision-based compare-and-set protection against conflicting writes |
| Coverage | The known completeness of the relevant accounts, observations, or history |

<a id="verified-baseline"></a>

## 2. Verified repository baseline

The connected GitHub integration was used read-only during preparation of the original specification. Findings are fixed to:

- Repository: [`glinko/FinCopilot`](https://github.com/glinko/FinCopilot).
- Inspected branch: `main` at the time of the audit.
- Commit: [`291fdfdef6643f6ba5b854ea160721ce204d3207`][R1].
- Audit date: December 7, 2026.

This English edition reuses that pinned audit; it does not claim that the branch head or deployed runtime has been checked again. The authenticated public-site flows were not tested. No repository files were changed.

| Area | Evidence at the inspected snapshot | Implication for Modern |
| --- | --- | --- |
| Application shell | Navigation contains Today, Understand, Future, Review, Journey, Ask AI, Accounts, and Settings; desktop sidebar and mobile menu exist. [R3] [R20] | Treat this shell as the Classic baseline. “Classic” is a product designation here, not a verified existing mode setting. |
| Financial UI | Today and Accounts mount `DemoPanel`, which reads scoped synthetic accounts, transactions, and cash summary. [R4] [R5] | Reusable foundation exists, but it is not a complete financial dashboard. |
| API and domain | Account, balance, transaction, classification, allocation, and cash-summary contracts exist, with exact Money and revisions. [R6] [R7] [R8] [R19] | Reuse the same contracts in both interfaces. |
| Source identity and synchronization | P1-13 transaction identity / reconciliation and P1-14 balance observations have implementation contracts. [R9] [R8] | Preserve provenance, history, source selection, and separate readiness dimensions. |
| FinGoal enrichment | P1-15 stores selected category, recurrence, and tag observations without changing a confirmed classification. [R10] | UI categorization, internal taxonomy, and review precedence require additional work. |
| Future and Copilot | The inspected `SectionPage` displays unavailable-feature placeholders for these areas. [R4] | Full forecasts, scenarios, and conversational Copilot are proposed capabilities. |

The main integration report records **15 verified closed Phase 1 steps**. It distinguishes source-only **P1-15 / schema 0023** from the recorded deployed **P1-14 / schema 0022 synthetic review runtime**. This is report-based evidence, not a fresh runtime verification. [R17] [R2]

<a id="reuse-boundaries"></a>

## 3. Reuse boundaries and implementation readiness

| Reuse | Adapt or agree | Add as proposed capability |
| --- | --- | --- |
| BFF sessions, tenant/workspace providers, generated API client | UI preference persistence, routes, shared request invalidation | Modern shell with Past / Present / Future |
| Money, canonical accounts and transactions, revisions | Server filters, chronological ordering, stable pagination, history readers | Financial Event model and plan-to-actual links |
| Cash summary and `BalanceView` | Separate liquidity / assets / liabilities aggregates and data quality presentation | Timeline and scenario projections |
| Classification and allocation APIs | Taxonomy, precedence, automatic suggestions, conflict review | Forecast engine and contextual Copilot |

### Dependencies in the existing implementation plan

In the inspected snapshot, **P1-16 taxonomy**, **P1-18 domain event delivery**, and **P1-20 financial API / frontend** are marked proposed drafts with implementation pending. They are dependencies and coordination points. [R11] [R12] [R13]

Two distinctions must remain explicit:

1. **Financial Event lifecycle is not P1-18.** P1-18 concerns transactional outbox messages and recoverable delivery.
2. **Plan-to-actual matching is not P1-13.** P1-13 concerns evidence-based canonical identity of bank records.

Do not relabel these existing mechanisms as completed product planning functionality.

### First useful vertical slice

M1 provides the Classic / Modern switch, Present with honest cash summary and accounts, and Past with transactions and manual classification. Future remains visible with a truthful availability state until M2 is ready.

Before releasing M1, reconcile its scope with P1-20 and applicable privacy / readiness prerequisites, including the relevant P1-21 work. This specification does not waive existing foundation dependencies.

<a id="navigation"></a>

## 4. Navigation and Classic / Modern switching

Modern uses three primary temporal perspectives instead of a large persistent sidebar. Tenant, workspace, settings, privacy, help, and the interface switch remain accessible through the shared top bar or menu. [C1] [R20]

| Current Classic destination | Proposed Modern destination | Context mapping |
| --- | --- | --- |
| Today, Accounts | Present and account detail | Preserve the authorized account ID when meaningful. |
| Review, Understand | Past, transactions, and analysis | Preserve supported period and filters. |
| Future, Journey | Future, plans, and goals | Preserve authorized scenario / event IDs where available. |
| Ask AI | Contextual Copilot panel | Copilot is not a fourth temporal tab. |
| Settings | Shared settings | Maintain one settings and permissions system. |

### Entry and URL behavior

Proposed routes:

```text
/modern/present
/modern/past
/modern/future
```

- Existing Classic URLs continue to work.
- Ordinary “Open application” entry in Modern opens **Present**.
- An authorized deep link opens its requested object or perspective.
- Refreshing Past or Future preserves that URL rather than redirecting to Present.
- Back and Forward restore valid navigation state.
- Onboarding and lack of access take precedence over the default dashboard.

### Persisting the interface choice

Propose a server-side `interface_mode` preference, `classic` or `modern`, scoped to **user + tenant**. Existing users default to Classic. After explicit selection of Modern, ordinary entry opens Present. The preference applies across desktop and mobile and grants no financial permission.

On a preference-save failure, display the error; the local selection may remain for the current session. Do not report persistence that did not succeed.

Switching preserves the authorized scope and supported filters through a shared context model. An unsaved edit offers save or discard before leaving. When no equivalent destination exists, open the corresponding overview and explain the fallback. Disabling Modern by capability flag returns the user to Classic without migrating financial records.

<a id="dashboard-present"></a>

## 5. Desktop Present — the default screen

[![Illustrative desktop Present dashboard with observed balances, accounts, data quality, and contextual Copilot](assets/present.png)](assets/present.png)

*Figure 1. Proposed Present dashboard. All values and account names are synthetic.*

The primary task is understanding **actual financial position and the quality of its evidence**. Show current and available balances separately, with currency, source, observation time, and synchronization state. Debt and available credit are separate from cash.

| Block | Interaction and required limitation |
| --- | --- |
| Known cash | Drill into contributing accounts; show account coverage when observations are missing. |
| Assets, liabilities, and net worth | Display only supported valuations; otherwise show “Insufficient data” or an explicitly partial result. |
| Needs attention | Open filtered Past review or a Future plan. Upcoming plans do not enter actual balances. |
| Copilot | Use the selected scope, authorized accounts, and `as_of`; explain sources without declaring partial cash safely spendable. |

M1 does not need every eventual widget. Use per-currency / ownership cash summary, accounts, and data quality first. Net worth and investments follow the relevant domain models and valuation contracts.

<a id="dashboard-past"></a>

## 6. Desktop Past — facts, categorization, and review

[![Illustrative desktop Past dashboard with transaction filters, review statuses, and a contextual category suggestion](assets/past.png)](assets/past.png)

*Figure 2. Proposed Past dashboard. Values are synthetic.*

Primary flow: **find a transaction → open detail → inspect source facts and proposed interpretation → confirm a category or allocation → see the change in both interfaces**. Decision history is available from the detail view.

| Area | Required behavior |
| --- | --- |
| Search and filters | Execute period, account, amount, merchant, category, status, and review filters on the server. Do not download all history to filter locally. |
| Automatic categorization | Distinguish provider labels, internal rule / model suggestions, and user-confirmed classifications. Expose provenance and known confidence. |
| Bulk review | Preview the exact selection and count; distinguish current page from all matching results. Return per-object conflicts. |
| Events and reports | Include relevant historical events, plan-to-actual links, and reports; do not automatically classify an internal transfer as spending. |

M1 supports review of one transaction at a time. Rules, bulk actions, duplicate detection, and deeper analysis depend on their server contracts and taxonomy readiness.

<a id="dashboard-future"></a>

## 7. Desktop Future — plans and possible outcomes

[![Illustrative desktop Future dashboard with a baseline forecast, purchase scenario, upcoming events, and contextual Copilot](assets/future.png)](assets/future.png)

*Figure 3. Proposed Future dashboard. The chart is schematic; no probability or accuracy guarantee is implied.*

Combine upcoming events, 30 / 60 / 90-day horizons, a baseline, alternative scenarios, and goals. Always expose the calculation date, opening balance, assumptions, and data coverage.

| Block | Required behavior |
| --- | --- |
| Chart and summary | Separate actual observations from projections at Today. A horizon change does not alter source facts. |
| Upcoming events | Label predicted, confirmed, overdue, and cancelled items; link to the underlying plan and evidence. |
| Scenario | Store a separate branch of assumptions such as a purchase, lower income, or increased recurring costs. Actual accounts remain unchanged. |
| Risk | Show the date and amount of a cash shortfall or reserve breach, with contributing flows. Incomplete forecasts cannot imply absence of risk. |

Sequence: manual events in M2, deterministic forecasting in M3, evaluated recurrence models, then AI explanations in M4. Missing capabilities must not be replaced by invented results.

<a id="dashboard-mobile"></a>

## 8. Mobile — daily control and quick actions

[![Illustrative English mobile Past, Present, and Future dashboards with bottom navigation and Copilot access](assets/mobile.png)](assets/mobile.png)

*Figure 4. Mobile perspectives keep the same Past / Present / Future order. Ordinary Modern entry opens Present.*

Mobile is a single-column experience. Convert desktop transaction tables into cards, and open detail in a dedicated screen or sheet. Put complex filters in an explicitly applied / resettable panel. Data and permissions remain the same as desktop; information density changes.

Copilot opens as a sheet or full-screen surface from any perspective. Closing it restores the same list position, filters, and invoking focus. Keyboard and safe-area handling must keep input, submission, and confirmation controls usable. Changing workspace updates context and prevents old answers appearing under a new scope.

Swiping between perspectives is optional after evaluating conflicts with charts and system Back gestures. Bottom navigation remains available independently of gestures. Verify 320 / 390 / 768 px widths, keyboard interaction, screen readers, orientation changes, and an explicit mobile bulk-selection mode.

<a id="ui-states"></a>

## 9. UI states, accessibility, and design system

| State | Required behavior |
| --- | --- |
| Loading | Skeleton or loading status; never substitute zero for an unknown amount. |
| Empty | Distinguish no accounts, no observations, and no filter results; offer an appropriate next action. |
| Partial / stale | Expose coverage, `as_of`, unknown timestamps, and affected sources. Authorized stored data may remain available with a clear qualification. |
| Error / offline | Do not silently switch to demo. Bound retries; check an unknown write outcome before retrying. |
| Forbidden / revoked | Close inaccessible detail and clear related caches and drafts without revealing foreign-object existence. |
| Unavailable capability | Explain what is unavailable. Missing AI, a provider, or forecasting must not block ordinary accounting. |
| Synthetic | Keep a persistent synthetic / demo label and scoped dataset boundaries. |

### Visual system

Modern changes information architecture while reusing tenant brand tokens, shared components, and exact financial formatting. Use the current system-font approach, readable contrast, dense desktop tables, and mobile cards. Light and dark themes are a target contract. New fonts and final visual identity require a UX decision.

The existing UI foundation describes focus, skip links, 44 px targets, reduced motion, and truthful data states. It provides a baseline rather than full accessibility conformance evidence. [R14]

### Accessibility acceptance

- Every action is available without a mouse.
- Tabs expose correct semantics and selected state; focus remains visible and returns after a dialog or sheet closes.
- Meaning does not depend on color alone.
- Charts include a textual summary or tabular alternative.
- At 200% zoom, content and actions remain usable.
- Check contrast, screen-reader behavior, both themes, and both interface modes separately.

<a id="financial-event"></a>

## 10. Financial Event — proposed model

A Financial Event connects meaning across time while retaining the distinction between **a plan, an observation, and an interpretation**. This proposed model does not replace a canonical transaction, balance observation, or technical outbox message.

| Field group | Proposed minimum contract |
| --- | --- |
| Identity and scope | `event_id`, `tenant_id`, `workspace_id`; nullable `account_id` only with proven source access |
| Economic meaning | `kind`: `income`, `expense`, `transfer`, `obligation`, `valuation`, `rate_change`, or `other`; nullable Money when the amount is unknown or inapplicable |
| Time | Local `scheduled_date`; `occurred_at` only when a timestamp is known; timezone and date precision; creation / update times never substitute for event time |
| Lifecycle | `status`: `predicted`, `confirmed`, `observed`, `reconciled`, `cancelled`, `expired`; separate `review_state` |
| Provenance | `origin`: `manual`, `rule`, `model`, `provider`; `source_refs`, source revisions, nullable model version / confidence, assumptions version |
| Fulfillment | Authorized transaction links with pinned revisions, matched amount, and evidence; retained plan version for comparison |
| Version and scenario | `event_revision`; nullable `scenario_id`; `series_id` and `occurrence_key` for recurring events; audit actor, timestamp, and reason |

### Cash and non-cash events

- Salary and rent affect cash flow when supported by actual execution evidence.
- Asset revaluation affects net worth but does not create cash.
- An interest-rate change affects future calculations without being a transfer itself.
- An invoice may create a receivable or obligation; revenue and profit require an agreed accounting model.

An event with unknown currency, amount, or applicable ownership does not enter an unsupported aggregate. Deleting a plan never deletes bank history. Agree retention, audit, and deletion contracts before migrating new event data.

<a id="event-lifecycle"></a>

## 11. Financial Event lifecycle

[![English Financial Event lifecycle showing predicted, confirmed, observed, and reconciled states, with cancellation and expiry](assets/lifecycle.png)](assets/lifecycle.png)

*Figure 5. Simplified lifecycle. Direct import into Observed and cancellation without fulfillment are valid paths.*

| Transition | Initiator and condition | Effect |
| --- | --- | --- |
| Predicted → Confirmed | User checks date, amount, and account; expected revision matches. | Retain the plan version. Do not change a balance. |
| Predicted / Confirmed → Observed | An authorized actual source observation exists. | Create a match candidate or leave the fact unmatched; preserve the forecast history. Present uses source observations. |
| Observed → Reconciled | A proven unambiguous match or explicit user confirmation exists. | Store the link and variance. Do not create another transaction. |
| Predicted / Confirmed → Cancelled | Explicit cancellation with expected revision. | Exclude from future calculations; retain audit history. |
| Predicted / Confirmed → Expired | Due date and an agreed grace period have passed without matched evidence. | Label “Not confirmed by an actual transaction”; absence of a match does not prove non-execution. |
| Linked record → Needs review | Source correction, removal, or access change affects the link. | Set `review_state=needs_review`; preserve history and recompute permitted projections. Do not resurrect removed facts. |

**Example:** expected salary of USD 2,450 → confirmed plan → bank observation → matched historical transaction in Past. Present changes through authoritative balance observations. Linking the plan does not add the salary a second time.

<a id="timeline"></a>

## 12. Financial Timeline and plan-to-actual matching

Timeline is a shared projection of authorized facts, plans, and scenario events. Past emphasizes history; Present emphasizes the current position and nearby transitions; Future emphasizes upcoming events and calculated outcomes. Changing the period or account preserves scope.

| Timeline element | Display and interaction |
| --- | --- |
| Historical fact | Solid marker with a “Fact” label; open its canonical transaction or observation. |
| Today / `as_of` | Distinguish today's calendar position from the latest reliable observation time. |
| Confirmed plan | Explicit “Confirmed plan” label; open plan details and change history. |
| Prediction | Dashed marker and “Predicted” label; show assumptions, provenance, and unknown values. |
| Scenario event | Scenario label; excluded from actual position and the baseline unless explicitly promoted under its own contract. |
| Matched plan and actual | One semantic card with plan, actual, and variance; expand to the two underlying records. |

### Matching rules

Restrict candidates by tenant, authorized workspace / account, currency, direction, and time window. Equal amounts and dates alone do not prove identity. M2 proposes candidates for **manual confirmation**. Automatic matching in M3 requires a verified deterministic identity rule and current authorization.

M2 supports **one occurrence to one posted transaction**. Partial payments, multiple captures, refunds, transfers, and cross-currency matches require review and an explicitly expanded linking model. Until that model is available, keep ambiguous cases visible and unresolved.

Preserve P1-13 rules for bank identity, pending / posted continuity, duplicates, and aliases. A product planning link cannot bypass those source-evidence requirements. [R9]

Protect concurrent matching with unique active-link constraints and expected revisions. Unlinking retains audit history. A source correction invalidates the previous comparison, triggers review, and recomputes the forecast without double counting.

<a id="forecasts"></a>

## 13. Forecasts, budgets, goals, and scenarios

The first forecasting version is deterministic and reproducible. Calculate separately for each currency and authorized grouping:

```text
closing_balance(day)
  = anchor_observed_balance
  + sum(eligible_future_cash_flows_up_to_day)
```

Each result pins scope, `as_of`, input revisions, horizon, timezone, and assumptions.

### Preventing double counting

Choose an authoritative anchor balance. Include only flows after a proven cutoff that have not already entered that balance. If the cutoff is unknown or observations conflict, mark the result partial or unavailable. Do not blindly subtract every pending transaction. Remove fulfilled matched occurrences from remaining future flows.

| Input | Inclusion rule |
| --- | --- |
| Confirmed plan | Include once per occurrence in the baseline. Confirmation does not guarantee bank execution. |
| Recurrence prediction | Separate, switchable assumption layer. Do not create another salary when a confirmed occurrence already exists. |
| One-off purchase or income shock | Apply only to the selected scenario as a delta from the same baseline version. |
| Transfers and credit | Consider account-level cash effects; exclude internal transfers from group income / expense where appropriate. |
| Budget | A period spending limit, separate from the actual amount of money available. |
| Goal | Target amount, date, and reserve / funding assumptions; planned contributions are separate from actual progress. |

### Reproducible QA example

| Component | USD |
| --- | ---: |
| Opening observed cash | 8,420 |
| Planned income | +2,450 |
| Required payment | −900 |
| Other planned expenses | −1,500 |
| Baseline closing balance | **8,470** |
| Additional scenario purchase | −3,000 |
| Scenario closing balance | **5,470** |

Event ordering determines the minimum balance; it cannot be derived from the closing value alone. A USD 7,000 reserve in the illustration is a user-selected parameter, not general financial advice.

### Uncertainty and evaluation

Present baseline, optimistic, and stress cases as **assumption sets**. Do not label them statistical confidence intervals without backtesting and calibration. When accuracy has not been measured, say so. Sparse history disables automatic recurrence and offers manual planning.

Forecast evaluation uses rolling historical cutoffs without future-data leakage. Report horizon-specific error, recurring-pattern quality, data coverage, and false cash-shortfall alerts. A projection with poor coverage cannot support a confident “no risk” message.

<a id="copilot"></a>

## 14. Contextual Copilot

| Perspective | Context and example question | Permitted result |
| --- | --- | --- |
| Past | Period, filters, and authorized selected transactions. “Why did spending increase?” | Explanation with source transactions, a category suggestion, or navigation with filters. |
| Present | Authorized accounts, currency, `as_of`, and coverage. “How much liquidity do I have?” | Shared-domain calculation, sources, limitations, and missing observations. |
| Future | Forecast version, scenario, horizon, and plans. “What if income falls by 20%?” | Draft scenario and calculated delta with visible assumptions. |

### Observe → Explain → Propose → Confirm → Execute

1. **Observe:** identify a change or task from authorized evidence.
2. **Explain:** connect the signal to inspectable sources.
3. **Propose:** show a specific, reviewable action.
4. **Confirm:** display object, before / after values, scope, and consequences.
5. **Execute:** recheck permissions and revisions, perform the authorized operation, update both interfaces, and retain audit evidence.

Rejecting a proposal leaves data unchanged. A model does not calculate authoritative Money, write bank facts, or directly execute financial transfers.

Context consists of tenant / workspace, period, selected IDs, and relevant revisions. It does not default to the full financial history. Clear active context on a scope change; source links recheck access when opened. A narrow deterministic tool supplies financial numbers. Missing data produces a clear limitation instead of an invented conclusion.

### Launch boundary

AI is unavailable in the inspected UI. ADR-011 is a **proposal**, defining separate data rights, minimization, and consent requirements rather than an implemented AI integration. [R4] [R15]

M4 requires the appropriate provider rights, purpose-specific consent, privacy / deletion rules, and security evaluation. Ordinary accounting and manual planning remain functional before that launch. Copilot receives no money-movement authority, broad SQL access, or tax-decision authority.

<a id="shared-architecture"></a>

## 15. Shared architecture

[![English architecture diagram showing Classic and Modern sharing one BFF, typed API client, financial domain, authorization, and PostgreSQL](assets/architecture.png)](assets/architecture.png)

*Figure 6. Proposed shared architecture. Both presentation modes consume one authorized financial system.*

Retain the modular monolith. Add a Modern shell and shared view models / adapters in `apps/web`. Put common amount, freshness, provenance, and state components in `packages/ui`. Reuse the generated client and BFF; the browser cannot choose an arbitrary upstream provider or receive provider credentials.

| Layer | Responsibility |
| --- | --- |
| Shared financial data | Canonical source facts, balances, classifications, and allocations. No separate Modern ledger. |
| Projections | Present summary, Timeline, and Forecasts consume authorized sources with pinned versions. Calculated results may have their own derived storage. |
| Cache and invalidation | Key by actor, tenant, session generation, scope, filters, and relevant revisions. Writes invalidate both interfaces; authorization changes clear affected state. |
| Background work | Expensive forecasts use bounded jobs with status and renewed access checks. Outbox changes are atomic with source mutations; delivery readiness remains separate. |

Scenarios store assumptions rather than copies of bank records. Shared domain functions own exact money calculations; the UI formats minor-unit strings without converting them through JavaScript `Number`. A redesign does not require new microservices or a new ledger.

<a id="existing-api"></a>

## 16. Existing APIs to reuse

These are verified source contracts, not a claim of current public runtime availability. Paths below are under `/api/v1`. [R6] [R7] [R8]

| Method and path | Modern use | Limitation |
| --- | --- | --- |
| `GET /accounts`, `GET /accounts/{id}` | Present account list / detail | A workspace name does not determine legal ownership or source permission. |
| `GET /accounts/{id}/balances` | Observed balances and provenance | Current and available can be null; credit is separate. |
| `GET /summary/cash` | Known cash grouped by ownership and currency | Not net worth or safe-to-spend; expose coverage and freshness. |
| `GET /transactions`, `GET /transactions/{id}` | Past list and canonical detail | Current source facts; detail includes effective classification and active allocations. |
| `POST /transactions/{id}/classification` | Confirmed manual interpretation | Requires source and classification revisions; does not change bank amounts. |
| `POST /transactions/{id}/allocations` | Workspace / purpose allocations | Requires source and allocation revisions; exact conservation of Money. |

### Shared request contract

Use cookie / BFF identity, `X-Tenant-Id`, and `X-Session-Generation`; retain Origin / CSRF protection for writes. Use `mode=workspace` with the selected workspace, or authorized `mode=unified` within one tenant. DTOs carry authoritative `tenant_id`. Reject stale-generation and foreign-tenant responses in the UI.

The existing list bounds are `limit=1–100` and `offset=0–10000`. Full Past requires server-side chronological sorting, filters, and search. The current UUID order must not be presented as a complete chronology, and sorting one client page is not equivalent to sorting all results.

Regenerate OpenAPI and the API client together. Preserve existing contracts. Modern should not introduce a parallel `/modern-api` or duplicate financial rules.

<a id="proposed-api"></a>

## 17. Proposed API extensions and write behavior

The routes below are **design proposals**, not implemented API claims. Agree exact names before development; preserve their semantics.

| Proposed route | Minimum contract |
| --- | --- |
| `GET/PATCH /me/ui-preferences` | `interface_mode`, expected preference revision, user + tenant scope; no financial grant |
| Extended `GET /transactions` | Server date / category / status / search filters, stable ordering and cursor; authorized counts only when bounded and justified |
| `GET/POST /financial-events`, `PATCH /financial-events/{id}` | Plans, occurrences, cancellation, event revision, request identity, audit, and scenario isolation |
| `POST /financial-events/{id}/matches` | Evidence-based transaction link, both expected revisions, unique active link, and conflict review |
| `GET /timeline` | Stable pagination, event type / status, authorized source links; no financial payload in the cursor |
| `POST /forecasts`, `GET /forecasts/{id}` | Pinned inputs, status, coverage, result version, bounded asynchronous work, and invalidation on revocation |
| `GET/POST/PATCH /scenarios` | Baseline version plus assumption deltas; independent lifecycle without ledger mutation |
| `POST /copilot/queries`, `POST /copilot/actions/{id}/confirm` | Narrow scoped tools; proposal and confirmation separated, with renewed authorization |

### Existing classification write example

```json
{
  "source_revision": 7,
  "classification_revision": 2,
  "purpose": "personal",
  "category": "groceries",
  "economic_type": "expense",
  "tax_review_status": "not_reviewed"
}
```

The server creates a confirmed interpretation. The UI cannot submit trusted tenant, actor, provenance, or confidence values.

### New write requirements

For new operations, propose an immutable `request_id` / argument-digest receipt plus `expected_revision`. Repeating identical arguments returns the prior result. Reusing an identity with different arguments returns a conflict.

| Outcome | Required client response |
| --- | --- |
| `409` | Reload and show the conflicting revision / differences; do not overwrite silently. |
| `422` | Show a bounded validation or financial-constraint error. |
| `401/403` | Handle session, identity, or CSRF failure through the shared boundary. |
| `404` for an inaccessible object | Do not reveal foreign-object existence. |
| Timeout with unknown write outcome | Resolve server outcome before retrying; do not assume legacy endpoints are idempotent. |

<a id="migration"></a>

## 18. Migration, compatibility, and rollback

| Step | Action | Required evidence |
| --- | --- | --- |
| 1. Contracts and baseline | Pin source / runtime versions, routes, APIs, access rules, and dependencies. | Reuse / gap matrix and owned open decisions. |
| 2. Additive schema | UI preferences first; Events, links, scenarios, and forecasts later with tenant FKs, revisions, and RLS. | Old client remains compatible; existing ledger is preserved. |
| 3. Dual shells | Gate Modern by capability flag; existing users default to Classic. | Both shells read identical canonical IDs and amounts. |
| 4. Synthetic pilot | Synthetic datasets, mobile / desktop, errors, access checks, and opt-in groups. | Critical flows and rollback are demonstrated. |
| 5. Controlled expansion | Enable each capability only after API, data, privacy, and operational readiness. | No UI promise of unavailable provider / forecast / AI capability. |
| 6. Rollback | Disable Modern and new consumers; return to Classic while retaining plans and audit. | No destructive schema downgrade or loss of ledger history. |

### No implicit data conversion

Do not automatically turn historical transactions into future commitments. Do not recalculate confirmed classifications merely because Modern is enabled. UI preference changes neither consent nor provider activation. Classic history is never copied into a separate Modern history store.

### Migration and recovery tests

On isolated resources, verify upgrades from the actual supported schema, preservation of IDs / Money / revisions, runtime-role RLS, old-client compatibility, capability-unavailable states, and protected restore.

Application rollback must work without a destructive database downgrade. A broken additive migration uses a reviewed forward fix or verified protected recovery.

Forecast jobs, caches, exports, and derived data must honor revoke / delete and prevent replay or restore from resurrecting deleted records. Source publication, database migration, worker / provider activation, and user-facing rollout have separate readiness records.

<a id="security"></a>

## 19. Security and non-functional requirements

Reuse tenant / workspace / source boundaries, current consent, BFF sessions, and RLS. Tenant administration does not grant access to another owner's financial sources. Accountant / Viewer roles are not implemented financial grants in the inspected contract. [R16]

| Risk | Required control and verification |
| --- | --- |
| Cross-tenant or stale-scope disclosure | Authorize lists, detail, counts, search, exports, jobs, and caches. Clear state on switch / logout / revocation; late responses cannot restore old scope. |
| Permission expansion through links | Event links, allocation destinations, and scenarios never expand source access. Recheck on read and write. |
| Mutation of bank facts | Restrict write DTOs; exact Money, optimistic concurrency, separate source facts / interpretation / forecast. |
| AI disclosure or prompt injection | Separate external-processing permission; minimal fields and authorized tools. Provider text and prompts are untrusted data. |
| Sensitive telemetry | No amounts, merchants, prompts, tokens, raw payloads, or private IDs in product analytics. Allow bounded counters, status, and durations. |
| Revocation, retention, and restore | Recheck permissions before job reads / result publication. Include new derived objects in export / deletion contracts; do not invent a retention period. |

### Proposed performance budgets to baseline in M0

On an agreed synthetic workspace with **100,000 transactions**:

- List API p95: **≤ 800 ms**.
- First useful Present on the agreed mobile test profile, p95: **≤ 2.5 seconds**.
- Switching an already loaded perspective: **≤ 300 ms**.

These are proposed targets, not measured project properties. Record device, network, volume, cache state, and sample size.

Read authorized stored history without calling a provider merely to open a page. Refresh is a separate bounded operation with status. Forecasting does not block the main screen. Agree queue, timeout, horizon, and scope limits using measurements.

<a id="testing"></a>

## 20. Testing and Definition of Done

| Level | Essential scenarios | Story coverage |
| --- | --- | --- |
| Unit / domain | Exact Money, null versus zero, currencies, event transitions, occurrence deduplication, scenario delta, balance cutoff | NOW, FUT, PAST-07 |
| API / PostgreSQL | Non-bypass runtime-role RLS; foreign IDs / counts; revoked consent; CAS; atomic matching / outbox; migrations / restore | MOD-04, GOV-01, OPS-01 |
| Client / contract | OpenAPI drift, old / new clients, stale generation, optional fields, unknown-enum strategy | MOD-01–04, OPS-02 |
| Desktop E2E | Entry → Present → Past → classification → Classic; plan → fact → match without double counting | MOD, PAST, FUT-01/07 |
| Mobile E2E | 320 / 390 / 768 px, touch / keyboard, navigation, sheets, focus return, slow or failed writes | MOB-01/02, AI-05 |
| Forecast evaluation | Rolling-origin backtesting, horizon error, false shortfall alerts, coverage and recurrence | FUT-02/04/05/06 |
| AI evaluation | Source of each number, missing-data handling, injection, stale scope, confirmed tool execution | AI-01–05 |
| Regression / operations | Classic, hosted identity, source isolation, upgrade / rollback, replay, accessibility, performance | All P0, OPS-01/02 |

### Release Definition of Done

- Every release P0 story has reproducible evidence tied to a source revision; critical access, data-loss, and calculation defects are closed.
- Relevant backend / frontend, real PostgreSQL integration, generated contract, production build, and browser checks pass. Missing mandatory environments are recorded rather than described as passing.
- Classic and Modern agree on IDs, amounts, and permissions; errors, empty / partial data, scope switching, and rollback are verified.
- Desktop / mobile UX is accepted, and API, schema, and operational documentation are current.
- Source acceptance and runtime rollout are recorded separately.

These are future development checks. Project code, repository suites, and deployed-site behavior were not executed as part of document authoring.

<a id="user-stories"></a>

## 21. User stories and acceptance criteria

The following **44 stories** form a proposed backlog. Existing API support does not establish Modern implementation. Apply shared access, exact-money, error-state, and privacy requirements to every story. Unchecked criteria indicate requirements, not completed tests.

### 21.0. Interface modes and shared context

#### MOD-01. Switch between Classic and Modern

**Priority:** P0. **Release:** M1.

As a user, I want to choose the familiar or temporal interface so I can work with the same finances in my preferred way.

- [ ] The switch is available on desktop and mobile and preserves authorized scope.
- [ ] A successfully saved choice is restored in the next session.
- [ ] Unsaved drafts are handled explicitly, and preference-save failure is visible.

#### MOD-02. Open Present on ordinary entry

**Priority:** P0. **Release:** M1.

As a Modern user, I want to start with my actual financial position so I can assess the current situation immediately.

- [ ] Ordinary application entry opens Present.
- [ ] Authorized Past / Future deep links and refresh preserve their requested destination.
- [ ] Onboarding or lack of permission opens the appropriate safe flow.

#### MOD-03. Navigate across time without losing scope

**Priority:** P0. **Release:** M1.

As a user, I want to change perspective without selecting my financial space again.

- [ ] Tenant and workspace remain consistent between perspectives.
- [ ] Past period and filters are restored within the session.
- [ ] Back, Forward, and deep links work without exposing foreign IDs.

#### MOD-04. Share data and rules between interfaces

**Priority:** P0. **Release:** M1.

As a user, I want both interfaces to show identical amounts and decisions so I can trust them.

- [ ] The same canonical UUID produces the same Money values and revisions.
- [ ] A classification change appears in both interfaces after invalidation.
- [ ] Neither the mode switch nor a feature flag expands permission.

### 21.1. Financial spaces and data acquisition

#### ACC-01. Create and select financial spaces

**Priority:** P0. **Release:** M1.

As a user, I want to separate personal, household, and business contexts so I work with the right financial scope.

- [ ] Existing authorized flows create / select supported workspace types.
- [ ] Unified stays within one tenant and permitted sources.
- [ ] Scope changes clear old records and drafts; legal ownership is not inferred from workspace type.

#### ACC-02. Connect a supported account source

**Priority:** P1. **Release:** M2.

As a user, I want to connect a supported source so I can see its observations and readiness.

- [ ] The existing authorized connector flow is used; synthetic / demo states are explicit.
- [ ] Connected, authorized, synchronized, and enriched are separate states.
- [ ] Failure, repair, and disconnect do not claim full history or delete retained history.

#### ACC-03. Import a statement

**Priority:** P1. **Release:** M2.

As a user, I want to import a statement so I can add authorized history from an unsupported source.

- [ ] A pre-commit preview shows mapping, currency, signs, dates, errors, and duplicate candidates.
- [ ] Repeating a row under the agreed import identity does not duplicate the fact.
- [ ] Results report accepted / rejected rows and coverage; source files follow protected storage rules.

#### ACC-04. Track manual accounts and cash

**Priority:** P1. **Release:** M2.

As a user, I want to record cash and manual assets without a bank connection.

- [ ] Manual provenance and valuation date are always visible.
- [ ] Unknown or unsupported currency never receives an invented default.
- [ ] Corrections retain versions and do not masquerade as bank transactions.

### 21.2. Present

#### NOW-01. View observed account balances

**Priority:** P0. **Release:** M1.

As a user, I want to see known balances so I can assess my present financial position.

- [ ] Current and available values are separate, with currency and observation time.
- [ ] Null amounts display as unknown.
- [ ] Cash summary preserves ownership / currency groups and excludes confirmed canonical account copies.

#### NOW-02. Understand freshness and coverage

**Priority:** P0. **Release:** M1.

As a user, I want to understand data quality so I do not mistake stale or partial figures for complete evidence.

- [ ] Valued / total accounts, oldest relevant observation, and unknown timestamps are visible.
- [ ] Partial failure never turns available observations into an apparently complete total.
- [ ] Stale / partial states identify affected sources and are accessible to screen readers.

#### NOW-03. View assets and net worth

**Priority:** P1. **Release:** M3.

As a user, I want to see assets minus liabilities so I can understand my overall financial position.

- [ ] Every valuation has a source, date, and currency.
- [ ] Missing valuations produce an explicitly partial result or insufficient-data state.
- [ ] No cross-currency total appears without an agreed FX contract and dated rate.

#### NOW-04. Distinguish cash, debt, and credit

**Priority:** P0. **Release:** M1.

As a user, I want to distinguish my own funds from debt and credit so I can interpret liquidity correctly.

- [ ] Credit limits and available credit are not added to cash.
- [ ] Debt has a separate label and agreed sign semantics.
- [ ] Plans and predicted income are excluded from actual balances.

### 21.3. Past and categorization

#### PAST-01. Browse and filter financial history

**Priority:** P0. **Release:** M1.

As a user, I want to find transactions without downloading my entire history.

- [ ] Server-side date + ID ordering is stable across pages.
- [ ] Search and filters apply to the full authorized result set.
- [ ] Source-history gaps are labeled; an empty filter result differs from absent history.

#### PAST-02. Receive automatic category suggestions

**Priority:** P1. **Release:** M2.

As a user, I want category suggestions with provenance so I can review transactions faster.

- [ ] Provider labels and internal categories are distinguishable.
- [ ] Confidence and model version appear only when known.
- [ ] Late enrichment does not overwrite confirmed decisions; unknown values remain unknown.

#### PAST-03. Confirm or correct a category

**Priority:** P0. **Release:** M1.

As a user, I want to correct categorization so I control the interpretation of my transactions.

- [ ] The form submits source / classification revisions and exposes decision history.
- [ ] A conflict offers reload and comparison without silently replacing another version.
- [ ] Bank amount and date stay unchanged, and both interfaces receive the new interpretation.

#### PAST-04. Apply rules and bulk changes

**Priority:** P1. **Release:** M2.

As a user, I want reviewed rules for selected transactions so I can reduce repetitive work.

- [ ] Preview identifies the exact selection and proposed changes.
- [ ] Rules are versioned and do not displace confirmed choices without confirmation.
- [ ] Batch results report success or conflict per object without hidden partial success.

### 21.4. Historical analysis and supporting evidence

#### PAST-05. Review duplicates and anomalies

**Priority:** P1. **Release:** M2.

As a user, I want suspicious matches highlighted so I can verify history quality.

- [ ] Equal amounts / dates create a candidate rather than automatic deletion.
- [ ] Identity confirmation requires current access and revisions for both sources.
- [ ] Two identical purchases remain separate when the match is rejected.

#### PAST-06. Compare spending and income

**Priority:** P1. **Release:** M3.

As a user, I want period comparisons so I can understand financial changes.

- [ ] Periods, currency, timezone, and coverage are visible.
- [ ] Transfers, refunds, and credit repayment follow agreed economic-type semantics.
- [ ] Every aggregate drills into its authorized source transactions.

#### PAST-07. Allocate a transaction

**Priority:** P0. **Release:** M1.

As a mixed-use account owner, I want to allocate a transaction across authorized purposes and workspaces.

- [ ] Allocations exactly conserve source Money in the same currency.
- [ ] A source revision change sends the previous allocation into review.
- [ ] Allocation to a workspace does not disclose the entire source account.

#### PAST-08. Attach a receipt from mobile

**Priority:** P2. **Release:** M4.

As a mobile user, I want to attach a receipt to a transaction so I retain supporting evidence.

- [ ] Image storage and OCR follow separately authorized processing and retention rules.
- [ ] Extracted amount, date, and merchant remain a draft until reviewed.
- [ ] A repeated image does not automatically create another bank transaction.

### 21.5. Plans and forecasts

#### FUT-01. Create a future event manually

**Priority:** P1. **Release:** M2.

As a user, I want to plan income or expenditure so I can see upcoming commitments.

- [ ] Date, Money, origin, and status pass agreed validation.
- [ ] A saved event appears in Future and the Timeline.
- [ ] Creation or confirmation does not change an actual account balance.

#### FUT-02. Identify recurrence and subscriptions

**Priority:** P1. **Release:** M3.

As a user, I want recurring income and subscriptions identified so I can account for them in plans.

- [ ] A series has provenance, periodicity, evidence, and history coverage.
- [ ] The user can confirm, correct, or reject the series.
- [ ] Each occurrence enters the calculation once; a later model run does not duplicate it.

#### FUT-03. Distinguish plans, predictions, and facts

**Priority:** P1. **Release:** M2.

As a user, I want explicit event states so I understand the reliability of future information.

- [ ] Predicted, confirmed, and observed states differ visually and textually.
- [ ] Unknown confidence never receives an invented percentage.
- [ ] Overdue means missing actual confirmation, not proof of non-execution.

#### FUT-04. Forecast 30 / 60 / 90-day balances

**Priority:** P1. **Release:** M3.

As a user, I want possible future balances so I can assess plans before acting.

- [ ] Identical pinned inputs produce the same deterministic result.
- [ ] Anchor, horizon, `as_of`, assumptions, and coverage are visible.
- [ ] Matched occurrences and facts already included in the anchor are not counted twice.

### 21.6. Risks, scenarios, and execution

#### FUT-05. Detect a possible cash shortfall

**Priority:** P1. **Release:** M3.

As a user or business owner, I want early visibility of a shortfall so I can reconsider plans.

- [ ] Calculate the date / amount of negative cash and a breach of the user-selected reserve.
- [ ] Contributing scenario flows are inspectable.
- [ ] Partial data cannot produce “No risk”; alerts are deduplicated by relevant version.

#### FUT-06. Compare an alternative scenario

**Priority:** P1. **Release:** M3.

As a user, I want to model a purchase or income reduction so I can compare options before deciding.

- [ ] A scenario pins the baseline version and stores assumption changes separately.
- [ ] Comparison uses the same scope / horizon and shows minimum and closing balances.
- [ ] Saving or deleting a scenario does not change the actual ledger.

#### FUT-07. Match a plan to its actual transaction

**Priority:** P1. **Release:** M2.

As a user, I want to compare planned and actual execution so I can understand variances and forecasting accuracy.

- [ ] M2 offers candidates and requires explicit confirmation.
- [ ] Repeating a request does not duplicate the link; CAS and uniqueness protect concurrent writes.
- [ ] Source corrections trigger review and forecast recalculation without double counting.

#### FUT-08. Set budgets and goals

**Priority:** P1. **Release:** M3.

As a user, I want spending limits and a target goal so I can track progress.

- [ ] Scope, currency, period or target date, and target amount are explicit.
- [ ] Progress uses agreed classifications and exposes coverage.
- [ ] A planned contribution is not actual progress without an authorized factual source.

### 21.7. Contextual Copilot

#### AI-01. Ask within the current context

**Priority:** P2. **Release:** M4.

As a user, I want to ask questions from any perspective without re-entering filters.

- [ ] The active perspective, scope, and period are visible.
- [ ] Tools receive only authorized minimal context.
- [ ] A scope change clears active context and discards late answers.

#### AI-02. Explain results with sources

**Priority:** P2. **Release:** M4.

As a user, I want to verify an explanation against its sources so I can trust its reasoning.

- [ ] Each financial number is tied to a deterministic tool result and `as_of`.
- [ ] A source link opens only an authorized canonical object or result set.
- [ ] Insufficient data produces an explicit limitation rather than an invented conclusion.

#### AI-03. Generate a daily briefing

**Priority:** P2. **Release:** M4.

As a user, I want a short account of changes, upcoming plans, and review tasks.

- [ ] The briefing identifies scope, date, timezone, and inspectable sources.
- [ ] Actual facts and future assumptions remain distinct.
- [ ] Automatic delivery requires opt-in; regeneration does not duplicate a notification.

#### AI-04. Suggest spending improvements

**Priority:** P2. **Release:** M4.

As a user, I want evidence-based cost-saving options so I can choose an action myself.

- [ ] Suggestions cite a subscription or relevant history and expose assumptions.
- [ ] Estimated impact is computed by the shared domain in an identified scenario.
- [ ] Advice does not create payments or cancel commitments automatically.

### 21.8. Confirmation and mobile interaction

#### AI-05. Confirm or reject a proposed action

**Priority:** P2. **Release:** M4.

As a user, I want control over each Copilot-proposed change.

- [ ] Show the object, diff, scope, and consequences before execution.
- [ ] Rejection preserves data; confirmation rechecks current access and revisions.
- [ ] Repeated confirmation does not duplicate the effect, and audit history is available.

#### MOB-01. Check finances quickly on a phone

**Priority:** P0. **Release:** M1.

As a mobile user, I want to check accounts and recent activity with one hand.

- [ ] At 320 / 390 px there is no horizontal overflow or safe-area obstruction.
- [ ] Bottom navigation supports touch and screen readers.
- [ ] Returning from detail restores list position and filters.

#### MOB-02. Open Copilot on mobile

**Priority:** P2. **Release:** M4.

As a mobile user, I want to open the assistant from any perspective and return to my task.

- [ ] The sheet or full-screen surface is labeled and keyboard-operable.
- [ ] Closing restores focus to the invoking control.
- [ ] The virtual keyboard does not hide input, submission, or confirmation.

#### INP-01. Draft a transaction using text or voice

**Priority:** P2. **Release:** M4.

As a user, I want to describe a manual expense quickly and then verify the structured result.

- [ ] Voice requires explicit permission; text input remains available.
- [ ] Money, currency, and date appear in a reviewable draft.
- [ ] Cancellation writes nothing; saving records manual provenance and deduplicated request identity.

### 21.9. Small business

#### BIZ-01. Review revenue, expenses, and business result

**Priority:** P2. **Release:** M4.

As a business owner, I want a period result so I can assess operations.

- [ ] The report identifies its cash or accrual basis; absent an accounting model, call the result cash flow rather than profit and loss.
- [ ] Transfers, financing, and owner-related movements do not automatically become revenue.
- [ ] Aggregates expose their sources and coverage.

#### BIZ-02. Control operating expenses

**Priority:** P1. **Release:** M3.

As a business owner, I want cost categories and budget variance so I can control operating spending.

- [ ] Business purpose remains distinct from category and tax status.
- [ ] Mixed-use transactions contribute only the authorized allocated portion.
- [ ] Budget and actual comparison uses the same period and currency.

#### BIZ-03. Track receivables

**Priority:** P2. **Release:** M4.

As a business owner, I want expected receipts and overdue items so I can plan collection.

- [ ] Each invoice or obligation has a due date and outstanding amount.
- [ ] Receipts are explicitly linked and do not count revenue twice.
- [ ] Partial payments require the agreed extension of the matching contract.

#### BIZ-04. Grant limited accountant access

**Priority:** P2. **Release:** M4.

As an owner, I want to share only the necessary records with a specialist so I can protect personal finances.

- [ ] Keep the feature unavailable until a separate role and source-sharing contract exists.
- [ ] Negative tests deny unrelated personal history and neighboring tenants.
- [ ] Revocation clears affected active access, jobs, and caches and blocks further reads.

### 21.10. Business continuity and operations

#### BIZ-05. Estimate business runway

**Priority:** P2. **Release:** M4.

As a business owner, I want to estimate operating time at the selected spending rate so I can compare plans.

- [ ] Burn period, cash base, exclusions, and currency are visible.
- [ ] Zero or negative net burn does not produce an invented finite runway.
- [ ] Stress comparison uses the same baseline data.

#### GOV-01. Control processing and revocation

**Priority:** P0. **Release:** M1.

As a user, I want control over authorized processing so I can govern use of my data.

- [ ] UI mode does not replace financial-processing or external-AI consent.
- [ ] Revocation prevents display of inaccessible source data and derived results.
- [ ] Export, deletion, and restore contracts include new events and derived data before their release.

#### OPS-01. Roll out and roll back safely

**Priority:** P0. **Release:** M1.

As an operations engineer, I want gradual Modern enablement so Classic remains usable.

- [ ] The capability flag disables Modern without deleting the ledger or plans.
- [ ] Isolated upgrade / rollback preserves IDs, Money, and history.
- [ ] Source, schema, runtime, and capability versions are recorded separately.

#### OPS-02. Read stored history during a provider outage

**Priority:** P0. **Release:** M1.

As a user, I want to read authorized retained history when a provider is unavailable.

- [ ] Opening history does not trigger an external provider read.
- [ ] Synchronization failure is separate from local-data availability.
- [ ] The UI neither substitutes demo data nor claims complete history without evidence.

<a id="roadmap"></a>

## 22. Implementation roadmap and exit criteria

| Release | Scope and responsible roles | Exit criteria and dependencies |
| --- | --- | --- |
| M0 — Preparation | Audit baseline, routes / APIs, UX prototype, decisions D1–D5; product, UX, technical lead | Agree M1 scope and overlaps with P1-16 / P1-20 / P1-21; pin source / runtime and measurement baseline. |
| M1 — Shared foundation | P0 MOD stories, NOW-01/02/04, PAST-01/03/07, ACC-01, MOB-01, GOV-01, OPS-01/02; frontend, backend, QA | Shared Present / Past, safe switch, Classic regression, real PostgreSQL / RLS / browser evidence, rollback. Future remains truthfully unavailable until ready. |
| M2 — Planning | Event lifecycle, manual plans, Timeline, manual matching; categorization / rules after taxonomy readiness; manual / statement sources under their own readiness | Atomic transitions and matching, versions, no double counting, privacy cleanup; applicable P1-16/18/19/20/21 contracts reconciled. |
| M3 — Forecasting | Deterministic forecast, recurrence, risks, scenarios, budgets, goals, expanded Present and analysis | Reproducibility, backtesting, coverage, scenario isolation, and agreed performance evidence. |
| M4 — Copilot and extensions | Confirmed AI tools, explanations / briefings, receipt / voice input, advanced business reporting, receivables, roles, runway | Separate data / provider / AI rights, consent, security, and evaluation readiness; limited pilot before broad enablement. |

The team estimates effort and dates after M0, using actual staffing and unfinished financial-foundation dependencies. Modern rollout does not require simultaneous AI activation. Each release preserves a working vertical slice and a recovery path.

### Pilot metrics

Measure successful first Present views, time to review a category, navigation success, write conflicts, errors, and returns to Classic. Forecast metrics include coverage, horizon error, and false alerts. Collect only approved aggregate telemetry without financial content.

<a id="decisions"></a>

## 23. Decisions and delivery risks

| ID / priority | Decision or risk | Proposed position and decision point |
| --- | --- | --- |
| D1 / P0 | Classic definition and mode persistence | Existing shell; user + tenant server preference. Product and technical lead, M0. |
| D2 / P0 | M1 overlap with P1-20 and readiness / privacy gates | One shared API / component plan rather than duplicate implementation tracks. Technical lead, M0. |
| D3 / P0 | Manual / accountant / provider classification precedence | Preserve user correction rights; proposed accountant-first precedence requires an explicit decision. Domain owner before PAST-02/04. |
| D4 / P0 | Balance cutoff and observation quality | Conservative projection; unavailable when a reliable anchor is absent. Domain owner and QA before M3. |
| D5 / P1 | Retention, deletion, and restore of new data | Reconcile existing privacy contracts; do not introduce a new retention period through the UI design. Privacy / security owner before M2 schema. |
| D6 / P1 | Partial payments and automatic matching | M2 one occurrence to one posted transaction with manual confirmation; extend separately. Domain owner before M2 / M3. |
| D7 / P1 | FX, investment valuation, and net worth | Per-currency results with explicit gaps until separate valuation / FX contracts exist. Domain owner before NOW-03. |
| D8 / P2 | External AI / OCR / voice processing | Separate rights, consent, minimization, and policy; disabled until ready. Security and product before M4. |
| D9 / P2 | Profit and loss and accountant access | Separate accounting and source-sharing contracts; do not infer from cash flow or administrator role. Before BIZ-01/04. |

The main execution risks are confusing planned work with implemented capability, double-counting plan and actual, presenting partial cash as spendable, mixing tenant / workspace / source permissions, and duplicating financial business logic. Control these through the status matrix, shared domain functions, pinned revisions, and negative integration tests.

<a id="traceability"></a>

## 24. Traceability to the original user stories

All original US-01–29 and the temporal TIME / PAST / NOW / FUT / AI stories are retained by meaning. Priorities were revised against the inspected implementation: AI and advanced business capabilities follow the financial foundation.

| Original stories | Coverage in this specification |
| --- | --- |
| US-01, US-05 | ACC-01, MOD-03/04: create and separate financial spaces |
| US-02, US-03, US-04 | ACC-02/03/04: connector, statements, manual accounts |
| US-06, US-07, US-08, US-09 | PAST-01/02/03/04/05: transactions, categories, rules, duplicates |
| US-10, US-11 | PAST-08, INP-01: receipts, text / voice |
| US-12, US-13 | NOW-03, PAST-06: net worth and spending analysis |
| US-14, US-15, US-16, US-17 | FUT-04/05/02/06: forecast, risks, subscriptions, scenarios |
| US-18, US-19, US-20, US-21 | AI-01/02/03/04: questions, drivers, briefing, optimization |
| US-22, US-23 | AI-02/05: sources and confirmation |
| US-24, US-25, US-26 | BIZ-01/02, FUT-05: business result, operating costs, cash gap |
| US-27, US-28, US-29 | BIZ-03/04/05: receivables, accountant, runway |
| TIME-01, TIME-02 | MOD-02/03: default Present and preserved context |
| Original PAST-01/02/03 | PAST-01/02/03, FUT-07, section 12: history, review, plan / actual |
| Original NOW-01/02/03 | NOW-01/02/03/04: balances, freshness, assets, liquidity |
| Original FUT-01–05 | FUT-01/02/03/06/07: events, recurrence, states, scenarios, matching |
| Original AI-01 | AI-01–05 and MOB-02: context across all perspectives |

<a id="sources"></a>

## 25. Sources and evidence boundaries

Repository findings were inspected on **December 7, 2026** at the pinned commit. All repository file links below use that commit rather than a moving branch. Access to the private repository requires permission.

The full available referenced discussion and subsequent requests informed this document. Illustrations were authored for this specification. Their amounts, dates, account labels, and forecasts are synthetic.

Historical repository documents may describe older checkpoints. Source-code availability was assessed using the inspected implementation and the more recent main integration report. Source implementation is never equated with deployment or production verification.

### Product context and implementation evidence

| ID | Source |
| --- | --- |
| C1 | [Original discussion: FinCopilot dashboard concept][C1] |
| R1 | [Pinned main source snapshot][R1] |
| R2 | [README: source and review-runtime boundaries][R2] |
| R3 | [Current application navigation][R3] |
| R4 | [SectionPage: available panels and unavailable features][R4] |
| R5 | [DemoPanel: accounts, transactions, and cash summary][R5] |
| R6 | [Implemented financial HTTP routes][R6] |
| R7 | [Financial DTOs and exact Money][R7] |
| R8 | [Financial API contract and limitations][R8] |
| R9 | [P1-13 bank transaction lifecycle and canonical identity][R9] |
| R10 | [P1-15 FinGoal enrichment observations][R10] |

### Architecture and planned work

| ID | Source |
| --- | --- |
| R11 | [P1-16 internal taxonomy plan][R11] |
| R12 | [P1-18 domain event delivery plan][R12] |
| R13 | [P1-20 financial API and frontend plan][R13] |
| R14 | [UI Foundation: responsive states and accessibility baseline][R14] |
| R15 | [ADR-011 proposed AI data-access principles][R15] |
| R16 | [Workspace authorization and source privacy][R16] |
| R17 | [Main integration report and publication boundaries][R17] |
| R18 | [Future financial contracts][R18] |
| R19 | [Domain models: Money, source facts, classification, allocations][R19] |
| R20 | [Existing application shell][R20] |

### Team handoff

Resolve M0 decisions, then convert the selected release stories into owned and estimated implementation tasks. This document supplies target behavior and acceptance criteria. No repository changes, database migrations, deployment, public image hosting, or external-service activation were performed while preparing it.

[C1]: chatgpt-conversation://6b16d8a0-09fc-83ea-8d7a-dfbbbbb9197a
[R1]: https://github.com/glinko/FinCopilot/commit/291fdfdef6643f6ba5b854ea160721ce204d3207
[R2]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/README.md
[R3]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/apps/web/src/lib/navigation.ts
[R4]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/apps/web/src/components/section-page.tsx
[R5]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/apps/web/src/components/demo-panel.tsx
[R6]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/apps/api/src/fincopilot_api/finance_routes.py
[R7]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/apps/api/src/fincopilot_api/finance_contracts.py
[R8]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/docs/api/FINANCIAL_DOMAIN.md
[R9]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/docs/architecture/TRANSACTION_LIFECYCLE.md
[R10]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/docs/providers/FINGOAL_ENRICHMENT.md
[R11]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/docs/implementation/phase-01/P1-16_TAXONOMY.md
[R12]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/docs/implementation/phase-01/P1-18_EVENTS.md
[R13]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/docs/implementation/phase-01/P1-20_API_UI.md
[R14]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/docs/design/UI_FOUNDATION.md
[R15]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/docs/decisions/ADR-011-ai-data-access-principles.md
[R16]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/docs/security/WORKSPACE_ACCESS.md
[R17]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/docs/implementation/phase-01/reports/MAIN_HISTORY_INTEGRATION.md
[R18]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/docs/architecture/FUTURE_FINANCIAL_CONTRACTS.md
[R19]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/packages/financial-domain/src/fincopilot_financial_domain/models.py
[R20]: https://github.com/glinko/FinCopilot/blob/291fdfdef6643f6ba5b854ea160721ce204d3207/apps/web/src/components/app-shell.tsx
