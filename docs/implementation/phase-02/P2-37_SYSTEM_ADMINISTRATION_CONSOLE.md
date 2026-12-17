# P2-37 — System administration console

Status: [completed, implementer_verified](reports/P2-37_REPORT.md) on the isolated synthetic stack.
Source of status: [manifest](implementation.yaml). Phase acceptance remains separate.

## Objective and functional requirements

- Deliver the accepted English system health/incidents/runbooks/usage and minimum tenant operations overview with current environment-scoped authority.
- Use technical projections only. Recovery controls remain absent/disabled until a separately approved action catalog and scoped implementation exist; no shell/SQL, protected backup contents, impersonation, finance access or tenant-role writer.
- Acceptance evidence: Verify technical read/incident browser flows, stale/unknown/denied/conflict/uncertain states, responsive accessibility, scope invalidation and no financial disclosure or enabled unimplemented recovery action.

- No product operations-enrollment controls in Phase02; show only granted technical reads/incident writes. Protected manual enrollment remains the authority; OPS-UI-01 is a future early Phase03 stage.

- P2-48 platform management is a separately authorized module. No operations-enrollment UI is added here; Phase03 OPS-UI-01 remains separate.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-35, P2-36.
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

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-37). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| SADM-TEST-01 | SADM-TEST-01 source requirement | Exact current operations/environment grants permit only their capability; tenant_admin, portal admin, ordinary user, revoked operator, wrong environment and forged scope are denied |
| SADM-TEST-02 | SADM-TEST-02 source requirement | System administrator without independent financial grants cannot read accounts, transactions, balances, source/consent inventories, exports or hidden financial counts through direct or indirect paths |
| SADM-TEST-03 | SADM-TEST-03 source requirement | Hostile tokens, emails, tenant/source IDs, SQL, bank payloads and exception text cannot enter technical events, dimensions, incident notes/exports or error responses; registry remains a separate allowlisted projection |
| SADM-TEST-04 | SADM-TEST-04 source requirement | Incident writes preserve actual attribution, allowed transitions and revision ordering; responder assignment cannot grant authority; resolve/reopen never fabricates health or sends messages |
| SADM-TEST-05 | SADM-TEST-05 source requirement | Privilege/environment revocation versus in-flight read/write/action and late responses has defined fail-closed outcomes; returned roles cannot revive old capabilities |
| SADM-TEST-06 | SADM-TEST-06 source requirement | Conditional action authorization, allowlisted targets, replay/idempotency, retry caps, current worker/source/consent and both revoke/effect orderings hold; timeout/unknown outcome cannot duplicate an external effect |
| SADM-TEST-07 | SADM-TEST-07 source requirement | Pausing/retrying/configuration cannot starve revocation/privacy/cleanup, bypass approved capacity/budget caps, enable paid refresh, release unavailable features or change financial semantics |
| SADM-TEST-08 | SADM-TEST-08 source requirement | No arbitrary command/SQL/URL/file access, direct payload/writer access, public scrape exposure, backup export, impersonation or tenant/operations self-grant is introduced |
| SADM-TEST-09 | SADM-TEST-09 source requirement | English desktop/mobile UI handles loading, partial, stale/unknown, empty, denied, conflict and uncertain outcomes; keyboard/focus and scope invalidation work; unavailable counts are not zero |
| SADM-TEST-10 | SADM-TEST-10 source requirement | Real PostgreSQL privilege/RLS negatives, clean/nonempty upgrade and protected recovery, identity/browser integration and existing tenant/financial/privacy regressions pass at the intended revision |
| OPS-01 | Protected manual enrollment | Only the protected platform-owner procedure assigns/revokes exact environment/capability grants; tenant/portal/ordinary operators cannot self-enroll. No product grant-management UI or accidental private-metrics exposure. |
| OPS-02 | No recovery or enrollment UI claim | Console exposes implemented technical reads/incident writes only; repair and grant-management controls are absent/disabled. Future OPS-UI-01 is not marked delivered by a runbook or mockup. |
| UI-01 | Responsive accessible real states | Authenticated screens at320/390/768px and desktop/200% zoom provide keyboard/focus/table alternatives; loading/empty/partial/stale/denied/conflict/error do not fabricate zero or restore a previous scope. |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-37_REPORT.md` when work starts. The report may be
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
