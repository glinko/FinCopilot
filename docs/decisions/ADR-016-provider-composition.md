# ADR-016 — Independent provider composition and source portability

Status: **Accepted as design with P1-03**, 2026-12-05, at
`f480e5fdecb85bd97f4eb5a729d59c8abe5132ef`; see the
[maintainer acceptance](../implementation/phase-01/ACCEPTANCE_LOG.md).
Authority: maintainer explicitly
requested easy switching and combining bank-data/enrichment providers after accepting
P1-02. This record does not supersede accepted tenant/source/consent invariants,
select a production provider, approve pricing/rights or activate a routing service.
ADR-013 remains reserved for provider selection; ADR-014/015 remain unchanged.

## Problem and verified baseline

Separate FinancialDataProvider and TransactionEnrichmentProvider ports already
exist. Canonical money/facts/revisions are independent of enrichment. Current
gateway registry still associates enrichment with the data provider/environment
key, namespaces are immutable and Mock-only, and switching financial sources is
not implemented. A module name or a changed config string cannot safely migrate
bank history, external IDs, authorizations or synchronization checkpoints.

Plaid offers bank-data access and separate Enrich. Quiltt orchestrates connectivity
and enrichment integrations, including FinGoal. They are not interchangeable
roles: FinGoal-through-Quiltt enrichment is not itself an alternative bank connector.
Quiltt also documents enrichment of non-Quiltt transactions, but actual contract,
entitlement, minimal disclosure and identity mapping still require verification.

## Proposed design

1. Use explicit server-owned versioned routes for **accounts, balances,
   transactions and enrichment**, referenced by tenant, adapter, environment and
   protected configuration reference. References contain no credentials and do
   not load arbitrary modules, hosts or SDKs. Frontend/analytics use canonical APIs.
2. Preserve distinct connectivity origin, delivery/orchestration adapter and
   enrichment provenance. For Plaid via Quiltt, both origin and transport matter;
   do not pretend one vendor string describes the whole processing chain.
3. Route financial sources by connection/account binding, not a random vendor
   choice on each request. Combining vendors for the same financial account needs
   verified canonical/external mapping, authorization and coverage. Mere matching
   names, dates, amounts or account suffixes never establish identity or deletion.
4. Enrichment is independently selected and versioned by canonical transaction,
   source revision, provider/configuration, integration/model version when known
   and policy revision. Unknown model/confidence stays unknown. Failures/pending
   enrichment never stop source-fact ingestion or overwrite user confirmation.
5. Distinguish **embedded** enrichment already performed by the acquisition chain
   from **external** processing. Consume existing FinGoal results without sending
   the same transaction for enrichment again. Quiltt enables enrichment across an
   Environment: ignoring its result locally does not prevent its processing/cost.
   A selective route may require a different approved Environment/configuration.
6. Manual configuration changes are the initial control. No automatic cheapest
   vendor, data egress on speculative price comparisons, or failover after an
   ambiguous mutation. Recheck capability, source access, consent, rights, regional
   constraints, quota and budget before any external call. Prices must have actual
   units/currency/effective date and provenance; unknown price is not zero.
7. Keep capability support, authorization, current result availability, freshness
   and cost as distinct states. Unsupported/unknown operations fail explicitly;
   never silently choose an unapproved provider or report empty/zero data on error.

## Switching procedures

**Enrichment replacement:** approve destination rights/minimal fields; preserve
old result history and user-confirmed classifications; change the enrichment route
revision; enqueue new/changed source revisions idempotently. Optional backfill is
bounded, costed and explicit. Canonical bank/account/transaction identities stay.

**Financial source replacement:** assess institution/product coverage and rights;
obtain new scoped authorization/reconnection if needed (tokens are not assumed
portable); create a new namespace/binding without relabeling the old one; retrieve
overlapping history; reconcile with explicit evidence and quarantine ambiguity;
verify per-currency totals, pending/posted/removal semantics, coverage and access;
set a cutover boundary/active source; keep old source read-only provenance. Avoid
double counting during overlap. Roll back route/binding state and replay only the
correct source-specific checkpoint. Never reset history or reuse another vendor's
cursor. Disconnect/revoke/delete are separate operations with verified retention.

## Current P1-03 implementation versus later work

P1-03 implements a read-only typed Quiltt Sandbox client and **pure** route-plan
contracts/capability validation tests. It does not dispatch mixed-provider requests,
verify a supplied account-mapping UUID in a database or activate a real gateway
adapter. Current gateway/namespace guards remain Mock-only. Selecting a reference
is not an authorization grant. Future dispatch must verify the current mapping,
policy revision, source authorization and consent independently at execution time.

| Owner | Remaining implementation |
|---|---|
| P1-04/05/06 | Actual scoped provider Profile/session/connection/account mappings and authorizations |
| P1-08 | Append route/binding/external-reference history, migration and restore; preserve accepted IDs/DDL |
| P1-11/12/13 | Provider-specific checkpoints, overlap reconciliation, controlled cutover/rollback and no duplicate counts |
| P1-14 | Authoritative per-account balance source/observation and no summing alternative provider copies |
| P1-15/16 | Independent enrichment execution/history, no duplicate embedded processing, provenance/precedence and external import adapter if approved |
| P1-20 | Clear configuration/readiness/migration states; no UI flag or tenant admin bypass |
| P1-21 | Purpose/account/provider rights, revoke/delete/export and restore suppression |
| P1-22 | Metered operations/volume, quota, priced budgets, caching and reprocessing controls |

## Alternatives and consequences

A single provider for everything is simpler initially but couples acquisition,
enrichment and pricing. A universal lowest-price dispatcher hides differences in
capabilities, identity, contracts and authorization. Keep explicit capability ports,
canonical storage and reviewed routes instead. Migration still requires operational
work; this design reduces application rewrites, not vendor/authorization obligations.

Official sources checked 2026-12-05:
[Plaid Transactions](https://plaid.com/docs/transactions/),
[Plaid Enrich](https://plaid.com/docs/enrich/),
[Quiltt integrations](https://www.quiltt.dev/integrations),
[Quiltt enrichment scope/import](https://www.quiltt.dev/integrations/enrichment).
P1-02 proves only its owned synthetic FinGoal scenario; production terms and prices
remain unknown. The maintainer accepted this design with P1-03; operational
provider activation, data rights and subsequent task implementations retain
their own review boundaries.


Complementary enrichment providers may later supply different fields through
explicit capability/field routes. Retain each result independently and define
selection/conflict/user-override policy before combining it. P1-03 has one primary
enrichment reference, not a multi-vendor processing dispatcher. Do not enable all
providers or incur multiple charges simply because a consumer chooses one result.
