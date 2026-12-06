# P1-05 — accepted outcome

Status: completed. Closure mode: maintainer_accepted. The maintainer explicitly
accepted source009fec37a66b68e6b70c7eb73164a093e64f1d16 (implementation070669f,
extra native unit evidence d2b8b04), then authorized the new step/phase acceptance
policy. See the [acceptance log](../ACCEPTANCE_LOG.md) and
[step acceptance policy](../../STEP_ACCEPTANCE_POLICY.md).
Current code/fixture/read-only checks are accepted with their stated limits; new
live vendor-hosted E2E is still a pre-enablement check and is not reported passed.
Runtime remains e6686e1/p104_0013. No new live provider activation or deployment.
The two p105 migrations are now pinned as accepted, not rewritten. Phase1 has6
accepted steps; denominator/phase acceptance remain separate. Original submission
and all earlier evidence below are historical and retained without alteration.

---

## Original review submission at009fec3

# P1-05 — Mock + opt-in Quiltt Sandbox — review

Status: review. Independent task acceptance pending.

Maintainer option1 resolves the previous approval boundary. Mock + opt-in Quiltt
Sandbox implementation and mandatory local/native checks are ready for review. Base169071b, same branch codex/p1-05-connector.
No task acceptance/deployment/merge/Actions is inferred. Published runtime remains
e6686e1/p104_0013. Earlier checkpoints below are preserved as source-bound history.

Current implementation adds p105_0015 after unaccepted p105_0014 (all13 accepted
migration hashes unchanged). Five FORCE-RLS tables isolate attempt, minimal account
IDs, user/cleanup audit, encrypted revocation escrow and private cleanup control.
A separate per-config256-bit capability authorizes cleanup without impersonating
an actor or granting financial access. AES-GCM binds tenant/config/env/attempt;
sealed expiry and metadata must agree. Restart, unknown mint/no duplicate POST,
failed revoke, missing/wrong key, partial scope, stale session/consent/config,
callback substitution/replay and SDK expiry/cancel paths are explicit.

Known cleanup outcomes distinguish204 revoked,401 invalidated and actual sealed
provider expiry; none imply Profile deletion. Unknown issuance is not automatically
cleared by a local timer: preserve claim/state and require provider/operator
resolution, never reissue POST. Short local attempt TTL is not upstream token TTL.

Opt-in UI uses exact SRI-pinned low-level SDK, no SessionManager/storage, no token
URLs/logging; binds SDK hints to expected connector/Profile and independently
verified MOCK connection/account membership. Parent global CSP blocks SDK telemetry
on SPA navigation too. Scope loss/expiry/exit clear SDK; BFF tenant/logout withdraw
old generations. A special40-second network deadline/50-second idle BFF guard
avoids an idle connection dying during launch/complete; normal financial locks,
statement and idle timeouts remain unchanged. Separate source transactions still
recheck current rights before any staged result. No canonical financial import.

No key was installed on the review VM and no external runtime was enabled. Optional
native descriptor/Compose override require explicit protected file, approved active
quiltt/sandbox config, operator-installed cleanup hash and independent secrets.
API Auth header omission was verified read-only against the existing Sandbox key:
Auth body pins apiVersion, financial API still requires the exact header, conflicting
Auth headers denied. Live Account.connection introspection confirmed its relationship.
Initial urllib metadata probe403 was not counted as provider success; the existing
fixed direct transport returned200. No change to prior refresh403 diagnosis.

Actual intermediate evidence:
- dece8ce real PG:170 passed +20 permitted broker skips; clean1/recovery1 and
  protected restore/upgrade p105_0015, source/ACL/RLS/history/money invariants passed.
- 21f9957 real PG:176 passed +20 permitted broker skips; clean1/recovery1 and same
  restore/readiness fault/owned resource cleanup passed. Later invalidated401 and
  bounded BFF-wait changes require the final rerun below.
- Local SDK/component focused:8 passed; earlier full web82 passed before final
  component addition. Final all-web and native browser evidence follow below.
- Source82-file mypy/ruff and pinned Profile/Quiltt/Vault tests passed; web production
  build passed. OpenAPI/generated contract checks match current routes.

No fresh live Profile/session/bank-link was created: the earlier automatic-review
restriction was not retried through an alternate mechanism. Existing P1-02 live
Sandbox experiment and current read-only contract probes remain separate from new
source-bound fixture evidence. This is an implementation review candidate, not a
claim of newly demonstrated vendor-hosted E2E or customer/production readiness.

Required current contracts: CONNECTOR_RUNBOOK, QUILTT_CONNECTOR_SDK_AUDIT,
PROVIDER_PROFILES, security classification/access/consent/retention/threat model,
OpenAPI/client and opt-in configuration. Existing ADR-018 is accepted; full task
acceptance remains independent. Phase1 count stays5 accepted, denominator/CSV
optionality unresolved; no invented percentage or phase milestone. P1-06/P1-21
handoff covers staged source identities and ordered FK/escrow/key recovery/deletion.
Phase2/3 drafts and prior follow-ups remain unchanged; one task only.

## Final source-bound verification and review handoff

Implementation/API/UI/integration-test source:
070669fee1b842dea912e9d061f2fcee3493b813. Candidate d2b8b049f7861e665a49acc251898c6342bbddfa
adds only one native secret-file unit test and historical documentation labels;
`git diff 070669f -- apps/api/src apps/web packages/api-client tests/backend/integration`
is empty. Later final report/manifest/roadmap updates change no implementation.
Final revision is identified externally by Git/review metadata, not a self hash.

| Exact check / environment | Exit | Actual result |
|---|---|---|
| Native d2b8b04: `uv run --frozen --no-sync python scripts/ci-check.py python` |0|368 unit tests; strict unit evidence368/no skips. Repository120 (one existing permitted unittest skip), Proxmox22, infrastructure22; lint/mypy/lock/format/hygiene passed. Secret-file positive0600, bad permissions, symlink denial and redacted validation were exercised on real Linux filesystem. |
| Native070669f: `python3 scripts/verify-backend.py --isolated-only` |0|181 passed +20 permitted broker skips; strict201-case profile evidence. Includes stale tenant/member/workspace/Owner-membership snapshots, known/unknown session/restart/cleanup capabilities, wrong ciphertext/expiry, invalidated401 recovery, concurrent same-intent and6-second BFF wait. |
| Same backend harness clean/recovery/fault profiles |0|Clean1/recovery1; protected legacy0006 dump/restore→p105_0015 upgrade/idempotence, source IDs/history/exact money/nulls and owner/ACL/RLS preserved. Stopped isolated DB: sanitized readiness503/liveness200. Owned test resources removed, live services untouched. |
| Native070669f: `uv run --frozen --no-sync python scripts/verify-tenant-frontend.py` |0|Current production test image built;11/11 Playwright passed (Mock Connector+shell/tenant/poll/roadmap). Owned loopback preview removed. Fake backend, not a new live Quiltt bank-link E2E. |
| Windows candidate: `pnpm --filter @fincopilot/web run lint`, `run typecheck`, `run test` |0 each|86/86 UI/unit tests, including8 SDK/Quiltt panel tests. Lint0 errors, one pre-existing review-profile unused-variable warning. |
| Windows: `pnpm --filter @fincopilot/web run build` |0|Production compilation/typecheck/static routes passed; current native browser build reconfirms same frontend. Generated next-env additions restored to tracked baseline. |
| `.venv/Scripts/python.exe scripts/export-openapi.py --check`; `pnpm --filter @fincopilot/api-client run typecheck`; `run check:generated` |0 each|Offline OpenAPI and typed client match actual routes. |
| Safe manifest/Compose parse, unique IDs/paths/status/dependency DAG, immutable migration SHA checks; `git diff --check`; `scripts/check_repository.py --syntax` |0|Both packs validated,13 accepted migrations unchanged; optional override syntax valid,547 text files at final hygiene checkpoint. Heuristic, not a certification. |
| Read-only direct existing Sandbox key introspection and Account schema query |0|HTTP200, actual SANDBOX/2026-04-01 body; financial response version header exact; Account.connection relationship confirmed. No fresh Profile/session/customer data. |
| Public SDK byte/SRI and direct CORS check |0|HTTP200, ACAO*, current SHA256 matches audited298c6ff1…; raw bytes match committed SHA384 pin. A preliminary generic urllib HEAD was unavailable; not treated as success. No fallback or pin reduction. |

Native operator logs: /srv/fincopilot/deployment-records/p105-sandbox-backend-070669f.log,
p105-sandbox-python-d2b8b04.log and p105-sandbox-browser-070669f.log. Intermediate
367-unit run is p105-sandbox-python-070669f.log. Logs contain synthetic checks only;
no raw secret/provider payload copied here. No hosted Actions, PR/main merge, new
live Profile creation or deployment. Published six review services remain healthy;
free disk after verification5.8GB, above the4GB reserve; no shared cache/image purge.

Acceptance mapping: synthetic browser path, callback substitution/replay, current
BFF/Origin/CSRF/source scope, negative actor/tenant/regrant/expiry/coverage,
restart/uncertainty/concurrency and exact financial/migration invariants have
actual evidence above. Quiltt is implemented and fixture-tested; new live SDK→
Quiltt→bank→callback E2E is explicitly unverified. Existing P1-02 live experiment
is not substituted for current source evidence. Before runtime enablement, verify
protected configuration/cleanup keys, operator control and approved Mock-only
Connector on the intended source; preserve Sandbox-only/no-customer boundary.

Documentation impact resolved for this task: approved ADR-018, runbook/SDK audit,
provider contract, classification/access/consent/retention/threat model, optional
configuration, OpenAPI/client, acceptance-design log, phase reconciliation, README,
manifest/roadmap and report. Provider rights/production processing, retention
periods, future financial attribution/import, quotas and deletion remain their
separate reviewed tasks, not falsely implemented here. Next phase/N+2 assessment
and accepted-count distinction above remain current. No new denominator, phase
approval or P1-06 dispatch. Stop at independent P1-05 review.

---

## Prior Mock checkpoint at169071b (historical)

# P1-05 — Connector integration

## Status and review

Status: in_progress; verified independent Mock candidate, pending material Quiltt
contract decision. No full task acceptance, live Connector verification or P1-05
publication is claimed. Reviewer: maintainer, pending. One task; no subagents.

Invocation: maintainer «Принял. Задеплой и продолжай». P1-04 accepted at
`ee51f48a4737eda3e4572a62b41dc9b2179a0583`; rollout is complete and independently
recorded in [publication receipt](../../review-environment/P1-04_PUBLICATION_RECEIPT.md).
Accepted runtime `e6686e1/p104_0013` remains healthy review/synthetic. The new
P1-05 source has not been deployed, merged into main or sent to Actions.

## Git and environment

Base: `82b82ce` (P1-04 verified publication receipt); branch
`codex/p1-05-connector`, Windows checkout C:/Users/admin/FinCopilot. Backend
verification source: `af6a13ce2c4a6e45036c1f0010418de9795b6a69`. Current candidate
`de8699530f5181e66d091067fea02212f62f1b85` adds documentation, the additive OpenAPI
route expectation and clearer permission copy; backend implementation/integration
tests/migration are byte-identical to af6a13c. Final report revision is external
Git metadata, not a self-referential hash. Protected synthetic verification uses
existing /srv/fincopilot/p015-verification on the same dev VM, outside the immutable
published checkout. Existing two unrelated untracked transfer files are untouched.

Pinned repository Python3.12/Psycopg3/SQLAlchemy/PostgreSQL17.12/Redis, Node24,
pnpm10.34.9, Next16.4.6/React19.3.1 and existing test dependencies are reused.
No dependency, lockfile, credential, infrastructure, platform or scanner threshold
change. Native source was transferred as a revision-pinned Git bundle, not a pull
from the clone's stale local-bundle origin. Heavy isolated suites are serialized.

## Pre-implementation audit and reconciliation

Read root instructions, vision, Phase1/task/README/manifest/reconciliation,
execution/planning/documentation protocols and report template, accepted
ADR-014/016/017, dependency reports, actual BFF/workspace/consent, gateway/Profile,
storage/financial, frontend and OpenAPI contracts. Accepted P1-01/02/03/08/04
interfaces and source-bound limits were verified; no task-order stop was inferred.
P1-04 source review and the successful accepted deployment are the inherited
baseline; no fresh pre-edit full regression is invented. First changed-source
PostgreSQL execution at69ce4ba is recorded below, including its real failure.

Reuse: existing current BFF/Origin/CSRF/tenant generation and transaction,
actual source Owner/consent, independent Profile intents and immutable consent
snapshots, SQL privilege/RLS/audit, financial demo shell and generated client.
Compatible adaptation: closed Mock verification port, narrow fixed source lookup,
synthetic configuration consumer and separate attempt/staged-ID schema/UI.
Missing: actual browser Connector/token contract, its cleanup/coverage/SDK proof.
Conflict: metadata lease is not a browser Session bearer capability. P1-DEC-02/03
and accepted ADR-017 require review before broadening browser token/consent scope.

Official React/SDK interface and storage-related source were inspected. Existing
SDK examples alone do not demonstrate safe in-memory-only storage or sufficiently
scoped browser tokens; its `nonce` script option is not our attempt nonce. No SDK
was installed and no remote mutation or existing protected key was used. Prior
fresh-Profile execution-review restriction was not retried through another tool.

## Implemented scope and files

- `connectors.py`, `connector_routes.py`, app router: start/status/complete/cancel
  through actual BFF, strict explicit confirmation and existing synthetic policy.
  Errors closed; extra callback fields, browser-selected Profile/provider/account
  data and token inputs are rejected. Proofs are body-only, never URLs/logs.
- `providers/connector.py`: typed server verification seam and closed Mock source
  receipt. Expected independent remote UUID/Profile/connection must agree. SQL
  verifies the same closed catalogue; callback account data is never persisted.
- Candidate migration `p105_0014`: empty FORCE-RLS attempts and staged identities,
  fixed definer writers, immutable source snapshots and sanitized audit. Source
  metadata lookup reuses P1-04 guards without granting provider_profiles SELECT.
- Accounts Connector panel: explicit workspace/permissions/Mock environment,
  checked authorization, loading, native keyboard modal, cancel, expiry, status
  recovery, replay-safe retry of the same uncertain intent and verified outcome.
  Tenant/session/workspace selection changes discard memory/abort late responses;
  no durable browser state, bank credentials, provider token or raw account ID.
- Additive OpenAPI/generated TypeScript client, focused backend/UI/browser tests,
  current source/schema README, Connector runbook and security/architecture/
  reconciliation/roadmap/task documentation.

Minimal staged local account identities/kind/currency are not canonical financial
accounts, balances, transaction facts, enrichment or ownership. Existing financial
writers/domain calculations/demo remain intact. Shared app AST outside new router
import/registration was compared with base and is identical.

## Contracts, migrations and recovery

New migration appends after accepted p104_0013; all13 accepted migration bytes and
immutable fingerprints are unchanged. Mock provisioning is fixed to mock/synthetic
connector_mock_v1 and cannot activate external credentials, another provider or a
revoked configuration. Profile intent is independent of workspace/user identity.
Current Owner/consent and exact actor/tenant/session/context/config/Profile/
consent snapshots plus5-minute deadline are checked before atomic completion.
Runtime direct writes are denied. Finish/cancel serialize context before attempt;
staging, final state and audit commit together. Replay cannot append another copy.

Cancel withdraws local context after same-actor proof validation, even following
consent loss/expiry; it does not imply consent revocation, data deletion or remote
cleanup. Mock has no external bearer capability. Five-minute expiry is not record
retention. No new financial rights or remote writer is introduced. No destructive
downgrade; use reviewed forward repair or protected synthetic restore. Isolated
legacy0006 pg_dump/restore→p105 upgrade/idempotence and clean creation passed.
See [runbook](../../../operations/CONNECTOR_RUNBOOK.md) for lock/order/export/
restore rules and P1-21 FK descendant handoff.

## Test evidence

| Source / environment | Actual command | Exit | Result / limits |
|---|---|---|---|
| 69ce4ba, isolated Linux PostgreSQL | `python3 scripts/verify-backend.py --isolated-only` |1|1 failed,7 passed: runtime direct read of provider_profiles denied. Fixed through guarded definer source lookup; no privilege widening. |
| af6a13c, existing dev VM, disposable nonce-owned PostgreSQL/Redis | `python3 scripts/verify-backend.py --isolated-only` |0|Current158 passed +20 permitted broker skips; evidence validator178 cases passed. Clean1 passed, recovery1 passed; protected dump/restore from0006, upgrade/idempotence, owner/ACL/RLS/history/exact totals passed. DB-loss readiness503/liveness200 bounded; only owned test resources removed. |
| Windows candidate before additive API expectation update | `.venv/Scripts/python.exe -m pytest -q tests/backend/unit` |1|359 passed,3 failed,1 skipped. One outdated exact route allow-list fixed; two existing Linux-only cases need O_NOFOLLOW/fcntl. No assertions/skip policy weakened. |
| Windows after expectation fix | `.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_api.py tests/backend/unit/test_connector.py` |0|7 passed. |
| de86995 Linux initial operator command | `python3 scripts/ci-check.py python` |1|Wrong outer system interpreter lacked project imports; rerun below through pinned project uv environment. Not reported as application regression or success. |
| de86995 Linux project interpreter | `uv run --frozen --no-sync python scripts/ci-check.py python` |0|363 unit tests passed, strict evidence validator363/no skips; repository120 (one pre-existing permitted unittest skip), Proxmox22 and infrastructure22 passed; lint/mypy/format/lock/hygiene passed. Accepted migration fingerprints unchanged. |
| Windows af6/de869 candidate | `pnpm --filter @fincopilot/web run lint`, `run typecheck`, `run test` |0 each|78 UI tests passed; lint0 errors, one pre-existing unused error warning in review-profile.mjs. |
| Windows generated contracts | `.venv/Scripts/python.exe scripts/export-openapi.py --check`; `pnpm --filter @fincopilot/api-client run check:generated`; `run typecheck` |0 each|Actual offline schema and generated client agree. |
| Windows af6 candidate | `pnpm --filter @fincopilot/web run build` |0|Production web compilation/type generation/static routes passed. Last change is clearer permission copy; native browser build verifies final copy. Auto-generated next-env additions were restored to the tracked baseline. |
| Windows | `.venv/Scripts/python.exe -m ruff check apps/api/src packages/financial-domain/src tests/backend`; `-m mypy --platform linux apps/api/src/fincopilot_api packages/financial-domain/src/fincopilot_financial_domain` |0 each|79 source files typechecked; lint clean. |
| Windows | `.venv/Scripts/python.exe scripts/check_repository.py --syntax`; `git diff --check` |0 each|Repository hygiene passed,536 text files at checkpoint; no secrets/unsafe links found by heuristic. This is not security certification. |
| Windows | `.venv/Scripts/python.exe -m unittest discover -s tests/repository -p 'test_*.py' -q` |0|120 cases,21 unavailable-tool/platform skips; native unskipped applicable checks are separate. |
| Native browser synthetic preview | `uv run --frozen --no-sync python scripts/verify-tenant-frontend.py` |0|11/11 Playwright tests passed after rebuilding the separate test image at de86995;2 new Connector cases +9 shell/tenant/poll/roadmap regressions. Preview-only nonce-owned loopback container/network removed; live services unchanged. Fake backend, not real Quiltt/identity proof. |

Native logs are protected operator files in /srv/fincopilot/deployment-records/
p105-backend-{69ce4ba,af6a13c}.log, p105-python-de86995{,-venv}.log and
p105-browser-de86995.log. No raw
credentials/provider payloads were copied into this report. No Actions was run.

## Acceptance evidence and security review

| Requirement | Evidence / state |
|---|---|
| F1-002 successful synthetic flow, permissions/current shell | Mock UI78 tests; real BFF/PG positive path and explicit strict consent; actual browser11/11 including2 new Connector cases on fake backend. Not live Quiltt. |
| Callback substitution, replay, stale generation, no subset token exposure | Real PG nonce/issuer/connection mismatch, stale BFF generation, wrong actor/tenant, expected-source verification failure, replay/idempotency; browser late-response discard. No real client token path exists or is claimed verified. |
| Authorization, revocation, expiry, immutable/direct-DML isolation | Actual runtime non-bypass SQL and Redis-backed ASGI/BFF tests, revoked consent/config, expiry, unauth/CSRF/Origin/strict fields, finish/cancel race and audit; no canonical import. |
| Actual Quiltt bank Connector, finer consent and token cleanup | Not implemented/verified; pending explicit ADR-018 decision and pinned SDK scope/storage/cleanup proof. Full task is not silently satisfied by Mock. |
| Independent review/acceptance | Pending against identified source. No self-acceptance or next task. |

No money calculation or source amount/date/currency mutation. Existing source
accounts/transactions remain unchanged. Browser receives only local attempt/result
IDs and a closed Mock hint, never Profile-wide tokens/raw server Profile identity.
Nonce digests and scope metadata are restricted, audit is transactional and minimal.
No live data, new paid API, LLM, worker activation, public endpoint provisioning,
proxy policy, platform change or scanner severity/threshold adjustment.

## Known limits and pending decision

ADR-018 concretely proposes Mock + Quiltt SANDBOX: explicit sandbox-connect-v1,
new remotely verified empty exclusive Profile, memory-only client token and
short-lived encrypted backend reference solely for verified revocation/recovery.
Five-minute local attempt is not provider token TTL. Alternate maintainer choice:
Mock-only now with Quiltt explicitly deferred. Async question is pending; silence
is not approval. No affected policy/token persistence/real SDK code was written.
AGENTS §12 and P1-DEC-03/ADR-017 require review of this material consent/browser
capability change. This is not a dependency-order block or refusal of Sandbox work.

Mock metadata history has no automatic purge; expiry is authorization only.
P1-06 owns account/source attribution, P1-07 repair, P1-21 scoped retention/deletion
and restoration suppression, P1-22 priced quotas. Real-provider verification and
financial source readiness remain open. Prior P0-09/14/15 follow-ups remain intact.

## Documentation impact assessment

| Trigger | Action / artifact | State |
|---|---|---|
| New API/attempt/source contract | OpenAPI/client, Connector runbook, PROVIDER_PROFILES and task spec/report | Updated; actual scope/limits stated |
| New data/privileges/consent/history/trust edge | DATA_CLASSIFICATION, ACCESS_CONTROL, CONSENT_MODEL, DATA_RETENTION, THREAT_MODEL | Updated; no invented retention/external rights |
| Material client token/purpose/cleanup | ADR-018 | Proposed concrete alternatives, maintainer decision pending |
| Runtime vs accepted vs local work | README, ROADMAP, Phase1 README/reconciliation | Updated; deployed P1-04 receipt remains authoritative |
| Environment/deps/worker/incident/compliance/design | Existing documents assessed | No new credential/SDK/incident/jurisdiction/service/product identity; no change needed yet. Reassess before real Quilt implementation. |

Required Mock documentation updated; full external-contract documentation remains
subject to decision and actual implementation. No scheduler/publisher/infrastructure
was added. Existing /roadmap is the accepted deployed snapshot, not this local branch.

## Rolling-wave planning and next safe action

Current verified Phase1 acceptances:5 (P1-01/02/03/08/04). If full P1-05 is later
accepted this becomes6; it is not current progress. Mandatory denominator and CSV
optionality still unapproved, so no50%/75% percentage or milestone is invented.
Phase2/3 drafts and PLAN-01-001/P1-DEC-02/03 were assessed: no analytics/financial
semantics change. New source staging/deletion descendants are the concrete
P1-06/P1-21 handoff. Phase0 remains15/16 accepted with accepted09/14 follow-ups.

All independent Mock/native checks are complete. This run stops at the real
ADR-018 approval boundary; the verified Mock candidate and concrete policy
alternatives are ready for maintainer review. Whole P1-05 remains in_progress,
not completed or full-scope review. No active background coding run is left. On resume stay on P1-05; do not silently pick P1-06, infer consent,
accept this task or deploy this branch. The approved P1-04 deployment request is
fulfilled independently of this pending new contract.

## Review outcome

Pending independent maintainer decision/review. No whole-task acceptance inferred. Both manifests were safely parsed and checked
for schema1, unique IDs, allowed states, existing specs/active reports and acyclic
dependency graphs; all13 accepted migration hashes match the baseline. Final
documentation/hygiene checks and candidate-versus-tested API/integration source
comparison passed. Only report/README/status prose follows the tested revision.


## Resume after ADR-018 approval

Maintainer selected option1 (Mock + Quiltt Sandbox) against169071b. This resolves
the material consent/browser-token/temporary encrypted cleanup policy decision.
Continue only P1-05, base169071b, same branch; stop at review. No task acceptance
or deployment is inferred. Plan: pin/audit low-level browser SDK (avoid SDK session
storage manager); reusable restricted attempt/session vault with durable issuance
claim and cleanup/restart recovery; fixed minimal provider connection/account
queries; current consent/Profile coverage guards; opt-in runtime/UI wiring; actual
unit/PG/browser/negative recovery evidence and contract/runbook updates.
