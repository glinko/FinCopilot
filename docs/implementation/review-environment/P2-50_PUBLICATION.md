# Review publication after P2-37, P2-49 and P2-50

Maintainer acceptance of P2-50 recorded at f84b1c5c. The published audit from
4ffe72d3 and accepted implementation were reconciled at bcadc461.
[First run](https://github.com/glinko/FinCopilot/actions/runs/50149816407)
exposed a stale 46-case assertion in the export regression. The correction
requires 54 cases, consistent with the existing entry guard. Both evidence
suites passed locally (38 tests).

[Branch CI](https://github.com/glinko/FinCopilot/actions/runs/50150124326)
passed quality, hosted identity/browser and PostgreSQL/worker jobs.
The current database profile collected 1,013 tests with 81 expected
broker-only skips. The broker profile passed all 1,013. Real migration,
golden and restore checks passed. Both runtime images built. Dependency
audits and history secret scanning passed. The API image scan failed with
2 Critical and 77 High findings, leaving the aggregate check red. The
two Critical entries concern perl-base 5.40.1-6+deb13u1, the same installed
version verified on the previous review instance. No fixed version was listed
for either. No scanner exception or threshold change. The web image build
is verified separately from a successful image scan. Track remediation with
P0-14. No production approval.

The branch fast-forwarded main from 4ffe72d3 to
[69f89435](https://github.com/glinko/FinCopilot/commit/69f894350d0b64689fd91af04cd579eed5addd3f).
The existing review/synthetic site published that exact commit at
2026-12-17 21:13:55 UTC. The operator verified the committed projection,
image source fingerprints, migration history and disk reserve. Only unused
builder caches were reclaimed. Images, volumes and steady containers were
checked before and after. The site-specific maintenance window covered
encrypted backup and verified recovery, schema p236_0064 to p250_0066,
application health followed by gateway health and a private browser run.
The public certificate browser verified the actual product, roadmap and
Observer at 41 of 52 listed Phase 2 items. The mandatory percentage remains
unset. Six services healthy, financial rows and existing table permissions
preserved, metrics protected, three timers active, temporary probe disabled
and human credentials unchanged. Both release markers healthy. The review
host retains 69f8943-publication-final.private.json.

No platform grants, external providers, identity modules or isolated editing
features enabled on shared review. P2-34 is separate. Direct Plaid and load
testing remain deferred.

[Main CI](https://github.com/glinko/FinCopilot/actions/runs/50157699839)
finished on the published revision. Python/web quality, hosted identity
and browser, and PostgreSQL/worker invariants passed. The same API image
scan failed, so Phase 0 required checks failed. Publication on the existing
synthetic site is not a passing CI result.
