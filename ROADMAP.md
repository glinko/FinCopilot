# Financial Copilot — Development Roadmap

Version 0.1 | Rolling-wave planning baseline | 2026-12-01

This document tracks phase intent, documentation readiness and implementation evidence. Read it with [PROJECT_VISION.md](PROJECT_VISION.md), [AGENTS.md](AGENTS.md) and the [Phase Planning Protocol](docs/implementation/PHASE_PLANNING_PROTOCOL.md). It is a living coordination record, not a substitute for accepted phase requirements, ADRs, task manifests or review evidence. The initial inventory describes the prepared documentation package, not an audited GitHub checkout. Reconcile it against the actual repository at the first authorized development run. No implementation progress or phase acceptance is asserted below.

## 1. Baseline inventory

| Phase | Intended outcome | Prerequisite phases | Documentation readiness (initial inventory) | Implementation pack | Implementation evidence / authorization |
|---|---|---|---|---|---|
| 0 | Product & Technical Foundation | None | `task_pack_ready` (prepared; verify completeness) | `docs/implementation/phase-00/implementation.yaml` (16 tasks) | Not verified; use existing Phase 0 authorization rules |
| 1 | Financial Data Foundation | 0 | `specified` (proposed detailed baseline; not reconciled) | Not prepared in supplied package | Not verified; future execution not authorized by this file |
| 2 | Core Dashboard & Financial Analytics | 1 | `draft` (substantial provisional specification; reconciliation and detail review needed) | Not prepared | Not verified; not authorized by this file |
| 3 | Business Expense Intelligence & Tax Readiness | 2 | `draft` (substantial provisional specification; reconciliation and detail review needed) | Not prepared | Not verified; not authorized by this file |
| 4 | Predictive Intelligence & Financial Digital Twin | 2; 3 for business scenarios | `concept` | Not prepared | Not verified; not authorized by this file |
| 5 | AI Financial Copilot | 2–4 | `concept` | Not prepared | Not verified; not authorized by this file |
| 6 | Gamification, Engagement & Monetization | 4–5 | `concept` | Not prepared | Not verified; not authorized by this file |
| 7 | Production Readiness & Controlled Beta | All relevant preceding gates | `concept` | Not prepared | Not verified; not authorized by this file |
| 8 | Platform Expansion | Beta evidence | `concept` | Not prepared | Not verified; not authorized by this file |

Existing phase documents:

- [Phase 0](docs/phases/PHASE_00_FOUNDATION.md)
- [Phase 1](docs/phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md)
- [Phase 2](docs/phases/PHASE_02_FINANCIAL_ANALYTICS.md)
- [Phase 3](docs/phases/PHASE_03_BUSINESS_EXPENSE_INTELLIGENCE.md)

Future specification filenames are to be resolved when created. Do not create empty placeholders. Phase order is the default delivery sequence; prerequisite relationships alone do not authorize overlapping phases. The roadmap can be amended only through the review process for material product or scope decisions.

## 2. Initial planning horizon

| During implementation of | Prepare or reconcile next phase (N+1) | Review or draft following phase (N+2) |
|---|---|---|
| 0 | Phase 1: validate detailed baseline and prepare pack | Phase 2: assess analytics contracts and provisional scope |
| 1 | Phase 2: reconcile and prepare pack | Phase 3: review classification, allocation and evidence requirements |
| 2 | Phase 3: reconcile and prepare pack | Phase 4: propose first specification for forecasting and digital twin |
| 3 | Phase 4: reconcile and prepare pack | Phase 5: propose first AI Copilot specification |
| 4 | Phase 5: reconcile and prepare pack | Phase 6: propose first engagement/monetization specification |
| 5 | Phase 6: reconcile and prepare pack | Phase 7: propose controlled beta readiness specification |
| 6 | Phase 7: reconcile and prepare pack | Phase 8: propose expansion specification and decision gates |
| 7 | Phase 8: reconcile and prepare pack based on available beta evidence; retain open hypotheses | None defined |
| 8 | Closure and proposed future roadmap, if justified | None defined |

Do not wait for these milestones if a decision or contract change affects a later phase now. Keep Phase 2 deterministic baseline liquidity and recurring-pattern functionality distinct from Phase 4 predictive modeling, as provisionally described in the Phase 2 specification; reconcile the boundary explicitly. Production financial data, external AI processing and provider entitlements remain governed by their own gates. No date, vendor capability, budget or release commitment is implied by this sequence.

## 3. Active state and evidence record

Update the following fields after repository discovery and when relevant evidence changes. Use actual paths, accepted revisions and maintainer decisions; unknown remains unknown. The roadmap is a projection of the accepted manifest/report state, not a second task scheduler or source of truth for task acceptance.

- Last assessed repository revision: not yet verified.
- Active authorized phase: not yet verified in checkout (Phase 0 is the prepared initial pack).
- Accepted mandatory tasks / total: unknown until manifest and acceptance evidence are checked.
- Current phase progress: unknown.
- Phase closure and next-phase authorization: not yet verified.
- Last planning milestone assessment: not yet performed against repository evidence.
- Outstanding cross-phase dependencies or approvals: verify during discovery.

## 4. Planning action register

Use stable proposal IDs (not task IDs); link existing reports rather than duplicate them. These are initial planning candidates, not approved implementation tasks. Update in place when accepted, rejected, superseded or deferred; preserve history and revisit conditions.

| Proposal | Target | Action / reason | Status | Owner / revisit condition |
|---|---|---|---|---|
| PLAN-01-001 | Phase 1 | Assess existing specification against Phase 0 implementation; prepare traceable pack | Proposed | Maintainer / planning agent; review at 50%, pack proposal by 75% of Phase 0 accepted mandatory tasks |
| PLAN-02-001 | Phase 2 | Review provisional scope and Phase 1 canonical data/event contracts; later reconcile and prepare pack | Proposed | Planning agent; Phase 0 lookahead, Phase 1 milestones |
| PLAN-03-001 | Phase 3 | Review provisional expense intelligence specification; later reconcile against Phase 1–2 and prepare pack | Proposed | Planning agent; Phase 1 lookahead, Phase 2 milestones |
| PLAN-04-001 | Phase 4 | Create first predictive intelligence specification; resolve Phase 2/4 boundary | Proposed | Planning agent; Phase 2 lookahead, or earlier material dependency change |
| PLAN-05-001 | Phase 5 | Create first AI Copilot specification with tool boundaries and evaluation gates | Proposed | Planning agent; Phase 3 lookahead |
| PLAN-06-001 | Phase 6 | Create first engagement/monetization specification with user protection and commercial assumptions | Proposed | Planning agent; Phase 4 lookahead |
| PLAN-07-001 | Phase 7 | Create first controlled beta readiness specification with security, provider, legal and operational gates | Proposed | Planning agent; Phase 5 lookahead; security work already begins in Phase 0 |
| PLAN-08-001 | Phase 8 | Create first expansion specification, conditional on beta evidence and product priorities | Proposed | Planning agent; Phase 6 lookahead; revisit after beta |

## 5. Maintenance and approval

Follow the Phase Planning Protocol for readiness definitions, thresholds, proposal handling, reconciliation and independent approval. Preserve phase task IDs and accepted evidence. A planning draft is not authorization to change code, provision infrastructure, access financial data or begin the next phase. Read-only status requests may identify stale roadmap fields but must not silently edit them. Where planning and code work conflict, keep the affected dependency blocked and request a decision. Do not block an unrelated current task merely because an optional later-phase proposal is pending.
