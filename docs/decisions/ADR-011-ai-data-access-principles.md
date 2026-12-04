# ADR-011 — Future AI financial-data access principles

Status: Proposed. Date:2026-12-04. P0-11 record, not AI integration or independent
approval. Product invariants and accepted ADR-014 remain mandatory.

## Context and alternatives

Future copilot/enrichment can disclose private data, confuse interpretations with
bank facts or turn generated suggestions into unauthorized action. Broad database/
profile credentials and treating generic financial consent as external AI
permission are incompatible with current boundaries. Phase0 sends no financial
data to external AI.

## Proposed decision

Keep external financial AI disabled. Future activation needs separately approved
data/provider rights, security, minimization and explicit purpose/scope consent.
Identity, tenant_admin, workspace membership and financial_data/synthetic_demo
grants cannot activate AI. Use server-authorized narrow tools with current
tenant/source/consent checks and revocation guards; never provide migration
credentials, broad profile tokens or money-movement authority to a model.

Deterministic shared functions remain authoritative for money and allocations.
Model outputs remain proposed advice/enrichment with provenance and uncertainty;
they cannot overwrite bank facts, user-confirmed decisions or assert deductibility.
Provider/customer input is untrusted data, not agent instructions. Collect no
extra sensitive fields for hypothetical model use.

## Consequences and reconsideration

P0-10 truth remains test-only, absent from runtime/frontend. P0-11 adds no AI
consent purpose implying an available feature. Phase1/5 must reconcile exact
scopes, withdrawal, retention/backup/derived deletion, injection resistance,
explanations and safe tool failures. Obtain independent approval before financial
data reaches external AI/analytics. No vendor capability, compliance status or
future deployment is established by this proposal.
