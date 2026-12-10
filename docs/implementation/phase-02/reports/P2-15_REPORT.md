# P2-15 — Analytics API and typed frontend contracts

Status: **completed — implementer_verified** under STEP_ACCEPTANCE_POLICY.md.
Implemented and fully tested source `0c3dbc0525680d873a1645d0922c45b90f703cd2`; no unresolved decision
remains for this approved Sandbox step. Phase2 acceptance remains independent.
Selected by the maintainer's continuation with parallel
development. Branch `codex/p2-15-analytics-api`, worktree `p215-integration/FinCopilot`,
base `c7acfbe8803e706dfaaa00d450dc7b3e14ed4b25`; initial status clean. Original
`C:/Users/admin/FinCopilot` dirty checkout is preserved. No publication is authorized
by this task invocation.

## Audit and implementation plan

Reuse current Owner selection, producer, readiness and evidence functions, and the
separate ADR-021/022 recipient projection. Adapt them through closed HTTP DTOs and
the existing cookie BFF tenant/session-generation/CSRF transaction. The unapproved
API-EXT-01 external-app/Bearer/CORS proposal remains separate. Exact string Money,
currency groups, source dates, current authorization and revision checks persist.
The HTTP caller cannot establish freshness policy, readiness, evaluation time or
trusted reporting calendar. Read POST operations do not persist producer refreshes.

Parallel ownership: contracts agent owns explicit DTOs and serialization tests;
recipient agent owns recipient routes/tests; API test agent owns Owner HTTP tests;
integrator owns Owner routes, app wiring, generated contracts and documentation.
Separate task worktrees share base c7acfbe; file integration is serialized.

**Actual missing interface:** ADR-027's amended staff slice requires persisted
customer-owned agreement/version/digest, source human-review rights, specialist
delegation/current generations, session assurance and minimized audit. Current
financial processing consent and tenant_admin metadata privileges do not provide
these rights. P2-38/P2-31/P2-41 own the missing authority/writer interfaces. No Owner
impersonation, broadened Owner RLS or deny-only placeholder will claim TAA completion.
A bounded prerequisite coordination question is pending; independent transport work
continues. This is a technical gap, not a prerequisite-status dispatch restriction.

No producer semantics, existing migrations or source data need changing for the
Owner/recipient transport. Rollback removes the new routes/client contracts; there
is no persisted transport state to erase. Any later authorized authority schema
requires its own versioned migration and actual database recovery evidence.

## Baseline and verification

Actual Windows baseline using the existing Python virtualenv, with PYTHONPATH set
to this worktree's `apps/api/src` and `packages/financial-domain/src`:

`python -m pytest tests/backend/unit/test_analytics_scope_contracts.py tests/backend/unit/test_contracts.py tests/backend/unit/test_balance_analytics_invariants.py tests/backend/unit/test_spending_analytics_invariants.py -q`

Exit 0: **99 passed / 9.13s** at clean c7acfbe. This is unit evidence only.
Earlier native producer results are preserved in P2-12/P2-14 reports and are not
relabeled as current HTTP/DB evidence. New implementation verification is pending.

## Documentation and downstream assessment

Root instructions, protocols, current phase pack, task specification, matrix,
ADR-027 and staff access plan inspected. Phase 2 has 14/52 listed closed steps;
approved mandatory percentage remains unset. No 50/75% planning milestone or phase
closure occurs. Broader Phase3 and load/1M work remain deferred by the maintainer.
P2-16/17/18/19/20 consumers must use these typed contracts and current scope proofs;
they cannot infer full staff support from Owner transport completion. Required
architecture/OpenAPI/client/progress updates and final criterion evidence follow
the implemented source. Task is not yet completed or accepted.

## Maintainer-authorized prerequisite coordination

The maintainer answered “Да, реализовать необходимые части параллельно” to the
bounded prerequisite question. Minimal P2-38 authority, P2-31 delegation and P2-41
customer-owned agreement writers are now included, with separate partial reports;
none of those complete steps is accepted or closed here. The initial interface
gap above is preserved as audit history, not an unresolved request for repeated
product authorization. Actual implementation/verification still must satisfy it.

Owner transport now also includes explicit planning proof preparation/writes,
occurrence settlement, calendar and liquidity reads, recurring refresh/review,
and insight refresh/dismiss/feedback. No read silently refreshes durable content.
All mutations require explicit true confirmation plus underlying CAS/request-ID/
current evidence checks. Server-only calendar/policy wiring stays explicit; absent
calendar yields unavailable calendar or qualified liquidity, never invented cash.

## Integration checkpoint af839c8 (native verification in progress)

Integrated Owner/recipient/lifecycle transport, generated OpenAPI/TypeScript and
staff kernel/routes at `af839c87abba33175ebffe970c7189500f2df576`. Parallel author
commits are imported by disjoint files; no unrelated branch merge, main mutation,
push or deployment was performed. Contract94dec96, recipient36622df, staffroute
86eb8be, staffkernel3f2e397 and test40d895e/32e0a2a/bd5e8e1 retain their source
history. Source0042 is new; all41 accepted predecessor migrations remain unchanged.

Actual local working-copy checks (Windows, pinned existing Python dependencies,
explicit current-worktree PYTHONPATH) passed152 HTTP/transport/API units /31.44s,
Mypy --platform linux187 sourcefiles, Ruff, OpenAPI generation/client generation
and TypeScript tsc. The precision contract rejects JS Number Money and caller
policy claims; refresh requires explicit confirmation. Repository hygiene syntax
passes1033 textfiles. Exact evidence inventory now adds46 actual collected API/staff
case identities to the existing203 task /315 worker inventories, requiring249 /
361 cases respectively. Collection is not a PostgreSQL execution result.

Repository unittest initially ran167 with2 errors and21 Windows omissions because
two format-control tests require this worktree's .venv executable. After linking
the existing pinned local virtualenv, its12 format-control cases pass /4.025s.
The native full repository gate remains required; Windows omissions are not passes.

Operational attempts preserve their actual outcome: first detached launcher had
a string-escaping SyntaxError before any test; sourceef56790 next attempt found
standard backend-lock busy and did not execute SQL. Sourceaf839c8 first diagnostic
acquired the lock but runner source validation hit PermissionError on a newly
checked-out test file: the operator had used private umask077 during Git checkout.
No pytest case or migration was executed by those attempts. The owned verification
checkout's tracked modes were restored from Git100644/100755 (no byte/hash change);
private logs stay077. Source-identical retry is queued/running under the standard
lock, with isolated nonce-owned resources and exact46-case validation. Nothing is
reported passed from these preflight failures. SQL timeouts/assertions unchanged.

The next source also adapts exactly three predecessor owned-DDL guards to0042:
staff authority/private privacy wrappers own none of0033/0036/0037's selected
functions/indexes. All unrelated function/ACL and nonempty data fingerprints remain
mandatory. Actual roundtrips still must execute in the full native gate.

## Staff scope and remaining phase work

Current Sandbox staff session assurance reuses actual validated browser identity,
selected tenant/generation and current role; it introduces no production assurance
claim. Source rights are explicit Mock/synthetic only, separate from agreement and
processing consent. Current generation roots prevent revoke/reactivation revival;
switched/merged source families are conservatively ineligible. Search cannot probe
ungranted merchant/label fields; balances require actual current source observation
inside the UTC selected period. Missing balances stay null.

P2-38/P2-31/P2-41 remain partial in_progress with separate reports. Their full
management/enrollment/UI work, specialist statistics producer(P2-34), external
app auth(API-EXT-01), production/provider human-review entitlement, load/1M and
broader Phase3 authoring are not implemented or claimed. The protected restore
quarantines staff authority unconditionally even at a matching external head;
new agreement state quarantined is a technical operator action, never a fabricated
customer withdrawal. Original customer recorded_at is preserved. Actual dump/
restore now captures real customer-owned agreement/source-right facts and tests
that restored rights cannot survive that required offline recovery procedure.

## First actual native SQL checkpoint

Exact clean source `af839c87abba33175ebffe970c7189500f2df576`, isolated native
PostgreSQL/unprivileged runner: **46 passed /82.31s**, exit0. The focused operator
used the unchanged nonce/ownership/cleanup backend harness, selected all46 new
registered API/staff identities and checked exact successful JUnit identities
with no skips. Source manifest hashes were checked inside the real runner. This
is an actual diagnostic subset, not a full-profile evidence receipt. Its private
status/log are `p215-focused-af839c8-r2-status.json` / `.log` in the existing
operator deployment-records directory; total elapsed324.9s includes isolated setup.

Those actual cases cover current BFF auth/CSRF/tenant/generation, Owner personal/
businessA/B, >2^53 Money/date/evidence, correction/revoke, all five analytics read
DTOs, plan prepare/write/replay/CAS, calendar absence and trusted clock, liquidity
74200 exact, explicit recurring/insight refresh, nonempty recurring/insight review/
feedback/current invalidation, recipient120+30=150 with exact eight fields and
immediate revoke, admin two customers/no self-grants, later-source coverage,
versioned own agreement, source rights, specialist ceilings, denied audit, actual
row-lock revocation races, namespace/member/consent reactivation and private ACLs.
No hosted provider, full external OIDC/browser or new deployment result is inferred.

Final source additionally includes unchanged-invariant owned DDL head0042 guards,
expanded real protected restore (including same-head fresh authority quarantine)
and current documentation. Full migration/recovery, native quality and361-case
worker regression are next; task remains in_progress until they pass.

## Full-gate attempt b784537 and corrective evidence

Sourceb784537 clean migration passes1/2.91s; protected real0006dump/restore upgrade
passes1/1.61s with exact IDs/history/nulls/currency/RLS/ACL fidelity. Privacy prepare
passes1/21.13s and actual suppress succeeds. Final verify fails with a genuine
FinancialConflict: the new same-head fixture assumed CAS0 after erasing only the
first workspace, but scoped cleanup correctly retains the second workspace's
quarantined agreement/source-right rows and increments their versions. The full
pipeline stops before quality/worker/scanner; those stages are not claimed run.

Correction preserves scoped records and strictCAS: expose self/currenttenant-only
GET/authority through the fixed staff_state function, assert quarantined retained
workspace state, then submit its actual revisions through the real customer writer.
No SQL backfill/reset/timeout increase is used. This also makes post-recovery own
agreement renewal usable by a real frontend. The allowed per-customer read audit
now persists the actual already-locked agreement revision, satisfying version
provenance; denied reads retain no invented authorized-object revision.

Local frontend regression passes134cases/22files,107.47s. Existing web TypeScript
passes with explicit current-worktree api-client path mapping, in addition to the
actual generated client tsc check. These tests do not replace native recovery.

## Final static review correction and freeze

Independent subagent review of747389e found comparison-only bounds still accepted
midnight datetime/epoch coercion although the declared API contract is date-only.
Reuse the same explicit date-only validator for TrendsRequest previous bounds
and optional InsightRefresh comparison bounds; None still means no comparison.
Actual HTTP negative tests deny both forms before any financial port is called.
Related local route/lifecycle units pass76/5.46s; Mypy187 and Ruff pass. OpenAPI
stays identical because its format already correctly declared date. This change
introduces no financial calculation, permission, source or retention policy.

The final native source also strengthens the existing admin-positive case with
actual >2^53 available-balance Money/freshness and a newer unknown observation
that must not fall back to an older known balance. Registered PG identities/counts
stay249 task /361 worker. These new assertions still require native execution.
Source747389e migration/protected restore now passes, native quality passes1557
units/100.06s, and361-case worker regression is running. Its receipts will retain
747389e; they will not be relabeled as the final date-validation revision. Final
source-bound checks remain pending; current task remains in_progress.

## Final closure — current verified revision

Closure mode: **implementer_verified**, policy STEP_ACCEPTANCE_POLICY.md and
maintainer's bounded prerequisite authorization above. Exact implemented/tested
source `0c3dbc0525680d873a1645d0922c45b90f703cd2`, branch
`codex/p2-15-analytics-api`. All earlier failures/operational attempts retain their
actual results above. Final metadata records this revision; it does not pretend
older receipts prove a different source. Static subagent contract/tests/final
reviews were separated from implementation and do not constitute phase acceptance.

Final native environment: existing approved Linux development VM, pinned Python3.12
workspace dependencies, explicit current-root PYTHONPATH, unprivileged source-checked
runner, nonce-owned isolated PostgreSQL/Redis/RabbitMQ resources. Verification root
`/srv/fincopilot/p215-final-verification` remains frozen at this source. Standard
backend verification lock serialized compact-VM work; SQL/task/retry timeouts and
scanner assertions/thresholds were not reduced or increased. Load profiles remain off.

| Actual final command / check | Exit | Actual result |
|---|---|---|
| `python scripts/verify-backend.py --isolated-only --migration-checks --evidence-dir <private>` |0|Clean1/3.08s; real0006 pg_dump/restore→0042 upgrade/idempotence1/1.50s; exact IDs/history/nulls/currency/RLS/ACL preserved |
| Same protected privacyrestore harness |0|Prepare1/20.34s; actual suppress+verify pass, staff snapshots restored then quarantined; fresh retained-workspace CAS renewal and matching-head quarantine pass; stopped DB readiness503/liveness200 |
| `python scripts/ci-check.py python` |0|1566units/98.71s, zero pytest omissions;187mypy sourcefiles; Ruff/format;167repository cases(1 existing Windows-only omission),22bootstrap,26infrastructure |
| `python scripts/verify-workers.py --task-checks --evidence-dir <private>` |0|361 real restricted PG/RabbitMQ cases/872.26s, zero failures/errors/skips; all46 new API/staff identities plus predecessor tests and3 exact owned-DDL roundtrips |
| `python scripts/export-openapi.py --check` |0|Actual backend schema matches |
| Generated TypeScript `generate.mjs --check`, api-client `tsc --noEmit` and web `tsc` with current-worktree client path |0|Current typed client/web compatibility; no JS Number Money accepted |
| Frontend `vitest run --root apps/web` |0|134cases/22files; unchanged frontend runtime, current API-client types checked separately |
| Pinned scanner self-test and redacted Git48aabe4..this source |0|Public-hash/adjacent-key/canary controls pass; zero Git secret findings. This is not a new runtime image/CVE certification |

All5 retained sanitized XML/receipt pairs were actually revalidated with
`verify_saved(root,directory,profile)` against this frozen source BEFORE metadata
closure: source/tree/validator/XML/identities/counters agree, diagnostics_retained=false.
Profiles: unit1566; backend-clean1; backend-recovery1; backend-privacy-restore1;
workers-task-checks361, all skipped0. Private custody under the existing operator
`deployment-records`: `p215-{unit,migration,worker}-evidence-0c3dbc0`; full status/log
`p215-full-0c3dbc0-status.json` / `.log`. Original0c3dbc0 verification checkout is
not changed to the metadata commit. Actual initial0c queue/total elapsed2035.04s
includes waiting for the previous owned source; it is not a load benchmark.

### Required criterion evidence

- F2-001/002/023/047: current source-selected personal/businessA/B/currency groups,
  distinct scope/evidence keys and real producer/isolation negatives in the full
  profile. No cross-currency total or scope-derived access grant.
- F2-026/API-01: source dates stay date-only; query and both comparison interfaces
  reject epoch/datetime coercion before financial reads. Bounded pages/search,
  invalid inputs, actual plan/series/insight CAS conflicts and request replay pass.
- F2-048/050/052: current source/grant revoke denies old evidence; errors/unavailable
  remain qualified/error/null, never fake zero; actual >2^53 transaction and staff
  available-balance Money stay strings. A newer unknown balance does not reuse an
  older known observation; original bank facts remain unchanged by user reviews.
- RECIP-01/02: actual selected grants120+30USD=150USD, canonical duplicate delivery
  counts once; existing current producer proof covers unproven-overlap withholding.
  HTTP summary/paging/resolve retain exactly8 fields and revoke immediately denies.
- TAA-01/02/03: administrator reads two actual eligible customers without self-grants;
  later sources require explicit coverage and separate rights. Cross-tenant/legacy/
  missing/withdrawn/forged bounds deny; account reviewer/transaction analyst scopes
  intersect fields/accounts/customer/period. Statistics-only identified reads deny;
  actual protected statistics producer stays P2-34, not falsely claimed here.
- TAA-04 read prerequisite: real customer-owned document/version/digest accept/
  refuse/withdraw, no admin-for-customer or legacy backfill; self/current-tenant
  authority getter supplies actual CAS revisions. Full P2-41 enrollment/UI remains open.
- TAA-05/06: actual row-lock revoke races, namespace/member/financial-consent
  reactivation no-revival, private operator restore quarantine and source/Owner/
  recipient boundaries pass. Staff read does not authorize bank/source management,
  classification/allocation mutation, export, AI, erasure or platform-global access.
- TAA-07: minimized per-customer allowed read/delegation audit with actual agreement
  revision; bounded own audit transparency, denied audit after rollback in a fresh
  current browser transaction, no probed IDs/financial payload/token disclosure.

### Documentation, migration and handoff

Updated API/OpenAPI/generated client, current producer contract links, recovery
runbook, reports, manifest, public progress acceptance/checkpoint and current
README/ROADMAP/phase pointers together. New0042 is sealed in the formatting
control's immutable-migration map only after successful native verification;
all41 predecessor hashes and format-debt exemptions stay unchanged. Supported
rollback remains forward repair or protected restore, without dropping consent/
audit history. Actual review runtime, identity/provider setup and main stay unchanged.

Phase2 now has15/52 listed closed steps,34pending and3partial in_progress. Mandatory
percentage remains unapproved/null; no planning threshold or phase closure is inferred.
The next continuation can select P2-16 Today dashboards, reuse source-qualified
metrics and preserve missing-policy/calendar/coverage/error states. It must not
invent operational policy defaults or household sharing. P2-31/P2-38/P2-41 keep
separate partial reports and remaining management/enrollment/UI work. No further
step, push, main merge, hosted Actions or application rollout is performed here.

### Metadata closure checks

Local current metadata hygiene/OpenAPI/control checks pass; actual snapshot parser
returns Phase2/P2-15,15completed/34pending/3in_progress, mandatory/progress null.
The29-case Windows progress run has28passed and1 fcntl-unavailable failure; this
POSIX-only synchronization check will be run natively on the metadata-only source,
not skipped or relabeled passed. Current12 format-control tests pass. Product
apps/packages/scripts/tests/workers/infrastructure remain byte-identical to0c3dbc0;
metadata-only native validation and redacted final delta scan follow separately.

Metadata revision `c0a1c36059d4cd3cb719057290c678b2c4c097f7` is natively verified
in a separate metadata checkout:29progress cases/31.83s pass;167repository cases/
16.325s pass(1 existing Windows-only omission);282current Python files format-
checked with42sealed migrations, hygiene/OpenAPI and redacted0c3dbc0..metadata Git
scanner all exit0. `git diff --quiet 0c3dbc0 HEAD -- apps packages scripts tests
workers infrastructure uv.lock pnpm-lock.yaml` passes on both control and native
hosts. The Windows fcntl case is therefore resolved by actual native execution,
not omission. This final receipt paragraph changes documentation only; the fully
tested product source and frozen5receipt custody remain unchanged.
