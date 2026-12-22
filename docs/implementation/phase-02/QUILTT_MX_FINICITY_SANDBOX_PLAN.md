# Quiltt MX / Finicity Sandbox integration — Phase 02

Reference: FOLLOWUP-QUILTT-MULTI-01 / P2-28–30. Date: 2026-12-08.
The maintainer accepted [P2-30](reports/P2-30_REPORT.md) on 2026-12-21 for
the observed MX and Finicity Sandbox journeys. Keep the original criteria
below for traceability. No public activation follows from this acceptance.

## Phase 3 handoff

Phase 3 planning must reconcile the following remaining evidence against
the [per-origin review](reports/P2-52_PROVIDERS.md). These are outstanding
cases, not successful tests. Revalidate ownership, Sandbox origin, terms,
approved products, cost and inventory before any separately authorized run.
Use a fresh protected journal for each attempt and verify cleanup (QMF-01,
QMF-02, QMF-18). Preserve source scope and consent on every read and commit.

| Cases | Required follow-up for each applicable route |
|---|---|
| QMF-03, QMF-04, QMF-13 | Verify the general customer journey from selection to visible balances, history and status after another login, including Finicity. Exercise missing credit, available and null examples with known expected values. |
| QMF-05 | Obtain known per-account history and completed provider job evidence. Compare expected rows and dates with canonical records. Exercise interruption and resume on Finicity. A terminal cursor alone is insufficient. |
| QMF-06, QMF-07, QMF-08 | Verify outstanding hosted retry, uncertain mutation, source correction, pending transition, removal, subset and consent-loss cases. Preserve stable identities, exact Money, manual decisions and local isolation checks. |
| QMF-09, QMF-10 | Verify supported cancellation, expiry, repair, disconnect, revocation, outage and retained-history behavior. Distinguish revoked access from source deletion. |
| QMF-11, QMF-12 | Verify authorized FinGoal behavior and continuity before any cross-origin deduplication. Keep MX Enrichment off and protect confirmations. |
| QMF-14, QMF-15, QMF-16 | Obtain actual notification, signature, replay and worker receipts, including revocation before commit. Check private data minimization and restored privacy state. Retain prior local migration and recovery evidence separately. |
| QMF-17 | Await Quiltt guidance on a dual-route fixture, controlled pre-login failure and both attempted origins within one new connection. Verify the returned origin and inventory. Never switch an existing binding to manufacture evidence. |

This handoff grants no permission for provider calls, changes to shared
settings or paid usage. Record unavailable vendor scenarios explicitly.
Keep [direct Plaid](PLD-DIRECT-01.md) and load measurement separate.

## Original Phase 2 planning context

The maintainer moved this follow-up into Phase 02 planning.
The previous local Phase 01 draft is retained in its original checkout, not used
to reopen accepted P1 steps or change the current P1-23/25 execution scope.

## Objective and actual baseline

Prove each upstream independently through the same existing Quiltt layer:
owned synthetic institution -> hosted Connector -> backend verification -> scoped
accounts -> canonical PostgreSQL facts/balances -> authorized API/UI -> repeat sync
and safe cleanup. Do not add a direct MX/Finicity SDK or a second sync engine.

Baseline1120246 includes the P1-21/22/24 source and4895818/schema0031 review
publication. Current ConnectorConnection/ConnectorAccount DTO origins are MOCK;
an enum widening alone cannot prove or authorize full upstream support. Reuse
protected Sandbox/Profile/session/source readers, sync/reconciliation, FinGoal,
quality, privacy and usage primitives. Default provider/worker activation stays
unchanged by this plan.

The [2026-12-07 configuration receipt](../../providers/QUILTT_MULTI_AGGREGATOR_ASSESSMENT.md)
records MX and Finicity enabled in a separate owned Sandbox Connector for Account
Balances & Transactions, extended history selected, FinGoal enabled and MX
Enrichment disabled. That is configuration evidence only. Recheck actual owned
Environment/Connector/entitlements before a new external run; no successful hosted
bank-link/import is inferred from the receipt or selected history checkbox.

## Six stages and task mapping

| Stage | Outcome | Owner task |
|---|---|---|
| A | Actual capability, rights, fields/origin/status and isolated test-resource matrix | P2-28 |
| B | Narrow default-off adapter/config/storage extension with current source authority | P2-29 |
| C | Authenticated browser connect, backend whole-inventory verification, discovery and lifecycle | P2-29 |
| D | Initial/history/incremental acquisition, canonical persistence and local API/UI reads | P2-29 |
| E | Real per-upstream owned Sandbox evidence plus security/replay/cleanup | P2-30 |
| F | Integrated verification, per-upstream readiness/limitations and downstream handoff | P2-30, consumed by P2-23/24/38 |

### A — Capability and rights

Pin actual API/wire origins rather than guessing a marketing name alias. Reconcile
Environment, Connector, products, history/refresh/quota/cost and derived-data rights.
Use explicit protected per-configuration allowlists; unknown/PROD/unselected
origins fail closed. Retain ADR-016/018 fresh-empty exclusive Profile and ADR-019
repair boundaries; a material scope/consent change needs its own decision.
Existing opt-in Sandbox execution is not permission to enable paid products,
create new ingress or use customer banks. No real credentials in code/reports.

### B/C — Adapter and connect

Separate parseable metadata from permitted execution. Every client path that
currently constrains MOCK must be inspected, including Connector/session, Profile,
inventory proof, persistent mappings and reader/runtime registry. Broaden only
the reviewed path and preserve Mock compatibility, namespace and current consent.
Add only reviewed additive migrations from the actual head; reserve no old number.

Use current BFF/tenant/workspace/action scope, fresh owned empty Profile and a
bounded transient session. After SDK callback, backend independently verifies the
expected Profile, Connection origin and whole account inventory. Confirm account
selection/usage without changing legal ownership or business attribution. Bind
the verified source to the existing initial-sync intent. Callback success is not
import completion; uncertain mutations recover receipts/state rather than repeat
Profile creation. Logout/expiry/cancel/repair do not restore revoked authority.

### D — Canonical acquisition and local reads

Recheck whole inventory/source/consent before each page and protected commit.
Preserve exact Money, null/unknown observations, immutable revisions, pending/
posted/correction/removal and atomic allocation rules. Page/time budgets have
resume checkpoints; a paused backfill is not complete history. Absence from a
page is not deletion. One provider-origin transition does not prove account
continuity or permit name/amount/date-based merging.

Reuse verified webhook signature/replay/inbox/broker and worker proof where the
owned Sandbox supports it. An isolated assigned executor does not replace hosted
browser/webhook evidence. A new receiver requires separate scoped operational
authorization. Local history remains readable under current permissions during
provider outage, with stale/partial states; no browser financial offline store.
Embedded FinGoal uses existing selected fields/rights/revisions once, never a
second bank import or silent override of confirmation. MX Enrichment stays off.
Check new refs in export/erasure/restore; disconnect, revoke, remote cleanup and
history deletion are separate operations with actual outcomes.

## QMF evidence catalog

These are acceptance obligations, not passing results from this planning run.

| Case | Required proof |
|---|---|
| QMF-01 | Actual key/Environment/Connector is owned SANDBOX; PROD/unknown/wrong origin refused |
| QMF-02 | Real hosted SDK exit plus backend-verified expected origin/Profile/inventory, MX and Finicity separately |
| QMF-03 | Discovery/selection -> source binding -> initial import -> canonical authorized API |
| QMF-04 | Exact amount/currency/date/provenance and current/available/credit/null balance semantics |
| QMF-05 | Pagination/backfill/resume with honest fixture volume/date coverage; no invented24-month result |
| QMF-06 | Callback/job/page/webhook replay, crash and uncertain mutation do not duplicate effects |
| QMF-07 | Available pending/posted/correction/removal cases preserve identity and decisions; distinguish fixture-only coverage |
| QMF-08 | Actor/tenant/Profile/subset/source/admin/stale callback and consent-loss negatives, including real non-bypass RLS |
| QMF-09 | Supported expiry/cancel/repair/disconnect/revoke, preserved history and no silent origin substitution |
| QMF-10 | Provider/enrichment outage preserves permitted local history with qualified freshness |
| QMF-11 | ADR-020 confirmation protected; independent FinGoal path, no MX Enrichment activation |
| QMF-12 | Same-account/origin overlap deduplicated only with verified continuity evidence |
| QMF-13 | Actual login -> Connector -> selection -> import -> our API/UI history/balance/status -> repeat login, each upstream |
| QMF-14 | Supported actual Sandbox notification + signature/replay/inbox/worker; revoked queued work cannot persist |
| QMF-15 | No tokens/private payload or unnecessary identifiers in logs/traces/reports/screenshots; source scan |
| QMF-16 | Mock/old-client and real nonempty migration/RLS/protected-restore regressions retain IDs/Money/history |
| QMF-17 | Separate actual fallback proof within one new connect attempt; not relinking or two independent successful tests |
| QMF-18 | Journaled owned session/Profile/Connection cleanup, explicit unknown outcomes; no foreign records touched |

Use official synthetic institutions and separately owned test Profiles only.
Fixtures prove only their own deterministic cases, not an upstream's delivery.
Unavailable mandatory hosted cases stay blocked/not_run until resolved or the
exact readiness scope is explicitly decided. Fallback readiness is recorded
separately; do not damage a shared Connector to force a failure. Routing is chosen
on new connection; repair is not automatic migration of an existing connection.

## Per-upstream handoff and completion

For MX and Finicity record independent configuration/contract/SDK/backend/import/
incremental/lifecycle/cleanup/publication receipts with exact source and tests.
Record actual history range, product rights, unresolved events and paid/unknown
capabilities. Core success does not imply fallback, complete24-month coverage,
Production Ready or a published importer.

Update provider/storage/consent/Connector/sync runbooks and readiness matrix with
implementation; do not rewrite earlier accepted P1 evidence. Reuse
[history plan](../phase-01/HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md) for bounded
acquisition/local reads/retention/cost, and current P1-21/22 controls. New publication
or activation remains a separate approved operation with recovery proof.

## Official references checked 2026-12-08

- [Quiltt MX](https://www.quiltt.dev/integrations/connectivity/mx) and
  [Finicity](https://www.quiltt.dev/integrations/connectivity/finicity): Sandbox
  access/testing, product mapping and premium history conditions. Actual owned
  terms remain a required check; a setting is not an invoice or entitlement proof.
- [Provider Fallback](https://www.quiltt.dev/connector/provider-fallback) and
  [routing](https://support.quiltt.io/articles/6379768564-how-quiltt-routes-connections-across-data-providers):
  same-attempt fallback eligibility versus repair/new-connection routing.

No current price, production licensing or new vendor capability is assumed.
