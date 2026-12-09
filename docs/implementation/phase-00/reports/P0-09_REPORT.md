# P0-09 — Provider feasibility: bounded sandbox investigations

## 2026-12-04 submission — public comparison for 500–1,000 connected SMB users

### Status, assignment and baseline

Explicit maintainer assignment: expanded comparison of Plaid, Quiltt, standalone
FinGoal and useful alternatives, including completeness and price for500–1,000
users. Follow-up confirmed **all users connect banks**, predominantly freelancers
and small businesses. This run is documentation/public research only. Overall
P0-09 remains **blocked/incomplete**; this bounded research is submitted for
independent review and is not self-acceptance or permission to start Phase1.

The source checkout was on codex/p0-14-ci at
`c7aa0b39224f07f68d145c82b486bbce5f32de1c`, with unrelated P0-14 working changes.
Preserved them. A managed worktree was created from local main
`65043aa87804d7a9e775bf255a5e557f29fd82f5` to exclude unrelated P0-14 commits:
`C:/Users/admin/.codex/worktrees/p009-provider-comparison/FinCopilot`, branch
`codex/p0-09-provider-comparison`. The new worktree's baseline `git status --short`
was clean. Research implementation revision: uncommitted; no push/deployment.
Python3.14.4 / Windows PowerShell; no dependency installation.

Root instructions, documentation/execution/planning protocols, P0-09 spec,
provider notes, Phase0 source/coordination and accepted P0-01/P0-08 evidence were
inspected. P0-08 source da9e59c acceptance and CR-0001 closure are recorded;
tenant/source/consent invariants and all separate provider/production gates remain.
This documentation run does not re-certify accepted runtime interfaces. Existing
provider experiments/reports are historical evidence, not newly executed tests.

### Reconciliation, plan and delivered scope

Reuse historical provider notes and the accepted boundary; no duplicate adapter
or runtime integration. The missing public comparison/cost deliverables are
supplied as [provider comparison](../../../providers/provider-comparison.md) and
[cost model](../../../providers/provider-cost-model.md). User-count assumptions
are explicit; unknown production rates remain unknown. Model2 bank connections,
4 financial accounts and300 new transactions/user/month, with connection/volume/
history/live-balance sensitivities. These load values are assumptions, not user
measurements. The user supplied cohort/connected-user count only.

Public primary sources were read2026-12-04: Plaid plans/billing/Transactions/Enrich
and BFM; Quiltt pricing/Connector/integrations/sync; FinGoal products/FAQ; Teller
pricing/transaction/balance/webhook docs; MX, Mastercard Open Finance, Akoya and
Ntropy materials linked in the deliverables. No private Dashboard quote was read,
vendor contacted, account created, key requested, provider-data API called, trial
activated, paid usage committed or financial payload transmitted. No subagents.

Findings: direct FinGoal Insights is enrichment while Link Money adds aggregation;
public unit rates for either were not established. Public Teller transaction and
live-balance prices support exact calculations, but a low transaction bill is not
a full live-balance dashboard price. Quiltt's public Builder package and Connector
limits are inconsistent and require written clarification; its MAU-based arithmetic
is explicitly conditional. Plaid unit pricing is quote/Dashboard-dependent, so
hypothetical sensitivities are labeled, never presented as actual prices.

### Validation and acceptance mapping

Full backend/frontend/PG/provider suites are not required or represented as run
for this docs-only change. Actual local checks:

| Command / check | Exit | Result |
|---|---|---|
| `python scripts/check_repository.py --syntax` |0|421 text files; no hygiene/syntax findings; heuristic, not security certification |
| Execute the cost model's Python block using the wrapper below |0|15 table rows /36 monetary cells match exact Decimal calculations |
| Local Markdown target/newline verification over the five changed documents |0|57 local targets exist; final newlines present |
| `git diff --check` |0|No whitespace errors in tracked changes; new documents also passed repository hygiene |
| Baseline `git status --short`, final diff/status review |0|Only five documentation files in the isolated change; no runtime/manifest changes |

The initial combined validation wrapper exited1 after arithmetic passed: executing
the example in the wrapper's own namespace reused its `p` variable. Corrected the
wrapper to execute with an isolated dictionary; rerun passed arithmetic and links.
No price/table assertion failed and no provider result is inferred from this fix.

Exact arithmetic reproduction wrapper, passed to `python -` from repository root:

```python
from pathlib import Path
import re
model_path = Path('docs/providers/provider-cost-model.md')
code = re.search(r'```python\n(.*?)\n```', model_path.read_text(encoding='utf-8'), re.S).group(1)
exec(compile(code, str(model_path), 'exec'), {})
```

| Criterion | This submission / remaining gate |
|---|---|
| TEST-001 dated official evidence | Expanded linked public-source comparison; not a new operational provider test |
| TEST-006 costs | Published-price arithmetic and exact hypothetical sensitivities; private unit quotes, contract terms and rights still missing |
| TEST-002/003/004/005 | Existing synthetic evidence preserved; no new live coverage, FinGoal enrichment, signed-webhook or lifecycle experiment |
| Final provider decision / ADR-013 | Research shortlist only; ADR remains reserved/proposed, no accepted selection |
| Independent acceptance | Pending; overall task remains blocked; manifest status/accepted count unchanged |

### Security, documentation and planning handoff

No code, schema, migration, provider registration, secret, data permission,
retention policy, deployed resource or accepted architecture changed. Rollback is
documentation-only; preserve historical checkpoints below. Recommendations require
tenant/config/actor scopes, explicit consent, source/enrichment separation, exact
Money, truthful freshness and reviewed external-processor rights. No customer
data, cross-tenant vendor identity matching, tax eligibility or unapproved AI use.

Documentation impact: create the two task-required research documents; append
this dated submission; add a factual research link in ROADMAP and the phase pack
README. Existing provider experiment notes remain accurate and unchanged. No new
manifest schema/status or accepted ADR. Required local links, whitespace, source
hygiene and exact table arithmetic must pass before handoff.

Rolling-wave: main baseline records12/16 accepted Phase0 tasks (75%). This bounded
submission changes no accepted task count, phase closure or execution permission.
The active source checkout also contains a later unapproved Phase1 draft planning
pack; it is not imported/reverted by this older-main-based worktree. PLAN-01-001
must carry quote/rights, conditional capability and business-coverage questions;
PLAN-02-001 must retain history/freshness/currency limits. No new phase pack or
downstream implementation is part of this run.

Next safe work: obtain written package/quote answers (maintainer sends/authorizes
contact), then separately authorize comparable synthetic enrichment tests. Quiltt
refresh enablement, actual FinGoal/business/webhook results, commercial rights and
independent P0-09 acceptance remain open. Missing prices are not free access and
public research does not resolve production security/legal gates.

## 2026-12-04 checkpoint — FinGoal Sandbox configured

Maintainer requested roadmap refresh, FinGoal connection, then a separate P0-10
implementation. Basebd55a10, same existing checkout. This bounded provider setup
checkpoint is recorded separately before P0-10 source changes; no P0-09 acceptance.

Read official https://www.quiltt.dev/integrations/enrichment/fingoal.md. Dashboard
visibly Sandbox; existing Mock Data, default unconnected synthetic Profile only.
FinGoal Set up -> Disabled/Managed by Quiltt credentials -> Enable -> Enabled /
FinGoal has been fully enabled. No credential entry/replacement/export, production
access, paid agreement, real bank data or support message. Runtime schema-only
introspection with existing DPAPI key and requested2026-04-01 passed (exit0):
TransactionRemoteData now fingoal + mock; ProfileRemoteData fingoal. No data query
or test Profile created. New docs/providers/fingoal.md records actual/unknown.

Actual enrichment/insights are not tested; earlier mock-only schema observations
remain historical. P0-09 still blocked/incomplete for full comparison, business,
webhooks/commercial evidence and successful Transactions Refresh enablement.
No accepted capability/consent contract altered. Offline P0-10 has no P0-09 hard
dependency; FinGoal configuration is separate from its synthetic generator.

## 2026-12-04 submission — transaction refresh403 cause established

Maintainer requested diagnosing the prior Quiltt Sandbox transaction-refresh403.
Base8cd7e7b, existing codex/p0-09-plaid-sandbox. Bounded P0-09 diagnostic only;
no provider adapter, deployment, beta activation, commercial action or support
message. Full P0-09 remains blocked/incomplete, not independently accepted.
Maintainer also explicitly confirmed phase-00/p0-08 review; branch resolves to
the already acceptedda9e59c, and its report now records that confirmation.

### Cause and evidence

Current Sandbox denies Transactions Refresh because that feature is not enabled
for the Environment. This conclusion comes from the actual API error instruction,
reduced in memory to `environment_feature_disabled`, not from403 alone. The
same newly owned MOCK Connection was SYNCED before and after. Ownership lookup200
and scoped GraphQL reads worked; wrong credential on the same refresh endpoint/
Connection returned401, correct existing Environment key returned403 twice.
No preceding balance refresh was performed, excluding that ordering from these
reproductions. This is not evidence of an invalid key or a repair requirement.

The official [Transactions endpoint docs](https://www.quiltt.dev/api/transactions#trigger-a-transactions-refresh)
and linked [OpenAPI](https://api.quiltt.io/latest/rest.yaml), re-read2026-12-04,
state that Transactions Refresh beta must be enabled for the Environment through
Quiltt Support. The403 repair example is not exhaustive of actual feature gating.
The original earlier response body was intentionally discarded, so its literal
message cannot be established retroactively; that result is consistent with the
new direct reproduction. No202 transaction refresh or data freshness is claimed.

### Changes and safety

Reuse nonce-owned Profiles/Sessions, DPAPI journal, Mock-only guards and final
cleanup from the existing experiment helper. Added `diagnose-refresh`: requires
owned MOCK/SYNCED Connection, reads only Connection metadata,401 negative control,
one real-key POST, then same-ID status observation. No retries or feature changes.
On this endpoint's HTTP errors only, read at most16385 bytes and classify bodies
up to16384 bytes into a closed vocabulary. No raw instruction/message, request ID,
token, URL with identifiers or arbitrary provider code enters output. Unknown or
oversized/non-JSON403 remains unclassified; other endpoints still discard errors
without reading bodies. The ordinary refresh command now includes safe reason.
No product API/DTO/schema/accepted ADR or P0-08 interface changed; no migration.

### Actual verification (UTC,2026-12-04)

`Q` = `.venv/Scripts/python.exe scripts/experiment-quiltt-sandbox.py`, each action
with `--verified-sandbox --synthetic-disposable`. The existing verified Mock
Transactions Connector was supplied to `serve` through `--connector-id`; no
environment-specific IDs or loopback secret route retained in the report.

| Command / scenario | Exit / actual result |
|---|---|
| Baseline repository unittest discovery |0;33 tests, one existing Linux-only skip |
| Baseline `.venv/Scripts/python.exe scripts/probe-quiltt-sandbox.py --verified-sandbox --use-local` |0; invalid401 / real key404; DPAPI reload works |
| Initial fixed-host no-resource refresh control, random absent Connection |0 diagnostic execution; invalid token401 / real key404; no feature-gate conclusion from an absent Connection |
| `Q start` at15:31:48 |0;2 fresh synthetic Profiles,2 Sessions; ownership/identity checks passed |
| `Q serve` + actual Mock Bank Connector flow |connection-created, expected-profile=true; reserved `.invalid` email enrollment, no actual inbox/OTP/bank credentials; server stopped with Ctrl+C (host session exit1) and temporary tab closed |
| First `Q diagnose-refresh` |1, generic sanitized failure; no passing diagnosis claimed and exact failing stage was not logged |
| Read-only readiness/ownership inspection |0; own Profile200, one MOCK Connection SYNCED,2 accounts; no raw payload/identifier logged |
| `Q diagnose-refresh` at15:33:27 |0; valid key403, environment_feature_disabled, SYNCED before/after, same owned Connection |
| Diagnostic strengthened with explicit negative control; `Q diagnose-refresh` at15:34:09 |0; invalid credential401, real key403/environment_feature_disabled; SYNCED before/after, same owned Connection; no preceding balance refresh |
| `Q cleanup` at15:34:37 |0; both DELETE204, GET410, old Sessions401; tokens removed from journal |
| `Q purge-status` at15:35:49 |0; both404/all_purged; encrypted journal removed only after proof |
| `.venv/Scripts/python.exe -m unittest discover -s tests/repository -q` |0;37 tests, one pre-existing Linux-only skip;4 new diagnostic tests |
| `.venv/Scripts/ruff.exe check scripts/experiment-quiltt-sandbox.py tests/repository/test_quiltt_experiment.py` |0; passed |

Final `.venv/Scripts/python.exe scripts/check_repository.py --syntax` exited0
(374 text files, no hygiene/syntax findings); `git diff --check` exited0.
Local Markdown-target existence check on the five edited documentation files
exited0. These checks do not certify provider security or commercial eligibility.

New tests distinguish disabled Environment/unknown-scope feature, repair/state,
Mock/Sandbox unsupported and unknown403; malformed/oversized errors fail closed.
They verify body discard/stream closure, no private content in returned results,
no non-refresh body reads/stale reason, SYNCED/Mock prerequisite, negative-control
credential boundary and exactly one valid-key attempt. Full product/backend/web/
PG suites not rerun: no product runtime or schema changed, no historical test
presented as fresh provider evidence.

### Outcome, documentation and next prerequisite

The403 cause gap is resolved; successful Transactions Refresh remains blocked by
provider-side beta enablement for this Sandbox. Operator may request that exact
feature from Quiltt, then rerun on a fresh owned SYNCED Mock Connection. Do not
change/reissue keys, reconnect repeatedly or reinterpret this403 as invalid auth
or proof of a bad Connection. Respect202 async acceptance,409 busy and429 four-hour
per-Connection limit after enablement. No activation/support request made here.

Updated provider evidence matrix, experiment runbook, ROADMAP and this report;
preserved the previous unresolved403 checkpoint below as historical evidence.
P0-08 confirmation metadata also updated; accepted progress still10/16 (62.5%).
PLAN-01-001 must preserve conditional Environment capabilities and reason-aware
403 mapping; no accepted error/capability contract silently changed. PLAN-02-001
freshness limits remain. FinGoal/business/actual signed webhooks/commercial rights
and wider provider comparison still need evidence; no new phase/75% threshold.
No active test Profile, Session or harness remains; reusable local Sandbox key
remains DPAPI-protected. This result is ready for independent review.

## 2026-12-04 assigned follow-up — transaction refresh403 diagnosis plan

Maintainer assigned investigation of Quiltt Sandbox transaction-refresh403 and
recording cause/results. Base8cd7e7b, existing codex/p0-09-plaid-sandbox, preserved
archive metadata only. Baseline33 repository tests OK (one Linux-only skip),
DPAPI key auth401/404 OK. Full task acceptance/status and10/16 progress unchanged.
CR closure, P0-08 accepted contracts and PLAN-01-001/PLAN-02-001 remain applicable.

Official Transactions/OpenAPI docs say refresh is beta with per-Environment
enablement;403 also documents a Connection repair/error condition. Do not assume
which cause applies. An initial no-resource control on a random absent Connection
returned401 for invalid token and404 for the real key, so a real owned synthetic
MOCK Connection is necessary to distinguish prerequisites. No provider resources
created by that control and no raw error text/ID emitted.

Reuse the owned experiment/journal/cleanup and local loopback Connector harness.
Add bounded, allowlisted error classification for this endpoint only, never raw
provider messages/payloads/request IDs. Test a verified owned SYNCED Mock
Connection, compare same-key authorization/read controls and record status before/
after refresh. Investigate balance-refresh ordering if supported by evidence.
No production, feature/permission changes, paid access, new provider credential,
support message, deployment or other task. Cleanup all own Profiles and verify
purge; document unresolved provider-side prerequisites honestly. Documentation
impact: provider matrix, experiment runbook, ROADMAP and this report. No product
runtime/schema/interface changes or migration; independent review still required.

## 2026-12-04 submission — Quiltt synthetic experiment results

Scope requested by maintainer: Quiltt synthetic data in Sandbox and durable results.
Basef65408d; existing codex/p0-09-plaid-sandbox. No other task/phase, provider
adapter, deployment or paid/live access. Full P0-09 remains `blocked`/incomplete,
not review/completed: comparative/FinGoal/commercial and remaining test gaps below.
This bounded submission is ready for independent review, not self-acceptance.

### Actual environment and reuse

Verified matching Dashboard SANDBOX / Mock Data configuration and local DPAPI
credential. Successful API responses checked Quiltt-Version2026-04-01; linked
official OpenAPI fetched and authenticated type introspection inspected. Existing
P0-08 source/acceptance atda9e59c and canonical money model inspected without
merging runtime or modifying its contracts. Two fresh own UUID/nonce Profiles;
name-only creation, no PII, two Session tokens. No pre-existing Profile financial
records were read or modified by this experiment.

New scripts/experiment-quiltt-sandbox.py reuses the access helper and DPAPI.
Fixed endpoints, no redirect/proxy,15s request bound/2MiB response cap, no unsafe
YAML loading, no POST-create retries. Encrypted ownership/session journal is
written before mutation. Failed start attempts only owned cleanup; later staged
work is explicitly recovered/cleaned from that journal. No financial payloads,
monetary values, customer identifiers, token/cursor or upstream message in logs.

Dashboard preview required email authentication. Used official CDN Connector SDK
on a temporary random-path/port loopback-only harness, with A's Session alone,
CSP/no-store/no-referrer and no request logs. Selected existing Mock Data / Account
Balances & Transactions Connector. Preauthenticated enrollment accepted a reserved
`.invalid` synthetic email, no email OTP or real inbox/bank login. Mock Bank
authorization succeeded; callback matched A. Harness closed/stopped after repair.
No public infrastructure, webhook subscription, Account Numbers or deployed secret.

### Exact checks and actual results (UTC, 2026-12-04)

For experiment rows below, `Q` means the exact command prefix
`.venv/Scripts/python.exe scripts/experiment-quiltt-sandbox.py`; every action was
called with `--verified-sandbox --synthetic-disposable`. `serve` additionally used
the existing verified Mock Transactions Connector via `--connector-id`; its
environment-specific value and ephemeral URL are intentionally not retained here.

| Command / scenario | Exit / result |
|---|---|
| Baseline `.venv/Scripts/python.exe -m unittest discover -s tests/repository -q` |0;20 tests, one existing Linux-only skip |
| Baseline `.venv/Scripts/python.exe scripts/probe-quiltt-sandbox.py --verified-sandbox --use-local` |0; invalid-token401 / key404, local credential reload verified |
| `Q start` at15:11:12 |0;2 synthetic Profiles,2 Sessions, Profile identities matched |
| `Q serve` + actual browser Mock Bank flow |Callback connection-created, expected-profile=true; one MOCK Connection created; temporary process stopped with Ctrl+C (host session exit1) |
| Initial `Q snapshot` |1; blanket rejection of GraphQL errors treated the actual cross-Profile NOT_FOUND denial as experiment failure. Diagnostic emitted only code/path/counts, no provider message or payload |
| Corrected `Q snapshot` at15:17:39 |0;1 SYNCED MOCK Connection,2 accounts/2 balances,4 numeric balance fields null; DEPOSITORY/INVESTMENT,USD;168 POSTED records,7 pages;24 positive CREDIT/144 negative DEBIT, no zero/pending; exact Decimal parse and sign consistency;706-day observed sample span |
| Same snapshot isolation/stability |B empty; B lookup of A Account returns HTTP200/account:null/NOT_FOUND at account path; repeated A Account IDs stable; all transaction IDs unique and scoped to returned Accounts |
| `Q refresh` at15:17:40 |0 command execution; balance refresh202 accepted; transactions refresh403. No freshness/completion or successful transaction-refresh claim;403 reason/entitlement not established |
| `Q simulate-error` at15:17:42 |0; successful sandbox-only mutation -> ERROR_REPAIRABLE |
| Restarted `Q serve` + actual Connector reconnect |Callback reconnected, expected-profile=true; only Mock Bank flow using the journaled Connection reference; stopped with Ctrl+C (host session exit1) |
| `Q snapshot` at15:19:07 |0; SYNCED, same2 accounts/168 transaction identities, same7 pages/counts/unknowns; encrypted ID digest matched prior snapshot |
| `Q revoke-control` at15:19:09 |0; B Session revoke204, old token401; A remained authorized |
| Initial `Q disconnect` |1 after enqueue: immediate terminal-state assertion was premature. Mutation was not resubmitted; subsequent own-Profile read observed provider/status DISCONNECTED |
| `Q verify-disconnect` at15:19:55 |0; DISCONNECTED,2 accounts/168 transactions retained. Disconnect demonstrably differs from deletion |
| `Q cleanup` at15:19:57 |0; both owned DELETE204, GET410, old Session401; tokens removed from encrypted journal |
| `Q purge-status` at15:21:02 |0; both GET404, all_purged=true |
| Final `Q purge-status` at15:23:21 |0; both404 again; encrypted recovery journal removed only after proof of purge |
| `.venv/Scripts/python.exe -m unittest discover -s tests/repository -q` after final helper changes |0;33 tests, one pre-existing Linux-only skip;13 new experiment boundary/recovery/decimal/pagination/denial/lifecycle cases |
| `.venv/Scripts/ruff.exe check scripts/experiment-quiltt-sandbox.py tests/repository/test_quiltt_experiment.py` |0; passed (initial two unused imports corrected before resource creation) |
| `.venv/Scripts/python.exe scripts/check_repository.py --syntax`; `git diff --check` |0/0; hygiene/syntax and whitespace passed; not a security certification |

Final hygiene scanned374 text files. A local Markdown target-existence check on
the four edited runbook/provider/report/scripts-index documents exited0; no
missing local link. No secret or synthetic provider identifier added to the diff.

The denial fix permits only explicit account:null and NOT_FOUND at the account
path; unrelated GraphQL errors/partial data remain failures and have negative
tests. Disconnect helper now performs at most three read-only observations after
the queued mutation, never repeats it to force success; deterministic test covers
the asynchronous case. The initial failures remain recorded, not converted into
passing historical runs. Request/ownership guards, live-provider rejection,
cleanup continuation/provenance, real DPAPI storage tests and pending-vs-purged
states are covered. No product/backend/frontend/PG code/schema changed; historical
product suites were not rerun or misrepresented as current provider evidence.

### Acceptance mapping, limitations and handoff

TEST-001 official source/version evidence and TEST-002 synthetic create/connect/
account/balance/transaction read are demonstrated for Quiltt Mock. TEST-004 covers
repair, session revoke, disconnect and Profile purge; actual signed webhook
delivery/replay and a successful transaction refresh remain untested/unresolved.
TEST-003 business/FinGoal not demonstrated: no ownership inference from account
kind, enrichment/confidence/category invented or tax claim. TEST-005 partial:
exact JSON amounts, nulls, IDs, sign/status and bounded Relay paging observed;
pending transitions, modifications/removals, liability limits, FX/exponents and
incremental/history-coverage semantics still require further isolated evidence.
TEST-006 costs/white-label/retention/derived-data/AI rights unvalidated.

Provider Profile isolation is not proof of FinCopilot tenant/workspace/source
authorization. See docs/providers/quiltt.md for the P0-08 mapping matrix: debit-
negative signs, unknown balances, GraphQL error classification, disconnected
provider discriminator, page cursor vs checkpoint and absent enrichment. No
accepted interface changed; mapping/integration and full comparative deliverables
remain pending. No provider selection or live banking entitlement inferred.

Documentation lifecycle: update Quiltt provider evidence matrix and primary links,
access/experiment runbook, scripts index and ROADMAP; add helper plus tests. No
migration/rollback data action required in the product. Temporary harness gone,
both test Profiles purged, journal removed; reusable Sandbox key remains DPAPI-
protected/ignored locally. Missing actual webhook receiver/secret is a later
explicitly authorized isolated test prerequisite, not a passing test or request
to expose the existing review service. No active provider resource remains.
Accepted progress10/16 (62.5%), excluding P0-09. PLAN-01-001/PLAN-02-001 unchanged
except this added evidence; no75% threshold, next phase approval or deployment.

## 2026-12-04 assigned continuation — Quiltt synthetic experiment plan

Maintainer assigned Quiltt synthetic Sandbox experiments and recording results.
Basef65408d, existing codex/p0-09-plaid-sandbox, clean except preserved archive
metadata. P0-08 acceptance/contracts atda9e59c inspected without merging runtime.
CR gate closed; tenant/source/consent invariants unchanged. No provider adapter,
deployment, paid access, real institution or unrelated task is authorized.
Baseline repository tests:20 tests OK, one existing Linux-only skip; current local
Quiltt DPAPI key auth401/404 OK. ADR-013 is reserved, not an accepted selection.

Reuse the access helper/DPAPI and accepted exact-money/null/error conventions.
Add an isolated opt-in experiment helper: two owned synthetic Profiles (data and
empty isolation control), minimum metadata/no PII; create Sessions; connect only
Quiltt Mock Data through supported Dashboard/Connector UI if available. Read only
these Profiles' minimum account/balance/transaction fields, bounded pagination,
cross-Profile denials, session invalidation, supported refresh/disconnect and
profile deletion. Persist only encrypted ownership/session recovery state; no
payload/account IDs or monetary values in output. Always preserve recovery on
partial failure and verify ownership before cleanup; distinguish204 deletion,
410 purge-pending and404 purge-complete. Record unavailable cases honestly.

Official Core Concepts, API/versioning/OpenAPI, Sessions, Accounts, Balances,
Transactions, pagination and GraphQL schema inspected. Key version2026-04-01;
runtime introspection exposes MOCK and connectionSimulateError, but no public
connectionCreate mutation. GraphQL Float amounts require exact JSON Decimal
parsing; no financial aggregation or fabricated enrichment/business coverage.
Documentation impact: update Quiltt evidence matrix, access/experiment runbook,
scripts index and ROADMAP. Full provider comparison/FinGoal/commercial work remains
outside this bounded continuation. PLAN-01-001/PLAN-02-001 mapping/coverage risks
remain; accepted10/16, no75% gate. No schema/data migration or product rollback.

## 2026-12-04 follow-up — Quiltt Sandbox API access verified

Maintainer explicitly requested autonomous use of the already visible existing
Sandbox key. Same bounded P0-09 scope and branch; base5438a94. Authentication and
mock-mode Dashboard evidence from that revision remain applicable; no new key,
scope grant, production access, adapter, Profile or financial read was requested.

The page-evaluation context could not access WebCrypto, but the automation runtime
provided standard WebCrypto. Visible DOM text was kept transient, encrypted using
RSA-OAEP/SHA-256 with a locally generated one-use public key, and cleared from its
temporary variable; tool output contained ciphertext only. Private transfer key
was Windows DPAPI-protected locally and removed after use. Local decryption never
printed plaintext. Dashboard secret was hidden again. The unused input terminal
was closed by its exact owned helper command, no operator input required.

First auth probe failed closed: invalid-token control returned403 with the default
urllib client identity; the actual key request was not sent or stored. An explicit
truthful `FinCopilot-Sandbox-Access-Probe/1.0` User-Agent returned401. Added that
header to the helper and its request-boundary test; no status/assertion relaxed.
Retried protected import: invalid token401, actual Sandbox key404 on a fresh random
absent Profile; exit0. Only then persisted current-user Windows DPAPI ciphertext
under ignored artifacts. No Profile was listed/created/deleted, Session issued,
financial field read or response body/header logged. No deletion cleanup needed.

At2026-12-04T15:04Z `.venv/Scripts/python.exe scripts/probe-quiltt-sandbox.py
--verified-sandbox --use-local` exited0 and repeated401/404 after actual DPAPI
reload. `git check-ignore artifacts/quiltt-sandbox.private.json` exited0. Local
credential is available for later explicitly scoped Sandbox work; it has not been
sent to the deployed review environment. Local secret file ACL restricted to the
current Windows user. No secrets/Environment/key/Profile IDs in tracked evidence.

Final checks on this change: unittest repository discovery exit0 (20 tests,
one pre-existing Linux-only skip), repository `--syntax` exit0 (372 files),
targeted Ruff exit0 and whitespace exit0, using the exact commands recorded in
the preceding checkpoint below. An initial icacls grant could not resolve a bare
numeric SID; retry with its documented `*SID` form succeeded, inheritance disabled
and exactly one current-user rule verified. A further `--use-local` auth run after
that ACL change also exited0 with401/404. No product/DB/runtime suites rerun for
this standalone access-helper/docs change; no provider functionality inferred.

Documentation impact: current provider note/access runbook and ROADMAP updated;
historical failed attempts and terminal handoff below preserved. Accepted count
remains10/16 (62.5%); P0-09 full comparison/canonical/lifecycle/business/rights work
remains incomplete/blocked, not accepted. PLAN-01-001/PLAN-02-001 scope and separate
phase/deployment gates are unchanged. No new implementation task dispatched.

## 2026-12-04 follow-up — authenticated Quiltt Sandbox; hidden-input handoff

Maintainer explicitly requested checking the authenticated in-app Dashboard and
continuing Sandbox access setup. Scope: existing Sandbox credential, local
read-only auth probe; no adapter, new key, banking connection or deployment.
Base9348396 on existing codex/p0-09-plaid-sandbox. Archive metadata preserved.

Observed Dashboard Sandbox mode, Profiles1/50 and enabled Quiltt Mock Data.
An existing server key uses API version2026-04-01; no new key or Production
request. Secret output remained suppressed during a brief reveal; it was hidden
again. A protected DOM-to-local export attempt could not use browser WebCrypto;
no plaintext was emitted or persisted and no key was transferred. Its unused
local encrypted transfer key is discarded. Authentication and Profiles primary
docs were rechecked; no new speculative pages or llms.txt bypass.

New scripts/probe-quiltt-sandbox.py accepts hidden interactive input and an
explicit exact-key Sandbox verification flag. Fixed HTTPS API host, no proxies,
redirects or input URL; at most two12s GETs for the same random absent Profile ID.
An invalid credential must produce401 before the real-key request; only404 for
that real key passes. It does not list existing Profiles, create billable/test
resources, issue Sessions or read financial records. Bodies/headers/IDs/provider
messages are never logged; there is no auth/data capability claim from fixtures.
Optional save happens only after success, with Windows current-user DPAPI in
ignored artifacts; an existing configuration is never overwritten. No migration;
rollback removes only the local helper/config if needed, no provider deletion.

Five targeted tests passed on Windows, including actual synthetic DPAPI roundtrip,
no-overwrite, scope-before-input/network, fixed GET destination, safe failures,
negative auth and401/404 pairing. Ruff passed. Actual Quiltt API probe is **not
run**: remaining handoff is existing-key input in the prepared terminal. No
Quiltt key is requested in chat. Key storage is not claimed complete.

Final local checks (Windows, exit0 each):
`.venv/Scripts/python.exe -m unittest discover -s tests/repository -q` —20 tests,
one pre-existing Linux-only skip; `.venv/Scripts/python.exe
scripts/check_repository.py --syntax` —372 text files, no hygiene errors;
`.venv/Scripts/ruff.exe check scripts/probe-quiltt-sandbox.py
tests/repository/test_quiltt_sandbox_probe.py` and `git diff --check` —passed.
No product/runtime/schema changed, so historical backend/frontend/PG checks were
not rerun or presented as fresh provider evidence.

Documentation lifecycle: update provider evidence, access runbook and scripts
index with actual mode/secret/network boundaries. No financial contracts changed.
P0-09 remains blocked/incomplete for full comparison, lifecycle, canonical and
commercial/white-label evidence. Accepted progress10/16 (62.5%); prior
PLAN-01-001/PLAN-02-001 proposals and separate phase/deployment gates remain.
No independent acceptance or new75% threshold. Historical checkpoints follow.

## 2026-12-04 follow-up — P0-08 accepted; Quiltt access preparation

Maintainer accepted the previously named P0-08 sourceda9e59c and requested reading
Quiltt Core Concepts/targeted docs and access to sandbox.quiltthub.com. P0-08
acceptance is now recorded against da9e59ca7e4dcf8d6b78f15f0d9709373e1941e4;
its typed contracts were inspected in that preserved source, not silently merged
into this branch. Full P0-09 remains blocked by actual Quiltt access and the
remaining comparative/interface/lifecycle/commercial evidence, not the prior
P0-08 approval blocker. This request is not acceptance of the incomplete P0-09.

Core Concepts read successfully. Only Profiles and Authentication were fetched
for access/credential scope; the supplied llms.txt index was unavailable and no
full crawl performed. Sandbox QuilttHub displays a demo Connector welcome; the
official Dashboard displays Email/Log In/Sign Up. No form was submitted, account
created, terms accepted, key generated or Quiltt API called. A plugin search
found no Quiltt plugin; a scoped vault lookup did not complete before bounded
cancellation, so no credential/empty-vault claim. Actual authentication is the
next required manual step, followed by confirming SANDBOX mode and safe key
provisioning. See docs/providers/quiltt.md and docs/development/QUILTT_SANDBOX.md.

Current accepted count10/16 (62.5%), excluding P0-09. PLAN-01-001/PLAN-02-001
lookahead remains applicable;75%/phase closure is not reached. No runtime code,
schema, deployment, bank facts or credentials changed. Current live releaseccf448c
still reflects its own published snapshot; local acceptance metadata is separate.
Quiltt's documented Environment/Profile token scopes must be reconciled with
per-source authorization under PLAN-01-001 before any Phase1 adapter/session
exposure; no accepted contract was silently changed. Metadata validation:
2 targeted acceptance/reopening tests passed (1.54s); repository syntax/hygiene,
Ruff and whitespace checks passed. No Quiltt experiment is reported as passed.
The original preliminary Plaid submission below is preserved as historical evidence.

Status: `blocked` for full P0-09 readiness/acceptance; authorized preliminary
Plaid checkpoint delivered. Independent review pending. Date:2026-12-04.
Base:a5313bc8ea0a3813229578cc92dbf311e89864fd. Branch:
`codex/p0-09-plaid-sandbox`; same existing checkout, no other active claim.

## Authorization, dependencies and baseline

Maintainer requested Plaid Build Kit, supplied test access, completed Plaid OAuth
in Chrome and explicitly instructed «Продолжай с sandbox». This assigns the
Plaid-only sandbox investigation/setup portion of P0-09. Accepted P0-01 satisfies
the start dependency. P0-08 remains review on sibling sourceda9e59c, so full P0-09
readiness/acceptance is unavailable. No P0-08 acceptance, full adapter, provider
selection, new phase, public deployment or real bank-data access is inferred.

Reuse existing modular-monolith boundaries, canonical exact financial model,
approved tenant/source contracts and existing deployment isolation. No runtime
code, schema, credentials on review VM or existing public release will change.
Archive metadata remains untracked/preserved. Baseline repository scan/branch
were inspected; no existing Plaid adapter, SDK or provider research directory.
Prior Phase0 tests and release proofs remain historical, not sandbox evidence.

## Pre-implementation plan and documentation impact

1. Verify configured https://mcp.plaid.com/mcp and OAuth developer scope without
   inspecting production data. Keep credentials in Codex's managed store, never
   logs/source; old callback timeout is a failed setup attempt, not a successful
   account-access test.
2. Inspect only MCP tool metadata. Current chat does not expose newly added tools;
   use a transport-only managed Codex inventory (no new agent/thread/model run).
   Record actual Build Kit tools and distinguish guidance/configuration from
   Sandbox API execution.
3. Implement a small isolated opt-in Sandbox-only probe, no product adapter.
   Read credentials without echo, verify endpoint/no redirect, create only an
   explicitly synthetic test Item, check accounts/balances and bounded change
   pagination, and remove the Item in finally. No payload/account/token logging.
4. Record sanitized outcomes, cleanup and unsupported/unknown features. No
   switching to Production, real Link flow, bank credentials or paid signup.
5. Create docs/providers/plaid.md and a sandbox runbook; update manifest/report/
   roadmap factual checkpoint. Full provider comparison/cost/ADR-013 remains
   deferred until assigned scope/prerequisites/evidence allow it.

No migration or public API/client/UI change. Probe rollback is cleanup of only
its own disposable Sandbox Item; never reset databases or remove another Item.
Actual endpoint fields/product access must be verified, not inferred from OAuth.

## Initial setup evidence

- Original `codex mcp add plaid --url https://mcp.plaid.com/mcp` saved the server,
  but timed out waiting for localhost callback (exit1). No false logged-in claim.
- Repeated `codex mcp login plaid` after maintainer Chrome sign-in exited0;
  `codex mcp list --json` reports enabled/oauth. Callback already consumed; no
  replay and no code/token saved in this report.
- Protected-resource metadata advertises resource https://mcp.plaid.com/mcp,
  issuer https://api.dashboard.plaid.com and scope mcp:developer.
- Codex CLI0.173.0-alpha.4.1 managed MCP inventory exited0 and returned six tools:
  build_workflow, build_guidance, build_check_acceptance, build_feedback,
  dashboard_list_clients, dashboard_get_state. Catalog inspection is not a tool
  invocation, provider-data read or product-entitlement validation.

## Planning and handoff

Accepted Phase0 progress remains9/16 (56.25%). This preliminary task cannot be
projected as accepted until hard P0-08 acceptance and all full P0-09 criteria pass.
PLAN-01-001/PLAN-02-001 assessments from P0-13 remain applicable: Phase1 provider
contracts, consent, cursor/source scope and canonical mapping need reconciliation;
Phase2 coverage/freshness/currency rules remain provisional. No75%/closure gate.
Plaid-only evidence must not be treated as Quiltt/FinGoal validation or provider
selection. Existing review/synthetic releaseccf448c is outside this change set.

## Implemented checkpoint and validation

New scripts/probe-plaid-sandbox.py is a standalone opt-in probe, not an adapter.
Fixed HTTPS Sandbox host, explicit version2020-09-14, public synthetic test
institution, closed paths, no credential overrides/proxy/redirect, bounded
response/time/page/retry budgets and hidden interactive input. Credentials/tokens
remain in process memory; only safe codes/counts/status are returned. No SDK,
new dependency, financial DTO/API/client/UI, migration or deployment change.
JSON monetary numbers use Decimal/int, nulls remain unknown; no aggregation.
Cleanup removes only the newly created test Item in finally and checks revoked
access. A creation/exchange ambiguity or abrupt process loss is honestly unknown
cleanup; manual inspection must stay within this disposable Sandbox workflow.

| Command / scenario | Exit | Actual result |
|---|---|---|
| `codex mcp login plaid`; sanitized `codex mcp list --json` |0/0|OAuth success; enabled/o_auth; scope mcp:developer; original timed-out attempt remains failed |
| Transport-only local Codex app-server initialize + `mcpServerStatus/list` for plaid |0|6 Build Kit/Dashboard tool definitions; no model/thread/agent run or private Dashboard tool invocation |
| First `.venv/Scripts/python.exe scripts/probe-plaid-sandbox.py --synthetic-disposable` |1|14 accounts,48 additions,1 current page set,18 unknown balance fields; own Item removal succeeded, but post-removal verifier accepted only INVALID_ACCESS_TOKEN and reported false |
| Corrected identical command |0|At2026-12-04T14:17:56.271011Z:14 accounts,16 additions,0 modified/removed,1 current page set; exact balance/transaction parsing;18 unknown balance fields; own Item removed, next accounts read rejected with ITEM_NOT_FOUND |
| `.venv/Scripts/python.exe -m unittest discover -s tests/repository -q` |0|15 tests,1 pre-existing Linux-only skip;8 new probe boundary/privacy/cleanup/decimal/pagination cases passed |
| `.venv/Scripts/ruff.exe check scripts/probe-plaid-sandbox.py tests/repository/test_plaid_sandbox_probe.py` |0|Passed after fixing an initial semicolon style error; no assertion weakened |
| `.venv/Scripts/python.exe scripts/check_repository.py --syntax`; `git diff --check` |0/0|Repository hygiene/syntax/secret heuristics and whitespace passed, not a security certification |
| Windows targeted progress-snapshot acceptance/reopening tests |0|2 passed; accepted count9/16 and independent-prerequisite checks preserved |
| Manifest safe-load unique IDs/status/spec paths/dependency DFS and new document links |0|Passed; no missing specification or dependency cycle |

The new tests verify foreign URL/query/credential-override rejection before any
network call; provider message/ID suppression; Sandbox-only versioned target and
exact Decimal parsing; cleanup after a failed read; null preservation; no pass
on failed removal or unrelated post-removal rate limiting; pagination mutation
discard/restart from the original cursor; hard page bound. Existing backend/
frontend/real PG suites were not rerun because no product/runtime/schema changed.
Those historical tests are not presented as new sandbox evidence.

Initial failed revocation assertion was corrected from documented semantics:
https://plaid.com/docs/errors/item/#item_not_found explicitly covers previously
removed Items. The new run observed that exact error. No error response payload,
request/account/Item ID, cursor, amount, key, access token or callback code is
retained in source/report. Both test Items reached successful removal; successful
cleanup is not a promise about provider retention/backup/derived-data rights.

## Acceptance evidence and remaining blockers

| Criterion / test | State / evidence / next action |
|---|---|
| P0-09-TEST-001 official evidence | Partial: dated primary Plaid docs in docs/providers/plaid.md; Quiltt/FinGoal not investigated in this assigned scope |
| P0-09-TEST-002 synthetic accounts | Demonstrated for Plaid-only API create/exchange/read/dispose; no UI/real bank flow |
| P0-09-TEST-003 business/enrichment | Not run; default test account count is not business coverage or Enrich evidence |
| P0-09-TEST-004 webhook/lifecycle | Disposal and access invalidation demonstrated; webhook signature/receiver, refresh/reconnect and remaining lifecycle cases not run |
| P0-09-TEST-005 canonical mapping | Partial current sync/decimal/null semantics; mutation handling tested with deterministic fixture; real modification/removal/pending/currency/exponent/source mapping not validated against accepted P0-08 |
| P0-09-TEST-006 costs / WL-22 rights | Not validated; no pricing quote, commercial commitment, embedded/retention/AI/derived-data approval or provider-selection ADR |
| Hard prerequisite P0-08 | Maintainer acceptance required against sourceda9e59c; remains review and its runtime abstraction is not integrated into this branch. No silent acceptance or contract workaround |
| Build Kit callable tools | Current chat lacks hot-loaded tool handles; inventory/auth verified through managed transport. Workflow/acceptance verdict and Dashboard configuration were not called or inferred. Next client refresh may expose tools |
| Independent acceptance | Full P0-09 cannot be marked review/completed from this checkpoint; no acceptance requested or invented |

## Documentation lifecycle and safe next action

| Trigger | Document / action | Result / owner |
|---|---|---|
| New provider experiment | docs/providers/plaid.md | Dated documented/demonstrated/unknown distinctions and primary links; P0-09/P0-11/Phase1 review |
| New secret/network/cleanup boundary | docs/development/PLAID_SANDBOX.md | Hidden input, fixed host, no production/redirect, deletion limits, errors and exact commands |
| Development command/checkpoint | scripts/README.md, phase manifest/report, ROADMAP | Updated actual bounded work and full-readiness block; accepted count9/16 unchanged |
| Complete provider pack/ADR-013 | Existing full P0-09 spec | Deferred pending accepted abstraction, wider assigned scope/access and real comparative/commercial/lifecycle evidence; no empty speculative documents |
| Deployment/canonical financial architecture | Existing runbooks, ADR-014 and financial contracts | No change needed; current review runtime/DB/secrets untouched |

Required documentation for this limited checkpoint is supplied. Full task
documentation/comparison/security evidence remains incomplete and blocks full
acceptance. No active claim/process remains at handoff. Next safe action:
independent P0-08 review/acceptance, then verify its actual interfaces and resume
full P0-09 under authorization. Do not dispatch a provider adapter, Phase1 or
another implementation task automatically. The supplied production secret was
not used; sandbox credentials were not persisted, and no new secret is requested
in chat. Replacing exposed credentials is an operator action in Plaid Dashboard.
