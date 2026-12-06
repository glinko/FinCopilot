# Documentation Lifecycle and Impact Gate

> Current acceptance rule: [STEP_ACCEPTANCE_POLICY.md](STEP_ACCEPTANCE_POLICY.md). Phase1+ steps within the approved plan close after verified checks/documentation without independent step acceptance if no questions/deviations remain. Independent phase review/acceptance stays mandatory. This supersedes conflicting blanket step-review wording; real decision and authorization gates remain.


> Effective maintainer amendment (2026-12-05): [advisory task dependencies](MAINTAINER_CONTINUATION_DECISION.md). Dependency lists recommend sequencing; open predecessor follow-ups do not automatically block technically independent work. Accepted tasks retain completion with visible follow-ups. Concrete technical obstacles, financial/access/consent invariants and truthful test evidence still apply. This amendment supersedes conflicting dependency dispatch rules below.


**Version:** 0.2 | **Scope:** All Financial Copilot tasks and phases | **Status:** Repository-wide execution policy, effective when adopted by the maintainer

## 1. Purpose

Documentation is a maintained project artifact, not a one-time planning exercise. Agents must proactively identify when a document is missing, obsolete, inconsistent, or needed to record a new decision. This policy supplements root `AGENTS.md`, the shared execution protocol, the phase specifications and task packs. Older phase documents need not be rewritten simply because this policy was introduced later.

Do not create empty documents merely to populate a directory tree. Do not document imagined implementations as facts. Use the actual repository, accepted decisions, relevant tests and the current task scope. The registry below is a trigger-based planning map, not a claim that the files exist or that all decisions are approved.

## 2. Mandatory workflow

The rolling-wave planning protocol (`PHASE_PLANNING_PROTOCOL.md`) adds mandatory readiness assessments, downstream impact review and future-phase proposals. Keep planning evidence in the task report and synchronize `ROADMAP.md` under the approved scope. A proposal for future work is not an instruction to implement it.

1. **Before implementation:** inspect the task specification, phase, accepted dependency reports, relevant ADRs and existing documentation. Identify which registry triggers apply, missing required documents, potentially stale statements and new documentation needs. Add a documentation impact assessment to the task report and include in-scope work in the task plan. A missing mandatory prerequisite blocks the affected work until resolved under the execution protocol.
2. **During implementation:** repeat the assessment whenever a relevant change or discovery occurs. Do not wait until the end of the phase to document a security boundary, financial invariant, API change or architecture conflict. Maintain factual documentation with the corresponding change set. Propose material changes before implementing the affected change; escalate immediate safety issues under `AGENTS.md`.
3. **Before requesting review:** compare the final diff, actual tests, migration and configuration changes against applicable documents. Check links, terminology, examples, commands, stated capabilities, and the documentation table in the report. Resolve required in-scope changes; retain proposals and explicitly record any permitted deferrals.
4. **At step completion or independent phase review:** verify documentation evidence against the actual revision under STEP_ACCEPTANCE_POLICY.md. Reject or block acceptance for missing/stale mandatory documentation or unapproved material decisions. Optional, properly recorded proposals need not block unrelated work. A deferral cannot waive a security, financial integrity or other non-waivable requirement.
5. **At phase closure and next-phase reconciliation:** review all outstanding documentation proposals and deferrals from reports, check the registry against actual code, and assign or resolve them. Reconcile accepted phase/task changes, ADRs, handoff documents and the next phase plan. Do not promote to the next phase without the existing approval gates.

## 3. Action and approval rules

| Action | Meaning | Agent behavior |
|---|---|---|
| `create` | Missing required or explicitly assigned document | Create it as part of the authorized task, using verified facts and clearly marked proposals. |
| `update` | Existing document affected by compatible implementation changes | Update within the same reviewable change set. |
| `propose` | New optional document, material revision, or work outside current scope | Recommend path, content outline, rationale, trigger, owner and timing. Draft only if authorized; never accept the proposal on behalf of the maintainer. |
| `defer` | Non-blocking item cannot be completed now | Record reason, impact, responsible task or maintainer, and a concrete revisit condition. Obtain review where required. |
| `no_change` | Applicable documents remain accurate | Record what was inspected and why no change is required. |

Routine documentation of implemented and authorized behavior does not require a new permission request. Product scope, financial semantics, access/consent, retention, security policy, legal or commercial claims, architecture, external services, licensing and deployment changes require the approvals already specified in `AGENTS.md`. A proposed ADR or document must not silently override an accepted decision. Update the affected documents together once a material change is approved. Preserve historical reports and superseded decisions.

## 4. Documentation trigger registry

Paths are relative to repository root. Reuse established equivalents when they exist; record the mapping rather than create duplicate documents. P0 task IDs refer to the existing implementation pack. Later tasks inherit these triggers. `Required` means mandated by an existing accepted requirement or by this lifecycle's evidence gate; `Propose` means raise the need when the trigger is reached and seek approval before creating a new out-of-scope deliverable.

| Document / path | First trigger / likely owner | Subsequent update triggers | Initial action |
|---|---|---|---|
| `README.md` | P0-01 repository setup | Startup commands, requirements, capabilities, setup, architecture navigation or environment changes | Required |
| `CONTRIBUTING.md` | P0-01 contribution workflow | Branching, review, tests, PR rules, ownership changes | Required |
| `SECURITY.md` | P0-01 security reporting route | Security contact, reporting, support policy or escalation change; verify with P0-11 | Required; do not invent a reporting contact |
| `AGENTS.md` | P0-01 preserve existing instructions | Accepted repository-wide process or policy change | Required maintenance; material revisions require review |
| `docs/decisions/ADR_TEMPLATE.md` | P0-01 architecture decision convention | Approved change to ADR format | Required |
| `docs/decisions/ADR-*.md` | Any material architecture decision; start with relevant Phase 0 ADRs | New architectural decision, replacement or changed constraints | Required decision record; review before accepting |
| `docs/product/PRODUCT_REQUIREMENTS.md` | Product scope, onboarding, workspace/user journeys or MVP decisions; propose during P0-01, revisit before P0-04/P0-06/P0-15 | New feature, persona, user flow, pricing scope or acceptance requirements | Propose; product decisions require maintainer approval |
| `docs/product/PROJECT_DECISIONS.md` | First unresolved or confirmed product-level decision; propose during P0-01 | Scope, commercial model, brand, supported users, legal or UX policy decisions | Propose; distinguish proposed, accepted and superseded |
| `docs/product/GLOSSARY.md` | Shared financial/domain vocabulary; propose during P0-06/P0-07 | New or changed domain term, ambiguous financial semantics, API vocabulary | Propose; required semantic decisions also belong in the appropriate accepted contract/ADR |
| `docs/design/DESIGN_SYSTEM.md` | First UI foundation/design decisions, before P0-04 implementation where possible | Visual tokens, components, navigation, accessibility, financial chart conventions, responsive behavior or interaction policy | Propose; do not silently choose a new product identity |
| `docs/management/RISK_REGISTER.md` | P0-11 risk register; capture earlier risks in task reports, propose common register path during P0-01 | New material technical, commercial, financial, privacy or regulatory risk; mitigation, ownership or status changes | Required risk register per P0-11; use existing equivalent if present |
| `docs/security/THREAT_MODEL.md` | P0-11 preliminary work, before relevant boundaries are implemented | New data flows, integrations, attack surfaces, trust boundaries or infrastructure | Required |
| `docs/security/DATA_CLASSIFICATION.md` | P0-11 preliminary data inventory | New data fields, new processing/storage destination, classification changes | Required |
| `docs/security/ACCESS_CONTROL.md` | P0-11 with P0-05/P0-06/P0-07 | Role, grant, identity, workspace, export, cache, job or query authorization changes | Required |
| `docs/security/DATA_RETENTION.md` | P0-11 data lifecycle design | New storage, backups, logs, derived records, deletion or retention changes | Required; unresolved periods remain proposals |
| `docs/security/CONSENT_MODEL.md` | P0-11 consent design | New data scope, processing purpose, grant/revocation workflow or provider integration | Required |
| `docs/security/INCIDENT_RESPONSE.md` | P0-11 incident planning | Detection, alerting, response ownership, containment, escalation or recovery changes | Required |
| `docs/security/COMPLIANCE_CHECKLIST.md` | P0-11 regulatory/contractual review planning | New jurisdiction, provider terms, data uses or production gate | Required; never claim certification or legal approval without evidence |
| `docs/providers/` research and integration notes | P0-09 feasibility; Phase 1 integrations | API version, pricing, capabilities, provider approval, schema, data rights or observed behavior changes | Required by relevant tasks; separate verified results from unknowns |
| `docs/architecture/` relevant architecture and contract docs | First shared domain/API/data or processing contract; P0-03/P0-07/P0-08/P0-12 and later phases | Changes in interface, data model, events, synchronization, financial algorithms, migration or rollback semantics | Required where mandated; otherwise propose a focused new document |
| `ROADMAP.md` | Initial development, each task readiness check, accepted progress milestones and phase closure | Changed readiness, scope, blockers, accepted decisions, evidence or open planning actions | Required assessment; update factual state when authorized, never invent approval |
| `docs/phases/PHASE_XX_*.md` | Next-phase readiness gap or N+2 missing/stale specification; architectural impact at any distance | Updated product requirements, contracts, risks or planning baseline | Propose creation or revision; draft only in authorized scope |
| `docs/implementation/PHASE_PLANNING_PROTOCOL.md` | Adopted planning procedure | Approved change to planning thresholds, readiness gates or orchestration | Required maintenance; policy changes require approval |
| `docs/phases/PHASE_XX_RECONCILIATION.md` and phase specification | Phase transition or material deviation from accepted phase baseline | Reconciliation, accepted scope or contract changes | Required under phase gate; material revisions require approval |
| `docs/implementation/phase-XX/` specs, README, manifest and reports | Task execution and preparation of a new phase pack | Dependencies, approved scope, test/acceptance evidence, status or handoff changes | Required per execution protocol; do not invent task acceptance |
| `docs/automation/AUTOMATION_ARCHITECTURE.md` | Approved automation beyond manual Stage A, or evidence that current workflow needs a coordinator | New automation stage, system boundaries or ownership | Propose only; do not implement an orchestrator without authorization |
| `docs/automation/ORCHESTRATOR_SPEC.md`, `AGENT_CONTRACT.md`, `TASK_STATE_MACHINE.md` | Approved scheduler, dispatch or run-state design | Interface, state transition, lock, retry, cost or execution policy changes | Propose before related implementation |
| `docs/automation/REVIEW_PROTOCOL.md`, `WORKTREE_STRATEGY.md`, `AUTOMATION_SECURITY.md` | Approved independent automated review, parallel work or automation permission expansion | Review authority, worktree isolation, CI, credentials or concurrency policy changes | Propose before related implementation; retain independent acceptance |

The registry is extensible. If a new capability is not covered, propose a suitable document when the need arises. Examples include calculation contracts, tax rule provenance, data quality methodology, operational runbooks, AI evaluation, accessibility reviews and release procedures. Do not create all of them in Phase 0 merely because they may become useful.

## 5. Evidence and handoff

Use the mandatory `Documentation impact assessment` section in `IMPLEMENTATION_REPORT_TEMPLATE.md`. Existing reports created from older templates must receive an equivalent section when revised; do not rewrite accepted historical evidence merely to retrofit formatting.

For every applicable trigger record:

- Trigger and evidence (task requirement, actual code/configuration change, test result, decision or observed risk).
- Document path, action and status (`done`, `proposed`, `deferred`, `blocked`, or `not_needed` as appropriate).
- What changed or should change, and whether maintainer approval is needed.
- Responsible task or owner, revisit condition and review/approval reference if applicable.

Use stable paths and link to evidence. Do not copy credentials, private data, raw bank payloads or sensitive incident details into documentation. If no trigger applies, explicitly state which relevant documents were inspected and why no change is needed.

A proposal must be visible in the final task summary as well as the report. It must not disappear into an agent's conversation history. The next relevant task must inspect unresolved proposals in dependency reports. Phase closure must consolidate open items in its handoff. If a proposal requires an extra implementation task, recommend the task and dependencies for review; do not insert it into the accepted task graph without authorization.

### Example

A change to P0-07 introduces a new allocation invariant. Update the authorized financial-domain contract and relevant tests, propose a glossary entry if the term is new, and record the invariant and approval reference in an ADR if the change is material. If the invariant conflicts with Phase 0, stop the affected work and propose a reconciliation; do not silently change the phase or proceed with incompatible code.

### Documentation acceptance gate

- [ ] Relevant documentation and registry triggers assessed before implementation.
- [ ] Required documents created or updated and consistent with the final implementation.
- [ ] New document proposals and material revisions surfaced to the maintainer.
- [ ] Approved decisions traceable to their source and revision.
- [ ] Outstanding items have owner, impact and revisit condition; any required approvals are recorded.
- [ ] No unsupported implementation, test, compliance or provider claims; no secrets or real financial data.
- [ ] Implementer confirms the documentation gate for an eligible ordinary Phase1+ step; independent reviewer confirms it for phase closure or requested review.

## 6. Future automation integration

Stage A uses manual assessment and review. When Stage B or later is explicitly authorized, the scheduler/validator should verify that the current report includes documentation impact evidence and that required paths exist, then route pending material proposals to the maintainer. The planning protocol additionally governs milestone checks and deduplicated future-phase proposals. Structural validation cannot prove semantic correctness. The reviewer must still assess actual content and evidence. A report with a blank section, missing mandatory document or unresolved blocking decision cannot be closed by the implementer. A conformant Phase1+ step may close after verified checks; independent phase review remains mandatory. Track proposals through reports and the phase handoff initially; a dedicated machine-readable documentation backlog or new manifest fields may be introduced only through an approved schema/process change. Preserve the existing manifest schema and acceptance authority.
