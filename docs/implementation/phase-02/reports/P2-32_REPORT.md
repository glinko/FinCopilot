# P2-32 — Tenant invitation lifecycle

**Maintainer accepted on 2026-12-17** for the isolated synthetic scope.

**Completed, implementer_verified** under the [step policy](../../STEP_ACCEPTANCE_POLICY.md) at 0a2412f8 on codex/p234-organization in p225-plaid from e3423570,
2026-12-17. The maintainer explicitly included this work with P2-34 and
approved [ADR-036](../../../decisions/ADR-036-isolated-organization-administration.md)
only for the isolated synthetic stack.

P2-31 manages existing memberships and P2-48 bootstraps a first admin.
Neither supplies participant delivery. Reuse the current browser identity,
CSRF and tenant locks. The isolated issuer inbox works before selecting a
tenant. No global user lookup, domain enrollment, money or external mail.

INV-01, TADM-TEST-01/02/04/05/07. Migration p232_0068 follows p234_0067.
The invitation management and recipient functions own writes and history.
Only the verified account can see its pending capability in the inbox.
The browser uses an in-memory handler and rechecks the session. The API
derives a token from a scoped nonce, checks the digest on consumption and
returns only the tenant ID. A scoped uniqueness constraint, version checks,
row locking and a rolling quota enforce ADR-036. Existing and inactive
members cannot acquire a fresh membership through this path.

The first real acceptance returned 404. The pre-existing membership
privacy trigger requires tenant context. Set it only for the locked insert
and restore the prior selector. Keep the real actor. PostgreSQL tests cover
CSRF, wrong target, single use, concurrent acceptance, author loss, expiry,
cooldown, replacement, cancellation, recovery, existing membership, private
tables and concurrent budget use. Draft TAD-10-AC1–AC3 and OPD-06-AC1–AC4
coverage is limited to the ordinary participant mechanism. Delegation and
first-administrator authority are separate. MAIL-01 remains later work.

## Verification and operations

Changes include the organization API, private database functions, generated
OpenAPI and TypeScript, UI routes, tests and required CI case identities.
See [joint evidence and exact checks](P2-34_REPORT.md#integrated-verification)
for TADM-TEST-03/08/09/10 and the test revision. Follow the
[operator guide](../../../operations/ORGANIZATION_OVERVIEW.md) for recovery.
Forward repair preserves attribution. No shared rollout, provider calls,
new broker jobs, phase acceptance or change to Phase 3 sequencing.
