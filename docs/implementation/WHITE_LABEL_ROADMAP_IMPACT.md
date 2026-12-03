# CR-0001 — Downstream roadmap impact and documentation reconciliation

**Status:** Proposed planning input. Apply the existing Phase Planning and Documentation Lifecycle protocols. This document neither authorizes future phase execution nor promotes documentation readiness by itself.

## 1. Roadmap impact

| Phase | Required boundary / planned capability | Reconciliation action |
|---|---|---|
| 0 | Explicit tenant model, memberships, isolation, minimal theme configuration, scoped tests | Reconcile now at P0-07; amend approved baseline and affected tasks; review closure |
| 1 | Tenant-aware provider profiles, credentials/config references, webhook mapping, sync, consent/revocation/deletion, enrichment, provider usage | Amend detailed specification before task pack approval; validate actual provider rights and profile mapping |
| 2 | Tenant-scoped metrics, transfers/refunds, recurring detection, liquidity, API filters, caches and derived analytics | Update provisional specification; no cross-tenant analytics or transfer matching |
| 3 | Tenant-scoped expense candidates, allocations, business attribution, evidence/receipt objects, export and accountant grants | Update provisional specification; explicit scopes and no financial access inferred from partner staff role |
| 4 | Tenant-aware forecasts, scenarios, reserves and future savings optimization | Include requirements when drafting; no cross-tenant Digital Twin; no lending authority |
| 5 | Tenant-aware AI retrieval, tool authorization, conversational history, public merchant research versus private data | Include prompt/tool/cache isolation, purpose consent and external processing rules when drafting |
| 6 | Branding, partner entitlements, usage metering, commercial hypotheses and configurable modules | Draft full product/technical design at rolling-wave trigger; no custom features outside approved scope |
| 7 | Controlled partner pilot, operational and legal review, penetration testing, revocation and offboarding | Add B2B2C launch gate; confirm vendor rights, partner contract, support, privacy roles, data handling, external disclosures and access boundaries |
| 8 | Full white-label onboarding, partner API/SDK, optional SSO/dedicated infrastructure, enterprise lifecycle | Define based on pilot results, no automatic phase authorization |

No new Phase 9 or separate lending phase is implied. Savings optimization and financing concepts remain unapproved extensions until explicitly planned and reconciled. Preserve read-only scope throughout this change. Public offer catalog may later be shared only for genuinely public non-personal content; no tenant transaction records or user-derived signals enter a shared corpus without a separate approved policy.

## 2. Update authoritative files after approval

| File | Required update |
|---|---|
| `PROJECT_VISION.md` | Expand §15 B2B2C from commercial hypothesis to approved product direction; add tenant distinction to financial/workspace and architecture sections, security invariants and phase scope |
| `ROADMAP.md` | Record CR ID, approved/blocked gates, current evidence and later-phase planning proposals; preserve actual readiness and code status |
| `AGENTS.md` | Add durable tenant safety requirements and CR gate, link accepted ADR and architecture, preserve continuation and documentation lifecycle |
| Phase 0 spec | Update relevant objectives, models, tests, ADRs, task scope and DoD; maintain all original money and consent invariants |
| Phase 1 spec | Integrate tenant-aware provider contract and tests, distinguish unresolved rights from verified behavior; no wholesale rewrite |
| Phase 2–3 specs | Add provisional impact/amendments and re-reconcile after predecessors; preserve phase scope |
| Phase 0 task specs / manifest / README | Integrate only approved amendments, dependency/status changes based on evidence; no stale snapshot replacement |
| `docs/security/`, `docs/architecture/`, provider docs | Extend actual threat model, access matrix, data classification, retention, consent, contracts and migration docs as required; create missing docs through lifecycle |

For Phase 4–8 do not create empty phase docs just to match roadmap. Record a persistent proposal now; prepare detailed specifications at appropriate planning triggers. Use actual filenames/paths if repo differs. Report changes and remaining decisions in CR reconciliation report. Update customer-facing presentation only if requested after product scope approval; do not advertise planned features as released.

## 3. Launch readiness (future)

Partner-specific data roles, agreement and processing terms, downstream sharing and provider rights, verified domains, SSO/security config, support and incident ownership, access/offboarding procedures, billing reconciliation, audit, retention and deletion, independent security validation and recovery exercise must be approved for each pilot scope. A tenant flag cannot bypass these gates. Evaluate whether shared infrastructure meets actual partner requirements; consider dedicated deployments if justified. No production access or legal determination is made by this package.

## CR-0001 approved amendment — 2026-12-02

The [maintainer-approved reconciliation0.1](phase-00/CR-0001_APPROVAL.md) adopts foundational scope and integrates it into authoritative vision/Phase0–3/task specs and ADR-014. Original proposal text is retained as history. Commercial rights/features remain unapproved unless separately recorded; implementation/CR closure remain independently gated.
