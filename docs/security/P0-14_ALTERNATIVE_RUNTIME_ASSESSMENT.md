# P0-14 alternative API runtime assessment

Assessment date:2026-12-04. **Read-only feasibility research; no implementation,
approval, passing scan or deployment.** The current trixie candidate and lockfiles
are unchanged by this assessment. This evaluates one public Wolfi-based option
for a material maintainer decision; it does not authorize changing base families,
platform support or the Psycopg installation contract.

## Maintainer disposition — 2026-12-05

**DEC-P014-01 declined.** The maintainer elected to retain the current platform
and conditionally accept the disclosed Phase0 synthetic-only risk. No Wolfi or
Psycopg C experiment is authorized. The research below is preserved as historical
evidence. Return through [FOLLOWUP-P014-01](../implementation/phase-00/P0-14_CONDITIONAL_ACCEPTANCE.md)
before closure/expanded use; no clean scan or deployment is inferred.

## Result and decision boundary

Subsequent decision,2026-12-05: the maintainer separately authorized the C-driver
installation strategy **on the existing Debian base**, plus available security
updates and local verification. Wolfi/base-platform changes remain declined.
The original combined experiment and its pending-approval wording below are
historical, not a current prohibition on the separately authorized Debian C
candidate. See the [new evidence and remaining blockers](P0-14_API_CVE_RECONCILIATION.md).

A concrete public candidate exists with exact Python3.12.16 and system libpq18.7
packages. Its newer OS versions plausibly address the old Debian source-family
findings. However, a **verified safe full candidate has not been established**:
no dependency solve, normal APK-signature installation, container build, linked
library test, complete inventory, Grype database coverage check or application
regression was run. Metadata-only absence of advisories is not a clean scan.

This option would reduce the published base platforms from eight to two and
replace Debian's glibc2.41/OpenSSL3 with Wolfi's glibc2.44/OpenSSL4. A separate
proposed security strategy is replacing `psycopg[binary]` with a reviewed
system-library installation such as exact `psycopg[c]==3.3.9`: the coordinator's
actual current3.3.9 wheel inspection found bundled OpenSSL3.5.9, with no verified
official compatible replacement wheel providing the required fix. Changing the
distribution alone does not replace that vendored library. Wolfi/glibc does not
intrinsically require the C profile, and no binary-wheel incompatibility with
Wolfi was demonstrated. The base/platform change and proposed client-library
profile are distinct material decisions requiring explicit review before
implementation. No VEX, CVE ignore, severity override or scanner relaxation is
proposed.

## Immutable public base actually inspected

Anonymous read-only registry HTTPS resolved
`cgr.dev/chainguard/wolfi-base:latest` to this index:

```text
cgr.dev/chainguard/wolfi-base@sha256:2e22ccbdda930c47e6b315a6a41a7480c595fc0a0ddfadda0fad58b1edb86e54
```

Index response digest matched its body SHA-256. The image is dated
2026-12-03T13:06:31Z. Its only Linux platforms are:

| Platform | Immutable manifest |
|---|---|
| linux/amd64 | `sha256:808baa7a83b58115758cf37dcc7ccd254fe8488e1eb437fac2c5f91f97a085c3` |
| linux/arm64 | `sha256:5083c43c8f11eb95d452a2345fb532050a605765a0bd299b72ca120bf9805409` |

The amd64 manifest, configuration
`sha256:e74b71fc6e68eadad59b9813f7bafc0c4c115e512cb0db2c3c67c3220e3b6e53`
and its small compressed layers were downloaded in memory and SHA-256 checked.
Actual layer files identify `ID=wolfi`, default user0, shell command `/bin/sh -l`,
and **APK repository `https://apk.cgr.dev/chainguard`**. Do not assume the older
`packages.wolfi.dev/os` repository is configured, and do not mix Alpine or Debian
packages into this image. The image's pinned APK world includes
glibc-2.44/loader/locale2.44-r31, libgcc16.2.0-r5, OpenSSL4.0.4-r0 libraries,
busybox1.38.0-r4 and zlib1.4-r0. These are actual base metadata, not a claim that
all application dependencies are already present or fixed.

The registry required only an anonymous public pull token; no account sign-in,
organization access, paid image, commercial agreement or license action was
performed. OCI body hashes establish content identity. Image keyless provenance
and APK signatures were not independently verified during this inspection; those
remain required checks for an actual build. The image points to the
[maintainer's source repository](https://github.com/chainguard-images/images/tree/main/images/wolfi-base).

## Exact public package availability

The configured public Chainguard APK repository returned these indexes:

| Architecture | Compressed bytes | APKINDEX.tar.gz SHA-256 |
|---|---:|---|
| x86_64 |7900221| `f4330b8b9d8e4901e2e38adf51166ab64a7b15576d106a72de01b14abcd8e9f8` |
| aarch64 |7893423| `498c187d9265bfb37c06bc8b1bbf3530867c85ce7416bd1f0187ca91c7222152` |

URLs are `https://apk.cgr.dev/chainguard/<architecture>/APKINDEX.tar.gz`.
The independent public Wolfi x86_64 index at
`https://packages.wolfi.dev/os/x86_64/APKINDEX.tar.gz` had SHA-256
`8abc7db26ff710913ac835bd41798e9f04b01273ed7f02f13afa0a54b51c6d16`.
The configured repository is the relevant candidate source. Its observed package
set includes:

| Package family | Exact candidate available | Assessment |
|---|---|---|
| Python interpreter/base/development packages | `3.12.16-r3` | Exact upstream patch version is retained. A newer `3.12.16_git20261116-r0` also exists; do not select it silently. Both architectures contain the exact-r3 packages. |
| System client library | `libpq-18=18.7-r2` | Both architectures available; dependencies use OpenSSL4 sonames.18.6-r0/r1 are also retained but use OpenSSL3. |
| libc | `glibc-2.44=2.44-r31` | Public security feed records CVE-2026-84243 fixed at2.44-r16, below this candidate. |
| SQLite library | `sqlite-libs=3.54.1-r1` | Newer than upstream3.54.0 fixes for the old three SQLite CVEs. CLI-specific new High issue is separated below. |
| util-linux libraries/tools | `2.42.4-r4` | Version includes the upstream fix releases cited in the Debian reconciliation. Install only necessary libraries in runtime, not the entire tools collection. |
| ACL | `libacl1/acl=2.4.0-r6` | New ABI/version family identified by upstream as fixing54369/54370. Not established as required by the minimal runtime. |
| ncurses | `6.6_p20251230-r7` | Later than the upstream infocmp patch date20251213; actual runtime/code and advisory mapping still require validation. |
| GCC runtime | `libgcc/libstdc++=16.2.0-r5` | Newer source family, but version numbers and legacy-feed omissions alone do not prove both old GCC CVEs fixed. |
| Perl | `5.44.0-r5` | Feed records82560 fixed at5.44.0-r2; newer Perl version includes the Archive::Tar-era fix. Perl is not indicated by the inspected Python/libpq dependencies and need not be installed merely to match Debian's package list. |

Actual public artifacts were downloaded in memory; `.PKGINFO` name, version,
architecture and dependencies agree with the index:

| Artifact | x86_64 SHA-256 | aarch64 SHA-256 |
|---|---|---|
| python-3.12-3.12.16-r3.apk | `ff3fbd256376dcd8b5f219d67768e291b66e2504bf1bbe6cd585953297642f5e` | `2780a5b747537f4b6ce124608381b8965c71ff748d10ae70b8156eda3e2a0934` |
| python-3.12-base-3.12.16-r3.apk | `eb87d38fd678491ee323be12e85d62b52a051d6816ecc59ecd09b5ddd7d22585` | `4c2e4a8e0064a0c61e443f761c6d5426c4129295842d199fb84db1a637a85bfa` |
| libpq-18-18.7-r2.apk | `49ed71ba33961744b060dda4fd59ed70757ade3b4f1f409ef69cdef2f1f51e23` | `085a378384ec17c68237ab855b81a96b7eb4ea69768a51b24e2b3cb7720375d0` |

Artifact URLs follow `https://apk.cgr.dev/chainguard/<architecture>/<artifact>`.
The exact Python package build commit is
`093a09b24ace42dff695de9e8fc9d21ff7c0683c`; libpq18.7-r2 build commit is
`63efcc9461532853f273d3da5c8449a5c2d6694f`. Python-base contains the SSL and
SQLite CPython extension modules and requires system `libssl.so.4`,
`libcrypto.so.4`, `libsqlite3.so.0`, ncurses and UUID sonames. Libpq18.7-r2
requires OpenSSL4, Kerberos and LDAP libraries. Full transitive closure,
architecture-specific package signatures and solver behavior remain unverified.

## Security-feed coverage and the High/Critical gate

The public legacy feeds were read as a cross-check:
Wolfi `security.json` SHA-256
`80081b803268a083995ab7e9c35a5902154ffdd70576342bf468c7f96b395a50`;
Chainguard `security.json` SHA-256
`8087707ea8a30b63050df74b51991a75bd36ef4e5de17c7798403f61407b33fe`.
They explicitly map the glibc fix above and all nine old OpenSSL CVEs to
OpenSSL4.0.4-r0, but omit many old GCC/SQLite/util-linux/ncurses IDs. Omission
does not establish non-applicability. The vendor now documents
[OSV v2/v3 as the preferred feed](https://github.com/chainguard-dev/vulnerability-scanner-support/blob/main/docs/osv_v3_feed.md)
and [SecDB as deprecated](https://support.chainguard.dev/hc/en-us/articles/53833620384539-Consuming-Chainguard-vulnerability-feeds-OSV-and-OpenVEX).
Discovery used public OSV package queries; the relevant results were then
checked against individual primary `advisories.cgr.dev` records, not inferred
from a zero-result query.

New candidate advisories must be compared with the actual **High/Critical** gate,
not a zero-vulnerability policy:

| Finding | Primary severity/status and component boundary | Consequence |
|---|---|---|
| Python CVE-2026-103995 | [PSF CNA record](https://github.com/CVEProject/cvelistV5/blob/main/cves/2026/103xxx/CVE-2026-103995.json): Low2.0; [primary vendor record](https://advisories.cgr.dev/chainguard/v3/osv/CGA-h3wc-8r2q-59gq.json) marks exact3.12.16-r3 pending_upstream_fix. | Not a High/Critical gate blocker solely on that published severity; still record the issue. |
| Other examined Python advisory aliases | PSF CNA metrics:[116566](https://github.com/CVEProject/cvelistV5/blob/main/cves/2026/116xxx/CVE-2026-116566.json)/[115791](https://github.com/CVEProject/cvelistV5/blob/main/cves/2026/115xxx/CVE-2026-115791.json) Medium5.3,[124249](https://github.com/CVEProject/cvelistV5/blob/main/cves/2026/124xxx/CVE-2026-124249.json)/[115559](https://github.com/CVEProject/cvelistV5/blob/main/cves/2026/115xxx/CVE-2026-115559.json) Medium6.3,[16052](https://github.com/CVEProject/cvelistV5/blob/main/cves/2026/16xxx/CVE-2026-16052.json) Low2.3,[19552](https://github.com/CVEProject/cvelistV5/blob/main/cves/2026/19xxx/CVE-2026-19552.json) None0. Vendor records remain pending_upstream_fix; duplicate architecture/ecosystem records are not separate vulnerabilities. | No High/Critical conclusion from these examined metrics; no claim that all possible interpreter issues were exhaustively excluded. |
| SQLite CVE-2026-119586 | [CNA record](https://github.com/CVEProject/cvelistV5/blob/main/cves/2026/119xxx/CVE-2026-119586.json): High8.5(CVSS4),7.8(CVSS3), CLI `.recover` output command injection. [x86_64 vendor record](https://advisories.cgr.dev/chainguard/v3/osv/CGA-j5rh-j6r4-4cgf.json) and [aarch64 record](https://advisories.cgr.dev/chainguard/v3/osv/CGA-xmmp-2vwg-4g92.json) identify package `sqlite`, pending_upstream_fix, explicitly `applies_to_subpackages:false`. | Blocks a candidate containing the affected CLI absent a reviewed remedy. Python's mandatory dependency is `sqlite-libs`, not that CLI package. This record alone does not establish that the mandatory library is affected. Actual final artifact contents and source/library advisory mapping still must be verified; no ignore is proposed. |
| Perl CVE-2026-15534 | [CVE record](https://github.com/CVEProject/cvelistV5/blob/main/cves/2026/15xxx/CVE-2026-15534.json): no CNA CVSS, CISA ADP Medium5.7; [vendor record](https://advisories.cgr.dev/chainguard/v3/osv/CGA-gfxr-7v4h-3mmr.json) pending_upstream_fix. | Not a High/Critical blocker solely on that supplied metric; Perl is not justified as a runtime dependency by this assessment. |

Grype0.122.1's pinned
[distribution mapping source](https://github.com/anchore/grype/blob/v0.122.1/grype/distro/type.go)
recognizes `wolfi` and `chainguard`. Recognition is necessary but does **not**
prove that the actual database snapshot covers each candidate package,
subpackage or current vendor advisory. A future experiment must prove the
detected distro/package purls, complete nonempty inventory and appropriate
Wolfi/Chainguard vulnerability records/data sources, and investigate feed/version
or subpackage gaps. An unknown/unsupported namespace, stale feed or missed known
High must fail the assessment rather than produce a green claim.

## System-Psycopg feasibility and required future validation

The [Psycopg3.3.9 installation source](https://github.com/psycopg/psycopg/blob/3.3.9/docs/basic/install.rst)
supports a local C implementation linked against system libpq/SSL, requiring a
C compiler, Python headers, client headers and `pg_config`. Exact Python3.12 and
Linux fit its documented general platform range; a custom Wolfi/OpenSSL4 build
has not been shown supported by its actual CI here. Public libpq18.7 is a
concrete system-client candidate; see [PostgreSQL18.7 release notes](https://www.postgresql.org/docs/release/18.7/).
No server upgrade, external database access or PostgreSQL installation occurred.

If separately approved, the bounded experiment would preserve application
versions and reviewed financial/tenant semantics, update the dependency extra
and lockfile transparently, compile the exact C extension in a separate builder,
then retain only required system runtime libraries. It must verify C-extension
selection, build/runtime libpq versions and mapped OpenSSL libraries, absence
of the superseded bundled binary library copy, TLS/error/async/concurrency
behavior and every current PostgreSQL/RLS/worker/browser regression. Other
native wheels may retain their own libraries; each remains in scope for full
inventory and the unchanged scan. Do not merely delete package metadata or
hide vendored libraries to make the scanner quiet.

No Dockerfile, application code, dependency lock or infrastructure setting was
changed. Public metadata receipts are under ignored local
`artifacts/ci-security/p014-alternative-runtime-public-metadata.json`; no secrets
were saved. Owner of the next decision: maintainer/P0-14 coordinator. Until a
material profile change is approved and actual evidence exists, keep the current
implementation and security blocker visible. This research is a concrete option
for review, not a verified full remedy or authorization to proceed.

## DEC-P014-01 — proposed bounded runtime experiment

**Pending maintainer approval; not implemented.** The API's actual native receipt
atb6e9b7c measured system OpenSSL3.5.10 but the existing psycopg3.3.9 binary wheel
still loads its private OpenSSL3.5.9. The current official CP312/glibc/x86_64 wheel
is exactly the locked November12 artifact; the only other CP312 Linux x86_64
artifact is musl-specific, not a compatible replacement. Psycopg3.3.10 is still
unreleased. Sources: [PyPI3.3.9 metadata](https://pypi.org/pypi/psycopg-binary/3.3.9/json),
[official release notes](https://www.psycopg.org/psycopg3/docs/news.html).
System package updates therefore do not clear all OpenSSL copies, independently
of the remaining15 stable-Debian CVEs. No image-wide fixed/not-affected claim is made.

Proposed scope to approve together:

1. Create an **isolated API runtime/test candidate**, on the existing verification
   VM only, using the exact public Wolfi index above and exact Python3.12.16-r3 /
   libpq-18=18.7-r2 package candidates. Verify normal APK signatures and resolve,
   record and pin the actual runtime/build package closure before treating it as
   reproducible. Keep current trixie artifacts/evidence for comparison.
2. Preserve Psycopg core3.3.9; explicitly separate the system-linked C runtime/test
   profile from host development tooling. Proposed API core dependency is
   `psycopg==3.3.9`, with exact `psycopg-c==3.3.9` in the runtime profile. Its official
   sdist SHA256 is
   `591fcbcb40e089235a7f096b9e887e71ccae78fd337aba198d918e33707c5e01`.
   Pin required build tooling/headers/compiler in the builder; keep them out of
   runtime. Regenerate the lock transparently, without unrelated upgrades.
3. Keep Windows/host bootstrap working through a distinct development profile;
   do not silently require a new host compiler/PostgreSQL/MSVC installation.
   The proposed default host/dev group retains its existing binary tooling while
   a separate common checks group supplies test tools to the C-only Docker test
   stage. Runtime/test images must omit `psycopg-binary`, force/verify C selection
   and prove actual libpq/SSL loader provenance. Dev binary3.5.9 remains a known
   separate development-tool limitation pending the vendor release, not a fixed
   runtime component or permission to use customer data in development. If removal
   from all host/dev environments is required, a broader host/CI prerequisite plan
   must be approved separately rather than installed implicitly.
   This development/CI dependency and native-audit coverage gap is **not an
   accepted-risk exception** in this proposal. A zero-match Python metadata audit
   or successful C-runtime image does not resolve it; full P0-14 acceptance must
   assess and resolve that known exposure separately under unchanged gates.
4. Explicitly accept this experiment's platform scope change from eight published
   base variants to **amd64/arm64**. Current available execution evidence can cover
   amd64 only; arm64 remains unverified until actually built/tested. Do not claim
   continued armv5/armv7/i386/ppc64le/riscv64/s390x runtime support.
5. Preserve Node/pnpm/Next, financial/API/tenant/consent semantics, UID/GID10001,
   source facts, existing migrations and read-only synthetic-only boundary. No
   server database upgrade, new provider access, new customer/financial data,
   paid image/registry plan, live rollout, Actions or branch-policy change.

Expected file scope after approval: API Dockerfile/pyproject, workspace dependency
groups and uv.lock, native/CI scan controls for the new actual dependency/distro
contract, bootstrap/demo/CI documentation and the task report. No speculative
domain refactor or Phase1 implementation is authorized by this proposal.

Required success evidence includes trusted artifact identities, exact package/
Python/native capabilities and real TLS, C-only runtime without the old bundled
copy, full fresh/current/recovery/restore/RLS/money/consent/broker/browser suites,
and the **unchanged high/critical scan** with full inventories. Additionally prove
actual Wolfi/Chainguard advisory-feed coverage, using a bounded known-vulnerable
package/SBOM positive control as well as distro/purl/source checks; mere distro-ID
recognition or zero matches is insufficient. Any unsupported feed, unexplained
missing component or new unresolved High/Critical fails the experiment. No VEX,
ignore, severity override or accepted-risk exception is included in this decision.

Approval would authorize implementation/validation of this candidate only. It
would not establish that it passes, accept P0-14, waive any security requirement
or authorize deployment. AGENTS section12 requires review before material
architecture/security/dependency changes; the base vendor/ABI/platform and
installation-profile changes above cross that boundary. Until that decision,
retain the actual current scan failure and stop the affected broader work.
