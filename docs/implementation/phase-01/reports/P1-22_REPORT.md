# P1-22 — Observability and Usage Control

Status: completed; implementer_verified at `4ee0c060127f8053dfa18cdc135666b23ab7b955`.
See the final combined-source closure/evidence below; historical checkpoints remain.
Base fc54fd83b2dd0c4229a1d6393d0d4d14a736d328; owned branch codex/p1-22-usage,
worktree p122-usage. Explicit maintainer-authorized parallel batch P1-21/22/24;
CSV P1-23 remains optional/out of scope. Root integrates shared app/manifest/API
generation and runs native checks. No infrastructure, paid calls or deployment.

## Audit, baseline and reconciliation

Read effective AGENTS0.5, task/phase §§1.23–24, execution/lifecycle/planning and
report conventions, accepted ADR-014/016 and actual P0-13/P1-12 source contracts.
Reuse closed private telemetry and existing monitoring definitions, P1-12 durable
coalescing/cooldowns/circuit guards and separate bounded queue consumers. Generic
provider usage/budget accounting is missing. Best-effort technical counters cannot
enforce durable quotas or establish financial effects/invoices.

Windows owned-source baseline: Python with apps/api/src and financial-domain/src
prepended on sys.path, pytest test_telemetry.py and test_initial_sync.py:27 pass,
one Linux-only omission/10.64s. A subsequent documentation read used a wrong0028
filename; corrected to p118_0028_demo_reset.py, no source or test changed for it.
No native test is claimed by this baseline.

## Plan and ownership

- Append p122_0029 after p118_0028; preserve all28 accepted predecessors. Private
  scoped usage reservations/outcomes, explicit policy windows and optional exact
  priced estimates. No invented rate, monetary cap or automatic activation.
- Instrument literal transport operations and retries; distinguish conservative
  pre-call reservations, actual local dispatch and completion/unknown outcomes.
  Prices, estimated amounts and invoice evidence stay distinct.
- Existing Owner/consent/source-worker proof governs financial reservations;
  revocation/deletion bypass financial quotas. No new operations role or public
  financial metrics API. Only closed low-cardinality labels and private dashboards.
- Coordinate with P1-21: usage events/policies/rates export/erase by tenant and
  workspace; no post-erasure usage receipt retention. Privacy agent owns0030,
  sensitive action proof and actual deletion/export worker capacity. Privacy
  stage/outcome metrics contain aggregates/timestamps only. P1-24 owns scenarios.
- Add exact arithmetic, network-attempt/redaction, policy concurrency/access and
  privacy bypass tests. Root performs actual PG/broker/restore/browser integration.

## Documentation and planning impact

Maintain PROVIDER_COST_MODEL, TELEMETRY privacy contract and monitoring/runbook
definitions, plus this report. Root owns shared ROADMAP/manifest/public curation.
Current phase has20 closed source steps/26 visible, no approved denominator or
phase acceptance. PLAN-02-001/PLAN-03-001 and HIST-04/07 remain planning input;
this task does not approve storage rights, retention, live prices or cadence.

## Core implementation and intermediate verification

Coreb11db7dbd03a3f6895dc37a6aa1d3dc452746ed1 adds private scoped tables and
explicit CAS policies, independent pre-dispatch reservation/closed outcome,
conservative budget accounting and exact integer/Decimal quote estimates.
Owner functions expose no direct table rights; the actual restricted worker
validates principal/run/nonnull lease/source proof. Generic app and sync-worker
entrypoints reject privacy operation names. Only a private no-EXECUTE function
can be used after P1-21 has independently authorized its actual privacy job.
No rate or cap is configured by default. No invoice evidence is fabricated.

Transport literal operations count actual retries and ancillary checks separately.
ProfileManager, Sandbox Connector start/completion, initial/incremental acquisition,
balance and enrichment install actual scoped contexts. Balance/enrichment
reprepare the expected proof before each dispatch. Metadata-only operations
retain their previous authority without an extra financial_data requirement;
bank/inventory/enrichment acquisition still requires independent financial consent.
An accounting failure after dispatch leaves charged unknown evidence and never
replays the call. Required token cleanup is not financial-budget-blocked. After
local erasure, P1-21 must not recreate usage rows for external cleanup; its own
minimal stage receipt records that later work.

Coordinator review found worker role provisioning is optional on a clean schema.
Fix238902075b052ee784d52b4ba49f1e88fa2b905f makes every worker-role GRANT/REVOKE
conditional; no role is created implicitly. Coordinator reported native integrated
sourcebe83610:20 usage unit cases pass/0.84s,9 focused real PG cases pass/9.36s,
clean1/2.72s without a worker role. Evidence is supplied by the coordinator in
/srv/fincopilot/deployment-records/p122-first-check.log; this agent did not run
remote tests and does not claim later source was covered by that first result.

Initial owned-source local Ruff and Linux-platform mypy pass126 modules. Targeted
usage/Quiltt/profile units80/80 pass2.03s. Expanded local suite initially gave
177 pass,1 Linux omission and1 failure: the existing HTTP webhook fixture's
static key expired2026-12-08T12:00Z while the real route clock was later that day.
Production key-expiry verification was correct. With coordinator approval, only
that HTTP fixture now selects a current bounded1-hour key window; static HMAC
vectors, explicit expired-key/replay negatives and production time checks remain
unchanged. Repeated broad subset:178 pass/1 Linux omission/12.65s. A later focused
subset including exact-cost and balance-unit tests passes73/1 Linux omission/8.75s.
The omission is actual Linux prefork/tmpfs evidence, not a claimed native pass.

## Runtime completion candidate and review findings

Commit79bba43882eaa73c9c3ea2387f9e57d3b226e64f plus
413ac6d5b1e8b55a29d5c2cdbaa1e500a3593354 is the stable runtime candidate:

- A peer source review caught reuse of a quote version in another operation with
  a different currency/provenance. Added version-wide immutability and defensive
  selected-rate currency check before cap arithmetic, plus two actual PG negative
  cases. No mixed-currency cost sum or unknown-price zero substitution is allowed.
- The peer confirmed active Sandbox issue/check/inventory paths needed their own
  meter after a nested ProfileManager context returns. Both start and complete
  now install the verified workspace/config context; cleanup remains independent.
- ACCOUNTS explicitly retrieves balances and is measured as balance; CONNECTOR
  remains inventory. A transport test asserts those two distinct units.
- Decimal estimates are constructed exactly from integer digits/exponent, including
  a low-precision caller context. No money conversion uses float or rounding.
- A private worker function returns only assigned-principal sync/webhook counts
  and oldest actual local timestamps, with actual login/principal/tenant checks.
  Sync dispatch samples it. Failure emits unknown/-1, not fake zero. P1-21 owns
  the equivalent authorized privacy-job counts and actual reserved capacity.
- Real sync worker runtime can attach the existing private telemetry monitor and
  uses fresh opaque technical spans. Only configured queues are observed passively.
  No collector/queue/consumer is created merely for monitoring, and historical
  consumers cannot register another service's privacy task.
- Literal provider attempt metrics, technical webhook/sync/quality evaluation
  duration/errors, private dependency privacy, closed queue/kind labels,12-panel
  dashboard and9 development investigation rules are included. No operational
  view is a tenant financial grant. Quality has no invented durable queue, and a
  local pending age is not trustworthy source freshness or a deletion SLA.

Peer read-only recheck at413ac6d confirms the quoted currency, connector, balance
and exact-Decimal fixes in source and found no additional confirmed bug in those
paths. It did not execute tests or accept the step/phase.

Current tests/backend/integration/test_provider_usage.py collects exactly18
cases, with no new permitted skips. It includes actual restricted SCENARIO worker
login, nonnull/wrong lease, tenant/principal/source-consent and forged privacy-op
negatives; no broker connection is created. The existing isolated coordinator
harness provides FINCOPILOT_SCENARIO_WORKER_DATABASE_URL, falling back to the
existing dedicated worker URL in the full broker profile. Local collection exits0;
latest native execution is pending. Unit module now25/25 passes1.48s, covering
all legal provider label combinations within the1MiB collection bound, collector
failure preserving successful outcomes, scoped-context isolation, private errors,
actual retry accounting, exact prices and denial-before-network.

## Contracts, rollback and handoff

Migration p122_0029 follows0028 and preserves all28 immutable predecessor files.
Do not downgrade away usage evidence: revert compatible callers or forward-fix,
with protected restoration verified by the coordinator. Private usage tables are
included in P1-21 export/erase by tenant/workspace; no post-erasure receipt
retention is introduced. A missing finish row is never recreated. Quotes are
immutable within a version; every policy update is explicit CAS with a new
window/cap or selected card. No provider call, default budget, commercial right,
production role, public metrics route or infrastructure activation is approved.

The new [provider cost model](../../../providers/PROVIDER_COST_MODEL.md), telemetry
privacy addendum and operations runbook distinguish durable reservations, observed
transport attempts, compatible exact quotes and absent invoice evidence. Dashboard
and alert definition tests are not a running Prometheus/Grafana or delivered alert.
P1-21 + P1-22 combined broker fault/pressure evidence must prove deletion/export
capacity cannot be starved or budget-blocked. Root retains shared OpenAPI/client,
manifest/roadmap, native checks and final source acceptance/publication ownership.
No push, merge, deployment or independent phase acceptance was performed here.

## Current remaining evidence

### Native workload timestamp correction

Coordinator-native candidate `07f7b38` produced 32 passing and one failing case
in the focused combined profile: usage workload observation raised SQLSTATE
42703 because `app.sync_work.created_at` does not exist. Evidence supplied by
the coordinator is `/srv/fincopilot/deployment-records/p12124-third-check.log`;
the other 17 usage cases passed, but that result does not establish completion.

The unaccepted p122_0029 sampler now joins existing sync work/runs by tenant,
binding and run. It counts every active assigned work item and uses persisted
`sync_runs.started_at` only when every such run has started. An unclaimed run
has no recorded creation/start time, so its oldest timestamp stays unknown;
mutable retry scheduling time and observation time are not substituted. The
existing PG case now verifies this pending-to-started transition and compares
the emitted epoch with the recorded run start. No predecessor migration, source
financial timestamp, SQL timeout or retention contract changed.

Actual owned-worktree local checks after correction: Ruff on the migration and
integration module exits0; usage units25 pass/1.78s; integration collection18
cases/0.55s exits0. The corrected real PG execution remains the coordinator's
next check, with no native pass claimed here.

### Combined privacy broker evidence candidate

The authorized combined P1-21/P1-22 check now has a dedicated
`tests/backend/integration/test_privacy_lifecycle_workers.py` module. Its two
named broker-only cases use actual RabbitMQ persistent deliveries and the real
`python -m fincopilot_api.worker.privacy --kind ...` entrypoint with the
restricted worker identity. They cover queued export before consumer startup,
worker restart and duplicate idempotency, queued export revocation, and local
erasure after revocation with an exhausted explicit synthetic financial cap.
A real historical job's 32 persistent wakeups stay queued while the separate
privacy consumer advances erasure. This measures queue/backlog isolation, not
CPU saturation, an elapsed-time SLA, external provider deletion or backup expiry.
The budget is consumed by an unknown durable reservation; no upstream financial
request or successful transport result is fabricated.

Ruff exits0 and the new module collects exactly2 cases/0.59s locally; actual
PG/RabbitMQ execution is pending coordinator integration. Both named cases may
omit only when the dedicated broker harness is absent, using its existing exact
reason `Requires the dedicated isolated verify-workers.py harness`. No shared
harness, allowlist, SQL timeout, application runtime or infrastructure changed
in this test candidate.

The same named export case additionally checks the approved idle artifact
erasure obligation: after real delivery/restart/duplicate verification, it starts
the existing export CLI consumer on an empty queue, advances only the disposable
job's expiry with maintenance authority, and observes expired status and zero
ciphertext chunks through operator SELECTs. It issues no HTTP read/download,
financial provider call, direct worker function or new message to cause erasure.
This requires P1-21's bounded registered-principal idle-expiry hook; source
collection is not evidence that idle erasure has passed natively. The two broker
case identities and their exact absent-harness omission rule remain unchanged.

The local source/code checks pass; this task remains in_progress until latest
integrated native PG/worker/restore and required combined privacy/starvation
checks pass. Record exact combined revision and failed candidates rather than
reusing older9-case evidence for the new18 cases. P1-25 final integrated and
P1-26 independent phase handoff remain separate; no second task is started by
this agent. No remaining monetary rate/budget decision is silently adopted:
real prices/invoices and paid/live activation remain unconfigured and unknown.

### Actual combined current18-case checkpoint

Native integrated1a5253d executes all18 provider usage PostgreSQL cases successfully
inside the40-case focused batch (61.77s overall, zero skips); the workload started_at
query correction and exact rate/budget/worker authorization cases now have actual
PG evidence. Full Linux units782pass53.05s; clean migration without optional worker
role and actual privacy dump/restore both pass in the same invocation. Log:
/srv/fincopilot/deployment-records/p12124-focused-recovery.log. The2actual persistent
broker cases, idle expiry, full regression and hosted checks remain pending; this
checkpoint does not claim budget-independent queue proof or task completion.

### Actual privacy budget/queue independence

At53aded2, the2 named real RabbitMQ/CLI cases pass104.88s, zero skips and exact
identity XML validation. The existing privacy worker processes the authorized
local erasure despite an exhausted explicit synthetic financial cap and32queued
historical wakeups; the separate history queue stays pending. The export case
also proves persistent delivery, restart/duplicate idempotency and idle expiry
with no new delivery or HTTP read. Full Linux units784pass52.23s. Log:
p12124-focused-broker.log. Earlier988b6fb full-worker attempt failed after314passes
with QueueNotFound in P1-21 publisher routing; source53aded2 fixes that registry
without changing budget semantics or any SQL/task deadline. Full combined and
hosted checks remain pending. No CPU-saturation/elapsed-time SLA, external deletion,
backup expiry or real-provider price/invoice claim is made by these2 cases.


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
