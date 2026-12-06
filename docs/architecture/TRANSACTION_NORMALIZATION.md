# Canonical transaction normalization — P1-09

Scope: pure, deterministic synthetic/Sandbox normalization. This boundary does
not fetch provider data, authorize a source, persist an import, advance a cursor
or establish history completeness. Source/consent and generation checks remain
mandatory at acquisition and at the future atomic persistence boundary.

## Components and callers

`fincopilot_financial_domain.normalization` reuses existing Money/SourceFacts;
`fincopilot_api.providers.normalization` maps selected Quiltt bank fields and the
existing Mock port. No new financial store, migration, HTTP endpoint, worker,
direct Plaid adapter, FX or currency registry is introduced. Accepted tenant and
source contracts and [ADR-016](../decisions/ADR-016-provider-composition.md) remain.

The caller supplies immutable NormalizationContext: canonical tenant/workspace/
namespace/connection/account IDs, adapter/environment/configuration reference,
exact external account ID, account currency/exponent (or unknown), and an actual
timezone-aware retrieval time. References are **not access grants**. Resolve them
from current authorized mappings; never trust a body/header or infer membership,
bank ownership or legal/economic attribution from them. The scoped transaction
key includes tenant, namespace, adapter/environment/configuration, connection,
account and opaque external transaction ID. Equal amounts/dates/merchants do not
merge identities. Upstream provider origin is separate from delivery adapter.

`normalize_page(context, rows)` consumes at most100 internal RawTransaction values.
Source format declares major/minor units, debit-negative/debit-positive convention
and actual source schema version. `normalize_quiltt` selects documented bank
fields from current typed DTOs or exact-decoded dictionaries; `normalize_mock`
reuses already-exact port facts without multiplying minor units again. Neither
adapter registers a runtime route or accepts production connectivity.

For Profile-wide transaction pages, ingestion must partition through verified
account bindings first. Unmapped/unauthorized account references are issue/coverage
work, never silently discarded and never matched by name or amount. A per-account
normalizer does not itself prove that such a Profile projection is authorized.

## Money, direction and interpretation

| Concern | Current rule |
|---|---|
| Currency | Existing USD/2 and EUR/2 only; absent/unsupported currency is quarantined, never defaulted to USD |
| Account mapping | Currency/exponent must match the independently mapped account; unknown mapping or mismatch is a gap, never an FX conversion |
| Major units | Plain exact decimal string/Decimal/integer in the common core; no float/bool. Quiltt JSON numeric scalar accepts exact Decimal/integer, not numeric strings |
| Minor units | Actual int64 integer; no decimal/string coercion. Canonical JSON money remains the existing string representation |
| Rounding/overflow | Reject fractional minor units and int64 overflow; reuse Money's context-independent coefficient arithmetic. No quantize, ambient Decimal rounding or silent clipping |
| Direction | Preserve original source amount/sign; apply sign convention exactly once. Validate declared debit/credit against canonical sign; retain a supplied zero direction or unknown |
| Interpretation | No economic type, purpose, tax, merchant inference or classification is generated. Positive refunds, financing and liability repayments are not inferred income |

The current [Quiltt transaction documentation](https://www.quiltt.dev/api/transactions)
defines positive CREDIT and negative DEBIT, including credit/loan accounts. The
selected status mapping accepts only PENDING and POSTED. Other values become
normalization gaps; absence is not removal. Mock can preserve its already-explicit
removed SourceFacts state. Actual reconciliation/linkage/removal proof is P1-13.

Bank merchant/category fields, when supplied by a supported source format, remain
source facts. FinGoal remoteData, normalized labels, inferred economic types and
other enrichment are never copied into them. The original read client still
validates its selected transport response; this core does not claim a new
enrichment-failure-tolerant acquisition service.

## Dates, unknowns and versions

Required transaction_date remains a date-only value. Date scalars accept an actual
date or YYYY-MM-DD; timestamps, epoch numbers and compact dates are rejected.
The Quiltt transport now enforces that boundary before Pydantic can coerce a
midnight timestamp into a date. Its documented description field is selected and
preserved separately; a description is not a normalized merchant name.

Optional authorized_date/posted_date remain independent date-only values. Actual
authorized_at/posted_at/provider_updated_at timestamps require explicit offsets
and normalize to UTC, preserving the instant and microseconds. UTC calendar dates
can differ from separate provider-reported dates; neither replaces the other.
No date-only value gets midnight, no missing posting/authorization gets retrieval
time, and no missing balance becomes zero. The current Quiltt query selects no
authorization/posting/revision timestamps, so those values remain unknown rather
than guessing vendor fields. Future adapters must verify their schema first.

Each accepted result carries source_schema_version and rule_version
`source-normalization-v1`, source sign/amount, scoped identity and separate temporal
metadata. Rule policy rejects fractional minor units. Canonical source_revision
is assigned by the existing versioned writer, not synthesized by normalization or
copied from a timestamp. API/schema version is not upstream event order.

## Quarantine and completeness

NormalizationBatch contains accepted values and minimal QuarantinedRecord decisions:
position, validated external reference when available, static reason code. Invalid
record shape, account mismatch, unknown currency/status, bad decimal/date/time/text
and invalid format are excluded from accepted facts. Both occurrences of duplicate
IDs in one page are quarantined; no first/last winner or fuzzy merge is chosen.
Pages larger than100 and unsupported containers yield a page-level bound issue
and no truncated accepted prefix. Description is bounded2000, merchant200,
bank category100 and opaque references128 characters; no silent text truncation.

`has_coverage_gap` is true if any normalization issue exists. `history_coverage`
always remains unknown: even an empty or wholly valid page proves no complete
history, freshness or authoritative deletion. Enrichment content does not change
the bank normalization result. Repr/str suppress private fields; no logger or raw
payload archive is created. These are in-memory quarantine **decisions**, not
durable issue storage, a retry ledger, export or erasure guarantee.

P1-11/12/13 must persist accepted facts plus source/rule/timing metadata and
authorized durable quarantine/coverage decisions atomically with checkpoints and
outbox, rechecking current rights/generations. Do not wire a facts-only Quiltt
import that discards metadata. The synthetic bridge tests existing canonical
writers only; no such runtime importer is enabled here. P1-15/16 retain enrichment
and classification precedence, P1-21 retention/export/deletion of future issues.

## Verification and compatibility

Synthetic golden cases: `tests/backend/fixtures/normalization_v1.json`.
They cover purchases, deposits, refunds, card/loan sides, separate EUR, zero and
exact int64/JavaScript precision limits. Unit negatives cover dates/nulls/bounds,
Decimal context, enrichment independence, duplicate and scoped identities. Actual
PostgreSQL bridge tests exercise existing restricted writers, source corrections,
allocation/classification history and foreign/stale/revoked/disconnected denials.
Actual commands/results and source revisions belong in the P1-09 report.

No existing financial/schema migration changes. Current transport date validation
tightens rejection of malformed inputs; valid declared Date values remain compatible.
Code rollback before runtime enablement leaves all existing facts untouched.

## P1-11 persistence consumer

P1-11 adds the source-bound atomic initial/history writer for accepted facts,
schema/rule/timing provenance, minimal issues, observed date bounds, sealed
checkpoint and outbox. A separate bank-only projection excludes enrichment from
acquisition validation. Known conflicting source records require P1-13 ordering/
reconciliation; current facts and user decisions remain unchanged. See the
[sync contract](INITIAL_HISTORY_SYNC.md) and actual P1-11 verification report.
Earlier no-migration/no-runtime statements describe P1-09's checkpoint.
