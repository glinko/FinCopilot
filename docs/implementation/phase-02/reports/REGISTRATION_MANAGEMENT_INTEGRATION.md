# Phase02 registration/tenant-management pack integration

Date: 2026-12-08 (America/New_York). Status: authorized planning/main/roadmap update;
structural/native checks passed; main/metadata publication pending. No code implementation, accepted pack/phase,
infrastructure or actual identity/delivery/provider readiness is claimed.

## Authority and baseline

The maintainer agreed not to expand Phase01 and explicitly requested separate
Phase02 registration/tenant-management tasks, numbering/dependencies/tests,
English documentation, merge to main and public roadmap publication.
Baseline `9cdc6de7a982690a9ff02f2473a64cb66896743c`; owned branch
`codex/phase02-registration-management`, owned planning worktree. Read applicable
AGENTS/planning/documentation rules, accepted ADRs/phase specs and actual identity/
tenant/role/presentation contracts. Source draft fingerprints are in
[SOURCE_PLANNING_INPUTS](../SOURCE_PLANNING_INPUTS.json).

The original dirty65af0dd checkout and its untracked Russian proposals are read-only
inputs, not merged implementation. Reconcile their stale P1-17/Phase01 placement
and mode-default proposals with current main/ADR-025. Preserve source files,
other agents' worktrees, accepted Phase00/01 reports and actual runtime evidence.

## Changes and numbering

- [ADR-026](../../../decisions/ADR-026-phase-02-registration-and-tenant-management.md)
  records maintainer placement/scope. P2-01–37 stay stable, P2-25 stays Plaid.
  P2-38–51 are14 new bounded tasks; old P2-38 closure becomes P2-52, last.
- Added14 task specs plus English registration, mock-delivery and platform tenant
  management plans. Wider management uses PLAN-PLATFORM-TENANT-001 to avoid
  confusing the existing PLAN-TENANT-ADMIN-001 own-tenant role plan.
- New graph separates verifier/authority contracts, capture, public brand, customer
  enrollment, email/phone, common social linking and three provider-specific
  internal slices, platform bootstrap/lifecycle, atomic publication, presets and
  final registration/management integration. No full proposal hidden in a basic
  settings task or technical operations console.
- P2-21/22 additionally consume P2-49 publication interfaces; P2-23 includes P2-51;
  P2-51 includes P2-22 and all new functional leaves. Bootstrap foundation tests
  bind an already-verified immutable subject in a closed draft tenant; new-user
  contact acceptance repeats after P2-42 to avoid a procedural signup/bootstrap cycle. P2-24 repeats integrated
  L0/L1 coverage; P2-52 retains independent phase acceptance. Dependencies remain
  advisory with actual safety/interface gates, not automatic batch execution.
- Source62 TR/TA/MR cases retained in English, with10 additional internal R2 cases.
  Separate required L0/L1 from actual future L2/L3. All previous58 financial cases,
  provider/role/decision mappings are retained. Scoped repeats are not independent
  new runtime tests or evidence that an external provider worked.
- Existing authenticated settings/private membership writer stay protected.
  Public customer enrollment and new-tenant first-admin bootstrap have different
  authority/purpose; mode presets cannot override global principal preference.
- Early Phase03 owns actual MAIL-01/SMS-L2-01/SOCIAL-*-L2 and existing HH-01/OPS-UI-01;
  Phase07 owns production-domain/release evidence. Targeted handoff only, no new
  Phase03 pack or speculative phase/module scaffolding.

## Evidence-level and acceptance contract

Required Phase02 integration uses actual owned internal issuer/BFF/DB/browser and
protected capture. It is not a phone form setting verified=true or a forged user
header. Genuine unsupported verifier/broker compatibility remains blocked for its
slice. No shared issuer upgrade/extension is selected merely by this document.

TR-04/05/06/07/21 actual L2 and TR-24 L3 are staged named obligations; mixed-level
cases record earlier internal evidence separately. Missing credentials never
become successful hosted proof. Whole real support for all five methods remains
the parent feature outcome. No waiver of financial correctness, consent, access,
secret safety, privacy or owned cleanup. The pack stays draft and all52 tasks
pending with no approved mandatory denominator/percentage or execution authority.

## Validation

| Check | Actual result |
|---|---|
| Graph/schema/spec/case/link/English validation | Exit0:52 pending tasks, complete acyclic closure,720 case assignments/202 distinct required case IDs,62 preserved source cases+10 internal cases, six named later L2/L3-only IDs,632 local links; all step tables match matrix |
| Phase01/accepted ADR/acceptance/reference/source preservation | Passed: no staged Phase01 changes; accepted ADRs/curated acceptance/checkpoint preserved, three source draft hashes and eight original design hashes unchanged |
| Existing progress projection tests and publisher trust/rollback tests | Exit0 after rebase at757f42a7: full progress pytest25 passed/5.42s; publisher unittest17 passed/1.300s. Initial5616a7ca also passed25+17; no new financial/identity/provider implementation is claimed. |
| Repository hygiene/whitespace and focused Python style | Exit0 after rebase:863 text files, six binary/large references skipped; whitespace and progress-test Ruff check/format passed |
| Secret-value absence, values suppressed | Passed: supplied secret/client values absent from every tracked file; values suppressed |
| Hosted reader/source ancestry/metadata-only publication | Pending |
| Financial/identity/provider implementation tests | Not run; no implementation is added and future cases are not passing evidence |

## Documentation impact and rolling-wave review

Updated the phase spec, manifest, all affected task/matrix references, role/product/
design/tenant/identity handoff, vision, roadmap and curated projection together.
Accepted ADR-014/021/022/024/025 and historical reports remain source-bound; new
ADR-026 expressly supplies the compatible scope/placement amendment. Phase01
manifest, implementation/acceptance/closure scope and current checkpoint remain
unchanged. Do not expand Phase01 just to satisfy this new registration request.

Phase02 requires final reconciliation after accepted P1-26, required independent
pack review and explicit execution authorization. P2-38 must pin actual role/
verifier/publication/lifecycle/retention/assurance contracts before writers; routine
compatible choices follow policy, real material departures require a decision.
No migration IDs, production domain, SMS vendor, paid budget or issuer upgrade is
invented. New work does not reopen accepted data-foundation tasks automatically.

## Main publication and recovery plan

After checks, merge/push normally without force or touching other agents' work.
Generate committed compatible curated JSON in the isolated source checkout, then
publish frozen bytes through an inspected stdlib helper and actual deployed reader.
Use existing operation/snapshot locks, source ancestry, protected prior valid pair
and atomic rollback. Preserve actual application release, container IDs/images/
start times, runtime markers and schedules. Record exact source/digest/time and
HTTPS/readback in a later receipt. No application deployment, provider/issuer/
SMTP/SMS/DNS activation, messages, migration or financial data operation is implied.

## Concurrent main integration refresh

While preparing the merge, main advanced to
`b055940cf4b60b2d2f04ac727363df99eaa82aad`, incorporating accepted P1-23/P1-25 at
1ac0cfa, their code/schema0032 and the maintainer's further-load-test deferral.
Rebased this documentation branch, resolving only the two overlapping roadmap/
curated-metadata files: retain upstream Phase01 acceptance/status/report string
contracts/checkpoint and add our52-step Phase02 inventory and later-phase handoff.
No Phase01 task was expanded or its accepted code rewritten by this change.
Original planning baseline9cdc6de and initial native5616a7ca check remain historical;
repeat compatibility checks on the new source before publication. Current source
has25/26 closed and checkpoint P1-25; actual runtime marker stays separately gated.
