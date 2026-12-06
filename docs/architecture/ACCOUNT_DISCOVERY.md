# Account discovery and independent designation

P1-06 reuses accepted P1-05 receipts and P1-08 source identity. It enables only
synthetic metadata from Mock or opt-in Quiltt Sandbox. No new external request,
transaction/balance import or live banking is enabled.

## Discovery and identity

`POST /api/v1/account-discovery/{attempt_id}` takes issuer and the original nonce.
The BFF requires current selected tenant/session generation, Origin and CSRF.
The database rechecks original actor, source Owner membership, financial-data
consent, configuration/Profile/context generations and attempt expiry/state.
Sandbox also pins tenant/member/workspace versions, original Owner membership
and exclusively owned Profile scope. A completed server receipt is required;
callback account IDs or client-supplied source metadata cannot be imported.

The existing P1-05 snapshot is a complete bounded inventory for its verified
selected connection, not a transaction
page or incremental checkpoint. Import processes every item atomically, including
inventories larger than the normal 50-row account listing page. Current receipt
limit is 100; overflow fails before staging/import, without silent truncation.
A future paginated adapter must collect/validate every authorized page before
issuing a receipt. No new provider pagination API/live vendor E2E is claimed.

The [official GraphQL reference](https://www.quiltt.dev/api-reference/graphql),
checked 2026-12-05, defines root `accounts` as a list with filter/search/sort,
without Relay cursor arguments. The [pagination guide](https://www.quiltt.dev/api/graphql/pagination)
describes paginated connections such as transactions. The existing P1-05 query
uses the account list; its local 100-item receipt limit is a fail-closed safety
bound, not an assumed provider page size. No provider query/schema changed here.

Canonical namespace identifies tenant/adapter/environment/configuration. A source
binding additionally identifies authorized Profile and connection; external
account references identify the account inside that binding. Repeated/concurrent
discovery retains IDs. A new unproved Profile/provider relationship is not merged
by name, suffix, type, currency or amount; switching/reconnection requires the
explicit identity evidence in ADR-016 and later lifecycle tasks.

Ownership and source usage start unknown. Names are neutral display labels.
Original kind and nullable currency remain in the verified receipt. Supported
exact-money currencies are currently USD/EUR, exponent 2; missing/other currency
returns `needs_review`, without inventing a canonical account or money. Broad
kind such as DEPOSITORY maps to `other`, never guessed checking. The account API
reports the actual adapter. Missing accounts never imply deletion/zero balance.

Generic account/balance writers remain Mock-only. Runtime cannot write inventory,
bindings, refs, accounts or designation history directly. Internal receipt readers
and renamed legacy writers have no runtime EXECUTE permission. Temporary Sandbox
token revocation after verification does not erase the receipt or authorize new
remote reads. Original source/consent/expiry still gate discovery. New source
bindings make the old browser-token precondition false and trigger cleanup;
the token boundary is not widened to persistently populated Profiles.

## Usage UI and access

After verification, **Set up verified accounts** explicitly imports metadata and
shows imported accounts/unresolved currencies. Setup and the account list offer
**Edit account usage**. Nonce and responses stay in browser memory, not URLs,
storage or analytics; tenant/session changes discard old requests/components.

`GET/POST /api/v1/accounts/{account_id}/designation` reads/writes independent
versioned personal/household/business/mixed/unknown designation. Business requires
an owned Business Workspace; household requires an owned Household Workspace.
Other choices carry no target. Server checks source Owner/consent and target
Owner/type. UI filtering is not authorization. Mixed usage permits later independent
transaction attribution, without assigning all transactions to a business.

`expected_revision` prevents stale overwrites; a conflict requires reloading.
History records tenant, canonical account, source workspace, actor, revision,
designation, optional target and timestamp. UPDATE/direct runtime DML is denied.
Audit stores account/action references only. Ownership, original source usage,
source workspace/IDs, grants, amounts, transaction purpose and tax decisions stay
separate. Target members gain no source account/balance/transaction access.

## Migration and handoff

Append `p106_0016` after `p105_0015`, preserving accepted migration bytes. Only
connection/account metadata gains Quiltt/sandbox; transaction constraints and
existing source writers remain closed. Add designation history with lineage
FK/RLS and account-delete cascade. No existing record is backfilled/reidentified,
reclassified or granted access. No shared runtime migration is performed.

Verify clean install, nonempty upgrade, runtime-role/RLS and protected synthetic
dump/restore in the isolated harness. Downgrade intentionally fails; prefer an
additive repair after history exists. Application rollback can leave additive
schema unused; never drop identities/history as an application rollback.

P1-07 owns lifecycle repair/identity proof, P1-11 initial import, P1-14 balances,
P1-17 transaction attribution, P1-20 expanded UI. P1-21 owns end-to-end retention,
exports/deletion over all provider refs/bindings; no deletion guarantee is inferred.
Phase 2 consumes canonical identity/provenance and independent designation.
