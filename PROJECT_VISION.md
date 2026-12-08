# Financial Copilot
## Unified Personal and Small Business Financial Intelligence

| Document metadata | Value |
|---|---|
| Version | 0.2 |
| Date | December 1, 2026 |
| Status | Product vision and proposed architecture; not an approved implementation specification |
| Initial market | United States |
| Product | Read-only financial intelligence SaaS for individuals, households, independent professionals, and small businesses |

## 1. Executive summary

Financial Copilot is an AI-assisted platform designed to help people understand their finances, anticipate financial problems, and make better everyday decisions. It combines personal finance management, lightweight small business financial intelligence, and a unified view of the relationship between personal and business finances.

Traditional budgeting tools largely explain what has already happened. Financial Copilot should help users understand what is happening, why it is happening, what could happen next, and which actions they may wish to take.

The product should answer questions such as:

- How much can I realistically spend before my next paycheck?
- Why did my spending increase this month?
- Can I afford this purchase without compromising upcoming obligations?
- How much operating cash does my business have after upcoming expenses?
- How much money can I potentially take out of my business without creating a cash shortfall, subject to entity-specific restrictions?
- Am I accidentally using personal accounts for business purchases or business accounts for personal purchases?
- Which expenses should I document and discuss with my accountant as potential business deductions?
- What will my personal and business finances look like in three, six, or twelve months under different scenarios?

The main product is financial understanding, forecasting, and decision support. Business expense identification and tax readiness are valuable supporting features, not a pivot toward tax preparation or full-scale accounting software.

**Product principles:**

> Stop tracking money. Start understanding it.
>
> Know what you can afford before you spend.
>
> One financial picture. Clear personal and business boundaries.

## 2. Target customers and product modes

| Segment | Typical needs |
|---|---|
| Individuals and households | Spending awareness, recurring bills, cash-flow forecasting, savings goals |
| Freelancers and independent contractors | Irregular income, business expense recognition, tax reserve planning |
| Sole proprietors and gig workers | Mixed transactions, income volatility, receipt organization, expense separation |
| Small business owners, including LLC owners | Operating cash, recurring obligations, owner transfers, business expense review |
| People with multiple businesses or income streams | Entity-specific and consolidated views without double counting |
| Accountants and financial coaches | Client-authorized exports and review workflows, subject to access controls |

The onboarding experience should support three complementary modes:

1. **Personal:** Individual or household finances, including personal bank accounts, cards, and obligations.
2. **Business:** A selected business workspace, including its accounts, cash flows, expenses, and reserves.
3. **Unified:** A consolidated analytical view of authorized personal and business workspaces. Legal ownership, access permissions, and entity-specific balances remain intact. Consolidated visibility does not imply that business funds are available for personal use.

Users may connect multiple institutions and create multiple business workspaces. The first release should prioritize owner-operated businesses and sole proprietors rather than complex organizations with payroll, inventory, multiple shareholders, or accrual accounting requirements.

## 3. Financial data infrastructure

The proposed integration uses Plaid, FinGoal, and Quiltt. These products have overlapping capabilities, but their roles are complementary.

### 3.1 Plaid — financial account connectivity

Plaid provides connectivity to financial institutions and supports both personal and business financial management use cases. Relevant products can provide bank and card transactions, balances, merchant information, categorization, and recurring transaction information. Initial transaction history can extend to 24 months, depending on the institution and configuration. Access to certain endpoints or products may require separate approval.

Official documentation:

- [Transactions](https://plaid.com/docs/transactions/)
- [Business Financial Management](https://plaid.com/use-cases/business-financial-management/)
- [Transactions API](https://plaid.com/docs/api/products/transactions/)

### 3.2 FinGoal — enrichment and behavioral intelligence

FinGoal enhances financial data with merchant normalization, categorization, transaction tags, and consumer profile insights. Its published business-related transaction tags are particularly relevant to identifying possible entrepreneurial activity within personal or mixed-use financial data.

FinGoal classifications should be considered evidence or signals, not authoritative accounting or tax decisions.

- [FinGoal](https://fingoal.com/)
- [Business transaction tags](https://fingoal.com/blog/march-2024-product-updates)
- [FinGoal integration in Quiltt](https://www.quiltt.dev/integrations/enrichment/fingoal)

### 3.3 Quiltt — unified integration layer

Quiltt provides a common interface across supported connectivity and enrichment providers, including Plaid, MX, Finicity, Akoya, and FinGoal. It offers an account linking interface, session tokens, GraphQL and REST interfaces, and signed webhook events. Its enrichment integration can process synchronized transactions and expose enriched results and profile insights.

Quiltt is the proposed initial orchestration layer. Our internal financial model should remain provider-independent so that direct or alternative integrations can be added later.

- [Quiltt documentation](https://www.quiltt.dev/)
- [Supported integrations](https://www.quiltt.dev/integrations)
- [Transaction enrichment](https://www.quiltt.dev/guides/transaction-enrichment)
- [Connector](https://www.quiltt.dev/connector)
- [Webhooks](https://www.quiltt.dev/webhooks)
- [Pricing](https://www.quiltt.io/pricing)

### 3.4 Integration model

```mermaid
flowchart TD
    U[User] --> APP[Financial Copilot]
    APP --> API[Application API]
    API <--> Q[Quiltt]
    Q <--> P[Plaid or other configured aggregator]
    P <--> B[Authorized financial institutions]
    Q <--> FG[FinGoal enrichment]
    Q --> WH[Signed webhook receiver]
    WH --> SYNC[Synchronization and reconciliation workers]
    SYNC --> Q
    SYNC --> DB[(Normalized financial records)]
    DB --> IE[Financial Intelligence Engine]
    IE --> API
    API --> APP
```

The user authorizes access through an embedded connection flow rather than creating separate accounts with each vendor. The backend creates appropriately scoped provider profiles and short-lived connection sessions. Provider credentials remain server-side or within the provider's authorized connection flow.

The system must verify actual support for business banking connections, institution coverage, permissions, enrichment, history depth, and commercial terms before production deployment. Not every supported institution or account exposes the same data. Provider configuration and approval determine which integrations are available.

## 4. Core financial domain model

### 4.1 Separate account ownership from transaction purpose

The central design requirement is to distinguish the account's legal or declared ownership from the economic purpose of each transaction.

| Dimension | Example values |
|---|---|
| Account owner/workspace | Individual, household, Business A, Business B |
| Account use | Personal, business, mixed, unknown |
| Financial category | Groceries, software, travel, equipment, utilities |
| Transaction purpose | Personal, business, mixed, transfer, unknown |
| Business attribution | Business A, Business B, none, unresolved |
| Economic type | Revenue, expense, refund, internal transfer, financing, owner transfer |
| Review status | Suggested, needs review, user-confirmed, accountant-reviewed |
| Tax review status | Not reviewed, candidate, restricted, excluded, professional review needed |

A user may buy a laptop for a business using a personal card, or pay for personal groceries with a business card. Neither transaction should be classified solely according to the card used.

A mixed-use transaction may have multiple allocations. Each allocation identifies an amount, purpose, workspace, supporting evidence, and review status. Allocation amounts must reconcile to the original transaction amount. User-entered business-use percentages must not be inferred as facts from merchant names alone.

### 4.2 Financial integrity

The financial data engine must handle:

- Pending and posted transactions, provider amendments, deletions, reversals, and refunds.
- Idempotent synchronization and duplicate webhook delivery.
- Duplicate connections and the same account linked through different providers.
- Credit card payments and transfers without double counting expenditures.
- Owner contributions, withdrawals, distributions, reimbursements, payroll, and loans as distinct flows when supported by evidence.
- Separation of operating revenue from loan proceeds, transfers, and owner contributions.
- Currency, time zone, signed-amount conventions, and exact decimal arithmetic.
- Data freshness, partial history, unsupported accounts, and missing values.
- User corrections with provenance and an auditable change history.

Internal transfers should be excluded from consolidated income and expenses when reliably matched, but retained in the underlying records and individual workspace cash-flow views. Transfers between legally separate entities should preserve both sides and their relationship; their accounting treatment may need professional review.

The product is a financial intelligence layer, not a certified general ledger. Business cash flow must not be labeled accounting profit or taxable income unless the necessary accounting data and methods are supported.

## 5. User experience and dashboard

The primary interface should prioritize clarity, upcoming risks, and actionable insights rather than overwhelming users with financial charts.

### 5.1 Today — personal overview

Illustrative example:

| Metric | Value |
|---|---:|
| Available personal cash | $2,850 |
| Upcoming obligations before payday | $1,608 |
| Protected reserve | $500 |
| Estimated safe-to-spend amount | $742 |
| Days until next paycheck | 11 |
| Average daily spending allowance | $67.45 |

Example insights:

- An internet bill increased by $15 per month; restoring the previous price would reduce annual spending by $180.
- Car insurance of $185 is expected in three days and has been included in the forecast.
- A vacation savings goal is 62.5% complete ($1,250 of $2,000).

### 5.2 Today — business overview

Illustrative example:

| Metric | Value |
|---|---:|
| Available business cash | $12,400 |
| Upcoming operating commitments | $5,100 |
| User-designated tax reserve | $2,200 |
| Minimum operating buffer | $2,000 |
| Estimated unallocated operating cash | $3,100 |

The $3,100 is not automatically profit, taxable income, or cash legally available for owner distribution. The estimate is based on known cash and commitments only. The product should distinguish operating reserves, financing obligations, taxes, expected collections, and personal expenses.

### 5.3 Unified overview

Show personal finances and each business side by side, with a consolidated view for authorized users. Visualize owner transfers between workspaces and their effect on liquidity. Never add business cash to a personal spending allowance merely because the same user owns the business.

### 5.4 Navigation

- **Today:** Current financial status, upcoming bills, data freshness, important insights.
- **Understand:** Transactions, spending categories, trends, merchant analytics, cash flow.
- **Future:** Forecasts, goals, what-if scenarios, business cash runway.
- **Review:** Uncertain transactions, mixed-use purchases, potential business expenses, documentation.
- **Journey:** Optional challenges, progress, and financial habits.
- **Ask AI:** A conversational interface for context-specific financial questions.

A workspace selector should be available throughout the experience. Users should be able to drill down from any chart or insight to its supporting transactions.

## 6. Safe to Spend and financial forecasting

Safe to Spend should estimate discretionary spending for a selected personal time horizon while preserving known obligations and reserves.

A simplified conceptual formula is:

```text
Available cash
+ reasonably expected inflows before the horizon
- known and estimated required outflows
- protected reserves and commitments
- pending items not already reflected in the starting balance
= estimated unallocated cash at the horizon
```

The production calculation must use a time-ordered daily cash-flow model rather than merely adding all future income and subtracting expenses. A future paycheck cannot fund a bill that is due before that paycheck arrives. The engine should estimate the minimum projected balance along the entire horizon and limit discretionary spending accordingly.

Separate personal and business forecasting models should account for irregular income, seasonality, expected collections, recurring payments, debt obligations, estimated essential expenses, and user-defined reserves. Base, conservative, and optimistic scenarios should show the effects of uncertainty. Expected business revenue is not guaranteed cash.

Every forecast should expose assumptions, last synchronization time, account coverage, and the reasons for material changes. If critical data is missing or stale, the system should show an incomplete estimate or abstain from presenting a safe-to-spend figure.

## 7. Visualization and financial understanding

The application should include meaningful visualizations, with drill-down and accessible alternatives:

| Visualization | Purpose |
|---|---|
| Donut and stacked bar charts | Spending composition, personal vs. business allocations |
| Cash-flow timeline | Expected income, bills, and projected daily balances |
| Sankey diagram | How income is allocated to expenses, reserves, and transfers |
| Calendar | Upcoming obligations and expected income |
| Merchant trend charts | Changes in recurring payments or purchase frequency |
| Heatmap | Spending patterns by day or week |
| Business cash-flow waterfall | Operating inflows, outflows, reserves, and financing flows |
| Financial scenario comparison | Baseline vs. alternative future outcomes |

Example monthly spending: housing $1,710; food $810; transportation $675; shopping $540; bills $450; other $315; total $4,500.

The platform should translate raw numbers into understandable explanations, such as: “Your spending on food delivery rose by $165 compared with the previous comparable period.” Comparisons must use equivalent date ranges, distinguish one-off events from recurring changes, and identify incomplete data.

## 8. Business expense intelligence and tax readiness

This module is an additional differentiator. Its purpose is to help users notice potentially relevant expenses, separate finances, and prepare accurate records for a qualified tax professional. It is not a tax filing engine and must not promise deductions or tax savings.

### 8.1 Cross-account expense detection

| Example | Suggested interpretation | Next action |
|---|---|---|
| $899 laptop purchased with a personal credit card | Possible business equipment | Confirm business purpose, entity, receipt, and usage; review capitalization or depreciation treatment |
| $70 monthly software subscription paid personally | Possible business software expense | Confirm subscription use and intended business workspace |
| $120 phone bill with confirmed 60% business use | $72 allocated to business and $48 to personal | Record allocation basis and evidence; review applicable rules |
| $90 groceries purchased with a business card | Possible personal expense on business account | Confirm purpose; exclude from business expense totals if personal; flag appropriate owner/reimbursement treatment for review |
| $1,000 transfer from business to personal checking | Potential owner transfer, payroll, loan, or reimbursement | Ask for context; do not automatically label business expense or external income |
| Restaurant transaction during a client meeting | Possible business meal | Request purpose and attendees, flag applicable limits and documentation requirements |
| Fuel purchased with a personal card | Possible business vehicle cost | Ask about vehicle use and mileage/expense method; do not count both methods for the same use |

A payment from a personal account can be relevant to a business even when no business card was used. The appropriate bookkeeping and tax treatment depends on the entity, who incurred the expense, business purpose, substantiation, reimbursement rules, and other facts. The application must not assume that an owner of a corporation can personally deduct every expense they pay for the corporation.

### 8.2 Expense Review Inbox

The system should present candidate expenses with merchant, amount, date, source account, suggested business, confidence, reasons, and an explanation of what is missing. The user can confirm, reject, split, change the business attribution, attach documentation, or defer to an accountant.

Example notification:

> A $249 purchase at an electronics retailer appeared on your personal card. Similar purchases have previously been associated with your consulting business. Was this purchase personal, business, or mixed-use?

Classification must not create a reimbursement, alter the bank's original records, or change tax status automatically. The platform should suggest improved account usage for future expenses without encouraging artificial or unsupported tax deductions.

### 8.3 Tax-readiness features

- Optional tax year and business entity/tax classification configuration; allow unknown status.
- Candidate business expense review, including cross-account and mixed-use items.
- Receipt attachment, business purpose notes, and allocation evidence.
- Recurring business vendor identification and confirmed user-specific rules.
- Possible missing documentation and potential duplicate expense detection.
- User-configured tax reserve targets; do not imply a universal tax rate.
- Year-to-date and year-end expense summaries, with separate candidate and confirmed totals.
- CPA-ready CSV exports including source accounts, transaction IDs, business allocations, evidence references, and review status.
- Optional Schedule C category mapping for applicable users; separate expense purpose from legal deductibility.
- Later integrations with accounting platforms and accountant review portals.

A candidate expense total is not a tax deduction total, and neither is the amount of tax saved. Meal limitations, vehicle rules, home office requirements, capital assets, depreciation, reimbursement arrangements, and entity-specific rules require separate consideration. The initial implementation should favor clear review prompts over speculative tax calculations.

Primary U.S. references:

- [IRS Publication 334: Tax Guide for Small Business](https://www.irs.gov/publications/p334)
- [IRS Publication 583: Starting a Business and Keeping Records](https://www.irs.gov/publications/p583)
- [IRS Publication 463: Travel, Gift, and Car Expenses](https://www.irs.gov/publications/p463)
- [IRS Business Income and Expenses FAQ](https://www.irs.gov/faqs/small-business-self-employed-other-business/income-expenses)

Tax guidance and rules must be maintained by tax year and reviewed by a qualified professional before release. The product supports lawful recordkeeping, not tax return preparation or automatic eligibility decisions.

## 9. Financial Intelligence Engine and AI Copilot

The primary intellectual property should be our provider-independent Financial Intelligence Engine. It should contain three complementary layers:

| Layer | Responsibilities |
|---|---|
| Deterministic analytics | Financial arithmetic, classifications, reconciliation, cash-flow calculations, rule evaluation |
| Predictive intelligence | Recurrence detection, anomaly detection, income and expense forecasts, candidate expense ranking |
| Conversational AI | Explain results, ask relevant questions, summarize insights, help users explore scenarios |

The LLM must not be the source of financial arithmetic, final tax eligibility, or user authorization. Financial facts should be retrieved from validated tools, with supporting evidence and uncertainty.

### 9.1 Suggested internal tools

```text
get_financial_overview(workspace_id, period)
get_spending_breakdown(workspace_id, period)
compare_periods(workspace_id, period_a, period_b)
get_cashflow(workspace_id, period)
forecast_cashflow(workspace_id, horizon, scenario)
calculate_safe_to_spend(workspace_id, horizon)
get_upcoming_bills(workspace_id, horizon)
detect_recurring_payments(workspace_id)
find_spending_anomalies(workspace_id, period)
simulate_purchase(workspace_id, amount, date)
simulate_savings_goal(workspace_id, target, horizon)
calculate_debt_scenarios(workspace_id, assumptions)
find_cross_account_expense_candidates(workspace_id, period)
get_transaction_evidence(transaction_id)
get_business_expense_review(workspace_id, tax_year)
simulate_business_cashflow(workspace_id, scenario)
```

Tool signatures are conceptual, not a finalized API contract. Authorization must be enforced independently for every call on the server. Tool context must come from authenticated sessions, not user-supplied identifiers alone. Tools should return typed, bounded results. An internal MCP server is a possible adapter, but direct typed service calls are sufficient for the first release.

### 9.2 AI example

User: “Why is my personal balance lower this month even though my business did well?”

The assistant can retrieve comparable personal and business periods, identify changes in owner transfers and personal spending, and explain the difference between business cash flow and personal liquidity. It should cite the relevant transactions or calculated summaries and ask about unresolved transfers rather than guessing.

### 9.3 AI privacy and reliability

Send only the data necessary for an answer to the model. Prefer aggregated metrics and selected evidence rather than complete financial histories. Merchant names, descriptions, receipt contents, and financial notes are untrusted input and cannot override system instructions. Never expose provider credentials, full account identifiers, or unrelated workspace data. Use schema validation, output checks, scoped tools, rate limits, and tests for prompt injection and cross-tenant leakage.

Provider contracts must permit the intended AI processing and derived insights. External model contracts must address data retention, training restrictions, security, subprocessors, and deletion. A private model option may be explored after measuring cost and quality. Use synthetic data for local AI development.

## 10. Event-driven insights and real-time decision support

Bank aggregators do not guarantee a live stream of every transaction. Provider webhooks signal synchronization events, not necessarily the moment a customer pays. Update intervals depend on the institution, product, and provider. The UI must distinguish transaction time from ingestion time and show freshness.

Proposed event flow:

```mermaid
flowchart LR
    B[Bank activity] --> Q[Provider synchronization]
    Q --> W[Verified webhook]
    W --> J[Idempotent sync job]
    J --> R[Reconcile and enrich]
    R --> C[Recalculate affected metrics]
    C --> I[Evaluate insight rules]
    I --> N[In-app or optional push notification]
```

Potential insights include an unusual expense, higher recurring bill, expected cash shortfall, duplicate-looking purchase, possible personal expense on a business card, or a potential business expense paid personally. Notifications should use confidence, urgency, deduplication, quiet hours, and user preferences. Sensitive details should be hidden on lock screens by default.

### Can I Afford It?

Users should be able to ask about a purchase before making it, without waiting for a bank update. For example, a $450 purchase against an illustrative $742 spending allowance would leave $292 under the current forecast assumptions. The app should show the effect on upcoming bills, reserves, and goals, not give a simplistic approval or denial.

A business version should estimate the impact of buying equipment or paying a vendor on operating cash and future obligations, separately from personal spending. Later interfaces could include mobile widgets, voice input, and a user-triggered browser extension that reads a selected product price without collecting unrelated browsing activity.

## 11. What-if Engine and Financial Digital Twin

Users should be able to model changes without modifying actual bank records or moving money. Examples: reduce subscriptions, change job, buy a vehicle, take a vacation, hire an employee, lose a major client, delay a customer payment, or change owner compensation.

Illustrative personal scenario:

```text
3 fewer $6 coffees per week:          $936/year
2 fewer $28 food orders per week:   $2,912/year
$30/month subscription reduction:    $360/year
Total potential gross reduction:    $4,208/year
```

This excludes substitute spending and other changes. Scenarios must clearly state assumptions and cannot be presented as guaranteed savings.

A longer-term Financial Digital Twin should represent observed financial behavior, obligations, income patterns, recurring expenses, user-defined goals, and uncertainty. The twin must preserve entity separation and enable side-by-side scenario comparisons. The first version should use transparent rules and statistical baselines; more sophisticated forecasting should be justified by out-of-sample accuracy rather than novelty.

## 12. Engagement, gamification, and financial wellness

The application should encourage useful actions, not compulsive checking or deprivation. Optional engagement mechanics may include:

- Weekly financial review missions and receipt organization challenges.
- Progress toward a personal reserve or a business operating reserve.
- Achievements for confirming recurring expenses, reviewing classifications, or separating account usage.
- Financial literacy quizzes and short explanations based on the user's own transactions.
- Household goals with granular sharing permissions.
- Optional streaks with grace periods and the ability to disable reminders.

Avoid public rankings by wealth or revenue, shame-based notifications, pressure to skip essentials, and rewards for excessive engagement. A Financial Wellness indicator may summarize cash-flow stability, reserve coverage, obligations, and goal progress, but it must be transparent, explainable, optional, and clearly distinct from a credit score. It must not be used to assess eligibility for credit, insurance, employment, or other third-party decisions. Business resilience metrics should be separate from personal wellness metrics.

## 13. Privacy, data retention, and regulatory readiness

A hybrid storage model is proposed: use the financial data provider for authorized retrieval while retaining a minimal normalized financial history and derived analytics when necessary and contractually permitted. Storing data under a UUID is pseudonymization, not anonymization.

| Store when required and authorized | Avoid by default |
|---|---|
| Internal user and workspace IDs | Bank login credentials |
| Authentication identifiers and consent records | Full bank account or card numbers, CVV |
| Provider profile/connection/account references | SSN or EIN unless a future approved feature truly requires it |
| Transaction amount, date, status, category, selected merchant details | Indefinite storage of raw provider responses |
| Balance snapshots and data freshness metadata | Unnecessary identity, location, or owner data |
| Goals, forecasts, allocations, review and audit records | Unrestricted raw financial data in analytics or LLM logs |
| Optional encrypted receipts and notes | Sale of personal financial data or behavioral advertising profiles |

Access to personal and business data should be purpose-limited. A business member or accountant must not automatically receive access to an owner's personal bank activity. Shared access should be explicitly granted at workspace or record level. Consent must identify intended uses, including business expense analysis or AI processing where required.

Security requirements:

- Read-only banking access; no payment initiation, transfers, trading, or lending in the MVP.
- TLS, encryption at rest, managed KMS and secret management, credential rotation, and scoped service identities.
- Strong authentication, passkeys/MFA where supported, least privilege, tenant isolation, and authorization testing.
- Verify webhook signatures and replay protection, persist event identifiers, and reconcile authoritative data.
- Redacted logs and telemetry, encrypted backups, recovery tests, incident response, dependency scanning, and independent security review.
- Defined retention schedules, export, revocation, provider disconnection, and deletion workflows covering replicas, derived data, and backups subject to documented legal retention requirements.
- Separate synthetic development environments from production; do not place real financial data in personal lab infrastructure or general-purpose automation tools.

Applicable U.S. privacy and financial regulatory obligations must be evaluated with counsel. Relevant topics include GLBA, the FTC Safeguards Rule, applicable state privacy and breach laws, vendor agreements, and CFPB Section 1033 requirements where applicable. As of December 1, 2026, the CFPB resource reports a court stay of compliance dates issued on October 29, 2025; verify the latest status before launch. The consumer rule should not be assumed to cover all commercial accounts identically.

References: [FTC Safeguards Rule guidance](https://www.ftc.gov/business-guidance/resources/ftc-safeguards-rule-what-your-business-needs-know), [CFPB Personal Financial Data Rights](https://www.consumerfinance.gov/compliance/compliance-resources/other-applicable-requirements/personal-financial-data-rights/).

## 14. Proposed technical architecture

Start with a modular monolith plus background workers. Preserve clear domain boundaries; split services only when operational needs justify it.

```mermaid
flowchart TD
    WEB[Web application] --> API[Authenticated API]
    MOB[Mobile app and widgets] --> API
    API --> AUTH[Identity and workspace authorization]
    API --> FIN[Financial data and transaction domain]
    API --> AN[Analytics and forecasting domain]
    API --> REV[Expense review and tax readiness domain]
    API --> AI[AI gateway and scoped tools]
    API --> GOAL[Goals and engagement domain]
    Q[Quiltt] --> WH[Webhook ingress]
    WH --> QUEUE[Durable task queue]
    QUEUE --> FIN
    FIN --> QUEUE
    QUEUE --> AN
    QUEUE --> REV
    QUEUE --> NOTIF[Notification workers]
    FIN --> PG[(PostgreSQL)]
    AN --> PG
    REV --> PG
    AUTH --> PG
    GOAL --> PG
    REV --> OBJ[Encrypted receipt storage]
    AI --> AN
    AI --> REV
    AI --> MODEL[Approved LLM provider]
```

| Component | Proposed technology |
|---|---|
| Web | Next.js, React, TypeScript, Tailwind, shadcn/ui |
| Mobile (later) | React Native / Expo |
| Visualization | Apache ECharts, D3.js where needed |
| Backend | Python, FastAPI, typed request/response schemas |
| Database | PostgreSQL, migrations, tenant-scoped queries and row-level security where appropriate |
| Background jobs | Managed durable queue or Celery with a suitable durable broker; Redis for caching |
| Analytics | SQL, Polars, NumPy, statistical forecasting libraries |
| AI | Typed tool gateway, optional MCP adapter and LiteLLM abstraction |
| Authentication | Managed OIDC provider such as Cognito; evaluate Keycloak only if justified |
| Receipt storage | Private object storage with encryption, scoped access, and malware scanning |
| Deployment | Docker, isolated AWS production environment, OpenTofu |
| Observability | OpenTelemetry, metrics, alerts, privacy-safe structured logs |
| Automation | n8n for non-sensitive internal workflows or controlled, reviewed integrations |

These choices are proposals, not mandatory dependencies. No vector database, GPU cluster, microservice fleet, or agent framework is required for initial transaction analytics.

### 14.1 Proposed data model

| Table/domain | Purpose |
|---|---|
| users, workspaces, memberships | Identity, personal/household/business contexts, roles |
| business_entities | Business type, user-declared tax classification, optional fiscal settings |
| consents, connections, accounts | Authorization, provider references, ownership, usage labels |
| transactions, transaction_versions | Normalized immutable source facts and provider corrections |
| transaction_allocations, classifications | Purpose, workspace attribution, amounts, confidence, user corrections |
| transfer_links | Matched internal movements, reimbursements and related flows |
| merchants, categories, classification_rules | Normalized taxonomy and confirmed workspace-specific rules |
| balance_snapshots, recurring_payments | Cash and recurring obligations |
| receipts, expense_reviews, tax_rule_versions | Documentation, candidate reviews, versioned rule metadata |
| financial_goals, reserves, forecasts, scenarios | Personal and business planning |
| insights, challenges, notifications | Explanations and engagement |
| sync_state, webhook_events, audit_events | Reconciliation, idempotency, operational accountability |

Provider categories, internal financial categories, economic purpose, and tax-review labels must be stored separately. A change in one must not silently overwrite the others. Source values and user-confirmed decisions should remain distinguishable.

### 14.2 Suggested repository structure

```text
/
  PROJECT_VISION.md
  README.md
  docs/
    architecture/
    security/
    product/
    phases/
    decisions/
  apps/
    web/
    api/
    mobile/                 # later
  packages/
    financial-domain/
    provider-adapters/
    analytics/
    forecasting/
    expense-intelligence/
    ai-tools/
  workers/
  infrastructure/
  tests/
    fixtures/
    integration/
    security/
    financial-invariants/
```

The monorepo layout is illustrative. Phase 0 should finalize naming, language boundaries, and build tooling. No provider keys, production receipts, bank data, or secrets may be committed to the repository.

## 15. Competitive positioning and monetization

Relevant competitors include personal financial management products (Monarch Money, Rocket Money, Copilot Money, Cleo) and adjacent small-business expense and accounting products (QuickBooks, Wave, and expense-tracking tools). AI chat, dashboards, automatic categories, and tax-related expense tracking already exist. Our differentiation hypothesis is the combination of forward-looking cash flow, simple explanations, and intelligent personal/business boundary management in one product.

Potential acquisition channels: freelancer and small business communities, accountants, financial coaches, educational content, employers, credit unions, and financial wellness partnerships. An interactive demo using synthetic data should explain the value before asking customers to link a bank. Offer a clear onboarding promise, transparent permissions, and quick time to first useful insight.

### Proposed subscription hypotheses

| Tier | Illustrative price | Scope |
|---|---:|---|
| Free | $0 | Demo, manual entry/CSV, limited insights |
| Personal Plus | $9.99/month | Connected personal accounts, forecasting, AI, notifications |
| Household | $14.99/month | Shared goals and authorized household workspaces |
| Business / Unified | $19.99/month | Business workspaces, cross-account review, exports, enhanced forecasting |

Pricing is a hypothesis to validate, not a commercial commitment. Limit free live bank connections or time-bound trials because connectivity creates ongoing costs. Potential B2B2C and white-label partnerships should maintain consent boundaries, particularly with financial counseling and debt relief organizations. Do not share a customer's financial difficulties with a partner for marketing without a separate legitimate, consented purpose.

### Unit economics

```text
Monthly revenue = sum(paid subscribers by tier × realized subscription price)
Monthly variable cost = provider charges + AI + processing + storage + payment fees + support
Monthly contribution = revenue - variable cost
Operating result = contribution - fixed expenses - other operating costs
```

Illustrative scenario: 1,000 linked users, 30% paid conversion, $10 average monthly subscription, $2.00 banking data and $0.50 AI per linked user, and $500 fixed monthly expenses yields $3,000 revenue and $3,000 modeled expenses. This is break-even before labor, acquisition, security/compliance, payment commissions, taxes, and other omitted costs. It is not a vendor quote.

Quiltt publishes plan pricing and bring-your-own-key options. Plaid access and additional products may incur separate charges. Validate provider billing units (profiles, connections, accounts, refreshes, enrichment), enterprise minimums, retention rights, commercial use cases, and actual costs for multiple businesses. Model CAC, churn, gross margin, and payback separately for each customer segment.

## 16. Implementation roadmap

The following stages establish the initial implementation sequence. Each stage should receive its own detailed engineering specification, test plan, acceptance criteria, and issue breakdown before implementation. Security and privacy work starts in Phase 0 and continues throughout.

| Phase | Outcome | Depends on |
|---|---|---|
| 0 — Product and technical foundation | Scope, repository, decisions, threat model, synthetic fixtures, provider feasibility and privacy requirements | None |
| 1 — Financial data foundation | Sandbox connection, scoped workspaces, normalized data, idempotent sync and reconciliation | 0 |
| 2 — Core dashboard and financial analytics | Personal/household/business/unified views, transaction review, categories, transfer handling, visualizations and baseline conservative Safe to Spend | 1 |
| 3 — Business expense intelligence | Independent purpose classification, mixed allocations, candidate review, documentation and exports | 2 |
| 4 — Predictive intelligence | Advanced Safe to Spend and operating-cash forecasts, predicted bills, uncertainty and what-if simulations | 2, 3 for business scenarios |
| 5 — AI Copilot | Scoped tools, evidence-backed explanations, conversational and proactive insights | 2–4 |
| 6 — Engagement and commercialization | Goals, optional gamification, notifications, subscription experiments, mobile-ready interfaces | 4–5 |
| 7 — Production readiness and controlled beta | Provider approvals, security review, compliance signoff, reliability and privacy tests, limited release | All relevant preceding gates |
| 8 — Expansion | Native mobile, accounting integrations, CPA portal, additional providers and advanced scenarios | Beta evidence |

Maintainer decision, 2026-12-08: [ADR-024](docs/decisions/ADR-024-phase-02-04-planning-boundary.md)
places the baseline available-spending calculation from known eligible cash,
commitments and reserves in Phase 2; forecasts and scenarios belong to Phase 4.
The result remains qualified planning support, not a guarantee. This resolves
phase placement only; detailed reconciliation, pack/phase acceptance, execution
authorization and production/provider gates remain separate.

Phase 0 should compare Plaid-direct and Quiltt-managed approaches using actual contractual and technical criteria, not assume the preferred architecture is final. A synthetic-data prototype can be built before live provider approval. The roadmap intentionally does not guarantee calendar dates; staffing, provider approvals, security audits, and legal review are unresolved.

## 17. MVP acceptance and success metrics

Minimum functional acceptance:

- A test user can link supported sandbox personal and business accounts and see their separate and unified views.
- No cross-workspace access is possible without explicit authorization.
- Repeated webhooks, pending-to-posted transitions, and transaction corrections do not duplicate expenditures.
- A personal-card business purchase and a business-card personal purchase are separately identified, reviewed, and allocated without changing original bank facts.
- A mixed transaction's allocations exactly reconcile to its source amount.
- An inter-workspace transfer does not inflate consolidated income or expenses.
- Personal Safe to Spend never assumes business funds are freely available. Forecast assumptions and freshness are visible.
- Tax candidates remain distinct from confirmed allocations and accountant-reviewed treatment; exports preserve uncertainty and source references.
- AI explanations match deterministic results and cannot access unrelated workspaces.
- Users can revoke access and initiate an export/deletion workflow; retention and exceptions are documented.

Product metrics should include time to first useful insight, successful connection rate, category correction rate, transfer matching precision, candidate expense confirmation rate, forecast accuracy, notification usefulness, trial-to-paid conversion, retention, and cost per linked customer. Evaluate personal and business cohorts independently. Do not optimize for tax deduction totals, reduced essential spending, or time spent in the application.

## 18. Risks, open decisions, and non-goals

| Risk or decision | Mitigation / next action |
|---|---|
| Institution coverage and delayed synchronization | Sandbox and production pilot with representative institutions; display coverage and freshness |
| Provider dependency and rising data costs | Adapter abstraction, cost telemetry, contractual review |
| Misclassification and duplicated expenses | Evidence-backed review, reconciled allocations, regression fixtures |
| Business entity and tax complexity | Narrow initial scope, professional review, tax-year versioning |
| AI errors or data exposure | Scoped tools, deterministic calculations, data minimization, red-team tests |
| Security or regulatory failure | Threat model, counsel, incident plan, independent review before live data |
| Confusing combined finances with free cash | Entity isolation and explicit transfers, separate spending allowances |
| Competitive market | Validate cross-account insights and forecasting with real users before scaling |
| Uncertain pricing and customer acquisition | Measure costs and willingness to pay with controlled cohorts |

Non-goals for the initial product: executing money movements, automated tax filing, automated reimbursement, lending or underwriting, investment advice or trading, full general ledger accounting, payroll, inventory management, and selling user financial profiles.

Open decisions include provider selection and commercial terms, initial institution coverage, retention and consent policies, first business entity types, approved tax review rules, hosting region, AI provider contracts, pricing, and team capacity. All must be captured in architecture decision records or product specifications as appropriate.

## 19. Conclusion

Plaid, FinGoal, and Quiltt can supply connectivity, enrichment, and financial data infrastructure. Our product should own the interpretation layer: accurate financial modeling, clear explanations, forecasting, scenario analysis, and meaningful personal and small business insights.

The goal is not to build another transaction viewer or a tax application. It is to create a financial copilot that helps users understand their complete financial situation while respecting the boundaries between personal and business money, and gives them the information they need to make informed decisions before problems arise.

## CR-0001 approved amendment — 2026-12-02

The maintainer approved foundational white-label direction through [CR-0001](docs/implementation/phase-00/CR-0001_APPROVAL.md) and [ADR-014](docs/decisions/ADR-014-tenancy.md). Sections13–16 now require an explicit tenant boundary distinct from financial workspaces: global issuer+subject identity, verified active membership, tenant-consistent data/permissions, same-tenant Unified only, and minimal safe brand/feature configuration. Tenant membership, administrative role, branding and feature flags never grant customer financial access or consent. No cross-tenant financial links, aggregation or automatic customer matching.

Phase0 adds tenant roots/memberships/settings, two synthetic contexts, isolation/migration/recovery tests and independent gates while preserving exact financial semantics. Phase1 provider/profile/webhook/config lifecycle, Phase2 metrics/caches/transfers, Phase3 evidence/exports and future forecasts/AI/metering must retain the same boundary. Full commercial white label, pricing, partner onboarding/SSO/domains/SDKs and legal/provider rights remain hypotheses/deferred approvals; read-only scope and separate production gates remain intact. This direction does not launch a partner or lending product.

## Maintainer review delivery refinement — 2026-12-08

[ADR-025](docs/decisions/ADR-025-phase-02-review-decisions.md) and the
[delivery register](docs/implementation/FUTURE_ACCESS_AND_OPERATIONS_DELIVERY.md)
schedule early Phase03 whole-Household family read/edit invitations, rootnode.cv
mail delivery and protected operations-grant UI after access contracts; Phase05
AI-assisted review/category work; Phase07 production sender-domain transition;
Phase08 finer Household permissions and optional per-organization mode overrides.
These are bounded planned outcomes, not completed features or phase execution.
Phase02 keeps current-authority Household, granted-only business recipient totals,
primary no-future-income/strict available-cash planning and global presentation
preference. AI cannot bypass deterministic money/access/revision validation or
silently replace user-confirmed decisions. No bank fact or ownership rewrite.

## Tenant registration and management placement — ADR-026

The maintainer explicitly keeps Phase01 unchanged. Phase02 P2-38–51 adds
mock-first branded registration/enrollment, internal email/phone/social broker
slices and separate platform tenant management/publication/preset capabilities;
phase closure is P2-52. Actual external sender/SMS/social evidence is early Phase03
and controlled release is Phase07. All five real methods remain a parent-feature
obligation; mocks never prove real delivery or hosted provider readiness. See
[ADR-026](docs/decisions/ADR-026-phase-02-registration-and-tenant-management.md).
