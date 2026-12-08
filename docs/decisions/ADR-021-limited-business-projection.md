# ADR-021 — Explicit limited business expense disclosure

Status: accepted maintainer decision,2026-12-07. Actual answer to the bounded
Sandbox proposal: «Да, реализовать ограниченную проекцию». Baseline2e1b333.
This approves the scoped internal Sandbox implementation, not deployment, new
consent policy, enrollment or real-data use.
It resolves the open disclosure part of P1-DEC-04, separately from accepted ADR-020.

## Accepted bounded Sandbox contract

Delivery-boundary addendum: accepted [ADR-022](ADR-022-business-projection-read-surface.md)
supplements the original internal-only scope with P1-20 read/list API/UI for
existing synthetic grants. The original decision below remains historical;
financial/field/consent/source/membership restrictions are unchanged. No new
grant/revoke/enrollment writer or real-data rights are authorized.

Implement an internal synthetic-only service, without HTTP/UI, invitations, role
administration, bank/provider activation, production processing or export endpoints.
Retain current source RLS/Owner-only financial APIs without widening their policies.
An Accountant membership alone grants no source or projection access.

An active Owner independently authorized for both the source and target business
may explicitly issue a grant for one confirmed business allocation, to one existing
active same-tenant business Accountant membership. The grant is a separate action
from attribution/confirmation and requires current financial_data consent. No
implicit grant, cross-tenant link, copied source permission or administrative bypass.

The recipient sees only: opaque projection ID, target business workspace ID,
allocated signed minor amount/currency/exponent, transaction date, merchant and
the confirmed business purpose. Do not expose original transaction/account/Profile
IDs, full source amount, personal remainder, other allocations, category/tags,
account name/balance, unrelated records/counts or free-text personal notes. There
are no supporting files in P1-17. No deductibility or reimbursement claim.

Keep a version-bound grant and immutable receipt/revocation history. Pin source,
allocation, purpose review and source-consent revisions, grantor/recipient active
tenant generations and the exact business-membership identity. Source/attribution/
purpose changes invalidate reads; explicit new Owner grant is needed to share a
new snapshot. Revoke independently of source-account access. Loss of membership,
consent or tenant authority denies reads; revoke/regrant must not revive old grants.
Use locked authorization and fail-closed direct/list reads returning only visible
projections, with no global hidden count/search/source lookup. Test atomic races.

The new fixed SECURITY DEFINER seam is the only narrowly allowed derivation from
private source rows; no direct table DML/SELECT or generic query capability. All
grant/decision tables use forced RLS and same-tenant compound references. No new
accountant mutation, automatic review precedence or role-enrollment seam.

Reuse existing financial-derived purposes; no new legal rights or retention period.
P1-21 must include grants, snapshots and revocations in export/erase/restore
suppression. Actual enrollment, UI, broader roles and real-data disclosure stay
separately gated. Tests use migration-owned synthetic memberships, not a privileged
product bypass. If declined, keep disclosure disabled and record this acceptance
scope change explicitly rather than claiming F1-033's positive path was implemented.
