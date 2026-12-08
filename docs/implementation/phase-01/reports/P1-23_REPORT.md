# P1-23 — Manual Accounts and CSV Import

## Status and assignment

Status: review. Implementation, unit/frontend/build, actual PG/broker and final-source
OIDC/preview/recovery checks pass. P1-25 load investigations remain a separate lane;
this report does not accept either task or Phase1. See exact source boundaries and
historical failures below. Current integration: codex/p1-23-25-integration.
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


## Root integration checkpoint — 2026-12-08

Maintainer accepted the preceding P1-21/22/24 batch; main4895818 was actually published review/synthetic at19:06:56Z, with its receipt on main1120246. P1-23/P1-25 are isolated in codex/p1-23-25-integration, not published or accepted by that operation. Preserve original dirty checkout. New plans/ADR-024 were retained; no Phase2 implementation or phase acceptance.

Root registered the actual manual router and regenerated/checks actual OpenAPI/TypeScript client. Closed API inventory initially caused fullLinux unit failure:809pass/1failure55.11s, solely the three newly approved manual routes missing from the exact expectedset. Updated the set, retaining exact equality; targeted1pass7.34s. Full final Linux rerun remains pending.

Root confirmed and fixed a parser privacy gap: prohibited SSN/full-number shaped values in ignored columns and the explicit Social Security Number label were accepted despite hashing the whole input. Known patterns now reject even in unselected columns; ordinary extra metadata and legitimate large exact amounts stay supported.22 parser/body units pass2.59s. Strict UTF-8 file decoding and8 upload/UI tests were delegated and integrated. Combined parser/load/matrix small tests41pass14.39s; Ruff0 and781-file hygiene pass.

Native source860d1e1c2c730572fbb3b88737674dcebb6501c9: `python3 scripts/verify-backend.py --isolated-only --task-checks` exits0,8realPGcases28.19s, exact identities/no skips. This executes all7 manual cases plus P1-25 two-erasure/old-authority quarantine negative. Actual clean-owned supported-upgrade schema0032, Owner/tenant/consent/regrant/CSRF, stable identities/exact large amounts/concurrentCAS, preview/duplicate confirmation, minimal provenance export,128-row receipt drain/other-workspace preservation all pass. Database-loss readiness503/liveness200 and cleanup pass. Root HEAD8df19d9 has identical API/domain/backendtests/fixtures/harness inputs; its only additional change is strict UTF-8 frontend handling.0032 remains unpinned pending full final regression.

Native preparation failure is retained: initial capacity source24dce4a stopped BEFORE pytest because operator Git checkout used umask077 and a new test source reached DockerCOPY as0600. No capacity result claimed; installed-source audit refused and ownedcleanup passed. Root staging now uses umask022 and restores only tracked source file modes644/755 from exact Git tree;467 files normalized, ignored private files unchanged. Sourcehash guards remain. The initial focusedb552 run then found actual namespace id NotNullViolation,1failure7.84s; explicitgen_random_uuid fix is in successful860 source.

Fresh signed APT update/exact companion simulation exits0; fresh test builda0de1cf exits0 after builder-only libc-dev-bin=u5 pin. This repairs accepted configuration buildability; runtime glibc upgrade/scanner debt remains separate. The subsequent focused verification builds the final installed source and confirms testsource hashes. Full native load/matrix/regression, clean/recovery/true privacy restore, real OIDC/browser and final format/secret checks are still pending; do not infer them from focused passes.


## Verified unit/frontend and source review checkpoint

At source8df19d9, final Linux units825/58.35s pass with strict evidence and zero skips. Full Windows web126tests/21files/110.41s pass on pinnedNode24.22.3/pnpm10.34.9; productionNextbuild passes (21routes, /accounts/manual present), web/clientTypeScript0errors, ESLint0errors/one unchanged legacywarning. Build-generated next-env additions were discarded back to their previously clean tracked content; no user edits were reverted.

A plain Windows mypy invocation reports26 Linux-OS attribute errors in5unchanged native modules; the correct nativeLinux run passes142sourcefiles, and actualOpenAPI equivalence passes. No assertions or typing checks were disabled. Independent source review of P1-23 atb273cfd found no further confirmed defect; this does not replace pending full PG/broker/golden/restore/OIDC checks or task/phase acceptance.

## 2026-12-08 — acquisition ACL regression checkpoint

Full isolated backend execution at8786566 stopped in the current profile:
144 passed,1 skipped,1 failed in115.03s, exit1. The failure occurred while
activating a synthetic dataset, before the reset assertion. Migration0032 had
replaced `lifecycle_require_acquisition(uuid)` without preserving its existing
`fincopilot_app` EXECUTE grant; the gateway mapped PostgreSQL42501 to
`ProviderError(disconnected)`. The correction restores only that protected
entrypoint grant. Its implementation predecessor remains private, and existing
Owner/consent/lifecycle checks and deadlines are unchanged.

The existing manual integration case now checks the actual restricted role,
wrapper/private ACLs, previous Mock acquisition, private-function denial and
foreign manual-source denial. No new test identities were substituted for the
full gates. Local34 manual/lifecycle units passed; native checks and full
regression atfc799d7 are in progress. This checkpoint is not completion or a
claim that the failed regression passed.

Subsequent actual current-profile execution atfc799d7:450 passed,81 explicitly
permitted broker-only skips in637.63s, exit0; strict validator accepted531
collected identities. The81 omissions still require the separate full worker
profile; they are not passing evidence. Clean/recovery/golden/privacy-restore and
full workers are still pending at this checkpoint.

Read-only source review found a separate UI race: a stale initial account-list
response could overwrite a newly created manual source/selection. UI commit
36cfc89 (integrated as63a158a) fences both late success and late failure using an
account-list revision, retaining existing context/abort checks. Both new tests
failed before the fix; the complete manual module then passed10/10. Exact final
UI inputs passed128 tests/21 files in114.71s with zero omissions, TypeScript and
production Next build including `/accounts/manual`, all exit0, pinned
Node24.22.3/pnpm10.34.9. API/native inputs are unchanged by this UI-only delta.

Known UI limitation: the account picker filters manual accounts from the first
100 scoped accounts. An existing manual source beyond that page is not shown
after reload; source facts/access are unaffected and a newly created source
remains visible. Follow up with bounded account-picker pagination; do not claim
unbounded inventory support from the current UI.

## Full backend recovery checkpoint — 2026-12-08

All five isolated backend profiles completed atfc799d7e807d11c1a032eb54c821fb0cf8ec3a3d:
current450 passed/81 permitted broker omissions in637.63s; golden1 passed/464.58s;
clean1/2.96s; recovery1/1.42s; privacy-restore1/4.78s. Strict evidence accepted each
profile. Actual protected pg_dump/restore from0006 upgraded/idempotently reached
0032 with owner/ACL fidelity, stable IDs/history/nulls/exact currency totals and
restricted runtime RLS. Genuine privacy restore passed suppression and verification;
stopped-test-DB readiness503/liveness200 passed. Only owned test resources were
removed. Full worker execution is now separate and pending.

All five sanitized XML/receipt pairs were independently revalidated against the
still-clean original native source before switching revisions. They remain in
`/srv/fincopilot/deployment-records/p125-evidence-fc799d7`; a separate private
validated-receipt summary was retained. Later UI/reference-load-only changes do
not relabel these files as a different execution revision. The final API/domain,
ordinary integration cases and full-backend/worker harness inputs are unchanged.

## Review handoff — 2026-12-08

P1-23 implementation is ready for review. The final API/domain/0032 body equals
the verifiedfc799d7 source; final UI36cfc89/63a158a is present in testedfb063a1.
Later changes are P1-25 test/diagnostic files and documentation. Exact evidence:

- Linux846 unit tests/57.39s, zero omissions, strict sanitized export:fb063a1.
- Full actual PG/RabbitMQ531 tests/1069.85s, zero omissions:fc799d7; all current
  profile broker omissions actually executed. Separate exact10k replay and
  clean/legacy-upgrade/genuine-privacy-restore profiles pass at the same source.
- Final scoped `verify-backend.py --isolated-only --task-checks`:
  8 tests/27.07s, zero omissions atfb063a1. Seven exercise manual source, BFF,
  replay/concurrency/permissions/export/erasure; the extra case retains the known
  repeated-erasure quarantine boundary. DB-down readiness503/liveness200 passes.
- Pinned Windows web128/21files/114.71s, including10 manual UI cases, TypeScript
  and production build:final UI36cfc89, integrated unchanged. Two stale-list
  tests reproduced failure before the focused UI fix.
- Actual final-source Keycloak OIDC/PKCE/registration, A/B tenant selection,
  session/CSRF/revocation, exact huge money/null balances, admin/foreign denial,
  forced reauthentication/one-use export and mobile privacy controls:exit0 atfb063a1.
  Separate tenant preview12 passed/1.1min, exit0. These are isolated synthetic
  resources, not the published review realm or a new production capability.
- Linux mypy142 files, actual OpenAPI comparison and repository160 checks
  pass atfb063a1 (one disclosed platform omission). New0032 fingerprint is
  registered; all31 predecessors remain immutable. Gitleaks history/canary
  checks pass with only reviewed exact historical false-positive exceptions.

No raw upload/filename or source ID is archived; manual facts stay distinct from
verified bank provenance, balances/history remain unknown, and recipient scope
does not expand. Existing first100-account picker and default-off privacy rollout
limits are explicit. No new CSV export, retention period, external provider call,
role or activation was introduced. App release4895818 remains review/synthetic;
this manual feature is not deployed. P1-23 remains `review`, not `completed`.

## Maintainer acceptance — 2026-12-08

Status: completed. Closure mode: maintainer_accepted. The maintainer explicitly
accepted P1-23 and P1-25 at source1ac0cfa7f7f51fcda3a6ac5d945008691470f25c,
with further load testing deferred on the current hardware, and authorized push,
main integration and publication to fincopilot.rootnode.cv as review/synthetic.
All earlier failures and source-bound evidence remain intact; API performance
is not reported passed, the1M aggregate is unexecuted, and no security/financial
assertion is waived. P1-26 phase review is separately assigned, not accepted.
