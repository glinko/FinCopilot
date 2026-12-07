# P1-16 — Internal Financial Taxonomy

Status: in_progress. Continuation after maintainer acceptance of P1-15 at1774b74.
Base1774b74, branchcodex/p1-16-financial-taxonomy; exactly one implementation task.
No subagents, push, merge to main, Actions, deployment or provider activation.

## Audit, selection and baseline

Verified approved Phase1 execution/CR-0001 closure and accepted P1-08/09/15
interfaces. Reuse exact immutable bank facts, separate classification/allocations,
fixed Owner/tenant/consent writers, canonical identity and source-version guards,
and P1-15 immutable enrichment observations. Current runtime8e9ca1c/schema0022 is
separate from accepted P1-15 source/schema0023. All23 predecessor migrations stay
immutable; append0024 only. Existing two transfer artifacts are preserved.

Windows baseline: `.venv/Scripts/python.exe -m pytest -q
tests/backend/unit/test_enrichment.py tests/backend/unit/test_financial_domain.py`:
exit0,63 passed. Prior accepted aggregate evidence568 units/97 web/357 actual
PG-worker cases is historical, not a new run. Real SQL validation will use the
existing isolated native harnesses, unchanged600/900s budgets and resource locks.

The maintainer answered the actual P1-DEC-04 choice: «Подтверждения защищены;
конфликт решает владелец». Provider data remains a suggestion; no automatic
manual overwrite or accountant-first rule. Record ADR-020. Accountant writer/
access remains unavailable; no new role or consent purpose is authorized.

## Corrections and relative priority

Reviewed supplied PLAN-P1-HISTORY-001 at its statedb106f1b baseline and current
source. Its HIST-01–07 are proposed sections/follow-ups, not new manifest tasks,
implementation approval or dependency edges. P1-15 already retains/reuses local
immutable observations and performs no direct FinGoal submission. P1-16 consumes
those records locally without network calls. Date-filter/change completeness,
call/cost baselines and bounded sweep remain provider/sync research; no guessed
filter or cadence. HIST-03 joins P1-19/20; HIST-05/06 join P1-21/25; HIST-07 joins
P1-22. Storage/key/retention/deletion proof is higher priority before real data,
not a reason to stop this independent synthetic task. No more urgent eligible
task was found under current Sandbox-only scope. Existing security/hosted-CI
follow-ups remain visible, with no waived tests or lowered scanner thresholds.

| Supplied correction | Current assessment and handoff |
|---|---|
| HIST-01 provider date/range/change contract | Proposed provider-owner research; verify pagination, changed/removed semantics and rights before optimizing requests |
| HIST-02 bounded changed-range sync | Proposed after HIST-01 evidence; retain reconciliation fallback, never infer deletion from an incomplete snapshot or invent a cadence |
| HIST-03 database-first history/freshness | P1-19/20 handoff; categories already use local stored observations, no network on read |
| HIST-04 reuse paid enrichment | P1-15/19/22 handoff; reading existing selected fields differs from new direct paid submission; P1-16 adds none |
| HIST-05 storage/TLS/keys/restore | P1-21/25 documentary/readiness priority before real data; no new infrastructure authority |
| HIST-06 retention/export/erasure/restore suppression | P1-21 priority before real data; category derivatives explicitly included, no premature deletion promise |
| HIST-07 call/budget/cost baseline | Proposed provider/P1-22 research before expanded usage; no paid experiment or new timer authorized |

## Implementation plan and compatibility

Versioned stable hierarchical category catalogue and exact, source/schema-scoped
mapping releases; unknown fallback with preserved raw labels/provenance. Derive
effective category from existing local observations, independently of purpose,
economic type, allocations and tax state. Late/tied/multi-source ambiguity is
explicit, not an invented precedence/confidence. Manual category-only decisions
have their own source/version CAS/history: never reconfirm other dimensions by
copying them to a new source revision. Legacy confirmed choices stay protected;
owner resolves conflicts explicitly. Preserve source corrections for re-review.

Maintain FINANCIAL_TAXONOMY, provider/storage/domain/security/lifecycle handoffs,
traceability and planning register. PLAN-02-001/03-001 remain: analytics consumes
qualified categories/currencies/coverage; category is not business purpose or tax
deductibility. Fifteen closed steps; no numerical denominator/phase acceptance.

## Validation and closure

Financial implementationfdb814b adds a pure39-code catalogue/projection, internal
taxonomy service and additivep116_0024. Four private forced-RLS tables retain exact
mapping releases and category-only decisions. Fixed functions use Owner/tenant/
consent/source checks and CAS/idempotency. Reconciliation preserves manual category
decisions on would-be shadows. No HTTP/OpenAPI/UI/worker/acquisition surface changes.

Native Python quality at6b9236b: `scripts/ci-check.py python`, exit0,585 unit cases,
zero omissions; format107 checked/108 unchanged debt, mypy and repository/infra
checks pass. Windows selected taxonomy/evidence regressions:27 tests plus12
subtests, exit0. Repository syntax/hygiene:641 text files, exit0/no findings;
this is hygiene, not a security certification.

First native backend candidatefdb814b failed during migration compilation:
PL/pgSQL's IF/CASE parsing required parentheses around the schema CASE expression.
Fixed in6b9236bb5921a27f3767e7a806d810a82f3b29f3 without changing checks or scope.
A local commit initially lacked identity and therefore did not advance the bundle;
the second dispatch ran the same oldfdb814b and failed identically. This duplicate
is not a new-source check. The corrected dispatch explicitly verified6b9236b;
actual PostgreSQL, clean/recovery and full broker checks remain pending.

Candidate6b9236b then compiled SQL but correctly failed PostgreSQL DDL ordering:
seed insertion queued deferred self-FK events, so later ALTER TABLE RLS was denied
as ObjectInUse. Fix8fb771d seeds after security DDL; constraints/RLS stay intact.
The failure is retained, not counted as a passing integration result. Corrected
native quality/backend/workers dispatch is bound to8fb771d.

At8fb771d the repeated native quality exits0 again:585 units/zero omissions and
the unchanged lint/type/repository/format gates. Windows
`scripts/export-openapi.py --check` exits0; actual public schema is unchanged.
`git diff1774b74` confirms existing finance/app/client, lockfile and runtime base
image paths are unchanged. Final PG/worker and committed progress checks remain
pending; the implemented precedence decision is already supplied by the maintainer.

Documentation created: FINANCIAL_TAXONOMY and accepted ADR-020. Updated domain,
provider storage/FinGoal handoff, access/classification/consent/retention/threat,
phase precedence amendment/reconciliation and traceability. ROADMAP registers
PLAN-P1-HISTORY-001 with owner/revisit conditions; supplied proposed plan and two
unrelated transfer artifacts remain unmodified/untracked. No plan section becomes
a new task, hard dependency or numerical denominator. No completion or new vendor
verification claimed while required native checks are pending.

## Corrected native checkpoint —8fb771d

`python3 scripts/verify-backend.py --isolated-only` current profile:303 passed,
70 exactly enumerated broker omissions,375.93s; evidence validator verifies373
collected cases. All15 new taxonomy cases pass against restricted PostgreSQL,
including actual concurrent Owner CAS/replay, wrong Owner/tenant/revoked consent,
direct table denial, exact mapping revisions/retraction, late observations,
101 newer pending observations, manual conflict/Owner correction, source re-review
and scoped synthetic reset. Clean profile:1 pass,1.90s,zero omissions. Recovery,
protected restore and the full373-case broker run remain pending; no task closure.

Backend harness subsequently exits0: recovery1/zero omissions,1.19s; protected
pg_dump/restore at0006 upgrades/idempotently reachesp116_0024 with owner/ACL,
stable IDs/history/nulls/exact currency totals and runtime RLS intact. Owned
database-loss probe returns sanitized readiness503/liveness200. Its nonce-owned
resources were removed; live application services untouched. Full broker profile
is now running at the same8fb771d; no source checkout/change between stages.

## Final source verification and delegated closure

Full worker harness exits0 at `8fb771d1f930bfefcaf867b1df7e0c10e7aed698`:
373 passed in647.35s, zero omissions/xfails/substitutions. Installed API taxonomy,
financial-domain taxonomy, source/provider/worker/telemetry hashes match that
checkout. The new reconciliation case confirms that a shadow's protected category
cannot be silently hidden by duplicate confirmation. Only nonce-owned verification
resources were removed. Original backend600s/worker900s budgets and assertions
remain unchanged; no GitHub Actions run or lowered security threshold.

| Command / environment | Source | Actual result |
|---|---|---|
| `.venv/bin/python scripts/ci-check.py python`, existing native Linux checkout |8fb771d|exit0;585 units,zero omissions; ruff/format/mypy111/repository/infrastructure gates pass;108 unchanged debt files|
| `python3 scripts/verify-backend.py --isolated-only`, isolated PostgreSQL/Redis |8fb771d|exit0;303 current pass/70 exact broker omissions,375.93s; clean1/recovery1,zero omissions; protected0006→0024 upgrade/idempotence/owner/ACL/data/RLS and readiness503/liveness200 pass|
| `python3 scripts/verify-workers.py`, isolated PostgreSQL/Redis/RabbitMQ |8fb771d|exit0;373/373,647.35s,zero omissions; installed source matches|
| `.venv/Scripts/python.exe -m pytest tests/repository/test_ci_pytest_evidence.py tests/backend/unit/test_taxonomy.py -q`, Windows |8fb771d source|exit0;27 tests/12 subtests|
| `.venv/Scripts/python.exe scripts/export-openapi.py --check`, Windows |8fb771d|exit0;actual public schema unchanged|
| Unchanged native secret scanner/canary plus redacted Gitleaks `git --log-opts=eef4c36..HEAD`, protected report |8fb771d|exit0;zero delta findings;known historical/main CI follow-ups remain|

Acceptance mapping:

- P1-16-TEST-001 / F1-021/022: unknown exact labels preserve raw evidence and
  Uncategorized; source/schema/route/latest usable observations and mapped
  suggestions retain provenance, late/tied/multi-source/overflow uncertainty.
  Local projection/read never contacts a provider. No extra paid acquisition.
- P1-16-TEST-002 / F1-022/025: immutable replacement/retraction mapping releases,
  source-versioned manual history, same-key replay/competing CAS, protected legacy
  user/accountant labels, explicit Owner conflict correction and source re-review
  pass. Category-only correction leaves purpose/economic/tax/allocation and bank
  facts unchanged. Protected decisions cannot disappear through reconciliation.
- P1-16-TEST-003: actual non-bypass Owner/tenant/revoked-consent/direct-table
  negatives and invalid fixed-function payloads fail atomically. Authorized owned
  synthetic reset removes only its derivatives; unrelated ledger records remain.
- Additive0024 clean/recovery path verified;23 predecessor migrations unchanged.
  Pin0024 on closure, preserve all original format-debt mappings. No API/client,
  runtime image, lockfile or worker activation change; source modules remain exactly
  the tested8fb771d in later documentation/metadata commits.

Documentation impact is resolved by the catalogue/precedence/domain/provider and
security/lifecycle records listed above. Rollback: revert callers or forward-fix
additively; no destructive downgrade or deleting decisions to allow a merge.
New nullable/provenance defaults are not invented. Export/erase/restore suppression
for all category derivatives stays assigned to P1-21 before real-data use. Legacy
free-text confirmations retain their text without guessed stable IDs. Upstream
causal alignment remains unknown; categories do not grant disclosure or tax rights.

Closure mode: `implementer_verified`, under STEP_ACCEPTANCE_POLICY.md, with actual
maintainer ADR-020 choice resolved and no remaining plan question/deviation. This
is an ordinary verified step, not independent phase acceptance or a human review
claim. Sixteen Phase1 steps completed; no mandatory denominator/percentage. P1-17
remains pending for a fresh continuation; P1-26 retains independent phase review.
PLAN-02-001/03-001 and PLAN-P1-HISTORY-001 remain proposed, with scoped handoffs;
no missing optional future pack or accepted predecessor follow-up blocks this step.

Committed closure metadata/scanner/projection verification and authorized
progress-only publication follow. App remains8e9ca1c/p114_0022 review/synthetic;
no push/main merge, Actions, migration/deployment or new provider experiment.
Parallel UI_FOUNDATION/DESIGN_SYSTEM changes and the three pre-existing unrelated
untracked artifacts are preserved and excluded from this task's commits.

### Committed closure checks

At9e5a7d199f8878cfb98d44f16f084f7a35e108c6, native committed checks exit0:
106 format inputs/108 unchanged debt; all24 migration pins match actual normalized
bytes, original23 pins/debt mappings unchanged; scanner/canary unchanged, full
taskeef4c36..HEAD secret delta zero findings. Linux projection/publisher regressions
pass39 tests/12 subtests without omissions. Safe YAML/spec/report/path/DAG checks
confirm16 completed steps in each active phase, P1-17 pending and P1-26 independent.
Source directories/tests/harnesses/lockfiles are byte-identical to tested8fb771d.
Committed snapshot is Phase1/checkpointP1-16,26 visible/16 completed,null mandatory/
percentage; counting phases[0] and task visibility[0,1] remain unchanged. Windows
repository hygiene exits0,642 files/no findings; concurrent design work is excluded.

## Accepted planning-baseline integration and publication guard

The first metadata publication parsed the staged snapshot with the deployed API,
then stopped before writing: live sourceeb9d257 was not in this branch's ancestry.
No guard was disabled and no live progress/state was replaced. Read-only discovery
found the separate maintainer-authorized history-planning integration now on
main/origin/main at291fdfdef6643f6ba5b854ea160721ce204d3207. It already includes the
supplied unchanged plan, ten proposed task addenda, traceability/register and
publication receipts. P1-15 source is now on main, still not deployed.

Actual maintainer answer: «Да, локальное слияние и обновление /roadmap» authorizes
only local feature-branch baseline integration and progress-only publication,
without push/main mutation/application deployment. Created isolated worktree
`C:/Users/admin/.codex/worktrees/p116-history-integration/FinCopilot`, branch
`codex/p1-16-history-integration`, from verified65af0dd. Merged accepted main291fdfd;
four documentation/curation conflicts retain both P1-16 closure/ADR-020 and all
HIST-01–07 proposals/addenda. Counting phases[0], visibility[0,1],16 completions,
unknown denominator and independent P1-26 remain. No new task/edge/policy.

`git diff8fb771d -- apps packages tests scripts infrastructure compose.yaml
uv.lock pyproject.toml` is empty after integration: financial code, migrations,
test source, installed modules and harness inputs remain fully tested8fb771d.
Main/origin/main remain291fdfd. Original working tree/branch and all concurrent
design/transfer/plan artifacts remain untouched. Latest committed projection,
scanner and source comparison are repeated on the merged baseline before metadata
publication; original failed ancestry check remains evidence, not a success.

### Merged verification and actual publication receipt

At6c8f192710a6dc1243cdc54da6edba611017d5da, final native source/metadata checks
exit0: financial/test/harness bytes equal8fb771d; main291fdfd is an ancestor;
all ten existing proposed task limitations and the unchanged source plan survive.
106 format inputs/108 unchanged debt,24 actual migration pins, unchanged scanner/
canary and taskeef4c36..HEAD zero secret findings pass. Committed Linux projection/
publisher cases pass39 tests/12 subtests,zero omissions. YAML/paths/DAG/phase gate
and16 completed/26 visible/null denominator checks pass. Isolated merged repository
syntax/hygiene passes641 files,no findings. These are not new financial-suite runs;
the exact executable inputs retain585-unit/373-PG-worker verification above.

Actual progress-only publication2026-12-07T17:01:34.068554Z:
source6c8f192710a6dc1243cdc54da6edba611017d5da, previouseb9d257. The actual deployed
API parsed staged bytes and read Phase1/checkpointP1-16,26 visible/16 completed,
stale=false and no percentage. All HIST proposals remain visible. Canonical
HTTPS/roadmap/200 with normal TLS verification. Existing operation→sync locks,
protected prior-pair archive, atomic replacement and rollback were retained.
Exact six service IDs/images/start times and release/deployment marker hashes
are unchanged. Runtime remains8e9ca1c/p114_0022 review/synthetic; no financial DB
read/write, migration, app restart, worker/provider activation or schedule change.

Protected recovery pair/minimal receipt:
`deployment-records/p116-6c8f1927-publication/`. Application_deployed=false.
Final handoff is the clean isolated `codex/p1-16-history-integration` branch/worktree
above; continue from this integrated baseline, not the older original checkout.
The original checkout stays on65af0dd with parallel design edits and untracked
artifacts intact. Main/origin/main still291fdfd. No push, main merge, Actions or
application deployment was performed. Exactly P1-16 is completed; P1-17 pending.
