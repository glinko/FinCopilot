# Phase 2 roadmap publication · 2026-12-16

At 14:41 UTC the review metadata moved from d1e522dc to
eb45d5bceae508a729f99aef715db2341ce1b325 on codex/p2-25-plaid-integration.
The existing installed publisher verified ancestry and preserved both previous
files under the operation and sync locks. The running API validated the
candidate before publication and confirmed P2-44, 32 of 52 listed tasks
completed and stale=false afterwards. All six services were healthy. At
this point the application release marker still identified d1e522dc.
This receipt covers metadata only.

## Acceptance reconciliation

Phase 0 has 16 completed tasks and Phase 1 has 26. All 32 completed Phase 2
tasks have an acceptance record, report and revision reachable from the
published commit. No step is awaiting routine maintainer confirmation.
The [step policy](../../STEP_ACCEPTANCE_POLICY.md) continues to apply.
The previous published snapshot lacked P2-42 through P2-44 closures.
The independent main branch at 512df889 also lacks P2-40 and P2-41 closure.
No acceptance or phase denominator was changed.

| State | Tasks | Remaining scope |
| --- | --- | --- |
| In progress | P2-25 | Quiltt evidence recorded. Direct Plaid deferred. |
| In progress | P2-45, P2-47 | Owned end-to-end issuer, browser and persistence evidence |
| Pending | P2-23, P2-24 | Performance, regression and full demo integration. Load work deferred. |
| Pending | P2-28–30 | Quiltt MX and Finicity contracts, ingestion and hosted proof |
| Pending | P2-32–34 | Invitations, organization settings, history and admin dashboard |
| Pending | P2-35–37 | Operations permissions, incidents and console |
| Pending | P2-46 | Apple adapter compatibility unresolved |
| Pending | P2-48–50 | Tenant lifecycle, policy publication and widget presets |
| Pending | P2-51, P2-52 | Integration and independent phase review |

The Linux selection from the [P2-45 report](../../phase-02/reports/P2-45_REPORT.md)
plus tests/repository/test_roadmap_publisher.py and
tests/backend/unit/test_progress_snapshot.py passed 733 tests and 12 subtests
on the exact candidate. This includes POSIX cases unavailable on Windows.
It excludes the isolated social browser runs. API and web runtime images
were built and verified against the Linux source fingerprints.

## Backup prerequisite

The review guest now uses 192.168.88.56. The prior SFTP provisioning source
allowed only 192.168.88.57. The maintainer authorized replacing that single
address for fincopilot-backup. The template and effective-policy check use
the new address. This source change alone does not update Proxmox.
A repository read from the guest was refused and the latest scheduled
backup reported failure. Verify the existing pinned key and a fresh encrypted
restore before promotion. Keep issuer extensions and provider access disabled.

## Application promotion and recovery · 2026-12-16 16:54:59 UTC

This supersedes the access blocker above. On Proxmox, the operator verified
the managed entry and matched its public key to the review guest. Only the
source address for the existing restricted fincopilot-backup entry changed
from 192.168.88.57 to 192.168.88.56. No new key, account, port or permission.
The encrypted repository became readable. During maintenance the guarded
deployment captured a fresh snapshot at 16:51:01 UTC, restored it in isolation
and verified database fingerprints, owners, permissions, runtime authentication
and synthetic financial isolation. The recovery point was independently found
in the encrypted repository after promotion.

The portal now runs eb45d5bceae508a729f99aef715db2341ce1b325 in review/synthetic.
The follow-up 87048217 changes only operator provisioning and documentation.
No schema change from p225_0059. Protected checks confirmed existing data and
access rules survived. The private and public HTTPS browser runs passed,
including the 32-second polling check, tenant and observer views and Phase 2
roadmap at P2-44 with 32 completed of 52 listed. The temporary probe was
disabled. Human credentials were unchanged. The release, deployment and
roadmap source agree. Six services healthy. No new issuer extensions, external
provider processing or worker authority were activated.

The three timers were restored. The backup service points to the deployed
source and its timer was active with the next run scheduled for 2026-12-17
04:19 UTC. The earlier failed daily run remains historical evidence.
The successful recovery check used the review path. No second service outage
was initiated to force the daily retention job. Keep the guest address stable
and recheck the next daily receipt. No phase acceptance or main merge.

Protected evidence remains on the operator host under
review/eb45d5b-publication-final.private.json and review/recovery-approved.private.json.
