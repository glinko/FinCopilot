# Current economic contributions — P2-06

Internal `fincopilot_api.economic_contributions` consumes the existing canonical
source store, protected P1 classification/purpose/allocation and current P204
relationship evidence. There is no source writer, second financial store, HTTP,
UI, provider call, automatic match confirmation, role or consent expansion.

## Meaning and conservation

Pure EconomicRecord carries actual Posting, current CategoryProjection,
Attribution and actual allocation entries/revisions/state. evaluate returns signed
exact Money parts: expense, income, refund, financing, transfer, unresolved,
pending or removed. Parts sum exactly to the original signed amount and currency.
No sign, merchant, account usage or category alone proves economic meaning.
Current manually confirmed supported types recognize the whole amount once;
confirmed matching portions do not add a second copy. Wrong directions, true
current protected meaning conflicts and unsupported owner/reimbursement treatment
remain unresolved. Candidate/rejected/stale links cannot erase an independently
valid current manual decision. Invalid overconsumed current proof is rejected.

A positive posted refund contributes in its own source period. Its original
negative purchase remains unchanged; confirmed refund portions may establish
only the supported purchase expense/refund portion, with remaining money visibly
unresolved. Several refunds are capacity-checked by the existing atomic P204
review; no overmatching, historical rewrite, implicit netting or second purchase.
Manual expense/refund already confirms the whole source once. Reversals are not
automatically purchase refunds. No original category, purpose or merchant is
inherited onto a return. Refunds can exceed current category spending.

Current supported financing is separate from income and spending in either
direction. A paired partial decision establishes only its matched portion when
both reporting IDs are selected; remainder unresolved. One-sided financing needs
the existing current manual type and does not fabricate a loan counterpart.
Interest/fees are expense only with independent valid expense meaning. P205
settlement primitives retain literal eligible cash and do not erase a genuine
card purchase. Hidden/unrequested settlement legs never cancel selected cash.

## Current source boundary

`contributions(context, OwnerSelection, ids=None)` revalidates current Owner,
tenant, consent, canonical accounts and selected workspaces/currency/period.
Explicit unique IDs are bounded1..100; None scans at most four current25-header
Owner windows with actual continuation/truncated flag. Empty/filtered pages never
prove bank completeness. Pending is included only when selected; removed and
canonical superseded entries never become economic spending.

Each source has at most100 relationship headers under the existing P204 capacity.
Fixed private0037 helpers filter BOTH endpoints by currently selected canonical
accounts/workspaces/currency before returning a header, proof, count or revision.
Only existing selected relationship references may supply out-of-period original
refund proof. Such proof is never a contribution/report/drill-down row and grants
no access. Settlement links retain P205 requested/current-period boundaries.
Current source/decision/allocation/proof changes alter the scoped revision.

`RefundPolicy(version,max_days)` explicitly bounds0..3660calendar days, not an
adopted commercial matching/freshness SLA. `refund_candidates` uses indexed current
posted negative originals preceding the positive return, same exact currency,
capable amount and selected authority. UUID keyset pages scan25plus a sentinel;
last SCANNED cursor survives omitted current rejected/confirmed pairs. Exhaustion
is only a local window. `propose_refund` rechecks exact evidence and matched Money,
then reuses P204 idempotency; confirmation is a separate explicit Owner review.
No verified provider economic-link issuer exists, so automatic eligibility false.

## Persistence, recovery and privacy

0037 adds only refund index/fixed SECURITY DEFINER helpers with explicit safe
search_path. Private contribution_source is not executable by app or PUBLIC;
protected entry points repeat transfer/currentOwner guards. Optional worker role
gets no new access and need not exist for clean bootstrap. Existing tenant mutex
precedes source/authority locks; reports are observations, never reusable grants.

All36 earlier migrations remain immutable. Downgrade removes only0037 objects;
existing durable P204 review history/privacy export/erase/restore suppression is
unchanged. No new retention duration, cache, queued financial payload or external
flow. Ephemeral financial results stay out of logs and metric labels. Current
source-bound tests and limits belong to [P2-06 report](../implementation/phase-02/reports/P2-06_REPORT.md).
