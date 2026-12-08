# P1-23 — Manual Accounts and CSV Import

## Status and assignment

Status: in_progress. No closure or native verification claimed.
Base: 9e386715177c55a8098488ca23fecce5e6065dee, merged accepted P1-21/22/24 and
current planning. Branch codex/p1-23-manual-csv; new isolated p123-manual worktree.
The maintainer explicitly selected this optional step alongside P1-25; root
assigned the bounded synthetic implementation. Original dirty checkout untouched.

## Audit and compatibility

Read actual AGENTS0.5/effective continuation and step policies, execution,
documentation/planning protocols, Phase1 §1.26 and the P1-23 spec, phase pack,
current accepted reports/ADRs014/016/021/022/023 and source/finance/privacy/worker
seams. Manual sources are approved Phase1 optional scope, now explicitly selected.
No new role, provider agreement, production permission, external call, retention
period or administrative financial bypass is introduced.

Reuse canonical exact-money accounts/transactions/source versions, current BFF
and selected tenant/workspace, source Owner and financial_data consent, events,
classification/allocation/reconciliation, P1-21 export/erasure and independent
restored-backup suppression. Compatible adaptation is needed because persisted
and typed account sources only permit mock/quiltt. A local manual source must not
be falsely labeled Mock or acquire an external Profile/token. Immutable0030 and
other applied migration bodies remain unchanged; additive0032 is coordinator-reserved.

## Baseline and local evidence

Owned-source import prefix avoids the original checkout's editable install:
`C:/Users/admin/FinCopilot/.venv/Scripts/python.exe` with apps/api/src and
packages/financial-domain/src first on sys.path. Baseline financial-domain,
provider-namespace and privacy unit modules:70 passed/3.15s, exit0.
Initial parser/router unit module:13 passed/3.86s, exit0. Initial mypy found two
new typing defects (currency narrowing and APIRoute Coroutine signature); fixed.
Full platform-linux mypy now passes142 source modules, exit0. Ruff check/format
and diff checks pass for the candidate. Native SQL/API/worker/privacy tests are
implemented but have not run; local units are not their substitute.

## Scope and plan

- Manual accounts have explicit manual provenance in the canonical source model.
  Only the current Owner with existing source consent can create/import.
- CSV stays bounded in request/browser memory:128KiB UTF-8,100 records,20 columns,
  strict header/mapping, chosen date/decimal/sign convention, exact USD/EUR minor
  units, no guessing/rounding/thousands separators or currency conversion.
- Preview never writes financial rows. It returns closed row issues, normalized
  source presentation and uncertain duplicate warnings for explicit confirmation.
- Stable source IDs are stored only as per-account hashes; same source/facts are
  idempotent, changed facts under that ID are rejected for review. Without stable
  IDs, request+row identities preserve genuine identical purchases; candidate
  duplicates are never silently merged or deleted.
- Confirmation rechecks current source/consent/candidates and the preview digest;
  per-account/reconciliation locks protect atomic import/idempotency. Original
  provider accounts/facts cannot pass the manual writer guard.
- Manual source versions remain visible to protected export with explicit
  manual_csv provenance. Scoped physical erasure first drains at most128 import
  receipts per verified worker step before account-parent removal. The one-per-
  transaction source reference follows the bounded canonical cascade. No raw CSV
  staging is stored; no unbounded receipt cascade is treated as a bounded erase.

## Coordination and pending work

Agent owns new manual_* modules/parser/router/contracts,0032, dedicated tests,
manual page/component/lib, small provider literal/lifecycle/nav adaptations and
P1-23 format/retention docs. Root owns app.py router registration, generated actual
OpenAPI/client, manifest/ROADMAP, native resources/SSH and final source evidence.
Endpoint handoff: fincopilot_api.manual_import_routes.router, /api/v1/manual;
POST /accounts, /csv/preview and /csv/confirm. Page /accounts/manual.
Frontend and format/privacy docs are implemented; final verification remains in
progress. No push, merge or deploy
is authorized to this agent; the accepted-base deployment stays separate.

## Documentation impact and rolling-wave planning

Required create/update: manual CSV format/limits/preview/duplicate/retry/retention
runbook, actual API/client, source provenance architecture, relevant privacy and
retention docs, this report and task spec. Root coordinates shared artifacts.
P1-25 must run against integrated final0032 rather than accepting a stale earlier
batch. Phase2/3/admin/end-user plans and accepted mockups on merged main are
planning/design input; no dashboard/admin track or phase execution is inferred.
Existing unknown mandatory denominator is preserved; optional task selection is
not permission to invent a percentage or accept Phase1. P1-26 remains independent.

## Pending acceptance evidence

Actual restricted PostgreSQL canonical/source/event/idempotency and concurrent
confirmation tests; BFF tenant/consent/CSRF negatives; protected manual export and
physical erasure/restore compatibility; clean/upgrade migrations; web and real
browser verification; final combined regression and documentation remain pending.
The lack of native evidence is not a passing test or a completed step.

## Subsequent review corrections and actual local checks

Independent source review identified four concrete issues before native execution:
the generic account wrapper was still Mock-only; manual namespaces incorrectly
counted as external deletion obligations; repeated zero-new-row imports could
grow receipt cascades without a child bound; and source-ID values missed the
existing sensitive-number checks. Fixes9bbfac0/9c89d54 preserve the public Mock
fence, reuse only the narrow private insertion after current manual authority,
adapt the frozen privacy request/replay predicates in0032 only, drain at most128
scoped receipts under the verified privacy worker job, and reject forbidden source
IDs before hashing.0030 and the other applied migration bodies are unchanged.

New tests use a finite300-receipt maintenance fixture to verify exactly128 removals
in one real worker step, then full erasure and other-workspace preservation. This
does not claim300 actual HTTP imports ran. Concurrent same-request confirmations
must return one receipt/two canonical transactions. Real app connections also test
tenant-admin and actual second-tenant denial, provider-account exclusion and revoke.

The first local PG collection failed because lifecycle_control is a global
conftest fixture, not an importable symbol in test_privacy_lifecycle; removed that
invalid import. Corrected --collect-only executes successfully:7 identities,
0.80s, exit0. This is collection, not a PostgreSQL pass.

| Check / actual command | Result | Boundary |
|---|---|---|
| Owned-source pytest tests/backend/unit/test_manual_csv.py |17 passed/4.46s, exit0 | Parser, exact >2^53 money, signs/dates/decimal, row/byte/header/formula/sensitive-ID limits, pre-decode stream cap and actual router schema |
| `python -m mypy --platform linux apps/api/src packages/financial-domain/src` |142 modules pass, exit0 | Full current owned source; no native runtime claim |
| Pinned pnpm web `vitest run tests/manual-import.test.tsx tests/financial-browser.test.tsx` |15 passed/17.99s, exit0 | Six manual UI cases plus nine financial-browser regressions |
| Pinned pnpm web `typecheck` |pass, exit0 | Uses coordinator-generated actual API/client copied for validation only |
| Pinned web ESLint for new component/lib/page/test |pass, exit0 | Earlier ref-cleanup warning fixed; no warning suppression |
| Owned-source combined parser/domain/namespace/privacy pytest |87 passed/2.73s, exit0 | Final backend checkpoint including all17 new units |
| Pinned web `build` |pass, exit0 | Compiled17.2s, TypeScript24.5s,21 generated pages; /accounts/manual included |
| Final pinned manual UI module after callback cleanup |6 passed/8.81s, exit0 | Late response/scope reset and request-id reuse remain tested |

Toolchain: Node24.22.3 from codex-primary-runtime; pnpm10.34.9 exact pinned CLI
provided by root. An offline frozen/ignore-scripts install in this isolated
worktree reused459 packages with zero downloads; no global install or dependency
lock change. Root-owned generated OpenAPI/client remain excluded from agent commits.
Initial web typecheck found the generated optional default possible_duplicates;
the UI now safely handles its absence without asserting or weakening the server.

Root reports full Linux unit execution at9c94367 had809 passes and one failure:
the closed API inventory omitted the three new endpoints. Root updated the exact
set in3fe20ca and its targeted case passed; full combined rerun remains pending.
That failed run is not reported as all green, and this agent did not rerun it.

The UI resets on context change, displays server exact money, requires explicit
sign/mapping and duplicate review, retains the same request identity after an
ambiguous confirmation, and clears raw draft/file state on cancellation/success.
Account type is explicit; ownership/usage start unknown. No source editing, local
deletion shortcut, inferred balance, bank-history completeness or external service
is added. The [runbook](../../../development/MANUAL_CSV.md) records the current
scope/limits table and all retry/retention behavior. Relevant source architecture,
classification and retention documents are maintained within this task.

Frozen backend handoff7d9c641 includes minimal duplicate review metadata in the
private receipt: preview digest and acknowledged row numbers, with a boolean in
the Owner manual-version export. It adds no raw ID/CSV or recipient field. Native
execution is delegated to the coordinator; no further backend additions are made
after this freeze absent a concrete native defect. Seven exact collected PG case
identities were supplied for strict registration. UI/source docs form a separate
handoff so the accepted-base rollout never includes unfinished feature code.

Final local repository hygiene with syntax checking:766 text files scanned,
zero errors, exit0; git diff --check passes. This heuristic is not a security
certification. The Next build's generated next-env additions were removed after
validation; no generated Next/runtime/client artifacts are included in this UI
commit. No dependency locks, root application registration, manifest, roadmap,
infrastructure, deployment or live/provider configuration are changed by it.

## First native focused failure — explicit namespace identity

Root reports focused candidate b552 stops on its first case after7.84s with a
NotNullViolation in app.manual_account_create, line5. Applied p0cr_0007 declares
provider_namespaces.id without a default, unlike connections. The new0032 manual
namespace INSERT incorrectly omitted that identity. Supply gen_random_uuid()
explicitly while retaining the same tenant/provider/environment/configuration
uniqueness and ON CONFLICT semantics. No permission, provider writer, financial
fact, timeout or applied predecessor is changed. Native schema cleanup and the
installed source audit passed according to root. The failed candidate remains a
failure; a new native execution is required. Root's parser fixes remain separate.
