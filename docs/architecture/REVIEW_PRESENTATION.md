# Review presentation and current decision contracts

P2-19 extends the existing `/review` surface in both CLASSIC and MODERN. One
financial component tree uses the canonical Phase1/Phase2 writers and exact Money;
the presentation preference never changes authorization or financial semantics.
See [task evidence](../implementation/phase-02/reports/P2-19_REPORT.md),
[analytics API](ANALYTICS_API.md), [planning](PLANNING_INPUTS.md), and
[presentation switching](PRESENTATION_CONTRACT.md).

## Scope and navigation

Section links jump to Transactions, Relationships, Recurring patterns and
Commitments. Forms remain mounted within the same context instead of losing
drafts during section navigation. Transaction classification/allocation review
keeps FinancialBrowser/TransactionInspector and follows the global authorized
selection. The other three sections require one explicitly selected Owner
workspace; Unified does not combine rights, ownership or currencies. A limited
business recipient receives no source review controls and can open only its
separate granted-business view.

The evidence window uses explicit date-only bounds with an exclusive end and
one selected currency. Relationship and recurrence lists are bounded server
windows with preserved cursors; an empty window is not complete source history.
Currency-filtered stored recurrence windows may omit known other-currency rows
while retaining their continuation. A minimal incompatible row has no invented
merchant, amount or currency. The existing source-quality panel remains available.

## Economic relationships

Five additive POST operations under `/api/v1/analytics/owner/relationships` reuse
the approved economic lifecycle: `page`, `read`, `prepare`, `propose`, `review`.
Closed request/response models are generated into the ordinary typed client.
Every operation uses the existing BFF/session-generation/selected-tenant/CSRF
and Owner operation; both source endpoints must satisfy the selected current
account, period, currency and pending policy. Source/consent failure is denied,
never treated as an empty list or caught as a harmless filter mismatch.

Only the existing minimized RelationshipView is returned, with scope and authority
revisions. Internal raw snapshots remain server-side. Prepare supplies the exact
current evidence digest; propose creates a review candidate. Only explicit
verified provider linkage could permit automatic confirmation under ADR-025;
this adapter establishes no such provider capability and adds no auto-confirm
operation. Equal amount, date or merchant is not proof. Repeating an idempotent
proposal can return an existing protected confirmed or rejected decision and must
not silently relabel it as a fresh candidate.

Review submits the stored decision revision, current evidence digest, explicit
currency and positive matched minor-unit string with one request ID
and explicit confirmation. The existing server validates refund capacity and
source revisions atomically. User decisions never rewrite bank facts. Source
correction invalidates/revalidates the interpretation, and rejected candidates
remain protected until material evidence changes.

## Recurring patterns

Existing page/read/history/refresh/review APIs use `account_activity`, not the
relationship query's cash-movement basis. Display observed cadence, evidence,
source revisions, next expected date range, warnings and history separately from
an explicitly confirmed series. No statistical confidence percentage is invented.
An explicit local refresh evaluates already stored authorized data; it does not
fetch a provider or activate a worker.

Stored candidates can carry `captured_requires_refresh`, including in a refresh
response. The interface retains the explicitly refreshed item bound to its ID,
decision revision, evidence and current authority; a later captured read is not
promoted to fresh by dropping the label. Confirmation needs compatible refreshed
evidence and another matching current read before the CAS write. The approved
service permits explicit pause, dismiss and end decisions through current CAS
even when candidate evidence is incompatible. Unknown-currency override inputs
are preserved but disabled rather than relabeled with the selected currency.
Series confirmation does not create an occurrence or payment.

## Commitments and payment links

Reuse current Owner plan inventory, plan read and reporting calendar. Missing
trusted server calendar is unavailable, not an empty list. Show raw local records
and the server's prepared calendar qualifications, separate expected income,
unknown amount/date, incomplete coverage, matched-pending and settled states.
The displayed list follows the server's prepared calendar order and presentation
states, including overdue/unmatched. Stored records omitted from the server
calendar are marked as not upcoming without inventing the reason for omission
(dismissal and a date outside the horizon are distinct). No client total,
cash-reflection inference or duplicate planning engine is added.

Manual or confirmed-series occurrences use explicit account, kind, positive exact
amount range or unknown, date range or unknown, and confirmed/dismissed status.
Amounts stay within the accepted signed64 storage bound and one plan currency.
The existing occurrence writer supplies identity, current evidence, expected
revision, request ID and explicit confirmation. Editing a linked record removes
its payment link under the existing contract; the interface explains this before
confirmation. Missing plan inputs are repaired through the existing Future editor.

Payment review offers a paginated authorized stored-transaction picker; similarity
never selects a match automatically. Submit one explicit transaction identity and
its current source revision, or explicit unlink. The server revalidates account,
amount/date/direction and source status, serializes duplicate pending/posted and
manual races, and determines cash reflection. Pending is not settled and an
unverified reflected cash movement cannot be deducted a second time by the UI.
No external notification, payment, source mutation or tax-deductibility claim.

## Invalidation, drafts and accessibility

All asynchronous delivery checks current semantic context, revision and access;
the common Review fence includes legacy transactions, their inspector and source
quality as well as the new consumers. Denied child proof clears the whole current
Review context immediately. Old successful records cannot
reappear during denied recovery. Masking aborts pending operations and leaves
their outcome unconfirmed. Failed/conflicting/uncertain writes keep the draft and
require a fresh read before another submission; no automatic write replay.
Presentation switching uses the existing Save/Discard/Cancel contract.

Confirmed current decisions, including legacy category/purpose/allocation writes,
emit a local `fincopilot:review-changed` event carrying
only tenant/workspace IDs. Sibling review forms retain their inputs with stale
proof disabled until reload; the commitment calendar rereads current records.
Today/Future/Understand use their existing fresh-read lifecycle when opened. This
browser invalidation is not a worker consumer or completion of P2-21.

Named fields, explicit confirmations, keyboard section links, focusable named
transaction-table scroll regions and exact text alternatives are shared between
modes. Responsive/CSS200 evidence and actual rendered checks belong to the report;
fixture previews do not prove native Safari, provider support or live access.

## Data, recovery and handoff

No new tables, roles, financial rights, retention or stored source data. The45
pre-existing sealed migration bodies remain unchanged. Additive p219_0044 adds
only `app.contribution_batch_inputs`: up to25 output IDs per statement with the
same complete selected window of up to100 IDs for relationship eligibility.
The current P2-38 caller uses at most 10 output IDs per statement following an
observed cashflow deadline failure; the SQL maximum and full-window contract
remain unchanged. No timeout or rendering assertion is relaxed.
The original source/proof functions, exact evaluation and common transaction
remain authoritative; partial results never escape a failed later batch. Owner,
consent, tenant, account, period, currency and canonical-source guards apply to
the full selection. Existing transaction locks fence concurrent revocation;
SQL deadlines are unchanged. The app role can execute only the guarded entry
point; PUBLIC/worker and direct private-table access remain denied.

Roll back the additive adapter/client/UI and Python caller together; only then
downgrade p219_0044 to p216_0043 to drop its new read helper. It removes no source,
derived decision or other data and needs no backfill. Reapply the migration before
restoring the new caller. Clean/upgrade/protected-restore evidence belongs to the
task report, along with the failed OIDC attempt that motivated this repair.
P2-21 owns later distributed event/invalidation work; broad phase parity, provider
activation, performance/load evidence and independent Phase2 closure remain their
separately authorized tasks. Source completion does not publish an application.
