# Financial history API and browser — P1-20

[END-USER-2026-12-08](../product/END_USER_ACCESS.md) consolidates context-specific
data, actions and limits; [PLAN-END-USER-001](../implementation/END_USER_ACCESS_PLAN.md)
maps future dashboards to Phase 2. Personal/Household/Business context and Unified
selection do not alter source, consent or actual-recipient proofs. Reuse current
local read/review and exact eight-field recipient APIs; no broad sharing writer,
source-bank mutation or computed cross-context write authority is added. Full
analytics, broader household access and privacy execution retain their own gates.

Source scope: synthetic development, existing canonical PostgreSQL and accepted
P1-13/14/16/17/19 services. This document does not activate a provider, financial
worker, production banking, export or deletion service.

## Compatible API surface

The existing `/api/v1/accounts`, balances, transactions, legacy classification/
allocation, account-designation, connection lifecycle and consent endpoints stay
compatible. New typed routes are below `/api/v1/financial`:

| Route | Behavior |
|---|---|
| `GET /categories` | Versioned internal category catalogue |
| `GET /transactions` | Bounded local canonical history and server filters |
| `GET /transactions/{identity}` | Bank facts, independent category/purpose projections and revision fences |
| `GET /transactions/{identity}/history` | Bounded immutable bank revision history |
| `POST /transactions/{identity}/category` | Explicit category-only confirmation using source/classification/category revisions and request UUID |
| `POST /transactions/{identity}/purpose` | Explicit purpose feedback and optional atomic allocation replacement using input digest/review revision/request UUID |
| `GET /data-quality` | Qualified bounded local readiness under explicitly supplied evaluation ages/period |

These routes use the existing locked browser session, explicit selected tenant,
current session generation and freshly authorized workspace scope. Mutations also
require same-origin CSRF. Source Owner and current financial_data consent are
independent from membership and attribution. Foreign/missing source objects
return404; stale revisions return409, invalid financial inputs422. Responses and
error logs do not include provider tokens or private upstream identifiers.

## Bounded history, filtering and clocks

One request scans at most25 authorized canonical headers plus one existence-only
overflow row, ordered by immutable UUID. Source RLS and confirmed reconciliation
exclusions apply before the bound. An optional authorized account filters the
source window. Merchant substring (literal, case-insensitive), category, purpose,
bank state, selected-route enrichment status, category evidence, review flag and
inclusive dates are evaluated on the server against that bounded window. The
browser never retrieves all history to filter it.

`next_cursor` is the last scanned UUID, including when no records match. An empty
filtered page can have a continuation. `scanned` describes only authorized headers
in this window; there is no hidden/global total. Follow-up requests reauthorize
and re-read current local state; this is not a snapshot across concurrent writes.
New records inserted before a cursor require restarting the scan. End of local
scan never proves complete bank delivery or absence of a transaction at a bank.

All reads are local, with no provider calls, refresh job or enrichment submission.
Source bank access remains independent from enrichment history authority. A denied
P1-16 snapshot rolls back its read savepoint and marks category/enrichment evidence
unavailable/unknown while retaining authorized bank facts and purpose. Selected
enrichment status is read only after the accepted snapshot has locked its source/
route authority. Unknown status is not failed/complete/aligned. Original bank
category and effective internal category are separate.

Bank revision history preserves original amounts/dates/merchant/status and the
revision number. It does not attach current classifications or allocations to an
old bank version. History bounds remain1–100 and offset0–10000. Selected balance
observations retain null values, source-current markers, source observation versus
local retrieval timestamps and separate cash/debt/credit meaning.

## Explicit review and readiness

Category and purpose have separate save/cancel actions and revision fences. New
provider suggestions do not overwrite confirmation. An intervening manual decision
creates the accepted conflict; the Owner resolves it explicitly. Source facts
cannot be submitted to the new decision endpoints. Purpose and optional signed
allocation replacement commit together through the existing restricted writer;
incorrect sum/currency/sign/target or stale input leaves both unchanged. The UI
accepts signed decimal amounts with at most two places, converts their string
representation exactly to API minor units without Number/float or rounding, and
leaves conservation/eligibility authoritative on the server. Rejecting a suggestion
never submits allocation drafts. Attribution does not grant disclosure or
establish deductibility.

409/422 and unconfirmed network outcomes retain the draft and never auto-retry a
write. Cancel restores the loaded draft baseline; explicit reload discards drafts
and obtains new source/revision fences. Identical request UUID/body replay uses
the accepted idempotency contract. If a response is lost, reload before another
save; there is no automatic new-key replay.

Readiness requires explicit dates and integer maximum ages from its caller. No
24/48/72-hour freshness default or bank update SLA is adopted. The response echoes
ages, evaluation/policy/rule versions, capability, purpose, separate currency groups,
dimensions, exact numerator/denominator/basis metrics and sample truncation. Missing
source time/coverage stays unknown. Evaluation is not authorization for later reads.

## Browser and separate lifecycle work

Reuse the existing shell and workspace selector. `/transactions`, `/review`,
`/transactions/{id}`, `/accounts/{id}` and `/connections` use the existing scoped
services; `/accounts` retains the existing explicit connect/import and demo flow.
Labels, native form controls, keyboard submission, responsive table scrolling,
loading/error/empty/partial/unknown states and explicit conflict text are required.
Tenant/session/workspace changes unmount scoped state, abort pending reads and
reject late results. Errors clear private history; failed saves do not invent success.

`/settings/privacy` continues explicit consent listing/revocation. Async protected
exports, deletion/retention/restore suppression remain P1-21; no placeholder button
claims those operations completed. The maintainer approved the limited recipient
read surface in [ADR-022](../decisions/ADR-022-business-projection-read-surface.md),
supplementing ADR-021's original internal-only delivery scope.

`GET /api/v1/business-projections/{projection_id}` and
`GET /api/v1/business-projections?business_id=…&limit=25&offset=0` call the
existing fixed recipient functions as the actual authenticated actor. The list
returns at most25 visible entries and an optional next_offset, bounded at10000;
there is no source lookup, hidden count or tenant-wide business directory.
Each entry contains exactly opaque id, business_id, amount_minor, currency,
currency_exponent, date, merchant and purpose=business. Typed DTOs reject extra
fields. Original bank amount, personal remainder, account/transaction/Profile
identities, category, balances, tags and notes are absent. Unknown, foreign and
invalidated direct IDs return404. Every read rechecks the current grant, consent,
source digest and membership disclosure generation; responses are no-store.

`/business-shares` opens a same-site opaque link/reference. A permitted detail
links to the bounded list for the already disclosed business ID. These pages use
tenant/session scope directly: an Accountant need not own any source workspace.
They show only the granted business portion, with no editor, export, source-bank
navigation or deduction claim. Scope changes discard old responses/state; focus
and verified-session events reauthorize and remove data on denial. Creation and
revocation of grants remain internal; no new Accountant enrollment, role writer,
general sharing mutation or broad source access is implied.

## Schema, rollback and handoff

No migration, dependency upgrade, new role, table grant or SQL timeout increase.
All28 accepted migration bodies and immutable pins stay unchanged. Revert callers/
API additions together if needed; existing immutable bank and review history remains.
OpenAPI/client are generated from actual FastAPI models. P1-21/22/25 own their
remaining lifecycle/cost/integrated evidence; Phase2 consumes qualified local
projections and must not treat suggestions, truncation or unknown coverage as facts.
