# Transaction data providers — freelancer and small-business comparison

Research date: 2026-12-04, America/New_York. Status: **research draft for independent review**, within P0-09. This is not provider selection, production approval, a purchase, or new sandbox evidence. Read the [cost model](provider-cost-model.md) and [P0-09 report](../implementation/phase-00/reports/P0-09_REPORT.md) together.

## 1. Decision and scope

The maintainer specified 500–1,000 users, **all connecting banks**, predominantly freelancers and small businesses in the US. Compare complete stacks: connectivity, transaction history, enrichment, balances, lifecycle and support. An enrichment-only API cannot replace an aggregator. No vendor was contacted, no account was opened, no credential was inspected and no financial record was sent upstream during this research.

Proposed shortlist:

1. **Direct Plaid Transactions** as the reference integration; evaluate its existing enrichment before paying for another enrichment layer.
2. **Quiltt plus one aggregator and FinGoal** as the integration-simplicity candidate, conditional on written plan/price clarification.
3. **Teller** as the transparent-price challenger, conditional on relevant business-bank coverage, history and the balance-refresh budget.
4. Obtain separate quotes for **FinGoal Insights** and **FinGoal Link Money plus Insights**. They are different propositions.
5. **MX, Mastercard Open Finance/Finicity and Akoya** are additional quote candidates. **Ntropy** is an enrichment challenger, not a replacement bank-data feed.

These are research priorities, not accepted ADR-013 decisions. Prefer a measured difference on our target institutions over marketing institution counts or vendor-wide accuracy claims.

## 2. Evidence levels

- **Documented:** a linked primary source states the capability; not independently demonstrated by this research.
- **Historical sandbox:** earlier P0-09 evidence, explicitly synthetic and not a production coverage test.
- **Unknown:** price, entitlement, field availability or rights not established; not zero, unsupported, or passing.
- **Assessment:** our engineering judgment or proposed test, not a vendor guarantee.

No live customer-data or head-to-head accuracy benchmark was performed. The public FinGoal API-doc portals rendered shells without endpoint detail in this inspection; the website/FAQ are sufficient to identify its products but not to verify a complete current contract. APIs.io is useful discovery metadata; primary provider documentation takes precedence.

## 3. Product-level comparison

| Candidate | What it supplies | Completeness and behavior to evaluate | Commercial evidence | Assessment for this project |
|---|---|---|---|---|
| Direct Plaid Transactions | Bank connectivity; transaction data with merchant/category fields | Initial history requested explicitly; incremental added/modified/removed events; business field availability and account-level permission boundaries | PAYG has no monthly minimum; exact unit rates require Dashboard/quote | Strong reference with a single upstream; still requires our ingestion/lifecycle implementation |
| Quiltt + Finicity or MX + FinGoal | A unified connectivity/data layer and enrichment integration | Actual chosen upstream determines bank/product/history coverage; raw provider data and normalized fields are distinct | Builder public arithmetic is available, but package/MAU ambiguities remain; Startup usage rates are not established | Less provider-specific code; additional intermediary and dependency chain |
| FinGoal Insights directly | Enrichment/tags applied to transactions supplied separately | Categories/merchant identity, provenance, ambiguous results, correction behavior and insights scope | No public production unit price established | Useful only if it improves our already-enriched data enough to justify another processor and bill |
| FinGoal Link Money + Insights | Account aggregation and enrichment offerings | Current upstream path, business account coverage, consent/token scope, update/deletion semantics | Quote and production onboarding required | A genuine standalone stack candidate, not merely direct enrichment |
| Teller Transactions | Bank-data feed with category/counterparty information | Pending/posted identity changes, bank-specific history and supported business portals; separately paid live balances | Published enrollment-month and balance-call prices | Worth benchmarking; low transaction cost is not full liquidity-dashboard cost |
| Direct MX | Aggregation plus enhancement products | Relevant business institutions, pending transitions, history and reconnect behavior | No public unit-price schedule established | Quote challenger; more direct integration work than Quiltt |
| Direct Mastercard Open Finance/Finicity | Permissioned account/history/balance data and related products | Ongoing BFM feed versus a one-time lending report, account coverage and lifecycle | No public project-applicable unit quote established | Compare the required feed SKU; do not price underwriting reports as subscriptions |
| Akoya | Permissioned account data using FDX-oriented APIs | Target business-bank availability, fields/history and permitted unattended access | Standard tier below 10,000 monthly connections; dollar rates need confirmation | Additional access path if target-bank coverage is strong |
| Ntropy | Enrichment, entity identification and recurrence | Consumer versus business taxonomy, optional accounting categories, upstream retention/model processing | Trial quantity published; production unit price not established | Separate enrichment benchmark after rights review |

Sources: [Plaid Transactions](https://plaid.com/docs/transactions/), [Plaid pricing](https://plaid.com/pricing/), [Quiltt integrations](https://www.quiltt.dev/integrations), [FinGoal products](https://fingoal.com/developer-documentation), [Teller transactions](https://teller.io/docs/api/account/transactions/), [MX access](https://www.mx.com/api-access/), [Mastercard small-business solutions](https://www.mastercard.com/us/en/business/open-finance/use-cases/small-business-solutions.html), [Akoya transactions](https://docs.akoya.com/reference/transactions), [Akoya pricing](https://akoya.com/pricing), [Ntropy](https://www.ntropy.com/txen).

## 4. History, freshness and richness

### Plaid

Plaid documents an initial default of 90 days and a request maximum of 730 days, with institution-dependent availability. Its typical published merchant/category fill figures are 97%/95%; the merchant denominator excludes transactions without a merchant. Those are vendor-reported fill rates, **not classification accuracy or a result on our SMB cohort**. [Transactions documentation](https://plaid.com/docs/transactions/).

Ordinary updates are typically one to four times daily. Recurring Transactions and on-demand Transactions Refresh are separate add-ons. [Product comparison](https://plaid.com/docs/financial-insights/). Plaid also markets business-account indicators and business-oriented classification; entitlement and actual fields must be tested rather than inferred from that page. [BFM overview](https://plaid.com/use-cases/business-financial-management/).

### Quiltt

Historical completeness and freshness depend on the selected institution/upstream. Initial sync and historical completion are different events. On-demand transaction refresh is beta, requires Environment enablement, and is limited per Connection. [Connections](https://www.quiltt.dev/api/connections), [transactions](https://www.quiltt.dev/api/transactions). Do not label cached balances as live.

**Unresolved public-doc inconsistency:** the [pricing page](https://www.quiltt.io/pricing) describes Builder with one aggregator plus one enrichment provider, while the [Connector guide](https://www.quiltt.dev/connector) says one Quiltt-managed provider per Connector and excludes on-demand balance/transaction refresh products. Its broader product list also differs from the pricing card. Confirm the exact combination and endpoints in writing. The cost model treats Builder as conditional, not equivalent to a live-refresh plan.

### Direct FinGoal

Distinguish Insights from Link Money. The latter's [FAQ](https://fingoal.com/developer-faqs) describes a Yodlee/FastLink path, institution-specific history, and production bank approvals that can take weeks. Confirm the current upstream arrangement, desired non-verification data access and business-bank support. Insights alone receives existing transactions and cannot increase the bank-history window. [Product definitions](https://fingoal.com/developer-documentation).

### Teller and enrichment alternatives

Teller documents asynchronous enrichment and nullable category/counterparty fields. Its sync guidance uses overlapping date windows; significant pending-to-posted changes can produce a new ID. Polling attempts occur at least daily, but no transaction completeness percentage or uniform history guarantee for our banks was established. [Transactions](https://teller.io/docs/api/account/transactions/), [webhooks](https://teller.io/docs/api/webhooks/).

Ntropy documents distinct consumer/business categories and premium business accounting categories. Its processing/storage model needs rights review before any real-data evaluation; do not assume all enrichment is stateless or external-LLM-free. [Categories](https://docs.ntropy.com/enrichment/categories), [processing](https://docs.ntropy.com/enrichment/introduction). Mindful human review remains required for purpose/tax decisions regardless of vendor.

## 5. Measure completeness on our use case

Build an institution/product matrix before ranking. Proposed sample: major banks, credit unions/community banks, business credit cards, and fintech business accounts. Example requested institutions may include Chase, Bank of America, Wells Fargo, Capital One, American Express, Mercury, Relay, Novo and the actual early-user banks. These names are **test targets, not claims of support**. Distinguish personal and business sign-in portals and multi-entity users.

| Dimension | Measurement | Why it matters |
|---|---|---|
| Useful coverage | Successful required account/product combinations / attempted combinations, weighted by target user mix | Global institution counts hide relevant gaps; ACH verification fallback is not transaction-history coverage |
| History | Observed earliest date, requested window, completeness marker, gaps and unsupported periods per account | Seasonality and annual expense review need actual coverage |
| Fields | Fill for description, counterparty, merchant identity, category, currency, pending status and balance type | Record denominators; missing is not zero |
| Accuracy | Separately labeled precision/error by business scenario, not just fill rate | A confidently wrong category can be worse than unknown |
| Freshness | Bank availability to provider and provider to app lag; event time versus fetched time | A successful API response is not a fresh observation |
| Lifecycle | Pending/posting, corrections, removals, replay, reconnect and stable identifiers | Avoid duplicated expense/income and mistaken deletions |
| Reliability | Initial completion, reconnect frequency, prolonged errors and support resolution | Support effort belongs in total cost |
| Authorization | Two businesses, shared accounts, tenant/config/profile/session boundaries, revocation races | Provider isolation alone does not prove application authorization |
| Deletion/exit | Disconnect versus purge, retained enrichment, derived outputs and re-link requirements | Do not promise deletion or portable connections without evidence |

Start with deterministic synthetic cases under existing P0-09 permissions. Evaluating real production institutions/data needs separate authorization; sandbox cannot prove real coverage. Use a fixed evaluation corpus, versioned labels and the same available input fields. Report difficult cases separately: processor payouts, owner contributions/draws, loan proceeds, refunds, reimbursements, same merchant across businesses, and purchases made from the wrong account. A bank feed does not contain every invoice or payout line item; later accounting/processor integrations are complementary.

No numerical quality score is assigned before these measurements. A proposed later weighting is business coverage/history 35%, correctness/lifecycle 25%, total cost 20%, operations 10%, contractual fit 10%. Any failed mandatory consent/security/data-rights requirement disqualifies a candidate regardless of weighted score. Weights are a proposal, not approved product policy.

## 6. Questions for comparable written quotes

Use the same load: 500 and 1,000 connected users; 1/2/3 bank connections per user; base four financial accounts and 300 monthly transactions per user; 12-month initial history with a 24-month sensitivity; ordinary updates plus separately priced live refresh. These are modeling assumptions, not observed customer usage.

Ask each vendor:

1. What is billable: user, Profile, active user, Item, enrollment, institution connection, financial account, transaction or successful API call? How are multiple tenants/businesses, relinks, inactive/error connections and joint accounts billed?
2. Provide setup fees, monthly/annual minimums, included credits, overage rates, support/SLA and contract/cancellation terms. Is a minimum creditable or additive? What counts as monthly activity?
3. Quote connectivity, ordinary balance data, live Balance Refresh, Transactions Refresh, recurring detection and enrichment separately. Confirm upstream/BYO-key charges and whether both layers bill.
4. Are imported historical transactions, reprocessed transactions, corrections, retries and existing Profiles enriched/billed again? Can enrichment be selective? What free quantities are production-eligible at this scale?
5. Return a bank-by-product **business** coverage/history matrix and supported account/session scopes. What is the app-specific OAuth approval lead time? Which SKUs require verification products or additional identity fields?
6. Confirm first-party versus white-label/embedded rights, branding/disclosures, derived data, retention/purge/backups, subprocessors, external model processing, permitted AI use, export and termination assistance. No advertising/persona-targeting use is assumed or authorized.

No support/sales messages were sent. Unknowns require responses, not guessed market prices.

## 7. Current evidence and next decision

Earlier [P0-09 experiments](../implementation/phase-00/reports/P0-09_REPORT.md) demonstrated synthetic Plaid reads/disposal and Quiltt Mock reads/isolation/repair/revocation/disconnect/purge. Quiltt transaction refresh was denied because the Environment feature was disabled. [FinGoal configuration](fingoal.md) establishes enablement/schema exposure only. None proves production SMB coverage or comparative enrichment quality. Those facts are unchanged by this research.

Recommended next sequence: clarify Quiltt's written package; obtain Plaid and both FinGoal quotes; add a Teller coverage/history questionnaire; then run an authorized, identical synthetic enrichment benchmark. Keep the current provider boundary and source/enrichment separation. Do not add a second processor solely because its catalogue lists more fields. ADR-013 selection, required exceptions, P0-09 acceptance and Phase1 implementation/deployment remain separately gated.
