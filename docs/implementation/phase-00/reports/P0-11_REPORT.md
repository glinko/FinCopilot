# P0-11 — Security Foundation

## Status and review

Status: `in_progress`; one continuation-selected full task. Independent maintainer
acceptance pending. Stop at review; no automatic next task or deployment.

## Git and environment / continuation checkpoint

Base: f04ee87ad35015b52c01a23e8b69998206ec3c55, verified equal to origin/main
after authorized atomic publication of accepted P0-08/10/12/13 and bounded
P0-09 research history. P0-10 accepted by explicit maintainer instruction at
handoff835894f / implementation53932d7; acceptance metadata15c1c58. Mergef04ee87
has the identical tree to15c1c58; P0-08 historical documentation conflicts were
resolved using current accepted evidence, not by restoring stale review flags.
GitHub private repository glinko/FinCopilot main independently read back at base.
No force push, branch deletion, repository setting change or deployment.

Working branch:codex/p0-11-security; existing checkout, two unrelated archive
metadata files remain untracked/preserved. Subagents explicitly requested:
contracts/migration/security docs; independent test lane; independent read-only
final review. Root owns service/API/UI/shared fixtures/harness and coordination.

## Pre-implementation audit and dependency evidence

Current approved Phase0; foundational CR-0001 gate closed. Hard dependencies
P0-01/02/05/06/07/08/12/13 accepted, with source-bound reports and actual modules
present. Existing BFF/tenant session transaction, Owner/source RLS, immutable
financial writers, namespace gateway, worker locks and sanitized telemetry reused.
P0-09 still blocked; no live provider/LLM/customer processing required or allowed.

Missing: purpose-specific consent, scoped consent list/grant/revoke, independent
security audit, privacy UI seam, mandatory seven security documents/risk register.
Existing financial SQL checks tenant+Owner, not consent. Fixed writers run as
definer and also need consent checks; route-only checks would be insufficient.
Workers have source-scoped synthetic markers, no financial query capability.

Baseline command (local Python3.12 existing venv), exit0,96 passed:
`.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_api.py tests/backend/unit/test_identity.py tests/backend/unit/test_tenancy.py tests/backend/unit/test_workspaces.py tests/backend/unit/test_finance_api.py tests/backend/unit/test_worker.py`.

## Plan and contract reconciliation

Add p011_0011 after p010_0010, without editing predecessor migrations. Explicit
consent has tenant, grantor, source workspace, fixed Phase0 synthetic policy
version, purpose financial_data or synthetic_demo, revision, timestamps and
revocation. No inferred/backfilled active grants from membership or ownership.
Grant requires current verified tenant plus Owner; grants never create either.
Revocation/list expose minimal own metadata, not source names/facts. Regrant uses
a new identity; old queued jobs never regain authority.

Financial SELECT RLS and fixed source writers require financial_data consent;
allocation target authority remains independent Owner permission. Provider calls
check before access/persistence. Writes hold consent SHARE locks through commit;
revoke locks/updates consent only, avoiding scope/consent lock inversion. A
transaction that wins authorization may commit before revoke succeeds; after
successful revocation no newly unauthorized commit is permitted. Existing SQL
timeouts remain bounded; no privilege/RLS bypass or claim of instant remote purge.

worker.scopes bind exact consent identity+revision; existing unbound scopes fail
closed until explicitly granted/bound. Preserve existing principal/tenant/Owner/
membership/scoped operation locks and broker idempotence. Revocation's consent
status/revision is atomic invalidation; do not update worker scope while holding
consent. Demo activation must carry an explicit versioned consent choice; it must
not silently grant through new workspace membership. Existing synthetic fixtures
must make explicit grant actions, retaining separate no-consent negative cases.

Security audit stores closed action/outcome, actor/target opaque references and
timestamp only, with tenant/actor-scoped reads and no runtime edit/delete grant.
It is separate from identifier-free technical telemetry. No financial payload,
session/provider token, source description, raw request or invented legal basis.

## Validation and migration plan

Unit/type/lint/OpenAPI generated client + privacy web tests/build. Actual isolated
PostgreSQL current/clean/upgrade/protected restore, runtime privilege/RLS/pool and
both consent race orderings. Dedicated existing worker harness required; backend
skips cannot substitute for broker/worker evidence. Capture exact commands/exit
codes and failures. No shared database migration; rollback is reviewed forward
repair/protected restore, never shared reset or auto-grant old data.

## Documentation lifecycle assessment

Create THREAT_MODEL, DATA_CLASSIFICATION, ACCESS_CONTROL, DATA_RETENTION,
CONSENT_MODEL, INCIDENT_RESPONSE, COMPLIANCE_CHECKLIST and risk register; map actual
synthetic trust/lifecycle/support boundaries, backup/operator access and future
provider/AI/encryption/legal gates. Unknown retention periods/SLAs remain explicit
pending decisions. Add proposed ADR-009/011 implementation records; preserve
ADR-008/010 history/status and update compatible links. Update README, privacy
guide, API schema/client, worker/demo commands, security test guide, phase state
and roadmap with actual evidence. No certification or provider deletion claim.

## Rolling-wave planning assessment

Accepted11/16 (68.75%); P0-11 acceptance would project12/16 (75%), not reached by
implementation/review. PLAN-01-001: propose bounded Phase1 reconciliation+pack
preparation now for that projected milestone, covering namespace/consent/version/
cursor/deletion/event ordering, accepted financial/worker contracts and provider
rights gaps. Maintainer owns separate planning approval; no Phase1 execution.
PLAN-02-001 retains provisional analytics currency/coverage/freshness boundaries
and N+2 reconciliation. Phase1 specified/unreconciled with no approved pack;
Phase2 draft and no pack, later phases unchanged. Mandatory security completion
is in scope; optional future planning does not block this task.

## Outstanding evidence and handoff

Implementation, final tests, acceptance matrix and independent source-bound
review pending. No task acceptance, hosted CI, deployment or security certification
is implied. The implementing agents cannot mark this task completed.

## Validation recovery checkpoint

Initial snapshotabcc92c: actual isolated PostgreSQL current profile63 passed,
5 skipped,1 failed (exit1) at the accepted provider multi-workspace test: its
second source lacked the now-required explicit business grant. Added that exact
test action, preserving all discovery/enrichment isolation assertions; did not
auto-grant business fixtures generally. All owned test resources were cleaned.

Independent review resolved two P2s before final validation: audit now covers
provider namespace/worker authority lifecycle as well as tenant/Owner/consent;
raw finance_account must check processing consent on both the supplied source
workspace and the Connection's workspace. The latter has a negative42501/no-row
and identical positive-after-explicit-regrant regression. Allocation target
permission stays independent; no wider source-read cascade is invented.

Initial Linux unit run atabcc92c:291 passed,4 failed. These were the progress
exporter's P0-10 acceptance projection, omitted when recording the newly accepted
task. Separate main commit22923a2ada5180411dce46db3aaec1953c0166ca adds only its
public acceptance receipt and exact11/16 progress assertions. All4 Linux progress
tests then passed; GitHub main read back at22923a2, with no P0-11 implementation.
Final Linux full regression will be repeated on the final source pin.

Local checks so far: privacy24 units, total70 web cases and51 repository cases
(1 pre-existing skip) passed. Strict Linux-platform mypy passed69 source files;
OpenAPI/generated client consistency and client typing passed. Initial web
typecheck rejected a named page export; made it internal. Initial ESLint rejected
synchronous loading-state updates from the effect; initialization now uses its
existing loading state and asynchronous results, with event-driven transitions.
No lint rule/assertion was disabled. Final receipts remain required below.
