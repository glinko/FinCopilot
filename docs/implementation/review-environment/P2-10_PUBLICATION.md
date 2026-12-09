# P2-10 accumulated-source publication

## Authorization and scope

Maintainer: "запуш все накопленные локальные изменения на гитхаб, задеплой приложение"
(2026-12-09). Integrate verified Phase2 through P2-10/P2-13 with the accepted
Platform Observer from main; publish to the existing review/synthetic target.
No live-provider processing, worker activation, new external client authorization,
infrastructure sizing, load tests, destructive reset or phase acceptance.

Release integration merges ca6071b0018c45638b300f9f8b466ad0d09b506d with
main baa90b6; only README/ROADMAP needed conflict resolution. Both current P2
progress and Observer documentation are retained. App/domain/schema/test bytes
retain verified10668cf scope; Observer is an independently accepted frontend.
The intended release needs final integration quality, immutable image, actual
backup/restore, additive0032-to0038 migration, preservation and hosted browser
checks before a healthy publication claim. These checks are pending here.

Four other dirty worktrees are preserved using separate snapshot commits without
changing their working tree, index, branch or original HEAD. Snapshots are source
backup only, not acceptance, not main integration and not deployed application.
All local branch refs will be published without force/deletion; unrelated remote
refs and branch protection are preserved.

## Full-history secret audit

The first unchanged-rules scan of all local branch history returned12 findings:
11 imported SOURCE-CHECKSUMS.json SHA256 entries and one historical planning
paragraph at efacff367682a68e245325c1d87e1cf24fb018ae. All11 digests were
independently rehashed against their recorded f1e96af Git source blobs, accepting
only original LF/CRLF representations. The paragraph is catalogue/pending-count
prose, no credential. Exact commit/path/rule/line fingerprints are added to
.gitleaksignore using the established reviewed-false-positive convention.
No file/rule/commit wildcard, detector, severity or scanner threshold is changed.
A full rerun and scanner negative controls remain required before push.

## Documentation impact

Update this receipt and current release references after actual publication.
Preserve historical task/test evidence and accepted progress. The roadmap must
remain Phase2/P2-10,11 of52 listed closures, null mandatory denominator/percentage.
Rollback must use the proven recovery set or reviewed forward repair for changed
schema; no old-image-only rollback across0032-to0038.

## Actual publication — completed 2026-12-09

Published at2026-12-09T17:49:39.210764Z under the maintainer authorization above.
Release `review-20261209-p210-eed686b`, exact source
`eed686b8e7587f980d89b449bfd72236c8c7f785`, schema `p210_0038`, review/synthetic.
The earlier pending-preparation paragraphs preserve their historical state and are
superseded by this receipt. This is application publication, not phase acceptance.

Immutable API image:
`sha256:d51a222bdbf8d8f54a4a50c31c0de779d074b25efe01c9cbad04d42a7766a603`.
Immutable web image:
`sha256:25b61286ab67333f010085bcc44ced52af7d5a2fd912e041a94fa2821a35a7cd`.
Full source and production-input labels were verified before promotion. The prior
b055940/schema0032 source, images and protected recovery material are retained.

### GitHub publication

99 local branch tips were atomically published and re-read from origin;24 other
local branches were already preserved there. No force update, deletion, branch
protection change or historical rewrite. Main fast-forwarded frombaa90b6 to the
release source after compatible integration; remote main was re-read and matched.
The accepted Observer and verified P2-01–10/P2-13 are integrated; old task branches
are preserved as historical work, not independently reimplemented or reaccepted.

Four dirty worktrees have separate source snapshots (original worktree/index/HEAD
preserved); none is merged into the runtime merely because it was backed up:

- `codex/local-snapshot-20261209-original-checkout` at e7a96c0.
- `codex/local-snapshot-20261209-p009-provider-comparison` at d68f46b.
- `codex/local-snapshot-20261209-p123-manual` at d11155c.
- `codex/local-snapshot-20261209-p125-bounded` at2e7d047.

Ignored credentials, private operator records, databases, logs and build artifacts
are excluded from source backup and GitHub. No GitHub Actions pass is claimed.

### Validation and preservation evidence

Native Linux, frozen dependencies, intended release source:

| Actual command/procedure | Result |
| --- | --- |
| `python scripts/ci-check.py python` | Exit0;1233 units/67.10s, no unit skips; mypy170 files; Ruff/format;167 repository cases with the existing Windows-current-user-DPAPI omission;22 bootstrap and26 infrastructure cases |
| `python scripts/ci-check.py web` | Exit0;134 tests in22 files, lint/typecheck, generated client/OpenAPI equivalence, production build |
| Complete backend/domain/schema/tests comparison to10668cf | No changed bytes;263 real restricted PostgreSQL/broker cases and prior clean/upgrade/privacy-restore evidence retain their recorded source and are not relabeled as newly executed |
| Gitleaks all fetched local branch history and scanner controls | Exit0, zero findings after the12 individually verified false positives; adjacent generic key and synthetic canary still rejected |
| Source-bound Docker runtime builds | Both final immutable images verified; Debian/system Psycopg and existing scanner policies retained |
| Existing guarded `review-stack.deploy` / `review-backup.backup_review` | Consistent encrypted pre-upgrade packet; actual isolated database/blob/config restoration and authorization comparison; proof captured2026-12-09T17:38:26.928765Z before migration |
| Guarded additive migration0032→0038 | Actual protected ledger/head verified; old32 migration files retained; no reset or SQL-timeout increase |
| Original-table/security fingerprints, before/after | All original rows, ownership, RLS, table ACLs and policies retained; exactly seven expected new tables, initially empty; exact scoped temporary probe excluded only during its lifecycle |
| Real private hosted OIDC/BFF/browser | Passed; periodic32-second revalidation, tab-return draft/filter/scroll preservation, foreign finance denial, Phase1=26/26, Phase2=11/52 and Observer |
| Real public HTTPS browser | Same complete checks passed with normal certificate validation; LAN/hairpin route, not an off-LAN authenticated claim |
| Final runtime/publication checks | Six healthy services; `/` and `/roadmap/`200; unauthenticated portal API401; issuer admin/metrics404; public `/metrics` redirects to login without metrics exposition |

The private source, build, quality, recovery, deployment, failed-trial, browser and
publication receipts are under the existing protected deployment records/review
base. `p210-publication-final.private.json` records the actual release; no secret,
credential, financial payload or private topology is copied here.

### Retained interrupted/failed preparation trials

The first production build regenerated tracked `apps/web/next-env.d.ts`; committed
projection validation correctly refused the drift before deployment. Only that
exact generated change was verified and restored from the selected Git blob in
the owned build checkout. Web was rebuilt with the clean source fingerprint; the
first wrongly bound image was never promoted. No source verification gate changed.

After actual migration/preservation, the inherited browser oracle still assumed
Phase1 was the current phase. Its overall-summary expectation and a mechanically
substituted P1-25 selector failed; a subsequent newly added current-phase read also
ran before the asynchronous progress content rendered. The helpers were corrected
to verify Phase1's own26-step label/P1-25 separately from current Phase2's11-step
summary, and await the rendered current evidence. All task counts, unique IDs,
rights/draft/session/refresh assertions remain. Failed runs are not passes; ingress
remained in maintenance until the complete private rerun passed. Guarded resume
rechecked source, schema, preservation, default-off settings, worker authority and
real metrics without repeating migrations or inventing new recovery evidence.

### Final operating state and limitations

Normal ingress restored using the exact owned host block; unrelated hosts/policies
unchanged. Full normal-TLS browser passed before healthy release/deployment markers
were published. The dedicated temporary probe is disabled, both grants revoked and
its passwords removed from operator escrow. Human passwords/grants are unchanged.
Two existing periodic service source pins now select the immutable release source;
three previously active timers and the scanner are restored with schedules intact.

No worker/RabbitMQ activation, provider processing, hosted privacy lifecycle,
live/customer data, new external-client authentication or new exposure. Phase2
analytics remain internal services until their planned HTTP/UI delivery. Mandatory
Phase1/2 totals remain null; no percentage, load/1M result or Phase2 acceptance is
inferred. Load tests remain maintainer-deferred. No P2-11 implementation follows.
For a failed future changed-schema release use the proven consistent restore or
reviewed forward repair; do not restart old images blindly over schema0038.
