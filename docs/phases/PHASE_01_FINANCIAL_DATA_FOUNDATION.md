# Phase 1 — Financial Data Foundation

> End-user product acceptance (2026-12-09): [USR-01–20/60 criteria](../design/END_USER_REQUIREMENTS_ACCEPTANCE.md)
> are maintainer accepted_product. Reuse current Phase1 identity/source/history/review/
> allocation/privacy contracts for bounded U1–U3/U6 work and stage U4/U5 analytics in
> Phase2. Criteria traceability and actual readiness must be reconciled per assignment;
> product approval does not change task states, denominator, source evidence or phase/
> deployment authority. Privacy and applicable financial invariants apply from the first slice.

> Maintainer product amendment (2026-12-09): own-tenant Tenant Administrator reads
> all authorized customer accounts and transactions by role; delegated specialists
> use statistics/account/transaction dashboards under a versioned registration
> analysis agreement. [Access plan](../implementation/phase-01/TENANT_ANALYSIS_ACCESS_PLAN.md)
> and [ADR-021 Proposed](../decisions/ADR-021-tenant-analysis-access.md) define additive
> role/analysis-authorization/RLS reconciliation. Original Owner-only contracts below
> remain actual accepted source behavior until changed through bounded verified work.
> Preserve tenant isolation/ownership/read-only banking, source/purpose/provider rights
> and independent phase/release gates; no auto task/manifest/code activation here.

> P1-01 reconciliation update (2026-12-05): P0-16 is accepted and the bounded
> architecture audit is authorized. Use the [current source reconciliation](PHASE_01_RECONCILIATION.md)
> and [extension map](../architecture/PHASE_01_EXTENSION_MAP.md). Task dependencies
> are advisory; actual scope/access/consent invariants remain mandatory. Section
> 1.29 ADR numbers are historical examples, not allocations: accepted ADR-014/015
> must not be overwritten and ADR-013 remains reserved. Full pack material decisions
> remain under review; this notice does not approve provider rights or live use.


## Financial Copilot: Unified Personal and Small Business Financial Intelligence

| Document metadata | Value |
|---|---|
| Document path | `docs/phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md` |
| Version | 0.1 |
| Status | Proposed implementation specification |
| Parent document | [PROJECT_VISION.md](../../PROJECT_VISION.md), version 0.2 |
| Previous phase | [Phase 0 — Product & Technical Foundation](PHASE_00_FOUNDATION.md) |
| Next phase | Phase 2 — Core Dashboard & Financial Analytics |
| Primary integrations | Quiltt, Plaid, FinGoal |
| Access mode | Read-only financial connectivity |
| Initial market | United States |
| Estimated effort | Approximately 158–252 engineering hours; excludes optional CSV import, external approvals, and production remediation |

> This specification is a development plan, not a report of completed implementation. Provider-specific examples are subject to verification against the selected API version, sandbox behavior, entitlements, and commercial agreements. All example financial records and operational metrics are synthetic.

## 1.1. Phase objectives

Phase 0 establishes the architectural foundation. Phase 1 builds the financial data infrastructure on top of it.

The objective is to implement the complete financial data lifecycle: from obtaining permission to connect an account to storing a validated, normalized, and enriched financial transaction in the internal database.

All subsequent components depend on the quality of this information:

- Financial Dashboard and Safe to Spend Engine.
- Business Expense Intelligence and Tax Readiness Engine.
- Financial Digital Twin and predictive analytics.
- AI Financial Copilot.
- Financial Health Score and Gamification Engine.

The priority is financial accuracy, reliable connectivity, and controlled data processing rather than the number of user-facing features.

### Expected deliverables

| Deliverable | Expected outcome |
|---|---|
| Bank connectivity | Connect supported personal, joint, and business accounts |
| Financial synchronization | Initial import, historical backfill, updates, and recovery |
| Unified financial data | Provider-independent accounts, transactions, and balances |
| Transaction enrichment | Categories, merchants, and authorized FinGoal attributes |
| Consent and privacy | Manage permissions, disconnect accounts, export and delete data |
| Data reconciliation | Handle duplicates, corrections, removals, and missing information |
| Account management UI | Functional connection and transaction management |
| Data quality monitoring | Evaluate freshness, coverage, integrity, and readiness |

### 1.1.1. Dependencies on Phase 0

Before starting implementation, verify the Phase 0 acceptance criteria and inspect the actual repository. Do not assume that proposed architecture or migrations have already been implemented.

| Component | Phase 1 dependency |
|---|---|
| Financial Workspaces | Personal, household, and business boundaries |
| Provider Abstraction Layer | Provider integration contracts |
| PostgreSQL Financial Domain | Canonical data storage |
| OIDC Authentication | User identification and sessions |
| Authorization Layer | Object-level and workspace-level access |
| Background Workers | Asynchronous synchronization |
| Consent Model | Permission enforcement |
| Synthetic Data Engine | Reproducible financial and failure scenarios |
| CI/CD | Automated quality checks |
| Application Shell | Account and transaction interfaces |

Extend existing modules, models, and migrations rather than creating duplicate implementations. Resolve discrepancies through documented ADRs before making incompatible changes.

## 1.2. Financial provider integration strategy

Retain the provider-independent architecture proposed in Phase 0, with clearer separation of responsibilities.

```mermaid
flowchart TD
    UI[Financial Copilot] --> GW[Internal Provider Gateway]
    GW <--> Q[Quiltt]
    Q <--> P[Plaid]
    Q <--> MX[MX]
    Q <--> F[Finicity]
    P <--> B[Financial institutions]
    MX <--> B
    F <--> B
    Q <--> FG[FinGoal enrichment]
    Q --> PIPE[Internal financial data pipeline]
    PIPE --> DB[(Canonical PostgreSQL storage)]
    GW -. Optional direct integration .-> P
```

### 1.2.1. Quiltt capabilities

Quiltt is the primary integration candidate. Its documented capabilities include the following, subject to the selected environment, provider, product entitlement, and API version.

| Capability | Mechanism |
|---|---|
| Bank connectivity | Quiltt Connector |
| Profile management | Profile API |
| Financial data access | GraphQL API |
| Transaction history | Up to 24 months where available |
| Connection lifecycle | Connection API |
| Synchronization | Provider-managed synchronization |
| Update notifications | Webhooks |
| Client-facing updates | GraphQL subscriptions, where supported |
| Categorization | Integrated enrichment services |
| FinGoal insights | Transaction enrichment and profile insights |

Quiltt can orchestrate transaction enrichment and expose FinGoal results through its GraphQL data model, including `remoteData` where supported. Confirm exact fields and behavior through schema inspection and sandbox contract tests. Do not send transactions directly to FinGoal again when enrichment has already been performed through Quiltt.

### 1.2.2. Adapter implementation priorities

| Adapter | Phase 1 scope |
|---|---|
| `MockProviderAdapter` | Required; fully functional |
| `QuilttProviderAdapter` | Required; primary integration |
| `FinGoalEnrichmentAdapter` | Required; consume enrichment through Quiltt |
| `PlaidDirectAdapter` | Optional; implement only if justified by feasibility results |
| `CSVImportAdapter` | Optional extension |
| `ManualAccountAdapter` | Optional extension |

Implement provider capability detection rather than assuming that all providers offer equivalent operations. The internal model must accommodate direct Plaid integration without requiring a rewrite of financial analytics.

**Architectural invariant:** analytics, forecasting, business expense analysis, and AI modules must never call Quiltt, Plaid, or FinGoal directly. They consume internal financial repositories and domain services.

## 1.3. Financial Data Pipeline architecture

Organize financial processing as a staged, event-driven pipeline within the Modular Monolith architecture.

```mermaid
flowchart TD
    A[Data acquisition] --> B[Ingestion gateway]
    B --> C[Normalize]
    C --> D[Resolve identity]
    D --> E[Reconcile revisions and removals]
    E --> V[Validate bank facts]
    V --> DB[(Canonical storage)]
    DB --> O[Transactional event outbox]
    DB --> F[Enrichment processing]
    F --> G[Validate and map enrichment]
    G --> DB2[(Versioned enrichment and classifications)]
    DB2 --> O
    DB --> Q[Data quality evaluation]
    DB2 --> Q
    Q --> O
    O --> H[Internal domain events]
```

| Component | Responsibility |
|---|---|
| Data Acquisition | Retrieve provider data |
| Ingestion Gateway | Validate source, permissions, and structure |
| Normalization Engine | Convert data to the canonical model |
| Identity Resolution | Resolve account and transaction identities |
| Reconciliation Engine | Handle duplicates, revisions, and removals |
| Enrichment Engine | Retrieve and map categories, merchants, and attributes |
| Data Quality Engine | Evaluate integrity, completeness, and freshness |
| Canonical Storage | Persist data transactionally |
| Domain Event Bus | Notify downstream consumers |

These are logical components, not independent microservices. Reuse PostgreSQL, Celery, and the task infrastructure established in Phase 0.

Enrichment must not block persistence of validated bank facts. If FinGoal is unavailable, store the transaction with an appropriate enrichment status and process the enrichment later. Failures must not silently discard financial information.

## 1.4. External provider configuration

### 1.4.1. Quiltt environment configuration

Configure separate environments for development, integration testing, and eventual production. Real customer data must not enter development or staging.

Required configuration includes sandbox credentials, Connector configuration, upstream provider selection, FinGoal enrichment, webhook subscriptions, redirect URLs, transaction history settings, GraphQL schema and API version, and usage monitoring.

Candidate product entitlements:

| Product or capability | Initial requirement |
|---|---|
| `ACCOUNT_BALANCES_AND_TRANSACTIONS` | Required |
| `ACCOUNT_BALANCE_REFRESHES` | Optional |
| `ACCOUNT_TRANSACTIONS_REFRESHES` | Optional |
| `ACCOUNT_OWNERS` | Only if justified by a specific use case |
| `LIABILITIES` | Future phases |
| `INVESTMENTS` | Future phases |
| `ACCOUNT_STATEMENTS` | Future phases |
| `ACCOUNT_NUMBERS` | Do not request |
| Money movement | Do not enable |

Product names are reference identifiers from the design research, not a substitute for confirming the current provider configuration. Request the minimum necessary access. Full account numbers, routing numbers, and payment initiation permissions are not required.

### 1.4.2. Plaid configuration

If Plaid is used through Quiltt, determine who manages production credentials, which products are enabled, and how usage is billed.

For potential direct integration, document Plaid Link, Transactions Sync, Transactions Refresh, Recurring Transactions, Balance, Item Management, and webhook verification.

Plaid sandbox includes small-business testing scenarios, including `user_small_business` in supported configurations. Confirm the available fixture and products. Sandbox behavior does not establish actual commercial bank account coverage.

### 1.4.3. FinGoal configuration

Enable and validate the following capabilities if included in the selected agreement and user permissions:

| Capability | Purpose |
|---|---|
| Transaction Enrichment | Transaction-level categorization and merchant data |
| Profile Insights | Additional financial behavior indicators |

Validate FinGoal through Quiltt Sandbox and test enrichment of newly imported and historical transactions. Existing transactions may be enriched during later synchronization cycles depending on configuration; verify this behavior.

Before production, obtain confirmation of permitted personal, household, and business use cases, retention rights, derived-data rights, and restrictions on downstream processing. Do not enable external AI processing in this phase.

## 1.5. Provider Profile and Workspace mapping

Provider Profiles represent external authorization contexts; Financial Workspaces represent application-level financial contexts. They must not automatically be treated as equivalent.

### 1.5.1. Proposed mapping

```mermaid
flowchart TD
    U[User identity] --> PP[Authorized provider profiles]
    U --> W[Financial workspaces]
    PP --> C[Provider connections]
    C --> A[Canonical accounts]
    W --> G[Explicit account access grants]
    G --> A
    A --> T[Transactions]
    T --> AL[Purpose allocations]
    AL --> W
```

As a preliminary decision, map a provider profile to the authorized subject or permission context rather than automatically creating a provider profile per Workspace. Separate legal entities may require separate external profiles. Validate the mapping against bank authorization, provider terms, licensing, and pricing before selecting the final approach.

A single user may have personal checking and credit cards, a joint household account, business accounts for two LLCs, and a mixed-use credit card. Avoid unnecessary repeated bank connections, but never reuse an authorization to access an entity or account outside its legitimate scope.

### 1.5.2. Ownership, authorization, and purpose

| Entity | Responsibility |
|---|---|
| User | Application identity |
| Workspace | Financial context |
| Business Entity | Business activity or legal entity |
| Provider Profile | External authorization context |
| Connection | Financial institution connectivity |
| Financial Account | Canonical representation of an account |
| Account Grant | Explicit permission to access account data |
| Transaction Allocation | Economic attribution of a transaction or portion |

Maintain one canonical account representation within a verified authorization boundary. When an account appears in multiple permitted views, avoid copying or double-counting its transactions. Do not merge identities across unrelated users or entities solely because account metadata matches.

Account ownership, authorization, account usage, transaction purpose, and tax review status are independent attributes. An allocation to a business does not itself grant access to the original personal account.

## 1.6. Bank Account Connection Flow

### 1.6.1. User journey

1. Select Add bank account.
2. Select a personal, household, business, or mixed-use context.
3. Review requested data access and processing purposes.
4. Launch the provider-hosted Quiltt Connector and authorize bank access.
5. Verify the resulting connection on the backend.
6. Discover the accounts within the granted permission scope.
7. Confirm each account's intended usage and applicable workspace.
8. Import current balances and recent transactions.
9. Run historical backfill in the background.
10. Display data readiness and any missing information.

The user interacts with the bank or provider-hosted authorization flow. Our application never collects bank passwords or MFA codes.

### 1.6.2. Account assignment UI

Illustrative connection result:

| Account | Mask | Usage | Example balance |
|---|---|---|---:|
| Chase Total Checking | 4821 | Personal | $2,850 |
| Chase Freedom Unlimited | 1934 | Mixed | $1,240 owed |
| Chase Business Complete | 7290 | Business | $12,400 |

The account designation control must support Personal, Household, Business, Mixed use, and Unknown. Business designation requires choosing an authorized Business Workspace. Mixed-use accounts can contain transactions attributed to several workspaces.

Suggest account usage based on available metadata, but allow correction. Changing usage does not change legal ownership or create access grants for workspace members. Separate ownership and usage fields in both UI and database.

### 1.6.3. Backend session management

Quiltt uses profile-scoped session tokens for authorized API and Connector operations. Confirm token capabilities before exposing them to any client.

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant B as Backend
    participant Q as Quiltt
    participant Bank as Bank
    U->>F: Connect account
    F->>B: Request connector session
    B->>B: Verify identity, permission, consent
    B->>Q: Create authorized profile session
    Q-->>B: Session token
    B-->>F: Scoped connector session
    F->>Q: Launch Connector
    Q->>Bank: Bank authorization
    Bank-->>Q: Permissioned access
    Q-->>F: Connector callback
    Q->>B: Connection notification
    B->>Q: Verify connection and account scope
    B-->>F: Verified connection state
```

Security requirements:

- Never expose environment API secrets to the frontend.
- Resolve provider profile references on the server; reject arbitrary client-supplied profile IDs.
- Treat connector callbacks as untrusted hints until verified through the API.
- Bind connection sessions to the authenticated user and authorized context; prevent replay and cross-user callback substitution.
- Use short-lived tokens and the narrowest supported permissions. Apply session expiration and revocation mechanisms supported by the provider.
- If a profile token exposes all accounts in that profile, never issue it to a member who may see only a subset. Use backend-mediated, filtered financial queries instead.
- Do not place provider tokens in URLs, analytics, application logs, or persistent browser storage.

## 1.7. Connection Lifecycle Management

Connections may expire, require repair, become degraded, or be revoked. Model the lifecycle explicitly.

```mermaid
stateDiagram-v2
    [*] --> Created
    Created --> Authorizing
    Authorizing --> InitialSync
    Authorizing --> NeedsRepair
    InitialSync --> Active
    InitialSync --> Degraded
    Active --> Degraded
    Active --> NeedsRepair
    Degraded --> Active
    Degraded --> NeedsRepair
    NeedsRepair --> Authorizing
    Created --> Disconnecting
    Authorizing --> Disconnecting
    InitialSync --> Disconnecting
    Active --> Disconnecting
    Degraded --> Disconnecting
    NeedsRepair --> Disconnecting
    Disconnecting --> Disconnected
    Disconnected --> [*]
```

### 1.7.1. Provider status mapping

The following Quiltt status mapping is a design reference. Verify exact enum values and transitions against the pinned schema.

| External status | Internal state |
|---|---|
| `INITIALIZING` | Initializing |
| `SYNCING` | Syncing |
| `SYNCED` | Active |
| `ERROR_REPAIRABLE` | Needs repair |
| `ERROR_INSTITUTION` | Degraded |
| `ERROR_PROVIDER` | Degraded |
| `ERROR_SERVICE` | Degraded |
| `DISCONNECTING` | Disconnecting |
| `DISCONNECTED` | Disconnected |

Normalize provider status into the internal state machine, retaining the original code for diagnostics. Unknown statuses must fail safely rather than imply a healthy connection. Repairable errors should initiate the authorized Connector reconnect flow.

Track independent dimensions:

| Dimension | Example states |
|---|---|
| Authorization | Authorized, Expired, Revoked |
| Connectivity | Active, Degraded, Disconnected |
| History coverage | Initial, Partial, Complete within known scope, Unknown |
| Enrichment | Pending, Partial, Complete, Failed |

An active connection does not imply that history or enrichment is complete. Revoked authorization takes precedence over a late success notification.

### 1.7.2. Account management interface

Illustrative UI:

| Institution | Accounts | State | Information |
|---|---:|---|---|
| Chase | 3 | Connected | Last successful sync 24 minutes ago |
| Bank of America | 2 | Reconnect required | Last successful sync two days ago |
| Capital One | 1 | Syncing | Historical data is being imported |

Users must be able to connect institutions, see authorized accounts, edit account classifications, repair connections, request supported refreshes, disconnect applicable permissions, and manage previously collected records. Show accurate state and accessible recovery guidance rather than displaying generic integration errors.

## 1.8. Financial Synchronization Engine

| Mode | Purpose |
|---|---|
| Initial Sync | First import |
| Historical Backfill | Retrieve available history |
| Incremental Sync | Apply new or changed records |
| Balance Sync | Retrieve current balance snapshots |
| Enrichment Sync | Retrieve enrichment updates |
| Scheduled Reconciliation | Detect missed changes and inconsistencies |
| On-demand Refresh | Request provider update where supported |
| Recovery Sync | Recover interrupted or failed operations |

### 1.8.1. Initial and historical synchronization

Quiltt distinguishes initial synchronization and historical loading through events documented as `connection.synced.successful.initial` and `connection.synced.successful.historical`. Validate these against actual sandbox subscriptions and payloads.

The `SYNCED` status alone does not establish complete historical coverage. Track account discovery, current balance availability, recent transaction import, historical backfill, and enrichment independently.

Show the number of imported records and current stage. Display a percentage only when a reliable total is available. Unknown progress should use an indeterminate indicator.

Aim for 12–24 months of history where available, necessary, permitted, and commercially justified. A shorter history must not prevent basic use of the product. Track actual coverage rather than assuming an empty historical period means zero spending.

### 1.8.2. Quiltt synchronization strategy

Quiltt uses GraphQL cursor-based pagination. The design assumes a page size of up to 100 records; confirm limits in the selected schema.

**A GraphQL pagination cursor is not an incremental change-feed cursor.** Do not treat a list page cursor as proof of all subsequent changes.

Proposed workflow:

1. Receive a verified synchronization notification or schedule a reconciliation run.
2. Resolve the affected authorized connection and accounts.
3. Determine the changed time range if reliably provided; otherwise choose a suitable overlapping retrieval range.
4. Retrieve all pages for the scope, retaining run and completeness information.
5. Normalize and resolve records, including known external references.
6. Detect revisions and verify removal evidence independently.
7. Persist validated changes and domain events atomically.
8. Advance the applicable checkpoint only after successful persistence and update coverage/freshness status.

If a reliable incremental range is unavailable, use overlapping snapshots and periodic wider reconciliation within API budgets. Do not infer removals merely from a partial or unstable list response.

Illustrative GraphQL query (not a guaranteed executable provider contract):

```graphql
query GetTransactions($after: String) {
  transactions(first: 100, after: $after, sort: DATE_DESC) {
    count
    edges {
      node {
        id
        date
        description
        amount
        entryType
        status
        account {
          id
          name
          kind
        }
      }
    }
    pageInfo {
      hasNextPage
      endCursor
    }
  }
}
```

The implementation must use the actual schema, verified filters, server-resolved account scope, and documented pagination behavior. Treat the query above only as a starting point. Handle GraphQL partial errors even when HTTP status is successful.

### 1.8.3. Plaid synchronization strategy

If the direct Plaid adapter is implemented, use `/transactions/sync` where supported. The response contains additions, modifications, removals, and cursor state.

```json
{
  "added": [],
  "modified": [],
  "removed": [],
  "next_cursor": "example_cursor",
  "has_more": false
}
```

Process all change types, follow pagination until completion, and handle mutation-during-pagination errors according to Plaid documentation. Restart from the appropriate original cursor if required. Do not commit an unrecoverable checkpoint before all associated changes are durably stored.

Proposed shared internal contract:

```python
from dataclasses import dataclass
from datetime import date

@dataclass(frozen=True)
class TransactionSyncResult:
    added: list[NormalizedTransaction]
    modified: list[NormalizedTransaction]
    removed: list[ExternalTransactionRef]
    next_checkpoint: str | None
    coverage_start: date | None
    coverage_end: date | None
    is_complete: bool
    reconciliation_required: bool
```

`NormalizedTransaction` and `ExternalTransactionRef` refer to existing or extended domain types. The adapter may provide a change feed or compute verified changes from a snapshot. Keep completeness evidence and retrieval scope alongside each result. Only confirmed removal evidence enters `removed`.

## 1.9. Webhook Processing Architecture

Webhook handlers register verified events and trigger background work; they do not execute entire financial imports synchronously.

```mermaid
flowchart TD
    A[External provider webhook] --> B[Signature and timestamp verification]
    B --> C[(Durable event inbox)]
    C --> D[Inbox dispatcher]
    D --> E[Task queue]
    E --> F[Connection sync worker]
    F --> G[(Financial changes and event outbox)]
    F --> H[Retry or dead letter queue]
    H --> F
    G --> I[Internal event dispatcher]
```

### 1.9.1. Quiltt webhook subscriptions

Candidate event subscriptions and corresponding application behavior are listed below. Confirm exact event names and payload contracts before implementation.

| Event | Internal response |
|---|---|
| `connection.created` | Verify and register the connection |
| `connection.synced.successful.initial` | Import initial data |
| `connection.synced.successful.historical` | Import history |
| `connection.synced.successful` | Synchronize relevant changes |
| `connection.synced.errored.repairable` | Mark connection for repair |
| `connection.synced.errored.institution` | Record institutional degradation |
| `connection.synced.errored.provider` | Record provider error |
| `connection.synced.errored.service` | Schedule investigation or retry |
| `connection.disconnected` | Stop synchronization |
| `account.created` | Update account inventory |
| `account.reconnected` | Reconcile account identity |
| `balance.created` | Retrieve balance updates |
| `profile.ready` | Check applicable profile enrichment |
| `profile.deleted` | Process deletion confirmation |

A generic connection update can trigger a sync when specialized events are unavailable. An event is not itself authorization to import data.

### 1.9.2. Webhook security

Quiltt documents HMAC-SHA256 verification involving the raw request body and `Quiltt-Timestamp` and `Quiltt-Signature` headers, including a five-minute timestamp window in its verification guidance. Implement the exact documented signed-message construction and encoding, not an approximation.

Required controls:

- Verify raw request bytes before parsing JSON.
- Use constant-time comparison and secure secret storage.
- Validate timestamp tolerance, including unreasonable future timestamps, according to the provider contract.
- Reject invalid signatures and oversized requests.
- Enforce replay protection and idempotent event processing.
- Verify that profile and connection references belong to the configured environment and authorized scope.
- Support key rotation and separate environment secrets.
- Never log raw financial payloads or secret values.

For direct Plaid integration, implement its documented webhook verification protocol separately; do not reuse the Quiltt HMAC mechanism. Add provider-supplied or independently constructed valid and invalid signature test vectors.

### 1.9.3. Reliable event delivery

Assume at-least-once delivery and possible loss, delay, and reordering. Exactly-once effects are achieved through application idempotency, not assumed from the message broker.

| Mechanism | Purpose |
|---|---|
| Idempotency | Repeated events do not repeat financial effects |
| Durable Inbox | Persist verified event metadata before acknowledging receipt |
| Inbox Dispatcher | Recover events not yet published to the queue |
| Transactional Outbox | Commit financial changes and internal events together |
| Connection Lock | Prevent conflicting concurrent imports |
| Retry Policy | Recover transient failures |
| Dead Letter Queue | Isolate persistent failures |
| Scheduled Reconciliation | Recover missed notifications |
| Event Coalescing | Combine overlapping refresh operations without dropping scope |

Use a provider event ID where available; otherwise use a documented scoped deduplication key. Retain only the minimum metadata needed for processing and recovery. If a raw payload is required temporarily, store it encrypted with strict access and retention, never in standard logs.

Use database uniqueness constraints and revision checks as final safeguards. A distributed lock alone is insufficient when a lease expires mid-operation. The queue dispatcher must recover crashes between database commit and task publication.

## 1.10. Transaction Normalization Engine

### 1.10.1. Canonical transaction model

Extend the Phase 0 financial model instead of introducing another incompatible representation.

```json
{
  "id": "txn_internal_001",
  "account_id": "acc_internal_001",
  "source_workspace_id": "ws_personal_001",
  "source": {
    "provider": "quiltt",
    "upstream_provider": "plaid",
    "external_transaction_id": "txn_external_001",
    "external_account_id": "acct_external_001"
  },
  "amount_minor": -14999,
  "currency": "USD",
  "currency_exponent": 2,
  "transaction_date": "2026-11-28",
  "authorized_date": null,
  "posted_date": null,
  "status": "posted",
  "entry_type": "debit",
  "economic_type": "unknown",
  "description": "AMZN MKTP US",
  "merchant_name": "Amazon",
  "provider_category": null,
  "normalized_category": null,
  "purpose": "unknown",
  "review_status": "not_reviewed",
  "tax_review_status": "not_reviewed",
  "enrichment_status": "pending",
  "source_revision": 1,
  "ingested_at": "2026-12-01T15:00:00Z"
}
```

This is an illustrative internal projection, not an external API response or a requirement to place every field in one database table. Bank facts and derived classifications must remain logically separate. A source workspace is not a substitute for account authorization.

### 1.10.2. Monetary sign convention

Use negative values for outflow or charges and positive values for inflow or credits in the canonical transaction convention. This is a transaction-direction convention, not a universal accounting debit/credit convention. Validate source semantics for each supported account type.

| Operation | Quiltt example | Direct Plaid example | Internal |
|---|---:|---:|---:|
| Grocery purchase | -$85 | +$85 | -$85 |
| Salary deposit | +$2,500 | -$2,500 | +$2,500 |
| Purchase refund | +$40 | -$40 | +$40 |
| Credit card purchase | -$120 | +$120 | -$120 |
| Card payment, credit account side | +$500 | -$500 | +$500 |

Verify the documented sign conventions for all selected products, including credit and loan accounts. A credit card repayment is not income. Never infer economic type from sign alone.

Parse monetary values using Decimal or exact integer representations without intermediate binary floating-point conversions. Store amounts in minor units with currency and exponent. Validate rounding and overflow. Unsupported or unknown currency information must be flagged rather than silently assumed to be USD.

### 1.10.3. Transaction dates

| Field | Meaning |
|---|---|
| `transaction_date` | Provider-reported transaction date |
| `authorized_at` / `authorized_date` | Authorization timestamp or date, if available |
| `posted_at` / `posted_date` | Posting timestamp or date, if available |
| `provider_updated_at` | Provider revision time, if available |
| `ingested_at` | Internal retrieval/persistence time |
| `enriched_at` | Enrichment retrieval time |

Never fabricate a time of day for date-only records. Store UTC timestamps where actual timestamps exist and retain date-only semantics when appropriate. Ingestion time is not purchase time. Use explicit reporting time zones in later analytics.

## 1.11. Transaction Lifecycle and Reconciliation

### 1.11.1. Pending to posted

Example: a restaurant authorization of $75 is replaced by a posted purchase of $90 including the tip. The current posted expenditure is $90, not $165.

```mermaid
flowchart LR
    P[Pending charge 75 USD] -->|Verified replacement| S[Superseded authorization]
    P --> T[Posted charge 90 USD]
    S -. Excluded from active totals .-> H[Revision history]
    T --> A[Current financial view]
```

Direct Plaid may represent posting as removal of a pending transaction and creation of a posted transaction. Use explicit provider linkage when available. Maintain source history, exclude superseded entries from current totals, preserve confirmed user classifications when identity is reliably established, and revalidate allocations if the amount changes.

Never automatically merge ambiguous records. Handle abandoned authorizations, partial captures, multiple captures, refunds, and genuine repeated purchases without assuming that all similar charges are duplicates.

### 1.11.2. Duplicate detection

| Type | Evidence | Action |
|---|---|---|
| Exact duplicate | Same external ID within verified uniqueness scope | Idempotent upsert |
| Repeated event | Same webhook or processing operation | No repeated effect |
| Revised transaction | Changed bank facts for same identity | New revision |
| Pending replacement | Verified pending/posted link | Supersede authorization |
| Reconnected account | Changed provider account references | Verify identity |
| Cross-provider duplicate | Confirmed same account and transaction | Reconcile without double-counting |
| Potential duplicate | Similar amount, date, and merchant | Review candidate |

A merchant, date, and amount combination is not a unique transaction key. Two identical coffee purchases on the same day may both be legitimate.

### 1.11.3. Deleted transaction reconciliation

Apply explicit provider removals when available. If a provider exposes snapshots rather than a change feed, use a bounded reconciliation process.

```text
1. Create a reconciliation run.
2. Define the authorized, potentially authoritative account/date scope.
3. Retrieve every page in scope.
4. Record observed external identifiers.
5. Verify completeness and consistency.
6. Identify previously observed but currently missing records.
7. Confirm missing records using documented provider semantics.
8. Mark only verified removals.
9. Commit changes and publish events.
```

Do not infer removal when the response is incomplete, pagination failed, history coverage changed, authorization was restricted, or the bank is unavailable. Where snapshots cannot establish authoritative absence, preserve records with a data quality warning and retry or require confirmation.

History retention must remain compatible with user deletion and provider contractual requirements.

### 1.11.4. Reconnection and account identity

Maintain external identifier mappings for connections, accounts, and transactions. Preserve stable internal IDs when identity is verified. Consider provider references, institution, type, and authorized masked identifiers. Last four digits are never a sufficient identity key.

External references must include provider, environment, relevant authorization/connection scope, and external ID. Ambiguous identity matches require review; do not merge unrelated users' data. Support loss or restoration of access to an account without implying deletion of all its historical facts.

## 1.12. Financial Transaction Classification

### 1.12.1. Multidimensional classification

A transaction cannot be adequately represented by a single category. The financial domain must distinguish independent classification dimensions.

| Dimension | Illustrative value |
|---|---|
| Merchant | Best Buy |
| Spending category | Electronics / Computer equipment |
| Economic type | Expense |
| Account ownership | Individual |
| Account usage | Personal |
| Suggested transaction purpose | Business |
| Business attribution | IT Consulting LLC |
| Tax review status | Not evaluated |
| Review status | Needs confirmation |

In this example, a $1,200 computer equipment purchase on a personal credit card may relate to a business. Merchant and category alone cannot establish business purpose or tax eligibility.

### 1.12.2. Internal category taxonomy

Create a provider-independent hierarchical taxonomy. The following is the initial conceptual structure; refine it with the Phase 0 domain model and version its stable identifiers.

```text
FINANCIAL ACTIVITY
├── Income
│   ├── Salary
│   ├── Contractor Income
│   ├── Business Revenue
│   ├── Interest
│   └── Other Income
├── Expenses
│   ├── Housing
│   ├── Food
│   ├── Transportation
│   ├── Utilities
│   ├── Healthcare
│   ├── Shopping
│   ├── Entertainment
│   ├── Insurance
│   ├── Professional Services
│   ├── Software & Technology
│   ├── Equipment
│   ├── Marketing
│   ├── Office Expenses
│   └── Other Expenses
├── Transfers
│   ├── Internal Account Transfer
│   ├── Credit Card Payment
│   ├── Owner Contribution
│   ├── Owner Distribution
│   └── Other Transfers
├── Financing
│   ├── Loan Proceeds
│   ├── Principal Repayment
│   └── Financing Fees
├── Adjustments
│   ├── Refunds
│   ├── Reversals
│   └── Corrections
└── Uncategorized
```

This is an analytical taxonomy, not a complete accounting chart of accounts or a tax form mapping. Transaction economic type and spending category remain independent even where their labels overlap.

### 1.12.3. Classification mapping

Maintain explicit, versioned mappings for the category schemas of each external provider.

| Example external category | Internal mapping | Purpose interpretation |
|---|---|---|
| Groceries | Food / Groceries | Unknown unless confirmed |
| Restaurants | Food / Dining | Unknown unless confirmed |
| Computer Equipment | Equipment / IT | Unknown unless confirmed |
| Software Subscription | Software / Subscriptions | Unknown unless confirmed |
| Payroll Deposit | Income / Payroll | Depends on context |
| Credit Card Payment | Transfers / Card Payment | Not a new purchase expense when confirmed |
| Unknown | Uncategorized | Unknown |

These external labels are illustrative rather than literal enum values. Unknown categories must not cause transaction loss or synchronization failure. Preserve allowed source labels and record the mapping version and source for every derived category.

### 1.12.4. Classification priority

Accepted category amendment,2026-12-07: [ADR-020](../decisions/ADR-020-category-confirmation-precedence.md)
protects existing confirmations and requires explicit Owner correction for manual
conflicts. The accountant-first proposal below is not adopted for P1-16. No
accountant writer/role is introduced; other dimensions keep their own contracts.

Proposed default precedence within a single classification dimension:

1. Authorized accountant-reviewed classification.
2. User-confirmed classification.
3. User-defined categorization rule.
4. Internal deterministic financial rules.
5. FinGoal enrichment.
6. Bank provider categorization.
7. Unknown.

The precedence does not override legal access boundaries or the user's authority to correct a record. Conflicting manual reviews must be surfaced through a documented review workflow, not silently overwritten. An accountant's opinion on business purpose cannot change the bank-reported amount. New automated suggestions must preserve existing confirmed classifications, or explicitly flag them for re-review when source facts materially change.

Track classification source, target dimension, applicable source revision, timestamp, confidence if supplied, and reviewer identity where appropriate. The effective classification is a derived projection of the stored decisions.

## 1.13. FinGoal Enrichment Engine

Implement retrieval, persistence, mapping, and lifecycle management for permitted FinGoal enrichment results through Quiltt.

### 1.13.1. Transaction-level enrichment

| Potential attribute | Intended application |
|---|---|
| Transaction category | Spending analysis |
| Subcategory | Detailed reporting |
| Merchant identification | Merchant-level insights |
| Merchant metadata | Transaction interface |
| Transaction tags | Behavioral patterns where permitted |
| Transaction type | Additional classification evidence |
| Recurring indicators | Recurring expense candidates, if provided |
| Business-related indicators | Potential business expense candidates |

Actual field availability depends on the selected products, contracts, and schema. Retrieve only necessary, permitted attributes. Do not manufacture missing provider fields or treat provider tags as verified business purpose.

### 1.13.2. Profile-level insights

A provider profile may contain family accounts, personal accounts, and multiple business accounts. Profile-wide attributes therefore may describe a combined population of transactions rather than one workspace.

For example, high transportation spending may reflect a transportation business rather than the owner's household consumption.

Requirements:

- Preserve the actual scope and provenance of external profile-level attributes.
- Do not copy profile attributes to each workspace automatically.
- Analyze personal and business contexts independently.
- Compute future workspace-specific insights from the authorized internal transaction model.
- Avoid collecting unnecessary sensitive behavioral attributes and prohibit advertising profiles based on financial hardship or private transactions.
- Do not expose profile-wide enrichment to a member with access only to a subset of the profile's accounts.

### 1.13.3. Enrichment data model

```json
{
  "transaction_id": "txn_internal_001",
  "provider": "fingoal",
  "source_schema_version": "configured_version",
  "source_transaction_revision": 1,
  "category_path": ["Shopping", "Electronics"],
  "merchant_name": "Best Buy",
  "tags": [],
  "provider_confidence": null,
  "status": "complete",
  "enriched_at": "2026-12-01T15:05:00Z"
}
```

This is an internal example. When confidence is not provided, store `null`; do not invent a numerical certainty score. Distinguish complete enrichment, partial enrichment, not applicable, pending, and failed.

### 1.13.4. Enrichment lifecycle

```mermaid
flowchart TD
    A[Imported transaction] --> B[Persist validated bank facts]
    B --> C{Enrichment available?}
    C -->|No| E[Mark enrichment pending]
    E --> F[Future permitted sync]
    F --> C
    C -->|Yes| D[Validate and store enrichment]
    D --> G[Map internal categories]
    G --> H[Preserve confirmed manual decisions]
    H --> I[Publish enrichment update]
```

Associate enrichment with the relevant bank-fact revision and source schema. Apply later results idempotently and reject stale results that conflict with a newer revision. Enrichment updates should be available to downstream modules without reimporting the entire history.

## 1.14. Personal and Business Financial Separation

Full Business Expense Intelligence is scheduled for Phase 3. Phase 1 must nevertheless establish the financial attribution mechanisms and source data required for this functionality.

### 1.14.1. Economic transaction types

| Transaction | Potential economic classification |
|---|---|
| Salary deposit | Personal income |
| Client payment for services | Business revenue |
| Grocery purchase | Expense; purpose depends on context |
| Business software purchase | Expense |
| Transfer between owned accounts | Internal transfer |
| Credit card repayment | Liability payment / transfer |
| Loan disbursement | Financing inflow, not automatically income |
| Purchase refund | Refund or expense adjustment |
| Personal funds transferred to an LLC | Potential owner contribution or other funding |
| LLC funds transferred to the owner | Potential distribution, compensation, reimbursement, repayment, or other type |

Owner-related transactions require confirmation and may have different accounting treatment based on the business structure and actual facts. Transfers must be interpreted in the reporting scope: an inter-entity transfer can be an internal movement in the consolidated view while remaining a meaningful cash inflow or outflow for each separate business.

### 1.14.2. Mixed-finance example

| Transaction | Source account | Amount |
|---|---|---:|
| Salary | Personal Checking | +$4,800 |
| Client payment | Business Checking | +$7,000 |
| Transfer to business | Personal Checking | -$1,000 |
| Receipt of transfer | Business Checking | +$1,000 |
| Laptop purchased for business | Personal Card | -$1,200 |
| Family groceries | Business Card | -$150 |
| Payment of business card | Business Checking | -$500 |
| Card repayment received | Business Card | +$500 |

All positive entries total $13,300. Confirmed salary and business revenue total $11,800. The $1,500 difference is attributable to funding transfers and card repayments, not additional earned income in this example.

The laptop is a potential business-purpose purchase despite its personal payment source. The groceries may represent a personal-purpose expense despite their business payment source. Neither attribution changes the account balance or legal owner. Neither determines the final accounting or tax treatment automatically.

Maintain separate reporting of cash movements, economic expenses, and cross-entity funding. Future analytics must never simply combine all positive or negative entries and label them income or expenses.

### 1.14.3. Transfer candidate detection

Implement basic candidate generation now and defer full Transfer Matching Engine functionality to Phase 2.

Potential matching features:

- Equal amounts in opposite directions, subject to fees and settlement differences.
- Matching currency and reasonably close dates.
- Compatible account types and known relationships.
- Transaction descriptions and provider classification.
- Explicit provider references or known transfer identifiers, where available.

Candidate states: `candidate`, `confirmed`, `rejected`, `needs_review`.

Do not silently exclude an unconfirmed candidate from final economic reporting. Surface uncertainty when unresolved candidates affect analytics. Support one-sided transfers when the counterparty account is not connected; do not invent a corresponding transaction.

### 1.14.4. Preparing business expense review

Provide a basic review flag and queue for potential business-related discrepancies.

| Merchant | Amount | Account | Example review reason |
|---|---:|---|---|
| Amazon | $249.99 | Personal Checking | Possible business purchase |
| Adobe | $59.99 | Personal Credit Card | Possible work-related subscription |
| Publix | $185.00 | Business Checking | Possible personal purchase |

The user can confirm or reject the suggested purpose and select an authorized business context. Mixed-use transactions can be split into allocations. These records can later feed Business Expense Intelligence and Tax Readiness.

Phase 1 does not automatically declare deductible expenses, compute final tax liabilities, or provide filing recommendations. The eventual tax feature must account for business purpose, documentation, allocation method, tax year, entity type, applicable law, and specialist review when appropriate.

## 1.15. Balance Synchronization and Financial Position

A bank-reported balance is a distinct financial fact. A limited transaction history cannot reliably reconstruct an account's current balance.

### 1.15.1. Balance snapshot model

```json
{
  "account_id": "acc_internal_001",
  "provider_balance_id": "bal_external_001",
  "current_minor": 285000,
  "available_minor": 271500,
  "credit_limit_minor": null,
  "currency": "USD",
  "currency_exponent": 2,
  "source": "provider_sync",
  "as_of": "2026-12-01T14:20:00Z",
  "ingested_at": "2026-12-01T14:25:00Z"
}
```

Quiltt's documented balance model includes current, available, limit, and timestamp information where available. Verify exact field names and semantics against the selected schema. Missing values remain unknown, never zero. Do not substitute ingestion time for an unavailable provider balance timestamp without an explicit source/precision indicator.

### 1.15.2. Account balance semantics

| Account type | Current balance meaning | Available balance meaning |
|---|---|---|
| Checking | Booked funds | Available funds where reported |
| Savings | Savings balance | Accessible funds where reported |
| Credit Card | Outstanding liability, normalized according to provider semantics | May represent available credit, not cash |
| Loan | Outstanding liability | Usually not applicable |
| Investment | Asset value where supported | Depends on product and account type |

Normalize balances by account type, independently of transaction sign conventions. Do not treat available credit as available cash or an emergency reserve. Do not count pending transactions twice when they are reflected in available balances.

Illustrative unified financial position:

| Position | Amount |
|---|---:|
| Personal cash | $5,850 |
| Business cash | $12,400 |
| Personal liabilities | $2,600 |
| Business liabilities | $3,200 |
| Combined observed cash | $18,250 |

Only $5,850 of the observed cash is held in personal accounts. Even this amount is not necessarily discretionary spending capacity. Business cash does not automatically become personally spendable merely because the same user owns a business.

The combined position is not a complete net worth calculation. It covers only known, authorized accounts, with missing information and freshness clearly identified.

Balance snapshots will support historical cash position and the future Financial Digital Twin. Deduplicate repeated provider snapshots without erasing meaningful changes or source timestamps.

## 1.16. Data Freshness and Real-Time Capabilities

Bank data publication latency and internal processing latency are separate concerns.

```mermaid
sequenceDiagram
    participant Bank as Bank
    participant A as Financial aggregator
    participant Q as Quiltt
    participant I as Our ingestion pipeline
    participant U as Financial Copilot
    Note over Bank: T0 - Purchase occurs
    Bank->>A: T1/T2 - Bank data becomes available and is retrieved
    A->>Q: T3 - Provider data synchronization
    Q->>I: Verified update event
    I->>I: T4 - Normalize, reconcile, persist
    I->>U: T5 - Publish readiness or change event
```

The platform can optimize the processing interval after data becomes accessible, but cannot guarantee that a purchase will immediately appear in the bank data feed. Provider synchronization may occur one or more times daily depending on institution and entitlement. On-demand refresh does not guarantee a new transaction.

The original design research identified a Quiltt transaction refresh limit of once per four hours per connection in the documented configuration. Treat this as a verification item, not a hardcoded universal rule. Read current entitlement, cooldown, response headers, and pricing before implementing refresh behavior.

### 1.16.1. Freshness indicators

```text
provider_last_successful_sync_at
balance_as_of
last_transaction_observed_at
last_transaction_date
last_local_ingestion_at
last_enrichment_at
history_coverage_status
```

Keep these values independent. A user may have made no purchases recently even though the bank synchronization is healthy. Conversely, a successful API request may return stale underlying bank data.

### 1.16.2. Proposed initial thresholds

| Time since last successful sync | Suggested internal state |
|---|---|
| Less than 24 hours | Recent |
| 24 to less than 48 hours | Delayed |
| 48 to 72 hours | Stale |
| More than 72 hours | Attention required |
| No reliable timestamp | Unknown |

These are configurable product defaults, not provider service guarantees. Adapt them to account type, banking institution, product, and downstream capability. Balance freshness may have a different threshold from transaction freshness.

The UI should show a clear last successful update time, connection status, and a reminder that very recent purchases may not be present. Downstream financial recommendations must propagate stale or missing information instead of presenting unsupported confidence.

## 1.17. Financial Data Storage Architecture

Separate financial information into four logical layers within the existing PostgreSQL architecture.

```mermaid
flowchart TD
    L1[Layer 1 - Ingestion metadata and checkpoints] --> L2[Layer 2 - Canonical bank facts]
    L2 --> L3[Layer 3 - Enrichment and interpretation]
    L2 --> L4[Layer 4 - Derived analytics]
    L3 --> L4
```

| Layer | Contents |
|---|---|
| Ingestion | Verified event metadata, synchronization runs, external references, checkpoints |
| Canonical Financial Data | Accounts, transactions, balance snapshots |
| Financial Intelligence | Categories, merchant enrichment, classifications, allocations |
| Derived Analytics | Aggregates, forecasts, insights, and models; full implementation begins in Phase 2 |

These layers do not require four independent databases. Apply clear schema and module boundaries, access control, and data retention rules. Original financial facts must not be modified by a change in enrichment or user interpretation.

### 1.17.1. Database extensions

| Table or logical entity | Responsibility |
|---|---|
| `provider_profiles` | External authorization contexts |
| `provider_connections` | Financial institution connections |
| `connection_external_refs` | External connection identities |
| `accounts` | Canonical financial accounts |
| `account_external_refs` | External account identities |
| `account_access_grants` | Explicit permissions to access accounts |
| `transactions` | Current bank-fact representation |
| `transaction_versions` | Source fact revision history |
| `transaction_external_refs` | External transaction identities |
| `transaction_enrichments` | External enrichment results |
| `transaction_classifications` | Classification decisions |
| `transaction_allocations` | Financial purpose and workspace attribution |
| `balance_snapshots` | Historical balance observations |
| `merchants` | Normalized merchant information |
| `category_taxonomy` | Internal category hierarchy |
| `category_mappings` | Versioned category mapping |
| `profile_insights` | Permitted profile-level attributes |
| `sync_runs` | Synchronization execution history |
| `sync_checkpoints` | Incremental retrieval state |
| `webhook_events` | Durable verified event inbox |
| `event_outbox` | Durable internal events |
| `data_quality_issues` | Data quality problems |
| `transfer_candidates` | Potential transfer matches |
| `deletion_jobs` | Controlled deletion operations |
| `provider_usage_events` | API usage accounting |

Names must be reconciled with the actual Phase 0 implementation. Reuse existing entities and migrations; do not create duplicate tables such as both `connections` and `provider_connections` without a documented distinction.

### 1.17.2. Conceptual entity relationship model

```mermaid
erDiagram
    USERS ||--o{ PROVIDER_PROFILES : authorizes
    PROVIDER_PROFILES ||--o{ PROVIDER_CONNECTIONS : contains
    PROVIDER_CONNECTIONS ||--o{ ACCOUNT_EXTERNAL_REFS : exposes
    ACCOUNTS ||--o{ ACCOUNT_EXTERNAL_REFS : identified_by
    ACCOUNTS ||--o{ ACCOUNT_ACCESS_GRANTS : accessible_via
    WORKSPACES ||--o{ ACCOUNT_ACCESS_GRANTS : receives
    ACCOUNTS ||--o{ TRANSACTIONS : contains
    ACCOUNTS ||--o{ BALANCE_SNAPSHOTS : reports
    TRANSACTIONS ||--o{ TRANSACTION_VERSIONS : history
    TRANSACTIONS ||--o{ TRANSACTION_EXTERNAL_REFS : identified_by
    TRANSACTIONS ||--o{ TRANSACTION_ENRICHMENTS : enriched_by
    TRANSACTIONS ||--o{ TRANSACTION_CLASSIFICATIONS : classified_by
    TRANSACTIONS ||--o{ TRANSACTION_ALLOCATIONS : allocated_to
    WORKSPACES ||--o{ TRANSACTION_ALLOCATIONS : attribution
    PROVIDER_CONNECTIONS ||--o{ SYNC_RUNS : synchronized_by
    SYNC_RUNS ||--o{ DATA_QUALITY_ISSUES : detects
```

Account access grants and allocations serve different purposes. A separate explicit grant or authorized limited projection is required to disclose a business allocation originating from a private personal account. That grant must not reveal unrelated transactions or the source account balance.

Implementation constraints:

- Internal UUIDs and scoped unique external references.
- Foreign keys and explicit tenant/authorization boundaries.
- Exact monetary amounts and atomic allocation validation across rows.
- Transactional checkpoint advancement and event publication.
- Indexes for account/date pagination, scope-filtered reads, external reference lookup, and scheduled operations.
- RLS as defense in depth with non-bypass runtime roles, plus service-layer authorization.
- Migrations tested on clean databases and existing Phase 0 datasets. Document recovery strategy and verify destructive migration safeguards.

### 1.17.3. Data versioning

Version bank facts, provider schemas, normalization rules, category mappings, enrichment results, manual classification decisions, account assignments, and consents. Preserve provenance and effective dates so future analytics can explain why a previous total changed and reproduce results when permitted.

Versioning is not a permanent archive. Historical versions, audit metadata, and derived records remain subject to retention, deletion, and contractual rules.

## 1.18. Consent, Privacy and Financial Data Lifecycle

### 1.18.1. Separate disconnect, deletion, and account closure

| Operation | Meaning |
|---|---|
| Disconnect Bank | Stop acquisition of new data through the selected connection |
| Delete Financial Data | Remove selected existing financial records and applicable derivatives |
| Delete User Account | Remove the user identity and associated information within applicable obligations |

Disconnecting a provider connection does not necessarily delete historical data. Quiltt documents separate profile deletion behavior, and disconnecting an externally managed connection may not revoke upstream authorization. Verify the complete upstream and downstream lifecycle rather than treating a local state change as proof of provider deletion.

### 1.18.2. Consent model

```json
{
  "consent_id": "consent_001",
  "user_id": "user_001",
  "provider_profile_id": "profile_001",
  "connection_id": "connection_001",
  "scopes": ["accounts.read", "balances.read", "transactions.read", "transactions.enrich"],
  "purposes": ["financial_analytics", "expense_classification"],
  "privacy_policy_version": "1.0",
  "status": "active",
  "granted_at": "2026-12-01T15:00:00Z",
  "expires_at": null,
  "revoked_at": null
}
```

These are proposed internal scopes, not external bank OAuth scope names. Extend the Phase 0 model to represent grantor, permitted accounts, authorized purpose, policy version, scope, timestamps, revocation state, and provider references. Separate bank access consent, workspace sharing, and downstream processing permission. External AI processing remains disabled and requires a separate future policy decision.

### 1.18.3. Privacy Center

The privacy interface must provide:

| Feature | Required behavior |
|---|---|
| Connected institutions | View and manage existing connections |
| Workspace permissions | Review and control account and limited disclosure grants |
| Data processing permissions | View consent scope and enrichment purposes |
| External AI processing | Display disabled status in Phase 1 |
| Data summary | Explain what information is stored and its purpose |
| Export data | Request authorized financial records and classifications |
| Delete financial data | Select scope and initiate deletion |

For sensitive operations, reauthenticate where appropriate. Explain the distinction between disconnection, deletion, and revoking a sharing permission. Avoid ambiguous wording such as "removed" when only local access has been disabled.

### 1.18.4. Consent revocation workflow

1. Immediately prevent new processing under the revoked permission.
2. Invalidate applicable cached authorizations and sessions.
3. Cancel or disable scheduled synchronization tasks in scope.
4. Initiate applicable external revocation and confirm outcome.
5. Apply the retention or deletion policy to existing records.
6. Record a minimal audit result and expose pending or failed external actions honestly.

A user may revoke consent during an active import. Check authorization when scheduling, executing, and committing work. Protect the commit with a consistent authorization version or equivalent transaction-level mechanism so that a late worker cannot persist prohibited data after revocation. Apply the same mechanism to stale queued events and enrichment results.

### 1.18.5. Deletion pipeline and retention policy

```mermaid
flowchart TD
    A[Deletion request] --> B[Verify identity and scope]
    B --> C[Block applicable processing]
    C --> D[Revoke relevant provider access]
    D --> E[Delete authorized canonical and historical records]
    E --> F[Delete enrichment and derived data]
    F --> G[Invalidate caches and pending jobs]
    G --> H[Apply backup retention and restore safeguards]
    H --> I[Verify local and external results]
    I --> J[Report confirmed status to user]
```

Quiltt provides profile deletion and a `profile.deleted` event in its documented lifecycle. Direct Plaid integration must handle `/item/remove` when applicable, including subscription billing effects. Confirm exact behavior and responsibility for deletion at every processor and upstream provider.

Never delete an entire external profile if the request covers only a subset of its still-authorized connections. If shared account data has independent lawful authorization, respect that boundary; revoke the requesting user's access and delete information attributable to the revoked scope as required. Document these edge cases in the consent and retention ADRs.

Proposed initial engineering retention settings:

| Data | Proposed policy |
|---|---|
| Normalized transactions | Only as necessary for authorized functionality |
| Balance snapshots | According to justified analytical needs |
| FinGoal enrichment | Within permitted use and contractual retention |
| Raw provider payloads | No default retention |
| Webhook metadata | 30 days |
| Sync diagnostics | 90 days |
| Application logs | 30 days |
| Security audit metadata | 12 months, minimized |
| Database backups | 30 days |
| Temporary export files | Up to 24 hours |

These are proposals, not statutory requirements. Validate applicable law, provider agreements, data deletion commitments, and security requirements before production. Implement a restore procedure that reapplies deletion and revocation state before restored records can become accessible. Retain only the minimum lawful metadata necessary to prevent prohibited resurrection or demonstrate compliance.

A deletion job must distinguish local completion, provider confirmation, external failure, and backup expiry. Never claim complete deletion before the applicable stages are verified.

## 1.19. Data Quality Engine

Financial data quality is a first-class product requirement. Downstream services must know whether their inputs are sufficient before presenting conclusions.

### 1.19.1. Quality dimensions

| Dimension | Meaning |
|---|---|
| Freshness | Age and provenance of data |
| Completeness | Known coverage and completed retrieval scope |
| Consistency | Valid and coherent financial records |
| Uniqueness | Absence of confirmed duplicate active records |
| Categorization Coverage | Share of eligible imported records categorized |
| Enrichment Coverage | Share of eligible imported records enriched |
| Account Coverage | Availability across authorized accounts |
| Attribution Coverage | Share of transactions with known purpose |
| Reconciliation Status | Outcome of the latest reconciliation |
| Authorization Status | Validity and permitted use of access |

### 1.19.2. Quality dashboard example

| Metric | Synthetic value |
|---|---:|
| Imported records successfully processed | 100% |
| Transaction categorization | 96% |
| FinGoal enrichment | 92% |
| Accounts with recent data | 83% |
| Personal/business attribution | 76% |
| Imported transactions | 4,827 |
| Confirmed duplicates | 0 |
| Potential duplicate candidates | 7 |
| Connections requiring repair | 1 |

Example warning: Business Checking was last successfully synchronized 52 hours ago. Recent transactions may be missing.

Define denominators explicitly. A 100% processing rate does not establish that all existing bank transactions were delivered. Unknown coverage must be shown as unknown, not as complete.

### 1.19.3. Data quality issue model

```json
{
  "issue_id": "dq_001",
  "account_id": "acc_001",
  "connection_id": "conn_001",
  "issue_type": "stale_balance",
  "severity": "warning",
  "status": "open",
  "detected_at": "2026-12-01T15:00:00Z",
  "resolved_at": null,
  "affected_capabilities": ["safe_to_spend", "cashflow_forecast"]
}
```

| Severity | Example | Action |
|---|---|---|
| Info | Unknown new category | Continue processing |
| Warning | Stale balance | Surface warning |
| Error | Incomplete synchronization | Schedule recovery |
| Critical | Financial invariant violation | Block affected calculations and isolate records |
| Security | Authorization boundary violation | Isolate operation and initiate incident response |

### 1.19.4. Analytics Readiness contract

```python
from dataclasses import dataclass
from datetime import datetime

@dataclass(frozen=True)
class AnalyticsReadiness:
    capability: str
    status: str
    missing_requirements: list[str]
    warnings: list[str]
    affected_account_ids: list[str]
    evaluated_at: datetime
```

Recommended states: `ready`, `ready_with_warnings`, `not_ready`, `unknown`. Evaluate the requested scope and permitted purpose for each capability. Do not expose unauthorized account identifiers through readiness responses.

| Future capability | Required information |
|---|---|
| Spending Breakdown | Transaction coverage for selected period |
| Safe to Spend | Fresh balances and known obligations |
| Cash Flow Forecast | Adequate relevant income and expense history |
| Subscription Detection | History spanning multiple billing cycles |
| Business Expense Review | Account context and transaction purpose evidence |
| Tax Readiness | Confirmed business attribution and supporting records |
| Financial Health Score | Sufficient financial coverage and defined methodology |

Phase 1 implements the readiness contract and checks available data, not the full algorithms listed above. Unknown future obligations must not be presented as verified absence of obligations.

## 1.20. Financial Account and Transaction Management UI

Phase 1 must provide practical account connection and transaction review functionality. Full dashboards and advanced analytics remain in Phase 2.

### 1.20.1. Application routes

| Route | Purpose |
|---|---|
| `/app/accounts` | Authorized financial accounts |
| `/app/accounts/connect` | Connect a financial institution |
| `/app/accounts/{id}` | Account details |
| `/app/accounts/{id}/settings` | Account usage and authorized settings |
| `/app/transactions` | Unified transaction browser |
| `/app/transactions/{id}` | Transaction details |
| `/app/connections` | Connection management |
| `/app/review` | Basic manual review queue |
| `/app/settings/privacy` | Consent and data controls |
| `/app/settings/data-export` | Data export |

Reuse the Application Shell and workspace selector. Clearly distinguish personal, household, individual businesses, and combined views. Use responsive layouts and explicit loading, empty, error, stale-data, permission-restricted, and partially synchronized states.

### 1.20.2. Unified transaction browser

Illustrative records:

| Date | Transaction | Source account | Amount | Category / review |
|---|---|---|---:|---|
| Dec 1 | Client payment | Business Checking | +$2,400 | Business revenue |
| Dec 1 | Publix | Personal Checking | -$126.40 | Groceries |
| Nov 30 | Adobe Creative Cloud | Personal Credit Card | -$59.99 | Software / needs review |
| Nov 30 | Shell | Business Credit Card | -$64.20 | Transportation |
| Nov 29 | Best Buy | Personal Credit Card | -$1,200 | Equipment / needs review |
| Nov 28 | Payroll deposit | Personal Checking | +$2,400 | Salary |
| Nov 27 | Office Depot | Business Checking | -$87.15 | Office supplies |

Support server-side pagination, search, and filtering by permitted workspace, account, merchant, category, purpose, date range, bank status, enrichment status, and review status. Do not retrieve the complete transaction history into the frontend for filtering. Use stable sort order and a tie-breaker for pagination.

Unified views must deduplicate canonical records and distinguish the original bank account from attributed financial purpose. Confirmed business allocations may be shown through a narrowly authorized projection without exposing the entire source account.

### 1.20.3. Transaction details and user feedback

Example: a $1,200 Best Buy purchase made with a personal credit card, category Computer Equipment, bank status Posted, source Quiltt, enriched by FinGoal.

Display source facts, permitted account information, original and effective classifications, and review state. Ask the user what the purchase was for:

- Personal purchase.
- Business purchase (requires authorized business selection).
- Mixed personal and business use (requires allocation).
- Unknown or not reviewed.

For a 70% business-use split, allocate $840 to the business and $360 to personal use. Signed allocations for a negative transaction must sum exactly to -$1,200. A confirmed split is an analytical attribution, not an approved tax deduction or reimbursement.

Provide explicit save/cancel controls and conflict handling. User-confirmed classifications and allocations will serve as future classification feedback. Do not collect receipts or implement tax filing functionality unless separately approved in a later phase.

## 1.21. Backend API Specification

Extend the versioned REST API created in Phase 0. Generate OpenAPI documentation and a typed frontend API client from the actual implementation. All endpoint names are proposed internal contracts, subject to compatibility with the existing codebase.

### 1.21.1. Provider and connection management

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/providers` | Available provider capabilities |
| POST | `/api/v1/connections/session` | Create an authorized Connector session |
| GET | `/api/v1/connections` | List authorized connections |
| GET | `/api/v1/connections/{id}` | Connection details and state |
| POST | `/api/v1/connections/{id}/reconnect` | Initiate repair |
| POST | `/api/v1/connections/{id}/refresh` | Request a supported refresh |
| POST | `/api/v1/connections/{id}/disconnect` | Disconnect selected access |
| GET | `/api/v1/connections/{id}/sync-status` | Synchronization and coverage status |

### 1.21.2. Financial accounts

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/accounts` | List authorized accounts |
| GET | `/api/v1/accounts/{id}` | Account details |
| PATCH | `/api/v1/accounts/{id}` | Update permitted application settings |
| GET | `/api/v1/accounts/{id}/balances` | Authorized balance history |
| GET | `/api/v1/accounts/{id}/transactions` | Paginated account transactions |
| GET | `/api/v1/accounts/{id}/data-quality` | Data quality and readiness |

### 1.21.3. Transaction management

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/transactions` | Search, filter, and paginate transactions |
| GET | `/api/v1/transactions/{id}` | Authorized transaction details |
| GET | `/api/v1/transactions/{id}/history` | Permitted revision history |
| PUT | `/api/v1/transactions/{id}/classification` | Update user-controlled classification |
| PUT | `/api/v1/transactions/{id}/allocations` | Atomically replace an authorized allocation set |
| POST | `/api/v1/transactions/{id}/review` | Flag for review |
| GET | `/api/v1/categories` | Internal category taxonomy |
| GET | `/api/v1/merchants` | Authorized merchant directory |

The user-facing API must not modify bank-reported amount, date, or identity. Use optimistic concurrency control for classifications and allocations, with an explicit revision or ETag and documented conflict behavior. Validate source access and target attribution/disclosure independently. A finalized allocation set must reconcile to the current transaction amount and currency in a single database transaction.

### 1.21.4. Privacy and data management

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/consents` | View applicable permissions |
| POST | `/api/v1/consents/{id}/revoke` | Revoke selected permission |
| GET | `/api/v1/privacy/data-summary` | Explain stored data categories |
| POST | `/api/v1/privacy/exports` | Request data export |
| GET | `/api/v1/privacy/exports/{id}` | Export status and authorized retrieval |
| POST | `/api/v1/privacy/deletion-requests` | Request scoped deletion |
| GET | `/api/v1/privacy/deletion-requests/{id}` | Deletion status |

Export and deletion operations run asynchronously. Reauthenticate for sensitive actions when required, and verify authorization at both job creation and retrieval. Export downloads must be short-lived and protected against unauthorized forwarding or discovery as far as practicable.

### 1.21.5. Provider webhooks

```text
POST /webhooks/v1/quiltt
POST /webhooks/v1/plaid
```

Provider webhook endpoints use provider-specific verification rather than user OIDC authentication. Enable the Plaid endpoint only if direct Plaid integration is implemented.

### API-wide requirements

Use Phase 0 standards for authentication, pagination, errors, request IDs, monetary values, dates, rate limits, and versioning. Every financial operation must enforce server-side authorization, including filters, aggregate counts, history, exports, and job status endpoints. Reject client-controlled provider URLs, profile identities, and untrusted account mappings. Asynchronous operations should return an appropriate accepted status and a scoped job or connection identifier. Document safe retries and idempotency keys for state-changing requests.

## 1.22. Internal Domain Events

Create a durable internal event system that allows future modules to react to changes without polling the database or calling financial providers independently.

```mermaid
flowchart TD
    A[Financial Data Pipeline] --> B[(Transactional Outbox)]
    B --> C[Internal Event Dispatcher]
    C --> D[Analytics Engine - Phase 2]
    C --> E[Expense Intelligence - Phase 3]
    C --> F[Financial Digital Twin - Phase 4]
    C --> G[AI Copilot - Phase 5]
    C --> H[Notifications - Future phases]
    C --> I[Gamification - Phase 6]
```

Only the event foundation and Phase 1 consumers are required now. The future subscribers shown above are architectural targets, not implemented functionality.

### 1.22.1. Event catalog

| Event | Trigger |
|---|---|
| `connection.created` | Connection registered |
| `connection.status_changed` | Connection state changed |
| `connection.disconnected` | Connection disconnected |
| `account.discovered` | New authorized account discovered |
| `account.updated` | Account facts updated |
| `account.usage_changed` | Account usage designation changed |
| `balance.updated` | New balance observation persisted |
| `transaction.created` | New canonical transaction persisted |
| `transaction.updated` | Bank facts revised |
| `transaction.posted` | Verified transition to posted |
| `transaction.removed` | Verified removal applied |
| `transaction.enriched` | Enrichment changed |
| `transaction.classified` | Effective classification changed |
| `transaction.allocated` | Allocation set changed |
| `transaction.review_requested` | Review requested |
| `consent.revoked` | Permission revoked |
| `sync.completed` | Synchronization completed within defined scope |
| `sync.failed` | Synchronization failed |
| `data_quality.issue_detected` | Quality issue detected |
| `financial_data.deleted` | Applicable deletion stage completed and verified |

### 1.22.2. Event envelope

```json
{
  "event_id": "evt_001",
  "event_type": "transaction.enriched",
  "event_version": 1,
  "aggregate_type": "transaction",
  "aggregate_id": "txn_001",
  "aggregate_revision": 2,
  "workspace_id": "ws_001",
  "correlation_id": "sync_001",
  "occurred_at": "2026-12-01T15:00:00Z",
  "payload": {
    "enrichment_id": "enr_001",
    "provider": "fingoal"
  }
}
```

This example contains a source workspace identifier for routing; it is not an access grant. Cross-workspace events may need multiple authorized projections rather than one implied workspace ownership field.

Keep event payloads minimal. Consumers retrieve required data through authorized internal interfaces rather than receiving entire bank histories in a message. Store event versions, revisions, correlation IDs, and consumer deduplication state. Assume at-least-once delivery, tolerate reordering, and reject superseded revisions where necessary. Revocation and deletion must prevent queued events from recreating or disclosing prohibited records.

## 1.23. Background Processing and Cost Optimization

Extend the Celery worker system established in Phase 0. Keep business logic within the financial domain rather than embedding it directly in task handlers.

### 1.23.1. Task queues

| Queue | Responsibility | Priority |
|---|---|---|
| `financial.initial_sync` | First import | High |
| `financial.incremental_sync` | Changed records | High |
| `financial.balance_sync` | Balance updates | High |
| `financial.history_backfill` | Historical import | Medium |
| `financial.enrichment` | Enrichment processing | Medium |
| `financial.reconciliation` | Data reconciliation | Medium |
| `financial.maintenance` | Retention and maintenance | Low |
| `privacy.deletion` | Deletion processing | High |
| `privacy.export` | Data export | Medium |
| `events.dispatch` | Internal event delivery | High |

Priority must be enforced through actual routing and worker resource configuration, not queue names alone. A small deployment can share worker processes where appropriate; a separate container per queue is unnecessary. Prevent historical backfill from starving incremental synchronization or privacy operations.

### 1.23.2. Retry policy

| Failure | Response |
|---|---|
| Network timeout | Bounded exponential backoff with jitter |
| HTTP 429 | Respect Retry-After and documented rate limits |
| HTTP 500–503 | Bounded retries and circuit breaker |
| Expired connection | Stop applicable tasks and request repair |
| Invalid API credentials | Disable affected integration and alert operators |
| Revoked consent | Do not retry prohibited processing |
| Invalid financial data | Quarantine affected record and register quality issue |
| Invalid webhook signature | Reject without scheduling work |
| Database conflict | Retry safely with transactional idempotency |
| Unknown provider error | Bounded retry, then investigate |

Implement provider circuit breakers and connection-level concurrency control. Tasks must have explicit timeouts, retry limits, and recoverable state. Dead-letter records should contain minimal diagnostic metadata and support authorized replay after a fix. Do not advance checkpoints past unrecovered invalid financial records without recording the resulting coverage gap.

### 1.23.3. Provider usage tracking

Create a usage tracking model such as `provider_usage_events` to capture operation type, provider, timestamp, internal profile reference, outcome, request count, and estimated cost where a pricing model is known.

Separate measured API usage, estimated cost, and invoiced cost. Do not assume that the number of API calls equals the number of billable events. Keep the pricing model versioned and configurable.

Illustrative monthly cost model (not a vendor quotation):

```text
P = active provider profiles
C = average connections per profile
R = monthly rate per profile
K = monthly incremental rate per connection
N = paid refreshes per connection per month
F = rate per paid refresh

Base data cost = P * R + P * C * K
Refresh cost   = P * C * N * F
Total cost     = Base data cost + Refresh cost
Cost/profile   = Total cost / P  (when P > 0)
```

| Variable | Example value |
|---|---:|
| Active profiles | 1,000 |
| Connections per profile | 3 |
| Profile fee | $2.00/month |
| Additional connection fee | $0.00/month |
| Paid refreshes per connection | 4/month |
| Paid refresh fee | $0.05 |
| Base data cost | $2,000/month |
| Refresh cost | $600/month |
| Total illustrative data cost | $2,600/month |
| Average cost per profile | $2.60/month |

This simplified model excludes minimum commitments, other products, infrastructure, labor, taxes, and any volume discounts. Actual billing must be confirmed with the providers. The interface should load from our canonical database rather than trigger a potentially paid refresh every time it opens.

### 1.23.4. Cost protection

- Rate-limit manual refresh requests and expose the actual cooldown to the user.
- Coalesce overlapping synchronization notifications.
- Limit concurrency and track active provider connections.
- Avoid duplicate enrichment requests.
- Stop billable synchronization promptly after applicable revocation.
- Apply configurable monthly usage budgets and operational alerts.
- Reconcile estimated usage against actual invoices before relying on unit-economics conclusions.

Budget restrictions must never block required revocation or deletion operations.

## 1.24. Observability and Operational Dashboard

Monitor financial integration behavior in addition to infrastructure health. Reuse the Phase 0 observability approach, including Grafana, Prometheus, and OpenTelemetry where configured.

### 1.24.1. Technical metrics

| Metric | Purpose |
|---|---|
| `provider_api_requests_total` | Provider request volume |
| `provider_api_latency_seconds` | Provider request latency |
| `provider_api_errors_total` | Provider errors |
| `webhook_received_total` | Incoming webhook volume |
| `webhook_invalid_signature_total` | Failed verification |
| `webhook_processing_lag_seconds` | Processing delay |
| `sync_duration_seconds` | Synchronization duration |
| `sync_failures_total` | Failed runs |
| `transactions_ingested_total` | Processed transactions |
| `transaction_duplicates_detected_total` | Detected duplicates |
| `enrichment_pending_total` | Pending enrichment workload |
| `connections_repair_required_total` | Connections needing repair |
| `financial_data_quality_issues_total` | Detected quality issues |
| `deletion_jobs_pending_total` | Outstanding deletion operations |

Use suitable counter, gauge, or histogram types according to metric semantics; adjust metric names where necessary. Avoid high-cardinality or sensitive labels such as user ID, account ID, merchant name, or transaction amount. Restrict operational dashboards to authorized staff and minimize data in traces and errors.

### 1.24.2. Operational dashboard example

| Metric | Synthetic value |
|---|---:|
| Connected profiles | 1,248 |
| Bank connections | 3,621 |
| Successful syncs in the last 24 hours | 99.4% |
| Transactions processed in the last 24 hours | 28,461 |
| Connections requiring repair | 37 |

Example integration status: Quiltt operational, FinGoal operational, webhook processing operational, historical backfill elevated queue, PostgreSQL operational.

Illustrative daily transaction processing volumes:

| Day | Transactions |
|---|---:|
| Wednesday | 19,800 |
| Thursday | 21,800 |
| Friday | 28,400 |
| Saturday | 31,900 |
| Sunday | 22,500 |
| Monday | 26,700 |
| Tuesday | 28,461 |

Define alert thresholds for stalled imports, signature failures, persistent provider errors, queue backlog, deletion delays, and unexpected API spend. Provide a minimal operations runbook for investigation, recovery, and safe replay. Do not expose full bank records through ordinary operational dashboards.

### 1.24.3. Initial service level objectives

These are internal engineering targets to be tested and refined, not contractual user guarantees or bank/provider performance claims.

| Indicator | Proposed target |
|---|---|
| Internal transaction API latency | P95 under 500 ms |
| Verified webhook acknowledgement | P95 under 2 seconds |
| Webhook to processing start | P95 under 30 seconds |
| Incremental ingestion | P95 under 60 seconds after data is available, for defined normal workloads |
| Future production internal API availability | 99.9% per month |
| Required financial invariants | 100% enforced in mandatory tests |
| Successful unauthorized cross-workspace requests | Zero in required tests |
| Confirmed duplicate active financial records | Zero in required test scenarios |

Measure targets with documented dataset size, load, environment, and latency boundaries. Initial history imports depend on upstream data availability and volume. Report measured performance separately from target values.

## 1.25. Security Requirements

### 1.25.1. Security controls

| Area | Requirement |
|---|---|
| Provider credentials | Protected server-side storage, rotation, least privilege |
| Provider session tokens | Minimum supported scope and lifetime |
| Encryption in transit | TLS |
| Encryption at rest | Encrypted stores and backups |
| Authorization | Object-level checks for every financial operation |
| Database isolation | Least privilege, RLS as defense in depth |
| Webhooks | Signature verification, replay protection, scoped references |
| Logs and traces | No secret values or unredacted financial payloads |
| Background jobs | Recheck consent and access before processing and commit |
| Exports | Short-lived protected access and audit |
| Administration | MFA, narrowly scoped roles, audit |
| External content | Untrusted input validation |
| External AI | Disabled in Phase 1 |

Maintain the Phase 0 threat model and update it with provider credentials, token leakage, callback spoofing, cross-tenant references, webhook replay, stale-worker races, unsafe provider responses, and deletion resurrection risks. Apply secret scanning and dependency/container scanning in CI.

Do not store bank passwords, full card numbers, CVV, full account numbers, SSN, or unnecessary sensitive identifiers. Permit temporary diagnostics only with documented need, explicit access control, and short retention. Redact error messages before returning them to clients.

### 1.25.2. Cross-workspace authorization

Consider an owner who buys $1,200 of equipment for an LLC using a personal credit card. The same card contains a $185 grocery purchase and a $240 medical payment.

```mermaid
flowchart TD
    O[Business owner] --> P[Private personal card]
    O --> B[Business LLC workspace]
    P --> T1[Groceries 185 USD]
    P --> T2[Medical 240 USD]
    P --> T3[Equipment 1200 USD]
    T3 --> G[Explicit limited disclosure grant]
    G --> V[Authorized business expense projection]
    B --> V
    V --> A[Accountant]
```

An authorized accountant can receive the confirmed business expense projection, but must not receive unrelated personal purchases, the personal card balance, complete personal account history, or profile-level enrichment that reveals private activity. Restrict the projection to the approved fields, amount, purpose, business, and necessary supporting information. Revoke the projection independently of the original account access.

**Financial attribution is not permission to access financial data.** Test this rule across direct object access, list endpoints, search, event consumers, exports, derived aggregates, and error messages. An accountant must not be able to infer private records through counts or unauthorized filters.

## 1.26. Manual Accounts and CSV Import (Optional)

Consider manual accounts and CSV import during Phase 1 if capacity allows. They are non-blocking extensions and can be deferred without preventing the phase from completing.

They enable users who are unwilling to connect a bank, institutions without supported integrations, and future low-cost or free product modes.

### 1.26.1. Supported sources

| Source | Purpose |
|---|---|
| Quiltt | Primary automated financial data |
| Direct Plaid | Optional alternative integration |
| CSV Import | Bank statement or transaction export ingestion |
| Manual Account | User-entered financial information |
| Synthetic Data | Testing and demonstration |

All sources use the same financial domain model while maintaining distinct provenance, confidence, permissions, and reconciliation behavior. Manual records must not silently overwrite official provider facts.

### 1.26.2. CSV import pipeline

```mermaid
flowchart TD
    A[Upload CSV] --> B[Detect columns and format]
    B --> C[User confirms field mapping and sign convention]
    C --> D[Parse and validate records]
    D --> E[Preview import and validation issues]
    E --> F[Detect potential duplicates]
    F --> G[User confirms import]
    G --> H[Normalize and persist]
    H --> I[Delete temporary file]
```

Minimal example:

```csv
date,description,amount,currency
2026-11-25,Office Depot,-87.15,USD
2026-11-26,Client Payment,2400.00,USD
2026-11-27,Adobe,-59.99,USD
```

Support explicit date formats, decimal separators, debit/credit sign conventions, and column mappings. Use file size and record limits, validate values, reject unnecessary sensitive fields, and protect against spreadsheet formula injection in exported CSV files. Treat filenames and content as untrusted. Ensure repeat import is idempotent where stable source identifiers exist; otherwise flag potential duplicates without deleting legitimate transactions. Delete temporary files according to retention policy.

## 1.27. Source Code and Documentation Structure

Extend the existing monorepo rather than creating a second project. The following structure is a proposed organization, not a mandatory rewrite of Phase 0 paths.

```text
apps/api/src/financial_copilot/
├── identity/
├── workspaces/
├── providers/
│   ├── contracts/
│   ├── gateway.py
│   ├── capabilities.py
│   ├── errors.py
│   ├── quiltt/
│   │   ├── client.py
│   │   ├── adapter.py
│   │   ├── connector.py
│   │   ├── profiles.py
│   │   ├── connections.py
│   │   ├── accounts.py
│   │   ├── transactions.py
│   │   ├── balances.py
│   │   ├── enrichment.py
│   │   ├── webhooks.py
│   │   └── graphql/
│   ├── plaid/
│   │   └── contracts.py
│   └── mock/
│       ├── adapter.py
│       └── scenarios.py
├── financial/
│   ├── accounts/
│   ├── transactions/
│   ├── balances/
│   ├── allocations/
│   ├── classifications/
│   ├── merchants/
│   └── taxonomy/
├── ingestion/
│   ├── normalization.py
│   ├── identity_resolution.py
│   ├── reconciliation.py
│   ├── duplicate_detection.py
│   ├── checkpoints.py
│   └── pipeline.py
├── synchronization/
│   ├── scheduler.py
│   ├── orchestrator.py
│   ├── state_machine.py
│   ├── initial_sync.py
│   ├── incremental_sync.py
│   ├── historical_backfill.py
│   └── recovery.py
├── enrichment/
│   ├── contracts.py
│   ├── fingoal.py
│   ├── category_mapping.py
│   └── profile_insights.py
├── data_quality/
│   ├── validators.py
│   ├── freshness.py
│   ├── completeness.py
│   ├── reconciliation.py
│   └── readiness.py
├── events/
│   ├── inbox.py
│   ├── outbox.py
│   ├── dispatcher.py
│   └── schemas.py
├── privacy/
│   ├── consents.py
│   ├── revocation.py
│   ├── retention.py
│   ├── deletion.py
│   └── export.py
├── observability/
│   ├── metrics.py
│   ├── tracing.py
│   └── redaction.py
└── common/
```

Keep the shared financial domain package from Phase 0 accessible to both API and worker processes. Provider-specific data structures belong in adapters, not in downstream analytics modules.

Additional documentation deliverables:

```text
docs/
├── providers/
│   ├── QUILTT_INTEGRATION.md
│   ├── FINGOAL_ENRICHMENT.md
│   ├── PLAID_COMPATIBILITY.md
│   └── PROVIDER_COST_MODEL.md
├── architecture/
│   ├── FINANCIAL_DATA_PIPELINE.md
│   ├── SYNCHRONIZATION_ENGINE.md
│   ├── TRANSACTION_LIFECYCLE.md
│   ├── FINANCIAL_TAXONOMY.md
│   └── DOMAIN_EVENTS.md
├── security/
│   ├── PROVIDER_SECURITY.md
│   ├── WEBHOOK_SECURITY.md
│   └── FINANCIAL_DATA_DELETION.md
└── phases/
    ├── PHASE_00_FOUNDATION.md
    └── PHASE_01_FINANCIAL_DATA_FOUNDATION.md
```

Update the README, AGENTS.md, OpenAPI contracts, existing security documentation, environment configuration examples, migrations, and ADRs as required. Do not store sandbox or production credentials in the repository. Document how to run mock integration tests without external API access and how to opt into sandbox contract tests with authorized credentials.

## 1.28. Testing Strategy

Test complete financial data lifecycles, not just isolated functions. Use unit and financial-invariant tests, database integration tests, mock provider contracts, authorized sandbox tests, end-to-end browser tests, and security regression tests at every level.

### 1.28.1. Financial integration test catalog

| ID | Scenario | Expected outcome |
|---|---|---|
| F1-001 | Create provider profile | Correct authorized user/context mapping |
| F1-002 | Connect bank | Verified backend connection |
| F1-003 | Discover multiple accounts | All accounts exposed within authorized scope are imported |
| F1-004 | Connect business account | Correct workspace attribution and independent ownership |
| F1-005 | Designate mixed-use account | Independent transaction purpose supported |
| F1-006 | Initial synchronization | Available recent data stored |
| F1-007 | Historical backfill | Every available page in scope processed |
| F1-008 | Repeated webhook | No duplicate financial effect |
| F1-009 | Invalid webhook signature | Request rejected; no work scheduled |
| F1-010 | Out-of-order webhook | No state corruption or stale overwrite |
| F1-011 | Lost webhook | Scheduled reconciliation recovers available changes |
| F1-012 | Failure during pagination | No false removals or lost checkpoint |
| F1-013 | Pending to posted | Verified purchase not counted twice |
| F1-014 | Transaction amount correction | New source revision; allocations revalidated |
| F1-015 | Provider removes transaction | Verified removal excluded from active totals |
| F1-016 | Two genuine identical purchases | Both records retained |
| F1-017 | Account reconnects | Verified canonical account identity preserved |
| F1-018 | Same account through two providers | Confirmed duplicates not counted twice |
| F1-019 | FinGoal unavailable | Valid bank facts still persisted |
| F1-020 | Late enrichment arrives | Existing transaction enriched without duplication |
| F1-021 | Unknown provider category | Uncategorized fallback without import failure |
| F1-022 | User changes category | Automatic enrichment preserves confirmed decision |
| F1-023 | Mixed transaction | Finalized allocations exactly reconcile |
| F1-024 | Business purchase on personal card | Attribution recorded without changing ownership |
| F1-025 | Personal purchase on business card | Potential discrepancy flagged for review |
| F1-026 | Internal transfer | Candidate generated; no premature confirmed classification |
| F1-027 | Missing available balance | Value remains unknown |
| F1-028 | Multiple currencies | No invalid cross-currency summation |
| F1-029 | Consent revoked during sync | Prohibited late data cannot be committed |
| F1-030 | Disconnect bank | Applicable new synchronization stops |
| F1-031 | Delete financial data | Required local and external deletion stages tracked and verified |
| F1-032 | Access another user's connection ID | Denied without information disclosure |
| F1-033 | Accountant views business expense | Only authorized limited projection exposed |
| F1-034 | Provider rate limit | Bounded policy-respecting retry |
| F1-035 | Worker restarts during import | Safe recovery without repeated financial effects |
| F1-036 | Import 10,000 records | No loss or confirmed duplicates in complete mock dataset |
| F1-037 | Permission changes | Authorization caches and reads updated correctly |
| F1-038 | Incomplete bank snapshot | Existing records not falsely removed |
| F1-039 | Inspect application logs | No tokens or unredacted financial payloads |
| F1-040 | Stale financial data | Readiness returns appropriate warning or not-ready state |

Additional security and recovery assertions should cover duplicate delivery after worker crashes, expired lock leases, partial GraphQL responses, unknown provider states, stale enrichment, session-token scope, revoked grants, allocation changes during source revisions, export access isolation, and restoration from backups after deletion.

Tests for optional adapters or provider-specific behaviors not reproducible in a sandbox should be marked with their actual coverage and limitations. Mock verification must not be represented as successful live-bank verification.

### 1.28.2. Synthetic provider scenarios

Extend the Phase 0 synthetic data generator and Mock Provider with deterministic scenarios:

```text
Scenario 01: Normal bank synchronization
Scenario 02: Delayed transaction delivery
Scenario 03: Duplicate webhook delivery
Scenario 04: Out-of-order events
Scenario 05: Pending transaction replacement
Scenario 06: Transaction amount correction
Scenario 07: Deleted transaction
Scenario 08: Expired bank authorization
Scenario 09: Provider rate limiting
Scenario 10: Partial pagination failure
Scenario 11: Account identifier changes
Scenario 12: Delayed enrichment
Scenario 13: Consent revocation during synchronization
Scenario 14: Multi-provider account duplication
Scenario 15: Cross-workspace access attempts
```

Each scenario must have a reproducible seed or fixture, expected canonical financial records, and expected events or quality states. Preserve expected results outside the input records visible to the application. Add deliberate fault injection and verify recovery, not merely that exceptions are raised.

### 1.28.3. Load testing

| Scenario | Initial workload |
|---|---:|
| One large financial profile | 25,000 transactions |
| Concurrent synchronization | 100 connections |
| Webhook burst | 1,000 events |
| Aggregate synthetic dataset | 1 million transactions |
| Transaction API | 50 concurrent clients |
| Worker recovery | Forced restart during import |

Run load tests using synthetic data and Mock Provider rather than generating unnecessary paid calls or load against external financial services. Record hardware, database size, concurrency, query plans, throughput, latency, error rate, and recovery results. Treat the workload and SLOs as initial targets, not claims of measured performance.

## 1.29. Architecture Decision Records

Extend the Phase 0 ADR set. The proposed numbering assumes ADR-001 through ADR-013 already exist; reconcile actual numbering before adding files.

| ADR | Decision |
|---|---|
| ADR-014 | Quiltt-first provider integration |
| ADR-015 | Provider Profile and Workspace separation |
| ADR-016 | Canonical financial transaction model |
| ADR-017 | Synchronization and checkpoint strategy |
| ADR-018 | Durable inbox and transactional outbox |
| ADR-019 | Transaction identity and reconciliation |
| ADR-020 | Multidimensional classification |
| ADR-021 | FinGoal enrichment strategy |
| ADR-022 | Data freshness and analytics readiness |
| ADR-023 | Financial data deletion lifecycle |
| ADR-024 | Cross-workspace financial attribution and disclosure |
| ADR-025 | Provider usage and cost management |

Each ADR must record context, alternatives, decision, consequences, status, evidence, and conditions for reconsideration. Provider selection and data-use rights remain provisional until verified. Update earlier ADRs through supersession rather than silently changing architectural decisions.

## 1.30. Implementation Tasks for Codex

Treat each task as a separately verifiable work package; ordinary step completion follows docs/implementation/STEP_ACCEPTANCE_POLICY.md, while phase review/acceptance remains independent. Do not assign the entire phase as one unrestricted code generation task. Implement each task against the actual repository and Phase 0 contracts, with tests, migrations, documentation, and a reviewable pull request.

### 1.30.1. Task breakdown and dependencies

| ID | Task | Deliverable / acceptance evidence | Dependencies |
|---|---|---|---|
| P1-01 | Phase 0 Architecture Audit | Inspect existing code, migrations, contracts, ADRs, and tests; record gaps and required compatibility decisions | Phase 0 |
| P1-02 | Provider Sandbox Setup | Configure Quiltt and permitted FinGoal sandbox; document credentials requirements and verified product entitlements | P1-01 |
| P1-03 | Quiltt API Client | Typed REST/GraphQL client, schema-aware pagination, retries, error handling, redaction, and contract tests | P1-02 |
| P1-04 | Provider Profile Management | Authorized external profile creation and mapping, consent and scoped sessions | P1-03, P1-08 |
| P1-05 | Bank Connector Integration | Frontend Connector flow, callback validation, backend connection verification | P1-04 |
| P1-06 | Account Discovery and Attribution | Account retrieval, canonical identity, ownership, usage and access grants | P1-05, P1-08 |
| P1-07 | Connection Lifecycle | State machine, repair, disconnect and provider error mapping | P1-04 |
| P1-08 | Financial Database Extensions | Migration-tested external refs, revisions, enrichment, sync state, and data constraints | P1-01 |
| P1-09 | Transaction Normalization | Exact amounts, currency, signs, dates, canonical model, unit tests | P1-03, P1-08 |
| P1-10 | Webhook Gateway | Verified signatures, durable inbox, replay handling and dispatcher recovery | P1-03, P1-08 |
| P1-11 | Initial and Historical Sync | Recent import, backfill, complete pagination, coverage tracking | P1-06, P1-09 |
| P1-12 | Incremental Synchronization | Checkpoints, change detection, locking, retries, recovery | P1-10, P1-11 |
| P1-13 | Transaction Reconciliation | Pending/posted, revisions, removals and verified deduplication | P1-09, P1-12 |
| P1-14 | Balance Synchronization | Balance snapshots, account-specific meaning, missing values and freshness | P1-06, P1-08 |
| P1-15 | FinGoal Enrichment | Transaction enrichment, permitted merchant data, profile scope and delayed updates | P1-11, P1-13 |
| P1-16 | Internal Financial Taxonomy | Versioned categories, mappings, provenance and manual decision preservation | P1-09, P1-08 |
| P1-17 | Personal and Business Attribution | Purpose, allocations, user feedback, review flags, transfer candidates | P1-13, P1-16 |
| P1-18 | Domain Event System | Transactional outbox, event contracts, dispatcher and consumer idempotency | P1-08, P1-10 |
| P1-19 | Data Quality Engine | Freshness, coverage, integrity and analytics readiness | P1-13, P1-14 |
| P1-20 | Financial API and Frontend | Accounts UI, transaction browser, server-side filters, corrections and permission tests | P1-06, P1-17 |
| P1-21 | Privacy and Data Lifecycle | Consent revocation, disconnection, protected exports, verified deletion workflow | P1-07, P1-08, P1-12 |
| P1-22 | Observability and Usage Control | Metrics, operations dashboard, alerts, usage tracking and cost limits | P1-03, P1-12 |
| P1-23 | Manual Accounts and CSV Import | Optional provider-independent manual ingestion with import preview and validation | P1-09, P1-13 |
| P1-24 | Extended Mock Provider | Reproducible failure, update, reconnection and privacy scenarios | P1-09, P1-10 |
| P1-25 | Security and Integration Testing | Mandatory lifecycle tests, fault injection, load tests, access isolation, evidence of recovery | All mandatory implementation tasks |
| P1-26 | Phase Completion and Handoff | Review acceptance criteria, close or document gaps, publish Phase 2 contracts | P1-25 |

P1-23 is optional. P1-25 does not depend on an unimplemented optional feature. Work on security, privacy, and testing throughout implementation rather than postponing these requirements to the final task. Implement minimal mocks and fixtures early, then extend them in P1-24. Database and outbox contracts may be implemented in parallel with provider client development but must be available before corresponding integration tasks are considered complete.

### 1.30.2. Execution rules for Codex

For every task:

1. Read `AGENTS.md`, `PROJECT_VISION.md`, the Phase 0 specification, this specification, and relevant ADRs.
2. Inspect existing code and migrations; identify affected modules and dependencies.
3. Present a concise implementation plan and explicitly identify unresolved decisions or external blockers.
4. Implement the smallest complete vertical slice consistent with the architecture.
5. Add tests for success, failure, permissions, financial invariants, and recoverable state as applicable.
6. Run relevant automated checks and report actual results, including any skipped sandbox tests.
7. Update OpenAPI, ADRs, documentation, fixtures, and environment examples as necessary.
8. Produce a reviewable change set with acceptance evidence and remaining risks.

Never invent provider fields, live API success, or credentials. If a required sandbox credential or product entitlement is missing, document the blocker, implement the verified internal contract and mock behavior where possible, and leave the affected external acceptance criterion open. Never use live financial data in tests or bypass authorization to make tests pass. Do not silently mark an unimplemented module complete.

### 1.30.3. Suggested implementation sequence

```mermaid
flowchart TD
    A[P1-01 Audit] --> B[P1-02 Sandbox]
    A --> DB[P1-08 Database]
    B --> C[P1-03 Client]
    C --> D[P1-04 Profiles]
    DB --> D
    D --> E[P1-05 Connector]
    E --> F[P1-06 Accounts]
    D --> G[P1-07 Lifecycle]
    C --> H[P1-09 Normalization]
    DB --> H
    C --> I[P1-10 Webhooks]
    DB --> I
    F --> J[P1-11 Initial and historical sync]
    H --> J
    I --> K[P1-12 Incremental sync]
    J --> K
    K --> L[P1-13 Reconciliation]
    F --> M[P1-14 Balances]
    L --> N[P1-15 Enrichment]
    H --> T[P1-16 Taxonomy]
    L --> O[P1-17 Attribution]
    T --> O
    I --> EV[P1-18 Events]
    L --> Q[P1-19 Quality]
    M --> Q
    O --> UI[P1-20 API and UI]
    G --> PR[P1-21 Privacy]
    K --> PR
    K --> OB[P1-22 Observability]
    H --> MO[P1-24 Mock scenarios]
    I --> MO
    N --> QA[P1-25 Mandatory integration review]
    EV --> QA
    Q --> QA
    UI --> QA
    PR --> QA
    OB --> QA
    MO --> QA
    QA --> END[P1-26 Handoff]
```

The diagram illustrates major dependencies; the task table remains the detailed dependency reference. Optional CSV import is omitted from the critical path.

| Workstream | Illustrative schedule |
|---|---|
| Architecture audit and sandbox setup | Week 1 |
| Provider client, profiles, Connector | Weeks 1–2 |
| Database extensions and normalization | Weeks 1–3 |
| Webhooks and synchronization | Weeks 2–4 |
| Reconciliation, balances, enrichment | Weeks 3–4 |
| Classification and financial attribution | Weeks 3–5 |
| API and UI | Weeks 4–5 |
| Security, privacy, testing, monitoring | Throughout |
| Acceptance and handoff | Week 6, subject to actual scope |

### 1.30.4. Engineering effort estimate

| Workstream | Hours |
|---|---:|
| Provider research and sandbox | 8–16 |
| Quiltt API and Connector | 16–24 |
| Database extensions | 10–16 |
| Synchronization and webhooks | 24–36 |
| Normalization and reconciliation | 24–40 |
| FinGoal and classification | 12–20 |
| Accounts and transaction UI | 16–24 |
| Security and privacy | 16–24 |
| Monitoring and infrastructure | 8–12 |
| Testing and documentation | 24–40 |
| **Total** | **158–252** |

This corresponds approximately to four to seven full-time engineering weeks for an experienced developer with AI coding assistance. It is a planning estimate, not a commitment. Actual work may exceed it substantially, especially if the provider's snapshot semantics, commercial bank coverage, authorization mapping, or deletion requirements require additional implementation. Optional CSV import and provider production approvals are excluded.

## 1.31. Definition of Done

The following acceptance checklist must be supported by concrete implementation evidence. Unverified external behavior must remain open and must not be claimed as completed based on mock tests alone.

### Phase 1 acceptance checklist

- [ ] Phase 0 architecture reviewed and preserved or explicitly superseded through ADRs.
- [ ] Quiltt Sandbox configured.
- [ ] FinGoal integration enabled and verified for the required sandbox use case.
- [ ] Provider Gateway implemented.
- [ ] Provider Profile mapping implemented.
- [ ] Bank Connector integration functional in the authorized test environment.
- [ ] Personal account scenarios supported in available test environments.
- [ ] Business account scenarios verified to the extent supported; limitations explicitly recorded.
- [ ] Mixed-use account designation supported.
- [ ] Account-to-workspace access grants implemented.
- [ ] Connection state machine implemented.
- [ ] Reconnect and disconnect workflows functional.
- [ ] Initial synchronization functional.
- [ ] Historical backfill functional.
- [ ] Incremental synchronization functional.
- [ ] Webhook signatures verified using documented protocol and test cases.
- [ ] Webhook processing idempotent.
- [ ] Durable inbox and transactional outbox operational, including crash recovery.
- [ ] Canonical financial transaction model implemented.
- [ ] Monetary precision and currency integrity verified.
- [ ] Pending-to-posted reconciliation functional.
- [ ] Transaction corrections and verified removals supported.
- [ ] Duplicate detection tested.
- [ ] Account identity reconciliation tested.
- [ ] Balance snapshots stored correctly.
- [ ] FinGoal enrichment available in the internal model for verified fields.
- [ ] Category mappings versioned.
- [ ] User-confirmed classifications preserved.
- [ ] Personal and business allocations supported.
- [ ] Data freshness monitoring functional.
- [ ] Analytics Readiness contract implemented.
- [ ] Account management UI functional.
- [ ] Transaction browser functional.
- [ ] Consent revocation prevents unauthorized processing and late commits.
- [ ] Protected financial data export implemented.
- [ ] Financial data deletion workflow verified, with external stages tracked separately.
- [ ] Cross-workspace security tests passing, including limited expense disclosure.
- [ ] Provider usage and cost tracking implemented.
- [ ] Operational monitoring available.
- [ ] Mock Provider supports required failure scenarios.
- [ ] All mandatory financial integration tests passing at their required verification level.
- [ ] Provider restrictions and unresolved commercial terms documented.
- [ ] Phase 2 handoff documentation completed.

### 1.31.1. Sandbox Ready versus Production Ready

| Requirement | Sandbox Ready | Production Ready |
|---|---|---|
| Quiltt integration | Required and verified in sandbox | Required and validated in production configuration |
| FinGoal integration | Required for intended sandbox functionality | Required for advertised enrichment functions |
| Synthetic failure scenarios | Required | Required |
| Real bank connection | Not required | Required for supported launch scope |
| Commercial agreements | Investigated and unresolved items recorded | Approved and effective |
| Data processing terms | Investigated and documented | Approved and implemented |
| Security testing | Mandatory development and sandbox tests | Expanded production review and audit |
| Production credentials | Not required | Required |
| Real business account coverage | Not established by sandbox | Practically verified for launch use cases |

**Sandbox Ready is sufficient for proceeding to Phase 2.** The goal is to continue development of financial analytics without waiting for every production approval. If sandbox entitlements or external access are unavailable, downstream development may use the Mock Provider, but the corresponding Phase 1 external acceptance items remain open and the phase must not be declared fully Sandbox Ready.

No real customer financial data may be processed until applicable security, provider agreements, user consent, and legal requirements have been satisfied. Production readiness is a separate release gate.

## 1.32. Phase 1 to Phase 2 Handoff

At completion, Phase 1 must provide an authorized, structured, provider-independent financial information source for downstream modules.

```mermaid
flowchart TD
    subgraph P1[Phase 1 - Financial Data Foundation]
        A[Normalized transactions]
        B[Account balances]
        C[Merchant enrichment and categories]
        D[Business attribution and allocations]
        E[Data quality and freshness]
        F[User classifications and financial events]
    end
    A --> P2[Phase 2 - Financial Analytics Engine]
    B --> P2
    C --> P2
    D --> P2
    E --> P2
    F --> P2
    P2 --> S[Spending analysis]
    P2 --> CF[Cash flow]
    P2 --> ST[Safe to Spend]
    P2 --> RP[Recurring payments]
    P2 --> IA[Income analysis]
    P2 --> UI[Personal and business dashboards]
```

Handoff deliverables must include:

- Canonical transaction, account, balance, classification, allocation, and readiness contracts.
- Authorized internal repositories and service interfaces.
- Versioned event catalog and consumer requirements.
- Known data freshness and historical coverage limitations.
- Synthetic fixtures, provider failure scenarios, and expected financial outcomes.
- Unresolved provider capabilities, commercial dependencies, and production restrictions.
- Verified test results and outstanding issues.

Phase 2 must consume internal models, repositories, and events only. It must not independently retrieve transactions from Quiltt, Plaid, or FinGoal, duplicate transaction identity logic, or circumvent access policies. Full transfer matching, economic reporting, subscription detection, and advanced spending calculations are Phase 2 responsibilities.

## 1.33. Official Provider Documentation and Verification

Use official documentation as the starting point for implementation. The following reference links are carried forward from the design research; verify their current paths, API version, product entitlement, and schema before writing provider-specific code.

| Resource | Reference |
|---|---|
| Quiltt developer documentation | https://www.quiltt.dev/ |
| Quiltt REST API | https://www.quiltt.dev/api-reference/rest |
| Quiltt GraphQL API | https://www.quiltt.dev/api-reference/graphql |
| Quiltt connections | https://www.quiltt.dev/api/connections |
| Quiltt transactions | https://www.quiltt.dev/api/transactions |
| Quiltt webhooks | https://www.quiltt.dev/webhooks |
| Quiltt FinGoal integration | https://www.quiltt.dev/integrations/enrichment/fingoal |
| FinGoal official site | https://fingoal.com/ |
| Plaid developer documentation | https://plaid.com/docs/ |
| Plaid Transactions API | https://plaid.com/docs/api/products/transactions/ |
| Plaid Transactions Sync guide | https://plaid.com/docs/transactions/sync-migration/ |
| Plaid webhook verification | https://plaid.com/docs/api/webhooks/webhook-verification/ |
| Plaid Item management | https://plaid.com/docs/api/items/ |
| IRS business expense information for later Phase 3 research | https://www.irs.gov/businesses |

If a deep link has moved, navigate from the provider's documentation root and update the repository references. Record the actual documentation version, schema, verified webhook payloads, sandbox observations, and commercial constraints in the provider documentation files.

The internal models, GraphQL examples, status mappings, event names, refresh limits, and candidate fields in this specification are design inputs. They do not replace contract tests, actual provider documentation, or written permission to process data. No new external API calls or live integration tests were performed while preparing this English version.

## 1.34. Expected Outcome and Architectural Decisions

At the end of Phase 1, the application should be capable of connecting supported financial accounts in its authorized environment, retrieving available transaction history and balances, synchronizing updates, enriching and classifying transactions, attributing personal and business purposes independently, and providing user correction and review mechanisms.

This phase intentionally excludes advanced forecasting, LLM-based financial advice, final tax calculations, filing, money movement, and full production launch.

### Core proprietary components established in Phase 1

| Component | Product value |
|---|---|
| Financial Synchronization Engine | Reliable acquisition and updates across providers |
| Reconciliation Engine | Stable financial identities and correct source revisions |
| Financial Classification Engine | Independent category, economic type, and purpose classification |
| Financial Data Quality Engine | Evidence-based assessment of suitability for financial decisions |

### Preliminary architectural decisions

| Decision | Rationale |
|---|---|
| Quiltt-first integration | Reduce separate integration complexity |
| FinGoal through Quiltt | Avoid duplicate processing and API calls |
| Optional direct Plaid adapter | Preserve independence from a single intermediary |
| Local canonical storage | Efficient analytics, quality control, and explicit retention |
| Event-driven processing | Support proactive downstream insights |
| Separate access rights and economic attribution | Protect personal and business information |
| Transaction versioning | Correctly handle source changes |
| Data Quality Engine | Avoid unsupported financial recommendations |
| Optional manual/CSV source | Support users without bank connectivity |
| Sandbox-first development | Reduce dependency on external commercial approvals |

These decisions are proposed, not finalized through implementation. Practical sandbox verification, actual small-business account coverage, licensing, data use permissions, pricing, and production approvals remain open work. The existing Phase 0 repository must also be audited before implementation begins.

### Overall development roadmap

| Phase | Scope |
|---:|---|
| 0 | Product & Technical Foundation |
| **1** | **Financial Data Foundation — current specification** |
| 2 | Core Dashboard & Financial Analytics |
| 3 | Business Expense Intelligence |
| 4 | Predictive Intelligence & Financial Digital Twin |
| 5 | AI Financial Copilot |
| 6 | Gamification, Engagement & Monetization |
| 7 | Production Readiness & Controlled Beta |
| 8 | Platform Expansion |

Phase 0 establishes the architecture. Phase 1 provides trustworthy, permissioned financial data. Phase 2 transforms that information into practical value for users through intuitive dashboards, cash flow analysis, recurring payment detection, income and expense reporting, and Safe to Spend calculations.

The long-term value of Financial Copilot is not the mere acquisition of financial data. It is the ability to understand the economic meaning of that data, anticipate future outcomes, and help users make better-informed decisions while preserving the separation between their personal and business finances.

## CR-0001 approved amendment — 2026-12-02

All provider configuration/profile/connection, webhook resolution, sync/checkpoint/idempotency, enrichment and consent/revocation/delete operations require the accepted explicit tenant plus verified provider environment/config namespace and source permissions. No global-user/profile-per-workspace mapping, cross-tenant merge, broad connector token or partner data right is assumed. Amend the future pack against accepted CR-remediated Phase0; technical/contractual rights remain verified/unknown/unsupported and block live use where unresolved. Authority: [CR approval](../implementation/phase-00/CR-0001_APPROVAL.md) and [ADR-014](../decisions/ADR-014-tenancy.md). Future-phase execution remains unauthorized.
