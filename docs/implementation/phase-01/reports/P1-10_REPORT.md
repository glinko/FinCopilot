# P1-10 — Webhook gateway

Status: in_progress. Closure route: STEP_ACCEPTANCE_POLICY.md after current
verification, unchanged plan and no unresolved decisions. Not independent review.
Base d324d3767fb6ceab62f2ccc458321b8ae3051d0f; branch codex/p1-10-webhooks.
Maintainer «Принял. Давай дальше» confirms P1-09 and continues one step.

## Selection, audit and baseline

Phase1 continuation; P1-03 accepted f480e5f and P1-08 accepted f7dd34e.
P1-09 verified source582f818 and follow-up confirmation retained. Root AGENTS0.5,
step/advisory policies, execution/lifecycle/planning protocols, vision, roadmap,
current phase/task/manifest/reconciliation, closed CR-0001 and relevant ADRs
inspected (014/016 accepted; older Proposed decision statuses preserved). No nested instruction file or competing P1-10
claim found. Unrelated root SOURCE-CHECKSUMS.json and transfer instructions remain
untracked; another historical provider-comparison worktree is untouched.

Baseline Windows command:
`.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_quiltt_client.py tests/backend/unit/test_worker.py tests/backend/unit/test_provider_contract.py`
exited0:71 passed. Existing inbox is immutable source-bound metadata with no
receiver, claims or dispatcher. Worker demo is intentionally not a generic importer.
Existing current consent/source/owner gates are retained; no financial facts are
written from webhook content.

## Plan and reconciliation

Reuse FastAPI, PostgreSQL inbox, Celery transport and existing restricted roles.
Add exact Quiltt v1 raw-body HMAC-SHA256/Base64 verification with symmetric300s
window, duplicate-header/size/JSON bounds and bounded current/previous key rotation.
Resolve only operator-configured subscription/environment/configuration and
verified Profile/source mappings; signed payload tenant/ownership metadata grants
nothing. Append missing subscription/delivery state and fixed limited writers;
current tenant/Owner/membership/consent/namespace/source generations are checked
at receipt, claim and consumption. Durable minimized inbox commits before204;
lease-fenced dispatcher recovers missing publication and permits safe duplicates.
A separate opt-in notification worker records an idempotent durable wakeup only;
P1-11/12 own imports and may not interpret events as source revisions/removals.
No default receiver activation, public exposure, subscription creation, financial
writer, new purpose/retention duration, vendor call or dependency change.

Migration: append p110_0018 after p107_0017, preserve all17 predecessor hashes.
No shared DB migration/reset. Run exact signature vectors independently generated
from Ruby/OpenSSL-compatible construction; negative/replay/rotation/privacy tests,
real restricted PostgreSQL scope/concurrency/crash/recovery and relevant backend
regressions. Reuse existing isolated harness; verify native capacity before runs.
Rollback: disable opt-in consumers; retain history, forward-fix or protected restore.

## Documentation impact

Create security/WEBHOOK_SECURITY.md and architecture/WEBHOOK_INBOX.md. Update
provider-storage/Quiltt integration, data inventory/retention/threat/access/consent
notes, setup/schema/client/environment instructions as changed. Update task/report/
manifest/acceptance/roadmap/public narrative after actual checks. No new retention
period or legal/commercial claim; external delivery stays unverified until enabled.

## Rolling-wave assessment

Nine closed Phase1 steps at base, projected ten only after verification. Mandatory
denominator remains unapproved; no50/75-percent milestone inferred. Phase2/3
draft specifications exist; reconcile scoped wakeups, source ordering/gaps and
privacy at their planning gates. No new pack/phase authority. P1-26 independent
phase review remains mandatory. Existing provider/security follow-ups remain.

## Checkpoint

Implementation/tests pending. No source revision/test result beyond the baseline
is claimed. Stop after this one task or a real decision/technical blocker.


## Intermediate verification and corrections

Windows selected webhook/client/worker/provider units:111 passed, exit0. The
first Unicode static vector failed because the fixture reader used the Windows
legacy text encoding; explicit UTF-8 fixed the reader, leaving vector bytes and
expected Node/OpenSSL signature unchanged. Full Windows units initially reported
478 passed,2 platform skips and3 failures: new route absent from the explicit
API inventory (fixed), existing portal O_NOFOLLOW and progress fcntl requirements
(native Linux verification required). Four changed production modules pass strict
Windows mypy; full Windows mypy retains13 POSIX-only symbol errors in3 unchanged
files. No platform assertions were weakened. Current webhook/API selection45
passed, exit0.

First native Python run stopped on the repository evidence fixture's hardcoded20
broker omissions. The new real notification test increases the explicit catalog
to21; its exact expected count was updated, with no minimum reduction or broad
skip/xfail rule. The workers profile requires this new case and permits no skips.
At9fdd566 native Python checks then passed483 units, strict XML evidence,95-module
mypy and existing repository/infrastructure checks; log /tmp/fincopilot-p110-python2.log.
PostgreSQL verification at that source is in progress. Subsequent proof-immutability/
retry/regrant tests and detailed wire-schema documentation require a fresh native
run before closure. No current/future native result is inferred from those edits.


Native PG attempt1 at9fdd566 stopped after239 passed/7 broker omissions on a test
helper error: the new race test called nonexistent privacy.revoke_consent instead
of the actual list_consents/revoke API. Corrected the test to resolve the current
Owner consent and call privacy.revoke; no product assertion or security gate was
weakened. The first attempt is failed evidence, not a full integration pass.
Windows repository120 cases (21 existing platform/tool skips), hygiene587 files,
actual OpenAPI/client parity and web/client TypeScript checks exited0.

Self-review additionally bounded publisher connect/read/write and confirm waits
at2 seconds: an outer asyncio deadline alone cannot terminate an unbounded
threaded broker call. This uses the installed pinned Kombu/py-amqp transport
options and will be exercised by the real notification broker case. No timeout
or retry gate was relaxed. The final worker-only transport edit leaves SQL,
financial/API writers and migrations identical to4e11704.
