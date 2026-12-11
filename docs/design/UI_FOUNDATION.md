# UI foundation and route map

Current baseline1120246: review publication4895818/schema0031 is verified; see
[receipt](../implementation/review-environment/P1-21-24_PUBLICATION.md). P1-20
financial views and P1-21/22/24 source work supersede older foundation availability
notes. Privacy action activation remains unavailable under that receipt. The
[Phase02 pack](../implementation/phase-02/README.md) adds the planned role dashboards,
[CLASSIC/MODERN catalogue](DESIGN_SYSTEM.md) and
[MODERN delivery](modern/IMPLEMENTATION_PLAN.md). New users default to MODERN after
readiness; existing users keep CLASSIC unless they switch. No mode switch or full
analytics/admin application is claimed implemented by these documents.

The maintainer accepted the [English dashboard overview reference](mockups/README.md)
on 2026-12-08. Its [standalone preview](mockups/role-dashboards.html) and preserved
source cover system administration, tenant administration, Personal, Household,
Business, Unified and the restricted business recipient. Implementing agents must
use this accepted overview with the role/API contracts and SADM/TADM/EUSR plans.
Reviewer audience/state selectors and local mutation examples are not product
permission controls. Design acceptance does not enable routes or approve a phase.

The 2026-12-08 [end-user matrix and English copy](../product/END_USER_ACCESS.md)
define Personal, Household, Business and Unified dashboard boundaries, with
[draft mapping into existing Phase 2 tasks](../implementation/END_USER_ACCESS_PLAN.md).
Expose only permitted contexts and evidence, explicit period/currency/reporting
basis, freshness and coverage. Context/presentation selection grants no source,
household or recipient permission. Unified writes resolve an exact resource;
partial/unknown/denied/conflict states never become zero or hidden-source metadata.
Do not add live controls for planned analytics/sharing/privacy features. Tenant
and system administration retain their separate authority and navigation.

System administration has a documented [role/data/action boundary and English
copy](../product/SYSTEM_ADMINISTRATION.md) and [draft delivery track](../implementation/SYSTEM_ADMINISTRATION_PLAN.md),
dated 2026-12-08. Its planned console is distinct from tenant administration and
financial Today: authorized environment, technical health/usage, incidents,
runbooks and minimum tenant operations metadata. Current operations grants are
required; no role-switching grant, financial widgets, customer lookup or payload
viewer is introduced. Candidate repair controls remain absent until their exact
action catalog/API is approved and verified. Preserve stale/unknown health and
uncertain action outcomes; all new labels/messages are English. This is not an
implemented route or a change to the current route map.

Tenant administration scope was approved on 2026-12-08; implementation is pending.
See the [role, data/action matrix and English dashboard copy](../product/TENANT_ADMINISTRATION.md)
and [draft delivery track](../implementation/TENANT_ADMINISTRATION_PLAN.md).
The proposed administration surface contains participants, tenant roles,
invitations, safe organization settings and minimal administrative history. It is
separate from financial Today and system operations, requires current tenant-admin
permission, and contains no participant financial widgets or impersonation action.
Do not add an active route/control or a role-switching capability from this design
record. All new interface copy for this scope is English. Existing route evidence
below remains source-bound and does not establish administration implementation.

P1-20 source extension: the [financial browser](../architecture/FINANCIAL_BROWSER.md)
defines current account/history/review/quality, connection lifecycle and privacy
navigation. ADR-022 adds read-only `/business-shares` and opaque detail links for
existing grants, bound directly to tenant/session scope without requiring source
workspace ownership. Grant/revoke/enrollment, async export/erasure and analytics
remain separate. Earlier availability statements below are historical; source
verification is distinct from the deployed application version.

Historical CR-0001 source06 adapted existing Owner workspace forms and selector within the
verified Organization context; no redesign or feature-derived financial grant.
Onboarding/settings mount only below a verified tenant boundary and workspace
provider. The provider key includes actor/tenant/session generation and versions;
changes clear old records/drafts, abort reads and discard late responses/navigation.
A tenant admin sees only own permitted workspaces; Unified stays within that tenant.
At that historical slice, financial/delegated/AI/banking features were unavailable. The original route map
below is retained, with this amendment superseding its earlier availability state.
That shared07 runtime statement is historical; current publication is in the receipt above. Partial tenant deployment remains forbidden.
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


## Current consumer handoff

The first Modern Present/Past and Business/Unified consumers now exist in source.
See the [current delivery handoff](DESIGN_SYSTEM.md#p2-17--p2-27-implementation-handoff)
and linked task reports for actual status/evidence. Hosted availability stays off;
no phase acceptance or deployment is inferred.
