# P1-04 — Explicit provider Profile lifecycle

Subsequent independent outcome: maintainer accepted ee51f48a4737eda3e4572a62b41dc9b2179a0583
and authorized the existing review/synthetic rollout followed by one P1-05 task.
See [acceptance log](../ACCEPTANCE_LOG.md) and [rollout plan](../../review-environment/P1-04_ROLLOUT.md).
The original review evidence below is preserved.

Status: review. Base f7dd34ea2c265ff30f9f7227bd50dbff5f59b412;
branch codex/p1-04-profile-lifecycle. Maintainer accepted P1-08 and continued.
One task; no subagents, deployment or Actions. Preserve two unrelated untracked
root transfer files. P1-03 and P1-08 interfaces verified; P1-08 storage is accepted.

Read root AGENTS, task/phase pack/reconciliation, vision/roadmap, shared execution,
documentation/planning/report protocols, ADR-014/015/016, CR closure and provider/
privacy/storage/tenant/gateway code. Only root AGENTS applies. Continuation selects
the next task P1-04 using accepted persistent bindings; ordering is advisory.

Baseline: Windows `.venv/Scripts/python.exe -m pytest tests/backend/unit/test_quiltt_client.py tests/backend/unit/test_provider_routing.py -q`
returned0, 39 passed. Existing applied migrations and financial/consent writers
are reused, not relabeled. Pin accepted p108_0012 bytes in the existing baseline.

## Reconciliation and plan

Existing Mock actor→Profile convention is synthetic-only and is not reused as
real identity. P1-08 profiles/config/source substrate exists; missing durable
creation intent, workspace authorization scopes and one-use session grants require
an additive migration. No canonical bank/source fact is changed.

Implement typed fixed-host Profile transport, idempotent durable intent/attempt/
reconciliation, explicit source scopes, local revocation and mediated leases
through existing gateway. See ADR-017 proposal. No new financial consent purpose,
bank Connector, account query/import, provider-wide deletion or raw browser token.
The code is opt-in server-only; current runtime registry remains unconfigured.

Real external creation is not required by the task's integration matrix and is not
retried after the earlier automatic-review refusal. Use official contracts,
offline HTTP fixtures and actual non-bypass PostgreSQL synthetic tests. No live
provider experiment is counted as run. Existing Sandbox evidence remains pinned
to P1-02/03. Current rights/capabilities are never inferred from a green fake.

## Documentation/planning checkpoint

Update profile/consent/session contract, security inventory/access/threat/retention,
task evidence/status, acceptance/public roadmap and source reconciliation. P1-05
owns Connector/browser tokens; P1-06 discovery; P1-07 connection lifecycle;
P1-21 finer purposes/external deletion. Existing Phase2/3 drafts remain provisional.
Four Phase1 tasks accepted; denominator not approved, no percentage claimed.
Final code and evidence follow below; independent maintainer acceptance is pending.

## Implemented components

- `providers/profile_client.py`: separate Profile port and Quiltt metadata client.
  Pin version2026-04-01, actual configured Environment/Sandbox mode and fixed API/
  Auth hosts. Minimal Profile UUID body, explicit existing Profile session body,
  typed session/identity/expiry validation, new token introspection endpoint and
  revoke. Single mutation attempt, bounded64KiB JSON/12-second request deadline,
  closed errors, no redirects/proxy inheritance/credential or ID logging. A known
  malformed issued token is revoked when safely usable. No financial query method.
- `providers/profiles.py`: explicit configuration/tenant keyed registry with actual
  port metadata agreement, durable reserve/claim/create/reconcile, additional
  independently authorized workspace scopes, local revoke and opaque120-second
  one-use lease. Consume commits before remote calls, rechecks current scope and
  snapshots, introspects the temporary token and revokes in finally. Public return
  models contain local IDs/state/expiry only. There is no arbitrary callback.
- Existing gateway has one opt-in Profile-manager factory and separate registry;
  old financial gateway behavior is unchanged. The touched legacy gateway file
  was formatted under existing CI policy; its other changes are formatting only.
- `p104_0013` appends after accepted p108_0012. Three new FORCE-RLS tables,
  compound scope/consent/actor references, immutable IDs/snapshots, guarded finite
  transitions, narrow fixed writers and minimal transactional local-state audit.
  New tables start empty; no actor/workspace mapping or consent is auto-created.
- Pin accepted p108 bytes in the existing immutable-migration baseline. No prior
  migration, bank fact, money/sign/currency, allocation, classification, worker
  authority or existing consent policy is rewritten. No dependency/image changes.

## Native/Windows evidence checkpoint

First native source c6d683d:
`uv run --frozen --no-sync python scripts/ci-check.py python` returned0:358 units,
repository/infrastructure suites, Ruff/format/strict mypy and frozen lock/source
checks passed. `uv run --frozen --no-sync python scripts/verify-backend.py --isolated-only`
returned0:145 PostgreSQL cases passed,20 permitted broker-only skips (165 collected);
clean1 and recovery1 passed. Protected pg_dump/restore from0006 to p104_0013,
idempotent migration, canonical IDs/history/owner/ACL/null/exact currency fidelity,
database-down readiness503/liveness200 and owned-resource cleanup passed.

Review strengthened actual adapter/configuration metadata matching, sanitised
overall operation deadlines, strict receipt IDs and central Profile status checks;
TTL is measured after authorization locks. This concrete correction is why the
full native checks are repeated at final implementation
`0cba75371b03c153528a5b86bcfaadb190f99245`. Its Python profile returned0:361 units
with no skips and75 source files typed. Its final PostgreSQL harness returned0:
145 passed/20 permitted broker-only skips, clean1 passed and recovery1 passed.
Protected restore/upgrade, exact canonical/owner/ACL/history/null/currency fidelity,
database-loss readiness/liveness and nonce-owned cleanup all passed. All18 new
database cases executed and passed; no new case was skipped. All25 new transport/
registry units passed. This final evidence applies to the source above; later
changes are documentation/acceptance-status metadata only.

| Local command | Observed result |
|---|---|
| `.venv/Scripts/python.exe -m pytest tests/backend/unit/test_profile_client.py tests/backend/unit/test_quiltt_client.py tests/backend/unit/test_provider_routing.py -q` | 0,64 passed |
| `ruff check --fix` / `ruff format` on changed Python | 0, clean final source |
| `.venv/Scripts/python.exe -m mypy --platform linux apps/api/src/fincopilot_api packages/financial-domain/src/fincopilot_financial_domain` | 0,75 files |
| `.venv/Scripts/python.exe -m pytest tests/backend/integration/test_profile_management.py --collect-only -q` | 0,18 cases; execution result is native evidence above, not collection |
| `.venv/Scripts/python.exe scripts/export-openapi.py --check` | 0, existing OpenAPI unchanged; no generated client change needed |
| `.venv/Scripts/python.exe scripts/check_repository.py --syntax` | 0,521 text files at documentation checkpoint, no heuristic findings |
| `git diff --check` | 0 |

Private native receipts: `/tmp/fincopilot-p104-python.log`,
`/tmp/fincopilot-p104-postgres.log`, `/tmp/fincopilot-p104-final-python.log`,
`/tmp/fincopilot-p104-final-postgres.log`. Tracked-only bundles transfer no ignored
provider secret/journal. The existing nonce-owned harness is reused on the same
authorized test VM; no new infrastructure, public listener or shared DB reset.

Official contracts checked: Quiltt REST reference and issuance/management guides
plus Core Concepts. REST's current `userUuid` and introspection schema take
precedence over older standalone examples. Public HTML/OpenAPI download attempt
was unavailable; cached official reference/guides supplied the needed fields.
No fresh provider POST/session, external financial data, customer record, browser
takeover or real Sandbox end-to-end pass is claimed. The earlier automatic-review
refusal of fresh-Profile creation is not retried through another tool/mechanism.

## Acceptance mapping

| Criterion / source | Evidence / limitation |
|---|---|
| P1-04-TEST-001 / F1-001 creation | Real PostgreSQL + synthetic port: distinct context/remote/user/workspace identity, idempotent request, multiple contexts in one workspace and explicit additional workspace, one durable concurrent attempt |
| P1-04-TEST-001 / F1-032 forged identity | Gateway accepts local UUIDs, never arbitrary external ID from a user; returned remote UUID, port tenant/config/environment, token Profile/UUID/Environment all checked; foreign user/admin/config/tenant denied |
| P1-04-TEST-002 session replay/expiry/revocation | Local one-use120-second lease, durable consumed state even on network/check/revoke failure, expired/stale config/Profile/consent denied, local revoke terminal; no browser Profile bearer token |
| P1-04-TEST-003 and F1-037 permissions | Non-bypass DB RLS, direct DML/identity rewrite denied, current Owner/tenant/consent checks, consent regrant cannot revive context/lease, actual concurrent consent revoke waits or wins before issuance |
| Migration/recovery and financial invariants | Fresh/current/nonempty legacy/recovery harness above; canonical financial stores/writers retained, no monetary float, cross-currency sum, source fact rewrite or automatic classification |
| Independent acceptance / ADR-017 | Pending maintainer review of final source and the bounded metadata/session design; implementation agent does not accept it |

## Security, limitations and recovery

The registration default is empty; no existing application endpoint or runtime
setting activates this feature. The new client/gateway is usable by explicit
trusted server configuration, not by a client-supplied provider/key/URL/Profile.
No new financial processing purpose is inferred from the synthetic metadata task.
P1-DEC-02 mapping/token recommendation is submitted for review here; P1-DEC-03's
account/provider/enrichment/browser/legal/retention decisions remain their owning
tasks. User intent creates an authorization context, not a workspace or account.

Ambiguous creation retains reserved UUID/creating-or-uncertain state for read-only
reconciliation. No automatic second POST follows a timeout, missing receipt or
404. If revocation/cancellation prevents completion, an owned remote orphan may
exist; no completed creation/deletion is claimed. Local context withdrawal remains
possible after consent loss and invalidates future leases without deleting facts.

Temporary upstream expiry is provider-controlled, separate from local lease TTL.
A known token is revoked after the closed check; if issuance times out before a
token is received, or revoke fails, successful cleanup cannot be asserted.
Consumed leases remain consumed. No raw token is persisted to "solve" that limit;
provider expiry/verified supported recovery is required. No real token was minted
by this task. Audit 'succeeded' refers to committed local transitions, never an
invented successful upstream operation.

No reverse destructive migration: p104 downgrade fails closed. Before adoption,
use a protected predecessor snapshot in an isolated approved restore; after new
history exists prefer forward repair. P1-21 must cover new FK-linked scope/lease/
intent/audit descendants and restored-revocation suppression. Lease TTL is not a
retention promise. No production period, provider erase guarantee or live right.

## Documentation impact assessment

| Trigger | Artifact / action | State |
|---|---|---|
| New Profile mapping and mediated session design | ADR-017 proposal, PROVIDER_PROFILES.md, storage/extension map and Quiltt guide | Done, design needs independent acceptance |
| New restricted metadata, privileges, local audit, failure/cleanup semantics | DATA_CLASSIFICATION, ACCESS_CONTROL, CONSENT_MODEL, DATA_RETENTION, THREAT_MODEL | Done; accepted consent purposes unchanged |
| P1-08 independent acceptance and next task | Acceptance log, historical P1-08 outcome, immutable accepted migration pin, manifest, task spec/README/report | Done |
| Readiness/source handoff | Roadmap/public metadata and Phase1 reconciliation | Done; no unapproved denominator/percentage |
| API/client/setup/dependency/tooling | Existing API/README/env/lock/security policy assessed | No new endpoint/credential/dependency/setup command; no change required |
| Incident/compliance/operational exposure | Existing incident/compliance requirements assessed | No new live service, jurisdiction, detection or customer-data right; existing follow-ups retained |

## Rolling-wave planning and handoff

Current accepted Phase1 tasks:4; projected5 if P1-04 is independently accepted.
Mandatory denominator/CSV optionality remains unapproved, so no50%/75% milestone
or Phase1 percentage is invented. Existing PLAN-01-001/P1-DEC-02/03 carry the
same owners; ADR-017 is the concrete mapping/session proposal for current review.
Phase2 analytics and Phase3 expense intelligence drafts remain provisional;
permission/source/identity and financial-fact contracts are preserved.

P1-05 owns actual Connector configuration and any browser exposure/full Profile
coverage proof; a local lease is not an SDK token. P1-06 owns account discovery/
grants, P1-07 lifecycle repair, P1-21 finer financial purposes and ordered external/
local deletion, P1-22 priced quotas. Do not derive those rights from context state
'active', which means the Profile mapping completed, not financial-data readiness.
Existing P0-09/P0-14/P0-15 follow-ups remain visible and do not block independent
work. No second task, merge, deployment or Actions is authorized by this review.

## Final review checkpoint

Documentation hygiene, unchanged OpenAPI, safe manifest/migration validation,
accepted migration fingerprint and code-versus-verified-source checks passed.
P1-08 acceptance and roadmap/public metadata are current; P1-04 remains review,
not self-accepted. ADR-017 remains a proposal for independent review of this
bounded metadata/session design. No hosted Actions, merge, deployment, real
Sandbox mutation or second task was performed. Next proposed task is P1-05.
