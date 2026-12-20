# P2-25 — Plaid Sandbox integration

Status: completed by maintainer acceptance on 2026-12-20 for the isolated Plaid-through-Quiltt read and replay. Phase: 2. Criticality: critical.

This scope decision supersedes the original combined completion criteria below.
See [run 17](reports/P2-25_REPORT.md) for evidence. The direct route and
supplied-key compatibility move to [PLD-DIRECT-01](PLD-DIRECT-01.md).
The original matrix remains traceable. Unverified cases retain their
actual outcomes for P2-24 and independent P2-52 review.
Source of status: [manifest](implementation.yaml). Date: 2026-12-08.

## Objective and functional requirements

Implement and verify read-only Plaid Sandbox connectivity directly and through
Quiltt, using the existing canonical financial pipeline and authorized UI. Apply
the same connection, data, lifecycle and security evidence requirements as the
[MX/Finicity plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md), including QMF-01–18.
Record three independent results:

1. **Direct supplied-key access:** the maintainer-supplied Sandbox Client ID/secret
   authenticate with `https://sandbox.plaid.com`, permitted read-only products and
   synthetic institutions. Create/exchange a synthetic Item and clean it up.
2. **Plaid through Quiltt:** a Plaid-only owned Sandbox Connector connects through
   the hosted flow and our backend verifies the actual upstream, scoped inventory
   and canonical import. A generic Quiltt success or another upstream is insufficient.
3. **Same supplied keys through Quiltt:** determine whether the actual Quiltt
   Sandbox configuration supports customer-supplied Plaid Sandbox keys. If supported,
   prove the configured credential identity through sanitized configuration and
   real connection evidence. A working Quiltt-managed Sandbox connection does not
   prove that the supplied keys were used. If unsupported or inaccessible, record
   the actual limitation and needed configuration/support evidence; do not report
   a pass or substitute Production keys/environment.

Use backend-only `PLAID_CLIENT_ID`, `PLAID_SECRET` and `PLAID_ENV=sandbox`.
Credentials were supplied by the maintainer; their values and validity are not
repository evidence. No connection or credential test is claimed by this spec.

## Context and prerequisites

Read [pack](README.md), [reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase spec](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md),
[prior Plaid probe](../../providers/plaid.md),
[Quiltt integration](../../providers/QUILTT_INTEGRATION.md) and accepted
ADR-014/016/018/019/020/021/022/023 plus applicable ingestion/privacy contracts.

Recommended dependencies: P2-01 and P2-02. Reuse the shared capability/connect/
evidence work of P2-28–30 where available; do not assume it implements Plaid.
Dependencies are advisory under the maintainer amendment. Current-source
reconciliation, approved Phase02 execution and actual consent remain required.
This planning assignment does not start implementation or hosted experiments.

## Internal milestones, without new task IDs

Keep P2-25 as one tracked task with separately reviewable receipts: A direct
supplied-key capability; B Quiltt-Plaid and same-key verdict; C canonical adapter/
connect acquisition; D authorized API/UI and data manipulations; E QMF/security/
privacy regressions and owned cleanup. Partial milestones stay in_progress or
blocked as appropriate; none is the full task completion. Do not add task IDs or
hide missing hosted evidence behind a completed credential probe.

## Pre-implementation audit and execution

1. Pin code, installed schema/API, isolated Sandbox resources and test identities.
   Verify current secret custody without displaying values. Inspect the existing
   provider registry, source mappings, initial/incremental sync, worker, webhook,
   balance and privacy seams; classify reuse/adapt/missing/conflict in the report.
2. Verify owned configuration and read-only product rights, budgets and supported
   Sandbox operations. Pin API version, schema and exact transport origins.
   Reject PROD/unknown, HTTP redirects to unapproved hosts and unsolicited proxies.
   No Auth/account-number, Identity, payments or unnecessary personal data products.
3. Establish the three independent access results above. Use bounded timeouts,
   retries/pages and synthetic institutions. Capture sanitized status/error category,
   test time, route and source revision; redact tokens, keys and private payloads.
4. Reuse the canonical ingestion/store rather than a second financial ledger.
   Any direct adapter follows accepted provider/domain boundaries, namespaced
   Item/account/transaction mappings, server authorization and default-off activation.
   Reconcile a direct transport contract explicitly; do not make a direct Item look
   like a Quiltt Profile. No arbitrary token import or sharing across profiles.
5. Demonstrate hosted connect, verified discovery/selection, initial/backfill/
   incremental sync, canonical persistence and our authorized API/UI on each route.
   Distinguish raw API feasibility from completed application integration.
6. Run data/lifecycle parity below, preserve source facts and classifications,
   document unsupported hosted cases separately from fixtures, then dispose only
   test resources created by this run. Record actual cleanup and retained records.
7. Update tests, contracts, API/client where affected, runbooks, privacy/retention,
   report and manifest. P2-23/24 integrate the result; P2-52 reviews phase closure.

## Data manipulations and financial invariants

Manipulation means controlled synthetic changes upstream or explicit local
classification/allocation actions. Do not overwrite original bank facts.

- Discover/select multiple synthetic accounts; acquire balances, initial history,
  paginated backfill and incremental updates. Preserve unknown balances, exact
  currency/minor units, source timestamps, coverage and incomplete/stale states.
- Exercise supported synthetic additions, modifications, removals, pending-to-posted
  transitions and refresh/reconnect. Direct sync must handle complete cursor batches,
  restart pagination after mutation and never advance a cursor after partial failure.
  Quiltt delivery uses its verified contract, not an assumed Plaid cursor API.
- Repeated callbacks, pages, refreshes, webhooks, jobs and crash recovery must not
  duplicate facts or financial contributions. Missing pages/snapshots are not deletion.
- Test local category/purpose changes, user confirmation, allocations and protected
  decisions across source revisions, using the same authorized application flows
  as MX/Finicity. Allocation totals reconcile exactly; changed amounts trigger
  revalidation. Provider enrichment must not overwrite confirmation.
- Keep direct Plaid and Quiltt-Plaid namespaces distinct. Connecting the same bank
  through two routes must not merge identities heuristically or double-count a
  selected financial contribution. Confirmed source selection and continuity
  evidence govern overlap; matching amount/date/merchant is insufficient.
- Refresh/repair/cancel/expiry/outage, disconnect, consent revocation, history
  preservation, export/erasure/restore are separate verified outcomes. Recheck
  consent before provider work and persistence; revoked queued work cannot write.
- Tenant/member/admin/recipient/foreign Profile and stale callback negatives apply
  to both routes. No tenant/system administrator financial bypass. Test actual
  non-bypass PostgreSQL RLS and foreign-object denial.
- Signed notifications/replay and worker evidence use the appropriate route's
  verified contract. A direct webhook receiver or new ingress requires separately
  authorized operational scope; fixture signatures are not hosted delivery proof.

## Test scenarios and acceptance criteria

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-25). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| PLD-01 | PLD-01 source requirement | Supplied-key direct Sandbox authentication, synthetic Item connect/read and owned cleanup; missing/invalid/environment-negative checks without leaking values |
| PLD-02 | PLD-02 source requirement | Real Plaid-only Quiltt Sandbox hosted connect, backend upstream/inventory verification and our scoped import/UI |
| PLD-03 | PLD-03 source requirement | Actual same-key Sandbox configurability and use through Quiltt, or explicit unsupported/blocked finding; managed-key success kept separate |
| PLD-04 | PLD-04 source requirement | Account/balance/history/sync parity: pagination/restart, supported source changes, exact Money/provenance, no partial cursor commit |
| PLD-05 | PLD-05 source requirement | Local classification/confirmation/allocation, revision preservation and duplicate-route source-selection invariants |
| PLD-06 | PLD-06 source requirement | Cross-tenant/role/Profile/subset/consent/race/RLS negatives, protected tokens and scrubbed logs/exports |
| PLD-07 | PLD-07 source requirement | Actual permitted repair/disconnect/revoke/outage/webhook/worker and privacy lifecycle; fixture-only cases explicitly identified |
| PLD-08 | PLD-08 source requirement | Mock, MX/Finicity and old-client regressions; additive migration/rollback or forward-fix proof if needed; complete per-route QMF matrix and cleanup |
| QMF-01 | QMF-01 source requirement | Actual key/Environment/Connector is owned SANDBOX; PROD/unknown/wrong origin refused |
| QMF-02 | QMF-02 source requirement | Real hosted SDK exit plus backend-verified expected origin/Profile/inventory, MX and Finicity separately |
| QMF-03 | QMF-03 source requirement | Discovery/selection -> source binding -> initial import -> canonical authorized API |
| QMF-04 | QMF-04 source requirement | Exact amount/currency/date/provenance and current/available/credit/null balance semantics |
| QMF-05 | QMF-05 source requirement | Pagination/backfill/resume with honest fixture volume/date coverage; no invented24-month result |
| QMF-06 | QMF-06 source requirement | Callback/job/page/webhook replay, crash and uncertain mutation do not duplicate effects |
| QMF-07 | QMF-07 source requirement | Available pending/posted/correction/removal cases preserve identity and decisions; distinguish fixture-only coverage |
| QMF-08 | QMF-08 source requirement | Actor/tenant/Profile/subset/source/admin/stale callback and consent-loss negatives, including real non-bypass RLS |
| QMF-09 | QMF-09 source requirement | Supported expiry/cancel/repair/disconnect/revoke, preserved history and no silent origin substitution |
| QMF-10 | QMF-10 source requirement | Provider/enrichment outage preserves permitted local history with qualified freshness |
| QMF-11 | QMF-11 source requirement | ADR-020 confirmation protected; independent FinGoal path, no MX Enrichment activation |
| QMF-12 | QMF-12 source requirement | Same-account/origin overlap deduplicated only with verified continuity evidence |
| QMF-13 | QMF-13 source requirement | Actual login -> Connector -> selection -> import -> our API/UI history/balance/status -> repeat login, each upstream |
| QMF-14 | QMF-14 source requirement | Supported actual Sandbox notification + signature/replay/inbox/worker; revoked queued work cannot persist |
| QMF-15 | QMF-15 source requirement | No tokens/private payload or unnecessary identifiers in logs/traces/reports/screenshots; source scan |
| QMF-16 | QMF-16 source requirement | Mock/old-client and real nonempty migration/RLS/protected-restore regressions retain IDs/Money/history |
| QMF-17 | QMF-17 source requirement | Separate actual fallback proof within one new connect attempt; not relinking or two independent successful tests |
| QMF-18 | QMF-18 source requirement | Journaled owned session/Profile/Connection cleanup, explicit unknown outcomes; no foreign records touched |
| PLD-09 | Same-key unsupported disposition | PLD-03 completes only with observed supported use or evidenced verified_unsupported configuration. Missing access/timeouts are blocked/unverified. Direct and mediated functional proof, financial/access/privacy gates and owned cleanup remain mandatory. |
| PROV-01 | Per-origin capability and outcome matrix | Keep actual owned Sandbox origin/config/products/rights/budgets and supported operations separate for direct Plaid, Quiltt-Plaid, MX and Finicity; unknown/PROD/paid-unapproved fails closed. |
| HIST-01 | Generation-bound coverage producer | Publish a trusted per-source/account interval/completeness proof tied to successful bounded acquisition and current selected-source generation; client claims, local write time or empty pages cannot fabricate coverage. |
| HIST-02 | Coverage loss and freshness | Partial backfill, source switch, revocation, gaps, stale/unknown/future timestamps invalidate the relevant coverage/comparison; no unsupported definitive trend. Pin versioned metric-specific ages before coding. |
| PRIV-01 | New entity lifecycle | Planning/relationships/recurrence/insights, global preference, recipient-derived reads and admin records follow explicit export/erasure/retention/restore rules; permission loss denies reads before asynchronous cleanup. |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

ADR-025 permits an evidenced verified_unsupported PLD-03 result for same-key Quiltt Sandbox use. This does not waive direct and mediated functional proof, QMF coverage, source/consent/privacy integrity or cleanup. No Production fallback.

## Secret custody and restrictions

The supplied pair is held in local ignored DPAPI CurrentUser-protected test
configuration at `C:/Users/admin/FinCopilot/.env.plaid-sandbox.dpapi.private.json`.
This is machine/user-bound encrypted custody, not a portable dotenv or VM secret.
The executor must use the approved protected handoff for its actual environment;
never commit, print, screenshot or put decrypted values in arguments/logs/public
metadata. No credential value or hash belongs in this document, `.env.example`,
fixtures or the roadmap. A replacement secret must use the same protected process.

Sandbox synthetic records only. No Production fallback, paid service activation,
customer bank connection, money movement, public callback deployment, external AI
processing or change to accepted source/consent/retention authority is granted.

## Deliverables, acceptance route and handoff

Deliver reviewed adapter/configuration/test changes within existing boundaries,
three separate access verdicts, both route-specific QMF matrices, sanitized hosted
and canonical API/UI evidence, limitations/cleanup record and relevant runbooks.
Current work and actual limitations are tracked in [reports/P2-25_REPORT.md](reports/P2-25_REPORT.md).
Normal Phase1+ implementer verification follows the approved plan and
[step policy](../STEP_ACCEPTANCE_POLICY.md). Unresolved product/provider decisions
or mandatory evidence gaps remain visible. P2-52 retains independent phase review.

## Official references checked 2026-12-08

[Quiltt Plaid configuration](https://www.quiltt.dev/integrations/connectivity/plaid)
documents Sandbox enablement and separately Production bring-your-own keys. It
does not establish that this owned Sandbox uses the supplied pair. Inspect the
actual supported configuration before asserting compatibility.
[Plaid Quickstart](https://plaid.com/docs/quickstart/) identifies client ID and
environment-specific secret; [transaction API](https://plaid.com/docs/api/products/transactions/)
and [synthetic data guide](https://plaid.com/docs/sandbox/user-custom/) describe
available test mechanisms. Actual entitlements and observed behavior take precedence
over assumptions from documentation or the earlier narrow probe.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: USR-05, USR-06, USR-07, USR-18.

Cover USR-05/06/07/18 on the direct Plaid Sandbox path: honest availability, hosted credentials, selected read-only accounts, repeat/cancel/idempotent ingestion, freshness/local-history continuity, repair/disconnect/revoke distinctions. Respect the existing supported/verified_unsupported/blocked evidence policy; no live activation or silent provider-authorization migration.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
