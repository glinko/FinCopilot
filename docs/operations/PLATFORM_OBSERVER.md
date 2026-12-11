# Platform Observer

The interactive `/observer` route presents the provider → platform → tenant → user
architecture and authorized roadmap evidence. It is a project documentation
surface, not system monitoring, a tenant directory or a financial console.
All content is English.

Publication status: the accepted Observer was published on2026-12-09 as part of
the [P2-10 integrated release](../implementation/review-environment/P2-10_PUBLICATION.md).
The [handoff and current verification](../implementation/review-environment/OBSERVER_PUBLICATION_HANDOFF.md)
now distinguish that actual publication from the original preparation state.
On2026-12-11 the route returns200 on the current healthy review/synthetic release;
access to project evidence still requires the existing authenticated authorization.

## Navigation and evidence

Select a component to trace its direct relationships and inspect its functions,
linked task evidence and authority boundaries. Zoom/scroll the diagram, or use
**All steps** for a responsive text alternative. Search names, functions or task
IDs and combine phase/state filters. The inspector retains all linked tasks,
including tasks outside the active filters, with an explicit notice.

Phase 0–2 tasks map to component groups. The inventory and statuses come from
the authorized current snapshot. Future phases remain conceptual until actual
packs are published. Green **Verified scope** requires `completed` and recorded
accepted closure for every linked task; missing and mixed evidence stay distinct.
Group verification covers only the individual tasks' recorded scopes.

Snapshot freshness/source and healthy published runtime source are separate.
The page never infers feature publication or production readiness from completion
or Git ancestry. Candidate runtime state is not a healthy publication receipt.

## Data and refresh contract

The page reuses protected `GET /api/v1/portal/projects` and
`GET /api/v1/portal/projects/{id}/progress`, browser session proof and existing
project authorization. Only the Financial Copilot project is accepted. No new
endpoint, customer/financial record request, provider call, secret, database,
telemetry destination or mutable operational action is added.

Evidence updates on explicit Refresh and the shared session revalidation event.
`apps/web/src/lib/observer.ts` contains relationships and explanatory boundaries,
never a second set of completion flags. Maintain task mappings and the coverage
check when task IDs or responsibilities change. Unmapped new tasks automatically
appear in an Additional Phase steps component; All steps always uses the actual
published inventory.

Project-access invalidation clears evidence and fences late requests. Failed reads
clear evidence rather than fabricate status. Stale validated snapshots show a
warning. Session/principal changes reuse the existing SessionGuard boundary.

Unauthenticated entry reuses the approved roadmap login return; after sign-in,
use its Platform observer link. The backend redirect allowlist is unchanged.
Host/path policy compatibility must be checked before publication; API permission
checks are never weakened to make the page accessible.

## Publication and rollback

Adding this route requires a new web image, not a metadata-only refresh. Preserve
current roadmap source ancestry: never replace a newer snapshot with older main
just to publish the page. No backend, schema, worker or provider change is needed.

Follow the existing source-bound release process, intended-revision acceptance,
authenticated browser checks and actual publication receipt. If release/projection
alignment cannot preserve newer evidence, reconcile instead of bypassing guards.
No independent approval is fabricated. Rollback uses the compatible previous
web/release configuration without rolling back data or roadmap acceptance.

Actual checks and publication state: [Observer report](../implementation/reports/PLATFORM_OBSERVER_REPORT.md).

## Local validation

Use pinned workspace tools and `pnpm --filter @fincopilot/web build`. Run the
generated standalone entry on127.0.0.1:13017 with its generated static assets, then
`pnpm --filter @fincopilot/web exec playwright test --config playwright.observer.config.ts`.
This suite intercepts only synthetic identity/project metadata; it never establishes
hosted identity, server authorization or provider readiness. Auth links must not
prefetch their authentication endpoint while session verification is pending.
