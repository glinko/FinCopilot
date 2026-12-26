# Phase 0 continuous integration

## Synthetic review policy · 2026-12-21

The maintainer requested a lower blocking threshold during synthetic review.
Automatic pushes to main and pull requests targeting main run review-scans.
Manual workflows default to strict scans. Select review_synthetic only for
branch verification with synthetic data. Tags and release verification use
strict scans. A green synthetic job cannot authorize a release.

The temporary exception expires at 00:00 UTC on 2027-01-22. It covers
only the [84 Debian API findings](../../.github/review-debian-findings.txt)
from [the initial 81 matches](https://github.com/glinko/FinCopilot/actions/runs/50818558453/job/156834820510)
and [three OpenSSL matches](https://github.com/glinko/FinCopilot/actions/runs/51856150790/job/160320164644)
approved on 2026-12-25. CVE-2026-120664 applies only to libssl3t64, openssl
and openssl-provider-legacy at 3.5.10-1~deb13u1 under this exception.
Each line pins severity, CVE, package and installed version. Grype still
runs with --fail-on high. Only a threshold exit of 2 with a valid private
report containing a nonempty subset of these exact matches can warn.
Each must occur once, have type deb, no available fix versions and state
wont-fix or not-fixed. New or changed matches, unknown fix states, truncated
projections, scanner errors and missing inventories still fail. Do not
refresh the list automatically. Reassess the list and update the image
before expiry. Findings include two Critical matches in perl-base.
No exception applies to web, dependency, secret or runtime access checks.

The integration job has 150 minutes for its existing sequential 60, 40
and 40 minute command budgets plus setup. The previous 45 minute limit
cancelled the worker stage after database verification. SQL timeouts,
assertions, service lifetimes and required job aggregation are unchanged.

## Historical P0-14 baseline

At the prior checkpoint the separately authorized Debian/C security change is locally verified
and submitted for review. Fresh API scan retains0 Critical/61 High (17 CVEs,
including two newly catalogued transitive advisories); web has0 Critical/High,
3 Medium. Full P0-14 remains blocked under unchanged thresholds and the existing
hosted preview compatibility defect. The original conditional882249e decision and
[FOLLOWUP-P014-01](../implementation/phase-00/P0-14_CONDITIONAL_ACCEPTANCE.md)
remain source-bound and do not accept the new source/CVEs. Last hosted
[run47526005448](https://github.com/glinko/FinCopilot/actions/runs/47526005448)
tested older aa2d8ed, not this candidate. No new Actions, push or deployment was
performed for the current local remediation; failures are preserved.

## Commands and required checks

Use an unprivileged Linux x86_64 operator with Python 3.12, `sudo -n docker`
and Docker Compose. CI uses `ubuntu-24.04`, Python 3.12.16 and the checksum-locked
Node 24.24.0, pnpm 10.34.9 and uv 0.13.12 in `toolchain.json`.
Install with `python scripts/bootstrap-tools.py --expected-hostname "$(hostname)"`,
put `$HOME/.local/bin` first on PATH, then `uv sync --frozen --all-packages` and
`pnpm install --frozen-lockfile --ignore-scripts`. No provider credentials are used.

| Workflow job / check name | Local parity command | Coverage |
|---|---|---|
| Python and web quality | `python scripts/ci-check.py python` | Repository syntax/links/secrets, frozen Python lock, Ruff lint/format ratchet, mypy, repository/infrastructure/Proxmox unittests, backend units and strict JUnit evidence |
| Python and web quality | `python scripts/ci-check.py web` | Node phase-progress/historical-task contracts, frozen JavaScript lock, ESLint, API client and web types, Vitest, OpenAPI/generated client drift, production Next build |
| PostgreSQL and worker invariants | `python scripts/ci-check.py integration` | Sequential disposable current/fresh/recovery PostgreSQL, runtime-role/RLS/tenant/finance/consent cases, protected restore/DB-loss behavior, real RabbitMQ/prefork delivery/retry/crash cases |
| Isolated hosted identity and browser | `python scripts/ci-check.py browser` | Real isolated Keycloak OIDC/PKCE/registration/logout/expiry, tenant negatives and financial UI; separate synthetic responsive/accessible tenant preview |
| Secrets dependencies and container scans | `python scripts/ci-tools.py`, `python scripts/ci-check.py build`, `python scripts/ci-check.py scans` or scoped `review-scans` | Checksum-pinned Gitleaks canary and full fetched history; all-group pnpm audit; frozen installed Python dependencies; Grype API/web runtime image scans |
| Phase 0 required checks | Workflow aggregate only | Requires all four jobs to succeed; fails for skipped, cancelled or failed jobs |

Run the Python, integration and browser stages through the frozen workspace:
`uv run --frozen --no-sync python scripts/ci-check.py <stage>`. This ensures
operator-side PyYAML, API models and test dependencies use the locked environment.
The hosted identity harness checks concurrent unchanged sessions and rejects API5xx
from every browser context, including background UI reads. Its roadmap assertions
respect the approved current phase and null unapproved percentage; historical task
expansion is explicit. Registration never implies enrollment. Fixture failures
report only closed step/status/SQLSTATE categories, with no raw credential or SQL.
Five real-cache contention/cancellation cases are mandatory identities in current
and worker JUnit evidence; bounded saturation remains503, foreign/stale scope
remains404/409. The API keeps three cache connections with a one-second bounded
checkout wait and owned pool shutdown; SQL/resource limits are unchanged.

The integration stage also cold-starts the shared RabbitMQ healthcheck definition
on disposable tmpfs and verifies that a probe cannot create a root-owned cookie.

For browser checks first install the locked browser with
`pnpm --filter @fincopilot/web exec playwright install --with-deps chromium`.
Each harness creates separately labelled resources and generated secrets in
protected temporary files, checks ownership and cleans only its nonce-owned
resources. They never use the shared review `.env`. The two database harnesses
and browser harnesses run sequentially within their respective job. On the compact
development VM run the **jobs themselves sequentially**: their shared resource lock
rejects concurrent verification. GitHub jobs use separate disposable hosted VMs.

`scripts/ci-pytest-evidence.py` rejects missing/partial JUnit reports, failures,
xfails, unexpected skips and missing critical financial/security cases. The
backend-current profile allows only79 individually named broker-only skips with
the exact harness-required reason; the worker profile must execute these cases
and permits no skips. Clean/recovery/unit profiles permit no skips. This is
coverage redistribution between actual isolated profiles, not a waived test.

## Existing formatting debt

The baseline at `65043aa87804d7a9e775bf255a5e557f29fd82f5` has 134 unformatted
Python files across application/tests/operator scripts. A bulk rewrite would
obscure this CI change and modify accepted source fingerprints. The proposed
adoption policy in `.github/format-baseline.json` freezes each legacy file by its
normalized-LF SHA-256: any new or changed Python file must pass the pinned Ruff
formatter. The 11 accepted migration files are separately hash-locked against
modification; new migration files must be formatted. No directory-wide formatter
exemption is used. CI does not claim whole-tree formatting is clean.

This ratchet is an explicit **review decision**, not independent approval of an
exception. Do not expand the frozen baseline to hide a failure. Changes to the
baseline or CI security controls require maintainer review. Existing lint, types,
security and financial checks still apply to the whole configured scope.

## Security scans and triage

The scanner installer downloads official Gitleaks 8.30.1 and Grype 0.122.1 release
archives and verifies checked-in SHA-256 values before extracting only the named
regular executable. It never executes a downloaded installation shell script.
Scanner pins live in `.github/ci-tools.json`; review updates against the official
[Gitleaks releases](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1) and
[Grype releases](https://github.com/anchore/grype/releases/tag/v0.122.1).
Gitleaks extends its default detection rules with a test-only canary rule and
scans full fetched history. Before scanning source, the permanent self-test
accepts one known public baseline line, then places a generated generic API key
and canary beside it in the exact same relative file. The scanner must return
the configured detection exit code and exactly two findings with the expected
default/custom rule IDs. Both values are invented during execution and never
issued by an external service. Its redacted JSON report is outside the scanned
fixture directory, under a temporary 0700 parent with a 0600 file, and is deleted
after validation without printing its body.

In strict scans pnpm and Grype block high/critical dependency or container findings, including
findings without a fix. Scanner execution/database/network failures also block
the job. No `continue-on-error`, ignored vulnerabilities or accepted findings are
configured. Two historical Gitleaks false positives retain exact finding
fingerprints in `.gitleaksignore`: a public snapshot digest after credential-change
prose and a resource-budget sentence. Scanning the initial CI commit also found
four public formatter-baseline digests and repeated budget wording in the policy
documentation. These are handled in `.gitleaks.toml` by extending only the default
generic detector: an AND of the exact baseline path and one of four complete JSON
lines containing independently rehashed source digests, or an AND of three named
documentation paths and one exact public resource-budget word. No whole file,
rule or commit is exempt, and default detectors remain enabled. The four digests
were verified against source revision `65043aa87804d7a9e775bf255a5e557f29fd82f5`.

The [upstream configuration contract](https://github.com/gitleaks/gitleaks/blob/v8.30.1/README.md#configuration)
defines rule extension, `condition = "AND"` and `regexTarget = "line"`/`"secret"`.
A controlled scanner check must accept the known public baseline/configuration,
then reject a newly generated generic key and synthetic canary inserted beside
the allowed hash lines in the same file. This proves that neighbouring credentials
still reach the detector. Only counts/rule IDs are reported, never test values.

Lower-severity findings remain visible in restricted local reports
and must be triaged with the owning task. Record CVE/advisory, affected package,
version, runtime/exposure assessment, owner, remediation and review revision.
Any future exception needs explicit scoped approval, expiry/revisit condition
and a documented security assessment; critical unresolved findings block P0-14
acceptance. Do not silently update application dependencies to obtain green scans.

The2026-12-05 conditional maintainer decision records the existing Phase0
platform risk at882249e with FOLLOWUP-P014-01 and a security assessment. It
changes no scanner filtering or exit status and grants no production readiness.
Functional hosted-startup corrections require their own source-bound review.

Each Grype invocation writes vulnerability JSON and CycloneDX inventory in the
same scan. A zero-match report alone is insufficient. Python inventory must
contain every normalized package-name/version pair read directly from the frozen
`.venv/lib/python3.*/site-packages` metadata; the global interpreter's installed
packages are never substituted. Container inventories must be nonempty and include
the expected API runtime sentinels (FastAPI, Pydantic, SQLAlchemy, psycopg,
psycopg-c, cryptography, Celery) or web sentinels (Next, React, React DOM). An API
inventory containing psycopg-binary fails even when all required names exist. Inventory JSON
is limited to16MiB; missing, malformed, empty or incomplete inventory blocks CI.
The comparison reads metadata only and never imports dependency package code.

Reports under ignored `artifacts/ci-security/` are local operator-only (0700
directory, 0600 newly created files). Raw scanner diagnostics are suppressed; fixed scanner-stage names identify the
failing check and checkpoint messages flush immediately.
Gitleaks redacts values. Reports and browser traces are never uploaded as workflow
artifacts. Never paste detected credentials or private payloads into PRs/logs.
Follow [SECURITY.md](../../SECURITY.md) for confirmed exposure. Grype scans local
installed package metadata and saved runtime images; it does not send source or
financial records to an external scanning API. It downloads the public advisory
database. pnpm audit uses the package registry advisory API and dependency names.

## Trust, runner resources and merge protection

`.github/workflows/ci.yml` runs on `pull_request`, main push and manual dispatch,
without path filters. Its token has only `contents: read`; checkout credentials
are not persisted. Action refs are immutable commits (checkout v7.0.1 and
setup-python v7.1.0), with explicit job timeouts and workflow concurrency
cancellation. No production/provider secrets, self-hosted runner, deployment
environment, PR-target trigger, write permission, remote shell or image push is
configured. There is no cross-PR build cache; dependencies remain lock-checked.
Runtime image base tags already carry immutable digests in their Dockerfiles.

The original P0-14 base remediation used Python3.12.16 and Node24.22.3 plus
application lockfiles. API builder/runtime share the reviewed slim-trixie digest.
Its common base updates libssl3t64/openssl/openssl-provider-legacy to exact
3.5.10-1~deb13u1, libzstd1 to1.5.7+dfsg-1+deb13u1 and login.defs/passwd to
1:4.17.5-0+deb13u1 through normal signed APT authentication. On 2026-12-16
the security repository replaced the previous shadow package revision.
Historical image measurements remain scoped to their original builds. Runtime additionally installs Debian libpq5=17.12-0+deb13u1. Installed package
metadata remains intact; no Essential/Python runtime feature is removed. The
[API CVE reconciliation](../security/P0-14_API_CVE_RECONCILIATION.md) records current
vendor fixes, signed index/platform evidence and the unresolved findings.
The build stage runs `scripts/verify-api-native.py` immediately after API runtime
build: immutable local image ID, bounded non-root network-disabled/read-only
container, native links and separate SSL copies, real synthetic TLS1.2/1.3 plus
untrusted-CA/hostname rejection. Synthetic keys remain private in disposable tmpfs;
only sanitized JSON is emitted. Compatibility success is not a security scan pass.
The pinned official slim image omits Tk/Tcl dependencies. Its exact unavailable
optional `_tkinter` extension is reported separately only after the known missing
sonames and actual import failure match; every other native/wheel closure remains
required. No GUI dependency is added or missing server library ignored.
The current Debian C-driver candidate separates root `runtime`/`checks` groups
from default operator `dev`. API/worker runtime and Docker test images select
exact Psycopg3.3.9 C extensions, force `PSYCOPG_IMPL=c` and forbid psycopg-binary;
compiler/libc/libpq headers are build-only. Native receipt verifies actual loaded
Debian-owned libpq/libssl/libcrypto paths and exact package versions, plus real
Psycopg/libpq TLS1.2/1.3 CA-chain/hostname rejection on a synthetic loopback peer.
API inventories require psycopg-c and reject any psycopg-binary component.
The operator/host-CI default binary wheel still has its separately measured
OpenSSL3.5.9 limitation: no host compiler/libpq is installed implicitly. Its
zero-match package-metadata audit does not establish fixed native libraries.
This concern remains in the report/FOLLOWUP-P014-01. Wolfi stays declined;
the maintainer separately authorized the C installation strategy on Debian.
On 2026-12-25 the web image and tenant fixture moved to the same pinned
Node 24.24.0 Alpine 3.24 index. The branch-specific Alpine tag preserves
the six exact, SHA-256-pinned Alpine 3.24 APK
replacements in a common builder/runtime stage. Normal APK signature validation
and the original amd64/arm64/s390x mappings remain; only amd64 is exercised by
the current local harness. See [package identities and scope decision](../security/P0-14_WEB_BASE_REMEDIATION.md).
Unused global npm/npx is removed only from web runtime; standalone Next and
direct Node health/entrypoint commands remain. Builder package managers remain.

Neither new package versions nor a successful build establishes a clean scan.
For strict release verification require unchanged high/critical thresholds, actual image inventories, native
runtime probes, isolated PostgreSQL/worker checks and hosted-identity/responsive
browser regressions. Keep historical failed reports before rerunning scanners.
Reverting the Dockerfile commits rebuilds the earlier candidate but restores
known findings; it is not a security-cleared rollback. No live image replacement
or shared service change is part of these local checks.

Required context to select after an authorized successful hosted run:
**Phase 0 required checks** (shown under workflow **CI**). Branch policy should
require this check on the latest reviewed merge revision, require independent PR
approval and CODEOWNERS approval for CI controls, dismiss stale approvals, require
resolved conversations and prevent bypass/force pushes under the maintainer's
reviewed policy. Do not treat CODEOWNERS alone as enforcement.

Read-only GitHub inspection on 2026-12-04: Actions is enabled, but reading main
branch protection returned HTTP 403 with the private-repository plan restriction
(`Upgrade to GitHub Pro or make this repository public`). No branch settings,
visibility or billing were changed. The maintainer must choose an eligible private
repository plan or another reviewed enforcement arrangement; making source public
is not presumed authorized. Protection therefore remains an explicit acceptance
gap. Private hosted runner allowance/billing also requires operator verification
before execution; no paid usage is authorized by this candidate.

The maintainer subsequently ran the older configuration on GitHub; the two failed
runs and exact source/merge revisions are recorded in the P0-14 decision/report.
Those results do not verify the newer local snapshot or a future correction.
The maintainer subsequently authorized run47526005448 on aa2d8ed. It confirmed
hosted identity but exposed preview image-inspection incompatibility; local
success did not establish hosted parity or merge protection. P0-15 inherits the
check matrix for integrated demo smoke additions;
P0-16 must verify final source-bound CI and protection/approved gap evidence.

Roadmap publication is a separate metadata-only trusted-main pull path, documented
in [the review deployment runbook](REVIEW_DEPLOYMENT_RUNBOOK.md). PR CI receives
no publication credentials and cannot deploy the application or accept tasks.
