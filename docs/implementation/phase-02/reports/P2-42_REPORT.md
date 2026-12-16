# P2-42 — Email/password and captured recovery continuation

Status: **completed, maintainer_accepted** for isolated synthetic email L0/L1.
The maintainer explicitly accepted P2-42 after the implementer closure at
`2ea4d55`. This acceptance does not extend to the shared portal or Phase 2.
See [native evidence and closure](#native-contact-continuity-and-recovery-after-issuer-restart)
at aa52421 and df5837d. Earlier entries below retain their historical status.
Authority: nearest-plan batch and accepted ADR-026/029. Base71eefd0, integration
branch `codex/p2-25-plaid-integration`. Synthetic isolated fixtures only; shared
review issuer, external SMTP/SMS and real delivery remain outside this change.

## Actual baseline and compatible adaptation

Owned installed Keycloak26.8.2 catalog confirms normal email/reset handlers and
legacy username compatibility. P2-39 proves email contact verification, not full
password signup/reset/contact change. Current shared/review reset is disabled.
Official pinned RegistrationPassword implementation defers initial password entry
until after genuine email verification when verifyEmail is true; a missing password
on the initial registration form alone is not evidence of a broken flow.

Prepared opt-in `verify-tenant-identity.py --email-lifecycle` uses only the owned
capture fixture, normal issuer forms/action verification and fresh normal OIDC
password login. It tests signup, verification, actual post-verification password
form, captured native reset, fresh new-password login, old-password rejection,
replay and stable issuer/subject/local UUID with zero implicit membership. Default
P2-39 path remains distinct. Private trusted capture-purpose transitions preserve
aggregate budgets, actor/run/contact/browser bounds and tombstones while revoking
old captured content; they do not create a public inbox or bypass a verifier.

Local agent results:283Python cases,18Node cases, MyPy/Ruff pass. Actual native
execution has not run. Its closed receipt explicitly leaves contact_change,
all_old_sessions and enrollment pending; password submission/action query hints
are never accepted as proof of password change or session revocation.

## Remaining concrete security gap

Current BFF validates bounded signed access tokens and local token revocation;
logout revokes only that session/token. Native issuer password action makes logout
of other SSO sessions conditional on submitted logout-sessions, and excludes the
current SSO. Thus current code does not establish mandatory invalidation of every
old BFF cookie/bearer after reset/contact change. Do not enable or claim complete
recovery on this basis. A maintained issuer-enforced change/revocation mechanism
and current BFF verification require a concrete compatible design and real
multi-session/negative/lost-callback proof. Workflows is supported in26.8.2,
but its pinned event/step catalog lacks the required credential mutation/logout
combination. Maintainer approved ADR-031 option A for the isolated synthetic
stand only on2026-12-14; implementation and native proof remain pending.

References: pinned [UpdatePassword](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/authentication/requiredactions/UpdatePassword.java),
[AuthenticatorUtil](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/authentication/AuthenticatorUtil.java),
[RegistrationPassword](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/authentication/forms/RegistrationPassword.java).
Contact proof must use fresh `auth_identity.email`; cached Principal.email is not
fresh verification. Independent recovery, no contact-based identity merging and
financial/source rights remain unchanged.

## Documentation and handoff

Keep capture-only/L0/L1 versus real delivery evidence distinct. Native probe,
contact-change/security notices, enforced all-old-session design and tests,
generated routes actually added, upgrade/restore and full regression remain open.
No new0058 migration is required by the current capture carrier, and none is
invented. Phase2/P2-52 and load-test deferral are unchanged.


## ADR-031 isolated option A candidate and actual compiler evidence

Maintainer explicitly approved option A on2026-12-14 for the isolated stand only.
New pinned issuer SPI plus default-off development-only API introspection are
implemented candidates. Every enabled cookie/human bearer access retains signed
claim validation and performs an uncached fixed-endpoint issuer check. Protected
browser transactions repeat it before entry and commit; inactive authority gives
401 and unavailable/malformed/oversized/redirected authority gives503, with no
offline fallback. Total POST/read budget is2seconds and reply cap16384bytes;
strict JSON rejects duplicate and non-finite values. The ordinary confidential
client is an explicit audience in the owned realm; no administrator credential,
shared realm, default image or permanent portal was changed.

Actual Linux command at source383fd0fcf101e6368d82c2d4d30e72994e973489:
`sudo -n docker --host unix:///var/run/docker.sock build --platform linux/amd64 --file infrastructure/keycloak-revocation/Dockerfile --tag fincopilot-keycloak-revocation-test:dev .`
Exit0. Its pinned JDK compiled production and test Java against the exact26.8.2
issuer jars and executed assertion driver before packaging. This verifies
compilation/proxy contracts, not actual issuer transaction/cache/session races.
No default or live tag was modified.

Current Windows focused root run:179passed12.44s covers public-brand, explicit
admission, branded auth and strict online-authorization transport. A separate
root run110passed/32subtests1.83s covers current lifecycle receipts, private
bearer/capture operators, cleanup transport and issuer artifact checks. MyPy
`--platform linux` passes all229source files; Windows-native MyPy also reports
existing POSIX-only API availability and is not represented as a Linux failure.

The owned browser carrier now tests two different native SSO/BFF sessions and
saved distinct bearer credentials, unchecked logout, dropped or unissued final
callback, fresh new-password login, old-password/old-SSO denial and an unrelated
subject control. Old bearer credentials must retain more than30seconds validity
after the check, so normal expiry cannot count as revocation. These carrier
scenarios have not yet run natively. Contact replacement, complete abuse/failure,
rollback, concurrent refresh/login, offline/restart, runtime readiness failure and
complete privacy notices remain pending; a passing subset cannot close P2-42.


## Integrated8d535e0 actual validation (failed native run retained)

Full local web `node node_modules/vitest/vitest.mjs run --pool=threads` passed
51files/591tests in292.03s, exit0. Local system Node22.22.2 differs from the pinned
24.22.3 toolchain; this local result is not substituted for pinned native CI.
The earlier default-fork local run was stopped by exact owned process identity
after no progress; no passing result is claimed for that interrupted run.

[CI60](https://github.com/glinko/FinCopilot/actions/runs/49371520486) at8d535e0
passed the complete pinned Python/web quality job (2653Python units and591web
tests), including types,
generated contracts and production build. SQL and hosted-browser jobs both
failed before meaningful new scenario execution: the two new0057 JSON document
literals contained `"version":1`, interpreted by SQLAlchemy text compilation as
an unprovided bind named1. This is a migration execution defect, not a database
capacity or authorization timeout. Its compatible whitespace-only literal fix
and a real text-compilation no-bind regression are prepared separately. The
security/aggregate gates remain failed; no threshold change or waiver.

The isolated VM candidate at the same source independently reproduced migration
startup failure before Keycloak/API/capture started. PG/Redis were healthy; no
external Profile, SMTP/capture or old-session scenario started. The owned
resources were removed, shared issuer/users/DB/runtime unchanged. Therefore this
run supplies failure/cleanup evidence only, not an ADR-031 revocation pass.


## Follow-up candidate: contact carrier and compatibility oracles

Added a private current-contact probe grounded in real Sessions/Fernet,
locked_session and fresh signed OIDC contact, with exact run/actor/known recipient
binding and12-call lifetime budget. It returns only booleans/counts; no browser
email, cached Principal or capture receipt supplies verification. Meaningful local
helper execution tests use the actual session constructor/lock and mocked SQL/
network transport, catching the original argument-order/package wiring and
missing private OIDC state defects.44focused helper cases passed before this
integration; no real contact mutation is claimed.

The contact browser carrier performs native UPDATE_EMAIL with explicit fresh
password authentication, new-address captured verifier, tamper/replay negatives,
old-cookie/bearer/SSO denial, stable username and new-address login, unrelated
actor control and immutable identity checks. Old-address notice remains explicitly
not_observed or captured_unclassified; neither is external/semantic delivery
proof. Its closed subset keeps remaining CR cases pending.8contact contracts
passed; current combined21lifecycle/password/contact contracts pass. The genuine
BFF scope `openid email` is now allowed exactly in its scope parameter; extra
scopes, duplicate parameters and controls remain rejected. Other URL fields keep
their strict space/control ban.

CI61 progresses beyond migration startup but stopped at a historical finite-head
compatibility assertion (24passes before the first failure). A source audit of
0056/0057 confirms they create only8public_brand and12customer_enrollment
functions and change ACL/RLS only on their newly created objects. Nine explicit
head sets in five existing financial parity/race/roundtrip test files now include
these two reviewed heads. Original role/environment, protected function source,
OID/ACL, data and restoration checks remain unchanged.4new upgrade-scope tests
pass; this whitelist maintenance does not replace native financial regression.
Current root evidence-summary/contact/scope checks:40passed4.18s. Full new native
contact/recovery matrix and final regression remain pending.


## Owned issuer startup reproduction and realm binding correction

Full9e95ca7 isolated startup passed migration and reached a running web/API but
Keycloak exited1 without OOM; capture never started and all exact disposable
resources were removed. The original issuer log was removed during cleanup, so
its exact exception is not retrospectively asserted.

A separate resource-locked minimal reproduction used the same pinned candidate
image, an empty realm (no users/clients/credentials), H2 dev-file inside one owned
640MiB/1CPU container, no network and no published ports. It reproduced exit1:
`Value too long for column ID CHARACTER VARYING(36)` for the49-character proposed
realm ID. The exact owned container was removed and its private log retained.
Pinned26.8.2 RealmEntity also declares a36-character ID. The candidate now uses
`fc-` plus the full32hex instance nonce (35characters), with unchanged exact
realm-name/nonce-attribute fences and explicit oversized-ID rejection.11artifact
checks pass; the corrected issuer still needs its actual new build/startup and
credential/contact matrix. This is a compatibility correction inside the
approved isolated design, not a new identity or production policy.


## Repaired startup and next current-contract checks

At4f3290b the corrected issuer artifact rebuilt successfully, migration and all
owned services reached readiness. The run then stopped at the pre-capture catalog
probe, before signup/session mutation: the historical probe required reset=false
although this opt-in deliberately enables it, and the explicit new action list
omitted VERIFY_EMAIL. The compatible fixture now registers VERIFY_EMAIL and the
probe requires the exact current opt-in reset policy while keeping all other
catalog restrictions.14main-code probe tests pass with actual Settings and mocked
issuer transport. The failed native run remains failed; capture never started,
cleanup_verified=true and exact resources were removed. No verifier/revocation
pass or external delivery is inferred from successful server startup.

CI62 full restricted SQL reached246passes/1skip before the new P241 membership
insert correctly triggered the old privacy audit's missing tenant-selector denial.
The candidate fixes only the authorized private join statement's context: save
prior selector, set sealed c.tenant_id for membership insertion/audit, immediately
restore. No audit function/trigger/ACL is weakened and no generic bypass is added.
Tests assert exact real user audit actor/tenant/membership targets, no duplicate
CAS/replay events, no abort events and NULL/foreign selector restoration.46local
unit checks pass;26SQL cases are collected only. Standard tenant_context used for
subsequent owned-workspace provisioning remains transaction-local as before.
This repaired revision still needs actual restricted SQL and full native flows.

## Current native registration diagnostic and denial-only rollback controls

At4f8f4e2 the owned issuer catalog passed, including the exact opt-in reset
policy, and capture started. The real browser then failed during native
registration before verification/password/revocation. Capture cleanup and log
checks passed with no findings; exact disposable resources were removed. This
is failure/cleanup evidence, not a successful email or revocation flow.

The next carrier records bounded registration phases, HTTP status and known
field/control counts, never values or action URLs. It accepts exactly one native
input or button submit and verifies the actual private POST. The pinned deferred
password invariant remains unchanged.29Node contract tests pass; actual native
registration must still be rerun.

The opt-in issuer artifact adds denial-only before/after-removal fault controls
and bounded nonsecret protected server-info counters for actual CR-05 rollback
proof. A counter alone cannot prove persistence rollback.76focused Python
artifact/public-brand tests pass; the new Java source still needs native
compilation and genuine mutation/old-new-password verification. No fault control
or issuer change is installed on the permanent portal.

CI63 reached640restricted SQL passes/52skips before a public-brand negative
test expected a raw SQL error already translated by the existing management
adapter. Only its oracle is corrected to ManagementConflict; raw40001 is still
asserted within rolled-back savepoints, and distinct-request concurrent CAS
adds an exactly-one-winner check. No SQL/runtime locking or timeout is changed.
The corrected PostgreSQL cases still require actual execution.

### Native9ea8889: registration POST, then missing verification continuation

The new pinned issuer artifact compiled and started; its installed catalog and
capture startup passed. Registration reached the genuine POST and the next
captured-verification phase, then failed before password/session scenarios.
Cleanup_verified/logs_verified were true with no findings, and exact disposable
resources were removed. The earlier generic registration failure is now narrowed;
neither the exact post-submit page nor the precise mail/parser/state failure was
recorded, so no retrospective successful verification or definitive SMTP cause
is asserted.

Source reconciliation found an independently concrete fixture defect: its manual
UPDATE_PASSWORD priority30 precedes VERIFY_EMAIL50. Pinned26.8.2
[defaults](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/server-spi-private/src/main/java/org/keycloak/models/utils/DefaultRequiredActions.java)
use57 and50 respectively, and the native
[action manager](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/services/src/main/java/org/keycloak/services/managers/AuthenticationManager.java)
sorts applicable actions by priority. The owned fixture now retains that native
email-before-password order (and native UPDATE_EMAIL70), plus fixed length12
password policy only for the CR-05 rejection oracle. A real helper execution
regression checks the ordering, preservation of other realm fields and unchanged
canonical default-off file.29Python cases/11subtests pass on Windows,3POSIX-only
permission checks skip there. Actual corrected native flow remains pending.

The next integrated carrier attests the actual protected server-info SPI/version,
exact owned realm/nonce, fixed confidential BFF/audiences/no offline grants and
length12 policy before signup. Denial controls are lifecycle-only, bounded to
seven private mutation attempts plus one reserved disarm. An uncertain mutation
is not retried; finish/close remove the fault attribute and verify readback, with
failed disarm preventing successful cleanup claims. Secrets remain private.

The native CR-05 subset uses real AIA/password forms, short-password policy
rejection and both injected removal failures. Each hook needs its exact counter
delta and genuine old-password success/proposed-password rejection with stable
identity; a server error or surviving/removed old SSO alone is insufficient.
Root current focused Python211passed/3POSIXskips/11subtests and44Node contract
tests pass. These are local adapter/carrier tests, not executed rollback proof.

### Native d0e3f45 failure retained; safe fatal diagnostics and submit compatibility

The corrected fixture/catalog/capture started, then its browser process failed
without the accepted closed phase line. Capture cleanup/log checks passed with
no findings and exact resources were removed. The raw browser error was not
published or retained as a credential-bearing log; its precise cause is unknown.
No email/password/revocation success is inferred from that run.

Pinned native base/keycloak.v2 templates use input/button alternatives. Narrow
password/reset submit helpers now select exactly one genuine primary control,
exclude AIA cancellation, and attach rejection handlers immediately to their
pending request/response waits. Teardown still fails the check rather than
causing a secondary unhandled rejection before the original phase is reported.
Actual helper execution tests cover both control variants and cancellation.
This is a compatible carrier repair, not a proven retrospective d0e3f45 cause.

A separate closed fatal handler makes unhandled/uncaught browser errors exit1
with the current bounded phase/static error class, never the raw message, URL
or token. Four real subprocess tests prove fatal exit and redaction. The parent
also has a closed fallback projecting only fixed Node error enums and known
repository filenames/line numbers when failure occurs before that handler.
Nine local startup tests/11subtests pass;3POSIX cases skip on Windows. Native
registration and the full CR matrix still need the repaired-source run.

### Native805147b: verified signup prerequisites, reset preparation still failed

The repaired source reached genuine email verification, post-verification
password creation, fresh password/BFF login, two distinct native SSO/BFF cookies
and saved unexpired bearer probes200, plus an unrelated subject200. These are
asserted prerequisites on the executed control path, not a complete lifecycle
receipt. The run then failed at the coarse native-reset-preparation stage before
the carrier reported old-authority denial. The exact failing setup operation and
whether a credential mutation was submitted are not established; no successful
reset or all-old revocation is claimed. The bounded read-only issuer observer
saw no listed listener/transaction exception marker; absence is not persistence
proof. Capture cleanup/log verification passed with no findings and all exact
disposable resources were removed. Shared services and data were untouched.

Current source-bound [CI64](https://github.com/glinko/FinCopilot/actions/runs/49384514735)
at9ea8889 passes2687Python units/600web tests/229typed sources and the hosted
browser job (57preview tests). Its security scan retains0Critical/64High and a
failed gate. Restricted PostgreSQL/worker was still running when recorded; no
overall green run, final P2-42 closure or production revocation claim is made.

That9ea8889 DB/worker job subsequently passed:865DB cases/81enumerated broker
skips,946actual broker cases/zero skips, golden/clean/recovery/privacy restore,
protected nonempty0006→p241_0057 recovery with stable financial identities/exact
amounts/RLS/ACL and stopped-DB bounded readiness503. This closes the prior SQL
oracle failure at its tested source. It does not prove the still-failed owned
credential-reset/revocation flow. Security and aggregate gates remain failed.

Prepared private lease/offline carriers add no application grant or credential
engine. Two genuine same-client PKCE leases keep tokens only in private memory,
distinguish invalid_grant from issued-but-API-denied and enforce unexpired proof,
one-use code exchange and finite refresh budgets. The sequential old-refresh/
held-code carrier and separate offline_scope denial carrier have local behavior
tests only and are not yet invoked by the native reset flow. Concurrency,
restart/outage, complete notices and the full CR matrix remain explicitly open.
Root combined focused checks537passed/3Windows POSIX-skips/236subtests and101Node
contract cases pass; these local results are not added to native CI counts.

### Native659a201 reset-form observation and native SSO branch

The real run again reaches verified signup/password login/two independent
pre-change sessions, then reports reset-form count0 immediately after the real
forgot-password link. Capture/log cleanup and exact resource deletion pass.
Pinned [ResetCredentialChooseUser](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/services/src/main/java/org/keycloak/authentication/authenticators/resetcred/ResetCredentialChooseUser.java)
explicitly skips identifier choice for a valid existing issuer session;
[ResetCredentialEmail](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/services/src/main/java/org/keycloak/authentication/authenticators/resetcred/ResetCredentialEmail.java)
then sends its genuine signed recovery action. Requiring an identifier POST in
this state is an incorrect carrier assumption. The compatible candidate accepts
that native branch only after the fixed issuer page and the existing exact-actor
private captured action are verified; it records no fabricated POST/mutation.
The identifier-form branch retains exact real POST/body checks. Neither branch
can pass without the normal native password verifier and fresh credential proof.

Fresh new-password success/old-password rejection and immutable identity now
precede interpreting old-cookie denial/survival. This distinguishes rollback from
a true all-old-policy defect; response status alone remains insufficient. Saved
cookie diagnostics expose only actual integer HTTP status, never credentials or
response bodies. The repaired recovery branch still needs native execution.

Customer admission now has a separate explicit narrow invocation and closed
milestone, so recovery cannot gate technically independent P2-41 verification.
That mode marks recovery/revocation not_executed and cannot satisfy the full
P2-42 validator. Root current local checks:205Python passes/7Windows POSIX skips/
149subtests;120Node contract passes/4Linux custody skips. Syntax/repository hygiene
passes1354text files. Native Linux custody and new scoped browser runs are pending.

## Native signup/admission checkpoint and option-A ordering repair

The independent201960e customer-enrollment run returns0 with actual email verification, post-verification password setup, fresh password login and full original hosted identity baseline. It explicitly does not execute recovery/revocation. Capture cleanup/log checks pass; no shared issuer change. The full201960e email lifecycle rerun is separate and pending at this entry.

Pinned26.8.2 source review identifies a prepare-order defect in the candidate: native persistent session prepare can drain its queued transactions before the old listener's late prepare adds removals. No surviving-native-HTTP200 result is invented from that review. The compatible option-A repair queues bounded online/offline/current removals during the successful event's active transaction, initializes providers before commit, and sets native END_AFTER_REQUIRED_ACTIONS only for the matching authenticated action session. Late prepare retains exact ownership/unchanged-policy checks and pending-root cleanup. before_remove fails before event-time removal queues; after_remove remains late. Both retain rollback-only and bounded nonsecret fault counters. Java contract driver now models the earlier once-only native drain, guards staged/current/foreign authentication contexts and fault paths.14 source/artifact tests pass; actual pinned Java compilation and full native rollback/concurrency/restart matrix remain mandatory and unexecuted for this repair. No generation-store option B, shared installation or deployment is introduced.

The full201960e native rerun reaches actual forgot-password capture and submits the native reset, then fails at the existing coarse stage proving password mutation committed (lastHTTP200, fixedError/flow); exit1. This does not prove the new password persisted, an old credential survived, or the exact failure cause. The earlier zero-identifier-form obstacle is passed. Capture cleanup/log verification pass with no findings, exact resources removed. The independently saved admission milestone remains valid with whole_identity_run_passed:false. The next pinned option-A event-time ordering candidate requires fresh native compilation and a rerun with more granular closed login phases; no failed run is relabeled successful.

The event-time option-A candidate compiled and executed its Java driver against pinned26.8.2 jars during actual80838e fixture build. Native email flow still fails at the same coarse fresh-password-persistence proof stage; exit1, no proven committed password/revocation and no inferred old-HTTP200. Capture cleanup/log checks pass, findings empty, exact resources removed; admission milestone retains whole-run failure. A granular native login carrier is now prepared to distinguish actual POST/form/HTTP/redirect/session/identity failures without values.

Full next candidate wires sequential saved refresh/pending-code and denied-offline-grant carriers with strict nested proof validation; concurrent/restart/full outage/notices remain pending. A readonly protected native policy attests actual authorization-code lifespan; mandatory conservative monotonic pre/post-exchange checks prevent natural code expiry from passing as revocation. No TTL is increased.309 focused Python lease/capture checks and52 Node credential/lease/offline checks pass; root nested-proof/capture subset28passed129subtests. Actual new nested native evidence is pending.

Intermediate full Windows unit baseline returned2745passed/41skipped/14failed. Thirteen failures exposed missing P2-40 public progress acceptance metadata, corrected in80838e; focused progress rerun returns28passed/1failure because fcntl is unavailable on Windows. The remaining original portal blob check also requires POSIX O_NOFOLLOW. No POSIX production protection or assertion is weakened to obtain a Windows pass. Current Linux CI/native checks remain required; an overall Windows pass is not claimed.

The70d2988 diagnostic candidate keeps A's removal/rollback behavior and adds only fixed nonsecret failure-stage/count metadata on the existing protected issuer server-info surface. The parent reads the exact closed4-field diagnostic before failed-run teardown; read failure cannot replace the original failure.357Python/artifact checks pass, while actual new Java compilation/native flow runs separately. A diagnostic count/stage is never password persistence or session-revocation evidence. Current70d2988 native email rerun is in progress; no result is invented.

Actual70d2988 native compilation/Java-driver execution passes, but full email run exits1 in pre-change native code-lease preparation, before password mutation. The new diagnostic is failure_count0/failure_stagenone: this means no listener failure was recorded, not successful password persistence/revocation. Capture cleanup/log verification pass with no findings; exact resources removed and v2admission milestone remains valid with whole-run false. Granular indexed lease stages now distinguish begin/receipt/authorization, native SSO callback, exchange and bearer probing;56focused Node cases/lint/syntax/format pass. No speculative cause, old-authority survival or complete recovery is asserted.

### Actual15b4b0f indexed lease preparation result

`.venv/bin/python scripts/verify-tenant-identity.py --email-lifecycle` at
`15b4b0ffbc05dbbf3f911dcc0ee8b11ecca47671` returns1 at
`credential revocation lease 0 callback count 0 invalid yes captured no` with
lastHTTP200. This narrows the failure to the first additional native lease
navigation/route validation before code exchange or password mutation. It does
not establish why a route was rejected, a committed reset, or surviving old
authority. The closed issuer diagnostic remains count0/stage none, which is not
mutation-persistence evidence.

All12 genuine P2-41 admission milestone booleans pass again; the enclosing identity
run remains false. Capture cleanup/log verification passes with no findings and
only this run's disposable resources are removed; shared issuer/users/database
and runtime are untouched. A fixed first-route-failure category is the next
functional diagnosis; no URL, contact, token or raw native error is retained.

### Actualf610087 first-route category

Atf6100878c61a6900bfc6faeb0792164c3fdbab3a, actual
`.venv/bin/python scripts/verify-tenant-identity.py --email-lifecycle` returns1
(376.10s whole carrier). The first extra lease has callback0/invalid/captured no;
its first rejection is foreignorigin/application/other before code exchange or
password mutation. This is an actual route category, not a committed reset or
old-authority survival result. All12 admission milestone fields pass, with
whole_identity_run_passed false. Capture/log checks and exact owned-resource
cleanup pass. Shared runtime/issuer/users/database are unchanged.

The next diagnostic retains fixed root/favicon/static resource categories and
bounded resource/navigation enums in the final failure phase, within160characters.
The same requests remain rejected; neither route allowlists nor proof assertions
are relaxed.51 Node lease/credential cases pass locally; native classification
at this next source remains pending. Concurrent/restart/full-outage/notices and
complete P2-42 closure remain open; no permanent ADR-031 installation is approved.

At0a16186f2a3dcf5c5cb1c3f351fef3601acee78d the next actual isolated
`--email-lifecycle` run returns1 (413.04s), still before password mutation. The
first rejected request is application/static/stylesheet/non-navigation, with
callback0/invalid/captured no. Capture/log checks and exact resource cleanup pass.
This exposes a wrong carrier assumption: [Playwright routing](https://playwright.dev/docs/network#redirects)
handles the original request, while redirects can proceed without another route
handler. Therefore continuing the issuer authorization request cannot prove that
the callback was intercepted before reaching the application. Pinned1.65.2
supports [route.fetch maxRedirects0](https://playwright.dev/docs/api/class-route#route-fetch);
the next candidate will require an actual native first-hop response and its exact
validated Location before stopping navigation. It cannot fabricate a code, follow
an uncertain redirect, extend expiry or count an API-rejected login as revocation.
The repair and its actual source-bound result remain pending at this checkpoint.

At547b8450c74213842053a1be6de24bfcab1376d8 the actual first-hop repair run
returns1 after396.69s. It passes genuine pre-change code-lease setup/exchange,
native reset submission and the required fresh new-password login with stable
identity/no implicit tenant, then fails in the expected old-password-rejection
carrier branch (lastHTTP200). This establishes the preceding persistence proof;
it does not establish whether the old password was accepted or rejected, since
the branch's old template selector misses the pinned v2 field-error contract.
The [pinned login template](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/themes/src/main/resources/theme/keycloak.v2/login/login.ftl)
uses a username field error, rendered by [field.ftl](https://raw.githubusercontent.com/keycloak/keycloak/26.8.2/themes/src/main/resources/theme/keycloak.v2/login/field.ftl)
as an input-error-username element. A compatible visible-marker wait/diagnostic
is the next candidate, retaining actual POST/status/issuer/form and denied BFF
session requirements. No native pass for this next candidate is claimed.

Issuer diagnostic count0/stage none still proves only no recorded listener
failure. All12 admission fields pass again with whole run false; capture/log
checks and exact owned-resource cleanup pass. The shared portal remains unchanged.

The compatible rejection-marker repair now waits within the existing15-second
browser budget for a visible fixed base/v2 field error. It still requires the
real matched username/password POST and allowed HTTP response, the exact issuer,
one visible native login form and a separate application-session401. Hidden,
absent, unknown-render, application-redirect or live-session results cannot pass.
Fixed diagnostic counts/origin/render enums contain no text/identity/token.
Root/peer combined57 Node lease/credential cases pass, with ESLint/Prettier/syntax0;
actual revised native recovery/revocation evidence remains pending.

### Owned recovery tests after the marker repair

On d762cf77aaac1f2b2841bb766acb0372153b9264 the isolated command
`.venv/bin/python scripts/verify-tenant-identity.py --email-lifecycle`
exited 1 after 394.49 seconds. The existing SSO path sampled zero recognized
forms or messages after Forgot password. The previous HTTP 200 did not prove
the post-click document. This run established no reset outcome.

At cc4f4d11bbfcde2413d48dfa35d86d523be35f96 the browser test observes the
validated main-frame GET and waits for a visible native reset, login or info
marker before classifying the page. A missing marker still fails. The same
command exited 1 after 439.08 seconds, now after genuine reset, fresh login
with the new password, old-password rejection, stable identity and no implicit
tenant. The two saved browser sessions, bearer probes and SSO checks were
denied, and the unrelated actor retained access. The next sequential check
of saved refresh and pending code failed. Its last HTTP 401 does not identify
the failing operation or establish a successful revocation of every credential.
Both runs retained the successful customer admission milestone, whole-run
false, clean private capture/log checks and exact resource removal.

The following change splits that combined stage into fixed labels before and
after refresh, held code and final evidence. No credential value or URL is
logged. `node --test --test-reporter=dot tests/browser-contracts/credential-revocation.test.mjs tests/browser-contracts/revocation-leases.test.mjs`
passes all 59 cases, including delayed rendering and distinct failure labels.
The isolated approval under ADR-031 remains scoped to the disposable stand.

The same native command on 045d3872aefd9b07ffb11e7191a9bc49dd9bbe84 exited
1 after 447.5 seconds at the held code outcome. The preceding old bearer,
refresh outcome and post-refresh denial checks passed. This confirms no
restored access from that refresh, without distinguishing invalid_grant
from issued_api_denied. No held-code exchange result can be inferred.
The harness requires an unexpired code within a maximum 30-second window.

An experiment at 8987365dec7d9a61e115db040f88872533023d6f moved acquisition
to the reset form and added a monotonic elapsed-window diagnostic. The launch
script initially refused a stale revision before startup. After matching the
bundle and checkout, the native command exited 1 after 412.93 seconds while
waiting for the fresh new-password application redirect. HTTP 200 alone
proves neither persistence nor rejection. The timing hypothesis remains
unverified. Both runs passed admission and capture cleanup/log checks,
removed the owned fixtures and left the overall identity run false.

The final working version restores the twice-observed pre-recovery ordering
from 045d387 and retains the stage and elapsed-window diagnostics. It has
local contract coverage only. Next isolate held-code timing versus issuer
outcome without extending the deadline. Full P2-42, including recovery replay,
contact change, concurrency, restart, outage and notices, remains open.

## Owned password recovery and offline grant probe, run 8

On 8cc890e7b8a8bcb24919652dce8cab701b897cdb the isolated VM ran
`.venv/bin/python scripts/verify-tenant-identity.py --email-lifecycle`
with Keycloak 26.8.2. Exit 1 after 456.71 seconds. The enrollment milestone,
capture cleanup and log checks passed. Overall identity did not pass.

At e117cec the held authorization code is checked immediately after the
fresh new-password login proves the same identity. The previous bearer,
refresh and cookie checks are retained with their original deadlines. Run 8
advanced beyond the held-code and refresh denials, saved session and bearer
401 checks, old SSO login prompts and unrelated account positive control.
This establishes sequential denial for this run only. It does not identify
which allowed denial outcome occurred or prove a concurrent reset.
The first failing stage was offline authorization scope denial. A last HTTP
200 is insufficient to classify the issuer response. Replay and contact
checks follow that stage and cannot be inferred from this run.

The 8cc890e notice projection allows only not_observed or captured_unclassified
after checking actor and recipient alias inside the private harness. Raw
old-contact notice content cannot be read by the browser. This is not notice
delivery proof. At 0724329, a private bounded attempt and stage distinguish
expired codes before or after exchange from transport and validation failures.
At e8a20be the offline probe uses a single authenticated context request with
redirects and retries disabled. It validates one state-bound invalid_scope
redirect or the existing strict HTTP 400 JSON response and disposes the reply.
A code, ambiguous Location or login page still fails. No issuer policy changed.

## Owned recovery, run 9

Same native command at e8a20beb0e37f8c668b192ac617614950953f626 returned
1 after 540.38 seconds. Attempt 2 recorded invalid_grant inside the strict
window. The browser advanced through the offline grant denial, unchanged
identity, absence of enrollment and recovery replay assertions into the
rollback scenario. The aggregate receipt does not distinguish the two
permitted invalid_scope representations. The short-password policy stage
failed with last HTTP 200. That stage spanned form preparation, submission,
rendering, counters and fresh login checks, so it cannot establish whether
the short password was rejected. Capture cleanup, enrollment milestone
and log checks passed. All six review services were healthy after teardown.

At 8580c00 rollback logins reuse the real issuer login checks, including a
matched credential POST, visible rejection and denied BFF session. The
short-password form must be visible with an issuer error on HTTP 200.
Focused rollback and credential contracts passed 42 tests on Windows.
The updated stages separate submission, rendering, counters and login.

## Native policy and rollback, runs 10 and 11

The same isolated email lifecycle command at 8580c00 exited 1 after 492.06
seconds. The short password POST returned 200 but the rendered policy
assertion failed. Inspection of the pinned 26.8.2 image's theme archive
showed the generic danger alert in keycloak.v2/login/template.ftl and the
English minimum length message in base/login/messages/messages_en.properties.
The check at 0f9df91 requires exactly one visible error with that message for
length 12, a visible update form and the expected issuer. A different length,
generic error, duplicate marker or different origin cannot pass.

Run 11 at 0f9df91d1705db31ac0996aa70f88128044ac157 exited 1 after 617.66
seconds. It reached contact change **after** native short-password rejection,
both injected before/after removal rollback cases, fresh old-password success,
attempted-password rejection, unchanged identity and unrelated subject checks.
The private diagnostic ended at intentional_after_remove. These results are
specific to the password path. The subsequent contact step-up / update email
stage failed. No new email confirmation or notice claim. Both runs recorded
held code invalid_grant, verified capture teardown and no log findings.
During run 11 the shared web, API and issuer uptimes changed independently.
All six services subsequently reported healthy. This work did not request
a shared rollout. Run 12 uses separate fixed contact stages at 8897340.

## Native contact reauthentication, runs 12 and 13

The same isolated command at 8897340 exited 1 after 612.29 seconds at
contact password step-up field entry, following genuine issuer login form
action validation. The pinned v2 login form conditionally omits the editable
username and can instead show a readonly attempted identity. The adapter
at 7b17f17 accepts either the unique editable username or the visible exact
owned readonly email/username. Mixed, absent, foreign or duplicated actors
fail. The POST must match the expected mode and contain the exact password
once. The mode in run 12 is unknown.

At 7b17f17 the parent hit its 600-second overall browser budget and exited 1
after 810.74 seconds including startup and cleanup. There is no terminal
browser stage for that timeout. Both runs observed held-code invalid_grant,
intentional_after_remove diagnostics, capture cleanup and clean log checks.
At d0c9b2c only the full lifecycle child gets a 900-second overall budget.
Standard, capture-only and enrollment-only limits stay 360, 600, 600 seconds
respectively. No per-request, SQL, credential, token or capture TTL changes.

## 2026-12-15 · successful isolated lifecycle run 14

[Reduced observed receipt](P2-42_LIFECYCLE_R14_EVIDENCE.json) for d0c9b2c.
The native command exited 0 in 979.2 seconds including setup and teardown.
Keycloak, browser, BFF, PostgreSQL and private capture verified signup,
verification, login, explicit enrollment, password reset and replay denial,
confirmed contact replacement with immutable principal, unchanged tenancy,
and sequential old authority denial. Both the held code and refresh returned
invalid_grant. The offline request produced invalid_scope_callback. Password
rollback passed. No automatic memberships or external SMTP delivery.
The capture lifecycle reported cleanup and logs verified with no findings.
Six shared services were healthy after disposal.

The old address notice returned not_observed. No protection notice is
certified. P2-42 stays in_progress for the remaining contact, abandoned
action and rollback cases, simultaneous change/refresh, restart and existing
offline authority, outage, missing extension and notice coverage under ADR-031.
A successful sequential run is insufficient to assert those properties.
Do not install the isolated issuer module on the shared portal.

## 2026-12-15 · isolated previous-contact notice and readiness

The maintainer authorized the isolated capture-only extension to ADR-031.
Starting at d1e522d, d9a2c64 adds an independent post-commit listener,
private content validation and mandatory previous-address receipt. Before
the browser starts, verify issuer controls and the native lease policy.
No SQL, API, application image or shared issuer changes. Roll back by
disposing of the isolated fixture and leaving its flows disabled.
[Portal release scope](../../review-environment/P2-25_P2-42_PROGRESS_D1E522D.md).

Windows, project virtual environment, Python path apps/api/src and
packages/financial-domain/src. Both suites exited 0. Python passed 592 tests
and 129 subtests including refusal and policy drift cases. Node passed 179
with four Linux-specific skips. Ruff check and format --check passed for
all eight changed Python files.

```text
python -X utf8 -m pytest -q --tb=short tests/backend/unit/test_identity_capture_lifecycle.py tests/backend/unit/test_identity_capture_harness.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_revocation_lease_harness.py tests/backend/unit/test_identity_revocation_leases.py tests/backend/unit/test_identity_notice_isolation.py tests/backend/unit/test_revocation_fail_closed.py tests/repository/test_keycloak_revocation.py tests/repository/test_customer_enrollment_mode.py tests/repository/test_owned_revocation_preflight.py tests/repository/test_quiltt_hosted_import.py tests/repository/test_quiltt_hosted_import_carrier.py
node --test --test-reporter=tap tests/browser-contracts/*.test.mjs
```

Fault injection in the application tests and configuration refusals strengthen
CR-08 and CR-10. They cannot establish native outage or restart behavior.

### R15 and R16 · private delivery diagnosis

Both runs used `.venv/bin/python scripts/verify-tenant-identity.py --email-lifecycle`
on the isolated Linux VM. R15 d9a2c64 exited 1 after 753.71 seconds at the
old address notice. R16 c12fbce exited 1 after 853.7 seconds at the same
check. Bounded diagnostics showed SENT and mime. Both fixtures verified
cleanup and reported no log findings. No notice payload left capture.

The pinned Keycloak 26.8.2 DefaultEmailSenderProvider sets Reply-To to the
sender by default. A matching header reproduced the rejection locally.
d3b0437 accepts only the fixed synthetic sender for this optional header.
Wrong, multiple or duplicated destinations remain denied. The isolation
suite progressed from 1 failure and 21 passes to 22 passes. Adding
`tests/backend/unit/test_revocation_native_controls.py` to the Python
command above yielded 657 passes and 129 passing subtests (exit 0),
including the diagnostic projection. No new access or delivery path.

### R17 · confirmed old-address notice

[Reduced native receipt](P2-42_LIFECYCLE_R17_EVIDENCE.json), isolated
Linux VM, same command at d3b0437, exit 0 after 1018.88 seconds. The
normal verified replacement produced exactly one matching notice for the
previous contact in private capture. Password recovery, replay refusal,
rollback and sequential revocation checks passed. No automatic memberships,
no external mail. Cleanup and log checks passed with no findings. All six
shared services healthy after disposal.

Status stays in_progress. The new receipt closes the missing notice
observation from R14. The contact suite still explicitly lists incomplete
CR-03/04/05/06/07/08/10/12 coverage. Next exercise simultaneous refresh
at the commit boundary and native restart/outage with the owned issuer.
Keep public activation disabled.

## 2026-12-15 · CR-06 reset and refresh interleaving

Status remains in_progress, integration worktree p225-plaid on
codex/p2-25-plaid-integration from 56e636c. The R17 sequential evidence
does not cover renewal concurrent with the password POST. Reuse ADR-031,
the existing owned lease and its two refresh attempts. Add an opt-in,
one-shot timing observer in the disposable issuer and verify the private
operational result independently from the browser's receipt. Scope excludes
application login changes, shared issuer activation, migrations, deployment,
external delivery and load tests. Dispose of the fixture to roll back.

Native Linux VM command for each attempt:
`.venv/bin/python scripts/verify-tenant-identity.py --email-lifecycle`.
The issuer and compiler pins remain in infrastructure/keycloak-revocation/Dockerfile.
The build runs the Java driver including missing, interrupted, wrong session,
other subject and wrong client checks. No credential, SQL or HTTP timeout
increases. The test-only scheduling wait is bounded at nine seconds.

- R18 28cc5cc exited 1 in 419.08 seconds. MISSED, no overlap established.
  The synchronous control call could block browser request routing.
- R19 4913486 exited 1 in 488.48 seconds. With asynchronous refresh the
  issuer reported MATCHED, but validation did not establish a successful
  refresh. Both attempts verified cleanup and reported no log findings.
- The valid nonce-free synthetic refresh case reproduced a rejection before
  dd55fe3 (1 failed, 6 passed). Following [OIDC Core section 12.2](https://openid.net/specs/openid-connect-core-1_0.html#RefreshTokenResponse),
  the test-only client checks the signed subject, issuer, audience, client,
  session and access hash on a nonce-free refresh ID token. Login still
  requires the nonce. A supplied wrong nonce still fails. All 68 lease tests
  passed after the fix. No actual failed token contents were retained.

Windows project environment as above, exit 0 at dd55fe3:

```text
python -X utf8 -m pytest -q --tb=short tests/backend/unit/test_identity_capture_lifecycle.py tests/backend/unit/test_identity_capture_harness.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_revocation_lease_harness.py tests/backend/unit/test_identity_revocation_leases.py tests/backend/unit/test_identity_notice_isolation.py tests/backend/unit/test_revocation_fail_closed.py tests/repository/test_keycloak_revocation.py tests/repository/test_customer_enrollment_mode.py tests/repository/test_owned_revocation_preflight.py tests/repository/test_quiltt_hosted_import.py tests/repository/test_quiltt_hosted_import_carrier.py tests/backend/unit/test_revocation_native_controls.py
node --test --test-reporter=tap tests/browser-contracts/*.test.mjs
```

668 Python passes and 129 passing subtests, 181 Node passes and four
Linux-specific skips. Changed Python files passed Ruff. The three browser
drivers passed ESLint. These tests alone cannot establish the native race.

### R20–R23 · verified password reset interleaving

- R20 dd55fe3 exited 1 in 420.94 seconds. MATCHED with refresh validation
  still unsuccessful. R21 6304dcb exited 1 in 407.65 seconds. A fixed
  private diagnostic isolated the UUID parser for the signed session ID.
  Enforcing a UUID on an opaque issuer session was incorrect. Only user
  UUID parsing stays unchanged. Require a bounded session identifier in
  both signed tokens with exact equality. The regression failed before
  correction and all ten session-binding cases passed afterwards.
- R22 a1e1364 exited 1 in 417.48 seconds. MISSED and invalid_grant did
  not prove in-flight issuance. This timing-dependent miss is retained.
- [R23 reduced receipt](P2-42_LIFECYCLE_R23_EVIDENCE.json) at the **same**
  a1e1364 exited 0 in 1013.52 seconds. The issuer confirmed a successful
  old-session refresh during native password reset. After fresh login both
  original and concurrently issued unexpired bearers returned 401. Held
  code and latest refresh returned invalid_grant. Password rollback,
  contact and old-address receipt still passed. R20–R23 each verified
  cleanup with no log findings. All six shared services healthy after R23.
- At a1e1364 the same Python suite passed 671 tests and 129 subtests, exit 0.
  Browser source was unchanged since the 181 passing Node checks. No push,
  portal change or load test in this continuation.

CR-06 is partial. The next tests should cover concurrent login and protected
requests during contact replacement, and distinguish overlap misses without
unbounded retries. Restart, outage and remaining ADR-031 acceptance cases
remain open. No phase or step closure. Phase 3 planning is unchanged.

## Native contact continuity and recovery after issuer restart

Continuation from clean 85bb2de on codex/p2-25-plaid-integration in the
p225-plaid worktree. Only the disposable synthetic realm and its private
SMTP sink are authorized. No shared installation, external delivery,
provider operation, load run, application schema or API/client change.
Revert the isolated carrier changes and dispose of its nonce-owned stack
to roll back. No migration, Phase 3 contract or financial rule changes.

Three parallel reviews covered native browser cases, the parent-only
issuer restart and membership continuity. The integrated test retains
two unexpired bearer controls from six bounded snapshots. The browser
cannot stop a service. The parent requires validated enrollment and
credential evidence before stopping the exact owned issuer, verifies the
API response during outage and restores the same container over the same
PostgreSQL database even on probe failure. A timed-out token or loss of
the positive control fails the test. After restart the carrier requires
a fresh readiness check and the existing full tenant browser regression.
Both browser stages share the original total browser time budget.

The offline fixture selects one verified synthetic subject for one
login in the opt-in test realm. The native session provider creates a
dormant session without issuing any offline token or enabling a client
grant. Read-only issuer DB counts require zero, one, zero and zero rows
for the same existing subject before arming, before confirmation, after
confirmation and after restart. A separate exact membership fixture
checks tenant and user, row identity/version, role, status, tenant version,
row transaction and absence of financial authority on either side. Only
the inserted membership may be removed. Pending SSO authorization and a
protected read start alongside confirmation. Only a later exchange and
strict denial can prove a returned code unusable. The browser does not
measure exact internal transaction ordering.

### Reproduction and intermediate failures

All native runs below use the isolated Linux VM, pinned Keycloak 26.8.2,
PostgreSQL, Redis, synthetic API/BFF and Playwright with
`.venv/bin/python scripts/verify-tenant-identity.py --email-lifecycle`.
R24 (80892da, exit 1, 626.36s) reached the contact rollback path with
refresh overlap MISSED. R25 (8410684, exit 1, 622.81s) confirmed overlap
MATCHED and isolated the failed post-rollback sign-in. Both verified
cleanup with no log findings. Neither proves the restart scenario.

[Keycloak UpdateEmail](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/authentication/requiredactions/UpdateEmail.java#L124-L164)
re-enters the pending action on the next login. The test at 4c9ed9f
requires the actual challenge and no new application session. Submitting
the previous verified address explicitly retains it. A fresh password
login must then return the same signed contact, issuer identity and UUID.
During the next pending action existing access is checked separately
from a new sign-in. No administrative override resolves the challenge.

Windows worktree at 4c9ed9f, project virtual environment with
`PYTHONPATH=apps/api/src;packages/financial-domain/src`, exit 0:

```text
python -X utf8 -m pytest -q --tb=short tests/backend/unit/test_identity_capture_lifecycle.py tests/backend/unit/test_identity_capture_harness.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_revocation_lease_harness.py tests/backend/unit/test_identity_revocation_leases.py tests/backend/unit/test_identity_notice_isolation.py tests/backend/unit/test_revocation_fail_closed.py tests/repository/test_keycloak_revocation.py tests/repository/test_customer_enrollment_mode.py tests/repository/test_owned_revocation_preflight.py tests/repository/test_quiltt_hosted_import.py tests/repository/test_quiltt_hosted_import_carrier.py tests/backend/unit/test_revocation_native_controls.py tests/backend/unit/test_credential_revocation_fixture.py tests/repository/test_identity_issuer_restart.py tests/backend/unit/test_identity_contact_membership.py tests/backend/unit/test_contact_identity_fixture.py tests/backend/unit/test_identity_contact_proof.py
node --test --test-reporter=tap tests/browser-contracts/*.test.mjs
(cd apps/web && node_modules/.bin/eslint tests/tenant-identity.mjs tests/contact-revocation.mjs)
```

761 Python tests and 139 subtests passed. Node passed 185 with four
platform skips. ESLint passed. Earlier local preflight test expected
one call. It now requires the startup check and another after restart
before the tenant regression. No mandatory native failure counts as a pass.

R26 at 4c9ed9f exited 1 in 899.22s. The native pending challenge and
subsequent old-address login passed. The carrier reached a genuine
contact confirmation with one dormant session. The issuer notice was
at SEND, with no completed observation. Timing near the private inbox
deadline and the concurrent login response were not individually isolated.
No restart claim. Cleanup verified, no log findings.

R27 at 201533c exited 1 in 248.48s. Docker reported OOM and exit 137
for the disposable API while an extra probe interpreter was resident
during enrollment. Automatic cleanup and the secret scan were incomplete.
After checking the test nonce, service, exact container, private network
and absence of other attachments, the sole orphan capture was stopped
and its empty network removed. Verified no project containers or network
remained. This does not retroactively pass the original cleanup/scan.
The controller now checks ownership of the capture independently when a
sibling exits. Probe reuse is limited to the contact stage. The original
256 MiB API limit, 580s binding, token lifetimes and SQL limits remain.
The fixed interpreter receives only framed JSON over anonymous pipes.
No browser command supplies code, a container selector or a hostname.

**R28 at aa52421**, exit 0 in 993.01s, [reduced receipt](P2-42_LIFECYCLE_R28_EVIDENCE.json).
The full lifecycle, post-restart preflight, tenant regression, shared
access boundaries and cleanup passed. The earlier subset receipts contain
local pending lists. They deliberately do not assert results for the
other subtests or the parent. The aggregate map below combines those
separate observations. No individual subset constitutes full closure.

| ADR-031 cases | Evidence |
|---|---|
| CR-01, CR-02, CR-09, CR-11 | R28 genuine reset, checkbox unchecked, no callback dependency, old cookies, bearer and SSO rejection, old password refused, new password accepted for the same identity. Unrelated principal still usable. |
| CR-03, CR-12 | R28 fresh reauthentication, pending access held, signed new contact and stable username, exact existing membership preserved, no financial authority added. Private previous-address notice verified once, restored capture configuration, cleanup verified, empty findings. |
| CR-05 | R28 native short-password refusal and before/after removal fault injection. Genuine old password and original verified contact still work after rollback. The subsequent successful change is the sole observed old-address notice. |
| CR-06 | R28 issuer MATCHED for password refresh, concurrent bearer later rejected, held code and refresh invalid_grant. The contact read and SSO attempt ran alongside confirmation. Postcommit old access denied. No claim of deterministic thread scheduling or load capacity. |
| CR-07 | R28 actual persisted dormant issuer session, removed before and still absent after the same container restarted. New offline grants denied. No offline token was issued. |
| CR-08, CR-10 | R28 old/current 401/200, unavailable 503, recovered 401/200 with live expiries, complete post-restart tenant regression. Strict application error and malformed-reply tests and negative policy/configuration preflight tests supplement real positive startup. No claim of a second intentionally broken live issuer. |

### Phase 2 acceptance crosswalk

- R2-EMAIL-01, TR-03 and MR-01 use R28 registration, private verification,
  password and repeat login, protected customer enrollment, explicit join,
  exactly one workspace and no automatic financial grants. Branded routing
  is shared with [P2-40](P2-40_REPORT.md) and [P2-41](P2-41_REPORT.md).
- TR-13 builds on the accepted [P2-39](P2-39_REPORT.md) genuine verification
  expiry/cooldown and concurrent attempt, connection and guess budgets.
  R28 adds abandoned, tampered, pending, replayed and rollback scenarios.
  The capture simulation grants no phone capability.
- TR-14 and MR-07 apply the password and email observations above.
  Reassigned numbers and phone methods stay with P2-43. No claim of
  another independently configured recovery method.
- TR-17 combines R28 issuer outage with the established P2-39 delivery
  fault matrix and P2-41 refusal, closed enrollment and atomic failure.
- TR-18 reuses P2-40 two-brand error/continuation, presentation preference,
  responsive and accessibility evidence. TR-19 reuses the [P2-38](P2-38_REPORT.md)
  clean/nonempty upgrade and restore, plus R28 stable UUID/legacy username.
  There is no new product schema, theme, enrollment or admission policy.
- TR-20 combines private delivery and real log checks with restricted
  evidence output. MR-10 combines R28 replay, identity continuity and
  exactly-once workspace with P2-41 concurrent joins and receipt restore.
- USR-02-AC1/2/3 cover configured email, immutable identity, compatible
  login and retaining a working credential. No new method linking by
  matching contact. OPD-06-AC1/2 stay with operator authorization.
  OPD-06-AC3/4 here concern private capture versus real delivery, no
  dashboard token and safe verifier handling only. No new invitation UI.

### CR-04 and final evidence

R29 at df5837d ran `.venv/bin/python scripts/verify-tenant-identity.py --email-action-expiry`
on the same isolated Linux VM in a new disposable realm. Exit 0 in 445.58s.
Both genuine links used the issuer's short 10s action profile. After 12s,
Keycloak rendered expiry, offered neither mutation form and issued no
application session. The same UUID and signed verified previous address
remained available. The test harness also rejected each real action in
the opposite purpose slot before navigation. The type check only filters
input. It supplies no signature/authorization decision. Both actions use
the same native issuer endpoint. Capture settings restored, logs verified
with no findings, disposable stack removed. All six shared services healthy.

R29 adds a separate negative mode and extracts the same native step-up
helper from R28. No runtime, image, realm policy or database change between
the two source revisions. R29 is not a second full R28 run.
Final Windows checks used the command above with
`tests/repository/test_identity_probe_pipe.py` appended, exit 0 (769 passed,
139 subtests, one POSIX skip), same Node command (189 passed, four Linux
skips), and ESLint including identity-action-expiry.mjs and identity-capture.mjs.
Linux `python3 -m unittest discover -s tests/repository -p test_identity_probe_pipe.py`
passed all eight including real pipe I/O. Linux
`node --test --test-reporter=tap tests/browser-contracts/enrollment-milestone.test.mjs`
passed nine, skipping the Windows-only negative. No load run or Actions.

**Closure: completed, implementer_verified** under
[STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md) for the approved
isolated L0/L1 email slice. No independent phase acceptance. Preserve the
R24–R27 failures and timing sensitivity. Future deployment must separately
authorize and validate the actual issuer, delivery and resource budget.
MAIL-01, phone, social methods, direct Plaid and shared/production activation
remain outside this step.

Documentation checks: `python -X utf8 scripts/check_repository.py --syntax`,
Ruff on changed Python files and `git diff --check` passed. The initial
single-pack graph check missed the external P1-26 reference. Safe YAML
validation over phases 0 through 2 verified IDs, status, task files,
completed reports, dependency references and all 94 tasks in a topological
order. Phase 2 has 30 completed, 21 pending and P2-25 in progress.
`python -m pytest -q --tb=short tests/repository/test_roadmap_publisher.py`
passed 3 with 14 skips on Windows and all 17 with 12 subtests on Linux
at df5837d. No portal publication.
