# ADR-007 — Exact financial facts and atomic allocations

Status: Proposed,2026-12-02; independent acceptance pending. Implements P0-07 and
existing Phase0 invariants; no new tax/analytics/provider policy is approved here.

## Decision

Use a shared pure Python package for immutable exact Money and provider-neutral
financial types. Money has signed int64 minor units, explicit currency/exponent
and canonical string JSON amounts. Initial supported pairs are USD/2 and EUR/2;
additional currencies require a reviewed registry/DB constraint extension. Reject
float/bool input, fractional minor units, overflow and cross-currency operations.
There is no implicit rounding or FX. Debits/outflows are negative, credits/inflows
positive; preserve input sign convention and original amount. Sign is not an
economic/income/expense/tax classification.

Separate stable identity from append-only source revisions, user/rule/provider
classifications, balance observations and versioned allocation sets. Imports use
provider+verified namespace uniqueness, never fuzzy amount/date/merchant merging.
Initially only synthetic mock ingestion is allowed. Source values and missing
observations are not inferred. Debt/credit-limit/available-credit are not cash.
Equal current-fact retries are idempotent; differing corrections require the
expected current source revision (creation uses0). Stale retries cannot revert a
newer correction. This local token does not establish provider event ordering.

Writer functions are a narrow database integrity boundary: fixed SECURITY DEFINER
functions owned by the existing migration role, explicit verified-actor/source/
target checks, static SQL, pg_catalog search path, no PUBLIC execution and no direct
runtime financial DML. Ordinary reads use FORCE RLS/non-bypass runtime. This trusted
function boundary is required to make every write honor revisions/atomic sums;
it does not make arbitrary SQL/GUC credentials safe or protect against trusted
administrators. API callers cannot submit actor roles or provider credentials.

Finalization locks the source transaction and checks expected source/allocation
generations, target authorization, currency/sign and exact sum. Set/entries/active
pointer commit together. Deferred constraints independently enforce history sum
and active/source consistency. Immutable source corrections increment revision;
material amount/removal changes reopen active allocation decisions. History stays
visible only to source-authorized readers. User-confirmed classifications remain
preferred over later suggestions; missing confidence stays unknown.

No source disclosure follows from an allocation destination, household, accountant
role or Unified selection. All repositories resolve membership/source scope and
apply RLS, including lists and aggregate probes. Financial reads serialize exact
values; no client financial arithmetic or invented successful bank connection.
Detail responses use one statement snapshot to keep source and decision pointers
consistent during concurrent writes. No ingestion HTTP route is exposed.

## Scope and consequences

Implement the seven required financial base tables plus allocation-set headers,
typed models/services/repositories, migrations and real concurrency/integrity tests.
Future sync_state/webhook_events/transfer_links/expense_reviews/tax_rule_versions
remain documented contracts. No live provider, matching, tax eligibility, ML,
analytics, consent-sharing workflow or raw payload retention. Recovery preserves
records and uses reviewed forward fixes, not destructive downgrade/reset.

Primary PostgreSQL17 references: [deferred constraint triggers](https://www.postgresql.org/docs/17/sql-createtrigger.html),
[hardened security-definer functions](https://www.postgresql.org/docs/17/sql-createfunction.html#SQL-CREATEFUNCTION-SECURITY).

## CR-0001 approved amendment — 2026-12-02

Tenant-related scope is amended by accepted [ADR-014](ADR-014-tenancy.md) and the [CR approval](../implementation/phase-00/CR-0001_APPROVAL.md). Preserve all compatible original decisions and historical Proposed/review status; this amendment does not self-accept implementations. Use explicit tenant plus existing permissions, additive migrations and reviewed cutover; no first-party fallback, implicit admin finance, cross-tenant links or infrastructure expansion.


## P0-07 CR-0001 implementation amendment

Accepted ADR014 is implemented by additive0007 after immutable0006. Eight financial
roots and all existing parent/target/version/currency references gain tenant FKs;
source/decision IDs and fields remain unchanged. Explicit reviewed provider
namespace mapping includes tenant/mock/synthetic/configuration and preserves the
original actor UUID. Missing/ambiguous lineage or historical membership evidence
fails the entire migration. No automatic tenant or user enrollment.

Current scoped writers preserve exact sums, row locks, revisions, confidence/nulls
and source privacy. Tenant/member locks serialize revocation; ingestion also holds
active namespace share locks. Namespace revocation stops ingestion, not independent
Owner history/decision access. Old unscoped overloads are not callable. HTTP and
repositories use the005 browser transaction and06 WorkspaceScope through commit.
Direct runtime financial DML remains denied, with FORCE RLS for reads. Test evidence
and independent implementation acceptance belong in the07 remediation report.
Shared snapshot/restore/cutover is separate; no new commercial/provider/consent policy.
