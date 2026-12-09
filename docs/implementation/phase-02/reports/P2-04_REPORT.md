# P2-04 — Economic relationship model and review states

Status: completed; closure_mode: implementer_verified. No step/phase closure or deployment claim.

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


## Integrated source and actual broker-backed verification

Integrated implementation/test source: `bdec9b2341760f84042e44539f5b4e3af4e0eb72`, branch
`codex/p2-04-13-analytics-model`, isolated `p20413-integration/FinCopilot`.
`python scripts/verify-workers.py --task-checks --evidence-dir
/srv/fincopilot/deployment-records/p20413-worker-evidence-bdec9b2` exited0:
**187passed/371.28s, zero skips** on actual isolated PostgreSQL/RabbitMQ.
The strict source-bound sanitized receipt includes all75 mandatory scoped task
identities plus112 prior attribution/quality/sync/reconciliation/privacy cases.
Installed source hashes matched. Owned test services were removed; live review
was untouched. This is the bounded relevant regression, not the default full
worker suite or load testing. Final migration/quality/secret checks still await
completion before the delegated step closure below.

The actual reader/review fence passed: after a held confirmed-to-rejected review,
the blocked getter returns the committed rejection and exact new revision. F2-016
executes partial/multiple and competing refunds with both-endpoint caps; F2-017
uses the existing real pending-to-posted canonical normalizer without duplicate
identity/counts; F2-019/020 preserve source revisions and exact mixed allocations
while invalidating the affected relationship. REL-01 preserves rejection and
requires review for heuristic equality. No current provider supplies an explicit
economic linkage proof, so no automatic positive is fabricated; source identity
is not economic meaning. Export/erasure/reset tests cover current other-endpoint
rights, real database fences, mixed lexical keysets and128+2 child batches.


## Verified step closure and final handoff

Status: completed; closure_mode: implementer_verified under
[STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md). Implemented/tested
revision `bdec9b2341760f84042e44539f5b4e3af4e0eb72`. All assigned scope and mandatory checks now conform to
the accepted plan/ADRs; no unresolved material decision remains. Early pending
signoff/native-check statements above preserve history and are superseded by
this actual integrated evidence. No human or independent phase acceptance is claimed.

Actual isolated Linux commands at that clean source, all exit0:

- `python scripts/verify-workers.py --task-checks --evidence-dir /srv/fincopilot/deployment-records/p20413-worker-evidence-bdec9b2`:187passed/371.28s, zero skips; exact75-task plus112 predecessor cases, real PostgreSQL/RabbitMQ, installed-source audit and owned cleanup.
- `python scripts/verify-backend.py --isolated-only --migration-checks --evidence-dir /srv/fincopilot/deployment-records/p20413-migration-evidence-bdec9b2`:clean1/2.95s, recovery1/1.77s, privacy checkpoint1/6.00s plus genuine protected0006 dump/restore/upgrade to0035, idempotence/ACL/RLS and actual suppression/verification phases. Existing restore scenarios are not relabelled as newly seeded nonempty relationship/history-proof backup vectors.
- `python scripts/ci-check.py python`:978units/64.18s without skips;167repository tests/3.750s with one Windows-only omission;22Proxmox and26infrastructure tests;153sourcefiles mypy; Ruff, format214files plus94unchanged legacy, offline lock consistency and full hygiene/syntax passed. This reuses the existing compatible Linux3.12.3 operator venv; database/broker tests use the pinned3.12.16 test image. No interpreter/runtime change is made.
- `python scripts/export-openapi.py --check`:actual API schema unchanged, exit0. No HTTP/UI/client change, new browser flow or expanded recipient fields requires fabricated new E2E evidence.
- Existing checksum-installed Gitleaks, redaction100%, range51a9c43..bdec9b2:zero findings; the unchanged scanner's adjacent generic-key and synthetic-canary negative controls also passed. This is no new CVE/container-scan or production-readiness claim.

Sanitized worker, three migration and978-unit evidence pairs were separately
reverified with `verify_saved` against the exact clean source. Unit export is
truthfully labelled local_report_validated_against_checkout after this actual
owned execution, not arbitrary imported XML. Private unit receipt directory:
`/srv/fincopilot/deployment-records/p20413-unit-evidence-bdec9b2`.
New0034/0035 migration fingerprints are sealed after actual successful checks;
all33 earlier migration bytes/pins remain unchanged. Forward repair or protected
restore preserves history; no SQL deadlines are increased.

Documentation impact is completed: contracts, privacy/classification/retention,
source reports/specifications, manifest, README/reconciliation/ROADMAP and public
metadata align. Only P2-04/P2-13 advance. Phase2 remains in_progress:5 closed of52
listed steps,47pending, no approved mandatory denominator/percentage or phase
closure. P2-05/06 and later consumers must revalidate actual source/authority and
implement their own calculations; they are not dispatched by this closure.
Operational metric ages stay unconfigured; named test ages establish neither
Sandbox defaults nor provider SLAs. Hosted source coverage needs actual adapter
proof in P2-25/29. Phase3 broad planning, Phase4 proposal, load/1M, provider,
commercial/privacy and P0 security follow-ups retain existing owners/conditions.
No push, main merge, Actions, new infrastructure/provider activation or app
rollout. Published application remains b055940/schema0032 review/synthetic;
roadmap-only publication is recorded separately below.


## Final metadata verification and roadmap publication

Metadata source `350d8124f087333adad6da1c7dda34d1008f4613` changes only documentation,
acceptance metadata and two new migration fingerprints relative to tested bdec9b2;
API/domain/test/harness bytes are unchanged. Actual final Linux rerun exited0:
167repository tests/3.584s (one Windows-only omission),29progress units/8.56s,
format212files plus94unchanged legacy,905-file hygiene/syntax, actual OpenAPI
equivalence and redacted incremental Gitleaks with zero findings. The Windows
fcntl limitation is therefore covered by actual Linux execution without emulation.

Published2026-12-09T04:22:01.032192+00:00 (Dec8,23:22 America/New_York).
Receipt: `/srv/fincopilot/deployment-records/p20413-step-metadata-350d8124-publication/receipt.json`.
Previous source49550ad; only P2-04/P2-13 advance, both tied to actual bdec9b2.
Actual deployed API parser/read_snapshot accepts Phase2/checkpointP2-13,5closed
of52listed and unknown mandatory denominator/percentage; stale=false and
canonical HTTPS200. Prior Phase0/Phase1 and P2-01/02/03 acceptance is preserved.
All six service container IDs, image digests, start times and healthy states,
release/deployment marker bytes remain unchanged: applicationb055940/schema0032,
review/synthetic. No app rollout, worker/provider activation, Actions, push or
main merge. The assigned pair ends here; later work requires the next invocation.
