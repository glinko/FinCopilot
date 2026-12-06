# P1-10 accepted history — publication receipt

Published 2026-12-06T21:04:31Z to existing fincopilot.rootnode.cv, review/synthetic.
Maintainer accepted a1fa6a0 and authorized main integration, deployment, then one
P1-11 step. All fetched branch tips are included in main; branches/user files
were preserved. Accepted application is f4bc688; rollout source is
`23ea159451e00a109acbcd1f6ec966f1e71bea8e`, immutable checkout
`/srv/fincopilot/review-source-23ea159`, release `review-20261206-p110-23ea159`.

Exact images:

- API `sha256:fc8cd74764d7a16c9b0f07448481a1721bcc1b30e13e8abcd623987134d5c877`
- web `sha256:7d485261ad9743e9d57b646e594928daa885f4563a9f6366edd12e2aefa5a939`

Image production-input labels and full committed operator source digest verified.
Six services healthy; schema advanced p104_0013 to p110_0018 with all18 migration
fingerprints verified. Every prior application-table data fingerprint is equal
(excluding Alembic head metadata); provider configurations/contexts/consent were
compared to their actual previous state, not assumed empty. Worker authority/effect
tables remain empty. No worker/RabbitMQ service or provider/webhook file configured.
Original dev environment, human credentials, financial history and feedback remain.

## Recovery and browser evidence

Source-bound encrypted consistent backup and isolated full-owner/ACL restore pass.
Protected recovery snapshot starts `39a17a2e`; full identifier is in the private
deployment receipt. Full application/identity data and security fingerprints match,
SCRAM login and missing/project/financial-context isolation pass. Account visibility
is compared by captured count and sorted canonical-ID digest; foreign scope is zero.
No database reset or source credential/consent change was used.

`p110-resume-checks.private.py`: exit0, verifies accepted source/schema, preserved
rows, private metrics, bounded logs/request IDs and actual temporary-user login
through the private route. `p110-browser-probe.private.py --public`: exit0, normal
TLS validation through the public hostname on LAN/hairpin. Verified onboarding
draft/scroll retention after32s session polling, roadmap tab-return state, foreign
workspace denial and no submitted feedback. This is not an off-LAN WAN proof.
`p110-finish-publication.py`: exit0, publishes committed progress and healthy
release/deployment markers only after both browser proofs; revokes/disables the
temporary probe and removes its passwords. Human passwords/actions untouched.

Canonical HTTPS: `/` and `/roadmap/`200; anonymous project API401; identity admin
and identity metrics404; `/metrics` redirects to login and exposes no metric data.
Both scan/backup unit source pins now23ea159; all three previously active timers
restored without schedule changes. Unrelated ingress/WAN policies unchanged.
Private logs/receipts remain under `/srv/fincopilot/deployment-records/` and `review/`.

## Failed attempts and CI

First lock contention changed no schema. Next attempt refused a restored demo
inventory different from hard-coded two accounts, although the original had five.
Previous healthy runtime/progress and ingress were restored before repairing the
probe. The retry proved recovery and migrated successfully, then refused another
obsolete zero-provider/consent assertion; exact prior-table equality already
passed. Guarded checks resumed against the same candidate/schema, retaining its
recovery point. [Rollout record](P1-10_ROLLOUT.md) preserves the bounded repair.

13 native recovery/source tests pass. Full native Python gate at formatting-only
follow-up0d2851c exits0:483 units,120 repository cases (one platform skip),25
infrastructure cases, frozen locks/lint/types and81 formatted files. Formatting
preserves AST exactly; application/image inputs are unchanged. The first Windows
infrastructure invocation was unavailable because fcntl is Linux-only.

[Main CI b573271](https://github.com/glinko/FinCopilot/actions/runs/47699737264):
Python/web quality passed; history secret scan failed on the documented baseline;
hosted identity/browser scenarios passed, subsequent tenant preview failed before
its scenarios. [23ea159 CI](https://github.com/glinko/FinCopilot/actions/runs/47700935873)
also exposed formatting of the two touched legacy files;0d2851c fixes that gate and
passes it natively. CI results are separate from successful actual deployment;
no full-history security/browser-green claim, threshold reduction or new image
remediation. Remaining CI results/follow-ups stay visible in the roadmap/report.
