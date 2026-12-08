# Phase 2–3 documentation audit and planning-boundary decision

Date: 2026-12-08 (America/New_York).
Status: documentation audit with explicit findings; one maintainer scope decision
recorded, no implementation or independent phase acceptance.

## Authority, source and method

The maintainer requested a plain-language account of implemented work and Phase
2/3 plans, including discrepancies/questions. During the audit the maintainer
explicitly selected baseline available-spending calculation in Phase 2 and
forecasts/scenarios in Phase 4. Record only that scope resolution in the vision,
Phase 2 and roadmap; retain other findings for their owners.

Initial inspected main/origin main: `07db87630be2d47eb0d2116a649b949fd7582f2e`.
During the audit, another authorized integration advanced main to
`489581825abafd9b7d3afb908ab2a16543941aed`. Refreshed the status/receipt findings
against that source and rebased this documentation-only change onto it; do not use
the initial 20-step snapshot as the final current state.
Branch: `codex/phase23-doc-audit`, reused clean worktree
`C:/Users/admin/.codex/worktrees/tenant-admin-planning/FinCopilot`.
The original checkout remains on an older branch with unrelated uncommitted
design/provider plans. Neither those files nor other agents' live worktrees are
edited or merged by this run. The refreshed main includes the accepted P1-21/22/24
batch; unmerged drafts remain outside the accepted-main evidence.

Read current instructions/policies and CR-0001 closure, vision/roadmap, Phase 1
manifest/README/source-bound reports, Phase 2/3 specifications, role contracts,
plans and accepted overview package. Also inspected separate committed P1-21/22/24
branch reports and local MODERN/provider planning headers to identify integration
gaps. No financial records, credentials or private provider data were accessed.

## Implemented and published evidence

| Surface | Verified documentary state at inspected main |
|---|---|
| Phase 0 | 16 scoped task acceptances; historical CI/DoD/security follow-ups remain visible, not production readiness |
| Phase 1 | Refreshed main has P1-01 through P1-22 and P1-24 completed: 23 closed / 26 visible; P1-25 ready, optional/unselected P1-23 pending, P1-26 independent acceptance pending; denominator/percentage unresolved |
| Financial substrate | Identity/tenant/Owner, provider/synthetic substrate, ingestion/sync/reconciliation, balances, enrichment, taxonomy/purpose/allocations, events, quality and local browser/recipient work; bounded ADR-023 privacy lifecycle, usage/budgets/observability and deterministic Mock scenarios added by the accepted batch |
| Application publication | Last confirmed application receipt is P1-19 at 91255b1/schema0028. New P1-21/22/24 publication record says authorized/preparation in progress, not successful deployment. Source completion and published runtime remain distinct |
| Accepted design | Three audience scopes, four user contexts and the accepted English mockup package are in main; full analytics/admin applications are not established by design acceptance |
| Batch integration | Initially P1-21 completion and P1-22/24 work were separate; at refreshed4895818 all three are completed/accepted in main with source-bound combined verification at4ee0c06 |

Sources: [current roadmap](../../../ROADMAP.md), [Phase 1 pack](../phase-01/README.md),
[P1-20 report](../phase-01/reports/P1-20_REPORT.md),
[publication receipt](../review-environment/P1-19_PUBLICATION.md),
[accepted batch](../phase-01/reports/P1-21_22_24_BATCH.md),
[new rollout preparation](../review-environment/P1-21-24_PUBLICATION.md),
[accepted mockups](../../design/mockups/README.md).
Publication is described from receipts, not a fresh live-host probe. Previously
recorded test suites are evidence from their runs, not tests rerun for this audit.

## Findings and owners

| Finding | Disposition / next action |
|---|---|
| Safe to Spend placement differs between vision and Phase 2 | **Resolved by maintainer**: [ADR-024](../../decisions/ADR-024-phase-02-04-planning-boundary.md); align phase inventory and P2-12 placement, preserving detailed reconciliation |
| Some foundation API/security prose still calls the original07/shared source or review status current | Documentation drift, not evidence of a rollback; tenant/workspace API/security owners should qualify historical paragraphs against accepted reports/receipts without erasing history |
| Roadmap's current phase inventory still listed only P1-01–20 after its new lead summary had23 completions | Align the current Phase 1 inventory row with refreshed manifest/README; preserve older explicitly historical checkpoints |
| Pre-privacy role/overview descriptions can read as a blanket prohibition on recipient export | Reconcile wording/UX with accepted ADR-023's separate, bounded eight-field recipient privacy export. Read-only financial share/source restrictions remain; no new source access or wider export is inferred. Lifecycle activation is still unavailable on the review publication preparation record |
| MODERN/design-system and MX/Finicity planning exist only as local drafts in the original older checkout | Not available from main; their owners must isolate/reconcile intended changes with current accepted scopes before integrating them. Do not silently import the stale checkout or claim MODERN/provider capabilities implemented |
| Tenant/system admin plans are linked but not mapped into an approved Phase 2 implementation pack | Phase 2 planning owner must produce/review the bounded task mapping; existing EUSR references map proposed financial tasks, SADM/TADM remain planning slices |
| P1-23 pending versus CSV described as optional | Refreshed main README explicitly says optional/unselected under the original phase scope; pending does not mean a selected mandatory gap. Confirm the final pack denominator at closure rather than treating CSV as automatically required or completed |
| Phase 3 says engineering completion permits Phase 4 to proceed | Overbroad compared with AGENTS and phase-transition policy: accepted closure/reconciliation and explicit next-phase execution authorization still apply. Phase 3 planning owner should correct this wording; it grants no automatic dispatch |
| Phase 2 ADR-numbering assumption preceded actual ADR inventory | Current boundary uses real ADR-024; other proposed ADR numbers remain placeholders, not reserved IDs or acceptance evidence. Preserve ADR-023's existing branch usage |

## Phase 2 and Phase 3 handoff

Phase 2 turns authorized source facts into exact, explainable financial metrics
and useful dashboards: spending/income/cash/debt, transfers/refunds/settlement,
comparisons, observed recurrence, commitments/calendar, baseline planning and
rule-based insights. It must reconcile current Owner/recipient/consent/coverage
contracts and incorporate the accepted views and separately scoped admin plans.
Start from the specification's small Personal vertical slice, then extend verified
scope/semantics; no date estimate or multi-task execution is authorized here.

Phase 3 builds business-purpose discovery/review, mixed-use attribution, owner
transfer/reimbursement review, structured evidence, scoped vendor rules,
qualified tax-readiness and accountant-ready export on that foundation. Receipt
uploads/OCR and in-app specialist review remain conditional/optional. A business
purpose is not a deduction or accounting-profit conclusion; broader disclosure
than ADR-021/022 requires a separate contract. External tax/legal references in
the draft were not revalidated by this internal planning audit.

Both phase specifications remain provisional; neither has an approved execution
pack in the inspected repository. Phase 1 privacy/operations/Mock are now source-
completed; P1-25 integrated security checks and P1-26 independent closure still
must be reconciled with current source before transition. New publication is
authorized/preparing; no successful rollout or activated privacy worker is claimed.

## Documentation impact and verification

Create this report and accepted ADR-024; update PROJECT_VISION, Phase 2 boundary/
planning table and roadmap. No application, schema, financial semantics/formula,
API, deployment, automation, task state or progress payload is changed.
Other findings are visible owner follow-ups, not hidden corrections or accepted
exceptions. Rollback is a documentation revert/superseding decision.

| Check | Command / scope | Result |
|---|---|---|
| Whitespace | `git diff --cached --check` | Exit 0; passed |
| Initial repository hygiene | `python scripts/check_repository.py` before the concurrent main refresh | Exit 0; passed; 711 text files, no errors; historical initial-tree check, not refreshed-source validation |
| Refreshed repository hygiene | `python scripts/check_repository.py` after rebase and status refresh | Exit 0; passed; 756 text files, no errors |
| English additions and local links / scope consistency | `python ../check-phase23-audit.py`, task-local read-only checker outside repository | Exit 0 on initial and refreshed source; 5 English Markdown files, 82 local link targets; phase placement agrees and separate pack/execution gates remain |
| Runtime, database, browser, provider and live-host checks | Not run | Documentation audit/decision only |

Record the actual integration revision in external handoff metadata, not a
self-referential hash in this same report. Current draft phase task counts are
not an approved denominator; no acceptance percentage or phase closure is added.
