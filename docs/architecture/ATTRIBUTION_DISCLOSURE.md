# Attribution, review and limited business disclosure — P1-17

Internal contracts: `fincopilot_financial_domain.attribution`,
`fincopilot_api.attribution`, additive `p117_0025`. P1-17 originally delivered no
HTTP/UI. P1-20 adds only the maintainer-approved read/list API and recipient pages
under [ADR-022](../decisions/ADR-022-business-projection-read-surface.md); see the
[financial browser](FINANCIAL_BROWSER.md). Grant/revoke/enrollment remain internal,
and export/activation are separate. [ADR-021](../decisions/ADR-021-limited-business-projection.md)
records the original bounded Sandbox disclosure decision. Source APIs/RLS remain
Owner-only; [ADR-020](../decisions/ADR-020-category-confirmation-precedence.md)
category protection stays independent.

## Purpose and discrepancy review

The local snapshot binds immutable canonical bank revision, classification and
allocation revisions, current account usage, legacy confirmation fingerprint and
the independent purpose-review revision. `input_token` is a deterministic digest
of revision identity, not an authorization token. Every call rechecks actual
tenant, source Owner and financial_data consent. Reconciliation locks precede
transaction row locks; private helper execution is denied to the app role.

Owner review accepts `confirmed` or `rejected`, a purpose (`personal`, `business`,
`mixed`, `transfer`, `unknown`), expected review revision/input token and idempotency
key. Explicit optional allocations use the existing atomic signed allocation
writer in the same transaction. Business/mixed require a valid finalized explicit
business allocation to actual business workspaces; mixed also needs a personal
part. Invalid sum/currency/sign/target or stale state rolls back the entire review
and allocation change. No tax/economic/category field is copied or reconfirmed.

Latest confirmed purpose is protected; rejecting a suggestion records history
without replacing it. An intervening legacy manual classification creates an
explicit conflict, including repeated whole-record reviews with new manual IDs.
Source/allocation changes require re-review. Old decisions remain pinned. A new
purpose decision cannot reconfirm an old economic or tax decision on a new bank
revision. A current rejection can acknowledge a hint while purpose stays unknown;
it does not create a confirmed purpose. History is limit1–100, offset0–10000.
The Owner-only local review queue uses the same bounded100-record source window,
returns current needs_review assessments with source IDs and explicit incomplete
state, and removes an item only when current feedback resolves it. This window
does not claim global queue exhaustion; P1-20 owns public pagination/UI.

Pure rule version `attribution-v1` flags business purpose on personal usage,
personal purpose on business usage and uncertain category/usage discrepancies.
Software/equipment/professional-services/office/marketing on personal usage and
groceries/entertainment on business usage are review hints only. No merchant text
matching, confidence score, ownership change, deductible-expense conclusion or
automatic overwrite. Account usage and business purpose remain separate.

## Transfer candidate window

An explicit set of independently authorized source workspaces yields up to100
current canonical transactions, newest bank date then UUID. The extra row marks
`incomplete`; no absence/exhaustion/completeness claim. Reads use local PostgreSQL,
with zero provider/enrichment submission. Pure generation considers distinct
accounts with exact opposite nonzero amounts, identical currency/exponent and
dates within3 calendar days. It preserves ambiguous multiple matches; there is
no greedy pairing, FX, fee approximation or identity merge.

Current manually confirmed transfer/repayment/owner-related evidence can produce
a one-sided candidate with `right=None` and `counterparty_not_observed`. This is
qualified by the visible bounded window; no counterparty transaction is invented.
An Owner may confirm/reject the candidate with both exact input tokens and a
candidate revision. Duplicate keys replay once; concurrent/stale changes conflict.
Changed inputs retain old review history as `needs_review`, even if the pair no
longer qualifies. A stale nonqualifying pair cannot be reconfirmed; explicit
rejection remains possible. Candidate count is finite within the100-record window.

Confirmation records Owner-reviewed relationship evidence only. It never changes
bank IDs/facts, source choice, economic type, purpose, allocation or reporting totals.
Phase2 owns full matching and reporting-scope treatment. Do not exclude an
unconfirmed candidate or count a transfer as income by default. Reconciliation
cannot silently hide purpose/transfer/projection history on a shadow record.

## Separate limited disclosure grant

Attribution itself grants nothing. An explicit Owner action for both source and
target creates one grant to one existing same-tenant business Accountant member.
No invitation, role-changing API, general source sharing, profile token or admin
bypass. Fixtures enroll fictional memberships through maintenance solely to verify
the actual non-bypass recipient seam; product enrollment remains unavailable.

Eligibility requires posted negative bank facts, a current independent manually
confirmed `expense`, a current confirmed business/mixed purpose and finalized
business allocation. Economic expense does not mean tax deductibility. The granted
sum is only the signed business portion for the selected business, using exact
minor units and original currency. No implicit grant after reviewing/allocating.

Recipient fields are exactly `id`, `business_id`, `amount_minor`, `currency`,
`currency_exponent`, `date`, `merchant`, `purpose=business`. The projection ID is
opaque and distinct from the source transaction. No source amount/personal remainder,
bank/account/Profile ID, balance, account name, unrelated activity/counts, tags,
category, personal notes or supporting files. SQL constructs this allowlist; a
caller cannot choose additional fields. Direct source/table/private-helper access
remains denied. Lists paginate only visible projections, with no hidden total or
source lookup/filter. Direct unauthorized/unknown IDs share the same denial.

Grant pins the input digest, source consent ID/revision, tenant version, both
active tenant-member versions and exact business-membership ID/disclosure version.
Workspace memberships gain a monotonic disclosure generation on changes, so a role
loss/return cannot resurrect an old grant. Private read rechecks and locks all
authority plus current canonical source/token. Any source/allocation/purpose or
legacy classification revision change invalidates the old snapshot. Revoke/regrant
of consent or membership cannot refresh captured proof. A new explicit grant/key
is needed. Owner revocation is independently idempotent and remains possible after
source-consent withdrawal; it does not disconnect or erase the original account.

The narrow SECURITY DEFINER reader checks recipient and grant before deriving
anything from private rows; it never expands financial RLS. Grant/revoke/read use
the same reconciliation lock and current row/consent/membership share locks, so
revocation completes after earlier authorized reads or denies later ones. All five
new tables have forced RLS, append-only updates and no app direct DML/SELECT. Grant
and read also require the existing DB guard's `data_mode=synthetic`.

## Lifecycle, verification and handoff

Reviews/grants/revocations are private financial derivatives. Do not log snapshots,
merchant, source tokens/IDs or recipient metadata. Existing purposes are reused;
no new legal right/retention duration is accepted. P1-21 must include all records
and membership generations in scoped export/ordered erasure/restore suppression.
Source-version cascades preserve existing authorized owned synthetic reset; no
runtime DELETE/erasure promise. No production disclosure is enabled.

A sparse private attribution_source_versions parent holds only actually referenced
bank-version keys. All derivatives reference it through exact tenant/workspace/
transaction/revision FKs, and it references the immutable bank version. Indexed
children preserve transitive lineage/cascade integrity while reducing FK action
fanout for large unreviewed synthetic histories. No constraint/timeout is disabled.

Preserve all24 predecessors;0025 appends the schema. Downgrade is unsupported:
revert callers or forward-fix with retained history and verified isolated recovery.
Never delete manual receipts to permit reconciliation. P1-18/19/20 consume the
qualified internal contracts without network on history reads. P1-21/22/25/26 retain
privacy/usage/integrated/phase checks. HIST-01–07 remain proposals, not new task IDs,
hard edges, provider capability claims or new scope approval.

The stored projection is an immutable permission-bound derivative, never a second
authoritative bank store. Later business analytics must not add its allocated
amount to the original transaction again or reuse Owner-wide totals for a recipient.
P1-18 events should carry opaque scoped references rather than financial payloads;
consumers/caches/exports must recheck current grants and generations. Business
recipient cache scope must include tenant, actor and grant authority, not only the
business workspace. Broader analytics/disclosure/export remains separately planned.
