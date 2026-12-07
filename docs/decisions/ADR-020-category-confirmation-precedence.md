# ADR-020 — Protected category confirmations and explicit conflict resolution

Status: accepted maintainer decision,2026-12-07. Source baseline1774b74.
Authority: P1-16 clarification answered «Подтверждения защищены; конфликт решает
владелец». This records that choice, not an implementer's phase acceptance.

## Decision

Category is independent of economic type, purpose, ownership, allocation and tax
review. Provider mappings and later enrichment are suggestions and cannot silently
replace confirmed user/accountant categories. Preserve confirmation provenance,
original bank revision and correction history. A material source change requires
re-review, not automatic reconfirmation. Conflicting manual category evidence is
visible and requires an explicit authorized Owner correction with revision checks.
No unconditional accountant-first override is adopted from the proposed Phase1
§1.12.4 ordering. Owners retain correction rights; every older decision remains
subject to current access/retention policy.

Reuse existing permissions; do not create an accountant role, writer, source grant
or public API merely to implement this rule. The reserved accountant provenance
does not grant runtime authority. A category-only correction must not reconfirm
purpose/economic/tax decisions pinned to older source facts. Existing clients and
legacy confirmed text categories remain compatible and retain their history.

Use stable internal category identifiers and explicit versioned exact mappings.
Unknown provider labels retain their source but map to Uncategorized; no fuzzy
merchant matching, invented confidence or implicit business/tax decision. Conflicts
and upstream revision uncertainty stay explicit. P1-16 owns implementation/tests;
future financial API/UI and authorized accountant workflows remain separate.

This resolves P1-DEC-04 category precedence only; business disclosure, consent,
production rights, phase approval and deployment gates are unchanged.
