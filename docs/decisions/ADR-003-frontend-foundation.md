# ADR-003 — Responsive Next.js foundation

Status: Proposed. Date:2026-12-02. Independent decision reviewer/revision: pending.

## Context

The phase specifies Next.js/React/TypeScript with Tailwind and accessible shared
components. No accepted frontend exists; the generated API boundary is available
as a P0-03 review candidate. Identity, workspaces and financial data are later tasks.

## Alternatives

A separate SPA/framework would duplicate the phase's chosen application shell.
Mock analytics would misrepresent unavailable data. Connecting real banking or AI
to complete a shell is outside the approved foundation scope.

## Decision

Propose the implemented Next App Router shell, source-owned shadcn-compatible
Radix/Tailwind primitives, explicit unavailable/loading/empty/error/synthetic
states and same-origin generated API client seam. Reuse the existing phase's
eight navigation destinations. Use provisional neutral presentation tokens and
system fonts; no final brand or product-flow acceptance follows.

Deploy only through the existing private gateway to VM loopback13000, with a
non-root read-only standalone runtime. Build sequentially within the unchanged
compact guest, with memory optimizations and complete type/build checks.

## Consequences

No password collection, token persistence, workspace grant, bank connector,
financial analytics or AI call. Client route navigation does not authorize access.
Future identity/workspace/data flows must add their actual server contracts and
security tests. P0DOC-003 proposes a broader reviewed design system before the
small provisional component set grows. Runtime and browser tests must surface
errors rather than replace them with fake successful data.

## Reconsideration

P0-05/06/15 integration, approved product/design choices or measured build/runtime
limits. Changes to public ingress require the existing independent exposure gate;
stopping these project containers preserves data volumes and existing policies.

## CR-0001 implementation amendment —2026-12-02

Under approved [ADR-014](ADR-014-tenancy.md), retain this framework, routes and
neutral foundation. P0-04 remediation adds strict generated tenant metadata/config
consumption, memory-only versioned scope generations, abort/late-response handling,
unmount-on-invalidation and two safe themes. Client selection is metadata UX only.
It does not implement an active BFF tenant session or financial permission.
Historical global workspace components are preserved but gated in protected source
layouts until P0-05/06/07. No partial shared deployment. Dedicated isolated synthetic
preview verifies the new source without replacing the existing runtime. See
[frontend contract](../development/FRONTEND.md). Independent P0-04 review remains
pending; this amendment does not relabel the historical ADR's review record.
