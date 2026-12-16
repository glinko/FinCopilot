# Identity, enrollment and management contracts

P2-38 reconciles the existing identity foundation and defines the bounded L0/L1
interfaces approved by ADR-025/026/027. It adds a separately manually enrolled
management-authority predicate and a current-context reader. It does not deliver
the later registration, delivery, enrollment or management console workflows.
Actual source-bound results and method-compatibility findings belong in the
[task report](../implementation/phase-02/reports/P2-38_REPORT.md).

## Existing identity and independent authority

The approved issuer/BFF owns credentials and normal verification. Existing OIDC
code flow, state/nonce/PKCE, exact callback allowlist, bounded JWT validation,
encrypted opaque cookie and current browser session-generation checks remain.
The application's canonical user is the existing UUID bound to issuer + subject.
Email, telephone, a social email claim or matching contacts never merge users,
select an issuer, create tenant membership or grant financial access. Compatible
username login and existing UUIDs/subjects/memberships are preserved.

The current trusted issuer literals are
`http://localhost:18080/realms/fincopilot-dev` for development and
`https://fincopilot.rootnode.cv/identity/realms/fincopilot-review` for review.
The new contract does not alter the shared issuer, its clients or its flows.
Static realm JSON and a supported provider name are not evidence that a method
is configured or verified on a running issuer. Phone/Apple compatibility and
email action capture must retain their actual observed or unverified status.

These authorities remain distinct:

| Authority | Scope |
|---|---|
| Verified identity | Current principal/session; no automatic tenant admission |
| Tenant membership / administration | Existing selected-tenant role and version checks; P2-31 member-management contract |
| Platform tenant management | Explicit manual capability and exact environment/instance/scope; never inherited from a tenant, portal or technical-operations role |
| Financial Owner / recipient | Existing source/workspace/consent or eight-field recipient grant; no management bypass |
| ADR-027 human analysis | Effective customer agreement, source/purpose rights and current staff profile; management is not staff analysis |
| Presentation preference | Existing global principal preference; tenant joins or management grants do not reset it |

`portal_verify` remains a collaboration ACL. Local technical metrics and the
future P2-35 operations grant are not platform management enrollment. Existing
staff agreement/refusal/withdrawal and source-rights functions are reused with
their actual boundaries; no legacy acceptance or staff action for a customer is
manufactured. See [member management](TENANT_MEMBER_MANAGEMENT.md),
[customer access](CUSTOMER_ACCESS_TRANSPARENCY.md) and accepted ADR-027.

## Typed registration and delivery boundaries

`identity_enrollment.py` defines these shared contracts; descriptors are not
authorization or evidence that their eventual consumers are implemented:

| Type | Boundary |
|---|---|
| `IdentityMethodReadiness` | Method, evidence level, readiness state and bounded evidence reference. Observed `verified` or `unsupported` requires attribution; unknown compatibility remains explicit |
| `EnrollmentPolicy` | Exact tenant and revision, `closed` / `invite_only` / `approval_required` / `open_customer`, plus publication. Default is unpublished invite-only |
| `BoundAuthIntent` | Exact tenant/policy revision, browser-bound attempt, approved method and bounded UTC lifetime; no caller-selected issuer or callback |
| `DeliveryRequest` | Purpose/attempt/run/tenant/opaque-recipient references, selected mode and retry identity, with bounded UTC lifetime; no raw recipient or action secret in ordinary metadata |
| `DeliveryResult` | Same request and selected mode, closed outcome and bounded retry advice; capture is not actual delivery acceptance |
| `DeliveryPort` | Separate private secret recipient/content parameters; no new password or OTP verifier in the financial application |
| `ManagementScope` / `ManagementProof` | Exact capability/scope target and current grant revision; neither is a bearer credential or financial `TenantScope` |

Intent/delivery descriptor lifetimes are capped at ten minutes by these models.
That cap does not extend the current five-minute BFF pending state, create a new
OTP lifetime, prove contact ownership or override a shorter actual verifier
deadline. Runtime challenge generation, consume, failure/resend budgets and
capture cleanup are the later identity/delivery consumer's responsibilities.

`BoundAuthIntent.is_current` checks published, non-closed matching policy,
revision, browser binding and time only. It never verifies identity, accepts an
invitation, approves enrollment, creates membership or authorizes bank access.
The eventual callback/join must repeat its real issuer, policy, lifecycle,
verification, consent and transactional checks. An unpublished policy admits
no one, including an apparently valid intent.

Delivery mode is explicit. `select_delivery_port` returns only the selected
configured adapter and otherwise fails unavailable; it does not fall back from
real failure or missing configuration to capture. Request/result identity and
mode must match. `capture` cannot claim real acceptance, and `real` cannot claim
a captured test message. This is an L0 port/selection contract: no adapter,
protected inbox, external sender, network bridge or working phone/social flow is
introduced here. Secret content and private identity references must stay out of
ordinary logs, errors, analytics and public test artifacts.

## Minimal management grant and current context

Append-only migration `p238_0053` follows `p231_0052`. It seeds no grants and
changes no existing user, membership, role, issuer, source or consent. The private
`app.platform_management_grants` table stores:

- Grant/user UUID, captured canonical issuer/subject, actual environment and
  synthetic instance ID.
- One capability: `registry_read`, `tenant_lifecycle`, `first_admin_bootstrap` or
  `configuration_publish`.
- One exact scope: `platform` with null tenant, or `tenant` with an existing
  concrete tenant UUID. No implicit wildcard, role inheritance or scope fallback.
- Positive revision, `active` / `revoked` / `quarantined` state and creation/update
  timestamps.

Each capability is independently enrolled. All four names can be explicitly
scoped at platform or tenant level, but a context request must exactly match the
stored combination. A platform proof does not satisfy a tenant request, and a
tenant proof does not satisfy a platform request. Future management writers must
still enforce the capability and target appropriate to their actual operation;
the existence of a named capability does not implement a writer.

Grant target, canonical identity capture, environment/instance, capability,
scope, UUID and creation time are immutable. Updates advance revision by exactly
one. Changes to the user's underlying issuer/subject do not redirect this grant:
the current reader compares the captured identity with the existing user and
the fixed issuer trusted for the current environment. Legacy or other-issuer
users are preserved, but are not silently enrolled as managers.

The table has forced RLS, a migrator maintenance policy and no direct application
or worker SELECT/DML. Helper execution is private. Only the following narrow
entry points are exposed to their designated database roles:

| Function | Allowed caller | Input / result |
|---|---|---|
| `app.platform_management_enroll(jsonb)` | `fincopilot_migrator` protected operator | `{user_id,capability,scope_kind,tenant_id,expected_revision}`; returns `{grant_id,revision,status}` |
| `app.platform_management_revoke(jsonb)` | `fincopilot_migrator` protected operator | `{grant_id,expected_revision}`; returns `{grant_id,revision,status}` |
| `app.platform_management_restore_quarantine()` | Existing protected `fincopilot_migrator` / `fincopilot_admin` / `postgres` recovery authority | Invalidates active grants, preserving historical target/identity metadata |
| `app.platform_management_context(jsonb)` | `fincopilot_app` through verified backend actor | Exact `{capability,scope_kind,tenant_id}`; returns only `{grant_id,capability,scope_kind,tenant_id,revision}` |

Enrollment requires an already existing canonical user on the current trusted
issuer. It cannot register users, merge identities, create memberships, assign
staff profiles or provision workspaces. `expected_revision=0` creates a missing
grant; re-enrollment or revocation requires the exact current revision. A renewed
grant advances revision, even when an earlier grant was already active, so old
captured proof does not regain currency. There is no public enrollment/revocation
HTTP route or product grant-management UI. Protected operator actions retain
their external authorization/custody record; this minimal current-state table is
not a complete management-action audit or an automatic authority journal.

All payloads have a fixed key set, bounded size, strict primitive types and UUID
shape validation. Invalid structure/UUID is SQLSTATE `23514`; unavailable actor,
identity, environment, scope or grant is `42501`; manual CAS conflict is `40001`.
Sensitive input or database errors are not reflected in responses.

## Lock and transaction lifetime

The environment helper reads and validates the protected synthetic guard and
exact current project/environment/instance. It does not request an unsupported
UPDATE privilege on the infrastructure guard. Environment maintenance remains a
separate protected bootstrap/recovery operation.

For a tenant scope, context/enrollment lock the active tenant first. They then
lock the actual user and the exact grant. Context holds user/grant `FOR SHARE`
through its caller's transaction; enrollment takes exclusive user/grant locks,
and revocation updates the grant. A concurrent revocation therefore waits for an
already authorized bounded context to finish; a new context after revocation
cannot use the old grant. No reconciliation lock or financial actor context is
installed by this reader.

The Python `management_context` uses the existing authenticated principal and
the actual transaction. Its `VerifiedManagementTransaction` has a bounded
lifetime, validates captured scope before use and re-reads the same proof after
the protected operation. Closed or changed contexts fail; a proof object cannot
replace the database predicate of a future writer.

`GET /api/v1/platform-management/context` is a cookie/BFF-session-bound own-context
read with the current session generation. It does not require an active selected
financial tenant, because neither selection nor membership grants management
authority. It returns the minimal current proof only: no registry, contacts,
canonical subjects, environment secrets, financial inventory, bootstrap or
configuration mutation. Errors use the existing sanitized no-store response
handling. Lock timeout/unavailability remains a bounded failure, not permission
to use a previous grant or another tenant.

## Lifecycle, recovery and delivery handoff

Grants are private global identity/management metadata with explicit instance and
optional tenant binding. Financial source export, erasure or synthetic demo reset
does not export another actor's grant or purge this independent authority shell.
Revocation removes usable management authority without deleting bank facts,
changing financial consent or transferring ownership. No new retention duration,
automatic expiration guarantee or global identity-deletion feature is selected.

Protected restore calls management quarantine before admission, even when the
existing suppression head is unchanged. Restored active grants become
`quarantined` at a newer revision; old proof remains unusable. Re-enrollment needs
a separate explicit current operator decision/CAS. Existing membership operator
reconciliation, source/privacy suppression and staff/job quarantine remain; this
function does not replace them or infer deletion of backups/provider data.
Database rollback is forward repair or protected restore, never destructive
downgrade or automatic reactivation from a historical receipt.

P2-39 owns real protected capture, P2-40/41 published auth entry and explicit
enrollment, P2-42/43 email/phone verification/recovery, P2-44–47 broker/linking
and provider-specific internal flows. P2-48 adds registry/lifecycle/bootstrap
writers and management UI; P2-49/50 own publication and presets; P2-51 integrates
their real L1 evidence. Actual external delivery/social-provider proof remains
named L2 work, and independent production release remains L3. This contract is
neither passing evidence for those consumers nor permission to activate them.

P2-38's current checks must separately cover actual restricted-role SQL/context
positives and negatives, manual grant CAS/revoke/restore races, no financial
bypass, clean/nonempty compatibility and actual issuer/BFF/browser behavior.
Contract-only selection/readiness checks are labeled L0. Missing method support
stays explicit; a fake verified flag, static realm fixture or green unit suite
cannot establish a working phone/Apple or hosted registration method.

## P2-41 admission recovery and customer agreement completion

The compatible P2-41 continuation reuses the existing staff-analysis document, authority and customer decision API for explicit accept/refuse controls with owned workspace/date/field scope and current document/CAS binding. Registration discloses identified tenant-admin/specialist account/transaction review; accepting enrollment terms is not analysis authorization. Defaults are empty, later accounts are excluded, stale decisions are discarded and an unknown write is reconciled by a fresh read. Source/provider rights and staff roles stay independent.

The0058 private recovery hook runs in protected offline privacy authority replay, including equal journal heads. It quarantines restored unfinished invitations/approvals, clears encrypted outbox contents and advances CAS without changing completed receipts/memberships/financial facts. A SQL dump cannot attest that restored pending authority remained unrevoked; a new deliberate protected reconciliation is required. Native row-snapshot replay and the actual full-dump restore carrier have separate evidence, recorded in P2-41's report. No new public recovery writer, identity key or production retention policy is introduced.
