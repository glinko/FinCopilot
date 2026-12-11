# PLAN-UI-MODERN-001 — MODERN delivery in Phase 02

Date: 2026-12-08. Status: reconciled planning input in the draft Phase 02 pack;
not implemented or independently accepted for execution.

The maintainer requested integration of the supplied MODERN package alongside
the CLASSIC dashboards in Phase 02. The earlier local planning baseline65af0dd
and source audit291fdfd are historical; current planning uses1120246 and accepted
ADR-014/020/021/022/023/024. Their resolved decisions are not reopened by source
questions or M0–M4 release labels.

## Inputs and current authority

- [Original English specification](reference/FinCopilot_Modern_Design_EN.md): 44
  user stories, illustrations and proposed APIs. Its embedded source/status audit
  is pinned historical evidence, not current readiness.
- [Gallery](reference/DASHBOARDS_EN.md), six original illustrations and
  [source manifest](SOURCE_MANIFEST.json): preserved files, synthetic wireframes.
- [Design system](../DESIGN_SYSTEM.md), [accepted role overviews](../mockups/README.md),
  [end-user permissions](../../product/END_USER_ACCESS.md) and
  [Phase 02 pack](../../implementation/phase-02/README.md) control implementation.

## Delivery sequence and default decision

1. Prepare shared scope/Money/view models, components and navigation contracts
   alongside CLASSIC, under P2-15/16/26. No second calculation engine or API.
2. Verify one useful CLASSIC Personal dashboard and history/review slice. Do not
   require every Classic chart before starting MODERN.
3. P2-27 delivers MODERN Present/Past, responsive navigation and a safe switch.
   P2-17–20 extend verified business/Unified/charts/review/commitments in both modes.
4. MODERN Future consumes the same Phase 02 baseline/calendar contracts when
   available. Advanced models/scenarios are Phase 04; contextual AI is Phase 05.

Maintainer decision UI-DEFAULT-2026-12-08: new users default to **MODERN** after it
is available; existing users remain **CLASSIC** unless they explicitly switch.
An explicit supported preference wins. Ordinary MODERN entry opens Present;
deep links/refresh/Back/Forward preserve permitted requested content. Unavailable
MODERN falls back to Classic. P2-26 must specify a stable existing/new cutover,
server-side principal-wide preference, revisions, failures, privacy and rollback.
No storage schema, endpoint or browser persistence is assumed from the source.

P2-26 implementation contract: [presentation-v1](../../architecture/PRESENTATION_CONTRACT.md).
The current task adds server metadata and Settings controls; MODERN availability
remains off until P2-27 verifies its actual shell. It does not complete MODERN UI.

## First useful slice

Present: authorized observed accounts, per-currency cash, separate debt/credit,
observation time and qualified coverage. No invented full net worth, projected
income in actual cash or zero substituted for missing observations.

Past: bounded server filtering/pagination and defined chronology, canonical detail,
effective category/provenance, protected category/purpose decisions and shared
allocation writer. Matching/decision/occurrence identity remain different models.
Cross-mode edits invalidate shared views and retain current revisions. Existing
P1-20 APIs may need compatible query extensions, not `/modern-api` or all-history
browser filtering. Broader rules/bulk actions need their actual server contract.

Future: shared confirmed commitments, proposed occurrences and baseline liquidity
under ADR-024. A plan is not a bank fact; settlement never creates a second expense.
Initially unavailable features stay unavailable. The initial Present/Past slice is
not the complete source M1 if any source P0 story has a documented later mapping.

## Complete source-story mapping

These are reference story IDs, not new phase/task IDs. Source M-priorities do not
override the repository's accepted phases or current permissions.

| Source stories | Phase 02 mapping / retained boundary |
|---|---|
| MOD-01, MOD-02, MOD-03, MOD-04 | P2-26/27, shared presentation, defaults, switching and invalidation |
| ACC-01, ACC-02 | Reuse current workspace/connect/lifecycle APIs; MX/Finicity extensions only through P2-28–30 |
| ACC-03, ACC-04 | Reuse P1-23 manual/CSV only after its actual accepted integration; not a hidden new Modern blocker |
| NOW-01, NOW-02, NOW-04 | P2-16/17/27 observed cash/accounts/readiness, currencies and debt separation |
| NOW-03 | Valuation/FX/net-worth contract deferred; qualify unavailable values, no new asset engine |
| PAST-01, PAST-02, PAST-03 | P2-15/19/27 plus accepted taxonomy/ADR-020 protection; source D3 is resolved |
| PAST-04 | Shared rules/bulk only under reviewed server preview/revision/undo scope |
| PAST-05 | P2-04/05/06 economic review; no heuristic deletion/merge of canonical facts |
| PAST-06 | P2-07/08/09/18 comparable historical analytics, shared evidence |
| PAST-07 | Current source/target allocation authority, P2-19/27 shared forms; exact conservation |
| PAST-08 | Phase 03 secure evidence later; OCR separate, not initial Modern |
| FUT-01, FUT-03, FUT-07 | P2-11/19/20 confirmed inputs/occurrences, reviewed plan-to-actual links |
| FUT-02 | P2-10 observed recurring evidence; advanced predictive models Phase 04 |
| FUT-04, FUT-05 | P2-12/20 baseline conservative estimate; advanced horizons/risk Phase 04 |
| FUT-06 | Phase 04 scenarios; no mutation of the actual ledger |
| FUT-08 | Reserves in approved baseline; broader budgets/goals require their own model |
| AI-01, AI-02, AI-03, AI-04, AI-05 | Phase 05 scoped tools; no LLM dependency for Phase 02 |
| MOB-01 | P2-26/27 and every UI slice: responsive, safe areas, keyboard/focus |
| MOB-02 | Contextual Copilot UI in Phase 05 |
| INP-01 | Explicit draft/confirmation; voice processing requires separate rights/service approval |
| BIZ-01, BIZ-02 | P2-17 source/purpose cash/spending; richer expense evidence Phase 03, no unsupported profit |
| BIZ-03 | Receivables/partial-settlement contract deferred, not a redesign prerequisite |
| BIZ-04 | Separate explicit disclosure; ADR-021/022/023 remain exact and do not imply role enrollment |
| BIZ-05 | Phase 04 runway/forecast quality; unknown burn is not reliable runway |
| GOV-01 | Existing consent/privacy/restore plus P2-22 for new preferences/derived records |
| OPS-01, OPS-02 | Classic fallback, qualified local reads during provider outage and versioned rollout/recovery |

## Verification and unresolved technical details

Each affected task verifies exact scope/currency/basis/Money/revision parity,
category/purpose separation, allocation conservation, permitted evidence and
revocation/late-response behavior. Verify new/existing/explicit defaults,
save/discard/cancel, failed preference save and disabled-mode fallback. Check
320/390/768px and desktop, 200% zoom, keyboard/screen reader/focus and non-color
status. Real PostgreSQL and supported migration/recovery are required when adding
state; frontend mocks cannot validate financial RLS or persistence races.

Settle exact routes, preference/cutover/privacy contract, shared occurrence model,
freshness/reserve/horizon policies and measured performance baselines before their
affected code. The source suggests list p95<=800ms, Present<=2.5s and warm switching
<=300ms on100k rows; these remain unmeasured proposals, not adopted SLOs.
New source grants, invoices/receivables, FX, external voice/OCR and AI require their
own decisions. Further Phase 03 documentation is deferred to Phase 02 development.

No provider, worker, paid service or deployment is activated by this plan. One
authorized task per run; advisory dependencies do not waive real financial/access
or phase gates. [Integration report](INTEGRATION_REPORT.md) records current evidence.

## Accepted preference scope

ADR-025 selects one server-persisted preference per authenticated principal across
that user's tenant contexts/devices. New users default MODERN after availability;
existing users retain CLASSIC until explicit choice. Joining another tenant does
not reset the choice. No organization override in Phase02; Phase08 PREF-ORG-01
owns the optional advanced-user override. Preserve global fallback and privacy.

## Phase02 registration/management planning amendment

P2-50 consumes shared CLASSIC/MODERN APIs/components for tenant layout presets under ADR-026. Publication never resets the global principal mode choice or changes money/permissions; actual provider/feature readiness is enforced by server consumers.

See [ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md). Implementation and release gates remain separate.


## Current consumer handoff

P2-27 now has a first shared Present/Past consumer alongside P2-17 Business/Unified.
See the [delivery handoff](../DESIGN_SYSTEM.md#p2-17--p2-27-implementation-handoff)
and [P2-27 report](../../implementation/phase-02/reports/P2-27_REPORT.md).
Historical planning-only status above does not replace current task evidence.
Hosted activation, full integrated capability parity and phase closure stay separate.
