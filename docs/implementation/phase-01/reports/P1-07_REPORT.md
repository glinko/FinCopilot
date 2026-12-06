# P1-07 — Connection lifecycle

Status: completed. Closure mode: implementer_verified under
[STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md). Implemented/tested source:
7b9b2c4a674a43b28529a12607f1301b0fd08fb0; base fb1a0ca; branch codex/p1-07-lifecycle.
ADR-019 design was explicitly approved by the maintainer. Final required checks
and documents pass; no unresolved plan question or deviation remains. This is
not independent phase acceptance or a fabricated human acceptance of this step.
Continuation selects one Phase 1 task after completed P1-06. P1-04 prerequisite
is accepted at ee51f48; actual Profile/session, source/consent and scoped binding
interfaces inspected. CR-0001 remains closed. Two unrelated root transfer files
are preserved; no other worktree/run is resumed.

## Baseline and reconciliation

Reuse independent providers/Profile ports, immutable canonical/source IDs,
P1-06 binding/ref inventory, BFF/CSRF and existing PostgreSQL verification harness.
Missing: durable independent lifecycle dimensions, source acquisition gate,
out-of-order/generation-safe operation state, repair control/UI and cooldowns.
Existing Mock disconnect is process-local; Quiltt read client does not expose
mutation support. Unknown is not healthy; SYNCED alone proves no history/enrichment.

Windows baseline: `.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_provider_contract.py tests/backend/unit/test_provider_routing.py tests/backend/unit/test_profile_client.py`:
exit0, 55 passed. Existing VM resources and clean verification checkout inspected;
no live configuration, customer data or provider credential is read/changed.

## Plan and scope

1. Independent typed state machine and verified schema enum mapping; unknowns
   remain unknown, authorization/revocation wins over late success.
2. Append migration0017 with source-bound lifecycle/operation state, immutable
   event evidence, concurrency/revision/cooldown controls, non-bypass RLS/writers.
3. Wire gateway acquisition denial plus BFF lifecycle/UI, explicit local disconnect,
   server-verified Mock repair, truthful unsupported refresh and asynchronous states.
4. Actual unit/PG/security/clean/restore/browser checks, generated API client and
   lifecycle/error/security/retention/roadmap documentation. No package/base-image,
   infrastructure, scanner threshold, Actions, push, merge or deployment changes.

An actual boundary decision was raised in [ADR-019](../../../decisions/ADR-019-sandbox-repair-boundary.md):
existing populated-Profile browser repair extends the fresh-only P1-05 capability.
Maintainer approved: «Да, разрешаю этот ограниченный Sandbox repair». ADR-019 is
accepted for this bounded implementation; no deployment or live provider experiment
is implied. Completion route follows STEP_ACCEPTANCE_POLICY; routine verification
does not require a second approval of the same design.

## Planning and documentation

Seven prior Phase 1 steps are closed; no approved mandatory denominator/milestone
is inferred. Phase 2/3 drafts exist. Lifecycle/source generation, unavailable
coverage, immutable identity and explicit disconnect-versus-deletion affect P1-10,
11/12/14/19/21 and future analytics; record handoff without implementing them.
Maintain lifecycle runbook, source/gateway contracts, access/consent/threat/retention,
API/client, task/report/manifest and roadmap facts. Actual validation follows.

## Implementation and intermediate checks

Durable source control, independent dimensions, exact nine-enum mapping and
generation/revision checks are implemented with FORCE RLS and private predecessor
writer wrappers. Gateway/protected writers serialize applicable acquisition with
disconnect. Mock and bounded Quiltt repair reuse canonical IDs and consent;
populated Profile cancellation does not withdraw its entire context. Temporary
tokens reuse P1-05 issuance/escrow/crash cleanup, with fresh whole-inventory proof
on every repair launch/retry and post-callback. SDK has one active memory-only
launch. Unsupported refresh cannot advance freshness. No original bank facts or
financial calculations change.

Intermediate failures are retained rather than passing claims:

- d2f455c native isolated migration failed before tests: reserved SQL identifier
  authorization. Renamed the DB column source_authorization; public typed field
  stays authorization. Owned isolated resources were cleaned.
- 978af23 migration succeeded; 12 existing tests passed, then initial Sandbox
  setup failed with a closed ConnectorFailure. Investigating schema-only driver
  diagnostics without query parameters/tokens; existing assertions remain.
- 7c8c106 native Python formatter rejected one route dictionary; expanded it to
  the required format. No formatting baseline or immutable pin was weakened.
- Windows full mypy reports 13 pre-existing POSIX-only API errors in portal_storage,
  portal_scan and telemetry/server. Native Linux remains authoritative; no ignore
  was introduced. Changed route modules previously typechecked locally.

Windows web checks: lint exit0 (one existing review-profile.mjs unused-variable
warning); web/client typechecks exit0; full suite95 passed; generated client and
local OpenAPI agree; production webpack build exit0. Native/PG/browser final
evidence is still pending; step remains in_progress.
## Verification checkpoint dd4f224

7c8c106 isolated replay reached 44 passing cases (including initial Sandbox link)
and failed repair recovery: the cleanup predicate used browser-context-dependent
profile_scope_visible from an independent maintenance session. This revoked an
otherwise active repair session too early. Replaced that predicate with explicit
current tenant/member/Owner/Profile/config/scope/consent evidence, requiring no
browser context for cleanup classification. Original initial-link predicate stays
unchanged; temporary test-only diagnostic wrapper was removed. New regression
restarts the service and runs authenticated cleanup before repair completion.
The earlier initial-link 503 was not reproduced on that replay; no driver payload
or query parameters were printed to diagnose it.

Added an actual two-transaction first-disconnect/import race, plus exact proof,
cross-tenant/runtime-DML, old callback, original consent/config and remote-ID
replacement negatives. BFF HTTP roundtrip now proves strict confirmation, CSRF,
source revision, Mock repair completion and unchanged unknown coverage. Repair
retry pins original input revision as well as nonce/browser/source. No assertions,
scanner thresholds or mandatory test profiles were weakened.

dd4f224 native Linux `uv run --frozen --no-sync python scripts/ci-check.py python`
returned0: full type/lint/format/repository/lock/infra checks, 380 unit tests and
strict unit XML evidence passed. Receipt: /tmp/fincopilot-p107-python4.log.
Windows unit replay returned1: 376 passed, 2 skipped and two existing POSIX-only
failures (O_NOFOLLOW, fcntl); native Linux verifies these actual security paths.
Windows final UI replay95 passed; web/client type/schema checks are retained.
PostgreSQL and browser final results are recorded separately when they finish.

## Documentation impact assessment

| Trigger | Document/action | Status / handoff |
|---|---|---|
| Populated Profile token capability differs from fresh-only initial link | ADR-019 design decision | Accepted explicitly by maintainer; ADR-018 preserved |
| Durable independent state, source writer gates, migration and recovery | New architecture/CONNECTION_LIFECYCLE.md; PROVIDER_STORAGE/PROVIDER_PROFILES updates | Done; no bank facts or new provider route |
| Async repair/disconnect/refresh and uncertainty | New operations/CONNECTION_LIFECYCLE_RUNBOOK.md; CONNECTOR_RUNBOOK, README | Done; no new vendor-hosted E2E claim |
| Selected Connection.at/schema enums/SDK reconnect | QUILTT_INTEGRATION, SDK_AUDIT and ADAPTER_GUIDE | Done; SDK asset/CSP/locks unchanged |
| New metadata/capability and source control | ACCESS_CONTROL, CONSENT_MODEL, THREAT_MODEL, DATA_CLASSIFICATION, DATA_RETENTION | Done; no new retention duration/data purpose |
| Residual populated-Profile capability risk | management/RISK_REGISTER.md RISK-17 | Done; accepted synthetic boundary, operator/P1-25 vendor proof before enablement |
| BFF contract and UI consumer | Actual exported OpenAPI and generated TypeScript | Checked against current source |
| Task execution and design reconciliation | Task/report/manifest, phase reconciliation | Updated; closure awaits final checks |
| Source progress without runtime publication | ROADMAP, pack README, acceptance log and customer-safe description | Update after final verified source; keep runtime e6686e1/p104_0013 |

No new compliance certification, provider price/rights, infrastructure, security
base image, financial semantics or deletion guarantee is proposed. Current
compliance/incident rules were assessed: the new error/cleanup runbook covers
this bounded consumer; no incident response authority is changed. Required doc
completion is checked before step closure; no new speculative phase pack is made.

## Rolling-wave planning assessment

Inspected ROADMAP at base fb1a0ca and the Phase1 reconciliation/traceability. Phase1
had seven validly closed steps; this one would make eight only after actual checks.
The proposed 26-task pack is not an approved mandatory denominator, so no numeric
50/75-percent milestone is asserted. Phase2/3 draft specifications exist; their
implementation packs are not prepared,
no next-phase implementation or baseline is authorized. Consumers of this source
state must preserve generation/consent and independent coverage/enrichment.

| Item | Downstream action | Status |
|---|---|---|
| P1-09/11/12/14/19 and future analytics | Preserve exact source IDs, generation checks and qualified coverage/freshness | Nonblocking documented handoff |
| P1-15/16/20 | Enrichment and UI must not infer readiness from connectivity | Existing future scope |
| P1-21 | Full export/deletion/retention and restored-revocation suppression include new metadata | Existing privacy scope; no new erasure promise |
| P1-26 | Independent whole-phase verification/acceptance remains mandatory | Unchanged phase gate |

Next single candidate after successful P1-07 closure and a fresh invocation is
P1-09 normalization (P1-08 already closed); do not start it in this run.

### Repeated setup timeout diagnosis

dd4f224 and 2dd03c0 reproduced the initial Sandbox setup failure after 12 passing
cases. Safe driver diagnostics established SQLSTATE57014 (statement timeout),
closed503; no parameters/payloads were exposed. The shared SQL CASE planned the
large repair authorization predicate even for initial connects. bfc181f dispatches
in PL/pgSQL before planning that branch and uses indexed record lookups plus
smaller explicit authorization/consent queries. It retains every scope/generation
condition, fails closed on absent records and is independent of browser context
for cleanup. Existing database timeouts, RLS, ACLs, tests and scanner limits stay
unchanged. The safe structural/code-only diagnostic in the synthetic test helper
remains; no application error detail is exposed.

UI also distinguishes an already-verified committed retry from a new open repair;
the lost-response regression passes. Current final candidate is bfc181f (backend
and UI), with full isolated/profile/browser checks in progress. This supersedes
the earlier inference that the initial setup error was transient.

bfc181f native replay passed 51 cases, including initial link, repair/restart,
stale proofs and the source acquisition race. It then found a test fixture error:
Pydantic's account dump is a tuple, so append() failed before the extra-account
denial assertion ran. Replaced the fixture construction with an explicit expanded
list; the inventory-denial assertion is unchanged. Diagnostic helper now adds a
safe exception note instead of changing ConnectorFailure's class, preserving
all original negative-test semantics. Final candidate is 96a89aa; application
source is unchanged from bfc181f, with these corrected tests and updated documents.

96a89aa replay reached 140 passing cases (+7 permitted broker skips), then the
existing namespace-revoked-during-provider-call regression exposed a new lock:
lifecycle_source called finance_require_namespace, retaining FOR SHARE across
the gateway's external operation. The synthetic adapter's independent revocation
waited until idle-in-transaction timeout terminated the caller. Changed only the
preflight namespace check to a current nonlocking read. Existing gateway post-call
checks deny revoked results; original protected writers still lock/recheck namespace
at persistence. Local lifecycle advisory/row locks and all permission criteria are
unchanged. No timeout increase, test skip or assertion change was used.

The same inspection adds active canonical namespace evidence to independent repair
validity, so namespace revocation also denies repair completion and queues the
captured capability for cleanup. A synthetic namespace-revocation negative extends
the existing consent/configuration/disconnect matrix; no new provider call or access
right is introduced. Final verification must include this last predicate/test.

## Final verification receipts

Verified implementation: 7b9b2c4a674a43b28529a12607f1301b0fd08fb0, branch
codex/p1-07-lifecycle; base fb1a0caeca035a9291457446101c2f02a804f675.
All checks use synthetic data/ports on Windows or the existing isolated Linux
verification checkout; no shared/live database or provider credentials are used.

| Check | Exact command / receipt | Exit | Actual result |
|---|---|---|---|
| Final native Python/locks/type/format/repository/infra | `uv run --frozen --no-sync python scripts/ci-check.py python`; /tmp/fincopilot-p107-python13.log | 0 | 380 units, strict unit evidence, mypy88; repository120 (one Windows-only DPAPI skip) and infra22+22 pass; immutable predecessor hashes preserved |
| Full preceding PG regression | `python3 scripts/verify-backend.py --isolated-only`; /tmp/fincopilot-p107-postgres8.log | 0 | 227 passed,20 permitted broker skips; strict profile evidence; clean1/recovery1; protected restore, p107 upgrade/idempotence/RLS and bounded DB-loss readiness503/liveness200 passed |
| Final PG including namespace and exact repair lifetime | `python3 scripts/verify-backend.py --isolated-only`; /tmp/fincopilot-p107-postgres13.log | 0 | 228 passed,20 permitted broker skips; strict248-case evidence; clean1/recovery1; protected restore/upgrade/RLS/ACL/IDs/exact totals and bounded DB-loss checks passed |
| Production browser UI | `python3 scripts/verify-tenant-frontend.py`; /tmp/fincopilot-p107-browser8.log | 0 | 12 passed, production web fingerprint verified; only owned loopback preview removed |
| Windows web regression | `pnpm --filter @fincopilot/web test` | 0 | 96 passed; no new storage/identity leakage |
| Web lint and types | `pnpm --filter @fincopilot/web run lint`; `... run typecheck`; client `run typecheck` | 0 | One pre-existing unused-variable warning only; no errors |
| API/client parity | `.venv/Scripts/python.exe scripts/export-openapi.py --check`; client `run check:generated` | 0 | Actual OpenAPI and generated TypeScript agree |
| Web build | `pnpm --filter @fincopilot/web run build`; native browser image fingerprint/build | 0 | Production build and browser image valid |

Browser source at9992050 and final7b9b2c4 has an empty web/client diff (exit0).
Later changes affect backend SQL/closed diagnostics, PG tests and documentation;
actual12-browser/96-UI evidence remains current. Native final Python and all PG
profiles ran on7b9b2c4. This table is final; earlier checkpoints preserve failed
runs and superseded candidates rather than rewriting their evidence.

## Limits and downstream attention

| Item | Impact / owner / revisit |
|---|---|
| No new vendor-hosted repair E2E | Synthetic Quiltt port/SDK tests prove local contracts only; operator/P1-25 must verify the configured Sandbox and real cleanup before external enablement |
| Remote replacement identities | Repair remains unconfirmed; future identity reconciliation/cutover must supply evidence, not amount/name/suffix matching |
| Coverage/enrichment remain unknown | P1-11/12/14/15/16/19 consume independent current source evidence; connectivity alone cannot complete them |
| Upstream authorization and deletion | Local disconnect is not bank revocation or erasure; P1-21 owns broader verified lifecycle/restore handling |
| Existing broker-profile exclusions |20 explicit permitted skips in the existing isolated DB profile; no hidden skip or new transport claim |
| Phase/source versus runtime | P1-26 independent phase closure and deployment authorization remain separate; P0-09/14 follow-ups retain accepted status and attention |

No further provider rights, purchases, production access, infrastructure or new
phase execution is proposed. No unresolved design approval remains after ADR-019;
ordinary step completion is recorded after actual final verification and documentation.

### Final namespace-check revision

68aefc6 reached45 passing cases and then failed the first repair reservation with
a closed ConnectorFailure; the joined financial source/namespace validation path
did not pass. Its driver code was not retained, so this is not claimed to be a
verified timeout/root cause. Replaced that extra financial-source join with the
namespace ID pinned from the already-authorized canonical source during reserve.
The repair row has a tenant-scoped namespace FK and the independent cleanup check
reads that exact namespace directly. Added the required (tenant_id,id) parent
unique key after inspecting the existing triple-key namespace contract. Original
source/control/Owner/consent/binding/Profile generation and exact inventory checks
remain; the namespace-negative test is unchanged. A safe SQLSTATE-only exception
note in the happy repair test preserves the original exception class for diagnosis.
The f1921a9 intermediate FK lacked that parent pair; aaf2c83 contains the complete
scoped key and is the next final candidate. No final completion is inferred from
the preceding227-pass revision or from successful unit tests alone.

f1921a9's native migration confirmed InvalidForeignKey: the namespace tenant/id
pair required its own unique constraint. aaf2c83 includes it. That replay passed46
cases (including the first repair/restart) before another repair start failed in
the closed transaction wrapper. Split the remaining combined validation expression
into separate protected indexed lookups, preserving every authorization/consent/
namespace/generation/inventory condition. Candidate10b80c6 also attaches SQLSTATE
only to closed exceptions for diagnosis; driver text, SQL parameters and provider
payloads remain excluded and HTTP error bodies are unchanged. All direct tests
retain ConnectorFailure's type. Native Python12 passed380 units and current
lint/type/format/repository/infra checks; final PostgreSQL12 is running.

PostgreSQL12 reached51 passing cases and retained SQLSTATE23514 at the next repair
reservation. The precise intermittent cause is the strict existing five-minute
CHECK: repair omitted explicit created_at while computing expires_at with another
clock_timestamp(), allowing microseconds beyond created_at+5min. Candidate7b9b2c4
uses one stamp for both fields, following the already-working initial-connect
pattern. The CHECK and timeouts are unchanged. The actual PG happy-path test now
asserts expires_at-created_at equals exactly five minutes. All five namespace/
consent/config/disconnect/replacement negatives had passed on12; this timestamp
fix resolves the identified constraint defect. Earlier unlabelled late reservation
failures are not reclassified as proven planner failures. Native Python13 and the
complete isolated PostgreSQL13 replay verify the final candidate before closure.
## Final acceptance mapping and closure

| Requirement | Final evidence |
|---|---|
| P1-07-TEST-001 / F1-010,017,030 |23 actual lifecycle PG cases: generation/revision/out-of-order checks, first-disconnect/import race, source acquisition denial, preserved account IDs/facts, nonce/browser/Owner/consent/config/namespace checks and repair restart/cancellation |
| P1-07-TEST-002 / F1-034 |12 enum units; unknown status is not healthy; unsupported refresh advances no provider observation and invokes no vendor mutation; exact-intent replay/cooldown verified |
| P1-07-TEST-003 |Actual restricted role/RLS, tenant/actor/private-writer/DML negatives and BFF confirmation/CSRF/revision roundtrip; SDK rejects substituted/overlapping capabilities, UI discards old scope |
| Five-minute repair/cleanup |Single creation/expiry stamp satisfies unchanged CHECK exactly; actual PG assertion equals300 seconds. One issuance, restart escrow and independent cleanup pass without revoking populated Profile/history |
| Financial/migration integrity |Original facts/IDs, nulls, exact supported currency totals and allocations retain actual regression/restore proof; all16 predecessor hashes unchanged; new0017 pinned after verification |
| API/UI/docs |Actual OpenAPI/generated client agree;96 UI and12 browser checks; lifecycle/runbook/provider/access/consent/threat/retention/classification/risk/roadmap/task/report/manifest updated |
| Completion authority |Maintainer-approved plan and ADR-019, no unresolved decision, actual mandatory evidence. Implementer_verified step closure; phase P1-26 remains independent |

Final task state is completed; intermediate in_progress/pending references above
are dated execution checkpoints, superseded by these final receipts. The timestamp
CHECK defect was fixed without weakening the CHECK, timeouts, tests, scanner
thresholds or authorization. Required documentation is complete; RISK-17 records
the bounded capability and external verification handoff. General metadata-lease
history/shared/multiple-connection Profiles remain outside this restricted repair
flow; do not silently broaden it or replace unproved identities.

Only this step is closed. P1-09 normalization is the next candidate after a fresh
continuation, not started here. Phase0 stays15/16 accepted with its historical
follow-ups. Phase1 source progress is eight closed steps with no approved mandatory
denominator. Published runtime is unchanged; no GitHub push/merge/Actions, provider
experiment, deployment or infrastructure change occurred. Unrelated root transfer
files are preserved. Final documentation/source projection results are recorded below.

Final local documentation checks returned0: repository hygiene/syntax568 text
files, safe-YAML schema/IDs/paths/states/DAG and closure counts for both packs,
17 immutable hashes with all16 predecessor pins unchanged, public phase inventory
still[0], and new contract/runbook links. Repository unittest replay120 passed its
profile with21 Windows platform/tool skips; actual Linux checks are separately
recorded above. Actual OpenAPI/generated-client parity and git diff --check pass.
No product/test source changed after7b9b2c4. The customer-safe committed projection
is checked next from a clean temporary worktree, preserving unrelated root files.

Committed customer-safe projection validation returned0 at9570f53 from a clean
verified temporary worktree: the eight-step Phase1 outcome and undefined numerical
denominator are valid; no snapshot was published. Only that exact temporary path
was removed after resolving/verifying it under the intended Temp directory. The
primary workspace's unrelated untracked transfer files remain untouched. This
receipt changes only documentation; product/test source remains7b9b2c4.
