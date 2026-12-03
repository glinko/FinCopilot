# White-label and embedded platform strategy

**Status:** Proposed product extension (CR-0001). No partner contract, pricing, data redistribution rights or regulatory approval is asserted.

## 1. Product intent

Financial Copilot should be a reusable financial intelligence platform. First-party customers retain the direct consumer experience. Partners may offer the same product core to their customers, rather than commissioning forks. The company's existing debt-consolidation business is a candidate first-party pilot, not assumed to be a licensed lender or entitled to any customer data. Candidate segments: debt consolidation/settlement, credit unions, banks, financial coaches, accountants and other fintechs.

## 2. Distribution modes

| Mode | Customer experience | Partner entitlement |
|---|---|---|
| Direct / referral | First-party brand; referral or sponsored subscription | Attribution and agreed non-sensitive reporting only by default |
| Co-branded | Partner branding alongside platform branding | Tenant configuration and contracted features |
| Full white label | Verified partner domain, theme, messaging and support | Configured tenant, permitted staff workflows; no implied financial data access |
| Embedded | Partner application consumes scoped API/SDK | Contracted API permissions, quotas, purpose-specific user grants |

All modes must disclose actual data processing parties, applicable terms and support responsibilities. Branding cannot hide required disclosures. A referral identifier is not a data authorization. Do not build a separate branch per partner; use configuration, versioned contracts and optional dedicated deployments where justified.

## 3. Partner capabilities and boundaries

A partner may manage brand, domain, enabled features, customer invitations, service entitlements, usage, support and contractual billing. For Phase 0 these are modeled as minimal safe settings and synthetic fixtures only. Future tenant administrators manage their organization, not all customer finances. Financial coaches, accountants and lender personnel receive separate scoped, purpose-bound grants only after legal and contract validation. No access by default to customer transactions, balances, reports, AI conversations or sensitive derived data. Aggregate metrics must be evaluated for small-cohort disclosure and inference risks; no financial targeting of distressed customers without a lawful, specifically authorized purpose.

Customer controls: clear identity of partner and operator, consent history, access visibility, export, revocation and offboarding. A customer using two brands must not have data silently copied or merged. A future move between brands requires explicit authorized export/transfer or reconnection and provider/legal approval. No cross-tenant Unified View in the initial design.

## 4. Configurable modules

Personal/household analytics, business analytics, tax-readiness review, forecasting, AI, engagement and savings optimization may eventually be enabled per tenant and entitlement. Features remain limited by actual phase readiness and platform safety policy. Future lending is a separate regulated product track: no tenant toggle may authorize credit underwriting, loan issuance, payment initiation or sharing financial records with a lender. The read-only baseline remains intact.

## 5. Commercial hypotheses

Candidate revenue: setup fee, base platform license, active-user or connected-profile pricing, usage-based AI/API fees, premium modules and dedicated infrastructure. Define billing units, attribution, reconciliation, limits, support obligations and vendor cost pass-through before pricing. Evaluate direct subscriptions versus sponsored access; do not double charge. Measure contribution margin using actual vendor invoices, support and operational costs; no price or profit promise.

Provider feasibility must explicitly verify permitted white-label/embedded distribution, customer disclosures, downstream data use and deletion rights, identity/profile namespace, delegated integration configuration, subprocessor approval, geography, support and billing. Do not assume Quiltt/Plaid/FinGoal contracts allow resale, sharing, or reusing credentials across organizations. Record evidence, unknowns and blockers in P0-09; real partner access remains prohibited until approved. Obtain qualified legal/privacy review before live B2B2C launch.

## 6. Delivery strategy

Phase 0: minimal tenant boundary, first-party tenant, two synthetic organizations, brand configuration seam, strict tenant/role tests. Phase 1: tenant-aware provider lifecycle. Phases 2–5: isolation of analytics, forecasts and AI. Phase 6: commercial feature entitlement, metering and branding. Phase 7: controlled partner pilot only after separate approvals. Phase 8: scalable white-label, partner APIs/SDK, enterprise isolation options. Dates and budgets remain open. See roadmap impact document for phase reconciliation.

## 7. Success metrics (hypotheses)

Partner onboarding time; percentage of eligible users reaching first useful insight; connection and sync reliability; support burden; contribution margin; independently verified customer benefit; zero unauthorized access in required test suites; verified revocation and offboarding. Do not use loan conversion or data collection volume as primary customer-benefit metrics. Full launch requires commercial, security, privacy and operational approval.

## CR-0001 approved amendment — 2026-12-02

The [maintainer-approved reconciliation0.1](../implementation/phase-00/CR-0001_APPROVAL.md) adopts foundational scope and integrates it into authoritative vision/Phase0–3/task specs and ADR-014. Original proposal text is retained as history. Commercial rights/features remain unapproved unless separately recorded; implementation/CR closure remain independently gated.
