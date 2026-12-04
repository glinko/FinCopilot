# Security reporting and development boundary

Project maintainer: the repository owner, [@glinko](https://github.com/glinko).
The current repository is private. For an initial redacted development-security
report, use a [private repository issue](https://github.com/glinko/FinCopilot/issues/new)
and notify the maintainer through the existing authorized private project channel.
Check that the repository is still private before posting. A dedicated security
inbox/private advisory endpoint has not been configured or verified by this task.

Do not include passwords, tokens, raw financial records, account identifiers,
production logs, private keys or unnecessary personal details. Use a synthetic
reproduction and the minimum affected revision/path information. Arrange any
necessary sensitive evidence through a maintainer-approved secure channel.
If no such private channel is available, request it before transmitting details.
Do not create a public issue or claim a response SLA that has not been agreed.

The application is under development and supports no production release yet.
The current VM/workspace is synthetic-only. Production banking, customer data,
payments and external AI processing are not enabled. There is no claim of
security certification. The [P0-11 threat model](docs/security/THREAT_MODEL.md)
and [risk register](docs/management/RISK_REGISTER.md) describe current synthetic
controls and unresolved production gates; task acceptance remains source-specific.

Hosted OIDC/BFF identity, private-development threat assumptions, short sessions,
CSRF/JWT validation and provider revocation/MFA limitations are documented in
[identity](docs/development/IDENTITY.md) and [ADR-008](docs/decisions/ADR-008-identity-and-sessions.md).
HTTP loopback through owner SSH is development-only; production startup remains
unsupported. Authentication alone grants no workspace or banking permission.

P0-06 central Owner authorization, transaction-scoped RLS, migration-role trust,
scope/source disclosure restrictions and explicit delegated-role denial are in the
[workspace access contract](docs/security/WORKSPACE_ACCESS.md). Workspace ownership
does not verify legal ownership or grant bank/consent permissions.

P0-07 extends this boundary to financial facts, history, balances and decisions.
See the [financial integrity contract](docs/architecture/FINANCIAL_DOMAIN.md) for
FORCE RLS, revoked direct runtime DML, narrow migration-owned writers, independent
source/target checks and exact atomic allocations. Attribution never grants access.

Follow the existing [financial/privacy invariants](AGENTS.md) and
[P0-11 security task](docs/implementation/phase-00/P0-11_SECURITY.md).
P0-11 must confirm incident ownership, disclosure routes, response/retention
policy and security requirements before production readiness. No repository
visibility or security setting was changed to establish this reporting route.

Purpose-specific synthetic consent, scoped security audit and revocation ordering
are documented in the [privacy guide](docs/development/PRIVACY.md),
[access matrix](docs/security/ACCESS_CONTROL.md) and
[incident runbook](docs/security/INCIDENT_RESPONSE.md). Existing Owner/membership
never backfills consent; local revocation never claims provider/backups deletion.

Approved CR-0001 adds an explicit organization boundary in stages. [Current tenant foundation security](docs/security/TENANT_FOUNDATION.md) distinguishes verified metadata from pending financial tenant isolation. No partial tenant capability is deployed; existing CR gates remain mandatory.
