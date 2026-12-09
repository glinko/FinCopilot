# P2-22 — Privacy lifecycle and derived-data security

Status: proposed task; execution pending. Phase: 2. Criticality: critical.
Source of status: [manifest](implementation.yaml); this static specification is not completion evidence.

## Objective and functional requirements

- Extend revocation, deletion, export and restore controls to new entities, caches, evidence and queued jobs. Perform targeted threat-model updates throughout development.
- Acceptance: revocation during calculation, cache retrieval after permission changes and derived-data deletion tests pass.

- Include global principal preference, recipient-derived totals and new admin/invitation records in explicit minimal retention/export/erasure/restore handling. No unapproved production retention duration or field expansion.

- Cover new contacts/challenges/capture, enrollment, public/private brand revisions, management audit and preset records in minimal scoped retention/export/erasure/restore; no raw secrets or implicit global deletion.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-02, P2-15, P2-21, P2-49.
Start dependencies: none. Apply the advisory-dependency policy to actual interfaces;
this draft does not authorize preliminary execution or bypass phase acceptance.
Phase 1 acceptance, current reconciliation, reviewed Phase 2 pack and explicit
execution authorization remain separate. Complete one assigned task per run.

## Pre-implementation audit and implementation steps

1. Pin source/worktree and dependency reports; preserve unrelated changes. Inspect
   actual APIs, permissions, migrations, worker/event and UI seams before editing.
2. Record reuse/adapt/missing/conflict, exact baseline checks, affected decisions,
   migration/data preservation and rollback/forward-fix in the task report.
3. Implement the smallest coherent authorized slice using existing modules; resolve
   real scope/security/financial questions before affected code. Do not copy mock logic.
4. Run relevant real checks and financial/security/negative/concurrency regressions;
   record commands, environment, exit codes and missing evidence truthfully.
5. Update documentation and report/manifest together; stop at verified closure,
   a real blocker/decision or the mandatory phase-acceptance gate.

## Technical, financial and security invariants

Reuse one canonical financial store/engine and generated clients. Exact Money,
currency, revisions and source facts remain authoritative. Context, attribution,
management metadata, operations roles and presentation mode do not grant financial access.
The explicit ADR-027 tenant-staff read capability is separately authorized by current
role, customer agreement and source/purpose rights; it is not an Owner/RLS bypass. Preserve
current source/consent and actual-recipient ADR-021/022/023 boundaries, protected
manual decisions, atomic allocation conservation, idempotency and revocation races.
Unknown/stale/partial is not zero or complete. No cross-tenant totals, automatic
FX, private payload logs, credentials, money movement, live customer data or
unapproved provider/worker/paid/external-service activation. Preserve applied
migrations; test actual constraints on isolated real PostgreSQL where relevant.

## Test scenarios and acceptance criteria

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-22). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| F2-004 | Shared allocation from private account | Only approved details disclosed |
| F2-046 | Permission revocation during rebuild | Results inaccessible; no prohibited persistence |
| F2-047 | Cache collision across workspaces | No leakage |
| F2-048 | Evidence request after grant revocation | Denied even with previously issued reference |
| F2-049 | Data deletion and restore workflow | Derived data does not reappear unlawfully |
| F2-054 | Sensitive values in logs/traces | Absent from unapproved telemetry |
| PRIV-01 | New entity lifecycle | Planning/relationships/recurrence/insights, global preference, recipient-derived reads and admin records follow explicit export/erasure/retention/restore rules; permission loss denies reads before asynchronous cleanup. |
| RECIP-02 | Recipient overlap/revoke and field minimization | Duplicate delivery of the same verified contribution stays counted once; unproven overlap withholds affected total. Revocation invalidates totals/evidence/cache immediately; no category/source/balance/original-amount expansion. |
| PREF-01 | Principal-wide preference | One current principal preference applies across their tenant contexts/devices; tenant switching neither resets it nor shares preferences with another principal. No tenant override UI/storage in Phase02. |
| TR-16 | Separate lifecycle operations | Membership suspension, scoped erasure and global identity deletion cannot touch foreign tenant/bank data; queued work cannot revive access. Assigned scope: L1 |
| TR-20 | Secrets and contact minimization | No OTP, token, invitation URL or contact PII in unapproved logs/analytics/screenshots; no financial payload to delivery vendors. Assigned scope: L1 internal; L2 later |
| MR-16 | Protected capture lifecycle | Tokens/codes never reach logs/artifacts/screenshots; protected TTL/size and nonce-owned cleanup preserve other runs. Assigned scope: L1 |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-22_REPORT.md` when work starts. The report may be
absent before execution. No new orchestration framework, duplicated domain store,
speculative provider entitlement or unrelated future-phase feature belongs here.
Update relevant API/OpenAPI/client, metric/scope, privacy/retention, migration/
recovery, UI and readiness documents with implementation. Assess downstream impact;
Phase 3 documentation is deferred until Phase 2 development under the maintainer's
current sequencing instruction. Preserve its existing provisional draft.

## Acceptance route and handoff

review_required: false.
Normal step completion follows STEP_ACCEPTANCE_POLICY: implementer_verified only with authorized-plan conformance, current required checks and no unresolved question/deviation.
No self-approval of the pack, phase transition, deployment or next task is implied.
Record actual implemented/tested source and hand off verified interfaces; future
tasks must revalidate authority rather than trusting a manifest flag alone.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: USR-03, USR-18, USR-19, USR-20, OPD-25, TAD-16 (draft), TAN-06 (draft), TAN-08 (draft).

Deliver customer access-transparency and reviewed export/delete/withdrawal status interfaces for USR-19/20, separating membership, identity, financial erasure, provider disconnect and analysis authority. Enforce source/role/agreement fences in queued work, caches and restore; do not claim whole-backup deletion before actual proof. Include TAA-04/05/07 and STAT-04. Existing Owner privacy lifecycle is reused, not retroactively reopened.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
