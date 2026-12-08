# OIDC registration and tenant A/B E2E repair

Status: completed, maintainer_accepted at18a9402. Verified core798e3b8; phase acceptance not implied. Explicit assignment2026-12-07 after maintainer acceptance
of reset repair tip8008b4a59289e08c2bc4a32fce0ef6048ce7e27b. One bounded repair;
P1-20 not assigned. No push/merge/Actions/application deployment, new provider,
infrastructure or real-data use. Preserve independent identity/membership/
workspace/consent authorities, no bypass or automatic enrollment.

## Audit, baseline and plan

Base8008b4a; clean owned integrated worktree
C:/Users/admin/.codex/worktrees/p116-history-integration/FinCopilot, new branch
codex/fix-oidc-tenant-e2e. Root checkout's unrelated design/roadmap/untracked work
preserved. Read root/execution/documentation/planning/infrastructure instructions,
closed CR snapshot, accepted reset/P1-19 evidence and actual hosted OIDC/control/
browser source. No nested instructions/agents.28 accepted migrations immutable;
no schema change planned. Actual prior2d24079:639 unit/97 web/full worker440 zero
skips/current361 plus79 exact broker omissions/12 preview and protected0028
restore pass. Real hosted OIDC fails before financial seeding at explicit
enrollment/A/B selection, generic Error (reset3-identity-0.log). Exact cause unknown;
contract-preview success is not OIDC evidence. No new passing result inferred.

Plan: closed safe substep/control diagnostics (no URLs, tokens, credentials,
payloads or sensitive identifiers); reproduce on existing nonce-owned isolated
Keycloak/PG/Redis/API/web/gateway under its common lock. Identify exact cause,
apply smallest compatible correction, preserve PKCE/login/no default enrollment,
explicit operator fixture action, A/B scope/CSRF/proof rotation, revocation,
registration/logout/expiry checks. Repeat relevant local/native/API/web guards
and complete hosted/browser checks. No assertion, authorization, consent, SQL
timeout or resource limit weakening. Stop after this bounded repair at review.

## Documentation and planning impact

Record reset acceptance/pin and actual repair evidence; maintain identity/CI docs,
README/roadmap/public curation.19 closed/26 visible; mandatory denominator unknown.
HIST-01–07/PLAN-02/03 proposals, P1-21/22 and independent P1-25/26 retain scope.
No new graph task/count, phase promotion or app deployment.

## Validation chronology (baseline and intermediate checkpoints)

Initial checkpoint: pending reproduction/correction; no success claimed before execution.

Windows baseline startup guards:8 tests/3 POSIX-only skips pass; generated control
template compiles. Diagnostic36c214c source, unchanged product API/UI and existing
owned infrastructure: full hosted flow passes login/no-enrollment, explicit A/B
control/selection/session rotation, workspace and real financial negatives; later
fails at portal repository snapshot API. Prior generic A/B failure did not recur
in this diagnostic run; its exact original cause is not yet established.

Found a deterministic stale E2E assertion: it requires a finite current-phase
percentage and mandatory-task denominator. The accepted Phase1 contract explicitly
has mandatory/progress null until denominator approval; the actual current snapshot
is Phase1 with19 accepted steps. Product UI correctly renders an em dash and
completed-step label. Update only E2E expectations to validate both approved and
unapproved states strictly, including null percentage/no percent suffix and
evidence-consistent accepted counts. Six Node contract tests cover both states,
empty scope and rejection of invented/malformed percentages or counts; CI web
stage now runs them. No product percentages or approval policy are changed.
Safe control diagnostics/substep names preserve all original authorization,
membership/CSRF/session-rotation/registration/logout checks; no skip/retry added.
Repeat the full hosted path and require actual repeat evidence for A/B behavior.

Candidate244f3be full hosted run again passes enrollment/A/B/session and the now
correct unknown-denominator snapshot checks, then times out at roadmap draft/
expansion setup. The E2E assumes P0-07 is visible by default, but the accepted
Phase1 UI correctly opens the current phase and keeps historical Phase0 collapsed.
Resolve the target task's unique phase from the actual snapshot, explicitly open
that phase, then assert both phase/task remain expanded on tab return. No product
default, draft, scroll or filter requirement changes. Two more Node cases cover
historical task lookup and missing/duplicate/invalid phase rejection. Original
generic A/B failure has not recurred in either diagnostic/candidate run; no exact
original cause is falsely claimed from the coarse historical label.

Candidate9513101 full run fails earlier at admin/feature financial fallback after
switching to tenant B. The original check reads only body.length, hiding an error
HTTP response behind generic Error. Added closed HTTP-status/step diagnostics;
the positive requirement is strictly200 plus an actual empty array, with session
read/mismatch labeling and a separate second-tenant-selection stage. No 4xx/5xx
is accepted as an empty list, and no authentication/financial authority is weakened.
This is an unresolved intermittent A/B path; need actual status before a fix.

Diagnostic57e0946 fails at the coarse selected-session/settings group; its label
still hides which assertion failed. A second fresh57e0946 run passes the complete
hosted scenario, including actual registration, A/B generations/negative access,
workspaces, financial reads, current snapshot/draft/tab retention, revocation,
logout/replay and Redis TTL. `python3 scripts/verify-tenant-identity.py`, exit0;
protected `oidc-http-identity-0.log` now contains this second run. The earlier
failure is preserved here; this log name was reused, so no separate protected
first-run receipt is claimed. One success does not establish the intermittent
failure's cause.76b7999 separates the negative settings/CSRF steps and retains
only the last HTTP status, never URL/query/payload/exception text; a fresh run
is in progress under its distinct `oidc-detail-identity-0.log` receipt.

Windows at76b7999: Node8/8 contract cases and Node syntax pass; Python unittest
startup9 cases/3 POSIX-only omissions pass. `uv` is absent from this shell; the
attempt using it did not run tests and was replaced by `python -m unittest`.
`python scripts/check_repository.py --syntax`:669 text files, no errors; diff
whitespace check passes. Native frozen Python/web and preview repeat queued
sequentially on the same common-lock VM; no result claimed before execution.

76b7999 fails specifically at mismatched settings selector: expected404, actual503
(`oidc-detail-identity-0.log`). This is availability, not a successful foreign
read; exact cache/database cause is still unverified.2094251 adds a temporary
read-only entry file only to the nonce-owned test API, classifying cache pool
exhaustion, database pool timeout and three closed SQLSTATE categories while
rethrowing unchanged. No raw diagnostic/SQL/argument/URL inspection or output.
Remove this investigative shim before final ordinary-runtime verification.

Native76b7999 `scripts/ci-check.py python` exit0:639 units/17.16s, strict JUnit0
skips; repository/infrastructure suites, Ruff/mypy and frozen lock pass, format
120 files/107 unchanged legacy debt/28 immutable migrations. Native web stage
exit0:8 Node/97 Vitest, frozen lock, ESLint/types/OpenAPI/client/build pass.
`python3 scripts/verify-tenant-frontend.py`:exit0,12 cases/1.0m, exact owned cleanup.
Protected logs `oidc-quality-{python,web,browser}.log`. Next build appended its
known generated declarations to tracked next-env.d.ts; under the common lock,
verified the sole changed path and exact known bytes, archived them privately in
`oidc-quality-generated-next-env.d.ts`, restored only HEAD's original blob, then
fetched2094251 for the diagnostic run. No reset/clean/stash or user-file restore.

## Reproduced defect and bounded correction

2094251 and881cb3a ordinary full flows pass (the investigative shim observes
exceptions but does not change/retry commands).881 also executes four concurrent
session reads before enrollment and after explicit selection. These passes do
not establish that the prior isolated503 could never recur.

Deterministic real-PG/Redis baseline at a197399, unchanged product8008 cache code:
hold exactly the pool's three real connections, wait for the next session request
to attempt checkout, then release one immediately, with no sleeps or HTTP retry.
The ordinary API returns503 instead of200. Focused baseline exits1:1 failed in
5.31s (`oidc-cache-baseline-focused-0.log`). The protected operational helper
compiles the existing guarded backend harness with only its profile-path literal
restricted in memory to the new file; all isolation, image/source hashes, owned
cleanup and assertions remain. It stops at the first genuine assertion failure;
no full-profile or passing-JUnit evidence is claimed. This isolates cache
contention from database/provider/authorization failures. Old coarse logs cannot
prove the exact exception for each individual historical503; no such correlation
is invented. Actual registration/PKCE/enrollment rules were not defective in the
passing flows.

The default Redis ConnectionPool raises immediately when its three connections
are busy. Switch only API lifespan construction to BlockingConnectionPool with
the same three slots and a bounded one-second checkout wait. Existing socket/
connect timeouts remain one second; SQL1500ms/lock1000ms/resource caps unchanged.
Redis.from_pool transfers ownership to the sole lifespan client, so existing
aclose also closes the pool. Verified against installed locked redis-py8.2 and
[official pool source](https://redis.readthedocs.io/en/stable/_modules/redis/asyncio/connection.html#BlockingConnectionPool).
No dependency, financial SQL, migration, auth/consent/CSRF/tenant policy or command
retry change. Temporary diagnostic entry/monkeypatch/volume removed before final
verification; actual CLI/API entry point restored.

Five real-cache cases cover short contention at unselected/foreign-selector/stale
generation boundaries (strict200/404/409), persistent exhaustion503 with recovery,
and cancellation without leaked pool capacity/session changes. CI now requires
all five identities in current and worker evidence. A lifecycle unit pins the
three-slot/one-second/socket budget and verifies owned pool shutdown. Hosted E2E
adds four-way unchanged-session checks plus zero tolerance for any browser API5xx,
including otherwise hidden background UI failures; no retry or sleep added.

Windows first19-case attempt accidentally imported the original checkout through
its editable venv and correctly failed the new pool-class assertion (18 older
identity cases pass). Repeated with this worktree's API/domain src explicitly
first on sys.path:19/19 pass in3.99s. Not counted as native integration evidence.
New integration collection lists exactly five cases; Ruff and evidence-guard
10 unittests pass. Final native regression remains pending actual execution.


## Final candidate functional verification

Candidate798e3b8e2feef911fa4befe5a273b5934adeaa79, ordinary runtime entry;
all investigation-only shim/mounts removed. Same designated VM, common resource
lock, frozen tools/PATH, synthetic disposable resources only. Exact coordinator
`python3 /srv/fincopilot/deployment-records/oidc-fixed.py` fetches this source once
and executes stages sequentially; no failed assertion is retried. Existing
resource-contention retry branch can only reschedule a refused lock acquisition.
Inner SQL1500ms/lock1000ms, backend600s/worker900s/browser240s limits unchanged.

Actual completed checks so far:

- Focused native real-cache probe: five exact cases pass, zero skips,6.97s;
  bounded database-loss readiness503/liveness200 and owned cleanup pass. The
  temporary operational driver restricts only profile paths in the existing
  harness and uses an exact five-identity/zero-error/zero-skip XML check for this
  focused run. Full unmodified profiles and their original strict validator run
  separately below; this probe is not reported as a full profile.
- `.venv/bin/python scripts/ci-check.py python`:exit0,640 backend units/17.07s,
  strict JUnit0 omissions; frozen lock, Ruff/mypy, repository/infrastructure
  suites pass.122 changed/new files formatted,107 unchanged legacy debt files;
  accepted28 migrations immutable. Source-pinned pool shutdown unit passes.
- `.venv/bin/python scripts/ci-check.py web`:exit0,8 Node contracts/97 Vitest,
  frozen install/ESLint/types/OpenAPI/client/build pass. Exact generated-only
  Next declarations privately archived and original Git blob restored under the
  lock before runtime fingerprint checks (`oidc-fixed-normalize-0.log`). No user
  file reset/clean or dependency change.
- `python3 scripts/verify-tenant-identity.py`:first full candidate run exit0,
  actual isolated OIDC/PKCE/registration/no implicit enrollment, four-way session
  reads, A/B rotation/CSRF/stale/foreign/admin negatives, workspaces/financial
  privacy/exact money, current snapshot/draft/filter/scroll, revoked membership,
  tenant suspension, logout/replay and actual Redis TTL pass. Final strict guard
  confirms zero browser API5xx, including background requests. All nonce-owned
  resources removed; no shared realm/data/live-tag change.

Protected receipts have prefix `oidc-fixed-` under the existing deployment-records
folder. Full PostgreSQL `python3 scripts/verify-backend.py --isolated-only` now
exits0:current366 passed/79 exact broker omissions,445 cases/483.05s; clean1/2.35s,
recovery1/1.74s, strict per-profile JUnit passes. Protected0006 pg_dump/restore,
0028 upgrade/idempotence, owner/ACL fidelity, stable IDs/history/nulls/exact
currency totals/runtime RLS and DB-loss readiness503/liveness200 all pass;
owned cleanup verified. `python3 scripts/verify-workers.py` exits0:445 cases pass
with zero skips in778.26s, strict worker JUnit passes; installed worker/telemetry
source audit and nonce-owned cleanup pass, live stack untouched. All five cache
identities execute successfully in both full profiles. Fresh repeat OIDC, preview
and final metadata/secret/equivalence checks remain pending actual execution;
no GitHub Actions/security-job or independent phase acceptance is inferred.


Fresh ordinary `python3 scripts/verify-tenant-identity.py` repeat exits0 with the
same full scenario and zero browser API5xx; API/web production fingerprints
match798. `python3 scripts/verify-tenant-frontend.py` exits0:12 cases/1.0m,
owned cleanup passes. Coordinator exits0; all nine stages completed sequentially.
The protected `oidc-fixed-summary.json` receipt at2026-12-08T01:15:01.085653Z
(2026-12-07 America/New_York) binds798 to nine log SHA-256 values and exact
unit/current/worker durations. Summary construction initially expected Node TAP;
Node24 uses the spec reporter. Only the metadata parser was corrected to check
its eight tests/eight passes/zero failures/zero skips; no tests rerun or weakened.
Web lint retains one pre-existing unused-variable warning in unchanged
review-profile.mjs:211, zero errors; no zero-warning claim.

## Scope, documentation and handoff

Only product change: Redis import/cache construction in app.py. No SQL/migration,
financial/authorization/consent/provider/retention/dependency/infra change. Accepted
28 migrations remain immutable. Rollback is a source/image correction of this
constructor, with no data transformation or database rollback. Existing live
8e9ca1c/schema0022 remains untouched; new source0028 is not deployed.

Reset acceptance/pin, README, roadmap, Phase1 summary, identity/CI guidance and
public progress curation updated. Manifest task count/statuses and acceptance
receipts are unchanged:19 closed/26 visible, mandatory/progress null; P1-20 not
started, independent P1-26 retained. HIST/PLAN proposals and the original plan
remain unchanged. No new graph task, phase approval, Actions, push/merge, app
rollout, credentials/provider activation or real-data use. Original root worktree
user changes preserved. Windows documentation editing used explicit UTF8 after
an initial pre-write decode refusal; no file changed in that failed attempt.

Final code-equivalence, secret-canary/history scan, manifest/plan and committed
metadata checks pending actual confirmation below. Compatible progress-only
publication follows the existing authorized ROADMAP_AUTOMATION path after reset
acceptance; no publisher installation, timer activation or application rollout.


## Final source verification and review delivery

On committed699712ef8, `.venv/bin/python /srv/fincopilot/deployment-records/oidc-final-check.py`
exits0. Production AST comparison to8008 proves only the Redis import/cache
construction changed; all code/tests/scripts/locks exactly match tested798.
OpenAPI matches. Scanner/canary recognizes the exact existing public hash while
rejecting adjacent invented generic key and canary; Gitleaks delta eef4c36..HEAD
returns zero findings. No scanner threshold/ignore expansion.28 accepted migration
hashes and the old formatting-debt map match36c214c exactly. Manifest paths/IDs/
cycles,16/19 completions,26 visible tasks, null denominator/percentage, pending
P1-20 and independent P1-26 gate pass. Proposed history plan bytes and qualified
HIST/PLAN notes are preserved.39 progress/publisher tests plus12 subtests pass
in4.33s;671-file hygiene and committed snapshot consistency pass. Exporter/source
fingerprint/progress model are byte-identical to the prior accepted publication.

No further implementation changes after798. README/roadmap/Phase1 summary now
identify this source repair as review-ready; acceptance remains separate from
actual app publication. This is implementing-agent verification, not independent
phase acceptance or a maintainer acceptance of this new repair. No extra step
approval policy is introduced. Stop at this bounded repair; no P1-20 dispatched.
Compatible progress-only publication is not claimed performed until its receipt
below; original runtime/source/phase distinctions and pending security follow-ups
remain visible. No new credentials are required for this repair.


## Actual compatible progress-only publication

Final a7bc3e941ba86fd7685993b70d9c3f34f3eb050c source check exits0 again:
code798 exact, scanner/canary and secret delta0,39 progress/publisher cases plus12
subtests/4.41s,671-file hygiene,28 immutable migrations, graph/plan and committed
snapshot checks pass. No new functional test rerun was required for metadata.

Under existing [roadmap authorization](../../../operations/ROADMAP_AUTOMATION.md),
progress-only publication at2026-12-08T01:18:41.820006Z (Dec7 America/New_York)
actually succeeded from a7bc3e941ba86fd7685993b70d9c3f34f3eb050c, previous
ddc7da0caa9be5dba2c4368ed2b3dc2424f41c04. The actual deployed API model parsed the
staged snapshot before writing and then read its mounted result:Phase1/P1-19,
19 accepted/26 visible, mandatory/progress null, stale=false, HTTPS200 with normal
certificate verification. The six healthy service IDs/images/start times and
release/deployment marker hashes are identical before/after. Application
publication=false; runtime remains8e9ca1c/schema p114_0022. No rollout/migration,
provider/worker enablement, ingress, timer/publisher installation or policy change.

Protected receipt and previous rollback pair:
`/srv/fincopilot/deployment-records/oidc-a7bc3e94-publication/receipt.json`,
`progress.json`, `sync-state.json`. Strict source ancestry checked before atomic
write; rollback-on-failure retained. This receipt is recorded in a later Markdown-
only commit; published source is a7bc3e94, not an invented self-referential hash.
Code and public curation are unchanged after that publication. Original failed
runs remain historical; new evidence does not claim a GitHub Actions/security
job, independent phase acceptance or deployed financial feature.


## Maintainer acceptance and authorized rollout

«Принято. Запуш в мейн, задеплой» accepts delivered18a9402 and authorizes main
integration/push and existing review/synthetic rollout. Prior no-push/no-rollout
statements remain historical scope. See [publication plan](../../review-environment/P1-19_PUBLICATION.md).


## Accepted main rollout

Maintainer-authorized main91255b1 is published review/synthetic, schema0028;
real private/public OIDC/concurrency/foreign-denial and19-step roadmap checks pass.
Health/ready200, six healthy services, original data/grants preserved.
[Actual receipt and retained CI failures](../../review-environment/P1-19_PUBLICATION.md).
No phase acceptance or P1-20; original pre-rollout statements remain historical.
