# P0-14 conditional maintainer acceptance and follow-up

> Superseded for current acceptance and dispatch by the [2026-12-05 maintainer decision](../MAINTAINER_CONTINUATION_DECISION.md): current implementation accepted with follow-ups. Earlier restrictions and scan evidence below are preserved as history.

Decision date: 2026-12-05. Reviewer: project maintainer, explicit instruction in
this development chat. Accepted local snapshot:
`882249e70f834e9291aaf27711f8d2896d324d64` on `codex/p0-14-security`;
last implementation source `b6e9b7c0fb68414715ea35c864091e29ac99342c`.
This records a human decision, not agent self-acceptance or a clean scan.

The maintainer instructed: “остаемся на текущей платформе. принимаю P0-14
в текущей конфигурации условно безопасной. сделай заметку для возврата
к вопросу в будущем”. DEC-P014-01 (Wolfi/platform and proposed Psycopg C
experiments) is declined. Retain the current Debian/Python/platform mappings,
Node platform mappings and frozen `psycopg[binary]` installation contract.

## Accepted scope and residual risk

Conditional acceptance covers the existing Phase0 synthetic-only configuration
and previously disclosed residual risk. The latest local evidence has API
0 Critical / 82 High matches (24 CVEs), web 0 Critical/High / 3 Medium and
zero findings in the frozen Python metadata scan. This is not an assertion that
all API findings are false positives, that reachability is disproved or that the
configuration is safe for customer data. System OpenSSL3.5.10 does not replace
the separately measured psycopg-binary OpenSSL3.5.9; the metadata audit does not
establish that bundled native libraries are fixed. RISK-14 and RISK-15 remain open.
Detailed evidence: [CVE reconciliation](../../security/P0-14_API_CVE_RECONCILIATION.md)
and [task report](reports/P0-14_REPORT.md).

The scanner still fails at High/Critical, with no new suppression, VEX, severity
change, `only-fixed` filter or ignored result. New Critical findings, new unknown
findings or security/financial invariant regressions are outside this conditional
acceptance. Current private-plan branch-protection gap remains disclosed; no
billing, visibility or protection-setting change is approved.

## FOLLOWUP-P014-01 — return to runtime security

Owner: maintainer with the P0-14/security owner. State: deferred, open.
Revisit before the P0-16 closure decision and before any Phase1 execution,
real-customer/live-provider use, expanded exposure or deployment of these changes.
Revisit immediately for a new Critical/advisory affecting the measured copies,
a compatible fixed upstream binary wheel, corrected advisory database matching,
or a material package/base/runtime/control change. This is a review condition,
not an automatic upgrade, scheduled job or authorization to change platforms.

At that checkpoint refresh official distro/wheel advisories and the scanner DB;
measure every native TLS copy and actual image identity; assess affected paths
and host/dev/CI exposure; implement compatible verified fixes or bring a concrete
material alternative back for approval. Repeat native/TLS, database/worker,
browser and inventory/scan checks and record the maintainer's new decision.
Keep the raw failed scan evidence and all earlier decisions.

## Hosted failures and current correction boundary

The maintainer also reported failed hosted runs. Inspection found failures at
[47441320520](https://github.com/glinko/FinCopilot/actions/runs/47441320520)
(head `06aa473f827f6ec2b7e85db3fed04ea69c2cd912`, tested merge `724ae70`) and
[47443064802](https://github.com/glinko/FinCopilot/actions/runs/47443064802)
(head `535422ecab016ad7a97f899ab62cf88a70f1b5da`, tested merge `263980a`).
These are older than the conditionally accepted local snapshot. Quality and
PostgreSQL/worker jobs passed; API Grype threshold and disposable identity
startup failed, and the required aggregate correctly failed. The hosted scan
counts are unavailable in the suppressed log; do not substitute local counts.

The conditional decision is preserved. It does not make these hosted runs green
or accept an unreviewed correction. Delivery evidence is reopened for the startup
failure; the correction remains within P0-14 and requires review. Current task
status and progress must reflect that correction rather than silently granting
acceptance to future code. No next task, hosted rerun, push to an active PR,
merge, live deployment or publisher activation is authorized by this record.

Subsequent instruction on2026-12-05 separately authorized a Debian-only security
update and system-linked C Psycopg, local verification and stopping for review.
That candidate removes the old private driver TLS copy in runtime/test, but its
fresh17-CVE/61-High report includes two newly catalogued transitive advisories.
This historical conditional decision does not accept them or the new source.
See the [latest task evidence](reports/P0-14_REPORT.md) and
[current CVE reconciliation](../../security/P0-14_API_CVE_RECONCILIATION.md).
