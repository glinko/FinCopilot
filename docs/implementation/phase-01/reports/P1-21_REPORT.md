# P1-21 — Privacy and Data Lifecycle

Status: completed; implementer_verified at `4ee0c060127f8053dfa18cdc135666b23ab7b955`.
See the final combined-source closure/evidence below; historical checkpoints remain.
Base fc54fd83b2dd0c4229a1d6393d0d4d14a736d328. Branch codex/p1-21-privacy,
owned worktree p121-privacy/FinCopilot. No original-root user edits are touched.
Original assignment excludes external erasure, new infrastructure, push, deployment or next phase; delegated source closure is recorded below.

## Current state

Approved ADR-023's bounded synthetic Owner-workspace/recipient export and erasure
lifecycle is implemented and verified. Final native evidence and delegated closure
are recorded below. External deletion/backups remain explicit manual stages, and
sequential same-workspace restore conflicts require operator forward repair. No
production retention/right or live activation is inferred. Earlier proposal or
verification-pending checkpoints are preserved history.

## Audit, baseline and scope

Read effective AGENTS0.5, vision, execution/documentation/planning protocols and
report template; P1-21 spec/Phase1 privacy requirements, reconciliation including
P1-DEC-03, accepted tenant/source/projection contracts and current consent,
session/OIDC, worker/event, source storage and bounded synthetic reset code.

Reuse explicit financial_data/synthetic_demo consent and current tenant/session,
source Owner and recipient grant boundaries. Existing disconnect is not erasure;
owned demo reset is not a general privacy delete. Current export/delete jobs,
download authorization, step-up and restore suppression are missing. Existing
domain event deletion receipts do not prove complete erase or backup suppression.

The source-workspace slice is explicit, not account-granular consent/deletion or
tenant-wide erasure. One current ADR-022 projection may be exported only with its
eight approved fields; a recipient never deletes a source. Shared canonical or
foreign-owner references require scoped preservation/conflict, never a broad sweep.

Actual Windows baseline with owned API/domain paths on sys.path:
`C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -c "import sys;
sys.path[:0]=['apps/api/src','packages/financial-domain/src'];import pytest;
raise SystemExit(pytest.main(['-q','tests/backend/unit/test_privacy.py',
'tests/backend/unit/test_identity.py','tests/backend/unit/test_domain_events.py']))"`:
exit0,49 passes/5.61s. This does not replace native PG, broker or actual OIDC evidence.

## Plan, coordination and decisions

1. Inventory source/derived/provider/work/usage data and exact erasure/export scopes.
2. Root owns the concrete ADR-023 decision; independent pure receipt validation
   and stage-state checks may proceed before its required response. Dependent
   reauthentication/storage/erasure policy is not inferred from elapsed time.
3. After approval, append p121_0030 after usage agent's p122_0029; preserve all28
   applied migrations and timeouts. Root integrates and runs native migrations.
4. Implement action-bound actual OIDC proof, protected async job/export/download,
   current authorization at every stage and explicit partial erasure outcomes.
5. Verify real restricted DB, worker delivery/revocation, current grant/source
   negatives and restored-old-snapshot replay from an independent authority.

Root owns app.py/router registration, global manifest/progress/roadmap, generated
OpenAPI/client, shared harnesses and native resource lock. P1-22 owns usage0029
and provider transport instrumentation. Usage events/policies/rates are erased by
exact tenant/workspace scope, with no new post-erasure retention right. P1-24
owns deterministic fault scenarios and independent oracles, not privacy SQL.

ADR-023 is maintained by the coordinator in its integration worktree. At this
checkpoint it remains proposed. No artifact/key directory or production service
is provisioned. Existing BFF key is not silently repurposed for financial exports.

## Current independent deliverables and checks

`privacy_lifecycle_contracts.py` defines closed action/scope/job/stage receipts
without retention defaults or persistence. It rejects account/tenant-wide/source
selectors on a recipient projection and deletion of a projection. Pure deletion
status cannot promote local success over an unverified external/backup stage.
No financial payload, storage path/key, public download URL or requester identity
is included in a job receipt.

`test_privacy_lifecycle_contracts.py`:10 passes/0.13s using the owned source;
both new Python files formatted. These checks do not claim runtime lifecycle,
authorization, step-up, artifact, provider or restore completion.

## Documentation and rolling-wave impact

Create/update privacy lifecycle/retention/consent/security and recovery runbooks,
API/UI contracts, actual task evidence; root updates shared coordination and API
generation only after integration. Data inventory must include P1-15 enrichment,
P1-16 decisions, P1-17 grant/snapshot/revocation, P1-18 events/receipts and P1-22 usage.
No retention duration, production/legal right or external deletion SLA is inferred.

Phase1 current accepted source has20 closed steps/26 visible; mandatory denominator
and percentage remain unknown. This task is not yet completed. PLAN-02-001 and
PLAN-03-001 planning remain proposed; privacy/export/grant lineage affects their
analytics/evidence inputs. P1-25/26 retain integrated/independent phase closure.
No Phase2 execution or CSV P1-23 selection is authorized by this batch.

## Remaining evidence and handoff

ADR-023 actual decision; implementation, real HTTP/DB/broker/OIDC/export expiry,
scope isolation and restore anti-resurrection; full combined regression and final
documentation/source verification remain. No mandatory item is relabelled passed.

## Independent storage mechanics checkpoint

`privacy_storage.py` adds independently configured AEAD chunk binding and a private
HMAC-chain journal with a separately held signed head. All TTL/capacity parameters
are explicit caller configuration, with no activated endpoint/policy defaults.
The latest head rejects an authentic older/truncated/reordered/tampered chain.
Write-ahead append/fsync precedes head seal; a missing/mismatched head fails closed.
Explicit operator bootstrap is never invoked by an application route. Private
file checks require native no-follow/owner/mode bounds; config rejects BFF-key
reuse and duplicate JSON keys. No BFF/session secret is reused or logged.

Independent custody remains essential: cryptography cannot detect coherent
rollback of both the chain and the separately trusted operator head/key custody.
The financial backup must not overwrite that authority. Direct operator DB
permission changes need recorded journal/reconciliation in the restore runbook;
no claim covers arbitrary bypass of that operator process.

Windows owned-source combined checks:15 passes/0.34s,2 explicit POSIX file-boundary
omissions (native O_NOFOLLOW unavailable). Those two tests must run on Linux;
they are not reported as passes. Full Linux-platform mypy:126 modules clean.
Initial Ruff found two new test import ordering issues; fixed those imports and
all four new Python files now pass Ruff. No legacy baseline or exclusion changed.
The proposed ADR-023 response and dependent runtime work remain outstanding.

## Approved runtime implementation checkpoint

Maintainer approved the bounded ADR-023 Sandbox policy via the root coordinator.
Earlier proposal-pending paragraphs above are historical checkpoints. Current
draft implements signed OIDC auth_time reauthentication, a five-minute single-use
exact action proof, authenticated current-authority export downloads with encrypted
chunks and at-most-one-hour expiry, separate local/external/backup receipts, and
write-ahead source/projection revocation and deletion suppression. No new external
destructive provider call or backup erasure claim is activated.

Migration p121_0030 follows coordinated P1-22 p122_0029. Initial collection before
that dependency existed failed with KeyError p122_0029; authorized dependency
cherry-picks resolved collection. P1-22 commits are dependency parents, not
P1-21-owned implementation. Shared worker transaction guard is supplied by root
and retains authority through the actual DBAPI commit boundary.

Current owned Windows checks: Ruff passed; Linux-platform mypy checked134 modules.
Last relevant privacy/identity/OIDC/contracts/storage run:64 passed and2 explicit
native POSIX omissions. Root previously ran17 pure privacy/storage tests on native
Linux with zero skips. New migration/worker SQL, HTTP proof flow, broker delivery,
actual expiry and restored database behavior remain unverified at this checkpoint.
They require root native integration.

The erasure walker uses bounded child-first stages. Workspace shells, minimal
authority receipts and profile cleanup coordinates retained for pending external
action do not imply provider erasure. Cross-workspace canonical links, transfers
and allocations attributed to another Owner cause an explicit scope conflict.
Staging accounts, encrypted browser session tokens and connector attempts are
inside local cleanup, together with source facts, derivations and usage ledgers.
No SQL timeout was increased.

OIDC reference: OpenID Connect Core1.0 sections3.1.2.1 and3.1.3.7
(https://openid.net/specs/openid-connect-core-1_0.html): max_age0 requires signed
auth_time. Fresh iat alone is not accepted; missing, boolean, old or future
auth_time is denied, preserving signature/nonce/issuer/audience/PKCE/same-subject.

## Current source/test handoff

Owned implementation commits include ba5588f (core),05389c6 (first actual DB/BFF
tests),7fdc717 (Privacy Center/hosted helper/projection coverage),d2745fe (owned
watermark schema),422dc35 (bounded durable children),62e8a74 (repeat revoke),
4068d52 (actual worker aggregates/runbook),6ce8a97+79f7099 (Mock vs external),
eba4c1f (independent facts/shared profile) andba5622f (immutable consent fixture).
Shared root guard/API/generated-client and P1-22 commits are coordinated parents,
not duplicated P1-21 changes. No main/push/deploy was performed by this agent.

The first native clean migration reported42501 creating the watermark in infra.
It was an actual failure, not accepted evidence. The fix creates private
app.privacy_authority with FORCE RLS/revoked app access; no infra privilege was
expanded. Subsequent root native migration and runtime results are pending.

Latest owned commands, all exit0:

- python -m ruff check apps/api/src tests/backend:passed.
- python -m mypy --platform linux:135 source files clean.
- pnpm --filter @fincopilot/web typecheck:passed.
- pnpm --filter @fincopilot/web lint:0errors,1pre-existing unused variable warning
  in tests/review-profile.mjs:211. No new lint exclusion was introduced.
- Owned pytest privacy/identity/stepup/contracts/storage/worker_guard/admission
  unit selection:97passed,2explicit POSIX skips on Windows/13.06s.
- pytest tests/backend/integration/test_privacy_lifecycle.py --collect-only -q:
  10collected/2.60s. Collection is not native execution evidence.

Integration assertions cover actual BFF/Redis/PG authorization, signed fresh
auth_time/same actor/exact action/one-use+idempotency, current session generation,
encrypted export/download/expiry, restricted app and worker privileges, wrong
worker/claim, exact eight-field recipient projection and source denial, source
revoke before erase, canonical/private scope protection, another Owner and same
Owner other-workspace facts remaining unchanged, staged Sandbox token/account
cleanup, shared Profile preservation/manual external stage, and independent
source/projection replay with source consent still active. The HTTP fixture mocks
only the synthetic IdP exchange transport and validates actual RSA tokens; it
must not be described as genuine hosted Keycloak. The separate native browser
helper apps/web/tests/privacy-lifecycle.mjs forces actual hosted password login,
checks prompt/max_age/PKCE, creates one request through the UI and verifies mobile
layout. Root owns its execution and actual private pg_dump/pg_restore proof.

| Obligation | Candidate implementation | Required integrated evidence |
|---|---|---|
| Current source/grant export authority | Fixed current proof inapp.privacy_scope_authority; actor-bound protected downloads | Native10cases + hosted OIDC |
| Exact money/unknown values/provenance | Allowlisted NDJSON sections; strings for minor units/Decimal estimates; no currency aggregation | Native source/projection assertions |
| Step-up and reuse prevention | Signed auth_time, exact server-only proof, existing locked BFF +Redis CAS | Unit negatives + actual callback + hosted password |
| Restricted asynchronous work | Registered principal/claim/generation; fixed private SQL; separate privacy queues | Native DB + dedicated broker workload |
| Erasure/partial provider+backup outcome | Bounded ordered walker; local/external/backup states; shared-profile manual stage | Native full graph + current worker/broker regression |
| Restore anti-resurrection | Independently held signed head/journal, configured admission/worker transaction guard, explicit trusted replay | Old DB dump/restore + stale worker + source/projection tests |
| Migration and documentation | p121_0030 after p122_0029; approved ADR; PRIVACY_LIFECYCLE runbook | Clean/supported upgrade/recovery/full combined checks |

No test count, hosted provider result or full phase closure is inferred from
source or another agent's unverified claim. P1-25 must consume the current
source-bound evidence, with phase P1-26 independent acceptance retained.

## Safety corrections before native completion

Native first focused run from root:28passed,3failed/33.01s across31selected
cases; all18usage and4worker-guard cases passed. Owner export succeeded but
found duplicate no-store headers (root middleware correction); the old-consent
fixture correctly hit immutable UPDATE protection (ba5622f restores its previous
row without changing that guard); Owner erase raised an unresolved native SQL
error. Root is retaining failures and rerunning with closed diagnostics. None
of those failures is counted as successful verification.

Further source audit found and fixed an existing token-cleanup obligation:
erasing encrypted live Connector escrow before approved revocation would remove
the material needed by existing cleanup. Candidate1b46bb0 preserves pending
escrow/attempt, leaves local running/retry_required, and defers with bounded
worker retries plus explicit Owner redispatch. The existing cleanup service alone
performs approved token revocation; no new provider destructive API is activated.
Candidate21f709f adds actual synthetic Port failure/recovery assertions and an
early cross-Owner conflict denial before action proof/journal/fence changes.
These bring collection to12targeted cases, not12native passes.

## UI and transaction coordination checkpoint

Owned5b40cef frontend verification: pnpm --filter @fincopilot/web test completed
exit0,20files/118tests/112.50s. The original5consent permission tests remain;
6independent lifecycle UI tests verify partial stages, exact reauthenticated
action despite form drift, tenant/generation late-result suppression, stale
artifact rejection, safe failure payloads and current private download URL
release without browser storage. Typecheck passed.

Native erasure42703 was traced to querying nonexistent webhook_subscriptions
binding_id. Candidate05746d8 preserves that configuration-level subscription,
clearing only selected-source deliveries/events. Shared subscription retention
is required for other source workspaces, not permission expansion. Root's next
source-pinned native run must verify the correction.

Root identified/accepted the HTTP authority transaction race and owns the async
financial Engine guard. Storage candidate95c98d0 supplies exact-control reentrant
leases scoped to one asyncio Task and OS thread, physical flock retained through
the last nested transaction/pool lease, no cross-Task/thread borrowing and no
ContextVar token reset across SQLAlchemy greenlets. Four actual POSIX cases were
added; Windows selected storage/worker guard checks12passed,6explicit POSIX
skips/0.43s; root Linux execution remains mandatory. Ruff and mypy135passed.

Idle expiration candidate11c71ad uses only the existing dedicated privacy worker
parent timer (10seconds,25expired jobs maximum per tick), a fixed registered
principal assigned-tenant capability and the same verified authority guard.
Exact download expiry is independent of worker availability; no physical-purge
outage SLA or new service is claimed. Root/P1-22 own actual idle CLI proof.

## Restricted audit compatibility checkpoint

Root native full-backend candidate stopped after261passes/44known dedicated
broker omissions/305.29s. Plain Owner erasure passed after the webhook-column
fix. The fuller shared Sandbox graph exposed42501 in generic privacy audit: an
actual restricted privacy worker was not an authorized generic audit actor.
This is a retained failure; golden/clean/restore profiles did not run afterward.

Candidates5d62fef+86ddcce retain generic privacy_record_event policy and normal
app/operator audit branches. Private FORCE-RLS staged erasure receipts authorize
only actual job-scoped DELETE of closed binding/profile_scope/profile_lease/
connector_attempt/connector_account objects. Exact workspace/object/job/claim/
principal generations/backend/xact and current fenced Owner authority are
revalidated; deferred verification prevents a partial prepared receipt commit.
No trigger is disabled, no Owner GUC is impersonated and no general worker table
permission is added. Other Profile/context/configuration operations remain denied.

Native tests now collect17cases, including missing/foreign/stale-claim/stale-
registration proof faults injected by a temporary, scoped maintenance trigger
(no worker EXECUTE/DML/SELECT grant), an actual generic active worker without
privacy registration, and failed unverified-receipt commit. Native execution of
these corrections remains with the coordinator. Ruff and mypy135passed.

## Bounded recovery handoff

Repeated sequential workspace erasures may meet an earlier active fence when
replaying a snapshot older than both. Current behavior is conservative denial,
not exposure or automatic replay supersession. Explicit operator forward repair
must preserve all intents, receipts and external/backup obligations. Record this
case in P1-25 recovery coverage; do not claim general unattended restore recovery.
No new replay conflict-resolution policy was implemented in this batch.

## Integrated source-pinned verification checkpoint

Root integrated the bounded API readiness-budget change as28608fa, with shared
HTTP/worker guards under root486ca2b. Root reports actual Linux guard-unit proof:
9passed/0.50s, zero skips. Its Windows guard/storage selection:47passed,9explicit
POSIX skips/1.83s; Linux-platform mypy137and Ruff passed. These are selected
checks, not full backend/PG/broker/hosted OIDC completion. The required current
CI selection now includes55cases including5erasure-audit negatives;14repository
structural checks passed. No Actions or deployment result is inferred.

Current native Owner/HTTP, focused lifecycle, clean/recovery, actual private
dump/restore, broker/idle expiry and hosted OIDC evidence remains pending. Source
edits are held while the coordinator verifies the intended revision. All prior
failure history remains above; this report does not close P1-21 prematurely.

## Native integrated checkpoint:1a5253d

The coordinator reports actual source-pinned native verification, strict XML
checked: full backend units782/782passed, zero skips/53.05s. Focused integration
40/40passed, zero skips/61.77s:18P1-22usage,17P1-21lifecycle,4worker-authority
and1configured HTTP transaction case. All5staged-erasure audit negatives now
pass, together with actual restricted generic-worker denial, shared Sandbox
Profile preservation and live token-escrow failure/recovery assertions.

The configured HTTP case verifies all3concurrent financial readers return200,
transaction authority stays held through completion, and failed durable intents
quarantine financial processing. Earlier native28608fa also verified dependency
unavailability returns readiness503while liveness stays200. The previously
observed42702 came from duplicate SELECT output names j.id/source id under
unqualified ORDER BY id; explicit source_row ordering corrected it.

These results use isolated synthetic PostgreSQL/Redis and the synthetic provider
port. They are not hosted Quiltt/provider-erasure evidence. Clean creation, real
private dump/restore, full integration regression, actual broker/idle artifact
expiry and genuine hosted OIDC remain pending at this checkpoint. No task or
phase closure is recorded before the coordinator's remaining mandatory checks.

## Actual clean creation and private backup/restore proof

Source1a5253d coordinator invocation completed exit0. In addition to782units
(53.05s) and40focused PG cases(61.77s), clean migration passed1case/2.22s and
privacy-restore preparation passed1case/4.91s, strict XML with zero skips. The
coordinator then ran an actual private pg_dump, applied newer suppression,
renamed the old database, restored that older dump with pg_restore, and ran the
restore verification. Both suppression and restored-database verification passed.
This is actual isolated synthetic backup/restore evidence, not only the earlier
row/head simulation. Independent journal/head custody was retained outside the
financial snapshot; no general unattended or conflicting-history recovery is
claimed.

Evidence log: deployment-records/p12124-focused-recovery.log in the coordinator's
local verification records. Dependency-down checks still produced readiness503
and liveness200; the coordinator verified owned resource cleanup.

Current full/golden/legacy recovery regression at sourcedce3239 is in progress.
Actual broker/idle expiry and genuine hosted OIDC remain mandatory outstanding
evidence. Runtime source is unchanged while those checks run; P1-21 remains
in_progress rather than falsely closed from this successful checkpoint alone.

## Documentation lifecycle reconciliation

Updated DATA_RETENTION.md, CONSENT_MODEL.md, ACCESS_CONTROL.md and THREAT_MODEL.md
with concise current P1-21/ADR-023 sections and links to the maintained lifecycle
runbook/evidence. Earlier handoff text remains historical. Current source Owner
workspace/recipient8fields, fresh OIDC/action TTL/artifact expiry, private key
activation, independent journal/commit guard, restricted verified worker receipts,
manual provider/backup stages and conflicting sequential replay limitation are
now reflected in those authoritative security documents. No new policy, duration,
role or runtime change was introduced by this documentation reconciliation.

## Actual broker publication regression and correction

Native source988b6fb reached314passes before failing at451.64s: PrivacyPublisher
raised Celery QueueNotFound for fincopilot.privacy_export.v1. Physical AMQP queue
declaration had not populated Celery's separate route registry while automatic
queue creation was correctly disabled. OIDC/preview checks did not run afterward.
This is a retained actual failure, not successful broker evidence.

Candidatefb12f8f registers the declared closed queue set and exact task/queue/
direct-exchange routes in the publisher, with persistent JSON protocol2 delivery
and ignored results. Missing-queue creation remains disabled. Two meaningful
contract tests use actual Celery send_task routing and Kombu memory transport,
then read both action messages and assert exact opaque body, redacted argument
headers, persistence, exchange/routing key and unknown-queue denial. They do not
stub send_task and are not reported as RabbitMQ tests. Owned checks:2passed/3.10s,
Ruff passed, Linux-platform mypy135passed. Actual dedicated broker/idle expiry
rerun remains with root. No migration or financial initial-sync file changed.

Root separately reports native golden proof at99f22bc passed. Its exact count/
command and final combined regression evidence remain in coordinator records;
no broader passing claim is inferred from that notification.

## Actual RabbitMQ, dedicated CLI and idle expiry proof

Coordinator source53aded2 focused broker invocation completed exit0. Full Linux
unit selection784/784passed, zero skips/52.23s (strict XML). Both required real
RabbitMQ/dedicated CLI cases passed, exact2/2and zero skips/104.88s. They verify
actual publication/consumption, idle artifact expiry while the export queue is
empty, and privacy deletion despite financial acquisition budget/history backlog.
Source hash and owned resource cleanup were verified. Evidence log:
deployment-records/p12124-focused-broker.log.

This supersedes the earlier QueueNotFound failure for that tested publisher
revision; the failure history above remains. The memory-transport unit cases are
still distinguished from this genuine isolated broker execution. No external
provider/Profile financial erasure or backup retention SLA is inferred.

Actual hosted OIDC, preview and full519integration regression are running at the
same source. Their outcomes remain pending, so no final P1-21 or phase closure
is recorded from the focused broker success alone. No runtime source change was
made while this verification ran.

## Configured HTTP resource-order correction and actual verification

Hosted OIDC source53aded2 failed before the P1-21 screen: selected-tenant
mismatched-selector metadata returned503rather than expected404, despite
positive tenant access and four concurrent session reads passing. Earlier
invalid cross-module control fixtures had separately created a fresh journal
against an advanced shared DB head; root centralized that session fixture. This
new failure had no head mismatch or actor/OIDC policy drift. Deterministic native
source51b1b44 reproduced exempt metadata503when three financial SQL waiters held
all pool slots before waiting for authority. Both failures are retained evidence.

Root fixce60c0d adds PrivacySession first-SQL authority acquisition before pool
checkout. Engine head verification remains authoritative and independently
leased. Root transaction end follows actual connection cleanup; close/invalidate/
reset finally paths prevent a leaked pre-checkout lease on RuntimeError or
cancellation. Pool3/max_overflow0/pool_timeout0.5and SQL1500/lock1000/idle5000ms
limits are unchanged. No actor, tenant, consent, session/token or proof policy
was changed; no test retry or softened404assertion was introduced.

Actual nativece60c0d:784full units passed/50.61s;45focused PG cases passed/65.60s,
zero skips (18usage,17lifecycle,4worker guards,6HTTP resource/authority cases).
The reproduced metadata503now returns404. Physical cleanup/cancellation and
pre-connect-fault cases verify lease release. Privacy restore preparation passed
1case/5.42s and actual dump/new suppression/restore/verification passed again.
Dependency-down readiness503/liveness200and owned cleanup were verified.
Fresh hosted OIDC, preview and full524integration regression are in progress
at that source; no successful outcome or final closure is inferred before they
finish. This checkpoint changes documentation only.

## Genuine hosted OIDC and privacy UI verification

Coordinator sourcece60c0d verify-tenant-identity.py completed exit0 against the
actual isolated Keycloak and browser. Existing real PKCE/registration, tenant A/B
settings404, session rotation, Owner/recipient/subset/revocation, Redis TTL,
logout and replay checks all passed. New P1-21 UI coverage passed forced password
reauthentication with signed auth_time, one-use action authorization creating
exactly one queued export request, and mobile layout. This is genuine hosted
identity evidence, distinct from the synthetic signed-IdP exchange used by the
17PG lifecycle cases. It is not a live financial-provider or provider-erasure test.

Evidence log: deployment-records/p12124-guarded-identity.log. Root verified the
unchanged web source fingerprint/cached build and all owned cleanup. No test
assertion, retry, pool timeout, SQL timeout or identity rule was weakened to fix
the earlier53aded2 metadata503failure; that failure remains documented above.
Preview and full524integration regression are still running. This checkpoint
does not prematurely record complete P1-21/phase acceptance or deployment.

## Strict preview fixture and verification checkpoint

Nativece60c0d preview first reported10passes/2failures because the strict preview
stub did not recognize the new read-only privacy jobs/action requests (four
unexpected reads per affected case). Root fixture-only664d2c3 now returns the
current tenant's empty typed job page and action404under the same tenant/session
generation guards. Unknown POST mutations remain forbidden; assertions were not
weakened. Actual verify-tenant-frontend then passed12/12in1.1minutes, with owned
cleanup verified. Production API/web source is unchanged fromce60c0d, so genuine
hosted OIDC evidence remains source-compatible.

Legacy restore and full524integration regression are still running. Preview
fixture success does not replace real financial/privacy API, hosted identity,
broker or final regression evidence. No runtime source or acceptance state was
changed in this documentation checkpoint.


## Verified combined source and delegated closure

Closure mode: implementer_verified under [STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md).
Verified implementation/harness revision: `4ee0c060127f8053dfa18cdc135666b23ab7b955` on
`codex/p1-21-24-integration`, basefc54fd8. Product API/web/locks/migrations are
byte-identical to testedce60c0d; only harness/preview fixture/documentation changed
after that checkpoint. No unresolved departure from the approved bounded plan or
new approval remains. Earlier pending/failing checkpoints above are history.

Actual final evidence:

- Full Linux units784pass/50.61s atce60c0d, zero skips; Ruff and mypy137modules pass.
- `scripts/verify-workers.py`:524 actual restricted PG/RabbitMQ/worker cases pass
  in1002.27s at4ee0c06; zero skips, strict named evidence and installed-source
  fingerprint verified. This executes every integration case except the separate
  exact golden and supplies the full combined regression. Earlier current600s and
  worker900s aggregate failures remain failed attempts, not re-labelled passes.
- Focused45PG/65.60s includes18usage,17lifecycle,4worker authority and6HTTP resource/
  cleanup cases, zero skips. The reproduced metadata503 becomes expected404 with
  SQL/lock/pool limits unchanged.
- Exact10000/two200-page golden passes462.98s at99f22bc; all identities, money,
  versions, events and replay hash verified. Its writer/test/oracle/migrations
  remain unchanged in the final source.
- Real Keycloak forced reauthentication/signed auth_time/one-use job/mobile and
  all prior Owner/recipient/A-B/CSRF/registration/logout/TTL flows pass atce60c0d.
  Strict preview12/12 passes1.1min at664d2c3;118web unit tests and production build
  remain applicable to identical production frontend/client inputs.
- Clean migration1/2.22s without optional worker role; genuine privacy dump/restore
  prepare1/5.42s plus suppress/restore/replay/verify pass. Legacy0006 recovery
  checkpoint1/1.33s and protected0031 upgrade/idempotence, owner/ACL/data/RLS pass.
  Owned database-loss503readiness/200liveness and all resource cleanups pass.
- Full task secret deltafc54fd8..4ee0c06 has zero findings with unchanged detector;
  adjacent generic-key and synthetic-canary negatives still reject. Repository
  syntax/link/hygiene739files passes. Final closure metadata is checked separately.

Native logs: `/srv/fincopilot/deployment-records/p12124-long-workers.log`,
`p12124-session-guard.log`, `p124-final-golden.log`, `p12124-guarded-identity.log`,
`p12124-final-preview.log`, `p12124-v2-recovery.log`, `p12124-source-quality.log`.
Operational focused helpers are recorded above; full standard harnesses remain
reproducible from the repository. No Actions/main push/application deployment or
new provider/worker activation was performed. Phase1 remains open with23 closed
steps/26 visible and an unapproved numerical mandatory denominator. P1-26 still
requires independent phase acceptance; P1-25 is eligible on a fresh request.


## Final metadata verification and roadmap publication receipt

Completion source0e854a5f1645d36e54122ccafadfce09a87d33d6 passes native
`p12124-completion-check.py`:39 progress/publisher tests and12subtests/5.03s;
repository unittest125cases/2.588s, OK with one Windows-current-user-DPAPI case
omitted on Linux; OpenAPI equivalence and739-file syntax/link/hygiene pass. Full
fc54fd8..0e854a5 secret delta has zero findings, unchanged adjacent canary/generic
key negatives pass. Product inputs equal tested4ee0c06. Manifest23completed/26,
unknown denominator/percentage, P1-25ready/unstarted, P1-23pending and independent
P1-26 are consistent. All31 immutable migration hashes verified.

Standing roadmap-only authority was applied through the existing operation/sync
locks, archive/rollback and actual deployed-reader validation. Initial invocation
passed a short hash and failed the exact40-character revision assertion before
any lock/write; the corrected full reference succeeded without changing a guard.
At2026-12-08T18:37:34.225374Z, source0e854a5 replaced ancestor5d6ed79: live reader
confirms Phase1/P1-24,23closed/26visible, mandatory/percentage unknown, stale=false;
canonical HTTPS/roadmap200. Six healthy service IDs/images/start times and release/
deployment markers are exactly unchanged. Application remains P1-19 release
review-20261207-p119-91255b1/schema0028, with no application/provider/worker rollout.
Protected prior metadata and receipt:
`/srv/fincopilot/deployment-records/p12124-metadata-0e854a5f-publication`.
Actual log: `p12124-metadata-fullref.log`; completion log:
`p12124-completion-check.log`. This receipt resolves earlier final-metadata-pending
notes. The receipt-only documentation commit does not change the published source
or implemented/tested product. No GitHub push, main merge, Actions or fourth task.


## Maintainer acceptance and publication authorization — 2026-12-08

Maintainer accepted the delivered batch at revision9812b5426a3750977b536f11c3b7efbb08b258e4 and explicitly authorized push, main integration and deployment to fincopilot.rootnode.cv preserving review/synthetic. Historical implementation/test evidence and limitations above remain unchanged. Publication is separate from task acceptance; its actual outcome belongs in the new publication receipt. P1-23 and P1-25 are separately authorized next work, not included in this accepted runtime release.
