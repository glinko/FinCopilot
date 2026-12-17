# P2-36 — Sanitized incident workflow and operations audit

Status: [completed, implementer_verified](reports/P2-36_REPORT.md) on the isolated synthetic stack.
Source of status: [manifest](implementation.yaml). Phase acceptance remains separate.

## Objective and functional requirements

- Implement acknowledge/eligible-responder assignment/sanitized note/resolve/reopen for technical incident records with revisions and actual actor audit.
- Incident updates neither execute repairs nor prove fresh health. No external notification service, invented on-call/SLA, raw payload storage or responder assignment that grants authority. Settle retention and evidence fields first.
- Acceptance evidence: Verify allowed transitions and concurrent revisions, grant/environment revocation races, responder eligibility, note/event redaction, truthful health separation and no implicit message or repair action.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-35.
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

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-36). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| SADM-TEST-03 | SADM-TEST-03 source requirement | Hostile tokens, emails, tenant/source IDs, SQL, bank payloads and exception text cannot enter technical events, dimensions, incident notes/exports or error responses; registry remains a separate allowlisted projection |
| SADM-TEST-04 | SADM-TEST-04 source requirement | Incident writes preserve actual attribution, allowed transitions and revision ordering; responder assignment cannot grant authority; resolve/reopen never fabricates health or sends messages |
| SADM-TEST-05 | SADM-TEST-05 source requirement | Privilege/environment revocation versus in-flight read/write/action and late responses has defined fail-closed outcomes; returned roles cannot revive old capabilities |
| SADM-TEST-08 | SADM-TEST-08 source requirement | No arbitrary command/SQL/URL/file access, direct payload/writer access, public scrape exposure, backup export, impersonation or tenant/operations self-grant is introduced |
| SADM-TEST-10 | SADM-TEST-10 source requirement | Real PostgreSQL privilege/RLS negatives, clean/nonempty upgrade and protected recovery, identity/browser integration and existing tenant/financial/privacy regressions pass at the intended revision |
| PRIV-01 | New entity lifecycle | Planning/relationships/recurrence/insights, global preference, recipient-derived reads and admin records follow explicit export/erasure/retention/restore rules; permission loss denies reads before asynchronous cleanup. |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-36_REPORT.md` when work starts. The report may be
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

Traceability: OPD-08 (draft), OPD-09 (draft), OPD-19, OPD-20, OPD-21.

Extend sanitized finding workflow for OPD-19–21: current eligible assignee and self-assignment, immutable attribution, optimistic conflicts, reassignment after access loss; In progress separate from verified resolution/reopen; personal due/change/cancel with explicit timezone and authoritative clock. Snooze leaves shared unresolved/critical findings visible, handles escalation/resolution/revocation races and enables no external email/SMS/Slack. Reuse technical incident identity only where its scope is authorized; platform management findings use a separately scoped adapter, never a global raw incident feed.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
