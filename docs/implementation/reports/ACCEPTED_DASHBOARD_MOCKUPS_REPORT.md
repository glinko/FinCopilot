# DESIGN-DASHBOARDS-2026-12-08 — accepted reference storage and integration

## Status and authority

Date: 2026-12-08 (America/New_York). Maintainer accepted the English overview
mockups and explicitly requested saving them in the repository, linking the
documentation/plans and merging to main for implementing agents. This records
maintainer design acceptance; implementation/pack/phase acceptance is separate.
Documentation and artifact checks passed as recorded below; no implementation
or phase approval is added by this reference-storage run.

## Baseline and preservation

Base: `8b31b566a05f9fd4ae9380c6d003415f505e1383`, fetched origin/main.
Branch: `codex/accepted-dashboard-mockups`.
Reused clean worktree: `C:/Users/admin/.codex/worktrees/tenant-admin-planning/FinCopilot`.
The original checkout's unrelated local design/roadmap drafts and other agents'
implementation worktrees remain untouched. No unmerged implementation is adopted.

Inspected current instructions, unchanged execution/documentation/planning rules,
CR-0001 closure, roadmap/Phase 2 readiness, three role contracts/plans and the
accepted English fragment. The repository previously had role requirements and
plans but no durable copy of this accepted interactive overview. Historical
source-bound evidence and accepted ADRs remain unchanged.

## Scope and artifacts

Copy the accepted fragment without a design edit to
`docs/design/mockups/role-dashboards.fragment.html`; export
`docs/design/mockups/role-dashboards.html` with the visualize skill renderer for
standalone viewing. Add the acceptance/index/handoff at
`docs/design/mockups/README.md`, including the LF-normalized SHA-256 and seven
screen mappings. Link it from UI foundation, the three role documents/plans,
Phase 2, P1-22's bounded diagnostic handoff and the roadmap.

Use one interactive reference, not seven independently drifting screen files.
Save only the accepted English version; the older Russian prototype and local
screenshots/inspection scripts are not implementation inputs. The export has a
sandboxed wrapper and optional presentation assets; it is not an application route,
public deployment, backend API or authorization implementation.

## Validation evidence

| Check | Command / artifact | Result |
|---|---|---|
| Baseline repository hygiene | `python scripts/check_repository.py` before edits | Exit 0; passed; 705 text files, no errors |
| Accepted-source identity | `python ../check-accepted-mockups.py`: LF-normalized source/copy SHA-256, staged blob and exported embedded fragment comparison | Exit 0; accepted hash 7fb717f2d591aea37748f84135473107a39ce59f8e85628a4f450afec70bd353 matches preserved source and export |
| Export | visualize `scripts/render.py` with English title | Exit 0; standalone generated; renderer's generic host-API warning reviewed: source uses optional widgetState/setWidgetState only |
| Whitespace and links / English additions | `git diff --cached --check`; `python ../check-accepted-mockups.py` (task-local read-only checker outside repository) | Both exit 0; 14 reference/documentation files, 143 local link targets, English additions, seven-screen mapping and three role/plan links passed |
| Final repository hygiene | `python scripts/check_repository.py` | Exit 0; passed; 709 text files, no errors |
| Standalone interaction/layout | `node ../inspect-repository-mockups.cjs` (task-local browser inspection against repository export, Chrome headless, external HTTPS blocked) | Exit 0; 63 audience/context/state/width combinations at 1100/390/320 pixels, no horizontal overflow or script errors; restricted fields, last-admin guard, self-demotion denial, invitation count, unchanged health on incident resolution and exact synthetic sums passed |
| Application/database/provider suites | Not run | Reference-only change; no application behavior changed |

Earlier in-chat inspection covered 63 audience/context/state/width combinations,
the exact projection fields, last-admin/self-demotion behavior, invitation count,
incident/health separation and synthetic sums. That is prior reference evidence;
fresh exported-artifact evidence is recorded separately above. Local controls work
with external HTTPS blocked; optional icon/runtime presentation assets are not
required for role/context/state interaction.
No passing product runtime, database/security suite, hosted CI or deployment is
claimed by reference checks.

## Documentation impact assessment

| Trigger | Artifact / action | State / handoff |
|---|---|---|
| Explicit mockup acceptance and storage | Mockup README/source/export: create | Accepted design reference; source identity verified before handoff |
| Implementer discoverability | UI foundation and three role documents/plans: link | Read reference with authoritative scope/API contracts, not as a permission grant |
| Existing development planning | Phase 2 and P1-22: link | Preserve proposed task mapping and bounded P1-22 diagnostics; no new dispatch |
| Roadmap evidence | Add stable DESIGN-DASHBOARDS reference | Design accepted, implementation/phase approval unchanged |
| Durable verification | This report | Reference/documentation checks passed; no product/phase acceptance |

## Planning assessment, limitations and recovery

Main at the inspected base records P1-01–P1-20 closed, 20/26 visible; approved
denominator/percentage and independent phase acceptance remain unresolved.
Phase 2/3 remain provisional. This run changes no milestone, manifest/task state,
worker/provider activation, live progress payload, automation or infrastructure.
The reference is available to existing role/Phase 2 planning; it is not permission
to run multiple tasks, bypass financial isolation or implement a future phase.

The reviewer controls and local mutations are simulation logic. Implementers must
use current server authority, real contracts and source-revision-bound tests. No
production data, secrets, private payloads or credential configuration is included.
Rollback is a normal documentation/reference revert; no database migration or
reset is required. Keep acceptance history if replacing the design later.

## Integration handoff

Integrate the verified reference/docs into main as explicitly authorized, preserve
unrelated changes and publish normal Git history without force push. Record the
actual resulting commit in external handoff metadata, not as a self-referential
hash inside the same report. Other agents should start at the mockup README and
the appropriate SADM/TADM/EUSR plan before an authorized implementation task.
