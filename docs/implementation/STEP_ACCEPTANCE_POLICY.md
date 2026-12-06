# Step completion and independent phase acceptance

Status: effective maintainer decision. Authority: explicit instruction accepting
P1-05 and requiring independent review/acceptance only for phases P1, P2, P3 and
later; ordinary steps need no independent acceptance when there are no questions
or departures from the overall execution plan. Base: `009fec3`. This is a requested
governance update, not a self-granted agent permission.

## Effective rule

For Phase 1 and later, an implementer may verify and close a normal step such as
P1-06 as `completed` without another reviewer or maintainer confirmation when:

- The work conforms to the authorized project/phase/task plan and accepted ADRs.
- No unresolved question, conflict, material change or approval remains.
- Required checks, financial/security invariants and documentation have actual
  current evidence for the implemented revision.
- The report records source, results, limitations, documentation and handoff,
  and the reason this delegated completion route applies.

Code generation or a green build alone is insufficient. Missing mandatory
evidence and failed checks remain incomplete; never silently convert them into
passing results or exceptions. Already authorized exceptions keep their scope,
owner and revisit condition and are never passing experiments. Criticality,
financial/security subject matter, migrations or shared contracts alone do not
force another reviewer if their behavior is already in the approved plan.
Routine compatible implementation choices proceed autonomously.

This delegates step completion, not changes to the plan. Raise actual unresolved
questions/departures before affected work: changed scope/accepted ADR, financial
semantics, source access/consent, data rights/retention, new external/paid service,
real-data use or deployment/exposure outside existing authorization. Obtain the
maintainer's decision, update the baseline, then apply ordinary step completion
when remaining conditions are satisfied. Do not ask again for a decision already
supplied. An explicit maintainer request to review a particular step still binds.

## Phase gate and manifest

Every phase still requires independent review of actual delivered source, full
Definition of Done, tests, exceptions and handoff, plus authorized phase acceptance.
A phase-completion carrier such as P1-26 remains `review_required: true`: accepting
it also closes the phase. An ordinary testing/audit step such as P1-25 is not a
phase gate merely because its name contains "Review". Next-phase implementation
and deployment retain separate authorization gates.

Keep schema version 1 and existing statuses. Normal Phase 1+ steps have
`review_required: false` and may transition `in_progress -> completed` after
verification. Use `review` for a real decision or explicitly requested review;
set/retain `review_required: true` for that exception and document why. After the
question is resolved, no mandatory second independent step acceptance is needed.
Never relabel a self-check as independent review. Phase 0 historical decisions,
closed CR-0001 and their recorded follow-ups are not retroactively accepted/erased.

Record closure mode: `implementer_verified` (this delegation),
`maintainer_accepted` (actual decision), or `independent_phase_acceptance` (phase
gate with reviewer/authority). Include implemented/tested revision, evidence and
decision/policy reference. Preserve existing historical acceptance records; do not
manufacture human reviewer names or chat approvals for future steps.

## Continuation, documentation and precedence

Default remains one assigned/selected step per invocation. Complete it and report;
this rule does not authorize a task batch, scheduler, push, merge, deployment,
infrastructure change or automatic phase promotion. An ordinary step left at
review by the old rule may be selected to verify source/evidence and close under
this policy without reimplementing it. Completed work needs authorized reopening.

This approved rule supersedes blanket independent step-review/self-acceptance
bans in AGENTS, contribution/execution/planning/documentation protocols, templates,
manifests, specs and earlier continuation wording. Product, authorization, testing,
financial and privacy requirements remain. Do not restore the removed gate via a
blanket "critical task" exception. Count verified delegated completions in planning
progress; keep truthful denominators and independent phase acceptance. New packs
must represent this distinction; do not rewrite historical reports to retrofit it.

## This documentation run

Scope: transcribe the decision, align active instructions/templates/Phase1 pack,
record explicit P1-05 acceptance at `009fec37a66b68e6b70c7eb73164a093e64f1d16`,
pin its two accepted migrations and refresh source progress metadata. No product
code, financial semantics, live provider call, new implementation task or runtime
deployment. P1-05's unverified new live vendor E2E stays a pre-enablement check.
Phase 1 accepted steps become 6; no mandatory denominator approval is inferred.

Actual validation results follow below. The maintainer request authorizes this
policy change; no second approval of the same rule is required.

Validation on Windows, 2026-12-05:

- `.venv/Scripts/python.exe scripts/check_repository.py --syntax`: exit 0;
  548 text files checked, no broken local links, syntax or heuristic secret-scan
  findings. This is repository hygiene, not a security certification.
- `.venv/Scripts/python.exe -m unittest discover -s tests/repository -p 'test_*.py' -q`:
  exit 0; 120 tests, 21 skipped. Platform/tool-dependent skips are not passing
  integration evidence. No product or provider tests were rerun for this policy change.
- Inline Python assertions using safe YAML parsing: exit 0; both phase manifests
  retain schema version 1, unique IDs, valid statuses/specification/report paths
  and acyclic dependencies. All 25 ordinary Phase 1 steps have review disabled;
  P1-26 retains mandatory review. Only P1-05 changes task status; six steps completed.
- The same assertions compare all 15 immutable migration hashes to accepted source
  `009fec3`, retain the previous 13 pins, and verify P1-05 public acceptance points
  to the accepted source without changing `public_pack_phases: [0]`.
- `git diff 009fec3 -- apps packages workers tests scripts infrastructure docs/implementation/phase-00`:
  empty; product code, tests, infrastructure and Phase 0 remain unchanged.
- `git diff --check`: exit 0. Git line-ending normalization notices for existing
  JSON/YAML files do not indicate changed migration contents.

Documentation impact: active governance, templates, the Phase 1 task pack,
acceptance log/reconciliation and source progress metadata are aligned. Historical
reports remain evidence of the rules and checks at their original revisions.
Phase 2 pack preparation remains future planning work; no phase baseline or
mandatory-task denominator is newly approved by this decision.
