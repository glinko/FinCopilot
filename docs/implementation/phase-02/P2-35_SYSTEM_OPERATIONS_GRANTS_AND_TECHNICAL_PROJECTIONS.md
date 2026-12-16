# P2-35 — System operations grants and technical projections

Status: [in progress](reports/P2-35_REPORT.md). Phase: 2. Criticality: critical.
Source of status: [manifest](implementation.yaml); this static specification is not completion evidence.

## Objective and functional requirements

- Define and implement separately authorized operations-principal/environment/capability read projections over verified P0-13/P1-22 telemetry and minimum tenant operations metadata.
- No inferred platform role from tenant/portal membership, wildcard finance scope, public private-metrics listener, identifier labels or payload/log search. Settle grant enrollment/assurance/revocation and minimum projection fields before coding.
- Acceptance evidence: Verify exact environment grants, ordinary/tenant/portal/revoked denial, bounded metadata, stale/unknown semantics, telemetry redaction, own-user audit separation and no financial/source/consent/participant inventory.

- Enrollment/revocation is a protected platform-owner procedure with exact principal/environment/capability grants; no product grant-management UI. Early Phase03 OPS-UI-01 owns that future interface.

- Technical operations authority is not platform tenant-management authority. P2-38/48 define that separate manually granted capability; no new cross-tenant writer follows from an operations reader.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-01, P2-02.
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

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-35). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| SADM-TEST-01 | SADM-TEST-01 source requirement | Exact current operations/environment grants permit only their capability; tenant_admin, portal admin, ordinary user, revoked operator, wrong environment and forged scope are denied |
| SADM-TEST-02 | SADM-TEST-02 source requirement | System administrator without independent financial grants cannot read accounts, transactions, balances, source/consent inventories, exports or hidden financial counts through direct or indirect paths |
| SADM-TEST-03 | SADM-TEST-03 source requirement | Hostile tokens, emails, tenant/source IDs, SQL, bank payloads and exception text cannot enter technical events, dimensions, incident notes/exports or error responses; registry remains a separate allowlisted projection |
| SADM-TEST-05 | SADM-TEST-05 source requirement | Privilege/environment revocation versus in-flight read/write/action and late responses has defined fail-closed outcomes; returned roles cannot revive old capabilities |
| SADM-TEST-08 | SADM-TEST-08 source requirement | No arbitrary command/SQL/URL/file access, direct payload/writer access, public scrape exposure, backup export, impersonation or tenant/operations self-grant is introduced |
| OPS-01 | Protected manual enrollment | Only the protected platform-owner procedure assigns/revokes exact environment/capability grants; tenant/portal/ordinary operators cannot self-enroll. No product grant-management UI or accidental private-metrics exposure. |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-35_REPORT.md` when work starts. The report may be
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

Traceability: OPD-13 (draft), OPD-22, OPD-23, OPD-24, OPD-25, TAD-12 (draft), TAN-02 (draft).

Add a separately purpose-authorized protected aggregate module for OPD-22–25 and STAT-01–04 alongside unchanged technical-operations projection boundaries. Define client/account denominators, cohorts, fields, retention, source rights, small-group and differencing controls before collection. Implement isolated dedup/collector/projection using synthetic data first; pseudonymous input is protected. An operations or tenant-management grant alone does not grant statistics or raw customer reads. No default external analytics, financial amounts/merchant telemetry or customer identifier metric labels.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
