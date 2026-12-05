# P0-14 — CI/CD implementation report


## Current maintainer decision — 2026-12-05

P0-14 is accepted by the maintainer at checkpoint `8ada042`; current status is `completed` with further attention required under FOLLOWUP-P014-01. Historical failed scans and hosted checks below remain failures. See [effective decision](../../MAINTAINER_CONTINUATION_DECISION.md). Conflicting status/dispatch statements below are historical and superseded.


## Status and review

Status: **blocked — security change submitted for review; unchanged High gate and hosted preview gap remain**.
The maintainer conditionally accepted local snapshot882249e on2026-12-05,
retaining the current platform and disclosed security risk; DEC-P014-01 was
expressly declined. See the [source-bound decision and FOLLOWUP-P014-01](../P0-14_CONDITIONAL_ACCEPTANCE.md).
That decision does not turn failed scans green. The newly inspected older hosted
runs expose an identity startup failure, so current delivery evidence is reopened
and its correction passed local checks and hosted identity. The separately
authorized hosted run now exposes a preview image-inspection compatibility defect;
see the latest checkpoint below. The conditional baseline decision is preserved.

Current assignment (2026-12-05 follow-up): audit applicability of all17 remaining
High CVEs in the frozen Debian/C API image and stop for review. No VEX, ignore,
scanner relaxation, runtime/package change, hosted run, push or deployment.
The preceding assignment updated Debian security packages and used system
libraries for Psycopg, with local verification and unchanged scanner thresholds.
The known hosted preview compatibility blocker remains disclosed; no new hosted
run, push, merge or deployment is part of this assignment.
The requested Debian/C changes and local checks are now delivered below. Full
P0-14 is not completed: fresh API scan retains61 High, including two newly
catalogued transitive CVEs outside the old conditional acceptance.
Explicit assignment: continue P0-14 with subagents; prepare Phase1 documentation
separately and automate review-roadmap publication after recorded human acceptance.

Historical scope: the sections below through "Initial final verification checkpoint"
preserve the pre-remediation run65043aa→624d767, including its then-current blockers
and Docker IDs. Current remediation begins at "Authorized remediation run";
its fresh security result supersedes those old candidate findings without deleting
them. Those historical dispositions are superseded by the dated decision and current status above.

## Git and environment

Base: `65043aa87804d7a9e775bf255a5e557f29fd82f5`, branch `codex/p0-14-ci` in
the existing Windows checkout. Two unrelated imported archive files remain untracked
and excluded. No existing tracked user changes. CI/initial publisher source55f1e24;
separate Phase1 planning commite20ebb7; browser-consent fixturef4bc349;
isolated-hostname fix1b4d1ca; receipt rollback/test successor f44ab91; projection
size/dynamic-UI successor52e9a37, session proof751c59a, settled tab baselineab068c9,
accepted Privacy preview contract507034b. Later changes are source-bound test or
metadata hardening; application Python/React/migrations remain unchanged.

Linux operator Python3.12.3, uv0.13.12, Node24.22.3, pnpm10.34.9;
test/runtime image Python3.12.16. Windows checks use Python3.12.13. The hosted
workflow proposes Python3.12.16/ubuntu24.04 but was not executed.

## Pre-implementation audit

All twelve P0-14 hard dependencies have source-bound independent maintainer
acceptance. P0-11 handoff4ea4c48/sourcee22ea15 and worker validationad5ee42 are
preserved; their acceptance is recorded on main. CR-0001 foundational closure is
accepted; no tenant/source/consent requirements are reopened. Phase0 remains active,
12/16 accepted (75%); P0-09 feasibility is blocked and is not a P0-14 dependency.

No `.github` workflows existed. Existing Make/uv/pnpm commands, real isolated
PostgreSQL/worker harnesses, public snapshot generator and operator locks are reused.
Shared RabbitMQ still used root health CLI; the known startup cookie race was fixed
only in its disposable test overlay. Source fix will preserve the three shared
readiness probes and their bounds. Runtime worker enablement is separately gated.

Read-only GitHub API: private repository, default main, current operator has admin;
Actions enabled. Main branch-protection endpoint returned403: private repository
requires GitHub Pro or visibility change. Neither policy, plan nor visibility was
changed. Existing formatting debt must be recorded rather than rewriting immutable
applied migration history. Baseline checks and exact final results follow below.

## Implementation plan and ownership

- CI subagent owns workflows/check tooling/scanner configuration and CI guide.
- Test subagent owns strict pytest evidence validation and negative regression tests;
  independent review follows source sealing. Heavy VM checks run sequentially.
- Phase1 planning subagent owns only provisional reconciliation and draft pack; this
  separately authorized documentation run does not authorize Phase1 code.
- Root owns metadata publisher, shared healthcheck, roadmap/public projection,
  report/manifest and integration. No acceptance, app deployment, live provider
  processing, branch-protection replacement or persistent development orchestrator.

## Contracts, migrations and rollback

No schema or source-fact changes planned. Metadata publisher must read trusted main
as data using installed accepted code, preserve last valid snapshot on failure,
take operation→snapshot locks, and preserve runtime release/deployment markers.
Read-only repository credential stays on the VM; no provider/prod secrets in PR CI.
Installation/activation requires independent source review. Rollback disables only
the dedicated publisher and restores its saved public snapshot under the same locks.

## Implemented components and compatibility

Four secretless jobs plus fail-closed aggregate in `.github/workflows/ci.yml`;
immutable action refs, checksum-pinned scanner releases, bounded jobs, no path
filters/deploy credentials/artifact uploads/self-hosted PR runner. `ci-check.py`
supplies local parity. Test Docker image includes the strict JUnit evidence guard;
backend/worker harnesses check real collection, failures, critical case identities
and the exact20 broker-only backend omissions. Workers permit no skips.

Formatting adoption uses content hashes for134 existing debt files, with all11
accepted migration paths/hashes protected from modification or removal. New or
changed Python files must pass Ruff format. This is a proposed adoption exception
for maintainer review, not a claim that the entire legacy tree is formatted. The
Linux run checked17 files and preserved131 unchanged debt files after compatible
formatting of the three changed legacy scripts. Existing full lint/type/invariant
checks remain enabled; no migration was reformatted.

Publisher fetches fixed main with a dedicated read-only repository identity and
pinned SSH host key; uses only its installed reviewed code, never incoming scripts.
Bounded regular source files, exact Git/content match, valid independent acceptance
receipts and report paths, ancestor history, three locks and atomic rollback guard
the safe public projection. Receipt failure restores both snapshot pair and prior
receipt. Unapproved planning packs have no public numerical denominator; closure of
all approved packs cannot advance the displayed phase to an unimplemented phase8.
The candidate timer is5minutes plus up to30seconds jitter. No unit/key is installed
and no application rollout or automated acceptance is implemented.

## Test evidence

Linux sourcee20ebb7 unless stated; logs are protected operator evidence under
`/srv/fincopilot/deployment-records/`, not public payloads or uploaded artifacts.

| Test ID / scope | Exact command / log | Exit / actual result |
|---|---|---|
| P0-14-TEST-001 Python | `PATH=$HOME/.local/bin:$PATH .venv/bin/python scripts/ci-check.py python`; `p014-python.log` |0;79 repository tests,22 Proxmox,22 infrastructure,297 backend units; Ruff/types/frozen lock/hygiene/format pass |
| Platform-specific security | Windows `.venv/Scripts/python.exe -m unittest discover -s tests/repository -p test_quiltt_sandbox_probe.py -v` |0;5 pass including actual DPAPI preservation, the sole expected Windows-only omission in Linux repository suite |
| P0-14-TEST-001 web | `.venv/bin/python scripts/ci-check.py web` with pinned PATH; `p014-web.log` |0;70 tests/10 files, API/web types, OpenAPI/generated client, lint and production build17 pages; one existing unused-variable warning |
| P0-14-TEST-002 current PG | `.venv/bin/python scripts/ci-check.py integration`; `p014-integration.log` |108 pass/20 enumerated broker-only skips; strict JUnit128 cases accepted,184.37s |
| P0-14-TEST-002 migration/recovery | Same integration command/log | Fresh1 pass; recovery1 pass; protected0006 dump/restore→p011_0011, upgrade/idempotence, owner/ACL/RLS/history/nulls/exact currency totals and original-source preservation pass; DB-loss readiness503/liveness200 pass |
| Shared health regression | `scripts/verify-rabbitmq-health.py` via integration then `.venv/bin/python scripts/verify-rabbitmq-health.py`; `p014-health-final.log` | First fixture failed and cleaned; network-none hostname lookup independently returned2. Fix1b4d1ca passed absent-cookie refusal, actual cold startup, broker-owned cookie and all three exact shared diagnostics, no shared ports/volume |
| Real broker/worker invariants | `.venv/bin/python scripts/verify-workers.py`; `p014-workers.log`, source1b4d1ca |0;128 passed,378.66s, no skips; strict guard confirms all cases including the20 broker-only omissions above; exact nonce cleanup |
| P0-14-TEST-003 deliberate invariant failure | `.venv/bin/python /srv/fincopilot/deployment-records/p014-failure-proof.py`; `p014-failure-proof.log` | Harness0: temporary local Git branch asserted Money0.10USD==11 minor units; actual pytest returned1, CI wrapper propagated it, JUnit guard rejected it. Fixture branch removed; domain stayed correct at10 |
| Publisher failure/security cases | `.venv/bin/python -m unittest discover -s tests/repository -p test_roadmap_publisher.py -v`; `p014-publisher-final2.log`, source52e9a37 |0;17 Linux cases passed, including actual Git mirror/clone/fixed-main transport, missing receipt/dirty source/backward history/locks/path attacks/draft exclusion, both receipt write/chmod rollback failures and oversized projection refusal |
| CI guard/control negatives | `.venv/Scripts/python.exe -m unittest discover -s tests/repository -p test_ci_*.py -v` plus Linux repository suite |0;14 tests, real Ruff negative/deleted migration checks, malformed/partial/failed/xfail/unexpected-skip evidence and safe scanner failure output |
| Snapshot/runtime compatibility | `.venv/bin/python /srv/fincopilot/deployment-records/p014-publisher-proof.py`; `p014-publisher-proof.log` |0; candidate parsed by actual deployed API,12/16 accepted, Phase1 denominator unknown; rendered service/timer syntax passes systemd-analyze verify; no unit install/enable/start or live snapshot mutation |
| P0-14-TEST-004 scanner installation | `.venv/bin/python scripts/ci-tools.py`; `p014-scanner-install.log` |0; Linux Gitleaks8.30.1/Grype0.122.1 release checksums verified |
| Real hosted identity/financial/browser | `.venv/bin/python scripts/ci-check.py browser`; `p014-browser-final3.log`, sourceab068c9 | Actual isolated Keycloak/OIDC/PKCE, registration/principal/no automatic enrollment, A/B/CSRF/stale proof/access negatives, Owner/workspace/Unified UI, explicit consent/large exact financial values/nulls/classification, snapshot/note/tab state, role revocation, logout/replay/Redis expiry all passed; subsequent stale preview fixture made the combined command exit1 |
| Responsive synthetic preview | `.venv/bin/python scripts/verify-tenant-frontend.py`; `p014-preview-final.log`, source507034b |0;8 passed55.6s, fourteen routes, two themes/320–1440px, keyboard, malicious metadata/stale proof/session/tab/draft/scroll negatives; no unexpected API calls; exact cleanup |
| P0-14-TEST-005 runtime builds | `.venv/bin/python scripts/ci-check.py build`; `p014-build.log`, source507034b |0; API/web runtime images built under separate CI tags, no push/deploy; final IDs below |
| Secret/default-detector/history | `.venv/bin/python scripts/ci-check.py scans`; `p014-scans-final2.log`, source4e0adb4 | Secret gate passed: known public hash allowed, adjacent generated default-detector key+canary both rejected; fetched Git history passed with narrowly reviewed source-hash/prose exceptions |
| Dependency audit and coverage | Same scan command/log | pnpm all-group high/critical audit passed; Python Grype passed and same-invocation CycloneDX covers all65 installed name/version pairs; no global-interpreter fallback |
| API runtime security | Same scan command/log; private `api.json` / `api-inventory.json` | **FAIL**, Grype exit2;3 Critical/83 High, inventory3531 components plus runtime sentinels independently verified; remaining158 Medium/23 Low/91 Negligible/27 Unknown; actual scanner gate blocks acceptance |
| Web runtime security | Independent same-policy web Docker archive/Grype dual-output program; private `web.json` / `web-inventory.json` | **FAIL**, wrapper exit1;1 Critical/46 High, inventory452 components plus runtime sentinels verified; remaining26 Medium/1 Low/2 Unknown; archive removed |
| Final checker regressions | `.venv/bin/python -m unittest discover -s tests/repository -p 'test_*.py' -v` then `.venv/bin/python scripts/ci-check.py format`; `p014-repository-final.log`, source4e0adb4 |0;89 repository tests incl21 CI guard/control and17 publisher cases, one Windows DPAPI omission separately passed on Windows; format17 files/131 unchanged debt/11 immutable migrations passed |
| P0-14-TEST-006 remote policy | Read-only `gh api` repository, Actions permissions, main protection | Repository private/admin, Actions enabled; protection403 due plan limitation; no remote setting changed |

The first combined integration command returned1 because its newly added cold
fixture lacked hostname resolution in network-none, after all database checks had
passed. It did not proceed to worker checks. The exact broker image `getent hosts
rabbitmq` probe returned2; loopback-only extra_hosts fixes the disposable fixture,
not the shared network or broker configuration. No timeout/security assertion was
weakened. The successful targeted cold check and subsequent full worker run are
separate receipts; the failed combined invocation is preserved.

Browser attempts are preserved as well. `p014-browser.log` failed on inherited
hardcoded43.75% against the actual accepted75%. `p014-browser-final.log` exposed
the implementing agent's new raw progress GET missing the already required
X-Session-Generation header (409);751c59a supplied the real current proof without
weakening the server. `p014-browser-final2.log` reached the generic tab-return
assertion;ab068c9 waits for the filtered saved note before capturing scroll and
adds closed diagnostic stages, retaining DOM/draft/filter/expanded and2px scroll
assertions. Its complete real hosted scenario passed. The same combined command
then ran the older preview:6/8 passed, two failed because GET/consents was absent
and Optional data sharing was an obsolete pre-P0-11 placeholder.507034b adds only
active-tenant/session-scoped empty GET consent data; writes remain forbidden. Tests
assert current empty scoped permissions/no revoke and retain disabled financial
AI plus unexpected-request enforcement. Targeted8/8 passed; no application defect
was hidden by removing an assertion or changing an authorization boundary.

## Initial acceptance checkpoint — pre-remediation source4e0adb4

| Criterion | Actual result |
|---|---|
| Workflow coverage of implemented components | Candidate jobs/local parity implemented and exercised; hosted scheduler/setup not verified because execution was expressly declined |
| Financial/security tests without silent skips | Pass: real PG current/fresh/recovery/restore and worker128; exact20 broker-only backend omissions covered by the zero-skip worker run; strict evidence guard enforced |
| Builds/scans and no unresolved critical matches | Builds pass; **not met**: both runtime images have unresolved Critical/High matches; task stays blocked |
| Remote protection evidence | Main metadata `protected=false`, source65043aa; protection endpoint403 due private plan; gap documented, no plan/policy/visibility setting changed |
| No provider/production CI credentials | Pass; generated synthetic fixtures only; publisher's proposed repository-only read key is a separate activation step |
| Documentation/report/hand-off | Updated with actual successes/failures, public-safe blocked projection and concrete triage proposal |
| Independent maintainer acceptance | Pending; blocked is not review/completed, no approval is manufactured |

Pre-remediation API runtime Docker ID:
`sha256:3c8f2e8b76287f38370bc665c5505b92b0909106f22342183d4dc6a9a51757d4`.
Pre-remediation web runtime Docker ID:
`sha256:3e537bb2c4af15b017de7164ea0eb10eba898d8249f4efe15145d58b50f92788`.
Grype DB schema v6.1.10, built2026-12-04T06:21:49Z, public archive checksum
`6e4e69bb66b7b2d14337629042272975189baeb9d1d4dec5668df1a77e57bbb7`.

At that initial checkpoint API Critical matches were two package matches for CVE-2026-5450 in libc-bin/
libc6 `2.36-9+deb12u14`, plus CVE-2025-7458 in libsqlite3-0
`3.40.1-2+deb12u2`. Web has CVE-2026-4738 in zlib `1.3.2-r1`.
These are package/advisory matches; application exploit reachability is not
established. [Primary-source triage and bounded remediation proposal](../../../security/P0-14_CONTAINER_TRIAGE.md)
preserve vendor context and the exact proposed Python candidate; no CVE exception,
severity override, unfixed filter or unreviewed base-image update was applied.

Read-only `docker exec fincopilot-review-api-1 dpkg-query -W libc-bin libc6
libsqlite3-0` verified the same three selected versions in the deployed review
API. This is package presence, not a live exploitation/complete live-image audit.
All six existing review containers remain healthy. The release/DB/services were
not replaced; RabbitMQ/worker remain disabled in this live review topology.

## Resource and scanner failure history

The first actual Linux history scan detected six additional generic-key matches
in public formatter hashes, resource prose and their documentation. Root independently
rehashed all145 stored values (134 debt +11 migrations) against base65043aa. Policy
now extends the unchanged default detector with exact path+complete verified hash
lines or exact resource-budget value; two historical fingerprints remain. The
permanent self-test proves two adjacent invented markers still detected in the
same allowlisted file. No whole file, rule or commit exemption was introduced.

The public advisory DB download used approximately3.7GB. At623MiB free, the image
archive guard correctly refused before writing (`p014-scans-final.log`), while
dependency/secret stages had passed. Only ignored generated Next/mypy/pytest/Ruff
and venv bytecode caches in the resolved isolated verification checkout were
removed; source and installed metadata were preserved and Git stayed clean.
Protected `p014-cache-reclaim.json` records201 directories and622→845MiB free.
The next run completed API scanning, then correctly failed the vulnerability gate.
The web image was scanned independently with the same version/DB/threshold,
dual JSON/inventory outputs and512MiB reserve. Both archives were removed even on
failure. The scanner's own `grype db delete` subsequently removed only the newly
downloaded public advisory cache; raw findings/inventories remain protected, and
guest free space returned to4.3GiB. No image/volume prune or customer-data cleanup.

## Architecture, privacy and financial review

No accepted ADR, API/domain contract, schema, migration, financial calculation or
provider capability changed. Existing harnesses are reused; tests adapt to accepted
consent/privacy behavior and source-derived progress. New CI/publisher controls
are separate from the product runtime and future development orchestration.
RISK-13's isolated prevention proof does not repair/reset an existing shared broker
cookie or enable a worker. RISK-14 records the newly discovered base-package gate.
Source acceptance, metadata publication, shared deployment and Phase1 approval
remain distinct. No provider/bank/production credential or customer record was used.

## Documentation impact assessment

Policy: `docs/implementation/DOCUMENTATION_LIFECYCLE.md`.

| Trigger | Document | Action / owner |
|---|---|---|
| CI checks/scanners | CI guide, README, CONTRIBUTING | create/update with actual commands and triage |
| Automated public metadata | publisher runbook, review runbook | source/credential/lock/rollback boundaries |
| Shared startup race | WORKERS guide, risk register | source fix evidence; retain rollout gate |
| Coordination/evidence | this report, manifest, Phase0 README/ROADMAP | actual state only |
| 75% planning milestone | Phase1 reconciliation/pack/planning report | separate documentation review; no phase approval |

CI guide, contribution/setup commands, publisher/review/worker runbooks, risk
register, current roadmap/public projection and separate Phase1 planning assets
are supplied. New mandatory security triage record was created when actual
container matches appeared. Final hygiene/link/syntax and independent metadata
review are recorded in the hand-off; no required document is deferred as a pass.

## Rolling-wave planning assessment

Baseline65043aa; actual12/16=75%, projected13/16=81.25% if P0-14 accepted.
PLAN-01-001 is now authorized as a bounded Phase1 documentation run; reconciliation
is provisional until accepted Phase0 closure. PLAN-02-001 receives an N+2 contract
assessment. Phase0 closure, approved reconciled Phase1 pack and explicit execution
authorization remain mandatory. No next implementation task is dispatched.

## Initial handoff / unresolved work

Read-only reviewers checked successive sealed CI/publisher/fixture changes and
the final scanner/default-detector/inventory/resource controls. Earlier review
missed the new raw GET session-header requirement; actual browser execution found
it and751c59a corrected it. Static review was never substituted for runtime proof.
The coordinating agent independently reviewed the test agent's negative fixtures
and Phase1 documents; Linux89 repository tests and actual scan receipts back the
mechanical controls. No remaining implementation P1/P2 was reported; the unresolved
runtime package matches remain a real security/acceptance blocker, not a clean bill.

Next safe action: maintainer reviews [bounded local API/web base remediation](../../../security/P0-14_CONTAINER_TRIAGE.md)
before changing runtime baselines, then repeat every blocking scan and affected
real regression; stop for acceptance at the actual revision. This approval is
required by AGENTS section12 for material runtime/security changes. Until then
P0-14 stays blocked, and P0-15/16 cannot use it as an accepted prerequisite.

Hosted Actions remains expressly deferred; no push/PR/merge was performed that
could trigger it. Main protection requires an eligible private plan or reviewed
alternative. The metadata publisher is implemented/tested but not installed or
enabled; its repository-only key is not registered. Existing computer SSH/GitHub
access is enough for a future scoped installation, so no new healthcheck credential
is required from the maintainer. No completed status, app deployment, automatic
acceptance or next-phase execution is claimed.

## Initial final verification checkpoint — 2026-12-04

Sealed implementation source:4e0adb4954d4053d1e124c8493c3bcbf578a005f.
Metadata handoffd8f088afcf03e94008b7e8c04ad302463ab7723c changes only reports,
roadmap/public projection and runbooks; its successor adds this verification note.
On that clean Linux checkout `scripts/check_repository.py --syntax` passed
(470 tracked text files), `pytest -q tests/backend/unit/test_progress_snapshot.py`
passed5 cases, and pinned Gitleaks full-history final scan exited0. The Windows
hygiene inventory additionally includes the two preserved unrelated archive files
(472 text files). No implementation code, lockfile, migration or runtime changed afterwards.

Independent reviewer `/root/p014_tests` checked final report/manifest/projection,
triage/risk/runbooks/planning evidence and actual generator output: P0-14 blocked,
no acceptance receipt,12/16=75%, current phase0, Phase1 denominator undefined.
No actionable metadata P1/P2 remained; actual container Critical/High matches
still block acceptance. Final authorization belongs to the maintainer.

## Authorized remediation run — 2026-12-04

Maintainer instruction: approve the proposed API/web base-image remediation,
continue P0-14 with subagents, verify locally and stop at review. GitHub Actions
and deployment are explicitly prohibited for this run. Base revision624d7677e8648e660b9a6e5fc94d20112f99f3e0; reuse codex/p0-14-ci, clean tracked
checkout, two unrelated archive files preserved. The preceding blocked evidence
is historical and is not rewritten as successful. All hard prerequisite acceptance
remains unchanged; Phase0 accepted progress12/16, Phase1 draft only.

Root owns API Dockerfile/report/manifest; image-contract agent owns web Dockerfile
and its focused evidence; test agent inspects validation contracts; an independent
reviewer reads final changes. No simultaneous migration/lockfile/API changes.

Plan: retain Python3.12.16 and Node24.22.3/pnpm10.34.9/Next/application locks.
API builder/runtime use the exact reviewed official slim-trixie index digest;
web refresh must prove a same-toolchain candidate before pinning and remove only
verified unused runtime npm/npx. Reuse real DB/worker/browser harnesses, strict
JUnit and unchanged high/critical+inventory scanner gates. No CVE/VEX exclusion.

Environment rechecked: existing synthetic review six services healthy; isolated
verification source d8f088a;4.3GiB disk/1.5GiB available RAM, no swap. Serialize
all heavy operations. New advisory DB is about3.7GB: stage builds/tests before
download and assess task-owned caches/archive headroom; do not resize/provision
or prune shared images/volumes. No provider/customer data access is needed.

Documentation impact: update this report, image triage and CI/image guidance, risk
register and coordination/public projection only on actual new results. Phase1
reconciliation remains provisional; base OS compatibility delta belongs in its
closure recheck. No new task or phase implementation is dispatched.

### Remediation checkpoint: API and web package contract

API source1c5fade uses Python3.12.16 slim-trixie index
`sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`
for builder/runtime; application locks, runtime UID/GID10001 and entrypoint remain.
`docker build -f apps/api/Dockerfile --target runtime -t
fincopilot-p014-api-candidate:local .` exited0 in the isolated verification checkout.
Candidate image ID `sha256:e4ff0de0789293fb1086f6c49cb573ed6287a0e577c67ed46f7ffcab94498dce`;
build log `/srv/fincopilot/deployment-records/p014-remediation-api-build.log`.

A network-disabled/read-only/cap-drop/no-new-privileges runtime probe exited0:
UID/GID10001, Python3.12.16, OpenSSL3.5.9, SQLite3.46.1, psycopg binary libpq180006,
cryptography OpenSSL4.1.1, Pillow JPEG/zlib available; `ldd` on Python, SSL, SQLite
and ctypes extensions had no missing library. Receipt
`/srv/fincopilot/deployment-records/p014-remediation-api-native.log`.
These compatibility checks do not establish a clean vulnerability scan.

`PATH=$HOME/.local/bin:$PATH .venv/bin/python scripts/ci-check.py python`
exited0:297 backend units; Ruff/types/frozen lock/hygiene/format controls passed.
`scripts/verify-backend.py --isolated-only` exited0:108 passed/20 explicitly
permitted broker-only skips in181.49s, clean1/recovery1; protected0006 restore
and upgrade/runtime RLS/history/exact totals passed. Actual database loss returned
bounded readiness503 and liveness200. Separate real-broker verification is still
required; these skips are not broker evidence. Logs use the same protected
deployment-records directory, `p014-remediation-python.log` and
`p014-remediation-backend.log`. Live services were not replaced or restarted.

At the same API source, `.venv/bin/python scripts/verify-workers.py` exited0:
128 passed in378.43s, strict workers evidence guard zero skips. This covers the
20 explicitly omitted broker-only cases in the database-only profile. Then
`.venv/bin/python scripts/verify-rabbitmq-health.py` exited0: absent-cookie refusal,
actual cold startup, broker-owned cookie and all three shared diagnostics passed
on disposable resources. Logs `p014-remediation-workers.log` and
`p014-remediation-rabbit-health.log`; exact nonce cleanup completed.

The [web investigation](../../../security/P0-14_WEB_BASE_REMEDIATION.md) verified
that exact Node24.22.3 official Alpine variants still contain affected OS packages.
The coordinator explicitly presented a minimal alternative in commentary and
classified exact signed Alpine3.24 security-package replacements on the existing
Node digest as compatible with the maintainer's approved base OS remediation.
This is an implementation scope interpretation, not new maintainer acceptance.
Preserve all three original architectures, Node/pnpm/Next and application locks;
no floating upgrade or signature bypass. Runtime-only unused npm/npx removal is
also within the approved plan. Actual builds, signatures, inventories and unchanged
high/critical scans decide the result; additional findings are not waived.

### Remediation checkpoint: sealed web and builds

Sourcead6de6a72e6b5db29e6626ffb6d83e077e04ad42 includes the complete web recipe:
six exact Alpine3.24 packages, eighteen artifact hashes across the original three
architectures; runtime-only global npm/npx removal. Independent source reviewer
`/root/p014_remediation_review` reported no actionable P1/P2 in the bounded recipe.
Other architectures have artifact/metadata evidence only, not successful builds.

`scripts/ci-check.py build` exited0 at this source; API final CI image
`sha256:efb030235545c2383373d35de9bf3ce75a3505b0edcda26e15d1301d461e6e73`
(313443809 bytes), web
`sha256:16a86ddd1da7878521aba4680410397b2750af7631934cbc71ef623a6988a440`
(325866325 bytes). Log `p014-remediation-build.log`. All six actual amd64 APK hashes
matched; normal trusted-key installation succeeded atomically, upgrading only the
six selected packages. No signature bypass or additional repository fetch was used.
Docker inspection confirmed the final API CI image has exactly the same rootfs
layer list as the native-probed API candidate above; their OCI IDs differ.
Actual final API dpkg versions: libc-bin/libc6 `2.41-12+deb13u5`, SQLite
`3.46.1-7+deb13u2`, libssl3t64 `3.5.9-1~deb13u1`; receipt
`p014-remediation-api-packages.log`. Package versions alone are not scan evidence.

`scripts/ci-check.py web` exited0:70 tests/10 files, lint (one existing unused-variable
warning), API/web types, OpenAPI/export/generated-client parity and17-page build
passed. Log `p014-remediation-web.log`. The host build changed only generated
`apps/web/next-env.d.ts`; its checkout content was restored before the clean-source
browser run. No source application file was changed to make tests pass.

`python3 /srv/fincopilot/deployment-records/p014-web-runtime-probe.py` exited0,
against the final CI web image with network disabled, read-only filesystem,
cap-drop/no-new-privileges and192MiB limit: UID/GID1000, Node24.22.3, all six exact
OS package versions, standalone server present, npm/npx directory/symlinks absent,
`ldd` no missing libraries and crypto/zlib/TLS module probes passed. Probe source
SHA256 `c159a6461c7745df8aa7d94aafe749efc91524ea81ea4ef6c5dccab9d8f09e61`;
receipt `p014-remediation-web-native.log`. Actual hosted-identity browser checks
are still required; these probes do not substitute for them or the image scan.

Pinned Gitleaks full-history scan atad6de6a exited0, zero findings; restricted
receipts `p014-remediation-secrets-first.{json,log}`. No new allowlist was needed.
Old API/web/Python scanner JSON and inventories were copied with preserved modes
into `/srv/fincopilot/deployment-records/p014-pre-remediation-scans-ad6de6a/`
before new scan output paths can be replaced.

Rolling-wave/doc impact rechecked:12/16 mandatory tasks independently accepted
(75%); if P0-14 is later accepted the projection is13/16 (81.25%), not current
progress. Existing PLAN-01-001 draft pack/reconciliation remains in planning review,
and PLAN-02-001 retains the documented analytics boundary decisions. No Phase1
execution is approved. At closure recheck the new API libc/OpenSSL/SQLite and web
signed-APK base contracts alongside frozen application locks; the actual DB,
worker, exact-money/authorization and browser regressions above are compatibility
evidence, not approval to waive remaining provider/security/phase gates.

`scripts/ci-check.py browser` exited0 atad6de6a. Actual disposable Keycloak/OIDC/PKCE,
registration/principal/no auto-enrollment, A/B/CSRF/stale-scope and revocation,
Owner/workspace/Unified, explicit consent/exact huge money/null balances/user
classification, roadmap/note/tab/role change, logout/replay and real Redis TTL
all passed. Responsive preview then passed8/8 in56.7s, including two full polling
rounds, retained drafts/scroll, themes/keyboard and expired-session negatives.
Log `p014-remediation-browser.log`; exact nonce cleanup completed. The web review
image fingerprint matched the new production inputs. Its separate synthetic API
fixture still uses the old Node base; it is not the web runtime artifact or a
claim that every third-party infrastructure/test image was remediated.

Resource checkpoint before scans: the first exact-ID cache cleanup exited0 but
freed0B; private old parent records retained unused child references. No broad
prune was attempted. The test agent verified BuildKit's reference-chain behavior
and exact old P0-14 web descendants. A guarded leaf-first cleanup of only four
private/reclaimable/regular records (known IDs/times/descriptions, anchored ID
filters, no image/volume/service removal) exited0 and raised free space from
4290109440 to4985729024 bytes. Receipts `p014-remediation-cache-cleanup.log` and
`p014-remediation-cache-leaf.log`; successful helper
`p014-cache-cleanup-leaf.py` SHA256
`fb4878a664eff9a7fd33566a9a725974190fd71aa1f4f634158f4793050787c1`.

After every build/browser completed, a separate guarded cleanup verified resolved
checkout containment, no symlink root, Git ignored status and zero tracked files
for only generated `.next`, `.mypy_cache`, `.pytest_cache` and `.ruff_cache`.
It exited0 and left5172105216 bytes free; `p014-remediation-host-cache.log`.
Installed `.venv`/node_modules, source, old private scan evidence, live images,
volumes and services were preserved. Only then was the fresh advisory DB download
started; actual scanner/archive reserve checks remain mandatory.

### Fresh security result and final blocker — 2026-12-04

Fresh `grype db update` exited0; `grype db status -o json` reported valid schema
v6.1.10, built2026-12-04T06:21:49Z, archive SHA256
`6e4e69bb66b7b2d14337629042272975189baeb9d1d4dec5668df1a77e57bbb7`.
This is the same advisory snapshot as the historical run, now freshly downloaded
and validated; `p014-remediation-db-update.log` / `p014-remediation-db-status.json`.
No stale/unavailable DB was accepted as a pass.

At metadata/source revisiond535d34eb8579eed1a8b2ee85ef4bdd060b62754
(production Docker/application inputs identical toad6de6a), pinned-PATH
`.venv/bin/python scripts/ci-check.py scans` **exited1**. Gitleaks's allowed-public-
hash/adjacent-default-key/canary proof and full Git history passed, pnpm audit
passed, frozen Python scan passed and covered all65 installed name/version pairs.
API Grype returned2 and the command correctly stopped before web; log
`p014-remediation-scans.log`. The old web JSON was never cited as a fresh result.

The independent equivalent web invocation was then run via
`.venv/bin/python /srv/fincopilot/deployment-records/p014-web-scan.py`:
same saved CI runtime tag,512MiB+actual-image-size preflight, pinned Grype,
`--fail-on high`, simultaneous vulnerability JSON/CycloneDX outputs, same inventory
guard and finally archive cleanup. It **exited0**, Grype0; log
`p014-remediation-web-scan.log`. No severities, unfixed matches or package paths
were filtered. Final raw reports remain restricted local operator evidence.

| Actual scan | Critical | High | Medium | Low | Negligible | Unknown | Inventory / result |
|---|---:|---:|---:|---:|---:|---:|---|
| API runtime |0|82|85|14|55|4|2939 components; six runtime sentinels pass; gate fails |
| Web runtime |0|0|3|0|0|0|164 components; Next/React/ReactDOM sentinels pass; gate passes |
| Frozen Python environment |0|0|0|0|0|0|234 CDX components; all65 installed pairs covered; passes |

API's82 package/advisory matches represent24 unique CVEs, all Debian OS artifacts;
Grype labels each fix state `wont-fix` with no versions. This is **not** an approved
exception or proof that no vendor fix exists. Original glibc CVE-2026-5450 and
SQLite CVE-2025-7458 are absent. Remaining primary-source reconciliation and the
smallest next proposal are in [the triage](../../../security/P0-14_CONTAINER_TRIAGE.md).
The current API image is not security-cleared merely because all Critical matches
were removed. Web's three Medium findings remain recorded; no zero-vulnerability
or every-platform claim is made.

Root and independent test/review agents separately validated the new JSON/CDX.
`p014-remediation-scan-receipts.log` records report/inventory SHA256 and exact image
binding. Docker OCI IDs remain efb030…(API) /16a86d…(web), as listed above. The
archive/Syft representations are distinct: API imageID
`sha256:bf24792b24b9af3138ef8cb7d06a5dd73fcb7212c0779b8b85c3255d0db4c5bc`,
manifest `sha256:852f2793df4f9966606a9e7536209577f27aa0df29458cf8f03a86d023158f9e`;
web imageID
`sha256:feb091f46325e742a40ccaa38f02e15bf989d4781798670df02894bbfedc35eb`,
manifest `sha256:f96954751d35461913f5e951ba646d98db411e430e005b7c15f855155d1c9cdb`.
For each actual saved scan, every rootfs layer digest equals the current Docker
tag's layer list in order (API7, web9), supporting artifact identity without
conflating Docker OCI-index and archive configuration identities.

API report SHA256 `9d51dfc28f7c011fbfe44d44bea1ae4a6b3dba542feed48dd65e9278765f8f9d`,
API CDX `5ff533d4d19a7fb7b9cf9a751d84a40f856094cf45691f0e23e2ac43bd9b4314`;
web report `e3ecb34a00e308502b0e450a1d585ce4617de3c148e19d71f035d5ad11170705`,
web CDX `0c4e3a6b448096fd9861298c880d2d026b492523a94ca71e315deff5b87b1261`.

Disposition: authorized base remediation/local regressions are reviewable, but
the **task remains blocked**, not task-review/completed, because the mandatory
unchanged security gate fails. No new base-family switch, unreviewed Debian
testing/sid packages, CVE/VEX exception or financial dependency upgrade is applied.
Next owner: maintainer/security reviews the concrete follow-up triage before
further material remediation; repeat affected checks and the unchanged gate at
its actual revision. P0-15/16 cannot consume an accepted P0-14 prerequisite.
GitHub Actions, push/PR/merge, publisher activation, shared broker enablement and
application deployment were not performed. The live review release and its
previously observed old packages remain unchanged.

### Independent review and final handoff

Independent agent `/root/p014_remediation_review` reviewed sealed revision
61e9b5ce408e5cae7fdddec1d512a422ef51dafe and actual restricted receipts. No
actionable P1/P2 remains in this bounded change; the required API security gate
is still a real blocker. Its P2 documentation finding (old results presented as
current) was fixed by explicit historical scope/headings/old-image labels.
Reviewer verified immutable production inputs afterad6de6a, frozen locks and
migrations/financial code, signature/pin/runtime boundaries, actual regressions,
fresh JSON/CDX/rootfs equality and evidence permissions. This technical review
does not manufacture independent maintainer task acceptance.

Final source61e9b5c checks, all exit0:

- `scripts/check_repository.py --syntax`: Linux471 tracked text files; Windows473
  includes the two deliberately preserved unrelated archive files.
- `python -m unittest discover -s tests/repository -p "test_*.py"`:89 tests,
  one expected Windows-DPAPI-only skip on Linux. Windows Python3.12.13 separately
  ran `test_quiltt_sandbox_probe.py`:5 passed, including actual synthetic DPAPI
  roundtrip/no-overwrite; no real provider credential/network used.
- `python -m pytest -q tests/backend/unit/test_progress_snapshot.py`:5 passed.
- `uv run --frozen --no-sync python scripts/review-sync.py --output
  /srv/fincopilot/deployment-records/p014-remediation-projection-61e9b5c`: private
  candidate generated/validated, explicitly checked12/16=75%, P0-14 blocked with
  no acceptance, current phase0 and unknown Phase1 mandatory denominator. No live
  snapshot or publisher unit was installed/updated.
- Pinned Gitleaks full fetched history:0 findings; no new exclusions.

Receipts `p014-remediation-final-{hygiene,repository,progress,projection,secrets}.log`
and restricted secrets JSON remain in deployment-records. Fresh scan JSON/CDX was
also preserved in `p014-remediation-scans-d535d34/` (directory0700, six files0600),
separate from historical copies. Both temporary Docker archives are absent.
After review, `grype db delete` exited0, removing only the public advisory cache;
`p014-remediation-db-cleanup.log`. Free disk returned to5176066048 bytes. All six
original review services were independently observed running/healthy afterward;
no live release/schema/realm/users/volumes were changed. Verification Git remained
clean. This handoff adds documentation only; final commit identity is reported
externally, without a self-referential report hash. Stop on the documented blocker
with partial improvements available for maintainer review; no next task dispatched.

## Remaining API remediation run — 2026-12-04

Maintainer explicitly accepted P0-09's existing Sandbox result with a research
follow-up, then requested removal of P0-14 blockers. Scoped P0-09 acceptance is
recorded separately in224e45137aaf1138689f1fadf522847acffba6a4; Phase0 now13/16
(81.25%), P0-15 remains blocked until P0-14 acceptance. This run reuses the existing
checkout on `codex/p0-14-security`, base224e451, with only two unrelated archive
files untracked/preserved. The other provider-comparison worktree is untouched.
All P0-14 hard dependencies remain independently accepted; CR closure unchanged.

Scope/plan: preserve Python3.12.16, immutable trixie base, uv/application/JS locks,
UID/GID10001, command and Python native capabilities. Add one common API baseline
stage that installs only exact official stable-security OpenSSL3.5.10-1~deb13u1
replacements (libssl3t64, openssl, openssl-provider-legacy) for both builder/runtime,
using normal signed APT Release/Packages/artifact authentication; no floating whole-
OS upgrade. Reconcile all24 remaining CVEs against current primary sources and
actual runtime contents. No removal of Essential packages/Python libraries, erased
package metadata, new distro family, scanner suppression/VEX or severity change.

Root owns Dockerfile/metadata/report; image agent owns only the new API CVE
reconciliation document, test agent assesses native/runtime/check resources,
independent reviewer checks source and final receipts. Current baseline still
82 High/24 CVEs; signed stable indexes provide the9 OpenSSL fixes, whereas the15
other CVEs currently lack fixed trixie packages. That observation is not a waiver.

Validation: actual build/package/native probe (separate Python/cryptography/libpq
OpenSSL copies), synthetic TLS success and rejection, Python checks, current/clean/
recovery/restore/DB-loss, real worker128/no omissions and hosted identity/browser
regressions; unchanged full security+inventory gates on actual new artifacts.
Serialize heavy work on the existing4GiB/20GiB VM. Rechecked free space about5.17GB,
available RAM1.55GB, no swap, Grype DB absent. Preserve old reports before new scans;
repeat reserve checks before downloading3.73GB advisories or writing image archives.
No infrastructure resize/provision, broad prune, Actions, push/PR/merge, publisher
activation, shared broker enablement or live application deployment in this run.

Documentation/planning impact: this report, exact base/CI guidance, CVE reconciliation,
triage/risk and current roadmap/public projection. Stable native ABI/security delta
must be rechecked at Phase0 closure and Phase1 reconciliation; no Phase1 coding.
Actual13/16; if P0-14 is independently accepted later14/16 (87.5%), not current
progress. Existing PLAN-01-001 draft and PLAN-02-001 assessment remain unapproved
for execution. Runtime rollback is a reviewed source revert/local rebuild, with
known findings restored; no schema/data rollback is involved.

### First stable-security build checkpoint

At14e4e5ec95782966a701f640b722cf498ff94255, actual
`docker build -f apps/api/Dockerfile --target runtime -t fincopilot-ci-api:local .`
exited0; log `p014-security-api-build.log`. APT reported3 upgraded/0 newly installed/
0 removed/3 not upgraded, setting all three selected packages to3.5.10-1~deb13u1.
Candidate OCI ID
`sha256:8553442666c0f09c3ef893059cfcc8f4d9860c44d8b8ca934bb694a763604055`,
326828535 bytes. Previous API tag was preserved as
`fincopilot-p014-api-before-openssl:local`; no running tag/service changed.

The three unselected available upgrades were independently reconciled against
signed main/security indexes: libzstd1 Low and login.defs/passwd Medium findings,
not any of the remaining15 High CVEs. Keep those exact nonblocking follow-ups
explicit in the CVE assessment rather than claiming all OS packages are current.

The new retained `scripts/verify-api-native.py` was independently source-reviewed:
fixed local tag resolved to immutable ID, no pulling/network, accepted UID/read-only/
cap-drop/no-new-privileges, bounded resources and nonce-only cleanup; private tmpfs
synthetic certificate/key. It checks native links, individual SSL copies and real
TLS1.2/1.3 success plus four CA/hostname rejections. CI build invokes it immediately
after API build; no scripted native/TLS result is claimed until actual execution.

First actual retained native run atfd90ace exited1 at `links`; subsequent Python/
backend commands did not run. `p014-security-native.log` is preserved. A bounded
diagnostic examined137 ELF objects:136 complete closures passed; the sole failure
was the official slim image's optional stdlib `_tkinter` missing libtk8.6/libtcl8.6.
The pinned upstream Python Dockerfile deliberately excludes Tk from retained apt
dependencies. The same exact Tk file/missing sonames and expected import failure
were verified in both the new855344… candidate and old localefb030… baseline.
Receipt `p014-security-link-diagnosis.log` (0600) also preserves the initial failed
attempt to use the archive/config identity as a local Docker identity.

The probe now explicitly reports that one upstream-unsupported optional GUI
extension only after exact stdlib path, exact two missing sonames/ldd lines and
actual import failure match. Every other136 closure remains required, including
all wheel libraries; no general skip/RPATH workaround or GUI package addition.
This records pre-existing capability boundaries, not a vulnerability exception
or a claim that all137 objects are loadable. TLS still requires actual execution.

### Native, Python and PostgreSQL actual results atb6e9b7c

Corrected retained native check exited0:136 required ELF closures resolved,
one upstream-unsupported Tk module separately reported; UID/GID10001,
Python3.12.16, SQLite3.46.1, Pillow JPEG/zlib and binary libpq180006 preserved.
Real TLS1.2/1.3 echo passed with four required CA/hostname rejections. Receipt
`p014-security-native-final.log` binds exact OCI image855344…604055.

Actual SSL provenance: system `OpenSSL3.5.10 1 Dec 2026`, cryptography bundled
`OpenSSL4.1.1 1 Dec 2026`, **psycopg_binary.libs bundled OpenSSL3.5.9 29 Sep 2026**.
The compatibility pass does not assert that all SSL copies are fixed. Official
PyPI3.3.9 metadata matches the existing CP312/glibc/x86_64 locked wheel; no newer
compatible3.3.9 artifact was found, and3.3.10 is unreleased. This is an additional
real remediation concern/coverage boundary, not just a stale Debian scanner label.

`scripts/ci-check.py python` exited0:297 units13.78s,89 repository cases/one expected
Windows-only skip,22 Proxmox+22 infrastructure cases, lint/types/frozen lock and
format controls. Changed progress tests now represent the human P0-09 acceptance;
the full-format ratchet checked19 changed files/130 unchanged legacy debt files,
all protected migrations unchanged. Native Linux synchronization remains covered.
Receipt `p014-security-python.log`.

`scripts/verify-backend.py --isolated-only` exited0:108 passed/20 enumerated broker
omissions179.59s, clean1/recovery1; protected0006 restore/upgrade/idempotence,
owner/ACL/source IDs/history/exact totals/RLS and database-loss readiness503 with
liveness200 passed. Receipt `p014-security-backend.log`. Separate real workers
then passed128 cases385.29s with zero omissions; current health/browser/build
chain and fresh scans are still separate required receipts.

Broader remediation is proposed, not silently implemented: the
[alternative runtime assessment and DEC-P014-01](../../../security/P0-14_ALTERNATIVE_RUNTIME_ASSESSMENT.md)
give a concrete public Wolfi/Python3.12.16/system-libpq/Psycopg C candidate,
platform reduction and separate host/dev profile, known advisory caveats and
unchanged scan/coverage proof requirements. It is a material base/ABI/dependency
decision requiring explicit maintainer review. No such approval, dependency/base
switch, VEX, risk waiver or clean scan is implied by the existing instruction.

### Completed regressions and fresh final security result

At production/CI sourceb6e9b7c0fb68414715ea35c864091e29ac99342c:
`verify-workers.py` exited0 (128 passed/zero omissions385.29s), then
`verify-rabbitmq-health.py` exited0 (absent-cookie/cold startup/all-three-diagnostics),
then `ci-check.py browser` exited0 (real OIDC/tenant/consent/exact-financial/session/
roadmap negatives and8 responsive cases55.5s), then `ci-check.py build` exited0.
Receipts `p014-security-{workers,rabbit-health,browser,build-final}.log`.
The final build itself reran the retained native/TLS check successfully; its API
receipt binds the final tag below, distinct from the first855344… native receipt.

Final CI Docker OCI IDs/sizes:

- API `sha256:fa07936e9b0848c2680cecfc6e55ac32d89ded58af7518cca74c6a593fc90fb8`,326828535 bytes.
- Web `sha256:ae084b31dd491bc97632589332c2ac6fce5c954d80fd807536761f33612bc01c`,325865477 bytes.

After all heavy jobs ended, eight independently identified old private P0-14
BuildKit records from21:13–21:19 were revalidated by exact ID/time/description/
reclaimable/type/shared guards and pruned leaf-first with anchored ID filters.
No current cache, image, volume or service was removed. Free disk rose from
4172644352 to4813717504 bytes; `p014-security-cache-cleanup.log`. Only then did
`grype db update` run; it exited0 and status reported valid v6.1.10/built
2026-12-04T06:21:49Z, same latest active snapshot/checksum
`6e4e69bb66b7b2d14337629042272975189baeb9d1d4dec5668df1a77e57bbb7`.
Logs use UTC; this run/report date is2026-12-04 America/New_York.

`ci-check.py scans` **exited1**, underlying API Grype2; Gitleaks canary/full-history,
pnpm audit and frozen Python65-pair inventory/audit passed first. API's raw result
is0 Critical/82 High/85 Medium/14 Low/55 Negligible/4 Unknown,24 unique High CVEs,
2939 CDX components with all six API sentinels. All82 High match details still
report versionConstraint `none (unknown)` in namespace `debian:distro:debian:13`.
The27 matches on the three OpenSSL OS packages now explicitly identify installed
3.5.10-1~deb13u1 despite the primary vendor fixed record. This is a real
data-reconciliation issue, not permission to ignore all82 or claim the image fixed:
the other15 CVEs still lack stable fixes and the distinct psycopg3.5.9 TLS copy
remains unresolved separately. No false-positive/VEX status is applied.

Because that command correctly stopped at API, the equivalent independent web
scan was run next with the same pinned Grype, saved final image, high threshold,
dual outputs/reserve/inventory/finally-cleanup. It exited0:0 Critical/High,3 Medium,
164 components/all web sentinels. Frozen Python:0 findings,234 components covering
all65 installed pairs. Receipts `p014-security-{scans,web-scan,db-update}.log` and
`p014-security-db-status.json`; no raw finding values or financial data published.

`p014-security-scan-receipts.log` records full report/inventory hashes and exact
artifact identity: API archive config1545431b…/manifest35d041a4… equals all8 current
Docker tag rootfs layers; web archive config131cd238…/manifest93dd8bf0… equals all9.
Fresh six JSON/CDX files were copied to protected `p014-security-scans-b6e9b7c/`
separately from earlier failure evidence. Docker archive files were cleaned.
These are raw failed/pass results, not a passing full pipeline.

Disposition: source improvements/evidence ready for maintainer consideration;
**P0-14 remains blocked**, not review/completed. DEC-P014-01 is a concrete bounded
Wolfi/C-runtime experiment proposal, not implementation or an approved exception.
It keeps unknown/new/Critical findings blocking and requires actual new-distro
advisory coverage/positive controls, full native/application checks and independent
acceptance. Existing host/dev binary and audit-coverage concerns are not silently
accepted by that proposal. Its base/ABI/driver/platform changes require the
separate review in AGENTS section12; Actions/deployment remain prohibited.

### Independent review and final metadata validation

Independent `/root/p014_remediation_review` verified source/receipts, final image
layers and hashes, full raw API82/web3Medium/Python0 results and protected600/700
evidence. No actionable P1/P2 remains in the bounded change; the mandatory API
security and bundled-copy concerns remain genuine blockers. Grype retains its
stock defaults; actual ignoredMatches=0 in all three reports, with no added VEX,
ignore or only-fixed configuration. The material DEC-P014-01 experiment is still
unimplemented/unapproved and grants neither task acceptance nor host/dev risk
acceptance. Unknown reachability is not relabeled not-affected.

At metadata revisionf6cd3ade49946182b968d5c9782b76f0687a7718, Linux syntax/hygiene
passed475 tracked text files; all5 progress/acceptance/reopening/synchronization
tests passed1.20s. Windows syntax/hygiene passed477 files including the two
preserved archive files. Targeted Ruff passed. Full fetched Git-history Gitleaks
exited0, zero findings. Actual private projection generation and explicit assertions
passed:13/16=81.25%, P0-14 blocked with no acceptance, Phase1 denominator unknown.
Receipts `p014-security-final-{hygiene,progress,secrets,projection}.log` and private
secrets JSON; no live progress snapshot was replaced.

After independent evidence review, `grype db delete` exited0 and removed only the
public advisory cache; all fresh/old raw evidence remained protected. Free disk
returned4808105984 bytes; all six original review services were observed healthy.
No customer/provider data, secrets, shared DB/schema, live release/realm/users or
service configuration was changed. No Actions, push/PR/merge, paid usage or
deployment occurred in this run. Final handoff adds documentation only; commit
identity is reported externally. Stop for the concrete material decision with
P0-14 blocked; do not dispatch P0-15 or claim the security gate passed.

## Maintainer decision and hosted correction — 2026-12-05

Base882249e, same `codex/p0-14-security` checkout; no tracked user edits at start.
The maintainer declined the alternative platform/driver experiment and
conditionally accepted the current configuration, requesting a future-return note.
[The acceptance record](../P0-14_CONDITIONAL_ACCEPTANCE.md) pins this human decision
and FOLLOWUP-P014-01 without rewriting earlier failed evidence. No platform,
lockfile, application, migration, authorization or money semantics change is made.

### Actual hosted baseline

Read-only `gh run list` and `gh run view <id> --json jobs` / `--log-failed`
exited0. Ignored local logs: `artifacts/p014-actions/<run-id>.log`.
No raw log, scanner report, credential or financial payload is published.

| Run | Head / tested merge | Actual outcome |
|---|---|---|
| [47441320520](https://github.com/glinko/FinCopilot/actions/runs/47441320520) | 06aa473 / 724ae70 | Quality and PostgreSQL/worker jobs passed; API scan and identity startup failed; required aggregate failed |
| [47443064802](https://github.com/glinko/FinCopilot/actions/runs/47443064802) | 535422e / 263980a | Same job outcomes |

Both events are `pull_request`; neither tested the newer local system-OpenSSL
update/native probe or the conditionally accepted882249e snapshot. Scanner stdout
buffering put the generic error before successful checkpoints. Full Git history,
Python65-pair inventory and JS/Python audits passed; execution then reached the
first container scan, API Grype `--fail-on high`, which returned2 (stage1).
Exact hosted finding counts are unavailable in these suppressed logs; do not
substitute the separate local82 count.

Identity Compose start exhausted its240-second wait: web/gateway healthy,
API/Keycloak waiting. Playwright never started. The final Docker pull progress
is not the cause. The harness mounted operator-owned realm.json0600 into fixed
image UID1000: mismatched operator/container UIDs cause a concrete read-permission
defect and plausibly explain the hosted failure. Hosted Keycloak errors were not
retained, so the underlying attribution remains an inference pending new evidence.

### Bounded correction and documentation

Reuse current images, pinned tools, disposable stack and ownership locks. Adapt
realm permissions under a checked private host directory and add fixed-field
startup diagnostics before cleanup. Tests cover private-parent/symlink/refusal,
payload suppression and original-error retention. Scanner errors gain fixed
stage names and flushed checkpoints; detectors, thresholds, report restrictions,
inventories and fail-closed aggregation remain intact.

The human baseline decision is retained. Functional delivery evidence is reopened
for this correction, which returns to review without automatic acceptance.
P0-15 remains undispatched. No new hosted run, active-PR push, merge, publisher
activation or deployment is performed.

Updated report, phase coordination/manifest, ROADMAP, public projection source,
CI guide and risk register. Created the conditional decision/FOLLOWUP-P014-01;
preserved the declined assessment and historical triage with a dated disposition.
Threat/tenant/provider/financial/API contracts remain unchanged. Current-candidate
accepted count stays13/16; Phase1 draft reconciliation/pack need final review and
explicit execution authorization. Revisit runtime risk before P0-16/Phase1/expanded
use. No new phase or next task is dispatched.

### Local verification checkpoint

Windows Python3.12.13: CI-control discovery exited0,11 tests; scanner naming
preserves payload suppression. Full repository discovery exited0,95 tests with18
Linux-only omissions; Linux execution remains required. Actual commands:
`python -m unittest discover -s tests/repository -p test_ci_controls.py -q` and
`python -m unittest discover -s tests/repository -p test_*.py -q`.
`python scripts/check_repository.py --syntax` exited0,479 text files;
targeted Ruff and `git diff --check` exited0. An initial mistyped hyphenated
check-repository path failed (missing file), then the actual underscore command
passed. No check was bypassed. Linux permission proof, target suite and full
browser parity evidence follow below.

Independent test agent reproduced the permissions mechanism on the existing
Linux VM using the cached pinned Keycloak image, actual default UID1000 and an
isolated synthetic file owned by1001:0600 read exited1, corrected0644 read
exited0 with parent0700. All6 targeted Linux tests passed without omissions on
a temporary source copy. Receipt0600:
`p014-actions-uid-proof-acc82494bc8cb2b0442fd7edee7950db.json` under protected
deployment records. Both nonce-owned containers were removed; lock released;
verification checkout and live services were unchanged. This proves the defect
mechanism, not a recovered error message from the historical hosted runner.

### Final local evidence and independent review

Implementation source: `59a9a6c7341c9738766b289563d75232175f223d` (30121e9 plus
diagnostic-emission correction). The reviewer found and the test agent fixed one
P2: diagnostic print/flush failure must not replace the original startup error.
Tests cover OSError, BrokenPipeError and an actual stream flush failure.
Independent review against59a9a6c found no remaining actionable P1/P2 in this
bounded change; it did not accept the new implementation or call scans green.

Linux operator Python3.12.3, pinned uv/Node/pnpm, same isolated verification
checkout and unchanged cached runtime-image fingerprints. Sequential commands
were executed by the protected `p014-actions-local-checks.py` helper, pinned to
the exact Git source above. Receipts are operator-only files under deployment
records; no report upload, credentials or raw financial output.

| Command | Exit | Actual result |
|---|---|---|
| `.venv/bin/python scripts/ci-check.py python` | 0 | Hygiene477 files, frozen lock, Ruff, mypy, format21 changed/129 unchanged legacy files; 11 applied migrations unchanged; repository97 tests with1 Windows-DPAPI-only skip, Proxmox22, infrastructure22; backend297 in14.73s, strict evidence297/0 omissions |
| `.venv/bin/python scripts/ci-check.py browser` | 0 | Full actual isolated Keycloak/OIDC/PKCE/registration, tenant/consent/exact-financial/roadmap/role-change/logout/Redis-expiry scenario passed; responsive preview8/8 in1.0m |
| `.venv/bin/python -m pytest -q tests/backend/unit/test_progress_snapshot.py` | 0 | All5 passed in1.12s; no future-phase denominator or acceptance inflation |
| `artifacts/ci-tools/gitleaks git --redact=100 --no-banner --log-opts=--all --report-format json --report-path <protected-report> .` | 0 | Full fetched history, zero findings |

All8 new identity-startup regression cases executed on Linux without omission
within the97 repository cases; all11 CI-control cases passed. Logs:
`p014-actions-{python,browser,progress,secrets}.log`; protected JSON receipt
`p014-actions-secrets.json`. Actual hosted failure diagnosis and UID proof remain
separate from this passing local regression. The full security stage was not
rerun: its known API High threshold failure is preserved, no runtime-image input
changed, and no advisory database was downloaded merely to repeat that failure.
Existing source-bound database/worker/native/runtime scan evidence remains in
the earlier sections; new harness/diagnostic changes add no domain behavior.

Both disposable browser projects cleaned up their own resources. Final read-only
inspection found only the six original review services, all healthy; no shared
release/schema/realm/users/configuration, provider, production or publisher change.
No hosted run, push, merge or deployment was initiated. Current candidate is
**review**, not completed;13/16 current mandatory tasks accepted. The human
conditional baseline decision is retained, not revoked or transferred to new
code. P0-15 and Phase1 are not dispatched. Next action: review this correction;
any later authorized hosted run must use its actual final revision and will still
enforce the unchanged security threshold.

## Authorized publication and hosted run — 2026-12-05

The maintainer explicitly instructed: push and run. Published
`codex/p0-14-security` at `aa2d8edd55473696de50de26e32766300d7f7578` using
`git push -u origin codex/p0-14-security` (exit0), then invoked
`gh workflow run ci.yml --repo glinko/FinCopilot --ref codex/p0-14-security`
(exit0). Exactly one `workflow_dispatch` run was started:
[47526005448](https://github.com/glinko/FinCopilot/actions/runs/47526005448).
Its actual head SHA matches aa2d8ed; no PR creation, main merge, runtime-platform
change, billing/visibility setting, deployment or publisher activation occurred.

`gh run watch 47526005448 --repo glinko/FinCopilot --exit-status --interval 30
--compact` exited1 after the run completed, reflecting the actual failed result.
Read-only final `gh run view --json` and job-log API calls exited0.

| Hosted check | Final result | Evidence |
|---|---|---|
| Python and web quality | success,1m50s | Complete mandatory quality job passed |
| PostgreSQL and worker invariants | success,9m29s | Isolated migration/database/financial/security and real broker/worker job passed |
| Secrets dependencies and container scans | failure,3m28s | Runtime image build/native probe step succeeded. Canary, full Git history and JS/Python audits passed; explicit `Security check api-image failed (exit 2)` |
| Isolated hosted identity and browser | failure,4m24s | All five hosted Keycloak/tenant/financial/consent/roadmap/logout/expiry checkpoints passed, and owned identity cleanup completed. Separate preview stopped at cached image inspection before Playwright |
| Phase 0 required checks | failure,3s | Correctly rejected the two failed jobs |

Ignored job logs: `artifacts/p014-actions/47526005448-{security,browser}.log`.
No raw report or sensitive output is published. The hosted API finding counts
remain unavailable in the suppressed log; the known local82 count is not
substituted. Web container scanning is after API and was not reached by this
hosted security invocation. Conditional platform-risk acceptance and the unchanged
scanner threshold remain separate from the functional preview failure.

### Newly exposed preview compatibility blocker

The hosted identity correction is now verified on GitHub. The next preview stage
prints its fingerprint checkpoint and immediately exits through the generic
exception handler, without starting the preview services/tests. Source invokes
`docker image inspect --platform linux/amd64` only when the cached image exists,
which the preceding identity stage has just built. The runner's own pinned
[software inventory](https://github.com/actions/runner-images/blob/ubuntu24/20261129.29/images/ubuntu/Ubuntu2404-Readme.md)
lists Docker client/server28.0.4. Official Docker documentation specifies
[API1.49+ for inspect --platform](https://docs.docker.com/reference/cli/docker/image/inspect/),
whereas [Docker28.0 supports API1.48](https://docs.docker.com/reference/api/engine/).
This is a concrete incompatible source call matching the observed failure point.
Exact underlying Docker stderr was hidden: the dynamically loaded identity module
also owns a distinct StackError class, so preview's handler reduces it to the
generic message. The attribution is source/inventory-based, not a recovered
Docker exception string.

Owner: P0-14 CI maintainer. Next bounded correction: make cached-image inspection
compatible with the supported hosted Docker API while validating actual OS/CPU
and source fingerprint; retain fail-closed image validation, add old-API/cache-hit
regression evidence and preserve safe cross-module diagnostics. No host/runtime
platform upgrade or scanner-policy relaxation is implied. No implementation of
that new correction or second hosted run was performed in this publication run.

Current manifest/report state is **blocked**, superseding the local-only review
checkpoint without erasing it. Existing human conditional baseline acceptance is
retained. Accepted progress remains13/16; P0-15, Phase1, merging and deployment
are not dispatched. This final publication changes documentation/coordination
only; the failed run remains pinned to aa2d8ed rather than any later report commit.

## Authorized Debian/system-Psycopg remediation — 2026-12-05

Base `7deac2093df91a466d5907ba4006373a15b78261`, existing branch
`codex/p0-14-security`, tracked tree initially clean. Preserve two unrelated
untracked archive imports and the dirty P0-09 comparison worktree. The maintainer
authorized security package updates and a system-linked Psycopg on Debian,
local checks, unchanged scanner thresholds and stopping for review. Wolfi,
platform reduction, Actions, deployment and automatic acceptance remain excluded.

### Baseline, reconciliation and plan

Reuse the accepted Python3.12.16 slim-trixie digest, frozen application versions,
common patched base, isolated VM/harnesses and full inventory/scan controls.
Latest hosted source aa2d8ed passed quality and database/worker suites, actual
identity, but failed API High threshold and preview cached-image inspection.
Windows baseline hygiene exited0 (479 text files); CI-control11 tests exited0.
The full saved API scan remains0 Critical/82 High,24 CVEs; no VEX/ignore entries.
CR-0001 closure and accepted Phase0 dependencies remain unchanged.

Plan: inspect current signed Debian candidates, apply all available installed
security updates with exact versions, add the supported system libpq runtime,
and compile exact Psycopg3.3.9 C extension using build-only prerequisites.
Split common test tools from operator binary-driver dependencies; runtime and
Docker test images select the C-only profile, never the operator binary profile.
Windows/dev/host-CI binary tooling remains a separately disclosed synthetic-only
limitation; no compiler, PostgreSQL client or new OS package is installed on the
operator hosts. No global all-environments-fixed claim is made.

Strengthen native checks to require C selection, absent binary wheel/private
libraries and actual Debian-owned libpq/SSL provenance. Verify build/runtime/test
closures, real TLS, current/fresh/recovery/restore PostgreSQL, real workers,
identity/preview and Python/web regressions. Run fresh unchanged-policy scans
and retain failures, counts, complete inventories and artifact/source identities.
Memory and disk are bounded:4GiB/20GiB VM; serialize heavy checks, preflight
archive/DB headroom, remove only verified private stale build-cache entries if
needed. Never prune shared/live resources or resize infrastructure implicitly.

No schema/API/financial/tenant/consent change or migration is needed. Rollback
reverts these source/profile/package changes and rebuilds the earlier image;
that restores its known bundled-library risk, not a security-cleared rollback.

Documentation impact: update report, Docker/dependency/native contracts, CI and
developer setup, security triage/risk records, roadmap and public progress summary.
Retain historical conditional acceptance and failed hosted evidence separately.
Phase0 remains13/16 accepted; Phase1 reconciliation/draft26-task pack is still
unapproved for execution, Phase2 questions unchanged. P0-15 cannot be dispatched
from this remediation alone. Review assesses the security slice separately from
the known full-P0-14 preview/security blockers; no automatic completion.

### Implemented Debian/C contract and artifact provenance

Implementation commitsd7d2e0c and `be0e066d38a55cf1c56ffc7209cf90949a9b82f5`.
Same Python3.12.16 slim-trixie digest and all existing Node/application versions.
Signed APT probe reported exactly six installed-package upgrades; all are pinned
in the common base: libssl3t64/openssl/openssl-provider-legacy3.5.10-1~deb13u1,
libzstd1=1.5.7+dfsg-1+deb13u1, login.defs/passwd=1:4.17.4-2+deb13u1.
Runtime additionally uses libpq5=17.12-0+deb13u1 and its normal ten-package total
addition versus the old87-package image. The final image contains97 installed
Debian packages; fresh signed APT refresh/simulated upgrade has no remaining
installed-package upgrade, dpkg audit is clean, compiler/dev packages are absent.
No host OS package, database server version or base distribution changed.

Core Psycopg stays3.3.9. Runtime and Docker tests select C-only `runtime` and
`runtime`+`checks` groups, with default operator groups excluded and
`PSYCOPG_IMPL=c` enforced. Both Docker builds assert C selection and absent binary
package; the API inventory gate additionally requires psycopg-c and rejects any
psycopg-binary component. All69 existing locked package versions are unchanged;
only psycopg-c3.3.9 is added. Its official sdist SHA256:
`591fcbcb40e089235a7f096b9e887e71ccae78fd337aba198d918e33707c5e01`.
Isolated build constraints pin setuptools84.1.0, wheel0.48.0 and packaging26.4.
Compiler/libc/libpq headers are builder-only. Default operator/host-CI binary
tooling is preserved separately; its native-library risk is not declared fixed.

The final CI API image is
`sha256:2854149ebefcdb6f81264d53880fe270b20a5a356526fa7f5450c4765773626b`.
Actual final native receipt in the successful CI build verifies UID/GID10001,
C implementation, libpq170012 and loaded Debian-owned libpq/libssl/libcrypto
paths at the pinned versions, without Psycopg private wheel libraries. All122
required native objects pass; the same one upstream-unavailable optional Tk
extension is explicitly reported. Python TLS and actual Psycopg/libpq TLS each
pass two protocol versions and four CA/hostname negatives. The libpq peer is a
synthetic local PostgreSQL-protocol TLS endpoint that deliberately returns a
controlled FATAL after TLS/startup; real PG authentication/transactions are
verified by separate integration tests. No external financial TLS peer is used.

The initial successful package/native proof used local imageb2e4014…. A later
Docker export replaced that unreferenced OCI index; trying to inspect that old
ID failed and was not counted as an identity proof. The initial package receipt
is preserved separately, and package verification was repeated successfully on
the final scanned2854149e… image. Final native and package receipts both identify
that exact final image. OCI index IDs are not archive config IDs.

### Actual local validation

Linux source pinned tobe0e066 in the isolated checkout. Operator Python3.12.3,
runtime/test Python3.12.16, uv0.13.12, Node24.22.3, pnpm10.34.9. Heavy checks ran
sequentially under the existing resource/ownership model. Source/static baseline
and existing task/tenant/consent contracts were preserved.

| Command / proof | Exit | Actual result |
|---|---|---|
| `uv lock`; `uv lock --check --offline` | 0 |70 resolved packages; existing69 versions unchanged, only psycopg-c added; real frozen profile exports select C for runtime/test and binary only for operator |
| Windows full repository discovery with pinned UV_BIN | 0 |101 cases,18 explicit Linux-only omissions;12 CI controls and3 actual uv profile-selection cases passed |
| `python scripts/ci-check.py python` (Linux frozen env) | 0 |101 repository cases with only1 Windows-DPAPI skip, Proxmox22/infrastructure22, backend297 in14.59s with strict evidence; lint/mypy/locks/hygiene478 text files; format22 changed/129 legacy, applied11 migrations unchanged |
| `python scripts/ci-check.py integration` | 0 | C-only Docker test profile;108 current PG cases in185.38s, exactly20 broker-only cases covered below; clean1/recovery1; protected0006 restore/upgrade/RLS/ACL/history/exact totals; DB-loss readiness503/liveness200; RabbitMQ absent-cookie/cold-start/all3 diagnostics; workers128 in375.23s, zero omissions |
| `python scripts/ci-check.py web` | 0 | ESLint/types,70 units/10 files, generated OpenAPI/client drift, production Next build passed; restored only owned generated next-env.d.ts to sealed source before further checks |
| `python scripts/ci-check.py browser` | 0 | Actual isolated Keycloak/OIDC/PKCE/registration, tenant/financial/consent/feedback/role/logout/expiry checks; responsive preview8/8 in55.3s; nonce-owned cleanup |
| `python scripts/ci-check.py build` | 0 | Final API/native/web builds; native C paths and12 real TLS cases passed on final API image |
| Package proof on final image | 0 |97 Debian packages, all six updates plus libpq exact, no pending installed upgrade after new signed APT metadata; no compiler/headers in runtime; dpkg audit clean |
| `grype db update`; `grype db status -o json` | 0 | Active schema6.1.10, built2026-12-05T06:20:24Z, valid; archive checksum78c1b988c512d760d6145213c05c28da0d95dca1c90db157dba3991354b56ea8 |
| `python scripts/ci-check.py scans` | 1 | Real canary/default detector and full Git history passed; JS/Python audits passed with65-pair inventory. API Grype exits2 at unchanged High threshold; web is not reached by this fail-fast invocation |
| Independent web command, same Grype arguments/threshold/archive guards | 0 |0 Critical/High,3 Medium,164 inventory components |
| `p014-scan-receipts.py` | 0 | Complete API2981/web164/Python234 inventories; API C sentinel/binary rejection gate passed; exact current image rootfs equals all8 API/all9 web scanned layers |

The initial new-test Ruff import-order error was corrected before the sealed
source; final Ruff passes. An initial cache-only metadata container attempt failed;
the approved immutable base was then fetched normally and signed APT query passed.
No failed attempt is represented as passing evidence.

### Fresh scanner result and new advisory boundary

API: **0 Critical/61 High/79 Medium/13 Low/74 Negligible**,17 unique High CVEs;
no ignored matches. Python package metadata:0 matches/234 components, all65 pairs;
this does not establish that the host/dev binary wheel's private native libraries
are fixed. Web:0 Critical/High and3 Medium. No threshold, detector, matcher, VEX,
severity, fix-state filter, distro override or scanner version was relaxed.

Prior API82 High =27 OpenSSL+55 other matches. The27 disappear with the new DB,
which now recognizes the system OpenSSL3.5.10 already present in the old candidate.
This is not27 newly fixed flaws attributable to the new recipe. Separately, C
linking genuinely removes the old private Psycopg OpenSSL3.5.9, unmeasured by that
old OS-only count. The55 older non-OpenSSL matches remain; six new transitive
matches account for the final61.

New [CVE-2026-107161](https://security-tracker.debian.org/tracker/CVE-2026-107161)
matches two SASL packages; [CVE-2026-107778](https://security-tracker.debian.org/tracker/CVE-2026-107778)
matches four Kerberos packages. Both have no trixie stable fix in the inspected
official metadata; SASL point-release work is planned. Bounded read-only final-image
probe finds only sasldb plugins, no digestmd5 files under/usr or/opt and no installed
libsasl2-modules; libpq contains gss_init_sec_context and not gss_accept_sec_context
symbol strings. These observations support further code/path assessment and are
**not** an approved not-affected/VEX statement. All six remain visible/blocking.
The old conditional acceptance does not cover the two new advisories. See the
[updated CVE reconciliation](../../../security/P0-14_API_CVE_RECONCILIATION.md).

### Evidence, resources, documentation and handoff

Operator-only receipts under deployment records:
`p014-debian-{apt-candidates,package-proof,new-advisory-probe,cache-prune}.json`,
`p014-debian-{api-build,native,python,integration,web,browser,build,db-update,db-status,scans,web-scan,receipts}.log`.
Six fresh0600 JSON/CDX files are retained in0700 `p014-debian-scans-be0e066/`;
old reports remain in their original protected folders plus before-scan backup.
API report SHAad4a50a64a74383dbd3dd967fa9b32947834b8a9d4204a3903ea2f67d5433d99;
inventory SHAee4de775a08c24e9eb654294ccd27f9c746568dc880fd82f5858d8fadf5da7ae.
Scan archive config32d6fde6…/manifest0ecb361c… is distinct from OCI2854149e…;
all8 rootfs layers match. Web OCI3c1bbddf…/archive config131cd238… matches all9.
Temporary Docker scan archives were removed by finally cleanup.

Exactly31 preflighted private/reclaimable regular BuildKit cache entries were
removed leaf-first under the shared resource lock, by exact IDs after revalidation;
free disk increased3997691904→6016360448 bytes. No image, volume, container or
source tree was pruned. Grype download preflight had5545287680 free bytes;
archive512MiB reserve remained enforced. Final metadata/health/cache housekeeping
receipts follow the handoff separately; no shared service update is implied.

Updated Docker/dependency/native/inventory contracts, README and backend/workspace/
worker/CI guides, CVE triage, risk register, roadmap/projection and this report.
No API/schema/migration/financial/tenant/consent semantics or accepted ADR changed.
Future Phase1 must inherit the C-runtime contract, but its draft pack remains
unapproved for execution; Phase2 questions remain unchanged. Current acceptance
is13/16; a full accepted P0-14 would project14/16,87.5%, not actual progress.

Stop for maintainer review of this bounded security change. Full P0-14 remains
**blocked** by the unfiltered High gate/new advisory review and the preexisting
hosted Docker28 preview inspection incompatibility; local browser success is not
a new hosted result. No new Actions, push, merge, deployment, provider access,
host OS install, infrastructure resize or next-task dispatch occurred. Keep the
original conditional decision; do not self-accept this new source or new risk.

Final local self-review mechanically compared the scanner `scan` and
`security_checks` AST with base7deac20: identical invocation, threshold, filtering
and failure handling. Pinned scanner manifest and Gitleaks policy are byte-equal;
financial/auth/application Python, migrations, web source/lock and workflows are
unchanged. The inventory gate is strengthened, not bypassed. This is implementer
verification; independent security acceptance remains pending.

After validating all fresh raw reports/inventories as0600 in their0700 directory,
`grype db delete` exited0 and removed only the public advisory cache. Raw data,
DB validity/build/checksum metadata and all old/new receipts were retained.
Free disk returned1783545856→5529571328 bytes; receipt
`p014-debian-db-cleanup.json`. No repeated full scan is claimed after this cleanup.

## 2026-12-05 — bounded applicability audit, delivered for review

Authority: maintainer approved the proposed all17-CVE audit with «Поехали».
Branch `codex/p0-14-security`, base
`a98395a1a2d875a00bb27f1f2329f6dcd909dd00`; tracked baseline clean. The two
unrelated untracked transfer files and the other worktree were preserved.
No new task/phase selected. CR-0001 closure and accepted tenant/source/consent
contracts remain unchanged. Source/migrations/locks/workflows/runtime packages
are byte-unchanged against the audit base; only the optional collector, its tests
and audit documentation are new.

### Reconciliation and initial plan

Reuse the exact frozen image2854149e… and raw API reportad4a50a6… from the preceding
Debian/C verification. Reuse prior complete runtime regressions as historical
evidence, without representing them as newly executed. The prior symbol-string
probe was incomplete applicability evidence; adapt it into bounded package,
module, initialized-plugin and ELF-import facts. Missing prerequisite: accepted
vulnerability dispositions and complete indirect/static call-path proof; these
are not invented. Baseline hygiene exited0/480 text files.

The pre-collection plan and documentation-impact assessment were recorded in the
[new audit](../../../security/P0-14_CVE_APPLICABILITY_AUDIT.md). No migration or
runtime rollback is needed: this is an optional read-only operator tool plus
documentation. Reverting these artifacts leaves the prior candidate untouched.

### Actual result

The [17-row matrix and recommendations](../../../security/P0-14_CVE_APPLICABILITY_AUDIT.md)
and [sanitized receipt](../../../security/evidence/P0-14_CVE_APPLICABILITY.json)
cover all61 High matches. Exact scan/image rootfs equality verified;802 ELF files
read with zero detected file/directory/format errors;97 installed Debian packages.
Official Debian/upstream sources:24 successful HTTPS snapshots,17 tracker pages
and7 source/patch files, UTC times/sizes/SHA256 recorded. They are research
snapshots, not a new signed-APT or scanner-feed proof.

Review proposals:4 component-absence candidates/5 matches,1 allocator-platform
candidate/3,1 GSS-path candidate/4,5 configuration mitigations/38 and6 unresolved
items/11. Counts sum17/61; no vulnerability disposition is approved. In particular:
SASL initializes with EXTERNAL only and no DIGEST plugin; two Perl modules are
absent from current @INC; GSS acceptor code remains installed; SQLite FTS5/session
and infocmp remain present; root-owned SUID mount/umount remain despite current
non-root/no-new-privileges/capability constraints. No exploit or malformed database
was executed and no requests were sent to the live service.

### Commands and actual checks

Linux isolated image collection, existing common resource lock, no network or
mounts,256MiB/0.75 CPU/64 PIDs; raw failures withheld from public output:

```text
python3 /srv/fincopilot/deployment-records/p014-cve-audit-collector.py --scan-report /srv/fincopilot/deployment-records/p014-debian-scans-be0e066/api.json
```

Final collector source is `scripts/audit-api-cve-applicability.py`, SHA256
`c46bfbaee174d691d4248b68bcc29a01f02ea083b1e3c9fc34efe6ea5405aaf2`.
Command exited0; protected stdout receipt
`/srv/fincopilot/deployment-records/p014-cve-applicability.json`, SHA256
`e9bea7a65bf4ced571b0875c5bb42b9fc5424b5fa7884790c9cdac232f40a770`.
Image OCI ID2854149e… and all8 scanner layers are verified before execution.
No tag pull/build, install, infrastructure configuration change or DB refresh.

| Check | Exit | Result |
|---|---|---|
| `python -m unittest discover -s tests/repository -p test_cve_applicability.py -v` | 0 |8 cases: real ELF import/export fixture, malformed/truncated inputs fail explicitly, scan hash/image layers/UID fail closed, isolated immutable run, foreign-container cleanup refused |
| `python -m unittest discover -s tests/repository -p test_ci_controls.py -v` | 0 |12 existing CI/security/inventory/migration/format guards pass |
| Ruff0.17.6 `check --config /srv/fincopilot/p010-verification/pyproject.toml <collector> <tests>` and `format --check` | 0 | Both new Python files pass with actual repository configuration |
| Evidence projection assertions | 0 | Exact final collector/facts hashes,802 ELF/zero errors,97 packages, all17 IDs once, grouped counts61 and24 successful public-source fetches |

An initial Ruff invocation from the operator records directory inherited external
defaults and reported extra rules; repository-config checks passed. Formatting
differences were corrected, then final source recollected and hashed. Failed
Debian source-page browser fetches (rules/Perl packaging/ncurses) are disclosed in
the audit and not used as source-level proof. Full application/PG/worker/browser
regressions and Grype were not rerun for this tool/documentation-only change;
their preceding source-bound results remain historical, and the raw High gate
remains failed. Final repository/secret/diff checks are recorded below.

### Documentation, planning and handoff

Create: audit, sanitized receipt and reproducible optional collector/tests.
Update: this report, existing CVE reconciliation, RISK-16, roadmap and Phase0
README; done. No change needed: accepted ADRs, threat/consent/financial contracts,
setup commands, manifest statuses, public progress summary and scanner policies.
No material decision or exception has been silently accepted.

Current phase0 accepted progress remains13/16=81.25%; audit acceptance alone does
not accept full P0-14. Hypothetical full P0-14 acceptance would yield14/16=87.5%.
Existing Phase1 draft26-task pack/reconciliation remains documentation-only and
unapproved for implementation; Phase2 draft/N+2 questions and planning proposal
IDs are unchanged. Findings reinforce existing security readiness gates rather
than authorizing a new phase or re-planning its task graph.

Proposed next bounded change: investigate supported Debian patches for SQLite's
three advisories and ncurses infocmp, with exact-source applicability, safe
regressions, rebuilt native proof and fresh unfiltered scans. Separate independent
review is needed for component/path/allocator candidates, any future VEX effect,
ACL ABI changes and native-wheel PBDS provenance. Proposal is not implemented.
Full P0-14 stays **blocked** (High gate plus hosted preview compatibility); this
audit is **delivered for review**. No Actions, push, merge, deployment, publisher
activation or next task run. Independent maintainer decision: pending.

Final review checks: repository hygiene/syntax exited0 with484 text files;
`git diff --cached --check` exited0. The same8 new collector cases also passed
under Linux Python3.12 in an isolated source-only review directory. Gitleaks8.30.1
directory scan of all9 candidate files with unchanged repository policy,
`--redact=100`, exited0 with zero findings. Operator receipts:
`p014-cve-audit-{linux-tests,secrets}.log`, `p014-cve-audit-secrets.json` and
`p014-cve-audit-review-checks.json`; final metadata recheck receipts have `-final`
before the extension. No full Git-history or vulnerability rescan is claimed for
this audit. No owned audit containers remain; all six existing live review
services were observed healthy and were not changed. Full P0-14 manifest state
is still blocked and current accepted progress is unchanged.

## Maintainer direction — defer targeted fixes

On 2026-12-05 the maintainer stopped the proposed SQLite/infocmp patch work,
instructed us to keep P0-14 in its current implementation and return to targeted
fixes later. The exploratory patch drafts and isolated build container were
removed without changing the candidate image, scanner policy or live services.
This direction does not accept the unreviewed Debian/C revision or the two new
SASL/Kerberos advisories. P0-14 remains `blocked` in the manifest. P0-15 has a
hard P0-14 dependency, and P0-16 depends on P0-15; neither is eligible for full
continuation under `EXECUTION_PROTOCOL.md` Section 7.3. The earlier P0-15
preliminary audit remains the available handoff; further preliminary work needs
an explicit limited assignment. Phase 1 execution is still unapproved. Accepted
Phase 0 progress remains 13/16. The next reviewable action is an independent
security/CI decision on P0-14, including its unchanged scanner failure and hosted
preview blocker, or an explicitly assigned preliminary scope for P0-15.
