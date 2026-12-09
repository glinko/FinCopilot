# PLAN-UI-MODERN-001 — planning integration report

## Status and review

**Date:** 2026-12-07. **Planning status:** ready_for_review; requested documentation integration delivered. This is a planning report, not a new manifest task, completed application feature or independent planning/phase acceptance.

**Authority:** direct maintainer request to analyze `FinCopilot_Modern_Design_EN_bundle.zip` and integrate its design into future development, approximately after or together with Classic dashboards. The prior request authorized the CLASSIC/MODERN design catalogue. No implementation, deployment, paid service or multi-task execution was requested.

**Acceptance boundary:** the sequencing direction is recorded from the request; the detailed future implementation baseline is proposed. Independent planning review applies under [PHASE_PLANNING_PROTOCOL §5](../../implementation/PHASE_PLANNING_PROTOCOL.md#5-planning-only-invocation). Reviewer/approval reference: pending. No approval question is required to deliver this reviewable planning change set.

## Git and environment

- Inspected source baseline: `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`.
- Branch / checkout: `codex/p1-16-financial-taxonomy`, `C:\Users\admin\FinCopilot`.
- Runtime: Windows / PowerShell; Python standard library for ZIP inspection, hashes and document validation. No application runtime was started or changed.
- Existing untracked CLASSIC catalogue/UI_FOUNDATION edit from the preceding request were retained and updated. Unrelated history plan, source-checksum file and transfer note remain outside this change.
- Original archive: maintainer-supplied local file in `Documents\Codex\2026-12-07\referenced-chatgpt-conversation-this-is-an\outputs`.
- Archive SHA-256: `9e11224c75761d80d032a67b320f716acbce9d4d8451a10fe4b403c1b23b3c37`.
- The archive's separate audit baseline is `291fdfdef6643f6ba5b854ea160721ce204d3207`; it is historical input, not the current checkout or a fresh runtime check.

## Pre-implementation audit and reuse

This was a documentation-only planning invocation. Read the original specification, its 44 stories and gallery; visually inspected all six PNGs. Original bytes were copied to `reference/` only after rejecting absolute/traversal paths and verifying resolved extraction targets remained within that directory. Per-file hashes are in [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json).

Read the existing design catalogue, UI foundation/source, current roadmap, relevant Phase1 UI/manual-import plans, Phase2 analytics/commitments/dashboard requirements, Phase3 scope, financial API, taxonomy, accepted ADR-020 and workspace privacy boundaries. Existing execution/documentation/planning policies were consulted. No manifest state was used as sole evidence of a functional UI.

| Area | Finding | Disposition |
|---|---|---|
| Shared financial infrastructure | BFF, exact Money, canonical accounts/transactions, classifications/allocations and cash summary exist | Reuse; no parallel ledger, financial engine, provider SDK or `/modern-api` |
| Taxonomy | P1-16 is completed in current manifest; report records implementer_verified closure and contract describes internal services only | Update the imported pending assumption; UI/API exposure remains future work |
| Confirmation precedence | Accepted ADR-020 protects confirmations; Owner resolves conflicts | Supersedes the package's open D3/accountant-first possibility; no new role/grant |
| History API | Existing endpoint has bounded pagination; full search/filter/chronological requirements need shared adaptation | Schedule via P1-20 handoff / Phase2 API; do not sort one client page as complete history |
| Planning entities | Phase2 already specifies recurring occurrences, commitments and settlement links | Reconcile Financial Event with those contracts before choosing storage |
| Future product scope | Source M2–M4 mix capabilities belonging to several repository phases | Rephase explicitly; no bulk acceptance of source endpoints or schema |

## Implementation plan and scope

The detailed result is [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md), proposal ID PLAN-UI-MODERN-001:

1. Shared contracts/components are designed alongside CLASSIC.
2. First Classic Today/history vertical slice establishes a tested API/UI baseline.
3. Modern Present/Past, mobile shell and safe mode switching follow immediately in the same Phase2 wave, without waiting for every Classic dashboard.
4. Basic Future follows common commitments/calendar and the agreed short-horizon planning boundary.
5. Phase3 provides business evidence/receipts, Phase4 advanced forecasts/scenarios/runway, Phase5 contextual Copilot; optional roles/receivables/FX/voice/OCR retain separate decisions.

The source marks allocation PAST-07 as M1/P0. The integrated plan permits a smaller Present/Past vertical slice while the shared allocation writer is unfinished, but explicitly reserves full source-M1 completion until PAST-07 is verified. This is a proposed scope split, not a silently waived requirement.

## Documents delivered and modified

| Path | Action |
|---|---|
| `docs/design/DESIGN_SYSTEM.md` | Version 0.2; MODERN concept, screen mapping, supplied visuals, navigation/switch contracts and sequence; CLASSIC preserved |
| `docs/design/modern/IMPLEMENTATION_PLAN.md` | Integrated sequence, source-gap analysis, all 44 story mappings, decisions and future checks |
| `docs/design/modern/INTEGRATION_REPORT.md` | This report and planning handoff |
| `docs/design/modern/SOURCE_MANIFEST.json` | Archive/per-file SHA-256 and preservation metadata |
| `docs/design/modern/reference/` | Two original Markdown files and six PNGs, byte-identical to the archive |
| `docs/design/UI_FOUNDATION.md` | Updated catalogue link to the received design and integration plan |
| `ROADMAP.md` | Section 2.1 sequence; PLAN-UI-MODERN-001 action; factual update to P0DOC-003 document availability |
| `docs/phases/PHASE_02_FINANCIAL_ANALYTICS.md` | Draft §2.15.6 cross-reference and integration scope; provisional phase status preserved |

## Contracts, migrations and rollback / forward-fix

Application source, lockfiles, schema, API generation and manifests are unchanged. Preference endpoints/storage, Financial Event schema and forecast/AI routes from the bundle remain proposals. Current user/tenant/source/consent invariants are unchanged. Removing the planning additions does not require a migration or runtime rollback; retained original reference files provide provenance.

## Verification evidence

The following documentation checks were executed on 2026-12-07. Application suites, database migrations, browser acceptance, performance targets and forecast accuracy are not run or claimed by this planning change.

| Check | Command / artifact | Exit | Result |
|---|---|---|---|
| Source preservation | Python `zipfile` / `hashlib`, archive vs eight extracted files vs SOURCE_MANIFEST | 0 | PASS: archive hash and all 8 byte-identical files verified |
| Stories / documentation | Inline Python: local links, Markdown anchors/images, reference definitions, 44 IDs, CSS tokens/routes, UTF-8/whitespace | 0 | PASS: 8 Markdown documents, 164 local links/images, 46 anchor targets, 44/44 stories, 6 CSS tokens, 8 Classic routes; original source formatting preserved |
| Visual inspection | `view_image` on all six supplied PNGs | — | All six rendered and inspected; no app behavior inferred from wireframes |
| Diff hygiene | `git diff --check -- ROADMAP.md docs/design docs/phases/PHASE_02_FINANCIAL_ANALYTICS.md` | 0 | PASS; new untracked authored documents additionally included in Python whitespace validation |
| Runtime / browser / DB | Not applicable to documentation-only change; future slice checks are specified in the plan | — | Not run |

## Acceptance evidence

| Requested outcome | Result / evidence |
|---|---|
| Analyze the provided bundle | Complete original specification and six visuals inspected; current-source corrections recorded in plan §3 |
| Integrate MODERN into planning | Design System, roadmap proposal/sequence and Phase2 draft cross-reference updated |
| Schedule near Classic dashboards | Shared components together; Present/Past directly after first verified Classic slice in the same Phase2 wave |
| Preserve the complete concept | 44-story traceability, source files and checksum manifest; later capabilities retain owners/timing |
| Preserve implementation truth | Proposed route/schema/SLO/AI items remain explicitly proposed; no source/runtime/acceptance claim |

## Architecture decisions and deviations

No accepted ADR is superseded. Source D3 is resolved by ADR-020 rather than reopened. Proposed preference user+tenant scope is retained as a recommendation pending its bounded API/privacy decision. No new task pack, phase authorization, required dependency edges, provider, AI integration or pricing tier is created.

## Security, privacy and financial integrity review

Reference assets are visibly synthetic. Mode selection does not confer source access or consent. Present cash remains distinct from debt/credit/net worth and future plans. No real records/secrets were requested. Matching cannot duplicate bank facts; source corrections/revocation require review. New persistent preferences/derived data must enter existing export/delete/restore policy before implementation. Authorized retained history is read locally; no new browser financial offline store is proposed.

## Known limitations and open decisions

| Item | Impact | Owner / next action |
|---|---|---|
| Preference persistence, routes, new-user default and fallback | Needed before the switch slice | Maintainer + UI/backend owner; use proposed user+tenant server preference as starting point |
| Financial Event versus commitment/occurrence | Needed before new planning schema | Domain owner; reuse/gap matrix and approved contract |
| Optional/manual/import/valuation/role capabilities | Some wireframe controls remain unavailable initially | Owning task/phase; do not block unrelated initial Present/Past |
| Final visual tokens/dark theme | Wireframes are not a final brand system | UX owner; design and test separately |
| Performance targets and effort dates | Source numbers are not measured SLOs or calendar commitments | Baseline measurements and estimation before dispatch |
| Independent planning acceptance | Detailed baseline remains proposed | Independent reviewer / maintainer at Phase2 pack reconciliation; no self-approval |

## Documentation impact assessment

Policy: [DOCUMENTATION_LIFECYCLE.md](../../implementation/DOCUMENTATION_LIFECYCLE.md).

| Trigger | Documents | Action / status | Revisit |
|---|---|---|---|
| Supplied Modern UX and sequencing request | DESIGN_SYSTEM, implementation plan, source/gallery/manifest | Delivered; implementation baseline proposed | Before second UI scope is selected |
| Downstream planning impact | ROADMAP and Phase2 draft | Delivered; phase status unchanged | Phase2 reconciliation/pack review |
| Taxonomy/precedence drift | Plan/report references to FINANCIAL_TAXONOMY and ADR-020 | Corrected in integration layer; original source immutable | At API/category form implementation |
| New schema/processing proposals | Preference/events/AI/storage policy documents | No new contract enacted; decisions listed | Before affected implementation, not first unrelated UI work |
| Phase3/N+2 effects | Existing Phase3 specification inspected | Existing business/evidence scope reused; no new Phase3 pack | Phase3 reconciliation; Modern should consume shared evidence components |

Required document checks: passed for this planning change; future independent planning acceptance remains pending. No unrelated phase specification, accepted ADR or current task report was rewritten to match the new concept.

## Rolling-wave planning assessment

- Active phase remains Phase1. Manifest/report evidence records sixteen closed steps at the inspected source, without an approved mandatory denominator or a new percentage claim.
- Phase2 remains a draft specification with no implementation pack; Phase3 remains draft. This planning assignment does not close Phase1, approve Phase2 or claim a 50%/75% milestone.
- PLAN-UI-MODERN-001 is registered in ROADMAP with a planning owner and revisit before P1-20 handoff / Phase2 pack acceptance. It is not a manifest task ID.
- Later forecasting/AI/roles/receivables assumptions are separated so they do not delay technically independent basic UI work. Financial/access/privacy conditions remain real feature gates.

## Handoff and review outcome

The next authorized planning agent should read the Design System, this plan, original gallery/stories, current P1-20/data-quality/privacy evidence and Phase2 reconciliation. Incorporate a bounded shell/Present/Past slice into the actual pack, obtain independent review of the selected baseline, then follow normal single-task execution. Use the all-story table to preserve explicitly deferred scope.

**Outcome:** documentation integration delivered; detailed implementation baseline ready for independent planning review. No application release, schema migration, external-service activation or phase acceptance performed.
