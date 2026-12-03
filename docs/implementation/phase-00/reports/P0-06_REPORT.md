# P0-06 — Workspace Management Report

Status:`completed`. Maintainer accepted P0-06 in chat on2026-12-02 UTC:
«Принял. Продолжай». Reviewed196-file source manifest digest:
`dc66b04822f2938fca08299dd61905e0a5d0660ee6df54c4118e6720cb360421`.
Original review archive/receipt remains preserved; pending-review wording below
describes that historical submission and is superseded by this acceptance.
Branch:`phase-00/p0-06`; base HEAD:`13853e0fe993e641083920753cc0eac24c24d9b6`.
Implementation remains a preserved working source change set, not an invented commit.

## Selection, dependency and baseline

Maintainer accepted P0-05 and requested continuation. Its180-file receipt digest
`fe17cbe06f97968e9585b4f4b33659cc5d708380926d0454170f831f25da45b0`
identifies the accepted source. P0-06 is the first eligible pending full task;
its only hard prerequisite is independently accepted P0-05. No concurrent owner
or nested repository instructions were found. Prior staged/untracked work is
preserved; no commit/push or infrastructure size/exposure change is authorized.

Root instructions, vision, Phase0 workspace/database/security requirements,
execution/planning/document lifecycle, phase README/manifest, task/report template,
dependency report and existing ADR/API/identity/UI contracts were inspected.
On12:10 UTC the audit confirmed7 healthy/no-OOM services,16 installed API source
hashes and12 pinned versions, migration `p005_0002`, health/ready200, anonymous me401,
protected Today307. MemAvailable2463068KiB; root free6186754048 bytes. Last accepted
baseline:100 unit/safety/component tests,7 isolated PG/Redis integration tests,
stopped-test-DB check, real hosted identity and4 authenticated Chromium scenarios.

Reuse identity Principal/CSRF/BFF, explicit transactions, runtime/migration roles,
generated API client, app shell and VM. Missing: tenant tables, RLS/context/service
authorization, working workspace CRUD/selector/scope. Existing workspaces501 and
disabled onboarding/settings are compatible adaptations, not working tenancy.

## Proposed implementation and contracts before coding

Add only workspaces, memberships and business_entities in additive migration
`p006_0003`. Personal/Household/Business are persisted types; Unified is a resolved
projection only. Roles are Owner/Admin/Member/Accountant/Viewer, with only Owner
operations implemented. No invitations/delegation or ownership/type transfer.
Business metadata is user-declared/unverified, with no EIN/SSN/tax profile.

Canonical immutable owner FK plus a deferred composite FK to the Owner membership
and one-Owner unique index enforce atomic ownership at commit. Owner creation,
business metadata and UUID provisioning use a single explicit transaction.
RLS ENABLE/FORCE on the three tenant tables, separate non-bypass runtime role,
SET LOCAL bound principal and rollback/commit context cleanup defend scoped queries.
Runtime column privileges forbid identity/type/role/ownership mutation and deletes.
No security-definer lookup or recursive membership/workspace RLS is needed.
Migration owner retains an explicit trusted maintenance policy; runtime is not
its member. Identity users remain a separate minimal provisioning boundary.

Central authorization independently scopes list/object/mutation/projection/source
access. GET/POST workspaces, GET/PATCH id, and GET scope return only Owner-authorized
objects. Foreign and absent object IDs both404; role/owner request fields422.
PATCH uses a version precondition to avoid silent lost updates. Unified resolves
fresh authorized IDs and rejects an entire request containing unauthorized IDs.
Bounded projection requests are not business-subscription limits. A source record
must independently belong to the resolved permitted scope; allocation, household
membership or business attribution never grants private-source disclosure.

Use the existing generated typed client in a client workspace provider/selector,
onboarding creation form and settings editing. Selection is ephemeral UI state,
not an authorization token. All new APIs independently authenticate and authorize;
unsafe cookie actions retain Origin/CSRF checks. No financial data is fabricated.

## Verification, documentation and planning

Actual real PG/Redis tests must cover atomic rollback/Owner creation, two businesses,
personal/household, foreign IDs/list/mutation/unified/source denial, unsupported
roles, raw SQL RLS and column restrictions, fresh/repeated migration and pooled
connection reuse after success/failure. Browser tests use actual hosted identity,
create/switch/edit/scoped failures, and clean only owned random QA records. Existing
identity/shell/security/contract/type/build regressions remain required.

Create Proposed ADR-005, workspace/access/RLS/source policy and API/runbook docs
before presenting a completed boundary. Update existing setup/UI/security/API/test
docs, ROADMAP, manifest and this report with actual evidence. Preserve original
vision/phase/execution rules. P0DOC-001/003 are revisited for this real workspace
flow; consolidate existing required behavior in in-scope contracts, propose broader
product/design work separately without choosing a new product scope/brand.
Propose a glossary under P0DOC-004 before financial semantics grow in P0-07.

Phase0 has5/16 accepted,6/16 projected if P0-06 is accepted. No50%/75% threshold.
Phase1 and Phase2 planning under PLAN-01-001/PLAN-02-001 remains unchanged; new tenant
contracts must be reused in their eventual reconciliation, not implemented now.
P0-07/10/11/15 receive the centralized tenancy/source access seam. Current safe
action at this pre-implementation checkpoint was to implement this single task,
verify and stop at independent review. Final evidence follows.

## Implemented scope and contracts

Added `authorization.py`, workspace service/DTOs and routes, additive
`p006_0003_workspaces.py`, and their unit/integration tests. Canonical owner/unique
Owner membership, business type FK, ENABLE/FORCE RLS and narrow column grants are
actual database constraints. No table owner/superuser/BYPASSRLS runtime, recursive
policy or security-definer function is used. An explicit trusted migration-owner
maintenance policy supports fixture/repair setup, not app requests. Identity users
remain P0-05's separate issuer/subject provisioning boundary.

GET/POST workspaces, GET/PATCH UUID and GET scope now work, replacing501. Unknown
and foreign IDs both404; client roles/owner/type transfer/verification input is
rejected. PATCH includes an atomic current-version precondition and returns409 on
stale edits. Business metadata is optional/declared/unverified; no EIN/SSN. The
source guard checks both transaction-principal equality and independently scoped
source ID. Destination/household/accountant/allocation is never a source grant.
RLS limits actor ownership; analytical selection/source/consent remain additional
checks. Future financial handlers must call these contracts, not invent permissions.

Next's membership-aware selector works at desktop/mobile widths; explicit creation
and settings use the generated client and in-memory CSRF proof. Selection is held
only in React memory and freshly resolved, including computed Unified. No balances,
banking facts, invitation/delegation, accountant UI or financial data are invented.
The session guard keeps controls hidden/inert during checks while preserving
same-version drafts; revalidation failures deny use and401 redirects. Stale async
loads cannot overwrite newer selection. Save acknowledgement is bound to the
actual workspace/version and disappears on a new/failed save or another version.
Ambiguous timeout wording asks the user to reload before retrying creation/save.

Contracts are in [workspace API](../../../api/WORKSPACES.md),
[access/RLS/source matrix](../../../security/WORKSPACE_ACCESS.md),
[operator runbook](../../../development/WORKSPACES.md) and Proposed ADR-005.
No dependency/package pin changed. Migrations are additive and run only under the
guarded migration identity. Destructive downgrade, deletion and ownership transfer
require a separate reviewed plan; no RLS/privilege/volume reset is a recovery path.

## Actual test evidence

All checks ran on the designated VM `/srv/fincopilot/source` with the accepted
Python3.12/Node24.22.3/pnpm10.34.9/uv0.13.12 and synthetic data. Final source is
preserved externally as the P0-06 review manifest/archive; no invented commit/CI.

| Check | Command / artifact | Exit | Actual result |
|---|---|---|---|
| Whole baseline + new contracts |`make verify`|0|121 tests:7 repository,22 Proxmox safety,12 stack safety,69 backend units,11 web; repository/syntax/Ruff/ESLint/strict mypy20 modules/client+web TS/frozen offline locks/schema drift passed |
| Final source-policy delta |`uv run --frozen --no-sync pytest -q tests/backend/unit`; mypy/Ruff |0|69 passed in6.55s; principal-bound source guard and unknown-role/action denial included |
| Isolated real DB/cache |`make test-integration`|0|14 passed in5.27s on fresh separately labelled PostgreSQL/Redis; image test hashes checked before pytest; migration idempotence and new constraints/roles/RLS tested |
| DB loss/cleanup |Same harness stops only its test PostgreSQL|0|Bounded readiness503/liveness200; only owned test containers/network removed, live data untouched |
| Generated contracts |`make generate-api-client`; verify's drift checks |0|Actual offline OpenAPI/TypeScript updated; no manual schema types |
| Build/migration/deployment |`make build`; `make migrate`; `make up`|0|Sequential pinned API/Next standalone builds, guarded live head `p006_0003`,7 healthy services; final API delta rebuilt and audited |
| Final UI delta |Web `lint`, `typecheck`, `test`, then `make build/up`|0|11 component/client cases passed after save-acknowledgement fix; strict Next build succeeded |
| Actual hosted UI |`make test-browser` final run|0|Real Keycloak login/registration/logout/expiry +4 authenticated shell regressions, four workspace creations, switch/edit/conflict/Unified and a second real principal's denial |
| Focus/mobile |Same programmatic Chromium harness |0|Unsaved name survives focus/session/workspace checks; selector/settings work without overflow at1440/390/320; stale save has no old success acknowledgement |
| Visual evidence |Ignored workspace-owner desktop/mobile PNGs, copied to private control QA directory |Reviewed|Synthetic Owner/business metadata form, labelled controls, mobile selector and preview boundary visually inspected; no credentials/provider forms captured |
| Runtime source audit |Private `audit-p006.py` / receipt|0|7 healthy/no OOM; current API/web platform manifests;20 installed Python source hashes +12 version pins; headp006, health/ready200, anonymous me401, login200, protected Today307 |

| Required scenario | Actual evidence |
|---|---|
| P0-06-TEST-001 / T-001,T-002 |Actual Personal/Business creation, one Owner record, optional entity atomically committed. Forced service exception and missing-owner FK commit both roll back; existing rows unchanged |
| P0-06-TEST-002 / T-003 |Two independent Business IDs/entity IDs in real PostgreSQL and hosted browser; no one-business assumption |
| P0-06-TEST-003 / T-004 |Actual selector changes current permitted context, survives client navigation, edits only selected Owner settings; full reload intentionally resets ephemeral selection |
| P0-06-TEST-004 / T-005 |Two runtime principals: foreign/unknown GET/PATCH404, filtered list/raw SELECT/UPDATE/entity denial; real second browser principal cannot read/include the new user's space |
| P0-06-TEST-005 |Household Owner and each Admin/Member/Accountant/Viewer fixture confer no private A metadata/source access; roles represented but unsupported. No financial tables exist yet, so private-record disclosure is tested as an executable source contract rather than fabricated accounts |
| P0-06-TEST-006 |Unified resolves only current Owner IDs; a requested set containing a foreign ID is rejected entirely404; no persisted Unified owner or unapproved partial response |
| P0-06-TEST-007 |Single-connection pool: same backend PID across A/B/commit/forced rollback; no-context helper NULL and zero tenant rows; no row/context leakage |

Raw DML tests additionally verify owner/type/role updates and deletion/foreign
Owner insertion are denied; actual app role is `fincopilot_app`, nonsuperuser and
non-BYPASSRLS. All three tenant tables have both RLS flags true. Fixtures use the
non-superuser migration owner only for setup/cleanup; application and raw RLS
assertions never run as it. The hosted harness's operator cleanup uses its existing
guarded administrator channel and exact random generated identity/owner IDs, not
application superuser permissions. Child/Owner/workspace/user removal is one
transaction; existing demo/provider users remain intact.

### Failures and fixes

An initial migration string delimiter failed static parsing before migration;
corrected and fresh/idempotent migration tests passed. React's synchronous-effect
lint caught initial loading setters: network snapshot retrieval is now separate
from async response application and event-driven refresh. No lint suppression or
disabled type/library checks was introduced. UI review found an old success notice
could persist across a stale update; acknowledgements now match workspace/version,
and the actual browser asserts its absence on409. These were fixed and retested,
not reported as successful initial checks.

## Security, limitations and approved exceptions

No real banking/customer data, custom identity/passwords, tokens in browser storage,
role escalation, automatic email merge, inferred source access, arbitrary upstream,
PII identifier field, paid/cloud resource, public listener, backup, resize, unrelated
project test, GPU scheduler or service-card change was added. Private development
HTTP/owner SSH/Keycloak session/MFA/revocation limits remain documented in P0-05.
Backend SQL uses bound values; dynamic update keys are from fixed typed DTO fields.
Errors/unknown IDs reveal no foreign metadata; no payload/SQL/token logging.

| Limitation / next owner | Handoff |
|---|---|
| Only Owner operations; delegated roles deny, no invitations/delete/owner/type transfer |Explicit P0-06 scope; future workflow requires review |
| No financial source tables, bank grants, shared-record consent or aggregates yet |P0-07/08/11/15 must extend RLS/service/source checks to real data; allocation alone grants nothing |
| RLS trusts verified backend/GUC derivation and maintenance operator; not a defense against malicious arbitrary runtime/admin SQL |P0-11 threat review; no BYPASSRLS or administrator credentials in app |
| Selection/drafts are ephemeral; previously served browser data cannot be retroactively erased by RLS |API rechecks every request; future cache/jobs/revocation require actor/scope enforcement |
| Pagination/100-ID scope bound, no idempotent create; timeouts may have committed |Reload before retry; no paid/one-business limit implied |
|4GiB/20GiB with owner-deferred backups |Retain constraints; measure workers/concurrency/cache growth before further capacity claims |
| Source remains uncommitted; legitimate author identity unset |Review exact external snapshot; no invented author/hash/push |

At12:41 UTC: MemAvailable2420016KiB (~2363MiB), root free4724424704 bytes (~4.40GiB).
API94.2MiB/256, web64.83/256, Keycloak490.2/1024, gateway14.9/64,
PostgreSQL44.96/512, RabbitMQ76.8/512, Redis6.738/128. These are point-in-time
readings, not a load/peak benchmark. Final receipt records a later post-check
snapshot; no OOM/new network exposure or resource-size change was observed.

## Documentation and rolling-wave impact

Required in-scope documents created/updated: ADR-005 before implementation;
workspace access/source/RLS/API/setup contracts; current API JSON/TS; root/package/
identity/frontend/backend/infrastructure/UI/test/security docs, ROADMAP, manifest,
this report. Original AGENTS, vision, foundation phase and execution/planning/
lifecycle rules are preserved. Owner business metadata is not a legal/tax claim.
No future-phase specification or additional implementation task was created.

P0DOC-001/003 were revisited: the implemented journey follows existing explicit
Phase0/P0-06 requirements and existing neutral UI conventions. Broader product
requirements/decision-log/design-system consolidation stays a maintainer proposal,
not an excuse to block or silently redefine the current required flow. New
P0DOC-004 proposes `docs/product/GLOSSARY.md` before P0-07 financial vocabulary
expands; required current semantics already live in the access/API contracts.
P0DOC-002 carries actual resource/RLS/trust/revocation risks to P0-11.

Phase0 has5/16 independently accepted tasks,6/16 only if this task is accepted.
No50%/75%/closure threshold. PLAN-01-001/PLAN-02-001 remain current planning actions.
Source/ownership contracts affect future Phase1 data ingestion, Phase2 aggregates,
Phase3 expense disclosure and Phase5 AI context; those phases must reuse them in
their reconciliation, with explicit sharing approval before cross-source exposure.
No material conflict with their provisional scope or new phase authorization is
asserted. P0-07/10/11/15 receive this seam; future workers must reauthorize actors
and source scopes rather than trust queued IDs or old UI/cache state.

## Review outcome / next action

P0-06 is `review`, not `completed`; ADR-005 remains Proposed. The exact final source
manifest/archive and staged/worktree patches are preserved outside Git on control/
VM under the P0-06 review checkpoint. Its digest is external to this report to
avoid a self-referential hash. Earlier accepted snapshots remain intact.
Independent maintainer acceptance of this concrete result is required by AGENTS
section4 before dependent P0-07. Do not auto-start another task or claim Phase0
complete. The P0-05 review gate was explicitly accepted and recorded separately.
