# P1-01 — Architecture audit

## Maintainer acceptance — 2026-12-05

Accepted at `17f4119ae61ce23bafa464bd661b32aa5c8c4ceb`: «Принял. Двигаемся дальше». Current status: `completed`; [acceptance log](../ACCEPTANCE_LOG.md). Review/pending wording below is the preserved submission history.


## Status and authority

Status: `review`. Independent acceptance: pending. Audit source checkpoint: `7f27f5d`; final report/status metadata follows that verified source.
Invocation: explicit continuation after maintainer acceptance of P0-16 at
`bfc08aef14960fd1fa505956334e09de218e3fed`; see
[acceptance and authorization](../../phase-00/P0-16_ACCEPTANCE.md).
One task: architecture/contract reconciliation, documentation and existing
contract verification. No Quiltt client, provider session, migration, worker
operation or production feature is implemented in this audit.

## Baseline and pre-implementation audit

Branch `codex/p1-01-architecture-audit`, inherited from `bfc08ae`. Tracked tree
clean at start; two unrelated untracked transfer files preserved. No other agent
is dispatched and no live conflicting task claim is assumed. P0-16 acceptance
metadata is recorded separately from this task's implementation evidence.

Read AGENTS, execution/lifecycle/planning protocols and template, vision,
Phase 0 handoff/acceptance/CR closure, Phase 1 spec sections 1.1/1.17/1.29/1.30/1.34,
phase pack/manifest/traceability/provisional reconciliation, accepted ADR-014/015,
provider evidence, actual namespace/gateway/privacy/worker/finance/routes and
migration chain. Phase 2/3 remain provisional; Phase 2 deterministic Safe-to-Spend
versus Phase 4 predictive scope remains a product proposal.

Baseline Windows command with repository PYTHONPATH:
`.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_provider_contract.py tests/backend/unit/test_privacy.py tests/backend/unit/test_worker.py tests/backend/unit/test_progress_snapshot.py -k 'not failed_sync'`:
exit 0, 67 passed / one POSIX sync case deselected. Native sync/full-profile
coverage will be recorded separately. Historical hosted result at `fa6b8fc` is
quality/integration passed, security API-image and browser tenant-switch failed;
not a successful P1-01 provider experiment.

## Plan, documentation impact and rollback

1. Record accepted P0-16, preserve outstanding P0-15/CI evidence and advisory ordering.
2. Refresh Phase 1 reconciliation against actual source and hash the unchanged
   runtime/API/migration interfaces; classify reuse/adaptation/missing/conflict.
3. Publish an extension map, decision owners and concrete consumer handoff; keep
   unverified rights and material provider/consent/schema decisions pending review.
4. Validate structural/traceability paths, unchanged source and generated API,
   run relevant existing regressions, then submit P1-01 at review.

Documents affected: ROADMAP, Phase 0 acceptance/report/manifest/public metadata,
Phase 1 README/manifest/P1-01 spec/reconciliation/traceability, architecture map
and this report. No runtime change/migration planned. Rollback is source-only;
retain historical acceptance evidence. No new ADR is accepted by the agent.

## Implemented audit and compatibility findings

Created [extension map](../../../architecture/PHASE_01_EXTENSION_MAP.md) and
[baseline fingerprint](P1-01_BASELINE.json): 137 committed runtime/API/client/
migration/integration files, 11 migration revisions, single head `p011_0011`,
46 unique OpenAPI operations. SHA-256 is computed from committed Git blob bytes;
working files are compared with CRLF normalized solely for source identity.
No source/API/schema/client/migration file in that baseline changed in this task.

Refreshed the old `65043aa` Phase 1 reconciliation, README, spec amendment,
traceability and roadmap. Recorded P0-16 acceptance in commit `1bf01a9`, separate
from this task's audit deliverable. Current P0 task count is 15/16; P0-15 is not
silently accepted. Phase 1 audit execution is authorized; full-pack material
decisions remain review proposals. Public progress continues to project only the
approved Phase 0 pack, without an invented Phase 1 denominator.

Key classifications:

- Reuse: tenant/Owner/source authorization, financial facts/revisions/Money,
  allocations, generated client, canonical read APIs, scoped demo and broker mechanics.
- Adapt: namespace types + registry + DB allowlists together; provider/account/purpose
  consent; exact profile/token mapping; account external IDs and normalization.
- Missing: Quiltt runtime client/Connector/profile mapping, durable sync checkpoints,
  verified webhook inbox/financial outbox, real FinGoal enrichment ingestion,
  provider deletion/export/restore suppression and usage accounting.
- Conflict: historical ADR-014/015 numbering examples collide with accepted decisions;
  use reserved 013 for actual provider selection and unused IDs for later decisions.
- Limited reuse: cash summary's ownership/currency groups are not per-business/
  workspace balances. Existing worker executions/effects are not a generic inbox/outbox.

P1-DEC-01–08 remain assigned to the affected task/decision owners in the extension
map. No token scope, retention period, classification precedence, commercial right,
new provider entitlement or analytics product decision was accepted by this audit.

## Test evidence

| Command / environment | Exit / actual result | Scope / limitation |
|---|---|---|
| Initial Windows provider/privacy/worker/progress pytest selection above | 0; 67 passed / 1 POSIX case deselected | Pre-change baseline |
| Windows `pytest -q tests/backend/unit/test_provider_contract.py tests/backend/unit/test_provider_namespace.py tests/backend/unit/test_financial_domain.py tests/backend/unit/test_privacy.py tests/backend/unit/test_worker.py tests/backend/unit/test_progress_snapshot.py -k 'not failed_sync'` with repository PYTHONPATH | 0; 113 passed / 1 deselected | Final changed acceptance count and reused pure contracts |
| Windows `ruff check tests/backend/unit/test_progress_snapshot.py`; `ruff format --check tests/backend/unit/test_progress_snapshot.py` | 0 each | Updated snapshot assertions retain negative acceptance/count/cycle checks |
| Windows `python scripts/export-openapi.py --check` | 0 | Actual backend OpenAPI unchanged |
| Windows `pnpm --filter @fincopilot/api-client run check:generated` | 1 | 4,801 CRLF line endings in checked-out schema.d.ts; exact generated string differs |
| Read-only Node comparison using openapi-typescript/astToString, raw and CRLF-normalized output | 0; rawMatch false, normalizedMatch true | Proven line-ending-only difference, not a successful raw Windows check; generator not altered |
| Safe-YAML/AST/source-hash audit (inline Python) | 0 | 16/26 unique task IDs, local DAGs, allowed states, spec/report links, F1-001–040/task coverage, 137 unchanged fingerprints, migration head and OpenAPI operation uniqueness |
| `python scripts/check_repository.py`; `git diff --check` | 0 | Source hygiene/links and whitespace; not security certification |

Native full Python profile and client generation checks passed at `7f27f5d`:
`PATH` included the pinned operator tools; on isolated Linux worktree
`uv run --frozen --no-sync python scripts/ci-check.py python` returned 0 with
297 backend units and repository/Proxmox/infrastructure suites, Ruff/format/mypy/locks;
`pnpm --filter @fincopilot/api-client run check:generated` returned 0 and confirmed
exact TypeScript contract identity. Receipts: `/tmp/fincopilot-p101-python.log` and
`/tmp/fincopilot-p101-client.log` on the verification VM. No provider experiment, live API, migration, hosted Actions or image
scan was run as part of P1-01. Existing PostgreSQL/worker negatives at `fa6b8fc`
(workflow 47557515071) are reused with exact runtime/integration source identity;
108 current + clean/recovery 1 each and 128 worker cases passed there. Hosted
browser and security remained failures and are not counted as passing evidence.

## Task test / acceptance mapping

| Requirement | Evidence / disposition |
|---|---|
| P1-01-TEST-001 / F1-028 | Committed source fingerprint, AST migration graph/head, existing exact financial/null/source revision tests and unchanged source; new Phase 1 features are not claimed |
| P1-01-TEST-002 | P0-16 revision/acceptance traced independently; missing acceptance/cycle/count negatives remain in progress tests; unaccepted P0-15 is disclosed without preventing independent audit |
| P1-01-TEST-003 / F1-037 | No authorization/consent/runtime interface changed; source-bound actual DB/worker negative evidence reused. Namespace/privacy/worker units rerun. Current hosted tenant-switch failure remains F16-05 |
| Reconciled baseline/extension map | All concrete source paths, physical/logical mappings, limitations, owner tasks and coordinated migration needs recorded |
| Material architecture/ADR decisions | No runtime boundary changed before review; ADR-014/015 preserved, Proposed statuses not promoted; P1-DEC-01–08 visible |
| Documentation and regression gate | Impact table, current tests, baseline, rollback and handoff provided; independent task acceptance pending |

## Security, financial integrity and migration review

No runtime, DB, source permission, consent grant, endpoint or financial calculation
changed. Exact original facts/history, per-currency money, stable scoped IDs,
atomic allocations, unknown balances and no-administrator-bypass remain intact.
No credentials or financial records were read. The baseline artifact contains
source paths/hashes only. No permissions, paid usage, external provider API, public
visibility or infrastructure change. Append reviewed migrations in owning future
tasks; retain nonempty upgrade/restore evidence and never rewrite applied versions.

## Known attention items and consumer handoff

| Item | Owner / next step | Effect on this audit |
|---|---|---|
| FOLLOWUP-P009-01 | P1-02/03/15: verify actual Sandbox/FinGoal products, schema, entitlements and rights using protected credentials only when required | Research attention, no fictional pass or automatic task-order stop |
| FOLLOWUP-P014-01 | Maintainer/security: runtime CVEs, operator profiles and broader exposure review | P0-14 stays accepted; no new scan claim |
| F16-01/02/05 | Integration/UI owner: fresh setup, full populated demo journey and hosted tenant-switch TypeError | Do not substitute component tests for current browser evidence |
| AUDIT-P101-01 | P1-14/19/20: ownership-only cash grouping and freshness are insufficient for per-business decision calculations | Explicit limited reuse, no new advice/calculation implemented |
| AUDIT-P101-02 | P1-10/18: implement financial webhook inbox/outbox rather than assuming worker demo tables provide it | Concrete missing capability, independent client audit can proceed |
| P1-DEC-02/03/04/06/07/08 | Affected provider/privacy/product/architecture/operator owners: review mapping, lifecycle, precedence, numbering, capacity and Phase 2 boundary | Decisions before affected implementation; no new credentials needed for P1-01 |
| Operator CRLF check | Developer tooling owner: preserve LF in generated clients or propose portable comparison separately | Actual Windows failure disclosed; native check verifies authoritative contract |

Next proposed task is P1-02 Sandbox setup/entitlement verification, followed by
P1-03 typed client. Reuse existing protected local Sandbox storage if available;
do not request secret values in chat. No subsequent task is started by this report.

## Documentation impact and rolling-wave assessment

| Trigger | Documents / action | Status |
|---|---|---|
| Explicit acceptance and continuation | P0-16 acceptance/report/manifest/public metadata; snapshot count assertions | Recorded independently in 1bf01a9 |
| Changed phase baseline | Phase 1 reconciliation/README/spec/task/traceability/planning-history notice | Refreshed for review; no self-approval of full pack |
| Real missing/limited interfaces | New extension map and P1-01 fingerprint/report; prior handoff clarification | Created; no speculative empty modules/ADRs |
| Roadmap/current authorization | ROADMAP and effective coordination decision add current P1-01 scope | Updated; retain accepted residual issues |
| Stale FinGoal task status | Provider note receives current acceptance amendment | Existing capability evidence preserved |

Phase 0 accepted 15/16 (93.75%). Phase 1 has no accepted implementation task;
the 26-task pack/optional CSV denominator remains a review proposal. Approval of
P1-01 would accept this audit, not establish provider readiness. No new 50%/75%
threshold is claimed for Phase 1. Existing Phase 2 and Phase 3 provisional specs
were inspected: source revisions, currency, coverage/readiness/events and business
disclosure contracts must be reconciled after actual Phase 1 changes. PLAN-02-001,
PLAN-03-001 and P1-DEC-08 remain concrete planning attention, not a block to P1-01.
The later pack proposals are reused without regenerating speculative documents.

## Final checkpoint and review outcome

P1-01 deliverables/checks are ready for independent review. Runtime/API/client and
all eleven applied migrations remain unchanged against the accepted handoff
source; no new financial/provider capability is asserted. P0-16 acceptance is
recorded independently. All actual failed/missing browser, scan and provider
experiments remain disclosed with owning follow-ups. This task stops at review;
P1-02 is a handoff recommendation, not a task started in the same run.
