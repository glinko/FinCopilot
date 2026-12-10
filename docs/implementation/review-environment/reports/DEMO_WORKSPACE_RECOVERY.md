# Synthetic demo workspace recovery correction

Status: implementation in verification; publication pending.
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
