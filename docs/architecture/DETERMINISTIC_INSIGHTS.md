# Current deterministic insight evidence — P2-14

Internal `insight_rules.refresh(context, selection, evaluated_at, profile=...,`
`reporting_date=..., policy=..., periods=...)` composes the actual P2-10 recurring
producer, canonical P2-06 contributions, optional P2-09 comparable periods and
P2-13 metric readiness in one current verified tenant transaction. It creates no
HTTP route, frontend calculator, provider call, LLM request, worker or external
data flow. Source facts and manual classification/recurring decisions are retained.

## Enabled rule catalogue and exact facts

| Rule | Actual prerequisite and output |
| --- | --- |
| `recurring_price_increase` | A current moderate, unambiguous expense/outflow series; at least two equal prior posted amounts and a later larger amount; current source IDs/revisions, merchant/account/currency and actual applicable coverage. An explicit versioned per-currency price threshold is required. Exact old/new/difference/date facts describe the observed payment, never a permanent contractual change. |
| `recurring_payment_discovered` | The same current moderate series/source requirements; no annual/low-evidence/hint-only/repayment/transfer/financing promotion. Previously confirmed, dismissed, paused, ended or incompatible manual states do not become new discoveries. The neutral template says may recur and asks for review, not a confirmed obligation. |
| `category_spend_increase` | Actual P2-09 category contributor with comparable complete periods, positive baseline and defined exact relative ratio. Both explicitly configured absolute and relative thresholds must be met. Periods, exact amounts/currency and actual source references are retained. Partial observed differences and unknown category cannot create a definitive comparison. |
| `data_quality_issue` | Actual current P2-13 `unknown`/`not_ready` prerequisite result with a named missing requirement. It has no fabricated monetary value or invented stale age. Its priority precedes discretionary-spending observations. |

The wider phase rule table also gives example consumers needing future producers:
upcoming confirmed commitments require the separately implemented P2-11 calendar;
cash-shortfall requires actual P2-12 liquidity; unusual-transaction/income-change
rules need their own validated comparable baselines; money-movement and usage
prompts need explicit current scoped producer adapters. They are not registered as
fake callable rules or inferred from an unavailable producer in this slice. Later
UI/integration delivery can compose those verified producers under the same engine.

`RulePolicy(policy_id, version, thresholds, dashboard_limit)` is an internal trusted
configuration object, not a client policy selector. Its immutable content revision
binds explicit `CurrencyThreshold` entries; integers and exact rational comparison
avoid floats. Thresholds are positive; no profile-wide financial default or USD
fallback exists. Absent policy disables monetary-threshold rules while actual
quality issues remain useful. Synthetic tests deliberately use200 minor units and
one-fifth category change, and1500 minor units for observed price change. These
are test boundary values, not adopted operational advice. The positive threshold
boundary is inclusive and category requires both conditions.

## Templates, identity and priority

Pure `evaluate(scope_key, DetectionReport, tuple[Contributions], trends=...,`
`policy=..., readiness=...)` returns `InsightBatch`. Every `Insight` has a closed
rule/title/body key, ordered exact string facts, current UUID evidence references
and an opaque facts revision. Rule-specific schemas reject missing/extra/fractional
amounts, invalid currencies/dates and non-reconciling differences. Money remains
bounded integer minor units. Reference English templates are plain text; future
clients must render as text, never execute merchant/category content as HTML.

Stable identity binds rule/method, current scope, series identity or compared
category/period. Relevant facts and source IDs bind a separate `facts_revision`;
evaluation time, source-receipt/history clocks, policy tuning and authorization
hash alone do not constitute meaningful new facts. Evidence proof is independent
and must remain current at every generation/delivery/review. Identical keys dedupe.
The financial identity uses tenant/user, selected workspace/account IDs, view,
basis, currency and pending selection. It excludes rotating authorization/cache
keys, membership versions, display names and rolling observation dates. Category
comparison separately binds its actual periods. Each refresh updates its captured
source window/proof; stable identity never bypasses current authorization.

The full bounded batch is persisted; `batch.dashboard` selects a small explicit
limit after deterministic data-integrity priority. Full list pagination is separate.

## Durable current-authority lifecycle

Additive0040 follows0039 and creates `app.insights`, immutable `insight_history`
and idempotent `insight_requests`. All are FORCE RLS; direct application DML and
private record/trigger helpers are revoked. Fixed functions acquire the existing
tenant reconciliation and account quality fences, revalidate current Owner,
consent, canonical accounts and actual source scope, then bind canonical facts,
taxonomy, history acquisition and protected recurring-state revisions. The
combined comparison date span is explicit and bounded; filtering precedes LIMIT.
A truncated combined source window withholds quantitative/recurrence claims and
returns insight_evidence_scope_truncated while retaining only actual producer
quality issues. References outside the captured proof never enter a claim.
There is no copied canonical source ledger or cross-tenant/recipient projection.

`refresh` returns newly evaluated current facts and atomically upserts/deduplicates
all generated items; missing formerly active items resolve. Automatic processing
preserves a dismissal when actual JSON facts and references are unchanged, even if
the source proof/clock/evaluation instant changed. Meaningful new facts can activate
the same stable insight with a new history revision. Manual series decisions remain
independent and protected; the insight layer never changes them.

`InsightDismiss(expected_revision, evidence_revision, request_id, confirmed=True)`
uses live scope, current proof and CAS. Duplicate delivery with the same request
has one effect; another request payload/subject conflicts. Replay rechecks live
rights and source authority. Source correction/removal changes current proof and
withdraws stored content even before an explicit rebuild. Dismissal can still
record suppression using current scope/proof without disclosing old facts.

Captured `get/list_insights/history` are not fresh period or recurrence producers.
Quantitative/recurrence content is withheld on captured delivery and requires an
actual `refresh` of the complete relevant producer. A lone current gross-spending
read is not proof of both comparison windows or every recurring account.
Quality facts may be delivered only with an explicit non-backdated evaluation
instant and the same trusted profile revision after actual P2-13 re-execution
matches current reason/status/currency. Without that check content is withheld.
No invented TTL or operational freshness age is introduced. Incompatible source
history is similarly withheld; older evaluation instants cannot revalidate it.

## Privacy, source deletion and reset

Privacy export merges/paginates section9 with existing section contents. Single
workspace revision history can be exported under the accepted Owner job contract;
cross-workspace insight content is withheld instead of revealing another context.
Source account/workspace deletion removes dependent derived rows and history.
Bounded privacy erasure drains receipts, history, then parents in batches before
delegating to the existing0039 chain. Suppression replay after restore uses that
same erasure routine before restored access. New demo-reset wrappers first prove
the exact owned synthetic namespace and drain only matching account dependencies,
without changing SQL deadlines or unrelated data. No new retention duration,
financial sharing grant or hosted activation is added. Use reviewed forward repair
or protected restore to preserve manual suppression history.

Actual tests, source and remaining coordinator evidence are recorded in
[P2-14 report](../implementation/phase-02/reports/P2-14_REPORT.md).
