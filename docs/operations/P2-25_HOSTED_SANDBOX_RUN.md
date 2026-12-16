# P2-25 isolated hosted Quiltt → Plaid run

Status: proposed carrier design, not an executed provider result. Prepared against
source `0b9f0fa`. This is one P2-25 synthetic experiment using the already authorized
test VM and existing Quiltt Sandbox access. It does not change the shared review
deployment, its configuration, public ingress, or production connectivity.

## Reuse and minimal implementation

Extend `scripts/verify-tenant-identity.py` with one explicit opt-in hosted-run mode;
leave its default regression unchanged. Reuse its source/image binding, exclusive
`deployment-records/backend-verification.lock`, nonce-labelled Compose project,
isolated issuer, PostgreSQL/RLS migrations, BFF session, Owner/tenant/workspace
fixtures, CSRF and canonical-origin browser proxy. Reuse the actual
`quiltt-panel.tsx` and SRI-pinned `quiltt-sdk.ts` journey rather than another token
page. No second financial ledger, alternate identity issuer, new VM or background
service is necessary.

The current harness is a carrier baseline, not a ready hosted-provider command:
its API has only the internal network, no protected connector descriptor, and its
PostgreSQL data uses tmpfs. Its unconditional final teardown must not discard an
unresolved remote Profile. The proposed opt-in mode needs precisely those three
adaptations plus one bounded browser case and recovery/cleanup orchestration.

`scripts/experiment-quiltt-sandbox.py` supplies useful DPAPI journal and exact
owned-Profile deletion patterns, but must not run unchanged: it is the historical
P0-09 two-Profile Mock experiment, uses a different task journal and a separate
unversioned SDK page. It is not evidence for this BFF journey. Likewise the
review-login credential handoff is not a provider-key handoff.

## Owned resources and bounds

Use one exclusive run, never alongside another native verification. Preserve the
existing six startup services (`postgres`, `redis`, `keycloak`, `api`, `web`,
`gateway`) and one-shot migrator. Use the existing test images and nonce ownership
labels. Current limits are PostgreSQL384MiB/0.50CPU, Redis64MiB/0.25CPU,
API256MiB, Keycloak640MiB/1CPU, web192MiB and gateway48MiB; do not increase these
or change SQL/request deadlines for the hosted run. This is a sequential functional
test, not a load test. Preserve the harness's free-disk check and image provenance.

Keep `private` internal. Keep only the gateway's two random **127.0.0.1** host
bindings to container8080 (issuer) and8082 (web). Resolve their actual allocated
ports after readiness; do not use a fixed/public listener. For an operator browser
on Windows, use run-owned SSH local forwarding to these exact VM loopback ports
and the existing canonical-origin proxy mapping. Do not add Caddy public routes,
DNS, TLS certificates, router rules, or a new hosted callback endpoint.

For this opt-in mode only, attach API to the existing run-local `loopback` network
as well as `private`, enabling its existing fixed-host HTTPS Quiltt clients. Do
not attach PostgreSQL/Redis to egress or publish API/database ports. This network
provides egress, not a firewall destination allowlist: the provider clients still
enforce their accepted HTTPS hosts, environment and no-redirect policies. The
browser's existing provider iframe/CDN path needs real vendor access; do not
silently broaden the canonical BFF proxy's origin allowlist. Verify the actual
browser routing before the mutation; if a narrow vendor-host allowance is needed,
review that exact delta rather than routing arbitrary URLs through the proxy.

Use one new private run directory under the existing VM `deployment-records`
parent, mode0700, exclusive creation/no symlinks, owned only by the operator. For
this hosted mode bind the owned PostgreSQL data directory there instead of tmpfs,
with the permissions needed by the pinned PostgreSQL container. This preserves the
SQL Profile/issuance intent across process/container failure until remote cleanup
is known. Bound its lifetime by the cleanup procedure, not an automatic expiry
that could lose the only recovery record. No general shared database or scheduled
retention service is introduced. On an unknown cleanup outcome, stop the run and
retain only this owned recovery set; do not call it deleted or launch another run.

## Protected configuration and intent ordering

Use the existing approved Windows CurrentUser-DPAPI secret loader from
`scripts/probe-quiltt-sandbox.py`; never print or pass decrypted bytes in argv,
environment variables, a Windows plaintext file, trace or report. Transfer the
small descriptor over the existing authenticated SSH connection's stdin into an
exclusively created native Linux0600 file inside the owned run directory. The
concrete receiver must enforce absolute path, no symlink and correct owner/mode,
then expose it read-only to API UID10001 at `/run/secrets/quiltt-connector.private.json`
using the existing optional Compose bind pattern. Delete transient transfer
buffers on every exit. This handoff is proposed wiring, not a claim that an
existing script already implements it.

Generate independent vault/cleanup keys for this run. Keep the descriptor and
owned SQL state together for recovery; do not export provider keys or encrypted
tokens into diagnostic artifacts. The descriptor must pin this fixture's tenant,
configuration, verified Sandbox Environment, published Plaid-only Connector and
`provider.expected_connectivity_origin="PLAID"`. Install the matching configuration
and cleanup-capability digest through the existing operator fixture setup. Runtime
requests never create configuration/control authority. Keep all other providers
and optional products disabled; required balances/transactions only.

Log in normally through the isolated issuer/BFF and use its actual Owner context.
The existing source/consent checks apply without bypass. The UI performs the
explicit synthetic processing confirmation. Let `ProfileManager.reserve/create`
allocate the **one fresh BFF-owned Profile**: `profile_reserve` commits its remote
UUID, then `profile_claim` commits `creating`, before the actual remote POST. The
owned database and keys must already be retained before that POST. Do not create a
Profile with the P0-09 helper and substitute it into this flow. Do not retry an
uncertain create/issue POST or create a replacement Profile to make a run green.

Before launch, record only the run/source binding and closed ownership/configuration
checks in the public receipt. Keep any exact remote UUID/attempt/session recovery
references private in the retained SQL/descriptor set; no identifiers or payloads
in console output. The browser receives the existing fresh Profile-wide token
only after the actual empty-Profile and whole-scope checks; memory only, no URLs,
screenshots, traces, videos or browser persistent storage artifacts.

## One actual journey and truthful evidence

Use the published Plaid-only Connector and its genuine Sandbox test-bank flow.
Treat the Dashboard badge as an observation, not proof of success/failure. After
the real callback, re-query through the existing bound provider client; require
all connection/account/transaction origins to be PLAID. Callback hints alone are
not proof. Continue only through the existing source authorization, canonical
normalization and import paths. Do not call direct Plaid or infer other-provider
entitlement. A SYNCING state, absent data, unknown account kind or unavailable
balance remains explicit; do not promise cash analytics parity from connection
alone. Keep monetary values and raw provider records out of reports.

The safe receipt records source, exit code, stage, origin-policy results, canonical
import/idempotency/authorization checks actually exercised, and separate session
revoke/Profile deletion/absence results. Preserve failures as failures. Existing
unit/SQL/native evidence remains distinct from this live hosted journey.

## Cleanup before teardown, and recovery

On completion or error, first withdraw/cancel the local attempt and deny further
acquisition. Use the existing encrypted cleanup escrow/worker to revoke every
issued session. Local cancellation/queued cleanup is not upstream revocation.
Require the existing actual accepted revoke/validated invalidation/actual provider
expiry evidence; a local five-minute deadline is not token expiry.

Then resolve **only this run's** Profile from its retained SQL ownership binding
and verify the exact owned remote UUID before one bounded operator deletion.
Reuse the historical fixed API-host (api.quiltt.io) GET/DELETE and absence-check pattern in a
narrow adapter for the BFF-owned intent, not the old two-Profile journal loader.
Confirm actual remote404 absence and, where a known session was issued, its
invalidation. This deletion adapter is not currently supplied by
`ProfileManager.revoke`, which performs local revocation only. Never report remote
erase from that local call or from a timed-out DELETE.

Only after confirmed remote cleanup: close browser memory, remove only nonce-owned
containers/networks, verify no owned containers remain, remove the protected
descriptor/keys and retained SQL data, and confirm shared services are unchanged.
If create/issue/delete/revoke is uncertain, retain the private intent/keys/data,
stop new remote acquisition and provide a closed `cleanup_pending` receipt. Resume
only read-only exact-ID reconciliation and cleanup; no recreate/automatic retry.
After a VM restart, reconcile the retained intent before starting jobs or issuing
another token. The direct-Plaid cleanup hold is separate and remains untouched.

## Authorization boundary and concrete next action

The user already authorized P2-25 synthetic experiments and the accepted
ADR-018/030 contracts. Routine implementation of this isolated carrier is not a
new ADR decision, phase gate, or request for another Owner approval. Current
instructions authorize preparing this design; this document does not claim that
resources were launched or that the hosted journey passed.

Root should reconcile the narrow opt-in API egress, run-local native secret file
and failure-retained test database against the already approved test-resource
scope before execution. If that scope does not cover these concrete operational
changes, the missing decision is precisely their bounded use and cleanup above,
under AGENTS.md§12 and `INFRASTRUCTURE_BOOTSTRAP.md`§3B—not approval to repeat
already accepted provider/consent semantics. New public ingress, shared runtime
configuration, permanent secret placement, larger resources or production access
would be material changes and are outside this plan. No such change is needed for
the proposed loopback-only carrier.

Next action: implement/review the small opt-in harness wiring, one browser case
and exact owned cleanup adapter; perform its local deterministic checks; then run
the one actual journey under the exclusive existing verification lock. Preserve
the default identity regression and shared review deployment throughout.


## Root scope reconciliation / implementation authorized (2026-12-13)

This exact run-local fixture uses the already authorized P2-25 Sandbox experiment,
existing VM/test-resource limits and native operator secret-file contract. Fixed
Quiltt API egress, loopback-only forwarding and retaining only owned recovery
state until confirmed cleanup implement those approved contracts; they do not
introduce new production retention, roles, shared deployment or public exposure.
Proceed with compatible implementation and deterministic checks. No additional
phase acceptance, ADR or independent step approval is required by these changes.
The live run must wait for current source verification and inspected custody /
cleanup wiring; this is execution ordering, not a new maintainer permission gate.

The operator needs its own0600 recovery copy because API's0600 copy is UID10001.
Keep both under the same owned0700 run directory; never expose either in evidence.
The final descriptor is created from bounded protected stdin intake plus this
actual fixture's tenant/configuration and independent generated keys. Remove the
intake only after both copies are durable. Profile GET/DELETE uses
api.quiltt.io/v1/profiles/{committed-owned-UUID}; auth.quiltt.io is used only for
existing introspection/session operations. No new endpoint or arbitrary URL is
admitted. Configuration starts disabled; after genuine BFF login and owned
workspace creation, arm the durable recovery fence before enabling acquisition.

## Current execution checkpoint

The carrier is implemented and its native source is pinned to3c28647. It reached
`register_and_login_required` after isolated startup. Windows loopback forwards
13000(web) and18080(issuer) are owned by the process recorded in the ignored
`artifacts/p225-hosted-run.private.json`; use that journal for the exact native
run directory, source, ports and live operator session. Never copy credentials or
create another fixture while this owned run exists.

Registration/login remains a genuine browser action. After it succeeds, send the
fixed `enroll` command to the recorded operator pipe, let the user/UI create its
Owner workspace, then send `arm`. Do not use `status`'s diagnostic phase name as
proof of a bank connection: it counts Profile intents only. Verify actual bound
provider inventory and financial results independently. Cleanup/recovery uses
this exact retained fixture and its existing fixed operations.

At this checkpoint no actual hosted connection or cleanup result is claimed.
The unrelated direct-Plaid cleanup hold remains in force. Full P2-25 acceptance,
the corrected R6 worker fixture rerun and the earlier R4 pool failure remain open.

### Browser requirement and first-run closure

Use a real top-level browser tab for the hosted Quiltt SDK. The Codex in-app
preview was observed inside an iframe and is correctly denied by the existing
SDK guard before any connector request. Do not remove that guard or simulate a
callback. The actual external browser opens `http://localhost:13000/api/auth/login`
or the explicit registration route and uses the existing loopback SSH forwards.

Run1 reached genuine registration, normal fresh-login recovery, exact enrollment,
UI-owned workspace and durable arm, but no Profile intent. Its1800-second operator
deadline then completed the zero-intent cleanup. Owned directory/containers/
networks and its exact local tunnel are gone; its private historical journal is
`artifacts/p225-hosted-run-1.private.json`. Do not try to resume that deleted run
or its disposable account. Prepare the next owned fixture only after this absence
proof, and use its newly recorded operator session and forwarding ports.

If a registration callback fails, start a fresh ordinary login; do not reload the
one-use callback or register duplicates blindly. Compatible recovery UI uses a
fixed login retry flag, while API callers retain JSON401 and state/PKCE checks
remain unchanged. An account created in the still-running fixture can usually
sign in normally; an expired, deleted disposable fixture needs new registration.

### Active second-run handoff

The current journal now points to run2, frozen sourcea47b35e and its live operator
pipe; it supersedes the earlier register-and-login checkpoint for source3c28647.
Both local loopback ports are ready. Native2346-unit CI and scoped recovery checks
pass. A real invalid-callback browser navigation displayed the recovery message
at `/login?auth=retry` rather than raw JSON. Actual new registration/bank connection
is still pending.

Open `http://localhost:13000/api/auth/login?mode=register` in a full external Chrome
tab. Register one synthetic user, then notify the operator before creating extra
users or connections. An empty organization selector after login is expected;
the fixed `enroll` operation must bind exactly that genuine canonical principal.
UI-owned workspace and `arm` still precede connector activation. Do not start the
hosted SDK inside the embedded preview or replace the fixed iframe guard.

The operator loop remains bounded1800 seconds. Resume promptly from the current
journal; if it has ended, inspect its exact ownership/cleanup result before
attempting another fixture. No remote acquisition exists merely because the
server reached its login-ready phase. Current full-regression/provider limitations
and the direct-Plaid hold remain unchanged.

## Current bounded import carrier — 2026-12-14

The earlier active-run1/run2 handoffs above are historical. Managed runs5/6/9/11 are finished and cleaned. Run11 at e73f782 completed genuine Plaid Sandbox selection, the callback, backend PLAID origin/inventory verification and14 canonical account metadata records. Its helper page returned500 before any initial/replay import action; transactions/balances and repeated-read stability remain unverified. Exact run directory/containers, private window and owned tunnel are gone; six shared services remain healthy. No active owned hosted fixture remains at this checkpoint. Always inspect the newest private run journal; never resume a deleted run or infer financial import from account discovery.

Prepare one fresh source-pinned fixture under the existing resource lock. Genuine browser registration/login → fixed enroll → UI-created one Owner workspace → durable arm must precede acquisition. Complete preparation first, then perform a fresh normal login as the same canonical actor immediately before opening one Quiltt attempt. The300-second BFF and connector attempt lifetimes are unchanged. An issued attempt is nonce/session-generation bound: re-login is not an attempt-resume mechanism. Unknown acquisition requires owned reconciliation/cleanup before another Profile.

After successful hosted exit, verified PLAID inventory and normal account discovery,
open **Connections** and explicitly **Check provider status** on the owned source.
Require an actual current acquisition-enabled observation; unknown/disconnected
remains closed. Checking reads server-only metadata and never requests a bank
refresh or substitutes a SQL-written status. Do not use manual `SYNCED` as setup.
Only then the fixed no-argument `prepare_import` operator command creates one
immutable UID10001/mode0600 descriptor. Open `/api/__owned/p225/import` in the
same genuine selected-tenant browser. This page is explicitly an isolated test
carrier, not the product import UI. Click **Import Sandbox transactions**, execute
the fixed `execute_import` operator command, then click **Check import status**
after completion. Inspect actual authorized account/history/balance UI. The first
completed status establishes the private source fingerprint. Click **Read the same
Sandbox source again**, execute the fixed command again, and verify the second
status reports unchanged canonical records and zero newly created transactions.
No identity/source/run selector is accepted from the browser body. A fresh login
after completed connection/discovery may re-establish ordinary current access as
the same actor; it cannot revive an expired connector attempt.

Run 13 reached the authenticated helper and observed 14 balances plus 275
canonical transactions before a temporary failure. Treat running or incomplete
history as partial even if the count is nonzero. Require a scheduled receipt
after each balance commit. Only a completed first run with that receipt can
establish the comparison baseline. The isolated executor now allows one
retry inside the same delivery only for an explicit SyncTemporaryFailure.
It waits the supplied delay, rechecks the descriptor and uses the same
restricted claim and checkpoint. Failed calls consume the original 20-call
budget. The 120-second limit and descriptor expiry still apply. This does
not permit resubmitting an unconfirmed action. Reconcile and clean on failure.

Owner requests use the existing authenticated BFF/current tenant/Origin-CSRF/session-generation and Owner proof for scheduling and balance prepare/fetch/current commit. Transactions use the real restricted fincopilot_worker login and existing canonical execute_page/runtime readers. There is no broker, Celery delivery or hosted-webhook claim from this direct DB executor. The separate mandatory broker regression remains separate evidence. An exact durable fixed-request sync_run fences uncertain acquisition after process loss; recovery is cleanup-only and never reactivates this interface.

The new fixture-only `Caddyfile.quiltt-hosted` overlay routes precisely the
helper prefix to the existing API on the same8082 web gateway; every other web
path retains its normal destination. The ordinary product Caddyfile, published
ports, networks, cookies, Origin/CSRF/session checks and resource limits are
unchanged. The prior run11 operator briefly forwarded its existing loopback port
to the owned private API listener8081 to distinguish Next404 from the real helper
failure; that tunnel is closed and this workaround is not the normal run path.
The descriptor expires after600seconds and must not be rewritten/extended to
recover a failed run. Reconcile and clean the exact owned run instead.

The helper is mounted only in this opt-in hosted fixture after native privacy initialization. Default/product routes and environment-file key contracts are unchanged. The independent worker secret stays in private custody; only its principal UUID is added to the recovery metadata, with old three-field metadata still accepted. Cleanup revokes exact configuration/principal, clears owned session escrow and stops the API/private executor before any remote Profile deletion. Failed/unknown cleanup retains the sole SQL/key/journal state. Do not create a replacement Profile, retry unknown mutations, claim bank import from account discovery, or treat fixture HTTPS responses as hosted provider proof.

## Hosted helper permissions and retry boundary

For the isolated Linux checkout use umask 022 for tracked public source
only, then restore umask 077 before creating private run files or logs.
The read-only helper bind mount must be readable by API uid/gid 10001.
The preflight checks ordinary owner, group or other read bits without
changing permissions. Never apply a recursive permission change to the
checkout or run directory. Reconcile an interrupted browser attempt
through the owned cleanup command. Do not extend the session or resubmit
a request whose outcome is unknown.
