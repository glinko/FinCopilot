# Tenant foundation security boundary

Current status: the [foundational CR gate is closed](../implementation/phase-00/CR-0001_CLOSURE.md)
and [review publication4895818/schema0031 is verified](../implementation/review-environment/P1-21-24_PUBLICATION.md).
The source06/0007 and remaining-gate narrative below is historical staged evidence,
not a current pending foundation review or original07 deployment. Current source/
Owner/consent checks and explicit narrow ADR-021/022/023 exceptions still apply.
Future tenant administration uses the Phase02 plan; no blanket finance bypass.

2026-12-08 product decision: [tenant administration](../product/TENANT_ADMINISTRATION.md)
is approved in scope for participants, tenant roles, invitations and safe settings,
without other users' financial access. The [delivery plan](../implementation/TENANT_ADMINISTRATION_PLAN.md)
is draft; no runtime directory or membership/configuration writer is introduced
by this documentation. Preserve the historical foundation evidence below and its
separate trusted-maintenance boundary until a verified implementation replaces it.

Current06 source extends accepted03/04/05 with tenant-consistent workspace roots,
compound FKs, immutable associations, Owner policies, within-tenant Unified and
fresh browser generation/CSRF through commit. Source privacy is independent of
administrative role and allocation. See [workspace access](WORKSPACE_ACCESS.md).
0007 replaces global legacy financial context with lifetime-bound tenant/workspace
permissions and scoped writers/RLS. Old unscoped connection overload is removed.
Financial tests run current0007; independent07 acceptance remains pending. Original
foundation details below are historical where superseded by these amendments.
No partial shared deployment or CR closure.

Verified global OIDC identity is an unchanged P0-05 input. Organization membership,
workspace/source permissions and consent are separate. This slice grants only minimal
own-membership/eligible-tenant metadata and selected safe settings reads. No product
administrator gains finance or membership/config write rights.

Bootstrap sets only a verified actor GUC and reads the caller's own active memberships.
New table RLS uses a narrow SECURITY DEFINER boolean predicate owned by the trusted
migration role to avoid recursive policies. A separate fixed verifier locks active
tenant/membership rows FOR SHARE, returns only role/versions and denies absent/invalid
membership. Only after this check does the manager set transaction-local tenant GUC.
Missing/malformed actor/tenant context yields no settings rows; same identity in A/B
cannot read B settings under A context. No session-wide SET or global tenant fallback.

The three new tables have ENABLE/FORCE RLS, SELECT-only app grants and separate trusted
migration maintenance policies. PUBLIC function execution is revoked; trigger helpers
are not app-callable. Versions advance on trusted lifecycle/config updates; identity
reassignment is rejected. Runtime is not owner/superuser/BYPASSRLS. Trusted DB operators
and a compromised backend that can choose arbitrary SQL/GUCs remain outside this RLS
authentication boundary; the service derives context from verified Principal only.

The verification transaction holds locks until success/rollback, so a conflicting
membership revoke or tenant suspension cannot commit mid-context. Fresh operations
then recheck authoritative active status and generations. Future writer/revocation
services must use the same ordering, not stale cached permission objects.

Settings contain no secrets/provider credentials, remote assets or executable content.
Known feature values are strict booleans and cannot authorize source access. Tenant
control writes are operator-managed synthetic fixtures/migrations only; HTTP admin
mutations require their own audit and authorization before implementation.

Important remaining gates: legacy workspace/financial RLS and writers are still the
old user/Owner boundary. P0-05/06/07 must wire active session/tenant context and compound
workspace/financial policies before any multi-tenant capability is deployed. P0-11
owns final threat/data/access/consent/retention/audit documents and review. Tests here
prove the added foundation, not overall WL completion or production security.
