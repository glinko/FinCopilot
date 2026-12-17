# P0-14 web base remediation evidence

Assessment:2026-12-04. Branch `codex/p0-14-ci`, starting revision `624d767`.
The maintainer approved bounded API/web base remediation, local checks only,
with independent review; Actions, deployment and application upgrades remain gated.
This is a source/package assessment, **not a passing container scan**.

## Exact Node candidate search

Anonymous HTTPS registry metadata for `node:24.22.3-alpine` and
`node:24.22.3-alpine3.24` still resolves to the existing OCI index
`sha256:116b800c3754b440ee0aa3ed2f20f5bf3d99a554bfd9adeea09ea8017f6e85f5`.
The response-body SHA-256 matches that digest. Its linux/amd64 manifest is
`sha256:d8d97e479cdc64f052f81f129362168717c59783ade8dcc1abd22e1cca8dbd7c`;
the SHA-256-verified configuration is
`sha256:b791832e17c3a8a5897bdb5087381ffbc07b77bc634d204bf603b5f63c1ffe57`,
created2026-11-11, `NODE_VERSION=24.22.3`. Official source is
[nodejs/docker-node revision1274f3e](https://github.com/nodejs/docker-node/tree/1274f3ee37d4d0e59d308ea25b83d9e21e4db862/24/alpine3.24).

The [Docker Hub exact-version tag listing](https://hub.docker.com/v2/repositories/library/node/tags?page_size=100&name=24.22.3)
returned nine tags with no next page. Its only Alpine alternatives are3.24 and3.23;
`24.22.3-alpine3.25` returns404. The current
[official-image declaration](https://github.com/docker-library/official-images/blob/master/library/node)
already describes Node24.23.0; that does not authorize a Node upgrade.

Actual compressed base layers were downloaded into memory, SHA-256 verified and
their `etc/alpine-release` / `lib/apk/db/installed` read without extraction or
container execution:

| Exact Node24.22.3 variant | Verified base-layer digest | Observed packages |
|---|---|---|
| Alpine3.24, release3.24.4 | `sha256:881fc932939efef04ca120ad44bbd2c0917851eb247aa4995428afb1e80ede17` | busybox1.37.0-r31, zlib1.3.2-r1 |
| Alpine3.23, release3.23.8 | `sha256:74c614fb2c68574f50c582dcc9c18c46618bd6ff2019768190aacfb861ce51d2` | busybox1.37.0-r30, zlib1.3.2-r1 |

Neither inspected official same-Node Alpine image contains the selected fixes.
No base pin has been changed based on an assumed refresh.

## Bounded OS package alternative and implementation decision

After the exact-Node candidate search, the coordinating agent explicitly
selected the following bounded OS package overlay as a compatible implementation
of the maintainer's API/web base-security remediation approval. This is the
coordinating agent's scope interpretation, **not new maintainer acceptance**.
It was presented to the maintainer in progress commentary before implementation;
the change and local results still require independent review. No Node patch
upgrade, Alpine release transition or scanner exception is included.

Preserve the exact existing Node image and install only the six existing Alpine
OS package replacements below in a common builder/runtime base stage. Preserve
Node24.22.3, pnpm10.34.9, Next, lockfiles, runtime UID/GID1000 and entrypoint.
Do not use a floating `apk upgrade`, change Alpine branches or disable signatures.

The official [v3.24 main x86_64 APKINDEX](https://dl-cdn.alpinelinux.org/alpine/v3.24/main/x86_64/APKINDEX.tar.gz)
had SHA-256 `2453e517b4fa4d44ee493b3eec59536ed364a876a63d5dd593e453ba6f0c7f5c`.
Its package entries and the downloaded packages' `.PKGINFO` agree:

| Artifact under `https://dl-cdn.alpinelinux.org/alpine/v3.24/main/x86_64/` | Bytes | Downloaded artifact SHA-256 |
|---|---:|---|
| `zlib-1.4-r0.apk` | 56761 | `7b05bc778b8b25cd880835b40114182bd4d1581717504d0129c810c0a14291cb` |
| `busybox-1.37.0-r32.apk` | 504768 | `5aa726009dd00e4b0f07cc78b8ed7310c02dd628e2cc093cd8d2af577538b88b` |
| `busybox-binsh-1.37.0-r32.apk` | 1565 | `d07c503fd58968b3246c37a03084f053e58aaa81e7317a89983e603e93c30b8b` |
| `ssl_client-1.37.0-r32.apk` | 4683 | `4e3079af6bfb7ff406283fca446100744543defdbae4baa61b1787028e4d7739` |
| `libcrypto3-3.5.10-r0.apk` | 1981271 | `4d83ddbbfb98473a7a203abcef0388a1ded210d9e08d9605cc3efb1f5904c817` |
| `libssl3-3.5.10-r0.apk` | 383411 | `f854b75592662f5cf4057386deda2af70b88cf24c688ab516c45bb08039534a4` |

Dependency closure: zlib and busybox require the existing musl soname;
busybox-binsh requires exact busybox1.37.0-r32; ssl_client requires existing musl,
libcrypto3 and libssl3 sonames. The observed base already contains
musl1.2.6-r3 and libcrypto3/libssl3 3.5.9-r0. The coordinator's original scan
also found eighteen high matches on these OpenSSL libraries, fixed at3.5.10-r0.
The same v3.24 indexes and downloaded `.PKGINFO` confirm3.5.10-r0 is available;
libcrypto3 depends on existing musl, and libssl3 requires exact libcrypto3
3.5.10-r0 plus existing musl/libcrypto sonames. No additional library package is
indicated by this metadata; actual `apk` resolution/build remains to be checked.
Busybox's three related packages and the two OpenSSL libraries must be upgraded
atomically. These are the fixes
identified in the [historical triage](P0-14_CONTAINER_TRIAGE.md), not proof that
every other high match disappears.

The same exact versions were also downloaded from the official `aarch64` and
`s390x` main repositories; `.PKGINFO` agrees with each architecture and the same
dependency closure using that architecture's musl soname. Their APKINDEX SHA-256
values were respectively `312fda343c61be50d8e616f4a9665878a48c1f01e57db05b484f696472ca7257`
and `b7d7a50661fb8ac2f80801b65557a658c2a6110f5f6a99b2198e7c174f8f2d0b`.

| Artifact | aarch64 downloaded SHA-256 | s390x downloaded SHA-256 |
|---|---|---|
| `zlib-1.4-r0.apk` | `d3e30d012a3445222b0b4a28f1d4d97ce67387f8b48561921111696da174f0de` | `c99978dc41dd514d42fd4f46f948099073db8bc9b9148e306267c87e6b184882` |
| `busybox-1.37.0-r32.apk` | `eaeb4010d202044699cf0d58dcf4359bc05091d30cc32f1697daa984a7ec1d00` | `7fcafc03889f8bc3a4da20336ef148c70147b90820bf703c9db5f88b8331a8cb` |
| `busybox-binsh-1.37.0-r32.apk` | `532756e34e7416f67a49a95823a37930657edb122b59c43f4c30488558ad52c5` | `a739324c3eeddaba4ed8a50dc946979b6a27308267aee72389d4b481ceba4da7` |
| `ssl_client-1.37.0-r32.apk` | `35ae2327d35ec12592ee3e46718dbcb42cac665ec16a1b0b430c331cd4628a97` | `bf4b6cd5a4e56997c40a26e77fa93579608813290c9b0ee6bad0ac0253530b16` |
| `libcrypto3-3.5.10-r0.apk` | `98038bb712e8e3e9c89e892760c509c4ae2f48a8052d5a5d10973b69c0379ee2` | `9d4a0e91ca991f48a92b216609193f3615f0f911f9fdb7242872d456d108b752` |
| `libssl3-3.5.10-r0.apk` | `48f49e5943321632c10d331fe6b27e4e5340df1573f5ee3a42fbe37b63311dc4` | `0ae1ea2776b8d208ce827a9babaac3003a00d3b1c0359d0f3daa769417952d86` |

Implemented source recipe: select the correct six hashes using `apk --print-arch`,
allowing only `x86_64`, `aarch64` and `s390x`, which correspond to the original
Node index's linux/amd64, arm64 and s390x variants. Download the six
exact URLs into one temporary directory, verify all six SHA-256 values, then
`apk add --no-cache --no-network --upgrade` the six local files together with
normal trusted-key verification. Delete only those temporary artifacts in the
same layer. An unsupported architecture fails closed instead of installing
another architecture's binaries. Rebuild and require full inventory/unchanged
high-critical scan. The non-amd64 artifacts were inspected, not built or run;
this metadata must not be reported as a successful cross-platform regression.

## Runtime package-manager removal

The Node layer
`sha256:86781d25d3989ead8f09c45716da0159c1dd0be2c753a51f15b6c60f4b9a97db`
was downloaded in memory and SHA-256 verified. It contains global npm11.19.1,
bundled tar7.5.22 and the two symlinks `/usr/local/bin/npm` and `npx`, pointing
inside `/usr/local/lib/node_modules/npm`. The runtime Dockerfile removes exactly
that directory and those symlinks. Builder npm/pnpm and all standalone application
dependencies remain. Other global tooling, such as Yarn, remains for separate
inventory assessment.

The production command is `node server.js`; Compose and isolated identity probe
use `node -e` / `fetch`. Source contract review found no runtime npm invocation;
host pnpm/Playwright checks remain unchanged. Actual runtime smoke, permissions,
Next artifact inventory, browser regressions and scans are still required and
are recorded by the coordinating agent in the P0-14 report. No VM build, image
deployment, service restart, Git push or Actions run was performed for this
metadata/package investigation.

## Coordinated local result

At sourcead6de6a, amd64 build accepted all six expected SHA256 values and normal
APK signatures. Node24.22.3/UID1000/runtime-native probes, production build,
70 web units and actual hosted identity/tenant/financial browser plus8 responsive
scenarios passed. The fresh equivalent Grype high/critical scan atd535d34 exited0:
0 Critical,0 High,3 Medium,164 CDX components with all web sentinels. The full
P0-14 scanner command still failed earlier at API82 High; this web result is
an independent run, not a passing full pipeline or task acceptance. Non-amd64
builds remain unexecuted. Detailed identities/commands/receipts are in the
[P0-14 report](../implementation/phase-00/reports/P0-14_REPORT.md).

## 2026-12-17 · CI follow-up

[Run 50036838961](https://github.com/glinko/FinCopilot/actions/runs/50036838961)
on aa73afd1 stopped before scanning at an Alpine HTTP 404. The quiet log
omitted the package. The old x86_64 BusyBox r32 URL worked on one CDN edge
but returned 404 on dl-2 through dl-5. Alpine v3.24 main on dl-2 listed r35
for x86_64 and r32 for aarch64. Pin busybox, busybox-binsh and ssl_client
together at 1.37.0-r35 on x86_64 only. Exact hashes in apps/web/Dockerfile
matched dl-cdn, dl-2 and dl-3. Keep HTTPS, SHA256 and apk signature checks.
A failed download now identifies package, architecture and mirror. Never
fall back to an unverified package. Refresh version and hashes together
if mirrors retire another build.

On the isolated Linux VM, docker build --target base --no-cache --progress=plain
against the release context with the corrected Dockerfile exited 0 twice,
including an unavailable first mirror fixture. All six checks matched each
time. No ARM execution, hosted rerun or scanner clearance claimed.

The separate worker job failed on a missing scenario-only database variable.
The suspended-tenant regression now follows the worker harness configuration,
requiring the worker URL when the scenario URL is absent. A focused run of
scripts/verify-workers.py with the isolated image and current source mounted
read-only ran test_platform_tenants.py and test_tenant_configuration.py
against PostgreSQL and RabbitMQ (20 passed, zero skips, exit 0).
No scanner thresholds or test exclusions changed.
