# P2-40 — Published tenant entry implementation

Status: in_progress. Closure: not claimed. Authorized nearest-plan batch:
[coordination](CONTINUATION_BATCH_2026-12-14.md). Base71eefd0, branch
`codex/p2-25-plaid-integration`; exact implemented revision will be attached to
source-bound checks/PR metadata after the candidate is frozen. Phase2/P2-52 remains
independent; load tests remain deferred.

## Reconciliation and scope

Reuse accepted tenant lifecycle, separate platform-management capability, BFF
state/nonce/PKCE, encrypted300-second records, session generation, CSRF, exact
canonical origins and global presentation preference. A minimal publication
kernel is a compatible prerequisite subset of P2-49; it does not complete P2-49.
Protected drafts/settings remain private. Migration0056 is additive; no existing
migration is changed. No runtime publication, shared issuer or release is enabled.

## Implementation

Published immutable revision/head/CAS receipts, exact configuration_publish
capability and restricted public projection are separate from membership. Both
public/auth SQL reads lock the exact observed head and tenant; old idempotency
receipts cannot resurrect an unpublished head. Closed registration still permits
existing-member login. Only the existing verified username method is available;
email remains compatibility-unverified, phone/social not configured.

Server-resolved slug/tenant/lifecycle/publication/policy/method/purpose are stored
only in encrypted, browser-bound one-use authentication intent. Callback and
protected continuation revalidate current policy. No branded callback auto-joins
or selects a tenant. `/api/auth/entry` reports only the current public brand,
actual verified membership if any, fresh signed contact-verification availability
and current session generation. Cached principal email is not contact proof.

New branded login/register/verify/reset/error pages provide fixed provider/retry
paths and truthful unavailable states. External Keycloak screens retain their own
identity. Brand colors/URLs/assets are validated; immutable platform-owned
`/brand/orbit-v1.svg` is included in the runtime image. Terms/privacy/help are real
preview pages. Existing global login and CLASSIC/MODERN preferences remain.

## Validation

Actual Windows focused public-brand/contracts/route guard checks were executed
by the implementation agents; root encrypted-intent/callback tests10pass. Initial
combined identity+public-brand units79pass. Public brand UI+unchanged login and
Quiltt wrapper focused tests48pass; actual two-hash SDK smoke is a separate P2-25
result. SQL tests are collected, not executed yet. Native browser carrier is
prepared with a single fixed nonce-owned publication operator seam, two real
publications, mobile public screenshots, callback race and write-guard cases.
No native SQL/browser pass or completed step is claimed at this checkpoint.
Full current regression/type/generated/lint outcomes are recorded in the batch
report after execution; earlier mixed-source receipts are not relabeled.

## Documentation impact and handoff

Update access-control/threat-model and enrollment runbook for the public/private
boundary; actual OpenAPI/client generated from the candidate. P2-41 uses the
private bound intent, explicit verified-contact join and same policy checks.
P2-42 still needs genuine issuer credential/contact lifecycle and all-old-session
proof; a verify/reset page is not proof of that backend capability. Required
restricted SQL, actual browser/visual checks, migration clean/upgrade evidence,
full financial/privacy regression and final report remain pending. Rollback before
any publication is removal of the optional entry surface; applied migration/data
should use reviewed forward-fix rather than deleting immutable receipt history.
