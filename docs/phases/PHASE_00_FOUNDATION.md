# Phase 0 — Product & Technical Foundation

## Financial Copilot: Unified Personal and Small Business Financial Intelligence

| Document metadata | Value |
|---|---|
| Document path | `docs/phases/PHASE_00_FOUNDATION.md` |
| Version | 0.1 |
| Status | Proposed implementation specification |
| Parent document | [PROJECT_VISION.md](../../PROJECT_VISION.md), version 0.2 |
| Previous phase | None |
| Next phase | Phase 1 — Financial Data Foundation |
| Initial market | United States |
| Estimated effort | 62–96 engineering hours for an initial foundation; external approvals and remediation excluded |

> This specification is an implementation plan, not a report of completed work. Provider capabilities, commercial terms, legal obligations, and architecture choices must be validated as described below.

## 0.1. Phase objectives

The objective of Phase 0 is to establish the product, technical, and organizational foundation for Financial Copilot.

The outcome must be more than documentation: a working application skeleton that supports the incremental implementation of banking integrations, financial analytics, predictive intelligence, business expense analysis, AI assistance, and engagement features.

Particular attention must be paid to the financial domain model. Assuming that one user corresponds to one financial profile would make later support for households, multiple businesses, and mixed-use transactions unnecessarily difficult.

The architecture must accommodate these use cases from the beginning without prematurely implementing all future functionality.

### Expected deliverables

| Deliverable | Expected outcome |
|---|---|
| Repository | Structured codebase, documentation, and development standards |
| Working environment | Frontend, backend, PostgreSQL, Redis, and background workers |
| Workspace architecture | Personal, Household, Business, and Unified views |
| Financial domain model | Core entities, data constraints, and financial integrity rules |
| Provider abstraction | Provider-independent financial connectivity and enrichment interfaces |
| Security foundation | Authentication, authorization, isolation, consent, and secret management |
| Synthetic data environment | Reproducible, realistic demonstration financial profiles |
| CI/CD | Automated testing, builds, and security checks |

## 0.2. Product scope

### 0.2.1. Primary purpose

Financial Copilot is a read-only financial intelligence SaaS platform for individuals, households, independent professionals, and small businesses. Its purpose is to help users understand their financial position and make informed everyday decisions.

The product includes the following directions:

- Understanding financial position, income, and expenditure.
- Forecasting cash flow and identifying financial risks and opportunities.
- Analyzing personal, business, and mixed-purpose expenses.
- Generating personalized financial insights and recommendations.
- Modeling the consequences of financial decisions.
- Supporting useful financial habits and progress toward goals.

Business expense intelligence and tax readiness are supporting features rather than the primary direction of the product.

### 0.2.2. Target customers

| Segment | Main needs |
|---|---|
| Individuals | Spending awareness and financial planning |
| Families | Shared budgets, goals, and obligations |
| Freelancers | Irregular income and work-related expenses |
| Independent contractors | Business expense tracking and tax reserve planning |
| Gig workers | Separating personal and entrepreneurial activity |
| Sole proprietors | Understanding mixed finances |
| Small business owners | Operating expenses and cash flow |
| Multiple business owners | Separate and consolidated financial analysis |

The initial release should prioritize owner-operated businesses and relatively simple business structures. Complex corporate accounting is outside the initial scope.

### 0.2.3. Initial non-goals

The platform is not a bank, payment system, lending service, investment broker, full-scale accounting system, or automated tax filing service.

Bank connectivity must initially be **read-only**. The platform must not initiate payments, transfer funds, execute investments, or make financial decisions on the user's behalf.

Phase 0 must not process actual customer banking data. Real account connectivity is subject to later provider approvals, security controls, and legal review.

## 0.3. Financial Workspaces

**CR-0001 approved amendment:** Workspace belongs to one tenant; tenant membership is separate from Owner/workspace permission. Unified never crosses tenants. See [approved scope](../implementation/phase-00/CR-0001_APPROVAL.md).

### 0.3.1. Workspace model

Replace the conventional `User → Bank Accounts` model with `User → Workspace Memberships → Financial Workspaces → Financial Accounts`.

A user can belong to multiple workspaces and can have different roles in each one.

```mermaid
flowchart TD
    U[User identity] --> M[Workspace memberships]
    M --> P[Personal workspace]
    M --> H[Household workspace]
    M --> B1[Business A: IT Consulting LLC]
    M --> B2[Business B: Independent contractor]
    P --> PA[Personal checking, savings, cards]
    H --> HA[Joint accounts and shared expenses]
    B1 --> BA[Business checking and cards]
    B2 --> BB[Authorized accounts and mixed-use activity]
    P --> V[Unified analytical view]
    H --> V
    B1 --> V
    B2 --> V
```

**Personal Workspace:** Represents individual finances, including personal accounts, cards, obligations, and goals.

**Household Workspace:** Represents jointly managed family finances. Membership does not automatically grant access to a participant's private accounts. Sharing must be explicitly authorized.

**Business Workspace:** Represents a distinct business activity or legal entity. Users may create multiple business workspaces. Commercial limits may be introduced through subscription plans, but the architecture must not assume a fixed maximum of one business per user.

**Unified View:** An analytical projection across authorized workspaces. It is not a new account owner, legal entity, or independent transaction store. Consolidated visibility must preserve ownership, permissions, and entity-level balances. Business cash is not automatically available for personal spending.

### 0.3.2. Access model

| Role | Intended permissions |
|---|---|
| Owner | Manage the workspace, subject to consent and data ownership rules |
| Admin | Manage settings and memberships within delegated permissions |
| Member | Work with explicitly authorized financial data |
| Accountant | Review permitted business expense information |
| Viewer | Read-only access to authorized information |

Phase 0 must fully implement Owner access and the centralized authorization mechanism. Other roles should be represented in the model, with unsupported permissions denied by default until their workflows are implemented.

An accountant invited to a business must not automatically gain access to its owner's personal banking history. A cross-workspace business expense attribution does not, by itself, grant access to the underlying personal account or transaction. Future explicit sharing should expose only the minimum authorized expense details.

## 0.4. Financial data model and integrity

**CR-0001 approved amendment:** All financial source/decision relationships are tenant-consistent; allocation never grants source access or changes legal ownership. Exact currency/sign/sum/null/history invariants remain unchanged. See [approved scope](../implementation/phase-00/CR-0001_APPROVAL.md).

### 0.4.1. Separate account ownership from transaction purpose

Account ownership, declared account use, transaction purpose, and potential tax treatment are independent dimensions.

| Account attribute | Example values |
|---|---|
| Ownership | Individual, Joint, Business, Unknown |
| Account usage | Personal, Business, Mixed, Unknown |
| Account type | Checking, Savings, Credit Card, Loan, Other |
| Owner workspace | Canonical workspace ID |
| Currency | USD or other supported currency |
| Data provider | Quiltt, Plaid, Mock, Other |
| Connection status | Active, Expired, Disconnected, Error |

| Transaction attribute | Example value |
|---|---|
| Financial category | Electronics |
| Transaction purpose | Business |
| Business attribution | IT Consulting LLC |
| Economic type | Expense |
| Classification source | FinGoal and user confirmation |
| Classification confidence | High |
| Review status | User confirmed |
| Tax review status | Candidate |

Account ownership may be declared or provider-reported and must not be treated as verified legal ownership without supporting evidence. Mixed use must not change the canonical owner of an account.

### 0.4.2. Mixed-use transaction examples

**Example A: Business equipment purchased using a personal card**

| Field | Value |
|---|---|
| Merchant | Best Buy |
| Amount | -$1,200.00 |
| Source account | Personal credit card |
| Category | Computer equipment |
| Suggested purpose | Business |
| Suggested attribution | IT Consulting LLC |
| Tax review | Needs review |

Suggested user-facing insight: This purchase may be related to your business. Confirm its actual purpose, business-use proportion, and retain supporting documentation. Discuss the appropriate reimbursement, accounting, and tax treatment with a qualified professional if needed.

**Example B: Personal groceries purchased using a business card**

| Field | Value |
|---|---|
| Merchant | Publix |
| Amount | -$185.00 |
| Source account | Business credit card |
| Category | Groceries |
| Suggested purpose | Personal |
| Review status | Needs review |

Suggested insight: This may be a personal purchase paid from a business account. Confirm the purpose and, where appropriate, review its accounting treatment with your accountant.

Merchant and category information alone are not sufficient to establish business purpose or tax deductibility. These examples are synthetic hypotheses, not confirmed tax conclusions.

### 0.4.3. Transaction allocation engine

The domain model must support allocating one transaction among multiple purposes and workspaces without changing its source facts.

Example: A $180 monthly internet bill is paid from a personal checking account. The user confirms 60% business use and 40% personal use.

| Allocation | Amount | Purpose | Attributed workspace |
|---|---:|---|---|
| Original transaction | -$180.00 | Mixed | Source: Personal |
| Allocation 1 | -$108.00 | Business | Business A |
| Allocation 2 | -$72.00 | Personal | Personal |

The annualized business-use share would be $1,296 if the amount and allocation remain constant for twelve months. This is not an automatically approved tax deduction.

```text
Transaction
    ID: TX-001
    Amount: -180.00 USD
    Account: Personal Checking

Allocations:
    Allocation 001
        Amount: -108.00 USD
        Purpose: Business
        Workspace: Business A

    Allocation 002
        Amount: -72.00 USD
        Purpose: Personal
        Workspace: Personal
```

For a finalized allocation set, the total signed amounts must exactly reconcile to the source transaction. An unresolved transaction may have no finalized allocation set. Allocation changes must be atomic, versioned where needed, and authorized for both source access and target attribution.

Allocations change analytical attribution, not legal ownership, source account balances, or the existence of a reimbursement. Do not count both the original amount and its allocations in the same total.

### 0.4.4. Financial integrity invariants

| Rule | Requirement |
|---|---|
| Monetary precision | Never use binary floating-point arithmetic for financial values |
| Transaction identity | Each source transaction has a stable scoped identity |
| Idempotency | Reprocessing records and events does not create duplicates |
| Allocation integrity | Finalized allocations reconcile exactly to the source amount and currency |
| Source integrity | User edits do not overwrite bank-reported facts |
| Transfer matching | Matched internal transfers do not artificially increase income or expenses |
| Workspace isolation | Unauthorized users cannot retrieve financial data |
| Data provenance | Classification and analytical decisions retain their source |
| Currency integrity | Different currencies cannot be summed without explicit conversion |
| Auditability | Material changes are traceable within the permitted retention window |

Provider corrections and deletions require explicit lifecycle handling. Historical versions must be retained only when justified and permitted by the data retention policy. Source integrity does not require keeping data indefinitely after a valid deletion request.

Pending/posted transitions, refunds, reversals, duplicate accounts, credit card payments, owner contributions, distributions, reimbursements, financing proceeds, and transfers between legal entities must be represented without automatically treating them as revenue or expenses. Full reconciliation logic belongs to later phases; Phase 0 establishes invariants and test fixtures.

## 0.5. Technical architecture

### 0.5.1. Architectural approach

Use a **Modular Monolith + Background Workers** for the initial implementation. Each domain module has explicit responsibilities and well-defined interfaces. Avoid premature microservices, Kubernetes, and distributed infrastructure complexity.

```mermaid
flowchart TD
    WEB[Next.js web app] --> API[FastAPI application]
    MOB[Future mobile clients and widgets] -.-> API
    subgraph CORE[Domain modules: Phase 0 foundation]
        IAM[Identity and access]
        WS[Workspaces]
        FIN[Financial domain]
        PG[Provider gateway]
        PRIV[Privacy and consent]
    end
    API --> CORE
    CORE --> DB[(PostgreSQL)]
    CORE --> CACHE[(Redis cache)]
    CORE --> MQ[Task broker]
    MQ --> W[Background workers]
    W --> DB
    W --> PG
    PG --> MOCK[Mock provider]
    PG -.-> Q[Quiltt]
    PG -.-> P[Plaid direct]
    PG -.-> E[FinGoal enrichment]
    subgraph FUTURE[Future domain modules]
        TX[Transaction engine]
        EXP[Expense intelligence]
        AN[Analytics]
        FC[Forecast engine]
        AI[AI gateway]
        ENG[Engagement and notifications]
    end
    CORE -.-> FUTURE
```

Solid lines represent initial internal architecture; dashed lines represent planned functionality or external integrations not required to be production-ready in Phase 0.

### 0.5.2. Proposed technology stack

| Layer | Technology |
|---|---|
| Frontend | Next.js |
| UI framework | React and TypeScript |
| UI components | shadcn/ui |
| Styling | Tailwind CSS |
| Visualization | Apache ECharts |
| Backend | Python and FastAPI |
| Data validation | Pydantic |
| ORM | SQLAlchemy |
| Database | PostgreSQL |
| Migrations | Alembic |
| Cache | Redis |
| Background tasks | Celery |
| Local message broker | RabbitMQ |
| Authentication | OpenID Connect (OIDC) |
| Development identity provider | Keycloak or a compatible test OIDC provider |
| Proposed production identity provider | AWS Cognito or another managed OIDC provider |
| API specification | OpenAPI |
| Python package management | uv |
| JavaScript package management | pnpm |
| Backend testing | pytest |
| Frontend testing | Vitest |
| End-to-end testing | Playwright |
| Containerization | Docker |
| Local orchestration | Docker Compose |
| Infrastructure as code | OpenTofu |
| CI/CD | GitHub Actions |
| Observability | OpenTelemetry |

Python is appropriate for future financial analysis, statistical forecasting, and AI integrations, including libraries such as Polars, NumPy, and scikit-learn. PostgreSQL should be the primary system of record for locally retained financial and application data. External providers remain authoritative for bank-reported facts. PostgreSQL supports transactional integrity, relational constraints, JSONB, analytical queries, and row-level security.

No vector database, graph database, separate analytical warehouse, or dedicated ML infrastructure is required in Phase 0. Pin dependency and runtime versions, commit lockfiles, and document compatibility decisions during implementation.

## 0.6. GitHub repository structure

Adopt a monorepo. The following layout is proposed and may be refined through an ADR.

```text
financial-copilot/
├── PROJECT_VISION.md
├── README.md
├── AGENTS.md
├── SECURITY.md
├── CONTRIBUTING.md
├── .env.example
├── .gitignore
├── Makefile
├── compose.yaml
├── apps/
│   ├── web/
│   │   ├── src/
│   │   ├── public/
│   │   ├── tests/
│   │   └── package.json
│   └── api/
│       ├── src/financial_copilot/
│       │   ├── identity/
│       │   ├── workspaces/
│       │   ├── financial/
│       │   ├── providers/
│       │   ├── privacy/
│       │   └── common/
│       ├── migrations/
│       ├── tests/
│       └── pyproject.toml
├── packages/
│   ├── api-client/
│   ├── ui/
│   └── financial-domain/
├── workers/
│   ├── src/
│   └── tests/
├── infrastructure/
│   ├── docker/
│   ├── environments/
│   │   ├── development/
│   │   ├── staging/
│   │   └── production/
│   └── opentofu/
├── docs/
│   ├── architecture/
│   ├── product/
│   ├── security/
│   ├── providers/
│   ├── api/
│   ├── decisions/
│   └── phases/
│       └── PHASE_00_FOUNDATION.md
├── scripts/
│   ├── bootstrap/
│   ├── seed/
│   └── maintenance/
├── tests/
│   ├── fixtures/
│   ├── integration/
│   ├── security/
│   ├── financial-invariants/
│   └── e2e/
└── .github/
    └── workflows/
        ├── ci.yml
        ├── security.yml
        └── build.yml
```

The shared Python financial-domain package is the authoritative home of reusable financial invariants and value types. Both the API and workers import it. API-specific repositories and application services remain under `apps/api`; do not duplicate financial rules in two packages. The frontend uses a typed client generated from OpenAPI rather than reimplementing authoritative financial calculations.

### 0.6.1. AGENTS.md

Create repository-level instructions for Codex and other coding agents. Include:

- Architecture, module boundaries, and implementation conventions.
- Financial integrity rules and monetary precision requirements.
- Security, authorization, privacy, and redaction requirements.
- Testing, migration, and local development commands.
- Prohibition of real bank data, credentials, and production receipts in fixtures or prompts.
- Documentation and Architecture Decision Record (ADR) requirements.
- Task completion criteria and how to record blockers.

Agents must not silently change architectural decisions, bypass authorization, disable tests, or introduce external services without documenting the rationale. Tests for financial algorithms must cover ordinary cases and edge cases. Agents must report actual test results and distinguish implementation from proposed functionality.

## 0.7. Database architecture

**CR-0001 approved amendment:** Add tenants, tenant_memberships and safe tenant_settings; financial roots/relationships use tenant-consistent compound FKs and RLS plus explicitly scoped privileged writers. Preserve IDs and append migrations; verified backfill/recovery only. See [approved scope](../implementation/phase-00/CR-0001_APPROVAL.md).

Implement the essential database schema and define contracts for future entities. Do not create dozens of unused tables merely because future phases might need them.

### 0.7.1. Conceptual relationships

```mermaid
erDiagram
    USERS ||--o{ MEMBERSHIPS : holds
    WORKSPACES ||--o{ MEMBERSHIPS : grants
    WORKSPACES ||--o| BUSINESS_ENTITIES : represents
    USERS ||--o{ CONSENTS : authorizes
    USERS ||--o{ CONNECTIONS : links
    CONNECTIONS ||--o{ ACCOUNTS : provides
    WORKSPACES ||--o{ ACCOUNTS : owns
    ACCOUNTS ||--o{ TRANSACTIONS : records
    ACCOUNTS ||--o{ BALANCE_SNAPSHOTS : has
    TRANSACTIONS ||--o{ TRANSACTION_VERSIONS : has
    TRANSACTIONS ||--o{ TRANSACTION_ALLOCATIONS : allocates
    WORKSPACES ||--o{ TRANSACTION_ALLOCATIONS : attributes
    TRANSACTIONS ||--o{ CLASSIFICATIONS : receives
    USERS ||--o{ AUDIT_EVENTS : acts
```

This diagram is conceptual. In particular, a provider connection may expose accounts attributed to different workspaces, but account-level consent and access controls must govern every retrieval. Provider profiles and consent scopes must be finalized during feasibility work.

### 0.7.2. Initial tables

| Table | Responsibility | Phase 0 scope |
|---|---|---|
| `users` | User identity references | Implement |
| `workspaces` | Financial spaces | Implement |
| `memberships` | Roles and access | Implement |
| `business_entities` | Minimal business metadata | Implement |
| `consents` | Permission records | Implement |
| `connections` | Provider connection references | Base model |
| `accounts` | Financial accounts | Base model |
| `transactions` | Source transaction records | Base model |
| `transaction_versions` | Provider changes | Base model |
| `transaction_allocations` | Purpose and workspace attribution | Base model |
| `classifications` | Classification decisions | Base model |
| `balance_snapshots` | Balance history | Base model |
| `audit_events` | Material actions and security events | Implement |
| `sync_state` | Synchronization checkpoints | Phase 1 contract |
| `webhook_events` | Webhook processing records | Phase 1 contract |
| `transfer_links` | Matched transfers | Phase 2 contract |
| `expense_reviews` | Expense review workflow | Phase 3 contract |
| `tax_rule_versions` | Versioned tax guidance | Phase 3 contract |

A base model includes schema, constraints, typed entities, and synthetic-data tests. It does not require the full corresponding production workflow. Future contracts may remain documented interfaces rather than database tables.

Use internal UUIDs, provider-scoped external identities, foreign keys, appropriate unique constraints, and explicit timestamps. Enforce access in the service layer and use PostgreSQL row-level security as defense in depth, with non-bypass runtime roles. Cross-row allocation invariants require transactional enforcement, not merely a per-row check constraint.

### 0.7.3. Example normalized transaction

```json
{
  "id": "txn_001",
  "account_id": "acc_001",
  "source_workspace_id": "ws_personal",
  "provider": "mock",
  "provider_transaction_id": "external_001",
  "amount_minor": -120000,
  "currency": "USD",
  "currency_exponent": 2,
  "merchant_name": "Best Buy",
  "status": "posted",
  "transaction_date": "2026-11-25",
  "provider_category": "electronics",
  "normalized_category": "computer_equipment",
  "economic_type": "expense",
  "purpose": "unknown",
  "review_status": "needs_review",
  "tax_review_status": "not_reviewed"
}
```

The identifiers are illustrative; production internal IDs use UUIDs. This example is an API projection combining source facts and current classification, not a requirement to store all fields in one mutable database row.

Store monetary amounts in integer minor units or exact decimals. The example `-120000` represents an expense of $1,200.00. Normalize provider-specific signs to a documented convention; preserve source semantics separately. Define currency exponents and rounding policies explicitly. Do not treat unavailable balances as zero.

### 0.7.4. Classification provenance

| Source | Meaning |
|---|---|
| `bank_provider` | Bank aggregation provider information |
| `fingoal` | Enrichment result |
| `internal_rule` | Platform rule |
| `ml_model` | Classification model output |
| `llm_suggestion` | AI-generated hypothesis |
| `user_confirmed` | User-confirmed purpose or category |
| `accountant_reviewed` | Authorized accountant review |

Preserve the provenance, rule/model version where applicable, confidence, review status, and timestamp. New automated suggestions must not silently replace user-confirmed classifications. A professional review is not necessarily a legal determination of tax deductibility.

## 0.8. Financial provider abstraction layer

**CR-0001 approved amendment:** Provider namespace resolves verified tenant, environment/config and upstream identity; no profile-per-workspace/global-user assumption or cross-tenant deduplication. Mock uses independent synthetic scopes. See [approved scope](../implementation/phase-00/CR-0001_APPROVAL.md).

### 0.8.1. Provider-independent design

Do not build the internal financial domain model directly around Quiltt or Plaid response objects. If pricing, coverage, or provider suitability changes, replacement should not require rewriting the analytics engine.

```mermaid
flowchart TD
    IE[Financial intelligence engine] <--> DM[Internal financial domain model]
    DM <--> GW[Provider gateway and capability registry]
    GW --> Q[Quiltt adapter: primary candidate]
    GW --> P[Plaid direct adapter: alternative]
    GW --> M[Mock adapter: Phase 0]
    GW --> F[Future adapter]
    DM <--> EG[Enrichment gateway]
    EG --> FG[FinGoal or provider-integrated enrichment]
    EG --> IR[Internal classification: future phases]
```

### 0.8.2. Provider interface

The following Python protocol illustrates the intended internal contract. It is not a literal description of third-party endpoints. Phase 0 must define concrete request and response types, error types, capability flags, lifecycle states, and contract tests.

```python
from typing import Protocol


class FinancialDataProvider(Protocol):
    async def get_capabilities(self): ...
    async def create_profile(self, user_context): ...
    async def create_connection_session(self, context): ...
    async def get_connections(self, profile_id): ...
    async def get_accounts(self, connection_id): ...
    async def get_balances(self, connection_id): ...
    async def sync_transactions(self, connection_id, cursor=None): ...
    async def refresh_connection(self, connection_id): ...
    async def disconnect(self, connection_id): ...
    async def delete_profile(self, profile_id): ...
```

Not every provider supports profile creation, cursor-based synchronization, deletion, or on-demand refresh in the same way. Unsupported capabilities must produce explicit typed errors or documented alternative behavior, never fabricated successful responses. Distinguish data freshness from connection status.

The Mock Provider must implement the same applicable contract and provide realistic success, error, and lifecycle responses without requiring external API credentials.

### 0.8.3. Enrichment interface

Keep enrichment logically separate from connectivity and synchronization.

```python
class TransactionEnrichmentProvider(Protocol):
    async def enrich_transactions(self, transactions): ...
    async def get_available_categories(self): ...
    async def get_profile_insights(self, profile_id): ...
```

If FinGoal enrichment is delivered through Quiltt, consume the already enriched results where supported. Do not send transactions to FinGoal a second time unnecessarily. Preserve provider categories and tags separately from internal classifications and user corrections.

### 0.8.4. Provider feasibility study

| Criterion | Quiltt + FinGoal | Plaid direct + FinGoal |
|---|---|---|
| Implementation speed | Likely faster; validate | Likely slower; validate |
| Integration count | Lower | Higher |
| Intermediary dependency | Higher | Lower |
| Provider API control | Through an abstraction | More direct |
| Business banking coverage | Verify | Verify |
| Enrichment | Integrated where supported | Separate integration |
| Cost | Obtain commercial terms | Obtain commercial terms |
| Storage rights | Review contract | Review contract |
| AI and derived data rights | Review contract | Review contract |

Practical sandbox checks:

- Create a sandbox profile and connection session.
- Connect multiple accounts; test personal and business account examples.
- Retrieve transaction history and balances; inspect field completeness and freshness.
- Retrieve FinGoal categories, tags, and profile insights where supported.
- Receive webhook events and verify the available signature mechanism.
- Exercise refresh, reconnection, disconnection, and profile deletion.
- Document API limits, pagination, synchronization methods, error modes, and retention implications.
- Evaluate multi-account and multi-workspace mapping, shared accounts, duplicate connections, and business-account coverage.
- Obtain clarification of pricing units, minimum charges, refresh costs, downstream sharing, AI usage, and data deletion requirements.

Do not assume that every workspace requires a separate Quiltt profile. Determine profile boundaries according to consent, provider capabilities, account ownership, isolation, and billing. Sandbox capability is not evidence of production approval or real-institution coverage.

Save findings in:

```text
docs/providers/
├── quiltt.md
├── plaid.md
├── fingoal.md
├── provider-comparison.md
└── provider-cost-model.md
```

**Preliminary selection:** Quiltt as the primary orchestration layer with FinGoal enrichment; Plaid direct remains an alternative. The final choice requires technical and commercial validation. If access to a sandbox is unavailable, record the blocker, continue with the Mock Provider, and mark the integration-dependent acceptance items as unresolved.

Official reference links carried forward from the project vision:

- [Plaid Transactions](https://plaid.com/docs/transactions/)
- [Plaid Business Financial Management](https://plaid.com/use-cases/business-financial-management/)
- [Plaid Sandbox](https://plaid.com/docs/sandbox/)
- [Quiltt documentation](https://www.quiltt.dev/)
- [Quiltt Connector](https://www.quiltt.dev/connector)
- [Quiltt Webhooks](https://www.quiltt.dev/webhooks)
- [FinGoal enrichment integration](https://www.quiltt.dev/integrations/enrichment/fingoal)
- [FinGoal](https://fingoal.com/)
- [Quiltt pricing](https://www.quiltt.io/pricing)

## 0.9. Synthetic Financial Data Engine

**CR-0001 approved amendment:** Preserve personas and determinism; add two tenant contexts and explicit dual membership, with scoped seed/reset and negative fixtures. See [approved scope](../implementation/phase-00/CR-0001_APPROVAL.md).

A reproducible synthetic data engine allows the platform to be built, tested, and demonstrated independently of banking integration availability. It must generate coherent financial histories, not merely random merchants and amounts.

### 0.9.1. Demonstration personas

| Persona | Characteristics | Primary testing purpose |
|---|---|---|
| A — Salaried employee | Regular income, rent or mortgage, cards, subscriptions, savings | Personal finance |
| B — Family | Two incomes, shared accounts, child and vehicle expenses, goals | Household permissions and analytics |
| C — Freelancer | Irregular income, mixed accounts, software, equipment, tax reserves | Mixed expense intelligence |
| D — Small business owner | Separate LLC, personal accounts, operating expenses, owner transfers, loans | Unified view and entity separation |
| E — Financial stress | High debt, volatile cash flow, low reserves, unexpected expenses | Risk and forecasting scenarios |
| F — Multiple businesses | Separate businesses, common vendors, personal accounts, intercompany transfers | Isolation and complex financial relationships |

### 0.9.2. Generation requirements

Support one to 24 months of history, configurable incomes and expenses, regular and irregular payments, seasonality, subscription price changes, unexpected expenses, internal transfers, refunds, pending/posted transitions, mixed-use transactions, business expenses from personal accounts, personal expenses from business accounts, duplicate events, missing data, provider errors, and synchronization delays.

Use a fixed seed, explicit reference date, and generator version to produce reproducible fixtures. Generated histories must reconcile to the simulated balances according to the model. Keep ground-truth classifications and expected outcomes separate from application-visible data to support later classifier and AI evaluation. Do not use real financial records as fixtures.

Example command:

```bash
make seed PROFILE=freelancer MONTHS=12 SEED=42
```

### 0.9.3. Example synthetic freelancer history

| Month | Income | Expenses | Net cash flow |
|---|---:|---:|---:|
| June | $4,200 | $3,900 | $300 |
| July | $6,800 | $4,500 | $2,300 |
| August | $3,100 | $4,100 | -$1,000 |
| September | $7,400 | $5,200 | $2,200 |
| October | $5,600 | $4,700 | $900 |
| November | $3,900 | $4,400 | -$500 |
| **Total** | **$31,000** | **$26,800** | **$4,200** |

Two of the six months have negative net cash flow. This fixture will support future analysis of volatile income, cash reserves, and projected shortfalls.

The data engine will also support product demonstrations, UI development, load tests, and regression evaluation of financial algorithms. Demo reset must operate only on synthetic data and must not overwrite another user's workspace.

## 0.10. Application shell

**CR-0001 approved amendment:** Use validated brand tokens/assets and tenant-generation guards; clear old tenant state/in-flight results. Flags cannot grant permissions or release unavailable features. See [approved scope](../implementation/phase-00/CR-0001_APPROVAL.md).

Although the complete dashboard is planned for Phase 2, Phase 0 must deliver a responsive, navigable application shell connected to the API and synthetic financial data.

### 0.10.1. Navigation and workspace selection

The main navigation must provide Today, Understand, Future, Review, Journey, Ask AI, Accounts, and Settings. A workspace selector must support Personal, Business, and Unified views, displaying only authorized workspaces.

Illustrative dashboard values:

| Metric | Personal | IT Consulting LLC | Unified |
|---|---:|---:|---:|
| Cash balances | $2,850 | $12,400 | $15,250 |
| Income | $4,800 | $7,000 | $11,800 |
| Expenses | $3,420 | $5,400 | $8,820 |

These examples assume no overlapping accounts or inter-workspace flows. The actual demonstration must avoid duplicate accounts and distinguish consolidated cash from personally available cash. Metrics in Phase 0 are simple synthetic-data summaries, not completed financial analytics or spendability forecasts.

Future features must be clearly marked as unavailable rather than simulate operational financial advice.

### 0.10.2. Routes

| Route | Purpose | Phase 0 scope |
|---|---|---|
| `/` | Landing page | Basic |
| `/login` | Sign in | Functional |
| `/register` | Registration | Functional via OIDC |
| `/onboarding` | Initial setup | Functional |
| `/app/today` | Primary dashboard | Synthetic data |
| `/app/understand` | Financial analytics | Placeholder |
| `/app/future` | Forecasting | Placeholder |
| `/app/review` | Transaction review | Placeholder |
| `/app/journey` | Goals and engagement | Placeholder |
| `/app/ai` | AI assistant | Placeholder |
| `/app/accounts` | Financial accounts | Synthetic data |
| `/app/settings` | Settings | Basic |
| `/app/settings/workspaces` | Workspace management | Functional |
| `/app/settings/privacy` | Privacy Center | Basic |

### 0.10.3. Onboarding

```mermaid
flowchart TD
    A[Create account or sign in] --> B[Choose Personal, Business, or Both]
    B --> C[Create relevant workspaces]
    C --> D[Select financial goals and interests]
    D --> E[Choose synthetic demo profile]
    E --> F[Open first dashboard]
```

The onboarding experience should remain simple. Do not require detailed tax information, business identifiers, or banking credentials. The user must be able to experience the product before connecting a real account. Demo Mode is both a development tool and a future customer acquisition feature.

## 0.11. Security and privacy foundation

**CR-0001 approved amendment:** Enforce active tenant/membership AND workspace/source permission AND consent where required. No implicit platform/tenant-admin financial access; runtime RLS/context/pool and revocation checks apply. See [approved scope](../implementation/phase-00/CR-0001_APPROVAL.md).

Security must not be deferred until production deployment. Phase 0 establishes a threat model, data classification, permission boundaries, infrastructure requirements, and privacy controls that every later module must respect.

### 0.11.1. Data separation

```mermaid
flowchart TD
    I[Identity data: UUID, email, authentication reference] --> K[Controlled internal identity mapping]
    K --> F[Financial data: accounts, balances, transactions, workspaces]
    F --> D[Derived intelligence: aggregates, forecasts, insights]
    D -.-> A[Future AI context: minimum authorized data for a request]
```

Separating identity information from financial records helps limit exposure and manage access. UUID-based records remain pseudonymous personal data, not anonymous data. Aggregates, inferences, and AI context may also be sensitive.

### 0.11.2. Data collection and storage policy

| Data category | Proposed policy |
|---|---|
| Internal user UUID | Permitted |
| Email | Collect only when needed for authentication or approved communication |
| Workspace identifiers | Permitted |
| Transaction data | Minimum necessary fields, within authorized and contractually permitted purposes |
| Financial aggregates | Permitted within authorized purposes |
| Provider tokens | Protected server-side storage; short-lived sessions where appropriate |
| Bank login credentials | Do not collect or store |
| Full card and bank account numbers | Do not collect or store in Phase 0 |
| CVV | Prohibited |
| SSN | Do not collect |
| EIN | Do not collect without a justified future requirement |
| Raw provider payloads | Do not retain by default |
| Receipts and documents | Future encrypted object storage, subject to review |
| Financial data in logs | Prohibited |
| Behavioral advertising profiles or sale of financial data | Out of scope |

Document encryption in transit and at rest, managed keys, secret rotation, least-privilege service identities, backup protection, and recovery procedures. Use local test secrets only in synthetic environments. No production credentials or data may be placed in the repository, general-purpose automation tools, or development AI prompts.

### 0.11.3. Privacy Center and consent

The future Privacy Center will cover connected institutions, consent history, workspace sharing, AI settings, export, revocation, disconnection, and account deletion.

Phase 0 must implement the consent model, a basic consent display, and server-side enforcement of revocation against the corresponding scope. Separate application authentication, workspace membership, permission to access bank data, and permission for downstream uses. Model consent version, purpose, scope, grantor, timestamps, and revocation state.

Revocation must prevent newly unauthorized access immediately, including background jobs and cached responses. Provider-side disconnection, data deletion, retention exceptions, and handling of derived data and backups must be specified and tested in subsequent integration phases. Do not promise that local revocation alone removes all provider records.

### 0.11.4. Threat model

| Threat | Required control or planned mitigation |
|---|---|
| Access to another user's transactions | Central workspace authorization, RLS, negative tests |
| Compromised API token | Scoped tokens, secret management, rotation |
| Forged or replayed webhooks | Signature verification, replay protection, idempotent processing |
| Financial data leakage via logs | Allowlisted structured fields and redaction |
| SQL injection | Parameterized queries |
| Account compromise | OIDC, MFA where supported, rate limiting, secure session handling |
| Financial leakage through AI | Scoped tools, minimization, approved processing boundaries |
| Malicious instructions in transaction descriptions | Treat all external data as untrusted; never execute embedded instructions |
| Backup leakage | Encryption, access controls, recovery tests |
| Unauthorized export | Permission checks and audit events |
| Duplicate events or jobs | Idempotency and safe retries |
| Excessive employee access | Least privilege, controlled support access, auditability |

Also validate cross-workspace allocations, identifier manipulation, list/filter endpoints, cache-key isolation, OIDC issuer/audience/signature verification, and migration/runtime database roles. For browser sessions, use secure cookies or an equivalent documented design, CSRF protections where applicable, and a restrictive CORS policy.

Required documents:

```text
docs/security/
├── THREAT_MODEL.md
├── DATA_CLASSIFICATION.md
├── ACCESS_CONTROL.md
├── DATA_RETENTION.md
├── CONSENT_MODEL.md
├── INCIDENT_RESPONSE.md
└── COMPLIANCE_CHECKLIST.md
```

Before real customer onboarding, evaluate applicable U.S. financial and privacy regulation with qualified counsel, including GLBA, the FTC Safeguards Rule, applicable state privacy and breach laws, and CFPB Section 1033 requirements where relevant. Provider contractual restrictions must also be reviewed. Phase 0 documentation is not a certification of compliance.

References: [FTC Safeguards Rule guidance](https://www.ftc.gov/business-guidance/resources/ftc-safeguards-rule-what-your-business-needs-know), [CFPB Personal Financial Data Rights](https://www.consumerfinance.gov/compliance/compliance-resources/other-applicable-requirements/personal-financial-data-rights/).

### 0.11.5. Tax-related intelligence boundaries

1. A potential business expense is not automatically an allowable tax deduction.
2. A merchant name or card type is insufficient evidence of business purpose.
3. Personal and business expenses must be classified separately.
4. Future tax guidance must account for business structure, activity, jurisdiction, tax year, business-use allocation, documentation, and applicable rules.
5. Distinguish automated hypotheses, user confirmations, and professional review.
6. Do not calculate final tax liability or file tax returns in the initial product.

This approach is consistent with general IRS principles regarding business purpose, mixed-use expenses, and recordkeeping. Specific treatment, including capitalization, reimbursement, and deductibility, requires further review. The specialized Tax Readiness Engine belongs to Phase 3.

Reference: [IRS Business Expenses](https://www.irs.gov/businesses/small-businesses-self-employed/deducting-business-expenses).

## 0.12. Infrastructure foundation

### 0.12.1. Development environment

Use an Ubuntu VM on Proxmox for the initial synthetic-data development environment. Docker Compose should provide a reproducible setup that also runs on a suitable developer workstation or CI runner.

```mermaid
flowchart TD
    GH[GitHub repository and CI] --> HOST[Proxmox development host]
    subgraph VM[Ubuntu VM / Docker Compose]
        C[Caddy reverse proxy]
        WEB[Next.js frontend]
        API[FastAPI backend]
        IDP[Keycloak OIDC]
        DB[(PostgreSQL)]
        R[(Redis)]
        Q[RabbitMQ]
        W[Celery worker]
        C --> WEB
        C --> API
        C --> IDP
        WEB --> API
        API --> DB
        API --> R
        API --> Q
        Q --> W
        W --> DB
    end
    HOST --> VM
```

| Component | Typical internal port |
|---|---:|
| Next.js | 3000 |
| FastAPI | 8000 |
| PostgreSQL | 5432 |
| Redis | 6379 |
| RabbitMQ | 5672 |
| Keycloak | 8080 |
| Celery worker | Internal; no public listener |
| Caddy | 443 for HTTPS |

These are example internal ports, not public exposure requirements. Database, cache, broker, and administration endpoints must not be exposed to the Internet.

| VM resource | Minimum | Comfortable configuration |
|---|---:|---:|
| CPU | 4 vCPU | 8 vCPU |
| RAM | 8 GB | 16 GB |
| SSD | 60 GB | 100 GB |
| GPU | Not required | Not required |

A GPU is unnecessary in Phase 0. AI infrastructure will be considered in later phases.

### 0.12.2. Proposed production architecture

Production must be isolated from development. AWS is the preliminary candidate for managed production infrastructure.

| Component | Proposed AWS service |
|---|---|
| Container hosting | ECS Fargate |
| Database | RDS PostgreSQL |
| Cache | ElastiCache |
| Task queue | SQS |
| Authentication | Cognito |
| Object storage | S3 |
| Key management | KMS |
| Secrets | Secrets Manager |
| Container registry | ECR |
| Monitoring | CloudWatch |
| Load balancing | Application Load Balancer |
| Web protection | AWS WAF |
| Infrastructure as code | OpenTofu |

If SQS is selected, evaluate Celery transport compatibility, retries, acknowledgments, visibility timeouts, dead-letter queues, and differences from RabbitMQ. Production architecture remains provisional until a deployment ADR, cost assessment, and security review are completed.

Phase 0 does not require deploying all production resources. Document the target architecture, environment boundaries, and future deployment gates.

### 0.12.3. Environment separation

| Environment | Purpose | Allowed data |
|---|---|---|
| Local | Development | Synthetic |
| Development | Integration testing | Synthetic and sandbox |
| Staging | Release validation | Synthetic and sandbox |
| Production | Real users after approval | Authorized financial data |

Each environment requires independent secrets, database instances, identity configuration, and provider settings. Prevent sandbox-to-production credential reuse. Phase 0 deployments must not be configured to ingest live banking data.

## 0.13. API foundation

**CR-0001 approved amendment:** Publish verified tenant context and bounded own-membership/config metadata. IDs/host/header are selectors, not grants. Regenerate actual contracts and reject scope mismatch without leaks. See [approved scope](../implementation/phase-00/CR-0001_APPROVAL.md).

Use a versioned REST API at `/api/v1/` for application clients. Health endpoints may remain outside the versioned API.

### 0.13.1. Initial endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service liveness |
| GET | `/ready` | Dependency readiness |
| GET | `/api/v1/users/me` | Current authenticated user |
| GET | `/api/v1/workspaces` | Authorized workspaces |
| POST | `/api/v1/workspaces` | Create a workspace |
| GET | `/api/v1/workspaces/{id}` | Workspace details |
| PATCH | `/api/v1/workspaces/{id}` | Update workspace settings |
| GET | `/api/v1/accounts` | Authorized accounts |
| GET | `/api/v1/transactions` | Authorized synthetic transactions |
| GET | `/api/v1/consents` | Current applicable consent records |
| POST | `/api/v1/consents/{id}/revoke` | Revoke an authorized consent |
| GET | `/api/v1/demo/profiles` | Available demo personas |
| POST | `/api/v1/demo/activate` | Activate synthetic demo data |

Use OIDC for authentication rather than implementing custom password handling. Every financial endpoint must enforce server-side authorization. A workspace ID supplied by the client is a requested scope, not proof of permission. List and aggregated queries require the same controls as individual record access.

### 0.13.2. API standards

Define standard pagination, error formats, request IDs, monetary values, currency and timezone conventions, validation, versioning, authentication, authorization, and rate limiting. Generate OpenAPI from the backend and use it to generate a typed frontend client. Do not expose secret values or detailed internal dependency information through health endpoints.

## 0.14. CI/CD and development standards

Every code change must pass automated checks before merging into the main branch.

```mermaid
flowchart TD
    A[Developer or Codex] --> B[GitHub pull request]
    B --> C[Lint and type checking]
    C --> D[Unit tests]
    D --> E[Integration and financial invariant tests]
    E --> F[Security and dependency scanning]
    F --> G[Container builds]
    G --> H[Required checks and review]
    H --> I[Merge to main]
```

### 0.14.1. Development tooling

| Check | Proposed tool |
|---|---|
| Python linting | Ruff |
| Python type checking | mypy or Pyright |
| Python tests | pytest |
| TypeScript checks | tsc |
| Frontend linting | ESLint |
| Formatting | Ruff Format and Prettier |
| Frontend unit tests | Vitest |
| Browser tests | Playwright |
| Secret scanning | Gitleaks |
| Container scanning | Trivy |
| Dependency auditing | pip-audit and pnpm audit |

Set required checks, document how security findings are triaged, and avoid granting unnecessary privileges or production credentials to CI. Run database migrations against an empty test database in CI. Critical financial and access-control tests must not be skipped to achieve a passing build.

### 0.14.2. Branching strategy

Use short-lived feature and fix branches, for example:

```text
main
feature/identity
feature/workspaces
feature/provider-abstraction
feature/synthetic-data
fix/transaction-integrity
fix/workspace-authorization
```

Require pull requests and passing mandatory checks. Configure branch protection where repository permissions and plan allow it; otherwise document the gap as a blocker. Do not deploy unreviewed code directly to production.

### 0.14.3. Developer experience

A developer should be able to clone and start the application with a small number of documented commands:

```bash
git clone <repository-url>
cd financial-copilot
cp .env.example .env
make bootstrap
make up
make seed
make test
```

Provide and document the following additional commands:

```bash
make down
make logs
make migrate
make lint
make test-security
make test-integration
make generate-api-client
make reset-demo
```

`make bootstrap` should validate prerequisites and prepare local-only configuration. Destructive demo reset operations must verify environment and scope before executing. README instructions must explain setup, dependencies, expected output, and troubleshooting.

## 0.15. Architecture Decision Records (ADRs)

**CR-0001 approved amendment:** ADR-014 is the accepted tenant architecture scope; ADR-013 remains reserved for provider selection. Historical Proposed ADR statuses require explicit reconciliation, not automatic relabeling. See [approved scope](../implementation/phase-00/CR-0001_APPROVAL.md).

Record material architectural choices so future developers and AI coding agents understand both the implementation and its rationale.

| ADR | Subject |
|---|---|
| ADR-001 | Modular monolith architecture |
| ADR-002 | Python and FastAPI backend |
| ADR-003 | Next.js frontend |
| ADR-004 | PostgreSQL as the primary local data store |
| ADR-005 | Financial workspace model |
| ADR-006 | Provider abstraction layer |
| ADR-007 | Monetary precision and transaction integrity |
| ADR-008 | Identity and access management |
| ADR-009 | Data privacy and retention |
| ADR-010 | Development and production isolation |
| ADR-011 | AI data access principles |
| ADR-012 | Background processing architecture |
| ADR-013 | Initial financial provider selection |

Every ADR must contain status, context, alternatives, decision, consequences, and conditions for reconsideration. Unresolved choices must remain Proposed rather than being marked Accepted without evidence or approval.

## 0.16. Implementation tasks for Codex

**CR-0001 approved amendment:** Use the approved CR remediation sequence. P0-04 hard/start adds P0-03; P0-12 hard/start adds P0-07. Existing IDs, history and single-task independent review remain. See [approved scope](../implementation/phase-00/CR-0001_APPROVAL.md).

The following work packages can be converted to GitHub issues. Keep each implementation independently reviewable and include evidence of tests and relevant documentation in its pull request.

| ID | Work package | Required deliverables | Dependencies |
|---|---|---|---|
| P0-01 | Repository initialization | Monorepo, README, AGENTS.md, repository configuration, ADR templates | None |
| P0-02 | Development infrastructure | Docker Compose, PostgreSQL, Redis, RabbitMQ, OIDC provider, Makefile | P0-01 |
| P0-03 | Backend foundation | FastAPI, configuration, dependency injection, DB connectivity, health checks, OpenAPI | P0-01, P0-02 |
| P0-04 | Frontend foundation | Next.js, TypeScript, responsive application shell, UI foundations | P0-01 |
| P0-05 | Identity and authentication | OIDC integration, user lifecycle, session handling, protected routes | P0-02–04 |
| P0-06 | Workspace management | Personal, Household, Business model, memberships, workspace selector, access policy | P0-05 |
| P0-07 | Financial domain model | Accounts, transactions, allocations, classifications, balances, migrations and invariants | P0-03, P0-06 |
| P0-08 | Provider abstraction | Typed contracts, capabilities, Mock Provider, contract tests | P0-07 |
| P0-09 | Provider feasibility | Quiltt and Plaid sandbox investigations, FinGoal evaluation, provider comparison and cost model | P0-01; technical integration follows P0-08 |
| P0-10 | Synthetic data engine | Six personas, reproducible histories, edge cases, ground truth | P0-07, P0-08 |
| P0-11 | Security foundation | Threat model, authorization tests, data classification, secret and consent models | Starts with P0-01; continues throughout |
| P0-12 | Background workers | Celery, broker, retry and idempotency policy, sample background task | P0-02, P0-03 |
| P0-13 | Observability | Structured redacted logs, request IDs, metrics, health checks | P0-03, P0-12 |
| P0-14 | CI/CD pipeline | Automated builds, tests, scanning, required checks | Starts with P0-01; evolves with implementation |
| P0-15 | Integration and demo | Working onboarding, synthetic workspaces and accounts, dashboard shell | Relevant P0-02–14 deliverables |
| P0-16 | Phase completion review | Acceptance results, ADR review, documentation, Phase 1 handoff | P0-15 and all mandatory gates |

### 0.16.1. Issue checklist

- [ ] P0-01 — Repository Initialization
- [ ] P0-02 — Development Infrastructure
- [ ] P0-03 — Backend Foundation
- [ ] P0-04 — Frontend Foundation
- [ ] P0-05 — Identity & Authentication
- [ ] P0-06 — Workspace Management
- [ ] P0-07 — Financial Domain Model
- [ ] P0-08 — Provider Abstraction
- [ ] P0-09 — Provider Feasibility
- [ ] P0-10 — Synthetic Data Engine
- [ ] P0-11 — Security Foundation
- [ ] P0-12 — Background Workers
- [ ] P0-13 — Observability
- [ ] P0-14 — CI/CD Pipeline
- [ ] P0-15 — Integration & Demo
- [ ] P0-16 — Phase Completion Review

### 0.16.2. Suggested implementation sequence

| Work period | Main activities |
|---|---|
| Days 1–2 | Repository setup, infrastructure, initial ADRs, provider research, CI foundations |
| Days 3–4 | Backend and frontend foundations, OIDC, workspace model |
| Days 5–6 | Financial domain, migrations, provider gateway, mock integration |
| Days 7–8 | Synthetic fixtures, workers, observability, application integration |
| Days 9–10 | End-to-end demo, security and financial invariants, documentation, phase review |

Provider research, security work, tests, and CI should run throughout the phase rather than be treated as final cleanup. The following effort estimate is illustrative and not a committed delivery schedule.

| Area | Estimated engineering hours |
|---|---:|
| Architecture and documentation | 6–10 |
| Infrastructure and CI/CD | 8–12 |
| Backend and financial model | 14–20 |
| Frontend and application shell | 8–12 |
| Provider research | 6–10 |
| Synthetic data engine | 6–10 |
| Security and testing | 10–16 |
| Integration and review | 4–6 |
| **Total** | **62–96** |

This estimate is for an initial foundation built by an experienced developer using coding assistance. External approvals, security remediation, production deployment, and legal review are excluded. The team should re-estimate after the first implementation tasks and provider feasibility checks.

### 0.16.3. Instructions for each Codex task

Before making changes, read `PROJECT_VISION.md`, `AGENTS.md`, this phase specification, and relevant ADRs. Implement only the assigned work package, document deviations, add or update tests, and run the required checks. A task report must include changed files, commands executed, actual results, unresolved risks, and any new ADRs. Do not mark unexecuted checks as passed or enable real provider access to make a demonstration appear functional.

## 0.17. Test scenarios

**CR-0001 approved amendment:** Retain original scenarios and add the applicable WL-01..28 catalog from approved task amendments; no workspace test substitutes for tenant evidence. See [approved scope](../implementation/phase-00/CR-0001_APPROVAL.md).

Create a permanent regression suite for financial integrity, authorization, and platform foundations.

| Test ID | Scenario | Expected result |
|---|---|---|
| T-001 | Create a Personal Workspace | Successful creation with owner membership |
| T-002 | Create a Business Workspace | Successful independent workspace creation |
| T-003 | Create multiple businesses | Separate workspace identities and permissions |
| T-004 | Switch workspace | Only the corresponding authorized data is displayed |
| T-005 | Access another user's workspace | Access denied; no data leakage |
| T-006 | Retrieve a personal transaction via business workspace | Denied without explicit source permission |
| T-007 | Import the same source transaction twice | No duplicate normalized record |
| T-008 | Split an expense between personal and business | Allocations reconcile to source amount |
| T-009 | Finalize an inconsistent allocation set | Validation failure; no partial write |
| T-010 | Store and calculate monetary values | Exact results without binary float rounding errors |
| T-011 | Connect through Mock Provider | Successful simulated lifecycle |
| T-012 | Generate fixtures with identical seed, date, and version | Identical deterministic output |
| T-013 | Revoke consent | Relevant authorization is withdrawn |
| T-014 | Restart containers | Persistent data survives |
| T-015 | Execute the same background task twice | No duplicate side effects |
| T-016 | Trigger a processing error | Sensitive financial values and credentials absent from logs |
| T-017 | Build through CI | Required checks and build succeed |
| T-018 | Show unified financial summary | No ownership or permission mixing; no repeated account balances |
| T-019 | Modify a transaction allocation | Original source facts remain intact |
| T-020 | Query data after consent revocation | Access denied within the revoked scope |

For algorithms not implemented until later phases, create fixtures and expected outcomes but do not report them as executed passing tests. Label such scenarios as deferred. In particular, full provider deduplication, transfer matching, and production synchronization are not Phase 0 functionality.

## 0.18. Definition of Done

**CR-0001 approved amendment:** Require approved tenant scope, revised prerequisite and P0-07 independent acceptance, migration/recovery evidence and explicit CR closure; all original DoD remains mandatory. See [approved scope](../implementation/phase-00/CR-0001_APPROVAL.md).

Phase 0 is complete when the following mandatory acceptance criteria are satisfied and supported by actual test or review evidence:

- [ ] GitHub repository is initialized and structured.
- [ ] `PROJECT_VISION.md` and `AGENTS.md` are present.
- [ ] Key architectural decisions are documented in ADRs.
- [ ] The application starts through Docker Compose.
- [ ] Frontend communicates with the backend API.
- [ ] Registration and authentication function through OIDC.
- [ ] Users can create Personal and Business Workspaces.
- [ ] The Household model exists and access boundaries are tested.
- [ ] The workspace selector works.
- [ ] Unauthorized access to financial data is blocked.
- [ ] PostgreSQL migrations succeed on a clean database.
- [ ] The foundational financial domain model is implemented.
- [ ] Monetary precision and allocation integrity are enforced and tested.
- [ ] The Provider Abstraction Layer is implemented.
- [ ] Mock Provider returns normalized financial data.
- [ ] At least six synthetic financial personas are available.
- [ ] Demo Mode works without external banking APIs.
- [ ] A background worker executes an idempotent demonstration task.
- [ ] Quiltt, Plaid, and FinGoal feasibility is documented, including unresolved terms and sandbox limitations.
- [ ] Threat Model and Privacy Requirements are documented.
- [ ] CI/CD runs mandatory automated checks.
- [ ] Secrets and real financial data are absent from the repository.
- [ ] All mandatory implemented Phase 0 tests pass; deferred tests are explicitly recorded.
- [ ] README enables a new developer to start the application independently.
- [ ] A Phase 1 handoff lists dependencies, unresolved questions, and provider-related blockers.

External access or commercial approval may block a particular provider experiment without blocking the synthetic prototype. Such exceptions must be explicitly documented and approved; they must not be represented as successful validation. Live banking access remains prohibited until the relevant later-phase gates are met.

## 0.19. Expected outcome and roadmap

At the end of Phase 0, the project should have a minimal functioning application that demonstrates the core concept. A user can sign in, create personal and business workspaces, choose a synthetic persona, view demonstration accounts and transactions, and switch between authorized personal, business, and unified financial views.

The application does not yet connect to real bank accounts, implement complete forecasting, provide tax recommendations, or use an LLM for financial analysis. It establishes the architecture on which these capabilities can be built.

| Phase | Objective |
|---|---|
| **0** | **Product & Technical Foundation (this document)** |
| 1 | Financial Data Foundation |
| 2 | Core Dashboard & Financial Analytics |
| 3 | Business Expense Intelligence |
| 4 | Predictive Intelligence & Financial Digital Twin |
| 5 | AI Financial Copilot |
| 6 | Gamification, Engagement & Monetization |
| 7 | Production Readiness & Controlled Beta |
| 8 | Platform Expansion |

### Architecture decisions and open questions

| Preliminary decision | Rationale |
|---|---|
| Modular monolith instead of microservices | Reduce operational and development complexity |
| Python backend | Support future analytics, forecasting, and ML |
| Workspace-centric architecture | Support personal, household, and multiple business contexts |
| Independent provider gateway | Reduce vendor lock-in |
| Synthetic data engine from the first phase | Develop and test without live banking access |
| OIDC rather than custom authentication | Reduce avoidable authentication risks |
| Defer LLM integration | Establish trustworthy financial data and access controls first |
| AWS as production candidate | Managed, isolated infrastructure |
| Proxmox for synthetic development | Reuse existing development resources |

The proposed stack is not final. Provider sandbox experiments, contractual and commercial conditions, applicable legal requirements, and actual implementation remain work to be completed. In particular, Phase 1 must resolve provider profile mapping, business account coverage, synchronization and deletion semantics, entitlement scopes, and verified data-use rights before enabling the corresponding integrations.

### Long-term proprietary components

The project's intellectual property should develop around four core engines:

1. **Financial Domain Engine:** A unified, trustworthy model for personal, business, and mixed finances.
2. **Expense Intelligence Engine:** Understanding the real economic purpose of transactions independently of the source account.
3. **Financial Digital Twin:** Forecasting financial outcomes and simulating future decisions.
4. **Financial Copilot AI:** Turning verified financial information into understandable, actionable, and appropriately qualified insights.

Plaid, FinGoal, and Quiltt provide valuable data and infrastructure. Our differentiation should come from financial understanding, predictive capabilities, expense intelligence, and the user experience built on top of that data.

Phase 0 establishes a foundation on which all four engines can evolve without repeatedly redesigning the core platform.
