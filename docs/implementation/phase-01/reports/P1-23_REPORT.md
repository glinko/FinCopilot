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
  manual_csv provenance. Scoped physical erasure cascades import receipts/row
  references with the canonical account/transaction; no raw CSV staging is stored.

## Coordination and pending work

Agent owns new manual_* modules/parser/router/contracts,0032, dedicated tests,
manual page/component/lib, small provider literal/lifecycle/nav adaptations and
P1-23 format/retention docs. Root owns app.py router registration, generated actual
OpenAPI/client, manifest/ROADMAP, native resources/SSH and final source evidence.
Endpoint handoff: fincopilot_api.manual_import_routes.router, /api/v1/manual;
POST /accounts, /csv/preview and /csv/confirm. Page /accounts/manual.
Frontend and full verification are still in progress. No push, merge or deploy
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
