# P0-14 container findings and proposed remediation

Current disposition —2026-12-05: **Debian/C security change submitted for review;
fresh API gate fails at61 High/17 CVEs, including two new transitive advisories**.
All available installed security upgrades and actual C/system-library/TLS checks
passed locally. The old82-match/conditional882249e decision is retained as
historical evidence, not acceptance of this new source or its new findings. The alternative
runtime experiment was declined. [FOLLOWUP-P014-01](../implementation/phase-00/P0-14_CONDITIONAL_ACCEPTANCE.md)
records ownership, limits and mandatory return triggers. Older hosted identity
startup failures are being corrected separately within P0-14. The historical
assessment and failed scan evidence below are preserved, not relabeled as passing.
Assessment date:2026-12-04. Source scanned by the coordinating agent:
`4e0adb4954d4053d1e124c8493c3bcbf578a005f`. This record does not authorize a base
image change, vulnerability exception, deployment or task acceptance.

The maintainer subsequently approved the bounded API/web remediation proposed
below and requested local checks with subagents, stopping at review. GitHub Actions
and deployment remain prohibited. Run base624d767, API pin change1c5fade; new
results are recorded in the [P0-14 report](../implementation/phase-00/reports/P0-14_REPORT.md).
The proposal/old findings below remain historical evidence; they are not new
passing claims or a claim that authorization is still missing.

## Observed result

The locally built API runtime image failed Grype0.122.1's high/critical gate with
exit2. Advisory database schema v6.1.10 was built at2026-12-04T06:21:49Z. The
coordinating agent recorded these match counts: Critical3, High83, Medium158,
Low23, Negligible91, Unknown27. These are package/advisory matches, not counts of
unique vulnerabilities. The independent web runtime scan also failed the gate:
Critical1, High46, Medium26, Low1, Unknown2. Its CycloneDX inventory contained452
components. Both API and web inventory sentinel gates passed; zero/partial
cataloguing is not being treated as a clean scan. Preserve the restricted
JSON/inventory evidence and final scan receipts in the P0-14 report.

| Blocking critical match | Observed installed package | Primary-source assessment |
|---|---|---|
| CVE-2026-5450, two package matches | `libc-bin` and `libc6`, `2.36-9+deb12u14` | Debian lists bookworm glibc as vulnerable and the trixie fix at `2.41-12+deb13u4`; its current trixie package is fixed. [Debian tracker](https://security-tracker.debian.org/tracker/CVE-2026-5450) |
| CVE-2025-7458, one package match | `libsqlite3-0`, `3.40.1-2+deb12u2` | Debian lists bookworm sqlite3 as vulnerable and trixie `3.46.1-7+deb13u2` as fixed; the upstream/source fix starts at `3.42.0-1`. [Debian tracker](https://security-tracker.debian.org/tracker/CVE-2025-7458) |

Debian's bookworm notes classify these as minor/no-dsa issues. That assessment
does not satisfy the repository's configured high/critical scanner gate and is
not an approved exception. The installed-package matches are confirmed; exploit
reachability through this application has not been demonstrated or excluded.
Do not claim exploitation, harmlessness or an application-specific attack path.
Do not hide the matches by changing severity, filtering unfixed issues or adding
CVE ignore/VEX entries without a separately reviewed decision.

The full vulnerability scans concern the local candidate artifacts. A subsequent
read-only check by the coordinating agent of live API OS package metadata found
the same affected versions: `libc-bin`/`libc6` `2.36-9+deb12u14` and `libsqlite3-0`
`3.40.1-2+deb12u2`. This confirms package presence in the review API; it does not
prove an exploitable application path. The existing six review services remained
healthy. No customer records were queried, image replaced or runtime setting
changed. Service health does not resolve these security findings.

## Independent web findings and bounded proposal

The web builder/runtime base scanned in the historical run was
`docker.io/library/node:24.22.3-alpine@sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5`.
The scanned artifact reports Alpine3.24.4 with these selected findings:

| Finding | Observed package | Primary-source check |
|---|---|---|
| Critical CVE-2026-4738 | `zlib` `1.3.2-r1` | Alpine's tracker maps the source package to zlib and records `1.4-r0` as fixed on branch3.24. Its CVE description refers to GDAL's bundled infback9 code; application applicability has not been established. The match remains blocking pending reviewed remediation/assessment. [Alpine tracker](https://security.alpinelinux.org/vuln/CVE-2026-4738) |
| High CVE-2026-140044 | `busybox` `1.37.0-r31` | Alpine records branch3.24 fixed at `1.37.0-r32`. The described scenario involves the busybox-extras OpenRC httpd service; this task has not established that scenario in this Node image. [Alpine tracker](https://security.alpinelinux.org/vuln/CVE-2026-140044) |
| High GHSA-mpg7-vg3p-wc3m and other tar matches | Global npm's `tar` `7.5.22` | The maintainer advisory lists versions below8.0.0 as affected and8.0.0 as patched for this specific PAX-record finding. Other reported tar advisories require their own version/applicability review. [Maintainer advisory](https://github.com/advisories/GHSA-mpg7-vg3p-wc3m) |

Propose a separately reviewed refresh of both web base-image pins to an official,
immutable Node24.22.3 candidate whose inspected Alpine package inventory includes
the zlib and busybox fixes. No candidate web digest or clean result has yet been
verified. Do not assume a floating tag supplies those fixes. If an appropriate
same-toolchain image is unavailable, present the smallest explicit alternative
to the maintainer; a Node/pnpm/Next upgrade is not automatically authorized.

Also propose removing unused global npm/npx tooling from the **runtime stage**
after review. The current entrypoint runs `node server.js`; npm/pnpm are needed
in the builder. First verify that runtime application/health/browser paths require
no package-manager executable. Preserve Node, the standalone Next artifact and
all application dependencies. Removing unused runtime tooling can remove its
bundled tar copies; it does not resolve tar copies owned by other dependencies
or establish that all remaining high findings disappear. Do not delete installed
application packages merely to suppress matches.

For any approved web change, rebuild its builder/runtime, capture full inventories
and repeat the unchanged high/critical scan plus production build, web/client
types/unit tests, responsive/accessibility preview and actual hosted identity/
tenant/financial browser regressions. Preserve non-root runtime permissions and
the reviewed HTTP/session boundary. Keep the task blocked if any unapproved
high/critical match remains. At proposal time no Dockerfile, dependency or running
service was changed; subsequent authorized source changes and results belong to
the new report section and [web remediation record](P0-14_WEB_BASE_REMEDIATION.md).

## Concrete candidate, metadata checked without pulling layers

At proposal time the API Dockerfile used the following accepted Python base for
both builder and runtime:

```text
docker.io/library/python:3.12.16-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64
```

A bounded candidate is the official **Python3.12.16 slim-trixie** image, retaining
the Python patch version and application lockfiles while changing the Debian
release. The [official image registry declaration](https://github.com/docker-library/official-images/blob/master/library/python)
lists `3.12.16-slim-trixie`, including amd64, from docker-library/python revision
`3d7e95597e56a415d9e4abc0f15877e005d2cb2e`, directory `3.12/slim-trixie`.
The [corresponding Dockerfile](https://github.com/docker-library/python/blob/3d7e95597e56a415d9e4abc0f15877e005d2cb2e/3.12/slim-trixie/Dockerfile)
uses Debian trixie-slim and Python3.12.16.

Registry metadata checked at2026-12-04T20:42:47Z:

| Metadata | Observed value |
|---|---|
| Exact tag | `docker.io/library/python:3.12.16-slim-trixie` |
| OCI index digest | `sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016` |
| Linux/amd64 manifest digest | `sha256:4a68d3169325c47e1bafbb86425220f03fbdff6f079a419e8d39407183288217` |
| Image configuration digest | `sha256:d497f3e5689c500c07dd6c13dee73cd21ed4da604e09ecd99059843c09ab8cd6` |
| Configuration platform/version | `linux`, `amd64`, `PYTHON_VERSION=3.12.16` |
| Configuration creation time | `2026-11-24T05:02:20.803590292Z` |
| Compressed layers advertised | Four layers,43,254,974 bytes total |

Method: anonymous read-only Docker Registry HTTPS requests for the tag's index,
its linux/amd64 child manifest and its small configuration JSON. Index and child
manifest response digests were checked against their response-body SHA-256.
No layer was downloaded, image pulled, container run, build performed or runtime
configuration edited. The short-lived registry token was neither retained nor
printed. These observations prove the candidate's identity and availability;
they do **not** establish its installed Debian versions or a clean scan.

## Proposed authorized scope and validation

Decision requested: approve bounded **local API/web base-image remediation**
within P0-14: both Python builder/runtime pins to the reviewed trixie candidate,
a verified web base refresh and removal of demonstrably unused runtime npm
tooling, rebuilding disposable artifacts and repeating the affected checks.
Use the locked index digest above with verified linux/amd64 selection, or the
explicit linux/amd64 manifest digest if the reviewed build contract intentionally
targets that platform. Record which reference is chosen; never switch to a
floating tag. This decision does not authorize deployment or unrelated dependency
upgrades. Existing uv/Python application/JavaScript lockfiles remain the baseline.

After approval:

1. Verify available disk/memory and preserve the existing source/image/recovery
   receipts. Serialize compact-VM builds and harnesses; use separate local test
   image tags. Do not modify shared service state or delete unrelated images.
2. Change both API builder and runtime Python base pins together, preserving
   runtime UID/GID10001, least privilege, entrypoint, the frozen uv install and
   the accepted migration files. Audit the Debian release transition, linked
   OpenSSL/libpq/SQLite/glibc libraries and installed wheels for compatibility.
3. Build runtime and test images. Capture base and resulting image identities,
   actual OS package versions, Python version and installed dependency inventory.
   Re-run Gitleaks and Python/JavaScript dependency audits without new ignores.
4. Run the same Grype high/critical policy against the new API artifact with
   vulnerability JSON and CycloneDX inventory from one invocation. Require a
   nonempty inventory and all API sentinels; verify both glibc package matches
   and sqlite3 finding are addressed. Triage **every** remaining high/critical
   match. The proposed base is not guaranteed to remove all83 high matches or
   avoid new findings. If any blocking finding remains, keep P0-14 blocked and
   propose the smallest further reviewed remedy rather than weaken the gate.
5. Re-run Python types/units, fresh/current/legacy migration and protected restore
   profiles, real runtime-role/RLS/financial/consent negatives, real worker/broker
   delivery/failure scenarios, hosted OIDC/browser regression and API liveness/
   readiness/dependency-loss behavior. Validate exact Money and source/tenant/
   consent invariants with the existing suites and strict evidence guard. There
   is no schema change or data migration proposed by this base-only adjustment.
6. Review the complete source diff, Docker/image fingerprints, inventory and scan
   receipts against the final revision. Update P0-14 evidence and risk status;
   stop for independent acceptance. Hosted Actions remains separately deferred
   by the maintainer's local-only instruction.

Rollback for these local experiments: revert only the approved Dockerfile pin/
runtime-tooling changes and rebuild the former local artifacts if needed. Preserve failed scan
evidence and keep the task blocked; restoring the former vulnerable base cannot
be treated as a security fix. No database rollback, live image replacement,
deployment markers or service restart is part of this proposal.

## Authorized remediation outcome and next bounded proposal

Sourcead6de6a implemented the approved API trixie transition and web exact-version
Alpine overlay/runtime npm removal. Atd535d34, actual fresh scans using the same
valid Grype DB removed the original Critical matches. Web passed:0 Critical,
0 High,3 Medium,164 inventory components. API failed:0 Critical,82 High,
85 Medium,14 Low,55 Negligible,4 Unknown,2939 components. Both inventories and
runtime sentinels were independently verified. The full scanner wrapper exited1
at API; the separately executed equivalent web command exited0. Tests/builds and
source/artifact binding are recorded in the [report](../implementation/phase-00/reports/P0-14_REPORT.md).
No running image, scan threshold or exception policy changed.

The82 High matches cover24 unique CVEs in Debian packages, all with Grype's
`wont-fix`/empty fix-version labels. Primary sources must be checked separately:

| Representative remaining match | Installed version | Current primary-source evidence |
|---|---|---|
| OpenSSL CVE-2026-107493 | `3.5.9-1~deb13u1` | [Debian tracker](https://security-tracker.debian.org/tracker/CVE-2026-107493) lists trixie-security `3.5.10-1~deb13u1` fixed (DSA-6682-1), despite this DB's no-version label. This is a real available vendor fix, not an unfixed-all assertion. |
| glibc CVE-2026-84243 | `2.41-12+deb13u5` | [Debian tracker](https://security-tracker.debian.org/tracker/CVE-2026-84243) still lists trixie vulnerable/no-dsa minor; sid `2.43-8` is fixed. This does not authorize mixing sid libraries into the stable image. |
| SQLite CVE-2026-119373 | `3.46.1-7+deb13u2` | [Debian tracker](https://security-tracker.debian.org/tracker/CVE-2026-119373) lists trixie vulnerable/no-dsa minor and forky/sid `3.54.1-2` fixed; upstream fix starts3.54.0. Runtime exploitability was not assessed. |

The fresh DB's valid status does not guarantee that it already reflects every
current vendor advisory. Neither `wont-fix`, minor/no-dsa, unavailable stable fix,
non-root runtime nor a green functional suite resolves this configured gate.
All other remaining CVEs still require individual vendor/applicability assessment.

Concrete smallest follow-up to review: retain Python3.12.16/trixie and application
locks; verify signed Debian-security Release/Packages and exact artifacts, then
update **only** the three installed OpenSSL packages together in the common API
builder/runtime baseline. The official
[amd64 security index](https://deb.debian.org/debian-security/dists/trixie-security/main/binary-amd64/Packages.xz)
(observed SHA256 `5930bc7221d4a57f1d8715a8d2cd2c30037246fdfacea5f693c4e043190e035b`)
lists these package identities under
`https://deb.debian.org/debian-security/pool/updates/main/o/openssl/`:

| Exact proposed artifact | SHA256 from the official Packages index |
|---|---|
| `libssl3t64_3.5.10-1~deb13u1_amd64.deb` | `0637cf06d62cb22ef7b285b2e9b43a2ad6c27efcd6cc477e4b17115ded573031` |
| `openssl_3.5.10-1~deb13u1_amd64.deb` | `e525d011b6f9911b831260b9204e421c0fc1c3bf007b0070d4928ee7f7f4b890` |
| `openssl-provider-legacy_3.5.10-1~deb13u1_amd64.deb` | `15c713d20c7a6793d71cd1fc701410d4dd263ca4dd993361387dce1d48bb0bda` |

This follow-up is a metadata-only proposal: artifacts/signatures/install/scan
and compatibility are **not verified**, and other architectures need their own
exact artifacts before implementation. It cannot promise to clear all82 matches.
Reconcile all24 CVEs against current vendor records and refreshed scanner data;
repeat native/PG/worker/identity regressions for the actual selected change.
No package, source-built library, new distro family or CVE exception was added
after the failed scan in this run. Further material baseline/exception decisions
retain maintainer review under AGENTS section12 and the approved plan's step4.

Read-only alternative research also found official Python3.12.16-alpine3.24 index
`sha256:c5ba3deef00c7758561a0f03c26f44f10589263d40e732b8748e0d1f38f6dd89`.
Its inspected base still contains old zlib/busybox/OpenSSL and SQLite3.53.4, below
the cited SQLite fix; musl would add another native ABI transition. No build,
installation or clean scan was performed, and this is not a verified escape from
the blocker. Keep P0-14 **blocked**, submit partial improvements for review and
preserve all evidence while the next security remedy is decided.

## Subsequent authorized stable-security run — 2026-12-04

The maintainer requested remediation of the remaining P0-14 blockers. The
previous outcome/proposal above is historical, not a claim that the new run lacks
authorization. Source14e4e5e adds exact normal-APT OpenSSL3.5.10-1~deb13u1 updates
to the common builder/runtime base. Its first actual amd64 build exited0 and APT
reported3 upgraded/0 new/0 removed. Native/TLS, regressions and fresh unchanged
scans are still required; no new passing-security result is claimed here.

The [complete24-CVE reconciliation](P0-14_API_CVE_RECONCILIATION.md) records primary
vendor findings, authenticated indexes across eight original platforms and actual
old-runtime file/build observations. The nine OpenSSL CVEs have vendor fixes;
the remaining15 currently have no fixed stable packages. These observations do
not authorize VEX, severity changes or suppression. Actual new results belong in
the [implementation report](../implementation/phase-00/reports/P0-14_REPORT.md).
