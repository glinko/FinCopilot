# Synthetic demo workspace recovery correction

Status: implementer_verified at e9f60f78e1a3e910154e85925c1ad7b10354c485;
published review/synthetic at679ec09. See the [actual publication receipt](../DEMO_WORKSPACE_RECOVERY_PUBLICATION.md).
Maintainer acceptance: 2026-12-10, current development conversation:
«Проверил, теперь работает. Принято.» This confirms the reported user scenario,
not independent Phase2 acceptance or a new device-specific test by the implementer.
Historical checkpoints below
retain their actual failed/pending states; the final checkpoint supersedes them.
Base: c034d7d059358c6db17dc52a9e660cd8c999d3f2.
Branch: codex/demo-workspace-recovery. Original dirty checkout preserved.
Scope: the reported Today/Salaried activation failure on the existing
review/synthetic site, under the continuing repair/test/main/deploy instruction.
This is one operational correction, not another roadmap step or phase acceptance.

## Reconciliation and cause

The previous session/organization repair did not cover workspace metadata.
WorkspaceProvider cleared its selection intent whenever verification failed.
The next background check therefore selected the first returned workspace. An
explicit post-activation selection was also only remembered after verification
succeeded. This explains the unexpected return to Synthetic Personal after an
unavailable response; it does not claim a captured trace from the physical phone.
Explicit selection was not coalesced with a concurrent background refresh either.

## Compatible correction

Remember selection intent before verification and retain it across failure.
Intent grants no authority: failed verification still clears scope, selection and
protected facts. Retry verifies the same intended workspace. A real404 no longer
silently substitutes the first workspace; fresh authorized metadata can offer an
explicit alternative. Background verification coalesces with in-flight explicit
selection. Tenant/generation isolation remains in place.

Reuse the existing bounded GET503 verifier for session/workspace metadata only:
three attempts,150/300ms backoff, within the original abort/deadline. No financial
reads, writes, genuine denials, conflicts, network errors or other statuses are
replayed. Activation/consent remains one explicit POST; financial calculation,
roles, ownership, consent and source data contracts are unchanged.

No backend, dependency, migration, pool, SQL/lock deadline or infrastructure change.
Rollback uses the previous compatible frontend with the same schema/API. Do not
reset the user's dataset or rotate human credentials to test this correction.

### Actual activation exposed remaining request contention

The first native run at56ea35f passes212frontend tests,23browser scenarios,
types/lint/build, scanner controls, secret scan and hygiene. The real OIDC run
does **not** pass: activation/retention assertions succeed but its final strict
server-failure check finds two503responses. An identity-only diagnostic revision
19e809d retains that failure check and classifies only closed route categories;
its actual activation stage fails on `/api/auth/session` HTTP503. Both failed
runs are preserved in protected demo-recovery[-r2] logs and are not passing evidence.

Browser transactions deliberately hold one PostgreSQL session authority lock
through commit. Serializing only each financial component still allows separate
components, activation and metadata checks to compete for the3connection pool.
The additional correction queues this tab's common session/tenant/workspace API
requests before dispatch. Each retains its original abort/deadline and request
headers/body; writes are never replayed. Cancellation removes an unsent command,
does not let later reads overtake an active request, and releases an abandoned
scope without accepting a delayed response. This changes transport scheduling,
not the server authority/commit contract. Genuine failures still fail closed.

The third diagnostic run at63bd153 fails on the new scenario's own direct
`session(page)` probe during activation. That helper uses raw page.fetch, outside
the application scheduler, while populated analytics is loading. The corrected
new scenario observes the real WorkspaceProvider scope response (exact tenant
and returned workspace), waits for the populated analytics cards, then observes
the real focus-triggered session response and periodic retention. It introduces
no extra competing raw probe at that point. The existing four parallel raw
session probes and the final zero-unexpected-server-failures assertion remain
unchanged. This is not recorded as a pass for any of the three failed revisions.

## Verification plan and actual checkpoint

Existing focused baseline checks pass10cases. New checks exercise the actual
DemoPanel/WorkspaceProvider together, including Salaried activation, failed scope
verification, retry intent, real404, explicit alternatives, background races and
the metadata-only retry boundary. Five new cases pass locally after correction.
Baseline reproduction, full native web/browser/OIDC checks and publication are
pending; no success claimed for them at this checkpoint.

An ad-hoc Windows typecheck resolves the shared node_modules API client to an old
user checkout and fails on missing existing API schemas, as well as a new fetch
signature error. The fetch signature is corrected to the actual Request-only
client contract. Required type validation will use a clean native checkout with
frozen workspace dependencies, not the stale shared Windows package junction.

The isolated real-OIDC browser scenario now activates the actual synthetic
Salaried dataset, checks the returned workspace through the real authorized API,
and remains selected through focus and a periodic check. Existing real tenant,
consent, privacy, revocation and restoration checks are retained. No test runs
against an existing human dataset.

## Documentation impact and planning

Create this corrective report; update the operational publication/runbook only
after observed deployment. API/access/consent contracts and accepted phase task
states require no change. ROADMAP and the existing Phase2/P2-16 projection remain
accurate; this correction crosses no planning threshold and authorizes no new
phase work. Existing deferred load/security follow-ups remain visible in their
original records and are not declared resolved here.

## Subsequent actual diagnostics — still not closed

The five new workspace regression cases all fail against detached c034d7d and
pass against the correction. Native56ea35f web/types/lint/build212 and23browser
scenarios pass, but its identity stage fails as recorded above. Identity-only
19e809d and full-candidate63bd153 fail too. Native558b08d fails in the actual
activation/retention scenario with last HTTP200; that coarse stage does not
identify the individual failed assertion. Native51190fc also fails; its closed
route diagnostic contains punctuation rejected by the outer allowlist, so the
harness correctly suppresses that output. None is passing OIDC evidence.

The request slot additionally now remains occupied until the complete bounded
API response body has arrived, rather than only its headers. A clone preserves
the original Response and readable body. This includes request-scoped dependency
teardown in the scheduling consideration without extending any timeout. A new
streaming-response test demonstrates that the next request cannot start at
headers alone. Abort/denial/write boundaries remain covered.

At1878fe8,54targeted frontend checks pass across6files, including the existing
session-backpressure/tenant/isolation tests. The preceding63bd153 Windows full
run passes216cases/30files; that earlier result is not relabeled as a full run of
the body-completion amendment. Native candidate1878fe8 runs first through actual
identity, then the full web/scanner/secrets/hygiene/browser checks if it succeeds.
Protected status: deployment-records/demo-recovery-r6-status.json. Its result is
pending at this checkpoint. The diagnostics now fit the existing closed output
allowlist, and an observed-scope promise rejection cannot escape before reporting
the failing assertion. No assertion, denial check or server-failure gate removed.

Live source remains183bede; main remainsc034d7d. No application deployment,
user-data reset, human credential change or maintenance has taken place in this
correction. Only a prepared, inactive, host-scoped maintenance template exists.

### Periodic revalidation diagnosis and final candidate changes

Actual1878fe8 completes activation, exact scope verification, populated analytics
and the first focus session check, then fails the retained-workspace assertion
after16seconds. Its closed diagnostic records one auth/session503. The previous
body-completion amendment alone is therefore insufficient. An auxiliary24sample
aggregate of the isolated PostgreSQL wait categories contains idle/client-read
states, not a captured lock wait; this coarse sampling does not prove the origin
of every failed request and is not load-test evidence.

The next candidate gives safe verification GETs priority over queued calculations
without preempting the active request or changing the original deadline. Today
also coalesces same-context focus/session refreshes while its existing request is
running, preserving its original12second bound; actual query/scope changes still
cancel the old request. This avoids cancel/restart traffic for the same read.

Selection intent additionally survives an error-driven provider remount in one
tab-local memory entry keyed by actor/tenant/server-session generation. Only a
workspace ID is remembered; no facts, rows, scope, grant or reusable capability
are cached. Each remount starts unverified and checks the server anew. Explicit
session invalidation and cross-tab reset clear it; a different actor, tenant or
server generation cannot reuse it. No localStorage, sessionStorage, cookies or
new persistence is introduced. This corrects the fallback even if genuine
unavailability requires removing protected content and reconstructing the UI.

Tests explicitly cover priority without interrupting a write, same-query refresh
coalescing, failed fresh authorization on remount, recovery of the exact intended
workspace, and new-session/new-actor/sign-out boundaries.71focused cases pass
before the additional actor-negative case; final native verification remains
pending. Failed prior runs retain their actual results. No deployment authorized
by this report alone and no success claimed for the periodic scenario yet.

## Final verified checkpoint

Frozen source e9f60f78e1a3e910154e85925c1ad7b10354c485, native checkout
`/srv/fincopilot/demo-recovery-r7-verification`. Actual status
`deployment-records/demo-recovery-r7-status.json`: complete=true, all6stages exit0.

| Actual command / check | Result |
| --- | --- |
| `python scripts/verify-tenant-identity.py` | exit0; actual OIDC/PKCE/registration/A-B/negative scope/consent/privacy/step-up/revocation/TTL/logout/replay, plus real Salaried activation, exact scope response, populated analytics, focus and16second periodic retention; zero unexpected API5xx |
| `python scripts/ci-check.py web` | exit0;223tests/31files, client/web types, lint and production build |
| `verify_secret_scanner` with the pinned local Gitleaks binary | exit0; actual scanner controls |
| `gitleaks git --redact=100 --no-banner --log-opts=c034d7d..HEAD` | exit0,0findings |
| `python scripts/check_repository.py` | exit0 |
| `python scripts/verify-tenant-frontend.py` | exit0;23actual browser scenarios |

Lint retains one existing unused-error warning in unchanged review-profile.mjs;
there are no lint errors. The generated next-env.d.ts delta was checked against
the exact expected Next-generated form and restored in this owned checkout;
the final source binding is unchanged. Dependency locks and backend bytes match
their baselines. The5original receipt/XML pairs were actually revalidated at
frozen dcdc5e75d6f0a00fc1aa004c3d7de98eab532c7d:1581units/368PG-broker and
clean/upgrade/protected restore remain inherited evidence, not new reruns.

Additional targeted old-source checks against1878fe8 reproduce all3new failure
properties (priority, remount intent, coalescing). All3fail on that detached
baseline. The earlier5workspace regressions likewise fail on c034d7d. The final
223case run passes these cases and actor/session/logout boundaries. No tests or
unexpected-server-failure assertion were weakened to obtain the green result.

Closure mode: implementer_verified ordinary corrective task under
STEP_ACCEPTANCE_POLICY, within the continuing authorized fix/test/main/deploy
scope. No phase acceptance, new provider/consent rights, load test or infrastructure
expansion. Documentation-only verification metadata may be published separately
from the tested product bytes. Actual hosted publication/preservation remains a
separate receipt; physical-phone reproduction is not claimed.

## Actual hosted publication

Source `679ec099721a07795ef7da4d86f5e7f5af5d55e1` adds verification documentation only
over the tested e9f60f7 product/test bytes. It was merged into main and published
as `review-demo-recovery-679ec09` at `2026-12-10T20:51:14.381574+00:00`. Actual guarded
deployment exits 0; six services, private/public hosted browser, encrypted recovery,
original data/security, credentials, source pins and schedules are verified in
the linked receipt. Schema remains p216_0043 and all45sealed migrations match.
No existing human dataset was reset and no human password changed. Explicit
phase acceptance and prior deferred load/security work remain separate.

Documentation impact is complete: this report, the actual publication receipt
and the current runbook release pointer are updated. Architecture/authorization/
consent/API contracts and phase task state remain unchanged. The following
publication-metadata commit changes documentation only and needs no second
application deployment; the immutable hosted source remains679ec09.
