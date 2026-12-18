# P2-32, P2-33 and P2-34 review publication

The maintainer accepted these three isolated synthetic steps on 2026-12-17.
Acceptance 7b5103e2 integrated with the previous main at 455b0c7b.
[Initial Actions](https://github.com/glinko/FinCopilot/actions/runs/50223731542)
failed during web image type checking at the builder's 768 MiB old-space
limit. Only the builder ceiling changed to 1024 MiB. No runtime, scanner,
database or test limits changed.

[Published main](https://github.com/glinko/FinCopilot/commit/b6e951af33ca9a96d1c5e49ff8ee73c46cea56cc)
on the existing review/synthetic site at 2026-12-18 04:48:15 UTC.
The candidate was built from the committed tree. Verified fingerprints,
migration history, image IDs, ownership and free space before promotion.
Only completed builder caches were reclaimed under the operation lock.
Images, volumes and steady containers were retained. Scoped maintenance
covered backup, verified recovery, migration from p250_0066 to p233_0069
and private authentication checks. Compared original application records
and table permissions. Verified forced row security on the three new empty
administration tables. No real data, new provider, identity module or
isolated organization writer enabled.

The normal public HTTPS browser verified product access, the roadmap and
Observer. Phase 2 displays 44 completed of 52 listed steps, including
P2-32–34. P2-25 stays in progress. The approved percentage remains unset.
Six services healthy, both release markers healthy, three timers restored
and temporary probe disabled. Protected receipt on the review host is
b6e951a-publication-final.private.json.

[Actions on the release](https://github.com/glinko/FinCopilot/actions/runs/50224163561)
built both images. Python/web quality and isolated hosted browser checks
passed. Dependency checks passed. The API image scan failed on two Critical
and 77 High findings including two perl-base Critical entries with no fixed
version listed. Follow up under P0-14. This publication is neither a clean
security result nor production authorization.

[Database job](https://github.com/glinko/FinCopilot/actions/runs/50224163561/job/154898714873)
recorded current PostgreSQL evidence (1025 cases including 81 broker-only
skips), golden, clean, recovery and privacy-restore profiles plus cold
RabbitMQ readiness. The combined job reached 45 minutes while running
the worker suite. Its result is cancelled. The aggregate gate failed.
Consider a separate worker job with the same required evidence and checks.
