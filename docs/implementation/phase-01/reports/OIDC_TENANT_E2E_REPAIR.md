# OIDC registration and tenant A/B E2E repair

Status: in_progress. Explicit assignment2026-12-07 after maintainer acceptance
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

## Validation

Pending reproduction/correction; no success claimed before actual execution.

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
