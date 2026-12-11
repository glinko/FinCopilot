# Authorized analytics inputs and evidence — P2-02

P2-15 now provides the [browser API and typed delivery contract](ANALYTICS_API.md)
for these established internal services. The producer scope below remains
transport-independent; no numeric policy default or new provider entitlement is implied.

Internal service: `fincopilot_api.analytics_scope`, additive `p202_0033`.
No new route, role, source grant, cache store, provider/worker activation or
retention period. Accepted ADR-025 permits only the separate derived recipient
surface; the ADR-022 list/read endpoint and its eight fields remain unchanged.

## Owner selection

`AnalyticsQuery` pins Personal/Household/Business/Unified, explicit workspace IDs,
optional account IDs, half-open canonical date-only period, currency, basis and
pending inclusion. Personal/Household/Business selects one workspace of that kind;
Unified is an explicit same-tenant selection, not a combined spendable-cash claim.
Household reuses the actual current Owner only; no family invitation/sharing writer.

`select_owner` resolves actual tenant/actor and each owned source, current
financial_data consent and account inventory. Repeated IDs are normalized;
default inventory excludes confirmed aliases. An explicitly requested noncurrent
account fails rather than becoming a new identity link. At most100 accounts and
100 workspaces; larger inventory needs a narrower explicit request.

The fixed Owner SQL helper obtains the existing reconciliation lock before
current tenant/Owner/consent locks. It reuses `finance_require_owner` and
`privacy_require_consent`; no UPDATE permission is added to app tables merely
to obtain row locks. The opaque authority digest binds current root and consent
revisions. Python then binds actual account metadata, actor/tenant versions,
query/basis/period/currency and that digest into the scope key.

`owner_records` reselects current authority, reads at most26 authorized canonical
headers for a25-record window and applies filters to current protected records.
Its continuation advances over scanned candidates even when the filtered output
is empty. Pending is opt-in; removed source records do not enter current input.
Coverage is always `bounded_local_window`: this is not complete-period analytics,
absence evidence, a balance estimate or proof that missing history is zero.

## Recipient selected expenses

`RecipientQuery` selects a business and1–100 explicit grant IDs. The new fixed
definer function calls the existing actual-recipient `business_projection_value`
for every selected grant and rejects foreign, revoked or wrong-business IDs.
It never impersonates the source Owner or exposes private canonical/source IDs.

Multiple grant IDs can refer to one current canonical contribution. SQL privately
deduplicates using tenant/business/source identity and current source/input-token/
allocation proof. Equal repeated contributions count once, with one deterministic
visible grant ID for evidence. Distinct verified canonical contributions stay
distinct; date, merchant and amount never prove identity. Conflicting permitted
derivations of one verified contribution withhold totals/groups as
`unproven_overlap`; genuinely missing proof yields `canonical_proof_unavailable`.
No source facts, grants or reconciliation links are changed to produce a total.

`items` contains exactly id, business_id, amount_minor, currency, currency_exponent,
date, merchant and purpose=business. Current grants permit only negative confirmed
expense portions. `granted_business_expenses_v1` gives their positive expense
magnitude per business/currency/exponent, optionally grouped by permitted date and
merchant. Example: source portions-12000 and-3000 yield expense magnitude15000;
original source/items stay negative. This is not income, profit, deductible expense,
cash or complete business finances. Money stays exact/string-encoded and bounded;
overflow fails, without float conversion, clipping, wrapping or implicit FX.

`coverage=selected_grants_only` never implies complete inventory. Withheld results
have no totals/groups; permitted source items do not become aggregate proof.
Current member/grantor/source/consent/revision locks remain held through commit.

## Evidence and cache delivery

`EvidenceRef` contains kind, already permitted object ID, opaque scope key and
revision. It is a query reference, not a signed token or bearer capability. There
is no new signing key, browser credential, expiry or persisted reference store.
Every resolution rechecks actual current context/authority, canonical record or
grant, exact selected scope and current revision; stale or foreign references fail.

Cache keys include owner/recipient discriminator, actor/tenant generations, exact
selection and authority/query/data revision. A key does not authorize delivery.
The validation entry points re-read current state and return fresh authorized
payloads, never caller-supplied cached money. Foreign cache scope is denied;
changed revision conflicts. Regrant cannot resurrect an old revoked grant/reference.
No active cache implementation or invalidation subscriber is claimed by this seam.

## Integration and checks

P2-03's [metric catalog](FINANCIAL_METRIC_CATALOG.md) pins the four bases and
versioned eligibility/evidence requirements. This input service does not implement
future spending, economic relationship, recurrence or liquidity calculators.
P2-13 owns trusted completeness/freshness extensions; P2-15 provides HTTP
and typed-client transport, and P2-21/22 own derived lifecycle integration.

Actual restricted-role tests cover selected modes/tenants/accounts, no admin
bypass, source/consent/grant changes, duplicate contributions, scoped evidence/cache
and faulted derived receipts without bank-source mutation. A migration-privileged
test fixture may inject an invalid receipt only to verify withholding; the app role
cannot write that table. Synthetic fixtures do not establish new household sharing,
external provider entitlement, production activation or performance capacity.

## P2-21 lifecycle integration

The [invalidation/rebuild contract](ANALYTICS_INVALIDATION_AND_REBUILD.md) extends
this seam with private input/configuration/restore generations and actual
current-Owner recurring/insight reconciliation. Stored checkpoints contain no
financial response and cannot authorize delivery. Existing recipient/staff
readers still recheck their own rights immediately; no event or rebuild converts
their grants into Owner access. There is still no active financial response
cache. Accepted ADR-028 defines the separate bounded Sandbox financial service
context, implemented and undergoing native verification in P2-21. The
[service job contract](ANALYTICS_SERVICE_JOBS.md) keeps its explicit Owner
enrollment, executor identity and closed readers separate from human authority.
No shared worker or production service is enabled. Current evidence and scope
disposition remain in the P2-21 report.
