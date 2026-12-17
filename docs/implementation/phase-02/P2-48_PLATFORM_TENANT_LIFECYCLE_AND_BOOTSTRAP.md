# P2-48 — Platform tenant lifecycle and first-administrator bootstrap

Status: [completed, implementer_verified](reports/P2-48_REPORT.md) on the isolated synthetic stack.
Source of status: [manifest](implementation.yaml). Phase acceptance remains separate.
Authority: [ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md).

## Objective and functional requirements

- Implement minimum paginated platform tenant registry/create/detail and scoped suspend/archive/reactivate through explicitly protected manually granted management authority. No customer lookup, financial counts or blanket cross-tenant finance query.
- Bootstrap first tenant admin with a separate management-authorized one-use acceptance flow, not a zero-membership caller impersonating an existing tenant admin. No default password, operator auto-enrollment, financial workspace or bank grant.
- Pin actual lifecycle effects on enrollment/sessions/workers/privacy, recovery and data preservation before writer/migration. Tenant-admin remains own-tenant only; no product operations-enrollment UI, arbitrary issuer/secret editor or identity deletion.

Bootstrap may operate a closed unpublished draft tenant under the protected
management contract. Its initial L1 tests use a real already-verified immutable
issuer-subject recipient; no new email subsystem or active-tenant admin is assumed.
Contact-addressed acceptance must obtain genuine contact proof and is repeated in
P2-51 after P2-42. Do not advertise an unverified path or introduce a circular
requirement that public signup must exist before its management/brand foundation.

## Context and prerequisites

Read [pack](README.md), [phase](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[root instructions](../../../AGENTS.md), [execution](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), accepted ADR-014/025/026
and the [registration](TENANT_REGISTRATION_PLAN.md),
[management](TENANT_MANAGEMENT_PLAN.md), [mock](REGISTRATION_MOCK_DELIVERY_PLAN.md)
plans. Preserve current financial/identity/privacy contracts and actual source evidence.

Recommended dependencies: P2-38, P2-39, P2-31, P2-32.
Start dependencies: none. Dependencies recommend actual interface sequencing;
they do not approve preliminary code, a task batch, infrastructure or a phase.
Accepted P1-26/current reconciliation and explicit Phase02 execution remain required.

## Pre-implementation audit and execution

1. Pin actual source/schema/issuer/config and dependency reports; record baseline
   commands, failures and reuse/adapt/missing/conflict. Do not assume an installed
   broker/verifier or copy stale Phase01 planning placement.
2. Settle actual compatibility/authority/field/retention/version contracts before
   affected writes; escalate material departures from the accepted scope.
3. Implement the smallest coherent slice in existing modules, generated-client
   conventions and approved identity/tenant boundary. No unrelated refactor or
   second financial/identity engine. Use additive reviewed migrations only.
4. Run assigned tests at the intended source with real restricted DB and actual
   internal identity/browser where required. Capture-only/offline is labeled;
   hosted provider proof needs its separate approved environment and credentials.
5. Record observable results, limits, exact commands/exit codes and cleanup;
   update API/client/security/privacy/runbooks/report/manifest. Stop after this task.

## Technical and security invariants

Financial source/consent and exact Money are independent of membership, brand,
management and presentation. No admin financial bypass, arbitrary issuer/command,
identity merge by contact, private payload/OTP logs or hidden inbox. Bank facts,
ownership and legacy identifiers remain authoritative. Recheck current role,
source/grant/policy/session versions at read/write/commit and invalidate late
responses, queued work and caches after revocation. Real RLS/constraints and
concurrency tests cannot be replaced by mocks. Unknown/unavailable is never zero
or a fabricated successful action. Test only synthetic records and owned resources.

No runtime/shared issuer change, resource/SMTP/DNS exposure, paid service,
actual external send or real-customer data is authorized by this planning scope.
Preserve ADR-025 global preference, capture-only delivery and manual operations
enrollment; later actual delivery/provider/release claims need L2/L3 evidence.

## Test scenarios and acceptance criteria

[Assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-48).
The required scope is L0/L1 as specified below. Future L2 portions are tracked,
not silently passed, waived or counted as delivered by a fixture.

| Case | Scenario | Observable required result | Level |
|---|---|---|---|
| R2-MGMT-01 | Separate platform tenant management | Protected manually granted management capability creates/suspends/archives/bootstraps tenant; tenant admin stays own-tenant; operations reader cannot gain this writer or enrollment UI. | L1 |
| TA-01 | Management authority | Only an explicitly scoped management actor enters management functions; ordinary signup or forged role denied. | L1 |
| TA-02 | Minimum platform registry | Tenant list/detail excludes customer finances, financial counts, contacts and private global identity records. | L1 |
| TA-03 | Management tenant isolation | Own-tenant admin cannot read/write/preview another tenant or nested assets/catalog through guessed/mixed IDs. | L1 |
| TA-04 | Financial separation | Management authority never bypasses financial API/workspace/export/worker checks or actual non-bypass RLS. | L1 |
| TA-05 | Tenant bootstrap | Tenant draft/create and first-admin invitation are idempotent, with no default password, operator auto-membership or implicit financial workspace. | L1 |
| TA-06 | Delegation and revocation | Only permitted tenant roles are delegated; last-admin protection/recovery and lost authority prevent queued privilege gain. Platform operations enrollment remains protected manual in Phase02. | L1 |
| TA-15 | Tenant lifecycle | Suspend/archive/reactivate preserve facts, grants and consent semantics; no remote destructive side effect or bypass of privacy controls. | L1 |
| TA-16 | Browser write security | Origin/CSRF/session generation/replay, role expiry and stale tabs protect mutations. | L1 |
| TA-17 | Attributable audit | Actor/action/revision/reason are accurate, atomic/recoverable, minimized and scoped. | L1 |
| TA-18 | Invalidation and restore | Caches, events, workers and restore cannot reinstate revoked capabilities or old authority. | L1 |
| TA-19 | Upgrade regressions | Clean/nonempty migration preserves tenant IDs/settings/read API and existing registration paths. | L1 |
| TA-20 | Management UI evidence | Keyboard/mobile/screen reader/contrast/error/conflict and source-bound runtime receipts; no local mock array presented as actual management. | L1 |

## Deliverables and handoff

Source-bound contracts/code/tests and required generated API/client/runbooks,
scope/upgrade/recovery/privacy evidence, actual results and `reports/P2-48_REPORT.md`
when execution begins. See the [execution report](reports/P2-48_REPORT.md). A pure UI fake cannot
close a required real internal integration; missing capability stays blocked.

Review_required: false. Normal implementer-verified step closure follows the
[step policy](../STEP_ACCEPTANCE_POLICY.md) only within approved scope and with
current mandatory evidence. Independent phase acceptance is P2-52. No phase,
provider/real delivery or deployment acceptance is implied by this document.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: OPD-01 (draft), OPD-02 (draft), OPD-03 (draft), OPD-04 (draft), OPD-05 (draft), OPD-06 (draft), OPD-07 (draft), OPD-08 (draft), OPD-09 (draft), OPD-10 (draft), OPD-11 (draft), OPD-12 (draft), OPD-13 (draft), OPD-14 (draft), OPD-15 (draft), OPD-16 (draft), OPD-17, OPD-18, OPD-19, OPD-20, OPD-21, OPD-22, OPD-23, OPD-24, OPD-25.

Own the platform-operator tenant overview, separate from P2-37 technical operations. Implement OPD-17/18 personal persistent pins/order/open and saved search/filter/sort conditions (not result snapshots); schema changes and revoked/suspended tenants cannot restore unauthorized content or silently widen filters. Integrate scoped P2-36 finding assignment/In progress/personal reminder controls and P2-35 protected OPD-22–25 cards/quality/suppression. Registry TA-02 still exposes no customer rows/financial counts: statistics are a separate purpose-authorized projection. No implicit raw finance, operations enrollment or external notifications.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
