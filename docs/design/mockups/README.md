# Accepted dashboard mockups

Reference ID: DESIGN-DASHBOARDS-2026-12-08

Status: **Accepted by the maintainer as the overview design reference, 2026-12-08.**

The maintainer accepted the English dashboard mockups shown in this chat and
explicitly requested repository storage, documentation/development-plan links and
integration into main for other agents. This records design acceptance, not
application implementation, phase acceptance or deployment authorization.

## View and source

- [Open the standalone dashboard preview](role-dashboards.html) in a modern browser.
  From a repository checkout, open the file locally; a source-hosting file viewer
  may show HTML source instead of executing it.
- [Accepted editable source fragment](role-dashboards.fragment.html) preserves the
  reviewed markup, English copy, styles, synthetic fixtures and local interactions.
  The standalone file wraps the same fragment for use outside this conversation.
- [Storage/integration report](../../implementation/reports/ACCEPTED_DASHBOARD_MOCKUPS_REPORT.md)
  records baseline, validation and handoff.

Accepted fragment SHA-256, using UTF-8 bytes with CRLF normalized to LF:

```text
7fb717f2d591aea37748f84135473107a39ce59f8e85628a4f450afec70bd353
```

Git checkout line-ending conversion does not change the accepted content. The
original English fragment is copied without a design change; the standalone HTML
is an export, not a second independently designed version. Do not substitute the
earlier Russian prototype or rely on a private chat path.

## Screens and implementation owners

Use `Preview audience` to compare independent permission examples. For `End user`,
use `Financial context`; the Business example also offers `Restricted recipient`.
`Snapshot state` demonstrates current, stale and access-denied states.

| Preview | Accepted emphasis | Scope and development handoff |
|---|---|---|
| System administrator | Technical health, incidents, tenant operations metadata, measured usage and runbooks | [System scope](../../product/SYSTEM_ADMINISTRATION.md); [SADM plan](../../implementation/SYSTEM_ADMINISTRATION_PLAN.md). P1-22 supplies bounded diagnostics; console and conditional repair controls retain their own reviewed contracts |
| Tenant administrator | Original management overview: participants, tenant roles, invitations, safe settings and activity; future role sidebar and authorized analysis destinations are additional | [Current tenant scope](../../product/TENANT_ADMINISTRATION.md); [ADR-027](../../decisions/ADR-027-tenant-staff-analysis-access.md) adds all eligible own-tenant accounts/transactions by role under customer agreement/source rights. Static metadata-only mockup is historical, not the complete revised requirement |
| Personal | Own authorized source balances, spending/income, review and allocation evidence | [End-user scope](../../product/END_USER_ACCESS.md); EUSR-01/02/06 in the [delivery mapping](../../implementation/END_USER_ACCESS_PLAN.md) |
| Household | Own permitted household source and explicit coverage limits | End-user scope; EUSR-01/03/06. Membership is not a private-account grant; general sharing is not enabled by the design |
| Business, source Owner | Business cash separated from debt and purpose-based spending; no tax/profit conclusion | End-user scope; EUSR-01/04/06. Independent source/target authority remains required |
| Business, restricted recipient | Read-only granted portion and exact ADR-021/022 eight-field projection | End-user scope and accepted [ADR-022](../../decisions/ADR-022-business-projection-read-surface.md). No full source amount, remainder, source account, categories, balances or editing |
| Unified | Same-tenant permitted contexts, per-currency/basis totals and exact context drill-down | End-user scope; EUSR-01/05/06. No new Owner/write authority or freely spendable combined cash |

## Acceptance boundary for implementing agents

Treat this package as the accepted starting point for overview hierarchy, English
copy, navigation separation, visible permission boundaries and illustrative state
behavior. Reuse the actual application shell, components and generated APIs.
Adapt routine responsive/component details compatibly and record differences;
material changes to scope, disclosure, financial meaning or design intent need the
applicable maintainer decision. Product scope, accepted ADRs and actual server-side
contracts take precedence if a future implementation reveals a conflict.

The mockup is not an application component or authorization service. Its audience,
snapshot and recipient selectors are **review controls**, never product controls
that grant roles. Local participant/incident/invitation interactions are fictional
examples; no API, email, provider call or real permission change occurs. Do not copy
their local arrays, guards or precomputed money strings as backend business logic.

Preserve these implementation requirements:

- System operations remain separate from tenant/source/consent and financial data.
  Resolving an incident does not make stale health current or execute a repair.
- Tenant role changes preserve last-active-admin protection and revoke affected
  access; organization membership never creates a financial grant.
- Household coverage stays qualified; restricted recipients see only their
  exact fields, with actual current grant/source/consent/membership proofs.
- Unified uses one tenant and a stated reporting basis/currency, counts eligible
  contributions once, and resolves an exact permitted resource before writing.
- Stale balances are unknown, not zero. Denial removes protected views and drafts;
  late responses cannot restore them. Keep keyboard/focus and mobile behavior.

All numbers, organizations and people are synthetic. Fixture relationships are
illustrative, not complete production data or approved freshness thresholds.
Optional recovery actions, general sharing, privacy execution, forecasts and
production/provider capabilities remain subject to their documented task gates.
Design acceptance does not approve the draft Phase 2 pack, expand P1-22, change a
manifest count or reopen completed work.

## Subsequent contract clarification

ADR-023 now separately permits a protected eight-field recipient privacy export.
The accepted read-only share mockup still has no export/editor/source navigation;
this does not prohibit the separately authorized privacy workflow. Review runtime
activation remains unavailable under its current receipt. Keep the accepted
fragment/hash unchanged and implement current contracts rather than copying an
older availability statement as an absolute role restriction.

## Maintaining the reference

Keep the source fragment and standalone export together. Use the visualize
skill's `scripts/render.py` export flow when available to regenerate the standalone
from the fragment; it is not an application build dependency. Optional icon/runtime
presentation assets may use the export's allowlisted CDN; the dashboard data and
local interaction logic require no application service or production credentials.
The standalone state fallback replaces conversation persistence; no extra chat
action or external messaging API is used.

For an intentional future design revision, preserve this acceptance history,
record the changed screens/requirements and decision, update the source/export
and checksum together, and rerun relevant interaction/layout checks. Do not label
newly modified mockups accepted merely because this initial reference was accepted.
