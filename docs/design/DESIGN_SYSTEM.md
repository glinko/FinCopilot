# Financial Copilot design system and presentation catalogue

Date: 2026-12-08. Status: Phase 02 planning reference; implementation availability
is source-bound. [Accepted role overviews](mockups/README.md) remain the common
permission/overview reference. [UI foundation](UI_FOUNDATION.md) describes the
existing shell. The [MODERN plan](modern/IMPLEMENTATION_PLAN.md) reconciles the
supplied English specification with current contracts and Phase 02 tasks.

Current product traceability (2026-12-09): [USR-01–20](END_USER_USER_STORIES.md),
[OPD-17–25](OPERATOR_STORIES_17_25_ACCEPTANCE.md), [tenant/specialist direction](TENANT_ADMIN_USER_STORIES.md)
and [role sidebar](ROLE_BASED_SIDEBAR.md) are mapped into the
[current Phase2 pack](../implementation/phase-02/USER_STORY_TASK_MAP.md).
The original metadata-only tenant-admin overview is extended by the approved
[staff analysis model](../decisions/ADR-027-tenant-staff-analysis-access.md):
administrator role sees all eligible own-tenant customer accounts/transactions;
specialists have narrower profiles and their own destinations. Separate effective
agreement/source/role checks remain mandatory. Principal-wide presentation
preference under ADR-025 and the existing CLASSIC/MODERN design remain unchanged.

## Independent concepts

| Concept | Meaning |
|---|---|
| CLASSIC / MODERN | Presentation of the same authorized facts and shared financial results |
| Personal / Household / selected Business / Unified | Financial context and reporting scope, not a permission grant |
| Organization / tenant | Server-enforced isolation boundary |
| Tenant branding | Existing validated display/token allowlist, not executable customization |
| Roles, source grants, consent and provider rights | Independent authorization requirements; a presentation never creates them |
| PROFESSIONAL | Possible future presentation, not a role or committed Phase 02 deliverable |

All presentations use the canonical domain, generated APIs, exact Money,
classification/allocation revisions, authorized evidence and the same calculation
definitions. Identical scope/period/currency/basis/revision gives identical results.
No separate ledger, `/modern-api`, provider integration or browser financial store.

## Current versus planned

At baseline1120246, the existing CLASSIC shell, verified tenant/Owner context,
financial history/review/quality and narrow business recipient surface are source
capabilities. P1-21 privacy and P1-22/24 operations/Mock are source-completed; the
review publication uses4895818/schema0031, with privacy action activation still
unavailable under its receipt. Full analytics dashboards and MODERN are not
implemented. The accepted standalone mockups remain design previews.

## CLASSIC

Retain existing routes and app-wide navigation: Today, Understand, Future, Review,
Journey, Ask AI, Accounts and Settings. Actual financial history/account/connection
routes and privacy controls follow the current API/runtime contracts, not older
foundation placeholder tables. Do not show an active future feature from a label.

The source theme uses ink `#16283f`, muted `#526378`, canvas `#f6f8fb`, line
`#e1e7ef`, blue `#245cbd` and dark navigation. Reuse actual shared component and
tenant token validation; these values describe the existing visual foundation,
not a new independent brand approval. Preserve readable system typography,
tabular monetary values, native controls and visible focus.

## MODERN

Desktop organizes permitted work as Past / Present / Future; ordinary MODERN entry
opens Present, while valid deep links keep the requested permitted screen. Mobile
uses responsive cards and safe-area-aware navigation; swipe is optional. Context,
currency, freshness and limitations stay visible. Shared forms expose immutable
facts, suggestions, confirmation provenance and current save/cancel/conflict state.

Present initially shows supported observed balances and quality; cash, debt,
credit and unavailable valuation are separate. Past uses server history/filtering,
protected classification and allocations, not client-side sorting of one page as
a complete history. Future consumes the shared Phase 02 commitments/baseline
planning APIs only when verified. Predictive scenarios remain Phase 04 and Copilot
remains Phase 05. OCR/voice/receivables/extra sharing are not implied by the design.

The [source gallery](modern/reference/DASHBOARDS_EN.md) is illustrative: teal,
Copilot and advanced Future elements do not replace the current token/capability
contracts. Dark appearance requires its own verified design; it is not a gate for
the first useful Present/Past slice.

## Defaults and safe switching

Maintainer decision UI-DEFAULT-2026-12-08: **new users default to MODERN once it is
implemented and available; existing users retain CLASSIC unless they explicitly
switch.** An explicit supported preference takes precedence. MODERN is not exposed
as an active choice before readiness; disabled/unavailable MODERN falls back safely
to CLASSIC. P2-26 defines the exact existing/new cutover and preference lifecycle.

The proposed preference is server-side, user + tenant and versioned. Storage,
OpenAPI, revision/conflict, deletion/export and fallback contracts must be settled
before coding; no implicit localStorage or new settings endpoint is adopted here.
Switching preserves authorized context, period/filters and equivalent selection.
Unsaved work uses save/discard/cancel. It never reconnects a bank, imports the whole
history, grants consent or bypasses principal/tenant/session invalidation.

## Common component and state requirements

Use shared Money, balance/account summary, category/purpose/allocation forms,
freshness/coverage, evidence links and capability/state components. Distinguish
loading, empty, partial, unknown/stale, denied, repair, conflict and uncertain
mutation outcome. A failed request is not zero; a forecast is not an observed
balance. Explain calculations with permitted records only, without hidden counts.

Support keyboard, screen readers, focus return, 200% zoom, non-color status cues,
320/390/768px and desktop. Charts need labeled units, accessible alternatives and
authorized drill-down. Reuse the same deterministic server result in both modes.
The package's latency/volume figures are proposed measurement targets, not
measured performance or accepted SLOs.

## Delivery and authority

[Phase 02 pack](../implementation/phase-02/README.md): P2-26 establishes presentation
contracts; P2-27 adds MODERN Present/Past after the first verified Classic slice.
P2-16–20 extend shared capabilities to both presentations, including baseline
Future under ADR-024. Tenant/system administrative views retain their separate
TADM/SADM permission contracts. No mode switch grants administrative authority.

Further Phase 03 documentation work is deferred until Phase 02 development on the
maintainer's request; preserve its existing provisional document. This catalogue
does not authorize a phase transition, implementation batch or deployment.

## Accepted preference scope

ADR-025 selects one server-persisted preference per authenticated principal across
that user's tenant contexts/devices. New users default MODERN after availability;
existing users retain CLASSIC until explicit choice. Joining another tenant does
not reset the choice. No organization override in Phase02; Phase08 PREF-ORG-01
owns the optional advanced-user override. Preserve global fallback and privacy.

## Phase02 registration/management planning amendment

Tenant presets in P2-50 select approved templates/widgets/layout only. They cannot override ADR-025 global principal CLASSIC/MODERN choice or new/existing defaults; no per-tenant preference storage before PREF-ORG-01. Unknown/unavailable widgets remain qualified; no alternative financial engine.

See [ADR-026](../decisions/ADR-026-phase-02-registration-and-tenant-management.md). Implementation and release gates remain separate.


## P2-17 / P2-27 implementation handoff

Current source adds Owner Business/Unified dashboards and the first shared Modern
Present/Past consumer. A presentation change keeps canonical routes, the same
financial components, exact server results and explicit draft decisions. The
principal preference remains global; Modern availability is still off on the
hosted review environment. Future/PROFESSIONAL and later Phase2 capabilities are
not claimed delivered by this first slice. Actual status, source-bound tests and
limits are recorded in the P2-17 and P2-27 reports; this catalogue is not acceptance
or deployment evidence.

Business source reports do not automatically expand to personal-source allocations.
Unified keeps source ownership and currencies separate. Recipient summaries stay
selected-grants-only, with unknown/withheld states and no Owner/source expansion.
Current reports retain the unmeasured/deferred load testing and later integrated
presentation parity requirements.

[Business/Unified report](../implementation/phase-02/reports/P2-17_REPORT.md) /
[Modern report](../implementation/phase-02/reports/P2-27_REPORT.md).
