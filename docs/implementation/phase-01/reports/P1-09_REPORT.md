# P1-09 — Transaction normalization

Status: in_progress. Continuation selects one Phase1 task; branch
codex/p1-09-normalization, base cfe770a1ab93f3d5fb15b7bc188ce245ae2a2091.
P1-03 is accepted at f480e5f, P1-08 at f7dd34e; actual DTOs, Money/SourceFacts,
scoped refs and fixed writers inspected. P1-07 completion/source is confirmed by
the maintainer's «Принял. Едем дальше». CR-0001 remains closed. Two unrelated
root transfer files and the separate P0-09 worktree are preserved.

## Audit, baseline and scope reconciliation

Reuse exact int64 Money (USD/2,EUR/2), source amount/sign and existing immutable
SourceFacts, classifications, revisions, allocation conservation and authorization.
No currency registry, implicit rounding, FX, tax/economic interpretation, identity
matching or new provider is approved. Current Quiltt DTO is read-only transport,
not canonical normalization; SourceFacts lacks extended timing/schema metadata.
No durable sync/quarantine writer exists: those operations belong to P1-11/12/13.

Windows baseline command:
`.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_financial_domain.py tests/backend/unit/test_quiltt_client.py tests/backend/unit/test_provider_contract.py`
returned0:87 passed. Previous P1-07 source had380 Linux units,228 PG (+20 permitted
broker skips),96 UI/12 browser checks; this is historical baseline, not a new pass.

Official [Quiltt transaction contract](https://www.quiltt.dev/api/transactions)
confirms signed inflow/outflow across deposit/credit/loan accounts, CREDIT/DEBIT,
PENDING/POSTED and date-only samples. Current selected GraphQL fields are retained;
description is a documented additive bank field. No undocumented provider timing
field is invented. Existing source sign is applied exactly once; positive credit
card repayments/refunds/financing are not classified as income.

## Implementation plan

1. Pure financial-domain normalizer: explicit scoped identity/format, existing
   SourceFacts/Money, exact amount/currency/exponent/overflow validation, separate
   date-only/UTC timestamps and schema/rule provenance. No ambient clock or I/O.
2. Typed internal quarantine decisions with minimal reason/position/reference and
   a normalization coverage gap; no raw payload/logging or claim of durable storage,
   history completeness or checkpoint advancement. Reject duplicate references and
   oversized pages without truncation/implicit merge.
3. Quiltt and existing Mock boundary adapters; bank facts never consume FinGoal
   classifications. Tighten transport date-only validation to reject midnight
   timestamps instead of silently losing precision; no Plaid adapter is added.
4. Synthetic golden fixtures and edge tests; actual restricted PG writer bridge
   verifies exact facts/revisions/allocations, unchanged classifications and denied
   foreign/stale/revoked scopes. No runtime ingestion activation or new API.
5. Native Python/PG checks using existing isolated harness, API/client parity,
   documentation/roadmap and normal step closure if all checks pass unchanged plan.

No migration is planned: metadata/quarantine results are immutable internal values
for the future atomic ingestion writer, not a second financial store. Existing
schema/writers/API/SDK/locks/base images remain. Do not wire a facts-only partial
Quiltt importer that would discard temporal/schema metadata. Rollback is code
rollback before runtime enablement; existing source data is untouched.

## Documentation impact assessment

Create canonical normalization/sign/date contract and synthetic golden fixtures;
update provider/client/domain/storage handoff and classification/retention/threat
notes for the minimal quarantine metadata. Update task/report/manifest, accepted
P1-07 confirmation, phase reconciliation and source roadmap. No new rights,
retention duration, external service, infrastructure or pricing decision. Actual
external experiments, GitHub push/merge/Actions and deployment are not authorized.

## Rolling-wave assessment and handoff

Eight Phase1 steps are closed; this would make nine only after final evidence.
The mandatory denominator is still unapproved, so no percentage/milestone is
asserted. Phase2/3 provisional specifications exist; no implementation packs are
prepared/authorized. Their source provenance/date/currency/readiness contracts
must consume this normalization boundary, preserving uncertainty and access.
P1-11/12/13 own atomic persistence of facts plus normalization metadata, durable
quarantine/coverage/checkpoints and verified identities/removals. P1-15/16 own
enrichment and interpretation; P1-21 deletion/retention includes future quarantine.
No second task or new phase begins in this run.

## Evidence and outcome

Implementation and final checks pending. Ordinary step policy applies; no phase
acceptance or independent review is fabricated. Record actual results below.
