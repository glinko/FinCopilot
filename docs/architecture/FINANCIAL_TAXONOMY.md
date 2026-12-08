# Financial taxonomy — P1-16

P1-20's [financial browser](FINANCIAL_BROWSER.md) adds an explicit BFF category
confirmation/read surface over this accepted service and its exact revision/
idempotency fences. This is a compatible consumer, not a precedence or source
authority change. The original P1-16-only delivery scope below remains historical.

Contract: `fincopilot_financial_domain.taxonomy`, internal service
`fincopilot_api.taxonomy`, additive migration `p116_0024`. This is source work,
not runtime/provider activation. [ADR-020](../decisions/ADR-020-category-confirmation-precedence.md)
records the maintainer's precedence decision.

## Stable identities and mappings

Version 1 has 39 hierarchical ASCII codes including `uncategorized`. Codes are
identities; English labels are presentation. Categories do not determine economic
type, personal/business purpose, allocation, ownership or tax deductibility.
The catalogue is statically seeded; changes require an additive version.

Mapping releases are exact label-to-code dictionaries scoped to tenant, binding
and provider schema. Supported schemas are `mock/enrichment-v1` and
`quiltt/2026-04-01/fingoal-selected-v1`. No guessed bank dictionary, case folding,
fuzzy match or cross-provider alias. Owner publication uses expected revision and
idempotency key; a release completely replaces that scope's dictionary. An empty
release explicitly retracts mappings. Old releases/entries remain immutable;
projections retain release ID/revision and observation IDs. Mapping changes never
rewrite bank facts or manual decisions. Unknown labels retain raw text and use
`uncategorized`.

## Effective category and confirmation

Pure projection consumes an authorized local snapshot without network or writes.
Internal interfaces expose catalogue, mapping publication, snapshot/effective
category, category-only confirmation and bounded decision history. No new HTTP
route, generated client, UI, worker or schedule is added.

An explicit category decision wins while its legacy-manual fingerprint matches.
An intervening legacy confirmed decision creates `manual_conflict`; effective code
is uncertain until Owner explicitly corrects it. Legacy user/accountant confirmed
labels remain protected without guessing stable IDs from free text. Reserved
accountant provenance grants no writer or role. Current internal-rule labels
precede provider suggestions but remain unmapped. Provider observations are only
suggestions, including mapped ones; confirmation is never automatic.

Eligible observations match current bank/canonical revisions and selected embedded
route. Latest usable observed time wins within each source/schema/route; older late
results cannot replace it. Tied differing labels or multiple source scopes yield a
conflict. More than 20 latest candidates yields a bounded conflict. Upstream causal
alignment remains unknown. Snapshot retains actual observation time/confidence;
projection references evidence without inventing confidence or freshness.

Manual decisions pin source revision and independent category revision, also
checking existing classification revision. Source correction retains the old
choice with `needs_review`; category confirmation does not reconfirm purpose,
economic type, allocation or tax state. Conflicting concurrent requests fail
atomically; identical replay returns the receipt. History is newest first, limit
1–100, offset 0–10000. Reconciliation cannot hide a shadow with category decisions:
the merge rolls back pending explicit resolution.

## Access, lifecycle and recovery

Fixed SECURITY DEFINER functions retain tenant/Owner/consent/source checks, fixed
search paths and restricted execution. All four new tables have forced RLS; no
application direct read/write/delete grant. Snapshot reuses enrichment-history
source authorization; locks use reconciliation-before-row order. Mapping publishing
reuses current source authority. No admin bypass or new consent purpose. Raw labels
and scoped identifiers must not enter logs.

Decisions/mappings are financial derivatives under existing retention purposes.
P1-21 must cover scoped export, ordered erasure and restored-work suppression before
real-data enablement; no deletion promise or duration is added. Source-version FK
cascade supports the existing owned synthetic demo reset, without new runtime
deletion rights. Decision/mapping history cannot be updated.

Append-only migration preserves 23 predecessors. Downgrade is unsupported; revert
callers or forward-fix additively, preserve evidence and restore only verified
isolated backups. Never drop decisions to make reconciliation succeed. P1-17 and
P1-19/20 consume categories with provenance/re-review state; P1-21 owns privacy;
P1-25 verifies integrated behavior. Phase2 analytics must qualify conflicts,
unknown labels and stale manual confirmations.
