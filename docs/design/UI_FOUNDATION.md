# UI foundation and route map

The consolidated [Design System](DESIGN_SYSTEM.md) records this foundation under
**CLASSIC**, with the supplied **MODERN** design and a possible **PROFESSIONAL**
extension. The [Modern integration plan](modern/IMPLEMENTATION_PLAN.md) schedules
shared components alongside Classic and Present/Past after its first verified
dashboard slice. The catalogue separates source behavior from future requirements
and describes the proposed presentation-switching contract. The historical
availability and review records below remain preserved in their original scope.

Current06 source adapts existing Owner workspace forms and selector within the
verified Organization context; no redesign or feature-derived financial grant.
Onboarding/settings mount only below a verified tenant boundary and workspace
provider. The provider key includes actor/tenant/session generation and versions;
changes clear old records/drafts, abort reads and discard late responses/navigation.
A tenant admin sees only own permitted workspaces; Unified stays within that tenant.
Financial/delegated/AI/banking features remain unavailable. The original route map
below is retained, with this amendment superseding its earlier availability state.
Shared07 runtime remains unchanged; partial tenant deployment is forbidden.
See [workspace API](../api/WORKSPACES.md) and [frontend runbook](../development/FRONTEND.md).

Organization changes, revalidation, failures and logout unmount old route state
and remove its theme; stale responses cannot restore it. Safe first-party and
synthetic Harbor themes share layout/navigation and a local logo asset. Three
strictly validated colors customize canvas/ink/action tokens; brand text is escaped.
No remote/executable brand payload, flag-derived permission or financial UI is added.
Full accessibility conformance and integrated tenant/session/workspace/financial
acceptance remain separate gates.

P0-04 implements a responsive **development preview**, using the existing phase
navigation and synthetic-only boundary. This is a provisional neutral foundation,
not final brand approval or evidence of live financial features. The interface
does not collect passwords, assume a workspace grant, connect a bank or call AI.

| Route | User-facing state |
|---|---|
| `/` |Landing, development-preview label, link to explore |
| `/today` |Account-connection action disabled; actual preview API loading/error/empty state |
| `/understand` |Insights unavailable; no mock charts or aggregates |
| `/future` |Forecasts unavailable; no prediction or safe-to-spend claim |
| `/review` |Transaction review unavailable |
| `/journey` |Goals/progress unavailable |
| `/ask-ai` |AI unavailable; no prompt input or inference |
| `/accounts` |No connected accounts; no connector UI or credentials |
| `/settings` |Links to Owner workspace settings and future privacy controls |
| `/settings/workspace` |Versioned Owner name/declared Business metadata editing; Unified has no settings |
| `/settings/privacy` |Labelled disabled permission selectors, “Not configured”; no consent submitted/stored |
| `/login`, `/register` |Hosted Keycloak sign-in/registration links; no custom password fields |
| `/onboarding` |Explicit synthetic Personal/Household/Business creation; atomic Owner membership |
| Unknown route |404 recovery link, no fabricated successful page |

The eight primary links are Today, Understand, Future, Review, Journey, Ask AI,
Accounts and Settings. Desktop uses a fixed sidebar; mobile uses an inline
collapsible menu, not a modal requiring a focus trap. The active route is marked
with `aria-current`, including nested settings routes. P0-06's labelled selector
works at desktop/mobile widths using permitted Owner workspaces and a computed
Unified scope. Selection is ephemeral, revalidated and grants no source/bank
access. P0-05 protects these shells using server-verified BFF sessions and a
client expiry/outage guard; the API independently enforces authentication.
Landing/login/register remain public. No workspace permission follows from login.

## State and data boundaries

Reusable StatePanel distinguishes loading, empty, error and explicitly synthetic
demo. The Today panel calls only the generated client's foundation metadata
endpoint. Successful metadata means the preview is available, not that financial
records exist. Failure remains an error with a fixed message and retry action;
it never silently becomes demo/empty. Server exception/response details are not
rendered. No financial balances, sample transactions or charts are invented.

Future authorized data must stay behind the typed API boundary and server-side
permission checks. No token/localStorage persistence, production fallback,
unsanitized external HTML, external fonts, telemetry script, bank/AI request or
browser speech facility is introduced. API calls use same-origin rewrites to the
fixed private backend; no caller chooses an upstream or receives a server secret.

## Provisional presentation conventions

Use system fonts, navy navigation, off-white canvas, blue actions and high-contrast
ink/muted text. Foundation tokens live in `apps/web/src/app/globals.css`. Shared
Button uses Tailwind, Radix Slot and class-variance-authority in a shadcn/ui-compatible
structure. Components remain source-owned in `packages/ui`, with explicit variants,
disabled behavior, semantic HTML and visible keyboard focus. Lucide icons supplement
text and use `aria-hidden` when decorative. No icon-only action lacks a label.

Targets have at least44px height where interactive; forms have actual associated
labels and explanatory text. A first-focus skip link reaches focusable main
content. Reduced-motion preferences disable transitions. Error alerts and loading
status use appropriate roles. Layouts must avoid horizontal overflow at320/390px
and desktop widths; disabled future actions must remain visibly unavailable.

This is basic accessibility evidence, not a claim of complete WCAG conformance.
P0-05 adds real hosted identity browser checks. Consent, banking, financial charts
still need their own usability/accessibility/authorization tests. P0-06 adds actual
workspace creation/switch/settings/Unified and cross-user browser/API/RLS checks.

P0DOC-003 proposal: before the component set grows, consolidate reviewed tokens,
variants, responsive behavior, accessibility and financial display rules into
`docs/design/DESIGN_SYSTEM.md`. Current route/state conventions suffice for this
task; the broader design-system proposal does not choose a final product identity.
P0DOC-001 product requirements/decision log remains before real workspace/onboarding
choices; current shells reuse existing phase requirements without adding scope.
