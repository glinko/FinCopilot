# P2-40 — Published tenant entry implementation

Status: completed. Closure: implementer_verified under
[STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md), within the approved
L0/L1 published-brand scope. Tested revision:
`659a20102964530f1c8667583b7e6e99a927a96f` (schema p241_0057).
Later intermediate pending descriptions below are historical evidence.
Authorized nearest-plan batch:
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

## Actual later CI and remaining presentation-specific native check

At9ea8889, [CI64](https://github.com/glinko/FinCopilot/actions/runs/49384514735)
passes quality (2687Python units,600web tests,229typed sources) and the complete
hosted identity/browser job, including the exact ten PUBLIC_BRAND proof fields
and57preview browser tests. Restricted PostgreSQL/worker was still running at
this checkpoint; security is failed at0Critical/64High, unchanged threshold.
These are source-bound results, not an overall green CI or task closure.

Independent source/evidence review found one narrow remaining TR-18 proof:
the old branded carrier ran before the actor saved a presentation choice. The
new carrier exercises saved CLASSIC and MODERN through genuine stale callback,
accessible error, fresh continuation and explicit tenant/Today destination,
checking ordinary mode-specific navigation and the same principal/preference
revision. Anonymous callback errors reveal no user's preference; persistence is
checked through that actor's still-authenticated original session. Actual prior
choice (including null) and rollout availability are restored with fresh CAS;
revisions are never rolled back. Existing later principal/CSRF/stale-CAS tests now
use their actual starting revision.17focused/22combined Node tests, lint/format
and syntax pass locally. New saved_presentation_preserved native proof remains
pending; no extra approval gate or P2-41 dependency is introduced.

The same9ea8889 run subsequently completed restricted PostgreSQL/worker
successfully:865passed/81strictly enumerated broker-only skips in the DB profile,
946passed/zero skips with the real broker, plus golden/clean/recovery/privacy
restore and stopped-DB checks. Protected nonempty0006→p241_0057 restore preserves
IDs/history/exact currencies/RLS/ACL; full management/membership/presentation
restore checks pass. The9current P2-40 SQL cases execute in both complete
collections; their source has not changed since9ea8889. Overall CI stays failed
on the unchanged security gate. The new branded-mode browser extension still
needs its own current-source native run before P2-40 closure.

At659a201, [the next hosted browser job](https://github.com/glinko/FinCopilot/actions/runs/49392385561)
passed the complete identity/financial/privacy baseline and57preview tests.
PUBLIC_BRAND now includes all11true fields, including the actual saved
CLASSIC/MODERN error/continuation/destination check. Quality also passes; the
full DB/worker job was still running when recorded and the security gate remains
separately failed. The same source's focused local-Linux entry run passes all35
SQL cases/zero skips in19.81s, strict source-bound XML/export verification,
stopped-DB readiness/liveness and exact owned-resource cleanup. Its private
receipt was re-read and verified against the clean659a201 checkout. These
current facts supersede earlier collected-only or pending browser statements;
task closure is not yet recorded in this paragraph.

## Verified L0/L1 closure — 2026-12-14

The completed [source-bound CI run](https://github.com/glinko/FinCopilot/actions/runs/49392385561) passes quality (2795 Python tests,600 frontend tests and production build), full restricted PostgreSQL/worker and hosted identity/browser. Full DB collection:865passed/81 strictly enumerated broker-only skips; real RabbitMQ worker collection:946passed/zero skips. Clean, golden, recovery, protected nonempty0006→p241_0057 upgrade/restore, privacy/management/membership/presentation restore and stopped-DB readiness503/liveness200 pass. The focused same-source Linux entry receipt independently passes35cases/zero skips, export/source verification and exact cleanup.

| Assigned criterion | Current evidence |
|---|---|
| TR-01/TR-02/TA-08/TA-09 | Two actual distinct public publications, immutable owned asset, closed allowlist and hostile-input/private-draft SQL/API/browser checks; no private directory or automatic joining. |
| TR-11 | Encrypted one-use intent and current publication/lifecycle revalidation; actual changed-publication callback rejection and SQL head-lock races. |
| TR-18 | All11 PUBLIC_BRAND proof fields true, including saved CLASSIC/MODERN through genuine error/continuation/authorized destination; contrast/accessibility and responsive preview57cases pass. |
| TA-16 | Genuine upstream Origin/CSRF/session-generation browser denials; revoked capability, replay and concurrent CAS SQL cases. |
| TR-20 | Closed minimized receipts, owned private capture/log verification and cleanup; no external delivery/provider-authentication claim. |

No current-task decision remains. P2-41/P2-42 and full P2-49 completion are independent and are not claimed here. The inherited security image job still fails the unchanged High threshold (64High in the recorded scan); overall CI is failed and this closure is no waiver. Shared issuer adoption, permanent portal deployment, load tests and independent Phase2 acceptance remain outside this closure. Documentation impact: public-brand contracts/runbook, API/client, task report and manifest are synchronized; current rolling-wave proposals remain planning only.
