# PLAN-PLATFORM-TENANT-001 — Platform tenant management and own-tenant configuration

Date: 2026-12-08. Status: English reconciled Phase02 plan under
[ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md).
Source draft fingerprints: [inputs](SOURCE_PLANNING_INPUTS.json). Phase01 placement
is superseded; no current management writer, UI or release is claimed by this plan.

## Separate authority, source reuse and boundaries

Existing tenant metadata/settings reads, session generations, RLS and manual
maintenance are a foundation, not a complete management console. Inspect the
actual source/migrations at P2-38; preserve tenant IDs, subjects and compatibility.
Keycloak administration is not the product tenant-management UI. Never expose
DB/issuer secrets to the browser or infer management from a portal/tenant role.

| Authority | Permitted planned scope | Boundary |
|---|---|---|
| Protected manually enrolled platform tenant manager | Minimum tenant registry, draft/create, explicit lifecycle and first tenant-admin bootstrap; approved catalog/publication authority | Separate capability/tenant scope; no finance, customer-contact search, identity impersonation or arbitrary command/SQL |
| Planned own-tenant administrator | Members/tenant roles, captured invitations, safe brand/registration/preset settings; all eligible customer accounts **and transactions** through the explicit ADR-027 staff-read path | Own tenant only; current customer agreement/source/purpose rights required; no platform entitlement self-grant, operations enrollment, bank credentials/tokens or environment switch |
| Technical operations principal | Existing P2-35–37 monitoring/incident capabilities | Read authority is not a platform tenant-management writer; OPS-UI-01 remains Phase03 |
| Financial principal | Existing exact workspace/source/recipient grants and consent | Management metadata never substitutes for financial authorization |

Tenant creation does not auto-enroll the operator or create a financial workspace.
First administrator accepts a management-authorized scoped invitation with its own
purpose; do not impersonate an existing tenant admin in an empty tenant.
Foundation tests can bind an already-verified immutable issuer-subject while the
tenant is closed/unpublished; email-addressed new-user acceptance is integrated
after P2-42 in P2-51. No fake verification flag or public signup dependency is
introduced to bootstrap the management foundation itself.
Current role mapping/assurance/last-admin and lifecycle semantics must be pinned
before writers. [ADR-027](../../decisions/ADR-027-tenant-staff-analysis-access.md)
adds the explicitly approved Statistics Analyst, Account Reviewer and Transaction
Analyst profiles, with scoped delegation under P2-31/38. No arbitrary custom-role
designer or universal platform role is introduced. Management endpoints stay
minimized; staff analysis has its own authorized readers and dashboards.

The earlier absolute exclusion of customer finance for tenant administrators is
superseded as a future product requirement, not reported as an existing runtime
capability. [Analysis delivery](TENANT_ANALYSIS_ACCESS_PLAN.md) and the
[criterion map](USER_STORY_TASK_MAP.md) bind this to pending tasks. Administrator
role itself covers all eligible own-tenant accounts and transactions; no extra
analyst self-grant is required. The platform registry remains metadata-only;
OPD-22–25 use the separately authorized [statistics projection](TENANT_STATISTICS_PLAN.md).

## Delivery mapping

| Source stage | Phase02 tasks | Outcome |
|---|---|---|
| A | P2-38 | Current schema/capability/bootstrap/publish/lifecycle/audit contracts |
| B | P2-48, reusing P2-31/32 and capture P2-39 | Platform minimum registry/lifecycle, idempotent first-admin bootstrap and management UI |
| C | P2-49 plus public consumer P2-40 | Safe brand drafts/preview/validation/publication and registration-policy settings |
| D | P2-49 | Versioned released-capability catalog, tenant ceilings and safe disable/downgrade |
| E | P2-50, shared P2-26/27/34 | Allowed widget/template catalog and tenant layout presets |
| F | P2-51/23/24 and P2-52 | Scope/security/upgrade/restore/browser proof and independent phase handoff |

P2-33 retains basic own-tenant settings/activity; it is not silently expanded into
the entire publication/control plane. P2-34 can link verified permitted management
screens without acquiring cross-tenant authority. Tenant lifecycle differs from
ADR-025 member deactivation; neither deletes global identity or financial facts.

## Product flows and publication contracts

Platform UI uses paginated minimum tenant metadata and allowlisted search; no
customer balances, transaction counts, contacts, global identities or raw logs.
Detail shows permitted lifecycle/config revision/publication/method readiness;
suspend/archive needs current authority, explicit target, reason and confirmation.
Pin effects on signup, existing sessions/workers, privacy controls and reactivation
before mutation. Timeout retries recover existing receipt before repeating effects.

Own-tenant UI edits only delegated safe brand fields, approved asset references,
validated color/typography tokens, support/legal links and published method/policy
configuration. Synthetic previews cover login/register/templates/dashboards.
No raw HTML/JS/CSS, remote-logo fetch, credential/issuer editor or arbitrary URLs.

Draft, validation and atomic published pointer reuse existing revision conventions.
Save/publish checks exact tenant, capability, policy/session generation, expected
revision, Origin/CSRF and retry idempotency. A failed validation leaves the prior
published snapshot intact. Draft preview is scoped, short-lived and synthetic;
public projection contains only published safe fields. Assets are immutable and
versioned; deleting an old draft cannot break a referenced published revision.

Publish validates asset safety/contrast/links, released capabilities, enrollment
policy, allowed methods and widget compatibility as one coherent snapshot. It
invalidates relevant caches/events/attempts. Stale tabs conflict instead of losing
updates. Restore creates a new currently validated revision, never reviving revoked
entitlements/grants, old OTPs, inactive tenants or former actor authority.

## Capabilities, presets and global user choice

Effective capability = released implemented platform capability intersected with
permitted tenant configuration, current actor permission and applicable consent.
Readers/writers use the same versioned allowlist; unknown/deprecated keys fail
closed. Existing metadata keys never become blanket authorization bypasses.

No checkbox configures paid/live banking, AI processing, OAuth/issuer credentials,
SMTP/SMS service or protected mock/live environment. Method readiness and delivery
mode are server-derived. Normal tenant admins never see the test inbox or OTPs.

P2-50 chooses approved templates/widgets/order/visibility and bounded parameters.
No tenant SQL/JS/monetary formula or frontend fork. Same authorized API/calculation
returns the same Money in both modes. Hidden widgets are layout, not financial
access control; their APIs remain independently authorized. No demo or foreign
financial values fill a missing capability in ordinary user mode.

ADR-025 global principal preference and new-MODERN/existing-CLASSIC defaults win;
tenant presets do not set per-tenant user mode preferences. Explicit unavailable
mode fallback preserves saved choice. Advanced organization overrides stay Phase08.
OPS-UI-01 for platform operations enrollment stays early Phase03, separate from
first tenant-admin bootstrap and ordinary tenant role management.

## Acceptance and release

TA-01–20 are preserved in English below; new R2-MGMT/PRESET cases and existing
TADM/SADM cases retain provenance rather than being counted as duplicated evidence.
Use real restricted DB constraints/RLS, clean and nonempty upgrade/recovery,
concurrency/revocation/restore, actual API/browser and accessibility evidence.
No financial authorization, privacy, consent or audit exception is granted here.

| Case | Scenario | Required evidence | Level |
|---|---|---|---|
| TA-01 | Management authority | Only an explicitly scoped management actor enters management functions; ordinary signup or forged role denied. | L1 |
| TA-02 | Minimum platform registry | Tenant list/detail excludes customer finances, financial counts, contacts and private global identity records. | L1 |
| TA-03 | Management tenant isolation | Own-tenant admin cannot read/write/preview another tenant or nested assets/catalog through guessed/mixed IDs. | L1 |
| TA-04 | Financial separation | Management authority never bypasses financial API/workspace/export/worker checks or actual non-bypass RLS. | L1 |
| TA-05 | Tenant bootstrap | Tenant draft/create and first-admin invitation are idempotent, with no default password, operator auto-membership or implicit financial workspace. | L1 |
| TA-06 | Delegation and revocation | Only permitted tenant roles are delegated; last-admin protection/recovery and lost authority prevent queued privilege gain. Platform operations enrollment remains protected manual in Phase02. | L1 |
| TA-07 | Versioned publication | Draft/save/validate/publish/restore and concurrent retries/timeouts preserve valid revisions, atomicity and receipts. | L1 |
| TA-08 | Asset safety | Unsafe logo/HTML/JS/CSS/URL, SSRF and oversized assets rejected; approved immutable assets preserve referenced versions. | L1 |
| TA-09 | Public versus preview | Publish updates the public allowlist; private drafts/settings/secrets remain private and preview uses scoped synthetic data. | L1 |
| TA-10 | Capability limits | Known catalog, defaults and platform entitlement ceilings enforced server-side; unknown keys and unreleased capabilities denied. | L1 |
| TA-11 | No activation checkbox | Provider/live/AI/paid/issuer/mock mode cannot be enabled by tenant checkbox or forged management payload. | L1 |
| TA-12 | Dashboard catalog | Preset/widget/parameter schema follows approved catalog; no arbitrary code/SQL or separate monetary calculations. | L1 |
| TA-13 | Presentation compatibility | Preview/actual destination preserve Money, current permissions and global principal preference; tenant presets do not set tenant-specific CLASSIC/MODERN preference. | L1 |
| TA-14 | Registration policy publication | Published open/invite/approval and allowed-method changes affect new/stale signup attempts without admin elevation. | L1 |
| TA-15 | Tenant lifecycle | Suspend/archive/reactivate preserve facts, grants and consent semantics; no remote destructive side effect or bypass of privacy controls. | L1 |
| TA-16 | Browser write security | Origin/CSRF/session generation/replay, role expiry and stale tabs protect mutations. | L1 |
| TA-17 | Attributable audit | Actor/action/revision/reason are accurate, atomic/recoverable, minimized and scoped. | L1 |
| TA-18 | Invalidation and restore | Caches, events, workers and restore cannot reinstate revoked capabilities or old authority. | L1 |
| TA-19 | Upgrade regressions | Clean/nonempty migration preserves tenant IDs/settings/read API and existing registration paths. | L1 |
| TA-20 | Management UI evidence | Keyboard/mobile/screen reader/contrast/error/conflict and source-bound runtime receipts; no local mock array presented as actual management. | L1 |

Update tenant API/OpenAPI/client, access/threat/retention contracts, public-brand
schema, catalogs, runbooks and reports with actual implementation. No migration
IDs or resources are provisioned by planning. Separate phase and release gates apply.
