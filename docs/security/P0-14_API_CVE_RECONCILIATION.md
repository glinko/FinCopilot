# P0-14 API CVE reconciliation

Current checkpoint —2026-12-05: the maintainer separately authorized Debian
security updates and system-linked Psycopg, with local verification and unchanged
scanner thresholds. The new candidate has0 Critical/61 High (17 CVEs), including
two newly catalogued transitive advisories. See the dated follow-up below. The
earlier24-CVE/82-match assessment is preserved as historical evidence.

The subsequent [17-CVE applicability audit](P0-14_CVE_APPLICABILITY_AUDIT.md)
is delivered for review against the exact same image and raw scan:802 ELF files,
package/module/plugin checks and official source evidence. Four component-absence
candidates, one platform candidate, one path candidate, five configuration
mitigations and six unresolved items account for all17 CVEs/61 matches. These are
review proposals, not approved dispositions. No VEX/ignore/filter was added;
High gate and P0-14 blocked state remain unchanged.

Assessment date:2026-12-04. Status: **research and bounded remediation proposal;
not an approved VEX, vulnerability exception or passing security check**.
The coordinating agent owns the Dockerfile, implementation report and final
validation. This document does not accept P0-14 or authorize deployment/Actions.

## Observed scan and scope

The protected scan `/srv/fincopilot/deployment-records/p014-remediation-scans-d535d34/api.json`
contains82 High package/advisory matches,24 unique CVEs and zero Critical matches.
Each remaining High match reports `wont-fix` with an empty fix-version list in
that Grype database snapshot. That does not prove upstream/vendor fixes do not
exist. The original three Critical matches were addressed by the earlier base
change; these remaining matches still require assessment and validation.

Read-only package/file probes used the exact local candidate image
`sha256:efb030235545c2383373d35de9bf3ce75a3505b0edcda26e15d1301d461e6e73`.
The inspected runtime is Python3.12.16 on Debian trixie. No customer records,
provider credentials or live application data were accessed.

## All24 CVEs, grouped by source package

The linked Debian records were fetched individually during this assessment.
`No stable fix found` means no fix in the inspected trixie tracker/security/
updates/backports metadata, not that the vulnerability is harmless or impossible
to fix. Unstable/forky versions below are research references, not approved
package sources. Do not mix those distributions into this runtime.

| Source / observed binary version | CVEs, primary Debian records | Fixed version / current stable finding |
|---|---|---|
| OpenSSL: `libssl3t64`, `openssl`, `openssl-provider-legacy` `3.5.9-1~deb13u1` | [CVE-2026-107493](https://security-tracker.debian.org/tracker/CVE-2026-107493), [107494](https://security-tracker.debian.org/tracker/CVE-2026-107494), [107496](https://security-tracker.debian.org/tracker/CVE-2026-107496), [121482](https://security-tracker.debian.org/tracker/CVE-2026-121482), [124709](https://security-tracker.debian.org/tracker/CVE-2026-124709), [84786](https://security-tracker.debian.org/tracker/CVE-2026-84786), [88823](https://security-tracker.debian.org/tracker/CVE-2026-88823), [95691](https://security-tracker.debian.org/tracker/CVE-2026-95691), [95692](https://security-tracker.debian.org/tracker/CVE-2026-95692) | All nine are fixed by official trixie-security `3.5.10-1~deb13u1` (DSA-6682-1). This group accounts for27 original matches. Exact packages are available for all eight base-image platforms below. |
| glibc: `libc6`, `libc-bin` `2.41-12+deb13u5` | [CVE-2026-84243](https://security-tracker.debian.org/tracker/CVE-2026-84243) | Trixie remains vulnerable/no-dsa. Debian sid fixed at `2.43-8`; no stable fix found. |
| SQLite: `libsqlite3-0` `3.46.1-7+deb13u2` | [CVE-2026-119373](https://security-tracker.debian.org/tracker/CVE-2026-119373), [119374](https://security-tracker.debian.org/tracker/CVE-2026-119374), [119379](https://security-tracker.debian.org/tracker/CVE-2026-119379) | Trixie vulnerable/no-dsa; upstream fixes in3.54.0, Debian unstable fix `3.54.1-1` (current forky/sid `3.54.1-2`). No stable fix found. |
| util-linux source: observed binaries `2.41.5-0+deb13u1`; `bsdutils` has epoch1; `login` reports `1:4.16.0-2+really2.41.5-0+deb13u1` | [CVE-2026-76642](https://security-tracker.debian.org/tracker/CVE-2026-76642), [78408](https://security-tracker.debian.org/tracker/CVE-2026-78408), [78409](https://security-tracker.debian.org/tracker/CVE-2026-78409), [78410](https://security-tracker.debian.org/tracker/CVE-2026-78410) | Trixie vulnerable/no-dsa. Debian unstable records fixes at `2.42.3-1` for76642/78409/78410, `2.42.4-1` for78408. Current forky/sid2.42.4-1 fixed for all four. No stable fix found. |
| GCC14: `gcc-14-base`, `libgcc-s1`, `libstdc++6` `14.2.0-19` | [CVE-2026-102010](https://security-tracker.debian.org/tracker/CVE-2026-102010), [95619](https://security-tracker.debian.org/tracker/CVE-2026-95619) | Trixie vulnerable/no-dsa; Debian gcc-14 unstable fix `14.4.0-3` (current forky14.4.0-4/sid14.4.0-6). Binary/build-specific evidence below requires review; no stable fix found. |
| ACL: `libacl1` `2.3.2-2+b1` | [CVE-2026-54369](https://security-tracker.debian.org/tracker/CVE-2026-54369), [54370](https://security-tracker.debian.org/tracker/CVE-2026-54370) | Trixie source2.3.2-2 vulnerable/no-dsa. Upstream2.4.0 / Debian `2.4.0-1` fixed. Tracker says the new `acl_*_at()` ABI and traversal rewrite are not individually backportable; point-release work is pending. No stable fix found. |
| ncurses: `libncursesw6`, `libtinfo6`, `ncurses-base`, `ncurses-bin` `6.5+20250216-2` | [CVE-2025-69720](https://security-tracker.debian.org/tracker/CVE-2025-69720) | Trixie vulnerable/no-dsa. Upstream infocmp fix6.5-20251213; Debian unstable fix `6.6+20251231-1`, current forky/sid6.6+20260608-2. No stable fix found. |
| Perl: `perl-base` `5.40.1-6+deb13u1` | [CVE-2026-82560](https://security-tracker.debian.org/tracker/CVE-2026-82560), [9538](https://security-tracker.debian.org/tracker/CVE-2026-9538) |82560: Pod::Text/podlators fixed upstream6.1.1; Debian perl/podlators remains unfixed, trixie no-dsa.9538: Archive::Tar fixed upstream3.10; Debian perl unstable fix5.42.3-1, trixie postponed pending upstream regressions. Module/binary-package applicability needs separate review below. |

## Signed stable/security/backports index evidence

Official `InRelease` files and their referenced compressed `Packages.xz` files
were checked without installing or updating any package. Existing Linux
`gpg`/`gpgv` were used with anonymous memory file descriptors, explicit public
keyrings and a nonexistent homedir; no persistent key import or APT state change
occurred. Public archive/security/release keys for Debian12/13 came from
`https://ftp-master.debian.org/keys/`; expected fingerprints were checked against
the [Debian FTP team's published keys](https://ftp-master.debian.org/keys.html).
This is a public HTTPS/fingerprint bootstrap, not an independently provisioned
offline trust root. Normal APT trusted-key verification remains mandatory in
the actual build.

All final `gpgv` invocations exited0. At least one valid signature per file was
anchored in the published Debian13 key: security primary fingerprint
`5E04A1E3223A19A20706E20F9904613D4CCE68C6`, archive primary fingerprint
`04B54C3CDCA79751B16BC6B5225629DF75B188BD`. Files are also signed with Debian12
keys; an initial run containing only Debian13 keys exited2 for the missing
additional signer and was not counted as passing. Loading the published12/13
keys allowed all signatures to verify. Each package index's SHA-256 and byte
length matched its verified InRelease SHA256 entry.

| Official suite | InRelease SHA-256 | amd64 Packages.xz SHA-256 | Finding |
|---|---|---|---|
| [trixie main](https://deb.debian.org/debian/dists/trixie/InRelease) | `bfacad4ca61899ce20d4a0d439f29339f66541561b67506364efb88e27dee870` | `be3d7d96a040eda0505c1808cccc67f183bbc05dff0842c50f88e6c396557412` | Follow-up checked all87 Debian components from the old complete CycloneDX inventory: every installed version exactly matches stable main. No additional stable-main libc/SQLite/GCC/etc. fix was missed. |
| [trixie-security](https://deb.debian.org/debian-security/dists/trixie-security/InRelease) | `d1facb0ad17d0c7a79f75a9a8f17409b40f21fee89896e12d431191121430e5d` | `5930bc7221d4a57f1d8715a8d2cd2c30037246fdfacea5f693c4e043190e035b` | OpenSSL3.5.10 available; util-linux remains2.41.5-0+deb13u1. Other assessed source families have no replacement in this index. |
| [trixie-updates](https://deb.debian.org/debian/dists/trixie-updates/InRelease) | `5d3d6c3e755260a12e8035f336603cbe4ace399f7bb3f7ce6d3abd6bd8ebce1d` | `eea860c5dea11680e64299adb2736c2367c4235763a66f2b70ca61ce1b51978a` | No assessed target binary packages present. |
| [trixie-backports](https://deb.debian.org/debian/dists/trixie-backports/InRelease) | `b086ea15093cd9b5ce7fe25baa4d83957860cc9d7d37efd4dfde2a2c9c756700` | `d198eabab588601fc5dbde478b91add32b0de1c948973fc9c3ad38a51e447327` | No assessed target binary packages present. |

Security metadata Date2026-12-04T18:24:09Z, Valid-Until2026-12-11T18:24:09Z;
updates/backports Date2026-12-04T20:14:27Z, valid until the same time on11December.
These are time-bounded observations; do not disable repository freshness checks
to reuse them after expiration.

The stable-main follow-up also used memory-only `gpgv` and exited0, validating
the published Debian13 archive key above and stable release key fingerprint
`41587F7DB8C774BCCF131416762F67A0B2C39DE4`. The signed main InRelease is dated
2026-11-21T09:15:44Z and contains no `Valid-Until` field. Its amd64 package
index is9,679,304 bytes; SHA-256 and size matched the signed entry. Comparing
only `api.json` findings would cover42 Debian packages and miss unflagged/lower
severity components; the actual complete comparison used all87 Debian purls in
`api-inventory.json` from the same protected scan directory.

### Explanation of the three additional packages not upgraded

After the coordinator's named OpenSSL installation, APT reported three packages
not upgraded. The all87-package comparison against signed main, security,
updates and backports identifies exactly six newer available versions: the
three selected OpenSSL binaries and these three additional security updates.
They are separate from the24 unique High CVEs reconciled above:

| Package | Old candidate version | Official trixie-security version | Old scan severity / primary vendor record |
|---|---|---|---|
| libzstd1 | `1.5.7+dfsg-1` | `1.5.7+dfsg-1+deb13u1` | Low [CVE-2026-124851](https://security-tracker.debian.org/tracker/CVE-2026-124851); [libzstd source/DSA-6657-1](https://security-tracker.debian.org/tracker/source-package/libzstd). |
| login.defs | `1:4.17.4-2` | `1:4.17.4-2+deb13u1` | Medium [CVE-2026-135901](https://security-tracker.debian.org/tracker/CVE-2026-135901); [shadow source/DSA-6661-1](https://security-tracker.debian.org/tracker/source-package/shadow). |
| passwd | `1:4.17.4-2` | `1:4.17.4-2+deb13u1` | Same shadow security update. |

The signed amd64 index records artifact SHA-256 values, respectively
`23a6f8a774d5dceda5f759b4ecdcdd652dfbefbf8271912e6a7ab0ee3250dc75`,
`5573474d7bdfab60b27abdb6cbd5c5d4bf898e86d17fd8956eed6a4ebf1a4246`,
and `e7f364ab275542ba9cfdf0c6bec9276fbac3ef6fe27d3a65674bd29ba3d32096`.
These are genuine vendor security updates, not a hidden stable glibc/SQLite fix
or an explanation for the remaining High gate. The bounded named OpenSSL
transaction intentionally does not perform a general upgrade. No additional
package was installed by this read-only follow-up. The coordinating agent
explicitly deferred these three lower-severity upgrades from the current High
remediation recipe. Owner: P0-14 maintainer/base-image maintenance. Revisit at
the next bounded base refresh, or immediately if a new assessment raises their
severity/reachability. A future named update requires actual build/inventory and
regression evidence. This recorded deferral is not acceptance of P0-14 and does
not address or waive any of the15 non-OpenSSL High CVEs.

### OpenSSL availability on every original base platform

The existing pinned Python OCI index
`sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`
was downloaded and its body SHA-256 verified. Its eight Linux variants agree
with the [official Python declaration](https://github.com/docker-library/official-images/blob/master/library/python)
and [source revision3d7e955](https://github.com/docker-library/python/tree/3d7e95597e56a415d9e4abc0f15877e005d2cb2e/3.12/slim-trixie).
All three exact OpenSSL binary packages, `3.5.10-1~deb13u1`, occur in each
architecture's official security index. All eight index hashes/sizes match the
same signature-verified security InRelease above.

| OCI platform | Debian architecture | Packages.xz bytes | SHA-256 |
|---|---|---:|---|
| linux/amd64 | amd64 |314880| `5930bc7221d4a57f1d8715a8d2cd2c30037246fdfacea5f693c4e043190e035b` |
| linux/arm/v5 | armel |266948| `1f2281f16f09958352fb1c552f066bcb46ac11842aca65ce02b10d398ed13f1f` |
| linux/arm/v7 | armhf |274868| `be225ee53a7bdc81b8eebd1ae1058343bea4936da34805f7a937b9a4a7f8c8d7` |
| linux/arm64/v8 | arm64 |316316| `99ee7e704041fdda39261c15c0f6ec9270a7f18bb3dd093dd52ffa96be7a77c6` |
| linux/386 | i386 |262504| `d12e555405f6dbef40bdfc057e769738a2504db64298811063dd17c98bcedbc5` |
| linux/ppc64le | ppc64el |301416| `3fab5fa5e04161501d770ad8f653c3638732374018a5fc4bdf9e378590fa5dbc` |
| linux/riscv64 | riscv64 |299988| `73238b75151c24dcbf79920d7eb4a36e13d8f2aa26cbcec7beb71ec907fa4cc8` |
| linux/s390x | s390x |278544| `df19c7169a82c58423c216500f34fa5c1320fe884ac8347ae6d5d92403d555b2` |

Index URLs follow `https://deb.debian.org/debian-security/dists/trixie-security/main/binary-<architecture>/Packages.xz`.
This proves package availability, not successful non-amd64 builds, wheel
installation or application behavior. No broader platform-support claim is made.

For the actual amd64 artifact identity comparison, the signed package index lists:

| Package3.5.10-1~deb13u1 | Artifact SHA-256 |
|---|---|
| libssl3t64 | `0637cf06d62cb22ef7b285b2e9b43a2ad6c27efcd6cc477e4b17115ded573031` |
| openssl | `e525d011b6f9911b831260b9204e421c0fc1c3bf007b0070d4928ee7f7f4b890` |
| openssl-provider-legacy | `15c713d20c7a6793d71cd1fc701410d4dd263ca4dd993361387dce1d48bb0bda` |

### Smallest available package remedy

Keep both stages on the exact accepted Python3.12.16 trixie digest and use a
shared patched base. The coordinating agent selected normal signed APT with
only these named, exact-version upgrades:

```sh
apt-get update \
 && apt-get install --yes --no-install-recommends --only-upgrade \
      libssl3t64=3.5.10-1~deb13u1 \
      openssl=3.5.10-1~deb13u1 \
      openssl-provider-legacy=3.5.10-1~deb13u1 \
 && rm -rf /var/lib/apt/lists/*
```

Do not change trusted repositories, bypass signatures, use floating upgrades,
reduce architectures or change Python/application versions. Inspect the actual
APT transaction to ensure no unrelated package changed. The three packages'
declared dependency requirements are compatible with the observed installed
glibc/zlib/zstd stack; actual resolution, image inventory, linked-library probes,
unchanged Grype policy and application regressions remain mandatory evidence.
The snapshot may have stale advisory status; only a real new scan can establish
the resulting match count. This proposal does not guarantee that27 matches
disappear or that the remaining55 matches pass.

No complete stable-package-only remedy for the other15 CVEs was found in the
inspected sources. Mixing sid libraries, silently maintaining custom glibc/ACL
backports or marking unknown applicability as unaffected would introduce a new
maintenance/security decision. These are not implemented alternatives.

## Binary/build applicability evidence and limits

These observations refine research; none is an approved scanner exclusion.
The actual runtime probe exited0, ran as the existing image user with
`--rm --network none --memory 160m --cpus 0.3 --read-only --cap-drop ALL
--security-opt no-new-privileges`, and performed only package queries, file reads
and ELF metadata parsing. No exploit proof of concept was run.

- **Perl82560/9538:** `dpkg-query` confirmed installed perl-base5.40.1-6+deb13u1
  and absent `perl-modules-5.40`. The installed perl-base file list contains no
  `Pod/` or `Archive/` paths; standard `/usr/share/perl*` and `/usr/lib/*/perl*`
  module globs found neither `Pod/Text.pm` nor `Archive/Tar.pm`. Independent
  in-memory inspection of the exact official
  [perl-base deb](https://deb.debian.org/debian/pool/main/p/perl/perl-base_5.40.1-6+deb13u1_amd64.deb),
  downloaded SHA-256 `b795464137a0f4d443fc9284f4b93e883fb83883cb533adf300ac660807a352a`,
  also found no Pod/Archive members. This supports a source-package versus
  binary-package mismatch hypothesis. It does not prove absence of every
  possible external module copy or establish the application's entire Perl
  search path. Upstream fixes: [Pod::Text](https://github.com/rra/podlators/commit/70510174f69eb54aa6d617bde4e1402cd9b7c61f),
  [Archive::Tar](https://github.com/jib/archive-tar-new/commit/f9af01426038e29d9578825a0cd3626946ab08c7).
- **GCC95619:** the [upstream gcc14 fix](https://github.com/gcc-mirror/gcc/commit/200183d4ab5d57575f3dfebc6af3baf649910b9e)
  states the POSIX allocation implementation is unaffected. The exact Debian
  [libstdc++-14-dev14.2.0-19 amd64 deb](https://deb.debian.org/debian/pool/main/g/gcc-14/libstdc++-14-dev_14.2.0-19_amd64.deb)
  (downloaded SHA-256 `4b962fac5f1af0bd8b1b3f97e0f47b9d8e9a79e88802143f00ebfbd78ad87a7b`)
  has `_GLIBCXX_HAVE_POSIX_MEMALIGN=1` in its architecture-specific c++config.h.
  Actual runtime libstdc++.so.6 has SHA-256
  `972bb2a18b71140dab0240f8a1f68ab3fb1d56bcd4c4f824a91b70888faf5a00`;
  its ELF dynamic symbols import `posix_memalign` and define aligned operator
  new. These facts support platform-specific non-applicability research, but
  this probe did not disassemble the allocation call path or test all platforms.
- **GCC102010:** the [upstream fix](https://github.com/gcc-mirror/gcc/commit/aaa8351f4d2e636f9680a1f0a8ebc2f0a60611e6)
  concerns the PBDS binary-heap `erase_if` template. Its development header is
  absent from the candidate. Header absence does not prove native extensions
  were never compiled with affected template code; do not mark all binaries
  unaffected from that fact alone.
- **ncurses69720:** upstream identifies infocmp's string analysis. The actual
  runtime contains `/usr/bin/infocmp`; a claim that the affected tool is absent
  is false. The source-family match on every ncurses binary still needs review.
- **util-linux:** `/usr/bin/nsenter` and `/usr/bin/mount` are present. Upstream
  advisories identify privileged mount hooks, namespace/cgroup handling and
  restricted bind mounts: [76642](https://github.com/util-linux/util-linux/security/advisories/GHSA-m25x-3hj9-m26f),
  [78408](https://github.com/util-linux/util-linux/security/advisories/GHSA-55fx-f4gg-cfhj),
  [78409](https://github.com/util-linux/util-linux/security/advisories/GHSA-8f2p-47x3-43mv),
  [78410](https://github.com/util-linux/util-linux/security/advisories/GHSA-rh77-686x-2f2m).
  The78409 upstream affected range starts2.42 while Debian labels its trixie
  source2.41.5 vulnerable; this discrepancy needs source/backport verification.
  Non-root execution alone is not proof that all required privileged paths are
  impossible. No SUID/capability or kernel-specific exception was approved.
- **glibc/SQLite/ACL:** the tracker descriptions require particular locale,
  database-feature or privileged-filesystem paths. This assessment has not
  demonstrated or excluded those paths in all workers/extensions/runtime
  environments. PostgreSQL usage does not remove the installed SQLite library;
  generic sandbox/runtime mitigations do not establish fixed source code.

## Handoff and next evidence

The coordinating agent must record the actual pinned APT transaction, changed
package identities, runtime dependency inventory, fresh scanner database and
full unfiltered scan results against the new image revision. Preserve prior
evidence, including real failed checks. Keep mandatory security and financial
regressions and independent review. No CVE ignore, severity override, VEX file,
scanner filter or weakened threshold was created by this research. Remaining
unresolved High/Critical matches continue to block the configured security gate.

## Debian/system-linked candidate — 2026-12-05

Implementation source `be0e066d38a55cf1c56ffc7209cf90949a9b82f5` on
`codex/p0-14-security`; no deployment, VEX or scanner exception. Debian remains
the same pinned Python3.12.16 slim-trixie base. Normal signed APT metadata showed
exactly six installed-package upgrades: the three OpenSSL binaries above,
libzstd1=1.5.7+dfsg-1+deb13u1 and login.defs/passwd=1:4.17.4-2+deb13u1. The
previously deferred lower-severity package updates are now implemented in this
candidate. Debian libpq5=17.12-0+deb13u1 and its normal dependency closure are
installed in runtime; compiler/libc/libpq headers remain builder-only.

The final scanned API image has97 installed Debian packages, all selected versions
verified, clean dpkg audit and no pending installed-package upgrade after a fresh
signed APT refresh. No gcc, libc6-dev, libpq-dev, make or build-essential package
is installed in runtime. This proves package currency for the inspected metadata,
not absence of CVEs for which stable has no fix.

Psycopg core stays3.3.9; only psycopg-c3.3.9 is added to the lock. All69 preexisting
locked package versions remain unchanged. Runtime/test select C-only groups and
force `PSYCOPG_IMPL=c`; operator default dev/host-CI still selects the separate
binary profile. The actual final native check verifies Debian-owned loaded
libpq17.12 and libssl/libcrypto3.5.10, absent binary wheel/private libraries,
122 required native closures plus the same one explicitly unavailable upstream
Tk module. Real Python and libpq TLS1.2/1.3 and both CA/hostname negatives pass.
No globally fixed host/dev binary or production-readiness claim is made.

### Fresh scan and comparison limits

Grype0.122.1, unchanged `--fail-on high`, active DBv6.1.10 built
2026-12-05T06:20:24Z, archive checksum
`78c1b988c512d760d6145213c05c28da0d95dca1c90db157dba3991354b56ea8`.
API:0 Critical/61 High/79 Medium/13 Low/74 Negligible,17 unique High CVEs;
2981 inventory components, required C-driver sentinel present, binary absent.
All report ignoredMatches arrays are empty. API Grype exits2; full stage exits1.
Web independently passes0 Critical/High,3 Medium,164 components. Frozen operator
Python metadata has0 matches,234 components covering all65 installed pairs;
that result does not clear the operator binary wheel's native-library concern.

The prior82 High consisted of27 OpenSSL and55 other matches. The fresh DB no
longer flags the already-patched system OpenSSL: its version was3.5.10 even in
the old scan, so this27-match disappearance is advisory-data reconciliation,
not27 newly fixed application flaws. The C-driver change separately removes the
old private Psycopg OpenSSL3.5.9, which the old OS-package count did not measure.
The55 non-OpenSSL matches remain; six new matches produce61, not55. Neither the
old conditional baseline acceptance nor the raw-count reduction accepts them.

### Two new transitive advisories — unresolved, no suppression

| Advisory | Actual packages / matches | Primary status and bounded evidence |
|---|---|---|
| [CVE-2026-107161](https://security-tracker.debian.org/tracker/CVE-2026-107161) | libsasl2-2 and libsasl2-modules-db2.1.28+dfsg1-9;2 matches | Debian trixie no-dsa, point-release fix planned. Advisory concerns DIGEST-MD5 challenge processing. Read-only image probe finds libsasl2-modules not installed, only sasldb plugins and no digestmd5 files under /usr or /opt. This supports binary-package/code-applicability research; it is not an accepted not-affected statement. |
| [CVE-2026-107778](https://security-tracker.debian.org/tracker/CVE-2026-107778) | libgssapi-krb5-2, libk5crypto3, libkrb5-3 and libkrb5support0 at1.21.3-5+deb13u2;4 matches | Debian trixie no-dsa, minor; unstable fix1.22.3-1. Advisory concerns authenticated clients crashing GSS acceptor services. libpq binary contains the initiator gss_init_sec_context symbol string and not gss_accept_sec_context. This limited observation does not prove every application/dependency path unreachable. |

These packages are part of Debian libpq's normal dependency closure. Fresh signed
APT reports no available installed-package upgrade; no sid/bookworm library was
mixed into trixie. Owner: maintainer/P0-14 security. Review full binary/source
applicability, affected paths and official point-release/backport availability
before accepting the new candidate. No new CVE inherits the old exception.

Protected evidence: `p014-debian-{package-proof,new-advisory-probe}.json`,
`p014-debian-{native,build,receipts,db-status,scans,web-scan}.log` and six raw
JSON/CDX files in `p014-debian-scans-be0e066/`, under deployment records.
Final API image2854149e… has all8 rootfs layers exactly equal to its scanner
target; web3c1bbddf… matches all9. Archive config IDs are separate from Docker
OCI IDs. The report contains full identities and regression evidence. Remaining
High findings and the separately known hosted preview defect still block full
P0-14 completion; this authorized security change is submitted for review.
