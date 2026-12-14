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


## Actual CI61 transport failure and isolated reproduction

After the migration fix, CI61 reached real published-brand write-guard cases but
failed before their completion. Source9e95ca7 retained the existing proxy's blanket
CONNECT denial. Installed Playwright1.65.2 inherits the browser launch proxy for
its APIRequest context and uses HttpsProxyAgent/CONNECT even for these HTTP test
origins. Page fetches use absolute HTTP requests, so their preceding200 diagnostic
was stale and did not identify the failing negative APIRequest status.

A bounded two-loopback-server Chromium/APIRequest experiment with no credentials
confirmed the distinction: page navigation passed; rejected CONNECT returned a
proxy403 and reached no upstream POST. With an exact-target CONNECT tunnel, the
same request reached the upstream and preserved the intended Origin/cookie and
upstream403. Therefore the earlier two expected403 checks could have been proxy
false positives, while the stale-generation409 assertion failed on proxy403.
No backend guard is relaxed or declared passed. A fixed canonical-target-only
proxy repair and actual native guard rerun are required; no generic relay or
external destination is authorized.


The repair now attaches only exact localhost13000/18080 CONNECT authorities to
the trusted fixture's distinct nonreserved127.0.0.1 random HTTP ports. It has
32pair,3second-connect,10second-idle and64KiB-head bounds and an explicit disposer
before proxy close. No generic relay, DNS target or security-header rewriting is
introduced. Actual local APIRequest/upstream transport tests and a separate
Chromium smoke confirm genuine upstream403/409 and unchanged Origin/cookie/
generation. Root combined current carrier-contract run45passed1.83s; ESLint,
Prettier and repository syntax/hygiene pass. Real application write-guard and
full hosted regression must still rerun at the repaired source.
