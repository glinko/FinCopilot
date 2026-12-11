# Shared presentation contract — presentation-v1

Scope: P2-26 / ADR-025 / USR-17-AC1–3. CLASSIC and MODERN consume the same
authorized financial DTOs and server calculations. Presentation is identity
metadata and never selects a tenant, grants a role, authorizes a source, changes
currency/basis or calculates a different amount. PROFESSIONAL is unsupported.

## Persistence, defaults and availability

`app.presentation_preferences` has one row per immutable app.users principal ID:
nullable explicit choice, optimistic revision and last modification time. No tenant
column, email key, browser storage or history of prior choices. No row means
revision zero. Reset is PATCH with choice=null, incrementing revision; retain this
tombstone to prevent an old revision-zero write recreating a reset selection.

The migration creates `app.presentation_rollout` disabled, without a cutover.
Only the protected migrator can call `app.presentation_set_availability(boolean)`.
The first true activation atomically records the database clock as immutable
cutover; later toggles preserve it. P2-27 must verify its actual MODERN shell and
consumers before release activation; P2-26 never enables it. No public admin API.

Before first activation every principal defaults CLASSIC. At/after cutover, an
app.users.created_at >= cutover defaults MODERN; older users default CLASSIC.
This uses first application-principal creation, not IdP account age, login time,
tenant membership creation, a configurable moving timestamp or browser time.
Joining/reactivating tenants cannot change the cohort. Explicit choice wins.
When MODERN is disabled, effective mode becomes CLASSIC with
fallback_reason=modern_unavailable; choice, revision and cutover remain intact.
Re-enabling restores the stored/default MODERN selection. New MODERN writes while
disabled return409. Reset/default and CLASSIC writes remain possible.

## API and concurrency

GET `/api/v1/users/me/presentation` returns principal_id, choice, revision,
updated_at, default_mode, effective_mode, modern_available, fallback_reason,
rollout_revision and contract_version=presentation-v1. It is the current
principal's minimal export. No target-user ID, tenant override, bank field,
creation timestamp or internal security detail is returned.

PATCH same route accepts `{choice: CLASSIC|MODERN|null, expected_revision: int}`.
`X-Preference-Principal` must match the currently authenticated principal. Browser
writes additionally use the existing exact Origin/CSRF check. The header stops
late old-account requests from changing a newly signed-in account's preference;
it is a binding, never authentication. Runtime returns401/403/409/422/503 under
the standard sanitized error conventions. Responses are no-store.

The transaction-local user context is set by the trusted authenticated service.
SECURITY DEFINER functions have fixed search_path, explicit principal checks and
no caller-selected principal. Runtime/worker raw table access is denied. Both new
tables have forced RLS with migrator maintenance only. Runtime may execute only
own read/write functions; only the migrator controls availability. Writers lock
rollout for share and use atomic expected-revision insert/update. One concurrent
writer succeeds; a lost/stale reply requires reload, never optimistic success.
Reset is explicit, not a second DELETE contract with hidden revision semantics.

## Frontend handoff

Settings uses the generated client and shared resolver contract. The existing
CLASSIC shell remains; no fake MODERN route or active preview is added. Local
editing requires Save, Discard or Cancel; failure preserves the prior confirmed
state and requires reload. Session/tenant reset aborts and invalidates late reads
and writes. Unchanged verification preserves the DOM and unsaved selection.

`PresentationView<T>` carries the same existing generated financial DTO, authorized
view identity, data revision and canonical href. Switching is an in-place
presentation operation: keep current path, query/period/currency filters, fragment
and resource IDs. Today/Transactions may display Present/Past in MODERN; existing
deep links stay canonical. Ordinary initial MODERN entry maps to Today/Present;
P2-27 owns any later route aliases and real visual switch.

`changePresentation` requires a draft coordinator: dirty forms get an explicit
save/discard/cancel decision. Failed save/cancel/revocation prevents the change.
The consumer must provide a live authorization/data-proof key, invalidate changed
financial results and never use cached IDs as permission. P2-15 supplies actual
analytics transport DTOs; P2-16/27 and P2-50 test their integrated parity. Tenant
presets select widgets and cannot override the principal preference.

## Privacy, migration, backup and rollback

This is principal UI metadata, not a financial derivative owned by one workspace.
Existing workspace export/erase/reset neither exports nor erases another scope's
global choice. Read/reset are authenticated self-service controls. Reset retains
only null choice/revision/time; no old-mode history. Future separately approved
identity deletion cascades this row through its user FK. No new permanent identity
deletion feature or invented retention duration is introduced (ADR-025).

Protected full PostgreSQL backup/restore includes both tables and existing users;
restore them consistently so a new cutover is not inferred and old CAS writes do
not become valid. Restored authentication sessions must remain invalidated under
the existing recovery policy. No backup completion/deletion promise is added.
To roll back presentation availability, call the protected function with false,
preserve tables/cutover/choice and use a compatible CLASSIC application revision.
Do not downgrade/drop metadata. Schema correction is an additive forward repair.

Migration `p226_pref1` is independently named after sealed p214_0040 in the isolated
branch. Serialize integration with concurrent producer migrations. Once verified
and sealed, preserve both branches' revision bodies/parents; if they create two
heads, the integrator adds an empty Alembic merge revision after checking their
independence, then repeats clean/upgrade/restore checks. Main must have exactly one
head before application startup/deployment. No applied or sealed migration is rewritten.


## P2-27 first shared Present/Past consumer

The authenticated presentation provider wraps the same tenant/workspace/content
React tree. The shell changes its class/navigation in place; Today and
Transactions display Present/Past while canonical routes, IDs and existing
financial components remain unchanged. Future is explicitly unavailable.
This describes the original P2-27 slice. P2-18/P2-20 now add shared
[Understand](UNDERSTAND_PRESENTATION.md) and [Future](FUTURE_PRESENTATION.md)
consumers; MODERN links their canonical routes. Hosted availability remains a
separate protected activation, not an implication of these source changes.
Principal-wide Settings and the shell switch share the same confirmed preference,
CAS revision and bounded authenticated gateway; no tenant override/local choice
storage or second financial reader is added.

Financial forms register dirty/save/discard and a live actor/scope/evidence proof.
Cancel or failed/unconfirmed save prevents switching. A provider/child layout commit after an editor save
allows the committed evidence revision to be checked before preference writes;
changed evidence requires the refreshed view and an explicit retry. Mode changes
do not remount a financial form. Session/principal invalidation clears client
preference and pending decisions. Unavailable Modern falls back to Classic while
preserving the server choice. Protected rollout activation is tested only in an
isolated synthetic database; this implementation does not activate hosted Modern.
Business/Unified and permitted recipient summaries reuse these same renderers.
Whole-Phase2 future capability parity remains its integrated closure requirement.

Local verification backpressure never authorizes a presentation write. A pending
switch is permanently cancelled when the financial view is masked; the confirmed
layout and editor drafts remain. A readonly preference reload holds the same
metadata reservation across identity and preference reads, and can finish the
verification that caused its own mask. Releasing the mask permits fresh reads,
not automatic resubmission of a cancelled choice or an unconfirmed editor save.

## P2-19 shared Review consumer

`/review` uses the same decision tree in CLASSIC and MODERN, with a direct Modern
Review utility link. Section navigation retains mounted transaction drafts.
Relationships/recurrence/commitments narrow Unified to one current Owner workspace;
transaction review retains its global authorized selection. Explicit confirmation,
current evidence and protected Save/Discard/Cancel remain independent of styling.
Sibling decision invalidation preserves draft input while disabling stale proof;
failed or masked saves never replay automatically. Exact financial tables have
named keyboard-scroll regions. See [Review presentation](REVIEW_PRESENTATION.md).
This does not assert whole-phase parity or activate hosted Modern.
