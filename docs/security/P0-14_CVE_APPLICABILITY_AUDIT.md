# P0-14 — Debian/C CVE applicability audit

Status: **audit delivered for review; no vulnerability disposition approved**.
Full P0-14 remains **blocked**. All61 High matches remain visible and blocking.

## Baseline and bounded plan

Authorized on2026-12-05 by the maintainer's approval to audit all17 High CVEs.
Branch `codex/p0-14-security`, base `a98395a1a2d875a00bb27f1f2329f6dcd909dd00`.
Tracked baseline clean; two unrelated untracked transfer files preserved.
Baseline `python scripts/check_repository.py --syntax`: exit0,480 text files.
P0-14 remains blocked. No implementation, migration, provider, consent, financial
or tenant contract changes are planned.

Frozen API image:
`sha256:2854149ebefcdb6f81264d53880fe270b20a5a356526fa7f5450c4765773626b`.
Raw scan SHA256 `ad4a50a64a74383dbd3dd967fa9b32947834b8a9d4204a3903ea2f67d5433d99`;
Grype0.122.1, DB6.1.10 built2026-12-05T06:20:24Z. Existing scan:0 Critical,
61 High package/advisory matches,17 distinct High CVEs, zero ignored matches.
This audit reuses that scan, checks exact rootfs binding and does not rescan or
claim current feed completeness.

Plan: collect bounded read-only runtime/package/ELF facts from the exact image;
compare official Debian/upstream vulnerability descriptions and source; trace
current application entry points; produce one row per CVE with prerequisites,
evidence limits and recommended next decision. Start with SASL/Kerberos.
Do not execute exploit samples or expose the container to a network.

Documentation impact: create this audit and its reproducible evidence collector;
update the existing reconciliation, P0-14 report, risk register and roadmap with
findings. Preserve historical scan failures and conditional acceptance. No VEX,
filter configuration or task acceptance change. Rollback is removal of these
audit artifacts; runtime and migrations are unchanged. Review must bind any
future disposition to the exact image, package, code path and deployment contract.

## Collected evidence and limits

The final collector ran on the existing isolated dev VM with its common
verification lock. The container used the immutable image ID, UID/GID10001,
network none, read-only rootfs, no host mounts or injected environment, dropped
capabilities, no-new-privileges,256MiB,0.75 CPU and64 PIDs. Exact rootfs equality
with the protected raw scan was verified before execution. No sample exploit,
malformed database, live service request or credential was used.

Receipt: [sanitized evidence](evidence/P0-14_CVE_APPLICABILITY.json).
Full facts remain operator-only at
`/srv/fincopilot/deployment-records/p014-cve-applicability.json`, mode0600 in the
existing0700 directory. SHA256:
`e9bea7a65bf4ced571b0875c5bb42b9fc5424b5fa7884790c9cdac232f40a770`.
Collector SHA256:
`c46bfbaee174d691d4248b68bcc29a01f02ea083b1e3c9fc34efe6ea5405aaf2`.
The collector is a separate audit tool, not part of the scanned image or CI gates.

- 802 regular ELF files under `/usr` and `/opt` parsed; zero read/format errors.
  Dynamic imports/exports and DT_NEEDED are recorded with per-file hashes.
  Symlinks/hard links are deduplicated. This is not a complete call graph:
  statically linked/inlined code, stripped local symbols, dlsym/ctypes, external
  plugins, mounted code and other filesystem roots need separate consideration.
- Cyrus SASL initialization exits0; available client mechanisms: only `EXTERNAL`.
  Only `libsasldb.so*` plugins exist. No digestmd5 file found in the two roots;
  `libsasl2-modules` is absent from the complete installed-package query.
- Both Perl modules are absent from every current `@INC` entry; `perl-base` is
  installed, `perl-modules-5.40` is absent. Other files named Text.pm are Debconf
  modules, not Pod::Text. No custom code, mounts or loader environment was added.
- Only libpq directly needs `libgssapi_krb5.so.2`; libpq imports the initiator
  `gss_init_sec_context`. None of the802 files dynamically imports
  `gss_accept_sec_context`. That acceptor is nevertheless exported by the
  installed GSS library, which imports `krb5_rd_cred`: affected library code has
  not disappeared. libpq→libldap→libsasl2 is also an actual DT_NEEDED chain.
- SQLite3.46.1 is loadable through CPython `_sqlite3`; its in-memory compile-option
  query includes `ENABLE_FTS5`, `ENABLE_SESSION` and `SECURE_DELETE`. The system
  library exports changeset-apply functions. No malformed input was exercised.
- `infocmp`, `mount` and `nsenter` exist. `mount` and `umount` are root-owned4755
  executables. The three ACL CLIs are absent, but cp/install/mv/sed/tar import
  pathname ACL functions. Absence of setfacl does not clear the library CVE.
- Probe: CapEff/CapBnd0, NoNewPrivs1, seccomp mode2; `/etc/fstab` has zero active
  lines. Host kernel6.8.0-151-generic. Selected locale environment: LANG=C.UTF-8,
  LANGUAGE/LC_ALL/LC_MESSAGES unset; Python LC_MESSAGES=C. libpq, libpython and
  numerous CLI tools do import gettext-family functions.

Probe isolation alone does not establish deployment safety. Separately inspected
`compose.yaml` declares API/migrate cap-drop ALL, read-only and inherited
no-new-privileges; the Dockerfile supplies UID10001. Worker declares these
explicitly. `scripts/review-stack.py` derives review services from that Compose
contract, including a writable owned blob store. No effective live environment
was read. Running as root, changing locale/loader settings, mounting host paths,
granting capabilities, adding plugins or upgrading the kernel requires renewed
assessment; none of those are authorized exceptions here.

Current application search covers `apps/api/src` and `packages/financial-domain/src`,
excluding migration history. Database settings restrict the driver to
`postgresql+psycopg`; authentication is OIDC/JWT, not a GSS acceptor. No direct
SQLite/gettext/SASL/Kerberos/ctypes/infocmp consumer was found. The sole subprocess
site in this scope is `portal_scan_worker.py`: a fixed Python module with media
type argument, bytes through stdin and timeout8. Its parser accepts bounded
text/image/PDF inputs, not SQLite databases, tar archives or terminal definitions.
These source observations do not prove transitive code unreachable. Operator
scripts, the default host/dev binary wheel and all other images are separate scope.

## Per-CVE matrix

Labels below are **review proposals**, not VEX statuses and not accepted scanner
exceptions. `absence candidate` concerns the named component; `platform candidate`
needs exact binary branch proof; `path candidate` has a present library with no
observed application entry point; `configuration mitigation` depends on current
runtime constraints; `unresolved` means the present feature/code needs more work.
Counts are source-package-derived scanner matches, not distinct exploits.

| CVE / matches / installed version | Vulnerable operation and attacker prerequisites | Current code/path evidence | Proposed decision and remaining work |
|---|---|---|---|
| [107161](https://security-tracker.debian.org/tracker/CVE-2026-107161),2026 /2; SASL2.1.28+dfsg1-9 | DIGEST-MD5 add_to_challenge undersizes quoted fields; a malicious authentication server supplies a crafted challenge. | No DIGEST plugin or mechanism; only sasldb files and EXTERNAL client mechanism. Exact Debian package install list places libdigestmd5 in absent libsasl2-modules. | **Absence candidate.** Independent image-bound review is justified for both matches. Reopen on plugin/static implementation/loader change; library version alone is still flagged. |
| [107778](https://security-tracker.debian.org/tracker/CVE-2026-107778),2026 /4; four krb5 libraries1.21.3-5+deb13u2 | Authenticated Kerberos client forwards mismatched KRB-CRED arrays to a GSS acceptor; make_cred_list/rd_cred can crash. | Acceptor library code exists; libpq is the sole observed GSS consumer and uses the initiator. No acceptor dynamic import or application GSS server found. | **Path candidate.** Review this client-only use; retain under investigation for indirect/static/plugin paths. Do not call the four libraries fixed or globally unaffected. |
| [82560](https://security-tracker.debian.org/tracker/CVE-2026-82560),2026 /1; perl-base5.40.1-6+deb13u1 | Pod::Text formats attacker-controlled nested POD, exhausting CPU/memory. | Pod/Text.pm absent in every @INC entry; the complete package/module set lacks it. No application POD formatter. | **Absence candidate.** Review binary-package applicability. Reopen for Perl module installation, mounts, PERL5LIB/PERL5OPT or new POD processing. |
| [9538](https://security-tracker.debian.org/tracker/CVE-2026-9538),2026 /1; same perl-base | Archive::Tar reads an attacker-controlled oversized tar entry and allocates its declared size. | Archive/Tar.pm absent in every @INC entry; no application Archive::Tar path. Presence of GNU tar is a different implementation. | **Absence candidate.** Review this module-specific match, never suppress all Perl advisories. Same loader/module reopening conditions. |
| [54370](https://security-tracker.debian.org/tracker/CVE-2026-54370),2026 /1; libacl1=2.3.2-2+b1 | A privileged getfacl/setfacl/chacl traversal races against symlink replacement in an attacker-controlled pathname. | All three named executables are absent; libacl and other pathname consumers remain. | **Absence candidate for the named CLI flow only.** Confirm source/binary split and equivalent copied traversal code before any disposition.54369 below remains a separate issue. |
| [95619](https://security-tracker.debian.org/tracker/CVE-2026-95619),2026 /3; GCC14.2.0-19 family | C++ aligned new rounds huge sizes into a small allocation on particular allocator branches. | Installed libstdc++ exports aligned new and imports posix_memalign, not aligned_alloc. Upstream says the POSIX branch does not perform the vulnerable rounding. | **Platform candidate.** Require disassembly/build-configuration proof tying the exact exported allocator to that branch. Dynamic imports alone are insufficient; no blanket GCC exception. |
| [76642](https://security-tracker.debian.org/tracker/CVE-2026-76642),2026 /9; util-linux2.41.5-0+deb13u1 family | Failed mount helper is followed by privileged idmap/owner hooks; attacker needs an authorized mount/hook operation. | SUID mount is present; empty fstab, dropped caps, no-new-privileges and no application mount call limit the inspected contract. | **Configuration mitigation.** Keep open. Review helper/hooks and mount namespace policy; do not clear an image based only on non-root UID. |
| [78408](https://security-tracker.debian.org/tracker/CVE-2026-78408),2026 /9; same family | Privileged nsenter --join-cgroup enters an untrusted target and leaks a root-opened cgroup.procs descriptor. | nsenter exists but is0755; no such application invocation, no root/caps in inspected contract. | **Configuration mitigation.** Keep open and prohibit treating this container evidence as protection for privileged operator usage outside it. |
| [78409](https://security-tracker.debian.org/tracker/CVE-2026-78409),2026 /9; same family | X-mount.subdir detached-tree path on Linux6.15+ traverses intermediate symlinks; requires an fstab-authorized entry. | Current host6.8 and empty fstab do not meet those prerequisites; mount/libmount remain. Tracker lists trixie affected despite upstream introduction in2.42. | **Configuration mitigation.** Keep open. Exact Debian backport/function provenance remains unresolved; neither version ordering nor this host kernel clears the portable image. Reassess at kernel6.15+. |
| [78410](https://security-tracker.debian.org/tracker/CVE-2026-78410),2026 /9; same family | Restricted fstab bind mount races with a writable source/ancestor; root may mount/change owner or mode on another inode. | SUID mount remains; no active fstab rule or application call in inspected contract; no-new-privileges/cap-drop apply. | **Configuration mitigation.** Keep open. Any authorized user mount, host bind or privileged operator flow invalidates the present argument. |
| [84243](https://security-tracker.debian.org/tracker/CVE-2026-84243),2026 /2; libc-bin/libc6=2.41-12+deb13u5 | gettext uses attacker-controlled LANGUAGE traversal to load a planted .mo catalog, with a non-C locale and an environment trust-boundary crossing. | gettext consumers exist. Current LANG=C.UTF-8, LC_MESSAGES=C, LANGUAGE unset; no direct request→locale/environment assignment found. Writable blobs alone do not establish the other prerequisites. | **Configuration mitigation.** Keep open. Review environment inheritance and locale/catalog selection for new subprocesses and operator entry points; read-only rootfs alone is insufficient. |
| [102010](https://security-tracker.debian.org/tracker/CVE-2026-102010),2026 /3; GCC14.2.0-19 family | Header-template PBDS binary-heap erase_if reallocates without updating an entry pointer; input must trigger that compiled operation. | No compiler/PBDS header or visible PBDS dynamic symbol; greenlet and Pillow AVIF do consume libstdc++. Inlined/stripped templates cannot be excluded by this scan. | **Unresolved.** Audit exact native-wheel build/source provenance and PBDS instantiations. Updating/removing runtime libstdc++ alone would not repair a vulnerable template already compiled into a wheel. |
| [119373](https://security-tracker.debian.org/tracker/CVE-2026-119373),2026 /1; libsqlite3-0=3.46.1-7+deb13u2 | FTS5 detail=none prefix merge processes negative rowids and undersizes an output buffer. | SQLite/FTS5 present and Python-loadable. No direct application SQL/FTS5 interface found; dependency entry points not proven absent. | **Unresolved.** Inspect exact Debian source/backports and all SQLite consumers; assess targeted patch feasibility. PostgreSQL as the main DB does not establish code absence. |
| [119374](https://security-tracker.debian.org/tracker/CVE-2026-119374),2026 /1; same SQLite | Deleting from a crafted FTS5 index with secure-delete can overflow a leaf buffer. | FTS5 and SECURE_DELETE build options present. Portal does not accept SQLite DB files; that is a boundary observation, not complete dependency coverage. | **Unresolved.** Review database-open/delete paths and exact vulnerable function in this build; assess upstream fix backport. No malformed DB was run. |
| [119379](https://security-tracker.debian.org/tracker/CVE-2026-119379),2026 /1; same SQLite | Crafted session changeset repeats a table with more columns; changeset_apply can overrun an update mask. | ENABLE_SESSION and exported changeset_apply variants present; no dynamic importing consumer found in the802 files. Runtime lookup remains possible. | **Unresolved.** Trace changeset/FFI use and exact source; assess targeted backport. Absence of a dynamic import does not remove an exported feature. |
| [54369](https://security-tracker.debian.org/tracker/CVE-2026-54369),2026 /1; libacl1=2.3.2-2+b1 | Privileged pathname ACL operations follow an attacker-replaced component into another file/directory. | Library present; cp/install/mv/sed/tar use pathname ACL functions. No direct app ACL call; current non-root/cap-drop constrains privilege escalation but not all possible same-UID effects. | **Unresolved.** Trace actual pathname consumers and privilege boundaries. Debian warns fix requires2.4.0 ABI/traversal changes; do not copy a new DSO or promise a trivial cherry-pick. |
| [69720](https://security-tracker.debian.org/tracker/CVE-2025-69720),2025 /4; ncurses6.5+20250216-2 family | infocmp analyze_string overflows its stack while processing crafted terminal-description strings. | infocmp is installed0755; no app/subprocess call found. Its CLI vulnerability is not automatically present in every matched ncurses binary package. | **Unresolved.** Review exact input/option route and binary-package matches; assess supported patch or dependency-safe removal of the executable. Do not delete package metadata or call a present tool absent. |

Every link above uses the full CVE identifier in its URL; year prefixes are shown
separately to keep the table readable. Installed util-linux source-family matches
include epoch/different binary-version spelling for bsdutils/login, preserved in
the raw report; the shared source version is not a replacement package pin.

Review grouping:4 component-absence candidates/5 matches;1 platform candidate/3;
1 path candidate/4;5 configuration mitigations/38;6 unresolved/11. Total17/61.
None of these categories changes the scanner's severity or ignoredMatches.

## Primary-source checks

All17 Debian tracker pages were fetched on2026-12-05, plus seven relevant
source/patch files; URL, UTC observation, size and SHA256 are in the receipt.
These HTTPS snapshots are research evidence, not signed package/update metadata.
No new APT transaction or Grype feed refresh occurred during this audit. The
previous signed-APT proof of zero pending installed upgrades remains historical,
bound to the same image; it does not promise no future stable fix will appear.

The [exact Debian SASL install list](https://sources.debian.org/src/cyrus-sasl2/2.1.28%2Bdfsg1-9/debian/libsasl2-modules.install/)
assigns DIGEST-MD5 to a different binary package; upstream
[plugin build definitions](https://raw.githubusercontent.com/cyrusimap/cyrus-sasl/cyrus-sasl-2.1.28/plugins/Makefile.am)
and [digestmd5.c](https://raw.githubusercontent.com/cyrusimap/cyrus-sasl/cyrus-sasl-2.1.28/plugins/digestmd5.c)
locate the affected implementation. The runtime initialization result independently
supports the package/file observation. The exact Debian rules page could not be
opened through the browser tool and is not counted as evidence.

The [GCC allocator fix](https://github.com/gcc-mirror/gcc/commit/200183d4ab5d57575f3dfebc6af3baf649910b9e)
distinguishes POSIX allocation from the branches requiring rounding fixes.
The [PBDS fix](https://github.com/gcc-mirror/gcc/commit/aaa8351f4d2e636f9680a1f0a8ebc2f0a60611e6)
changes a header template; this is why library replacement is not sufficient
evidence for native wheels. The [Kerberos fix](https://github.com/krb5/krb5/commit/48afa9abb89ab2176bb20624d87d010b9984fc08)
supports the forwarded-credential/acceptor distinction, not absence of installed
Kerberos code. Debian source pages for Perl packaging and ncurses infocmp were
unavailable through the browser tool; no source-level absence or function audit
is claimed from those failed fetches.

## Recommended next change, separate from this audit

1. Prioritize a bounded Debian patch-feasibility change for the three SQLite
   advisories and ncurses infocmp: inspect exact patched sources/introduction
   versions, reproduce only safe regression cases, select supported patches or
   dependency-safe package removal, rebuild, then run fresh unfiltered scans and
   relevant native/application checks. This is a proposal, not four proven fixes.
2. Independently review the SASL/Perl/component-specific candidates and the two
   GSS/allocator path arguments. If a later component/image-bound VEX is desired,
   approve its evidence and pipeline effect separately. No VEX is generated here.
3. Keep util-linux privilege/environment constraints explicit while following
   Debian stable fixes; resolve the trixie X-mount.subdir backport question.
   Removing essential packages, capabilities policy changes, mixing sid binaries,
   replacing the platform or copying unsupported libraries requires a separate
   plan and review. ACL2.4 needs ABI-aware handling; it is not a small standalone
   patch according to Debian's tracker.
4. Complete native-wheel PBDS provenance and exact libstdc++ branch proof before
   claiming those matches inapplicable. The host/dev Psycopg binary-wheel TLS
   limitation and hosted preview compatibility blocker remain separate follow-ups.

The implementer makes no acceptance decision. Baseline conditional acceptance
does not extend to new source or the two new SASL/Kerberos advisories. P0-15/16
receive this matrix as unresolved security evidence; Phase1 execution stays gated.
