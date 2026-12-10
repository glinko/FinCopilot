# P2-16 — Personal and Household Today interfaces

Status: in_progress; preliminary interface delivery. Date: 2026-12-10.
Maintainer explicitly requested continued interface development in the same branch,
while the other agent completes P2-15 and integrates its P2-12/P2-14 work.
This is not task completion, phase acceptance, MODERN activation or deployment.

## Baseline and coordination

Base `40335855ac38c245efe80c762c06869fbbb64c7d`, clean branch
`codex/p2-26-presentation-preference` in the existing p226 worktree.
Fetched origin/main still48aabe4. The maintainer reports P2-12/P2-14 completed and
P2-15 active; their unpublished source/evidence is not yet available here. Their
stale main manifest flags are preserved, not reset or silently accepted.
P2-26's tested dde832c source, receipts, sealed migration and accepted completion
remain intact. No merge/reparent of migrations, backend/OpenAPI/client generation,
dependency upgrade, P2-15 implementation or shared review changes in this slice.

Selected task: P2-16, explicitly assigned preliminary UI mode under the advisory
dependency policy. Actual missing interface: P2-15 analytics transport/readiness,
liquidity and insight envelopes. Do not guess those contracts or complete P2-16
using mock outputs. P2-27 follows a verified CLASSIC Personal slice and remains
unstarted/MODERN unavailable.

## Reconciliation and bounded plan

Read task/phase/design references, story mapping, execution/documentation/planning
policies and P2-26 handoff. Reuse the existing tenant/workspace selector, generated
AccountView/TransactionView/CashSummary types, existing scoped DemoPanel loader,
exact Money renderer, canonical account/history routes and design tokens.

1. Prepare responsive Personal/Household Today components with actual legacy
   account/recorded cash observations; these are not available cash or planning.
2. Bind every displayed DTO to the active tenant and authorized workspace scope;
   reject malformed/foreign/duplicate identities, clear on denial or scope change,
   and retain healthy refresh DOM without restoring stale responses.
3. Reuse one existing read path rather than adding another financial engine or
   extra background account/transaction fetches. Keep synthetic activation/reset
   available as separate tools and retain Business/Unified legacy behavior.
4. Present explicit partial/unknown observation timing, separate currency/legal
   ownership, exact amounts and canonical detail links. New financial aggregates,
   Safe to Spend and insights remain visibly unavailable until actual P2-15 binding.
5. Verify frontend contracts, accessible error/loading/empty/partial/denied states,
   responsive layouts, stale reply rejection and unchanged context/scroll behavior.
   Native browser checks use isolated test resources and the shared resource lock.

No database/state/storage change, financial calculations, new sharing writer or
source permission. Rollback is a compatible source revert; P2-26 stays applied
and its migration/receipts are preserved. No financial browser storage.

## Documentation and phase planning

Required: focused Today presentation handoff, this report, own manifest status and
truthful public progress summary/limitations; API producer documents remain owned
by P2-15. Material shared-interface changes require integration after publication.
USR-04/06/07/08/09/15/17 remain criterion-level obligations; this slice does not
declare those whole stories implemented or approve TAN/TAD draft criteria.

Current branch has13of52listed completed steps, no approved mandatory percentage.
P2-16 remains in_progress and adds no completion. No50/75% milestone/phase closure.
Existing Phase3 provisional planning/Phase4 gap and maintainer deferrals retained.
Downstream P2-17/18/19/20/27/50 consume actual API results after integration; no
automatic task chain or status changes to another agent's work.

## Verification and continuation checkpoint

Initial Git clean; origin fetched and isolated current branch confirmed. Native
baseline/frontend evidence and actual new checks will be recorded below. No new
test was claimed passing at task entry. Next integration gate is actual P2-15 source/client
availability, followed by real analytics/financial/security/browser evidence before
P2-16 completion. Partial UI readiness is not that acceptance.

Native baseline at4033585: seven existing demo-panel/workspace-isolation/navigation
cases pass (6.32s). Preliminary current-source checks:166frontend cases pass
(54.16s, including19new Today cases), TypeScript exits0 and ESLint exits0 with
the pre-existing unused `error` warning in review-profile.mjs. Production/browser
and final source-bound validation results will be appended after execution.

Implemented: [Today presentation handoff](../../../architecture/TODAY_PRESENTATION.md),
runtime DTO validation, Personal/Household cards, exact Money, partial/unknown
observations, loading/error/empty states and preserved synthetic controls.
An equivalent scope-object refresh must not enter the load-effect identity;
the regression test checks retained DOM and unchanged financial request count.
The browser fixture adds explicit test-only records/denial/foreign payloads;
it does not establish real authentication, financial authority or P2-15 support.
