# P2-49 — Versioned brand publication and tenant capability policies

Status: [completed, implementer_verified](reports/P2-49_REPORT.md) on the isolated synthetic stack.
Source of status: [manifest](implementation.yaml). Phase acceptance remains separate.
Authority: [ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md).

## Objective and functional requirements

- Implement separate versioned draft/validate/preview/publish/history/restore brand and registration/capability policy snapshots with immutable approved assets and explicit management publication authority.
- Atomically activate an allowed snapshot using current tenant/capability/session revisions and idempotency; rollback creates a new currently valid revision, never revives revoked grants/entitlements or old challenges. Public projection stays separate from private drafts/settings.
- Effective availability is released implementation intersected with allowed tenant configuration and current actor/consent. No provider/AI/paid/issuer/mock-mode activation checkbox; no default or override that changes the global user CLASSIC/MODERN choice. Deliver scoped management UX using real APIs.

## Context and prerequisites

Read [pack](README.md), [phase](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[root instructions](../../../AGENTS.md), [execution](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), accepted ADR-014/025/026
and the [registration](TENANT_REGISTRATION_PLAN.md),
[management](TENANT_MANAGEMENT_PLAN.md), [mock](REGISTRATION_MOCK_DELIVERY_PLAN.md)
plans. Preserve current financial/identity/privacy contracts and actual source evidence.

Recommended dependencies: P2-38, P2-48, P2-33.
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

[Assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-49).
The required scope is L0/L1 as specified below. Future L2 portions are tracked,
not silently passed, waived or counted as delivered by a fixture.

| Case | Scenario | Observable required result | Level |
|---|---|---|---|
| TA-03 | Management tenant isolation | Own-tenant admin cannot read/write/preview another tenant or nested assets/catalog through guessed/mixed IDs. | L1 |
| TA-07 | Versioned publication | Draft/save/validate/publish/restore and concurrent retries/timeouts preserve valid revisions, atomicity and receipts. | L1 |
| TA-08 | Asset safety | Unsafe logo/HTML/JS/CSS/URL, SSRF and oversized assets rejected; approved immutable assets preserve referenced versions. | L1 |
| TA-09 | Public versus preview | Publish updates the public allowlist; private drafts/settings/secrets remain private and preview uses scoped synthetic data. | L1 |
| TA-10 | Capability limits | Known catalog, defaults and platform entitlement ceilings enforced server-side; unknown keys and unreleased capabilities denied. | L1 |
| TA-11 | No activation checkbox | Provider/live/AI/paid/issuer/mock mode cannot be enabled by tenant checkbox or forged management payload. | L1 |
| TA-14 | Registration policy publication | Published open/invite/approval and allowed-method changes affect new/stale signup attempts without admin elevation. | L1 |
| TA-16 | Browser write security | Origin/CSRF/session generation/replay, role expiry and stale tabs protect mutations. | L1 |
| TA-17 | Attributable audit | Actor/action/revision/reason are accurate, atomic/recoverable, minimized and scoped. | L1 |
| TA-18 | Invalidation and restore | Caches, events, workers and restore cannot reinstate revoked capabilities or old authority. | L1 |
| TA-19 | Upgrade regressions | Clean/nonempty migration preserves tenant IDs/settings/read API and existing registration paths. | L1 |
| TA-20 | Management UI evidence | Keyboard/mobile/screen reader/contrast/error/conflict and source-bound runtime receipts; no local mock array presented as actual management. | L1 |
| TR-22 | Server-enforced configuration | Tenant method and dashboard/capability restrictions enforced by consumers/API; hiding a button is insufficient. | L1 |
| R2-PRESET-01 | Global preference precedence | Tenant catalog chooses layout/widgets only; explicit global user choice and existing/new defaults persist across tenant changes, publish and fallback without tenant override storage. | L1 |

## Deliverables and handoff

Source-bound contracts/code/tests and required generated API/client/runbooks,
scope/upgrade/recovery/privacy evidence, actual results and `reports/P2-49_REPORT.md`
when execution begins. A pure UI fake cannot
close a required real internal integration; missing capability stays blocked.

Review_required: false. Normal implementer-verified step closure follows the
[step policy](../STEP_ACCEPTANCE_POLICY.md) only within approved scope and with
current mandatory evidence. Independent phase acceptance is P2-52. No phase,
provider/real delivery or deployment acceptance is implied by this document.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: USR-01, OPD-02 (draft), OPD-09 (draft), OPD-11 (draft), OPD-12 (draft), TAD-02 (draft), TAD-03 (draft), TAD-04 (draft), TAD-05 (draft), TAD-07 (draft), TAD-08 (draft).

Deliver current published brand, method/enrollment policy and capability ceilings used by USR-01/02/17. Include tenant agreement document/version publication contract with P2-38/41; changing content invalidates stale acceptance attempts and never creates customer acceptance. Brand/entitlement publication does not grant raw staff access or enable provider/live/AI/paid services.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
