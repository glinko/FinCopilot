# P1-07 — Connection lifecycle

Status: in_progress. Base fb1a0ca; branch codex/p1-07-lifecycle.
Continuation selects one Phase 1 task after completed P1-06. P1-04 prerequisite
is accepted at ee51f48; actual Profile/session, source/consent and scoped binding
interfaces inspected. CR-0001 remains closed. Two unrelated root transfer files
are preserved; no other worktree/run is resumed.

## Baseline and reconciliation

Reuse independent providers/Profile ports, immutable canonical/source IDs,
P1-06 binding/ref inventory, BFF/CSRF and existing PostgreSQL verification harness.
Missing: durable independent lifecycle dimensions, source acquisition gate,
out-of-order/generation-safe operation state, repair control/UI and cooldowns.
Existing Mock disconnect is process-local; Quiltt read client does not expose
mutation support. Unknown is not healthy; SYNCED alone proves no history/enrichment.

Windows baseline: `.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_provider_contract.py tests/backend/unit/test_provider_routing.py tests/backend/unit/test_profile_client.py`:
exit0, 55 passed. Existing VM resources and clean verification checkout inspected;
no live configuration, customer data or provider credential is read/changed.

## Plan and scope

1. Independent typed state machine and verified schema enum mapping; unknowns
   remain unknown, authorization/revocation wins over late success.
2. Append migration0017 with source-bound lifecycle/operation state, immutable
   event evidence, concurrency/revision/cooldown controls, non-bypass RLS/writers.
3. Wire gateway acquisition denial plus BFF lifecycle/UI, explicit local disconnect,
   server-verified Mock repair, truthful unsupported refresh and asynchronous states.
4. Actual unit/PG/security/clean/restore/browser checks, generated API client and
   lifecycle/error/security/retention/roadmap documentation. No package/base-image,
   infrastructure, scanner threshold, Actions, push, merge or deployment changes.

An actual boundary decision was raised in [ADR-019](../../../decisions/ADR-019-sandbox-repair-boundary.md):
existing populated-Profile browser repair extends the fresh-only P1-05 capability.
Maintainer approved: «Да, разрешаю этот ограниченный Sandbox repair». ADR-019 is
accepted for this bounded implementation; no deployment or live provider experiment
is implied. Completion route follows STEP_ACCEPTANCE_POLICY; routine verification
does not require a second approval of the same design.

## Planning and documentation

Seven prior Phase 1 steps are closed; no approved mandatory denominator/milestone
is inferred. Phase 2/3 drafts exist. Lifecycle/source generation, unavailable
coverage, immutable identity and explicit disconnect-versus-deletion affect P1-10,
11/12/14/19/21 and future analytics; record handoff without implementing them.
Maintain lifecycle runbook, source/gateway contracts, access/consent/threat/retention,
API/client, task/report/manifest and roadmap facts. Actual validation follows.

## Implementation and intermediate checks

Durable source control, independent dimensions, exact nine-enum mapping and
generation/revision checks are implemented with FORCE RLS and private predecessor
writer wrappers. Gateway/protected writers serialize applicable acquisition with
disconnect. Mock and bounded Quiltt repair reuse canonical IDs and consent;
populated Profile cancellation does not withdraw its entire context. Temporary
tokens reuse P1-05 issuance/escrow/crash cleanup, with fresh whole-inventory proof
on every repair launch/retry and post-callback. SDK has one active memory-only
launch. Unsupported refresh cannot advance freshness. No original bank facts or
financial calculations change.

Intermediate failures are retained rather than passing claims:

- d2f455c native isolated migration failed before tests: reserved SQL identifier
  authorization. Renamed the DB column source_authorization; public typed field
  stays authorization. Owned isolated resources were cleaned.
- 978af23 migration succeeded; 12 existing tests passed, then initial Sandbox
  setup failed with a closed ConnectorFailure. Investigating schema-only driver
  diagnostics without query parameters/tokens; existing assertions remain.
- 7c8c106 native Python formatter rejected one route dictionary; expanded it to
  the required format. No formatting baseline or immutable pin was weakened.
- Windows full mypy reports 13 pre-existing POSIX-only API errors in portal_storage,
  portal_scan and telemetry/server. Native Linux remains authoritative; no ignore
  was introduced. Changed route modules previously typechecked locally.

Windows web checks: lint exit0 (one existing review-profile.mjs unused-variable
warning); web/client typechecks exit0; full suite95 passed; generated client and
local OpenAPI agree; production webpack build exit0. Native/PG/browser final
evidence is still pending; step remains in_progress.
