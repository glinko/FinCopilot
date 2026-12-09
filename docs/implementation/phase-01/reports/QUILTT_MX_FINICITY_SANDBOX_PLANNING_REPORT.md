# FOLLOWUP-QUILTT-MULTI-01 — planning report

## Status and review

Date: 2026-12-08. Invocation: explicit maintainer assignment to inspect roadmap and add missing MX/Finicity-through-Quiltt Sandbox planning.

Documentation delivery: prepared; validation recorded below. Implementation baseline: **proposed**, not independently accepted. This report is a planning artifact for an existing follow-up, not a new implementation task or phase acceptance carrier. No completed task is reopened or newly accepted here.

## Git and environment

- Base: `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`.
- Branch/worktree: `codex/p1-16-financial-taxonomy`, `C:\Users\admin\FinCopilot`.
- Environment: Windows / PowerShell; source/documentation inspection only.
- Existing unrelated edits: CLASSIC/MODERN design and roadmap additions, Phase2 specification, history-storage plan and transfer artifacts. Preserved.
- No implementation revision, PR, provider activation or deployment produced.

## Pre-implementation audit

The roadmap already contained FOLLOWUP-QUILTT-MULTI-01, but only as a generic capability-expansion follow-up. The [2026-12-07 receipt](../../../providers/QUILTT_MULTI_AGGREGATOR_ASSESSMENT.md) records MX/Finicity enabled in the owned Sandbox and a separate multi-provider Connector. It explicitly does not prove actual bank linking, fallback, canonical import or UI readiness. The receipt was inspected, not refreshed against Dashboard in this run.

Current source still restricts `ConnectorConnection.provider` and `ConnectorAccount.provider` in `apps/api/src/fincopilot_api/providers/quiltt.py` to `Literal["MOCK"]`. Existing scoped SandboxConnector, protected sync runtime and Quiltt readers are reusable. The generic local `ProviderRegistry` in `gateway.py` is not the whole Quiltt execution path; widening it globally is not the proposed solution. SQL helpers and lifecycle restrictions require a future targeted audit; no unsupported claim of a SQL-specific MOCK constraint is made.

Published review/synthetic runtime remains source-bound to the last recorded `8e9ca1c / p114_0022` receipt, without external provider/worker activation. This was not a live runtime verification.

## Plan and delivered scope

The [detailed plan](../QUILTT_MX_FINICITY_SANDBOX_PLAN.md) defines six work packages:

1. A: verify contracts, owned Sandbox configuration, upstream routes, rights and scoped decisions.
2. B: narrow adapter/config/inventory authorization changes; preserve Mock defaults and canonical storage.
3. C: real hosted connect, backend discovery, account selection and source lifecycle.
4. D: initial/history/incremental sync, exact financial facts and authorized local API/UI reads.
5. E: 18 evidence cases, with real MX and Finicity runs distinguished from fixtures and fallback.
6. F: per-upstream receipts, regression evidence, operational handoff and readiness criteria.

The plan coordinates with P1-20 and transfers evidence to P1-25/26. It does not wait for Phase2 dashboards or create new task IDs, hard edges or execution batches. Existing acceptance remains scoped to the verified revision; it does not imply new-upstream support.

## Modified files and documentation impact

Policy: [DOCUMENTATION_LIFECYCLE](../../DOCUMENTATION_LIFECYCLE.md). Trigger: explicit missing-plan assignment plus provider configuration/application-readiness mismatch.

| Artifact | Action / reason |
|---|---|
| [Main plan](../QUILTT_MX_FINICITY_SANDBOX_PLAN.md) | Create actionable A–F scope, 18 QMF cases, per-provider criteria, owners and handoff |
| This report | Create inspection, limitation and documentation-validation evidence |
| [ROADMAP](../../../../ROADMAP.md) | Add section 2.2 and expand existing follow-up; preserve prior Modern planning |
| [Phase1 README](../README.md) | Add bounded extension and current-state distinction |
| [P1-20](../P1-20_API_UI.md) | Coordinate existing Accounts/history/status UI |
| [P1-25](../P1-25_INTEGRATION_REVIEW.md) | Carry real per-upstream evidence requirements without inventing an unconditional phase gate |
| [Quiltt integration](../../../providers/QUILTT_INTEGRATION.md) | Mark current Mock-only app boundary and proposed extension |
| [Multi-aggregator assessment](../../../providers/QUILTT_MULTI_AGGREGATOR_ASSESSMENT.md) | Link detailed planning while preserving the historical configuration receipt |
| [Sandbox matrix](../../../providers/QUILTT_SANDBOX_MATRIX.md) | Explicit MX/Finicity configuration-versus-app-readiness rows |

Deferred until implementation: actual runtime contracts, generated API/client, source/storage schema if necessary, consent amendment if material, Connector runbook and execution receipts. Updating these now as working behavior would be misleading. Provider/domain/security and integration owners revisit them at the applicable A–F package. No mandatory documentation for this planning delivery is intentionally left missing.

## Contracts, migrations and rollback

No code, API schema, migration, secret, provider configuration or manifest mutation. Planning does not widen accepted ADR-016/018/019/020. Material changes discovered in A require a concrete scoped decision before affected implementation. Future migrations must use the current free head and preserve nonempty Mock history; no migration number reserved here.

Documentation rollback is removal/revision of this proposed addition, preserving pre-existing changes and historical evidence. No data rollback is required.

## Test evidence

Documentation checks only; application, database, broker, browser and provider Sandbox tests were **not run**. There was no bank authorization, new Profile/session, external import, webhook subscription, infrastructure change or paid experiment.

Validation commands and outcomes are recorded after the final documentation check below. The temporary checker is outside the repository; it validates UTF-8, relative Markdown paths/anchors, QMF IDs, A–F sections, unchanged manifest and absence of source changes. It is not a provider contract test.

| Check | Command | Result |
|---|---|---|
| Documentation consistency | `python "$env:TEMP\fincopilot-quiltt-docs-check.py"` | Exit 0: 9 UTF-8 documents, 136 relative links/anchors, 18 unique QMF cases, A–F stages, unchanged manifest, no apps/packages diff; no merge markers |
| Whitespace | `git diff --check -- ROADMAP.md docs/implementation/phase-01 docs/providers` | Exit 0, no findings |
| Preserved manifest | `Get-FileHash docs/implementation/phase-01/implementation.yaml -Algorithm SHA256` | SHA256 `95ac782a7d6cf7c97d9a2df4c7855615034a5f1f56b7a1b4152f18633863075c`, unchanged from baseline |

## Acceptance evidence

- Existing roadmap coverage inspected: generic follow-up present; full implementation and real E2E plan missing.
- Detailed plan and relevant roadmap/provider/UI/testing references added.
- MX and Finicity each require real hosted browser → backend → canonical PostgreSQL → API/UI evidence, plus relevant sync/lifecycle/cleanup.
- Fixtures, enabled settings and callback success cannot be counted as actual import proof. Fallback readiness is a separate result.
- No actual MX/Finicity Sandbox pass or production readiness is claimed.
- Documentation validation passed; implementation/phase acceptance remains outside this delivery.

## Architecture, security and financial review

Reuse existing Quiltt transport, scoped readers and canonical ledger. Preserve default-off allowlists, exclusive whole-Profile inventory checks, tenant/source consent, transient tokens, exact Money, provenance, stable identity, idempotence and category confirmation. Separate bank facts from enrichment. FinGoal remains existing scope; MX Enrichment stays off. Local authorized history remains readable with honest freshness during upstream failure.

Only official synthetic institutions and owned resources are proposed. Do not place credentials, private IDs or raw remote payloads in reports. Actual additional infrastructure, worker activation, exposure, paid usage, production/customer data and external AI remain outside planning authorization.

## Limitations, decisions and owners

- Provider/domain: confirm actual wire enum/metadata and deterministic route/test institution for each provider before adapter acceptance; do not guess aliases.
- Maintainer/security: resolve any concrete consent/config/ADR scope amendment before affected implementation.
- Provider/QA: distinguish real supported provider events from deterministic fixtures; unavailable actual events remain explicitly unverified.
- Operations: verify existing owned callback/worker resources; new exposure/activation needs its separately scoped operational action.
- Provider/commercial owner: verify terms and any premium-history charges before a billable experiment.
- No evidence of a technical blocker to preparing this plan. Missing future access/contracts block only the affected external work, not independent current tasks.

## Rolling-wave planning assessment

Policy: [PHASE_PLANNING_PROTOCOL](../../PHASE_PLANNING_PROTOCOL.md). Roadmap, Phase1 README/manifest/reports and relevant accepted provider/security contracts inspected at the above source baseline plus existing working-tree documentation.

Phase1 has 16 verified closed steps through P1-16; no approved mandatory denominator is asserted. This planning addition changes neither accepted count nor percentage and does not claim crossing 50%/75% thresholds. The current P1-17 continuation remains unchanged.

| Proposal | Downstream impact / action | Owner / revisit |
|---|---|---|
| FOLLOWUP-QUILTT-MULTI-01 | Phase1 extension before a new-upstream readiness claim; P1-20 UI and P1-25/26 evidence consumers | Provider/pack owner; next bounded assignment and relevant integration review |
| PLAN-UI-MODERN-001 | Shared Phase2 UI can consume canonical facts; no new UI calculation engine or waiting for all dashboards | Existing UX/domain owners; P1-20 handoff and Phase2 reconciliation |
| Existing Phase3 planning | No new expense/tax semantics from this provider extension; retain provenance and rights | Existing planning owner; Phase2/3 reconciliation |

Next-phase Phase2 and N+2 Phase3 planning references remain intact. No new phase pack or unconditional blocker is introduced. Actual implementation contracts must feed their future reconciliations; this is not next-phase authorization.

## Handoff and review outcome

Provider/pack owner should form **one bounded stage-A assignment**, pin current source/schema/configuration evidence and identify only concrete decisions. Later independent offline work follows the advisory dependency policy. The plan's A–F packages are not permission to execute an automatic batch.

Requested planning delivery is prepared for review. Future implementation baseline remains proposed; independent planning acceptance, implementation evidence, phase acceptance and deployment are not claimed by this report. Official Quiltt sources were refreshed 2026-12-08 and are linked in the main plan; they do not replace actual owned Sandbox evidence.
