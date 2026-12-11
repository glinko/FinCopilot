# Roadmap and publication documentation audit — 2026-12-11

Scope: the existing daily documentation/roadmap control. No implementation task
dispatch, phase acceptance, new denominator, application deployment or infrastructure
change is authorized by this audit. Base `9d95ef9aca5febdb631c2efb63943b5f18ce7486`,
isolated branch `codex/roadmap-audit-20261211`. The original dirty project checkout
and active development worktrees remain untouched.

## Live source and actual publication

Read-only metadata observation:

- Snapshot source `679ec099721a07795ef7da4d86f5e7f5af5d55e1`, generated
  2026-12-10T20:44:54.563533Z, current Phase2/P2-16.
- Phase0 completed,16/16 listed; Phase1 completed,26/26 listed; Phase2 in_progress,
  17/52 listed closures. Phase1/2 mandatory denominators and percentages remain null.
- Current healthy release `review-demo-recovery-679ec09`, same exact source679ec09,
  actual publication2026-12-10T20:51:14.381574Z. Runtime and snapshot are distinct
  records even though their source revisions currently coincide.
- Existing sync state last_attempt_ok=true. The actual deployed API `read_snapshot`
  parses `/progress`, confirms the selected source/checkpoint/counts and reports
  stale=false. Normal-certificate HTTPS `/roadmap/` and `/observer` both return200.
  These are LAN/hairpin public-host checks, not fresh authenticated/off-LAN tests.

Publication facts are recorded by the [P2-10 receipt](../P2-10_PUBLICATION.md) and
[current recovery receipt](../DEMO_WORKSPACE_RECOVERY_PUBLICATION.md). The former
records Observer's actual private/public hosted checks and its first publication.
No new application or hosted-authentication test is claimed by reading those receipts.

## Reconciliation and corrections

Compare the live snapshot to its immutable source manifests, public acceptance
records and source-bound reports, and compare current main task states. Preserve
all94 visible task IDs, accepted closures and source ancestry. P2-31/P2-38/P2-41
remain partially in_progress; the17 closed steps do not close these whole tasks.
P2-52 remains the last listed closure task. Phase1's acceptance log remains
historical evidence and is not rewritten to imply a new review.

The accepted Observer handoff still said **not deployed**, despite the later P2-10
publication appended to its implementation report and actual healthy runtime.
Correct that factual summary, link existing receipts, and label the old release
checklist historical. README, ROADMAP and the Observer/automation runbooks now
separate current publication from older pending and separate-branch checkpoints.
Preserve all original test/acceptance evidence and historical counts.

The current projection already matches verified source evidence; no metadata
publication is needed. No financial/customer record, credential or provider data
was accessed. No change to snapshots, manifests, acceptance, percentages, API,
runtime, schema, workers, consent/access, infrastructure or automation schedule.
PLAN-P1-HISTORY-001/HIST-01–07 retain their proposed status and recorded limits.

## Validation

All final audit checks below exit0 using the existing Python virtual environment,
Git and noninteractive SSH; no new package, credential or service is installed.

| Check | Actual result |
|---|---|
| Read-only JSON/PyYAML comparison of live projection, `git show` source manifests/public acceptance and main manifests | All94 published task IDs/statuses match; all59 closed entries match accepted metadata and have source-bound reports |
| Git ancestry and historical approval comparison | All54 accepted Git revisions are ancestors of679ec09; the5 Phase0 CR remediation references are64-character sealed snapshot digests, matched to the explicit maintainer approval/closure records, not treated as Git commits |
| `git merge-base --is-ancestor 679ec099721a07795ef7da4d86f5e7f5af5d55e1 origin/main` | Exit0; current main only adds publication/runbook documentation after the selected source |
| Actual container `read_snapshot(Path('/progress'))` | Correct source/P2-16/17closures/52steps, mandatory/progress null, stale=false |
| Normal TLS HTTPS GET `/roadmap/` and `/observer` | Both200; no certificate bypass |
| Restricted `docker inspect` of API/web image identity and health | Both running/healthy; image IDs exactly match the recovery publication receipt |
| `python scripts/check_repository.py` | Exit0,1070text files, no hygiene/link/heuristic secret-pattern errors |
| `git diff --check` | Exit0 |

The snapshot digest references are the already accepted historical custody
records; no fresh rehash of the original external sealed archives is claimed.
No application regression, new hosted authentication, physical phone/off-LAN or
independent phase acceptance test is run by this documentation-only audit.
