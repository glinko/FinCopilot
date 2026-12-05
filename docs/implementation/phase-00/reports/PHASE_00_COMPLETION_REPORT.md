# Phase 0 completion assessment

Date: 2026-12-05. Review baseline: `1deb6ce`, main after consolidation of all
existing local/fetched branch histories. Status: evidence review; phase closure
decision pending maintainer review. P0-09/P0-14 are accepted with follow-ups under
[the current decision](../../MAINTAINER_CONTINUATION_DECISION.md). This assessment
does not reopen them, accept P0-15, authorize Phase 1 or deploy an application.

## Evidence ledger

Commands below are source-bound evidence, not claims of a fresh rerun unless
explicitly stated. Detailed logs/failed attempts remain in the linked task reports.
The Linux disposable harnesses use synthetic records and non-bypass runtime DB
roles; they do not reset or migrate the shared development/review database.

| ID | Command, source and environment | Actual result |
|---|---|---|
| E01 | [P0-01 report](P0-01_REPORT.md): `python3 -m unittest discover -s tests/repository -p 'test_*.py' -v`; Proxmox bootstrap unittest; disposable fresh clone `make verify` | Accepted historical foundation: 7 + 22 tests; fresh clone 29 checks passed |
| E02 | [P0-02 report](P0-02_REPORT.md): `make verify-infra`, owned synthetic stack | Accepted historical restart marker, OIDC PKCE, network/DB role checks passed |
| E03 | [P0-07 report](P0-07_CR-0001_REMEDIATION.md): `python3 scripts/verify-backend.py`; accepted sealed source in [CR closure](../CR-0001_CLOSURE.md) | 0; 57 current + 1 clean + 1 recovery, protected restore/upgrade, financial/RLS invariants |
| E04 | [P0-15 report](P0-15_REPORT.md): `python3 scripts/verify-backend.py --isolated-only`, isolated Linux at `5d21a45` | 0; 108 passed / 20 broker-only skips; separate clean/recovery 1 each; runtime roles, current dataset isolation and atomic workspace pair rollback |
| E05 | Same report: `python3 scripts/verify-workers.py` at `123b839` | 0; 128 PostgreSQL/broker/worker tests, no skips; cold broker health check separately passed |
| E06 | Same report: `python3 scripts/verify-tenant-identity.py` at `e0259fe` | 0; disposable actual Keycloak login/registration, two users/tenants, permission/admin/consent negatives, exact money/null balance, expiry/replay |
| E07 | Same report: `python3 scripts/verify-tenant-frontend.py` at `5d21a45` | 0; 9/9 Chromium cases, two themes, fourteen routes, responsive/keyboard, stale context and onboarding draft retention |
| E08 | Same report: `pnpm --filter @fincopilot/web test`, typecheck/lint/build; API client typecheck/OpenAPI drift checks | 0; 73 web tests, types/build/contracts passed; one existing ESLint warning |
| E09 | [P0-09 report](P0-09_REPORT.md) and [P0-14 report](P0-14_REPORT.md) | Provider research and residual vulnerabilities accepted by maintainer; unsuccessful refresh/scan cases remain unsuccessful |
| E10 | Branch `47556712493`, superseded main `47556884841` and current main `47557515071` GitHub Actions | Final main `fa6b8fc`: quality/integration passed, browser/security failed, aggregate failed; details in P0-16 report. Earlier main run `47556734156` failed formatting and was superseded by `1deb6ce` |
| E11 | Current Windows `ruff check apps/api/src tests/backend`; pytest API/progress selection; `scripts/check_repository.py` | 0; Ruff clean, 9 passed/1 POSIX case deselected, hygiene clean. POSIX tests are checked in native Linux/CI, not represented as Windows passes |

## Original 25 Definition of Done criteria

Numbering follows Phase 0 section 0.18 in its original order. Covered means
evidence exists at the stated source; it does not imply every row was rerun today.

| # | Criterion | Evidence / current assessment |
|---|---|---|
| 01 | Repository initialized/structured | E01; main publication confirmed |
| 02 | Vision and AGENTS present | Current files inspected; advisory dependency amendment recorded |
| 03 | Architecture documented | ADR inventory below; several decision statuses still Proposed |
| 04 | Docker Compose startup | E02/E04/E06 cover dependency/disposable startup; latest fresh README sequence remains follow-up F16-01 |
| 05 | Frontend/backend communication | E06 hosted real API; E08 generated client, local component integration |
| 06 | OIDC registration/authentication | E06; no bank/password collection |
| 07 | Personal/Business workspaces | E04 atomic Both success/failure; E06 hosted Owner operations |
| 08 | Household boundaries | Accepted P0-06/07 tests plus E04; collaboration remains unavailable |
| 09 | Workspace selector | E06/E07; latest populated demo journey remains F16-02 |
| 10 | Unauthorized finance blocked | E03/E04/E06 direct DB/HTTP negatives and no admin bypass |
| 11 | Clean PostgreSQL migrations | E04 clean creation/recovery, current head `p011_0011` |
| 12 | Financial domain | Accepted P0-07, canonical facts/version/allocation APIs; E03/E04 |
| 13 | Money/allocation correctness | E03/E04; integer/Decimal, per-currency grouping, atomic reconciliation |
| 14 | Provider abstraction | Accepted P0-08 report and provider unit/integration regressions |
| 15 | Normalized Mock Provider | Accepted P0-08/10; E04 synthetic activation reads |
| 16 | Six personas | Parametrized P0-10/15 generator/activation tests, authenticated catalog; full browser activation F16-02 |
| 17 | Demo without banking API | E04/E08; six-persona browser journey F16-02 remains unverified |
| 18 | Idempotent worker demo | E05 real broker/PG/worker, retries/duplicate delivery/revocation |
| 19 | Quiltt/Plaid/FinGoal feasibility | E09; research accepted with FOLLOWUP-P009-01 and unknown terms/capabilities explicit |
| 20 | Threat/privacy documentation | Accepted P0-11 report, security docs and risk register |
| 21 | Automated CI/CD checks | Workflow on main and branch; actual failures remain visible in E10 |
| 22 | No secrets/real finance | Synthetic-only design, E11 heuristic check; hosted security job is separate evidence, not a certification |
| 23 | Mandatory tests/deferred cases | E03–E11; known failed checks and missing new-demo E2E listed explicitly |
| 24 | Independent README startup | E01 historical clone; current full sequence not freshly reproduced, F16-01 |
| 25 | Phase 1 handoff | [PHASE_01_HANDOFF.md](PHASE_01_HANDOFF.md); planning approval still distinct |

## Original T-001–T-020 traceability

| Test | Requirement | Evidence / limit |
|---|---|---|
| T-001 | Personal creation | E04/E06, workspace Owner transaction |
| T-002 | Business creation | E04/E06, atomic pair success/rollback |
| T-003 | Multiple businesses | Accepted P0-06 hosted suite; E06 workspace instances |
| T-004 | Workspace switch | E06/E07 plus E08 stale-scope unit; populated demo E2E remains F16-02 |
| T-005 | Other user's workspace | E04/E06 HTTP/DB denial |
| T-006 | Personal source through business | E03/E04 scoped source-grant negatives |
| T-007 | Duplicate source import | E03/E04 canonical scoped identifier/idempotence tests |
| T-008 | Valid allocation | E03/E04 exact sum/currency and source immutability |
| T-009 | Inconsistent allocation | E03/E04 atomic rejection, prior valid set preserved |
| T-010 | Exact money | E03/E04/E06 large exact values, no float aggregation |
| T-011 | Mock lifecycle | Accepted P0-08/10 and E04 activation/reset |
| T-012 | Deterministic fixtures | P0-10 seeded/date/version tests, E04 regressions |
| T-013 | Consent revoke | E04/E06 plus P0-11; new populated demo browser F16-02 |
| T-014 | Restart persistence | E02 real stack marker and E04 recovery; new demo browser restart F16-02 |
| T-015 | Duplicate task | E05, atomic scoped side effects and no stale resurrection |
| T-016 | Sanitized processing error | E05 and accepted P0-13 telemetry tests; synthetic-only logs |
| T-017 | CI required checks/build | E10 actual run conclusions, not presumed green |
| T-018 | Unified totals | E04 unique accounts/ownership/currency/null/duplicates; new demo browser F16-02 |
| T-019 | Allocation preserves facts | E03/E04 revisions/immutability constraints |
| T-020 | Read after revocation | E04/E06 source-scoped masking, unrelated data isolation |

## CR-0001 WL-01–WL-28

| Tests | Evidence / assessment |
|---|---|
| WL-01, WL-02, WL-03, WL-04, WL-05 | E04/E06 missing/forged/stale tenant, membership, admin negatives |
| WL-06, WL-07, WL-08 | E04/E06 atomic Owner membership and scoped/Unified reads |
| WL-09, WL-10 | E03/E04 non-bypass runtime DB, missing context/pool lifecycle |
| WL-11, WL-12, WL-13, WL-14, WL-15, WL-16 | E03/E04 compound FKs, immutability, idempotence, allocation and null/money checks |
| WL-17, WL-18 | E03/E04 clean/legacy migration, ambiguity refusal and protected restore |
| WL-19, WL-20 | E06/E07 stale replies, two themes, malicious brand/feature denial |
| WL-21 | Accepted P0-08 namespace/registry/Mock contract tests |
| WL-22 | Accepted P0-09 feasibility ledger; unknown rights still unknown |
| WL-23 | Accepted P0-10 deterministic isolated fixtures, E04 |
| WL-24 | E05 tenant job/consent locks/retries and context cleanup |
| WL-25 | Accepted P0-13 and E05 no unauthorized logs/metrics |
| WL-26 | E04/E05 role assertions; hosted CI inclusion E10 with actual conclusions |
| WL-27 | E06 actual hosted identities plus E07 synthetic themes; combined populated six-persona E2E still F16-02 |
| WL-28 | This criterion matrix, CR closure and handoff; phase closure awaiting independent decision |

## ADR inventory

ADR-001 through ADR-012 exist and retain their recorded Proposed/implementation-record
status. They cover repository, backend, frontend, PostgreSQL, workspaces, providers,
finance, identity, privacy, environment, AI principles and worker. Task acceptance
is recorded separately; this review does not silently grant architecture acceptance.
ADR-013 is reserved for provider selection, not a missing implementation to invent.
ADR-014 tenant architecture and ADR-015 collaboration design are explicitly Accepted.
The original CR proposal remains historical input; authoritative closure is recorded
in CR-0001_CLOSURE.md. Recommended follow-up F16-03: maintainer ratifies or revises
remaining Proposed ADR statuses during Phase 1 reconciliation.

## Follow-ups and review recommendation

| Item | Owner / concrete next step | Effect |
|---|---|---|
| FOLLOWUP-P009-01 | Provider owner: resume sandbox refresh/webhook/lifecycle/FinGoal rights and terms research before affected connector use | P0-09 accepted; no task-order stop |
| FOLLOWUP-P014-01 | Maintainer/security: triage residual native CVEs, operator profile/platform and hosted browser compatibility; retain actual failed scans | P0-14 accepted; thresholds unchanged |
| F16-01 | Integration owner: disposable fresh clone using full README bootstrap/up/configure-oidc/migrate/demo path | Current end-to-end setup evidence missing |
| F16-02 | Integration owner: new demo six-persona/two-user/consent/restart/scoped-reset browser scenarios and screenshots | Existing component/API suites do not prove the full new browser journey |
| F16-05 | Browser/API owner: reproduce hosted `workspace tenant switch clears draft` TypeError at main `fa6b8fc`; distinguish harness failure from response/session regression, retain negative access assertions | Current hosted browser suite failed; no successful current tenant-switch result claimed |
| F16-03 | Maintainer: reconcile ADR-001–012 status against accepted implementation | Documentation attention, no automatic coding stop |
| F16-04 | Operator: revisit shared broker activation, backups/resource limits and branch protection before broader exposure | Existing RISK-13/platform limitations remain separate rollout work |

The integrated synthetic foundation is implemented with substantial source-bound
verification. Recommend reviewing this closure assessment and explicitly deciding
the remaining evidence follow-ups and P0-15 acceptance. Do not describe unexecuted
tests as passed or Phase 0 as independently closed. Continue technically independent
development under the advisory policy; Phase 1 execution still needs its own scope
authorization and reconciliation. No production-readiness or compliance claim.
