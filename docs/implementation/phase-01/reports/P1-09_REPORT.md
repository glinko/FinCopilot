# P1-09 — Transaction normalization

Status: completed. Closure mode: implementer_verified under
[STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md). No unresolved question
or departure from the approved plan remains; no human/phase acceptance is invented.
Verified implementation:582f818c1049c9f62390f9cd4878c428e362a281.
Continuation selected one Phase1 task; branch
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

Final evidence is below. Ordinary step policy applies; no phase acceptance or
independent review is fabricated. Source and tests are unchanged after582f818;
later edits record documentation/step closure only.

## Implemented components and compatibility

Pure financial-domain normalization.py provides immutable explicit source scope,
context, bank-field input/output, separate temporal metadata and minimal quarantine
decisions. It reuses exact Money/SourceFacts; schema/rule version and scoped keys
travel with accepted results. Bounds are100 records,128-character refs and bounded
text; duplicates, wrong accounts, unsupported money/date/status/format and malformed
records yield gaps without partial truncation or fuzzy merge. History stays unknown.

Provider normalization.py maps selected Quiltt bank fields and existing Mock facts.
Original sign/minor units apply once; FinGoal cannot supply bank category/merchant
facts. Quiltt date validation now rejects timestamp-to-date coercion; description
is an additive documented field, kept separate from merchant interpretation.
No generated API/schema, domain currency registry, migration, runtime dispatcher,
ingestion writer, permission, dependency/base image or scanner threshold changes.

Golden JSON covers13 synthetic debit/credit/card/refund/financing/currency/zero/
large-money cases.63 new unit cases and8 real PG bridge cases verify this boundary
and its unchanged authorization/persistence consumers. An initial combined pytest
collection found equal module basenames in unit/integration; renamed the integration
file test_normalization_persistence.py.71 new cases then collected successfully;
no assertion, import mode or test gate was weakened. Ruff's unused test import and
strict typing of object boundaries were corrected before the native run.

## Actual test evidence

| Check / exact command | Source/environment/receipt | Exit | Actual result |
|---|---|---|---|
| Baseline selected pytest command above | Windows, cfe770a | 0 |87 passed |
| `.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_normalization.py tests/backend/unit/test_quiltt_client.py tests/backend/unit/test_financial_domain.py tests/backend/unit/test_provider_contract.py` | Windows, current code | 0 |150 passed |
| `.venv/Scripts/python.exe -m ruff check apps/api/src packages/financial-domain/src tests/backend` and selected `ruff format --check` | Windows | 0 | No errors |
| `.venv/Scripts/python.exe -m mypy packages/financial-domain/src/fincopilot_financial_domain/normalization.py apps/api/src/fincopilot_api/providers/normalization.py apps/api/src/fincopilot_api/providers/quiltt.py` | Windows | 0 |3 changed modules pass |
| `uv run --frozen --no-sync python scripts/ci-check.py python` |582f818, existing Linux verification checkout; /tmp/fincopilot-p109-python1.log | 0 |443 units; strict XML evidence; mypy90; frozen locks, format72 files,120 repository cases (1 Windows DPAPI skip),22+22 infrastructure checks pass |
| `python3 scripts/verify-backend.py --isolated-only` |582f818, nonce-owned PostgreSQL17.12/Redis/test image; /tmp/fincopilot-p109-postgres1.log | 0 |236 passed +20 existing permitted broker skips, strict256-case evidence; clean1/recovery1; protected0006 restore→p107_0017 upgrade/idempotence, IDs/history/nulls/exact totals/ACL/RLS and bounded DB-loss readiness503/liveness200 pass |
| `.venv/Scripts/python.exe scripts/export-openapi.py --check`; `pnpm --filter @fincopilot/api-client run check:generated` | Windows | 0 | Actual schema/client agree, unchanged |
| `.venv/Scripts/python.exe scripts/check_repository.py --syntax`; `git diff --check` | Windows | 0 |575 text files initially scanned; no findings/whitespace errors; hygiene is not security certification |

No frontend source or HTTP contract changes: new UI/browser runs are not needed
for this internal boundary and are not claimed. Prior96/12 remain historical
P1-07 evidence. No vendor-hosted experiment, paid provider call or hosted Actions.
Tests use exact synthetic bank data only, never customer records or provider keys.

## Acceptance mapping

| Criterion | Actual evidence |
|---|---|
| P1-09-TEST-001 / F1-014 |13 golden scenarios, decimal-context independence and boundary negatives; original amount/sign/minor units preserved. Actual correction creates revision2, reopens allocations, retains history/user-confirmed classification and rejects stale revision |
| P1-09-TEST-002 / F1-027/028 | Date-only versus offset/UTC/microseconds/nulls, no inferred purchase time, missing/unsupported currency/exponent/decimal/size cases; separate EUR account stays EUR and no balance observation is fabricated |
| P1-09-TEST-003 | Adapter/account mismatch and distinct scoped identities; real restricted writers reject foreign actor, same actor as administrator in another tenant, revoked consent, local disconnect and stale membership scope after normalization |
| Interpretation and identity | FinGoal/extra economic fields cannot change facts; no economic/tax inference or new identity matching; duplicate references are quarantined rather than merged |
| Versioning/quarantine | Accepted results carry actual selected schema/rule and separate timing metadata. Minimal in-memory issue decisions mark gaps; no durable quarantine/checkpoint/history-completeness claim |
| API/storage/rollback | Existing writers/schema/17 migration pins unchanged; actual upgrade/restore/RLS regressions pass. No new production path/data mutation to undo |
| Documentation/closure | Required contracts/handoff/security notes and coordination updated; verified approved-plan implementation closes under delegated step policy |

## Documentation impact assessment — final

| Trigger | Action / document | Outcome |
|---|---|---|
| New normalization/sign/date contract | New architecture/TRANSACTION_NORMALIZATION.md and golden fixtures | Done; supported formats, exact money, unknowns, bounds, source/rule versions and consumer obligations |
| Reuse canonical facts and future atomic storage | FINANCIAL_DOMAIN, PROVIDER_STORAGE, README | Done; no second store or facts-only live importer |
| Transport description and date tightening | QUILTT_INTEGRATION | Done; official source linked, unselected times unknown, no vendor E2E claim |
| Minimal private issue/temporal data | DATA_CLASSIFICATION, DATA_RETENTION, THREAT_MODEL | Done; no raw archive/telemetry/new duration or access grant |
| Authorization/consent | ACCESS_CONTROL/CONSENT_MODEL and source lifecycle assessed | No change needed: no new purpose, capability, network/HTTP surface, grant or writer |
| Operations/compliance/risk | Existing security/rights/incident and RISK-06/07 boundaries assessed | No new service/jurisdiction/paid processing/exposure; durable quarantine/privacy remains existing P1-11/12/13/21 scope |
| Task/progress/acceptance | Spec/report/manifest, P1-07 confirmation, acceptance log, reconciliation, ROADMAP/public description | Done at closure; deployment remains separate |

## Limitations and final handoff

Quarantine is an in-memory decision, not durable storage or deletion. Current
Quiltt query selects no authorization/posting/revision times; they remain unknown.
Unsupported currencies (including JPY) are not enabled, fractional minor units
are not rounded, and source format/version is not upstream ordering evidence.
Source refs and normalized records are never permission tokens. P1-11/12/13 must
resolve verified account partitions and persist facts plus schema/rule/time and
authorized issues/gaps/checkpoints/outbox atomically with current source/consent
proof. Do not discard metadata by enabling the synthetic bridge as a live importer.
P1-15/16 own enrichment/interpretation, P1-21 issue retention/export/deletion.

Nine Phase1 steps are closed after verification; no denominator,50/75-percent
milestone or phase acceptance is inferred. Phase2/3 draft specifications retain
date/currency/provenance/coverage reconciliation, with no new pack or implementation
authorization. P1-26 independent phase review remains mandatory. Next single
candidate is P1-10 webhook gateway after a fresh continuation; no second task is
started. Source/test revision remains582f818. No push, merge, Actions, deployment,
new infrastructure or live provider activation occurred. Unrelated root files
remain preserved. Final documentation/projection checks are recorded below.


## Final documentation validation

After closure documentation updates, Windows repository checks were rerun:
`.venv/Scripts/python.exe -m unittest discover -s tests/repository -p 'test_*.py' -q`
exited0:120 tests,21 existing platform/tool skips. Repository hygiene/syntax
exited0 with575 text files and no findings. OpenAPI and generated TypeScript
client checks both exited0. Safe YAML validation verified both manifests' schema,
unique IDs, paths, states and acyclic graphs; Phase0 has15 completed tasks and
Phase1 has9. P1-10 remains pending; P1-26 retains its independent review gate.
All17 accepted migration hashes and the format baseline match cfe770a. New
normalization-contract relative links resolve. The public pack inventory remains
[0]. `git diff --check` and application/test/config parity against native-tested
582f818 both exited0. These documentation checks do not claim deployment or
additional vendor verification. Committed projection validation follows separately.


Committed projection receipt: at cef7bc8299450ae6c5bf5bbee7ff521d8095d4de,
a clean detached temporary Git worktree was passed to
`scripts/review-sync.py: generate(root, source_commit)` and
`ProgressSnapshot.validate_consistency()`. Exit0: source_state=committed,
Phase1 outcome records nine closed steps, mandatory/progress remain null and
public_pack_phases remains [0]. The verified temporary worktree was removed.
No runtime progress artifact was published; the running site is unchanged.
This report-only receipt does not change the tested application revision582f818.
