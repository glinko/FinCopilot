# P2-04 — Economic relationship model and review states

Status: in_progress. No step/phase closure or deployment claim.

## Authority, baseline and ownership

The maintainer accepted P2-02/03 and explicitly requested parallel development.
The coordinator assigned only the bounded P2-04/P2-13 batch. P2-04 owns its new
service, additive0034, architecture and this report; the coordinator owns shared
manifest/roadmap, native infrastructure, source integration and execution.

Base51a9c43066bb9e2f103b21a31129167641fc41a3, branch
`codex/p2-04-economic-links`, isolated worktree
`C:/Users/admin/.codex/worktrees/p204-economic-links/FinCopilot`.
The worktree already existed when entered and its branch/head/clean status were
verified; an initial redundant worktree-add reported that the branch existed and
made no changes. The original dirty checkout and other worktrees are preserved.

Read repository instructions, continuation/step amendments, execution and
documentation/planning protocols, phase/task/test matrix, accepted ADR-025,
P2-02/03 evidence, actual attribution/reconciliation/financial/privacy sources and
the next matching/contribution contracts. Reuse the existing current Owner and
consent checks, canonical identity and exact source records. Adapt existing
interpretation intent with a separate economic lifecycle; never duplicate bank
identity matching or silently extend actual-recipient grants.

## Contract decisions and implemented scope

The initial audit found no explicit source economic-link proof in current
`ProviderTransaction`/`BankPage`. Canonical pending-to-posted reconciliation proves
identity, not transfer/refund economics. The coordinator confirmed ADR-025 is an
only-if gate; P2-04 must not invent an issuer/capability for an automatic positive.
Runtime automatic confirmation therefore stays `no_verified_source_link` /
`needs_review`, preserving protected explicit decisions. Future actual matching
and adapter proof remain P2-05/06 and the provider tasks.

The [architecture contract](../../../architecture/ECONOMIC_RELATIONSHIPS.md)
records the internal API, lifecycle, signed source versus positive matched money,
global exact consumption/CAS, source invalidation, bounded pages and privacy.
`economic_relationships.py` reuses live verified contexts and fixed functions.
Additive `p204_0034` creates three private RLS tables for headers, history and
idempotency receipts, fixed current-authority entrypoints and synchronous
source/canonical-exclusion invalidation. No HTTP/UI, bank-fact writer, matcher,
provider/worker activation, new role or external service is introduced.

Repeated proposal does not revive a rejection; deliberate Owner review is explicit.
Current reads and request replays recheck rights/evidence rather than returning
an old confirmed payload. Concurrent partial refund/other relationship consumption
is serialized by the existing tenant reconciliation mutex; no amount can be
consumed twice beyond an observed source's exact amount. Classifications and valid
allocations are preserved. Maximum100 headers/source bounds source invalidation.

Privacy wrappers preserve current worker claims, eight-field recipient exports,
independent restore suppression and external/backup obligations. Owner section7
exports merge bounded lexical economic-history cursors. Other endpoint authority
is included in workspace-export proofs and fenced before proof construction;
same-workspace erasure drains at most128 child/history/header rows per step.
Cross-workspace deletion preserves other endpoint bank facts while removing the
affected relationship derivatives; existing P1 cross-scope restrictions remain.
Decision history uses forward repair/protected restore instead of destructive down.

## Review corrections retained

- The initial matched-intent bound permitted positive2**63, widening existing
  Money. Coordinator review caught this before native execution;0ab4c24 changes
  DTO/table/SQL validation to canonicalMAX_MINOR. Original signed MIN remains exact.
- Coordinator review found a related-root export proof race.0547b58 acquires the
  tenant reconciliation mutex before the base workspace-export authority and
  retains it through endpoint enumeration/extraction. No actor substitution.
- Existing purpose-export cursors were inspected: section7 compares `id::text`
  lexically, so `economic:` continuation does not encounter a UUID cast.
- A demo-reset cascade concern was confirmed: relationship history can outgrow
  the old128-source-parent bound. Authorized fix3ca440e adds a child-first128-row
  wrapper with the same dataset/environment/Owner/registeredMock provenance gates,
  reconciliation lock first and existing deferred completion marker. Actual native
  bounded reset/regression evidence remains pending.
- Coordinator review rejected a new permanent economic cross-scope veto without
  a removal path. The agreed correction removes only that new veto, permitting
  source-erasure propagation to affected relationship derivatives while retaining
  the other endpoint's bank facts/consent. This correction is in3ca440e; actual
  scoped erasure/artifact evidence remains pending.
- Source audit7eac849 preserves the explicit invalidated read state after a source
  trigger rather than remapping it to generic needs_review.
- The initial prose incorrectly ordered all economic-prefixed keys after bare
  UUID purpose keys. Actual code performs a shared global lexical merge; the
  documentation now states the correct shared keyspace; regression must exercise
  both sides. No cursor algorithm was weakened to match incorrect prose.

## Actual local evidence

| Command/check | Actual result | Limit |
|---|---|---|
| Owned-source `pytest tests/backend/unit/test_attribution.py tests/backend/unit/test_business_projection_contract.py -q` |33pass/2.34s, exit0 | Prior attribution/projection baseline; not SQL execution |
| Initial isolated-file mypy |1 import-untyped error from editable installed domain missingpy.typed | Retained failure; no ignore added |
| `mypy --platform linux apps/api/src packages/financial-domain/src` with explicit owned roots |147files pass, exit0 | Correct whole-source invocation before final deltas |
| Ruff check/format and `git diff --check` |pass, exit0 | Source/style, no DB claims |
| Alembic ScriptDirectory chain/module import |34revisions, sole headp204_0034, parentp202_0033, pass | Graph/import only, SQL not executed |
| Direct Draft/Review boundary checks |MAX accepted, MAX+1 rejected; sourceMoney(MIN) unchanged, exit0 | Corrected positive intent bound |
| Independent test lane DTO tests executed against this owned implementation |23pass/2.09s, exit0 | No PostgreSQL or provider execution |
| Independent actual-PG module `--collect-only` |15identities/0.73s, exit0 | Collection only; actual PG remains pending |

Independent tests are owned by a separate agent and source-bound execution is
coordinated by root. Native SQL/ACL, conservation/concurrency, invalidation,
pending-to-posted reuse, revocation, export/erase/restore and schema upgrade remain
pending in this report until actual receipts are integrated. Do not substitute
unit/collection results or a source review for those checks.

## Documentation impact and downstream handoff

Create the architecture contract and this durable report. Private derivative
classification/retention follows current financial data; no new period or data
destination is selected. Source-bound lifecycle details are in the contract;
classification/retention documentation has a small in-scope cross-reference.
Shared manifest/roadmap and tested revisions remain the
coordinator's integration responsibility.

P2-04/P2-13 is an explicitly bounded batch, not permission to chain matching,
analytics calculators, P2-21 workers or a future phase. Current Phase2 has only
three earlier listed steps closed, below the rolling-wave thresholds. Broader
Phase3 planning remains deferred under the maintainer's sequencing instruction.
Future P2-21 should add a correct typed relationship-change event only when an
actual consumer requires it; no incorrect existing transaction event is emitted.
No load profiles, Actions, SSH, push/main merge or deployment were run by this lane.

## Final source-review correction: relationship header read order

Source review found `economic_value` and the private `economic_current` read the
relationship header before their subsequent snapshot acquired the reconciliation
mutex. A concurrent review could commit a new state or matched amount while the
getter waited, leaving the getter's previously read header stale despite current
source evidence. Both functions now acquire the same transaction-scoped tenant
mutex before their first header read. Existing tenant, Owner, consent, source and
canonical checks are unchanged and still run; no evidence becomes a capability.
The independent test lane owns an actual concurrent getter/review regression.
This fix has local Ruff/diff validation only; source-bound PostgreSQL race evidence
must come from the coordinator before closure.
