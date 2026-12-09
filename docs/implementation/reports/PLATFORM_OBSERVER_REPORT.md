# Platform Observer — implementation record

## Assignment and baseline

The maintainer requested an expanded interactive platform/component map at
`https://fincopilot.rootnode.cv/observer`, based on the supplied provider → platform
→ tenants → users sketch and the current roadmap. English product labels follow
the existing documentation decision. This is a separately assigned project
documentation/navigation feature, not dispatch of a Phase 2 financial task.

Base: `ccbeb12`, branch `codex/platform-observer`, isolated worktree
`C:/Users/admin/.codex/worktrees/platform-observer/FinCopilot`. Original checkout
contains unrelated changes and is preserved. The base web production tree matches
published `b055940`; newer financial work remains in separate development branches.

## Reconciliation and plan

- Reuse the protected project portal API, approved customer-safe progress snapshot,
  session guard, source/deployment metadata and existing application/toolchain.
- Add a read-only `/observer` page with a layered component map, filters, zoom,
  searchable complete published task inventory and selected-component evidence.
- Derive status only from the authorized current snapshot. Preserve missing,
  partial, stale, accepted-step versus independent-phase versus runtime distinctions.
- Tenancy edges illustrate isolation/authority rather than financial data grants.
  No tenant/customer/provider inventory or financial endpoint is read.
- No manifest, denominator, percentage, financial/provider/consent contract,
  migration, dependency or infrastructure change is required by the implementation.
- Run source mapping, interaction/access invalidation tests, type/lint/build and
  responsive browser checks. Record actual results below before handoff.

## Documentation impact and planning

Create the Observer contract/runbook, link the page from the roadmap and project
documentation. Future phases remain conceptual and consume the existing roadmap;
this assignment does not author or approve their packs. Existing Phase 2 execution
and all source-bound financial reports remain unchanged. Public promotion requires
the repository's source-bound release acceptance; no approval receipt is fabricated.

## Validation and publication

Status: locally implemented and verified; maintainer accepted feature revision
`72a6a769a8fe337c04572e7879a6744daf22d153` on2026-12-09 for inclusion in the next
agreed release at `/observer`. See the [accepted handoff](../review-environment/OBSERVER_PUBLICATION_HANDOFF.md).
Publication of the resulting combined runtime revision remains separately tracked.
No green hosted CI, financial-task closure, phase acceptance or production
readiness is claimed.

Production browser checks uncovered an existing prerequisite: SessionGuard's
sign-in Link was automatically prefetched, issuing an unsolicited authentication
request while the session was being verified. Disable prefetch on that one Link;
the sign-in destination, identity/session contract and backend remain unchanged.
The browser transport refuses unexpected authentication/financial requests, so
this regression is checked without allowing or hiding the unexpected request.

An initial production build found duplicate generated development/production
LayoutProps declarations. The stopped task-owned development cache was moved to
ignored artifacts, without changing TypeScript checks. A clean production build
then succeeded. Initial UI failures were an accessible-label spacing mismatch and
an ambiguous Next route-announcer alert selector; explicit task labels and the
scoped alert assertion correct these without weakening their behavior checks.

## Final validation evidence

Environment: Windows, Node24.22.3, pnpm10.34.9, locked workspace dependencies,
Playwright1.65.2 / Chromium1255. Commands below ran from this isolated worktree;
pnpm was invoked through `npx.cmd --yes pnpm@10.34.9` with the pinned Node first
on PATH. All final listed commands exited0.

| Command | Actual result |
|---|---|
| `pnpm install --frozen-lockfile` | Existing lock reused; no manifest or lock change |
| `pnpm --filter @fincopilot/web exec vitest run tests/platform-observer.test.tsx tests/project-portal.test.tsx tests/portal-api.test.ts tests/tenant-boundary.test.tsx` | 31 passed; task mapping, acceptance/missing evidence, search/filter, future concepts, source/runtime separation, late-response fencing, portal/session/tenant regressions |
| `pnpm --filter @fincopilot/web typecheck` | Passed; final production build also reran TypeScript |
| `pnpm --filter @fincopilot/web lint` | No errors; one pre-existing unused `error` warning in unchanged `tests/review-profile.mjs:211` |
| `pnpm --filter @fincopilot/web build` | Final optimized build passed and includes `/observer`; no check was disabled |
| `pnpm --filter @fincopilot/web exec playwright test --config playwright.observer.config.ts` | 7 passed against the final standalone build, bound only to127.0.0.1:13017 |
| `python scripts/check_repository.py` | Passed, no hygiene/secret-pattern/link errors; heuristic scope, not a security certification |
| `git diff --check` | Passed |

Browser checks cover320/390/768/1440/1920px, no document horizontal overflow,
selection/search/filter, text alternative, zoom, keyboard, automatic unmapped-step
fallback, project-access invalidation and anonymous sign-in without any project or
financial read. Only synthetic session/project transport is used: these are not
hosted OIDC, database isolation, provider proof or actual publication checks.
Full backend regressions are not run for this frontend-only change.

The actual production entry was `node apps/web/.next/standalone/apps/web/server.js`
with PORT13017/HOSTNAME127.0.0.1 and the generated static assets copied into the
standalone output. An earlier `next start` probe warned that standalone entry was
required; the final browser evidence uses the correct standalone server.

The visual preview uses a read-only copy of the approved metadata projection:
source `c4b54abd99fe59c671977b73062356230f3194ee`, checkpointP2-08, generated
2026-12-09T15:07:40.718323Z, Phase0=16/16, Phase1=26/26, Phase2=9/52 recorded
closures. Healthy runtime receipt remains `review-20261208-p12325-b055940`.
This observation is a pinned preview, not an assertion that later progress stops.
Desktop preview:33 components,94 unique published steps, no page errors or document
overflow. Screenshot and synthetic transport inputs remain ignored local artifacts;
no credentials, customer/tenant directory or financial records are included.

## Release handoff and remaining gate

The original checkout, main, manifests, acceptance logs, existing progress/sync
files, runtime images, API, database, providers, workers and infrastructure are
unchanged. The Observer branch does not merge neighboring financial development.

The existing `scripts/review-stack.py` release gate requires an independently
accepted intended source and progress/source alignment. The live metadata source
above is newer than, and is not an ancestor of, this main-based feature branch.
Publishing an older main projection to satisfy that gate would regress accepted
roadmap evidence and is not permitted. No release receipt or independent acceptance
is fabricated and no guard is bypassed.

Recommended integration: accept/review the Observer feature, carry its isolated
commit into the next agreed runtime source after current development integration,
preserve the newer source-bound roadmap evidence, build the matching immutable
image(s), and apply the existing release/backup/rollback checks. Review the exact
resulting release revision and `/observer` host/path policy, then run authenticated
private/public browser checks and record a real receipt. Do not silently ship other
financial changes or introduce a new publication contract to work around alignment.
If a separate Observer-only release is desired before that integration, an explicit
release-contract decision is required. The compatible previous web/release remains
the rollback route; financial data and roadmap acceptance must not be rolled back.


## Actual integrated publication, 2026-12-09

Maintainer-accepted Observer is integrated with verified Phase2 through P2-10 and
P2-13 at releaseeed686b. [Publication receipt](../review-environment/P2-10_PUBLICATION.md)
records the immutable web image, actual private/public hosted OIDC/Observer checks,
Phase2/P2-10 at11/52, preserved data/rights and six healthy review/synthetic services.
The earlier undeployed handoff above is historical and is superseded for this
exact source. No production readiness or new financial HTTP/UI delivery is claimed.
