# Roadmap reconciliation and review-state publication — 2026-12-21

Daily documentation upkeep only. Base main
`27e586a4b5c96f8a3cc13a05f67cff701be34f17`, clean isolated documentation branch
`codex/roadmap-audit-20261221`. Preserve the original checkout and active review
worktree. No task dispatch, code integration, phase acceptance or app deployment
is performed by this audit.

## Establish the actual published source first

The actual deployed `read_snapshot` initially returns fresh committed source
`b4d864b275344667deae463daf674de1540dd537`, checkpoint P2-24, 50 completed,
P2-30 in_progress and P2-52 pending out of 52 listed Phase 2 steps. Generated
2026-12-21T07:20:15.273069Z; successful sync at 07:20:15.292643Z. Phase 0
retains 16/16 and Phase 1 retains 26 listed closures, both completed. Phase 1/2
mandatory denominators and percentages remain null.

Both healthy release markers retain `review-p225-progress-3da163c`, source
`3da163c8cd47eefe63a73f7ff9f11f9b556c669b`, released
2026-12-20T06:34:26.292308Z. Recorded schema p229_0070 and 48 closures at
application release are unchanged. See the [previous runtime audit](ROADMAP_AUDIT_2026-12-20.md).

Main now integrates the previously separate implementation and has 50 closures.
P2-24's report records maintainer acceptance of d3504a0f on 2026-12-21 for
synthetic integration. Its 36 Owner selections and targeted accessibility
results retain their source/criterion limits; unconfirmed hosted capabilities
remain in P2-30. Direct Plaid is deferred under PLD-DIRECT-01. Main 27e586a4
adds test formatting only. Historical reports and acceptance logs are retained.

The separate P2-52 report at e0c0ddb1 records the preceding metadata-only
publication of b4d864b2: operation/sync locks, installed reader, 50 closures,
unchanged six-service runtime/markers and public route 200. That is the
earlier operation, not a fresh application rollout by this audit.

## Already-started phase review

The maintainer accepted P2-24 and explicitly requested parallel P2-52 review
while P2-30 stays open. Branch `codex/p2-52-completion-review` is clean at
`e0c0ddb164c903f20bc4d467972b36c94df4245b`, a descendant of the observed public
source. Its manifest has P2-52 in_progress and review_required true. Its report,
52-step evidence index and finance/access/provider handoffs explicitly withhold
phase acceptance. The report retains outstanding provider proof, deferred direct
and performance work, CI image findings and the named phase-closure decision.
No missing or failed evidence is converted to passing.

The review branch adds two isolated browser drivers and review documents, not
runtime code. Its paired staff/grant/revocation checks retain their source,
skips and open-Classic-tab limitation. These are inspected upstream report
claims, not independent phase review or browser tests rerun by this upkeep.
Main still lists P2-52 pending until the separate branch is integrated.

The existing b4d864b2 projection correctly contains the 50 accepted closures,
but its pending P2-52 no longer describes the already-started authorized review.
Publish only that start state from the newer committed source. This is neither
a timestamp-only refresh nor a new task assignment. No step closes here.

## Frozen candidate and guarded publication

Use the trusted current main exporter/model, unchanged on the candidate, with
`python -X utf8`. Clean-tree `generate(...).validate_consistency()` succeeds.
All 87 Git-based completed-task acceptance revisions are source ancestors.
The five historical Phase 0 sealed digests preserve their accepted meaning.
Validate all 94 task specification paths, known normal/start dependency
references and the acyclic graph. Phase 2 retains 52 tasks and final P2-52.

- Source: `e0c0ddb164c903f20bc4d467972b36c94df4245b`.
- Source content digest: `1c6ab21d831e6c404e8611fbe9a17aa84f5b549ae422c45d0176788b021e30a4`.
- Snapshot SHA256: `c94ba18a44015577afbc765191f8675c79700e7a966a40c343803a22a4ee2da2`, 144765 bytes.
- Checkpoint stays P2-24, the latest accepted step; 50 completed and 2 in_progress.
- Exact allowed state change: P2-52 pending to in_progress, with no acceptance.
- All existing closure/acceptance tuples, all 94 visible IDs, Phase 0/1 tuples,
  visibility [0,1,2], counting [0] and unset Phase 1/2 denominators/percentages
  are unchanged. Phase 2 remains in_progress and unaccepted.

Dry run validates frozen bytes using the actual deployed parser, verifies the
exact one-task start transition and six healthy services, and exercises an
isolated intentional partial-pair failure/restoration probe. Acquire operation
lock then sync lock, require the exact prior source, archive the valid old
progress/sync pair and replace only those two metadata files. Failed
postconditions restore the prior valid pair.

Actual publication: 2026-12-21T14:06:02.617784Z. Protected previous pair,
candidate and receipt: `/srv/fincopilot/deployment-records/roadmap-audit-20261221-140600`
(directory 0700, retained files 0600). Receipt has advanced_steps empty and
started_steps containing only P2-52. The deployed reader confirms fresh
e0c0ddb1/P2-24/50 of 52, with P2-30 and P2-52 in_progress and no gate acceptance.
Normal TLS `/roadmap/` and `/observer` both return HTTP 200. These are existing
LAN/hairpin route checks, not new authenticated/off-LAN browser evidence.

Both release/deployment marker hashes and all six container identities, images
and start times are identical before/after. Runtime remains 3da163c8, with:

- API: `sha256:83d25de0a96d6a45176b1b17065dcbd0ee0ce2c0a2456359f8c96696598e3a65`.
- Web: `sha256:3f4998e2599f9d736ca0fd3c298785e557d943cb60734e10566413af6c745844`.

No app deployment/restart, database/issuer mutation, authority grant, provider
or worker activation, financial-data query, secret or schedule change.

## Documentation impact and validation

Update README, ROADMAP, Phase 2 README and operations summaries to separate
50 main/public closures, P2-52 review on its separate branch, and the 48-closure
runtime release. Mark the earlier 45-closure P2-51 publication as historical.
Keep main manifests, acceptance records, source reports and old receipts intact;
link the immutable review branch instead of merging its test implementation.

PLAN-03-001/PLAN-04-001 remain existing proposals. The P2-52 handoff is review
input, not authorization for broader Phase 3 authoring or another phase.
PLAN-P1-HISTORY-001/HIST-01–07 remain proposed. No new pack, phase acceptance,
new task or repeated unchanged external follow-up is introduced.

Actual checks with project Python on Windows unless noted:

| Check | Result |
|---|---|
| Trusted UTF-8 `generate(...).validate_consistency()` | Exit 0; clean committed source, 50/52, gate in_progress without acceptance |
| Acceptance ancestry and specification/dependency graph | Exit 0; 87 Git-based closure revisions and 94 tasks, acyclic normal/start dependencies |
| `python -X utf8 artifacts/roadmap-20261221/run-publish.py` | Exit 0; deployed parser, exact P2-52 start and isolated prior-pair probe |
| Same frozen publisher with `--publish` | Exit 0; actual receipt above, fresh reader, TLS 200, unchanged markers/runtime |
| `git diff --check` | Exit 0 |
| `python -X utf8 scripts/check_repository.py` | Exit 0; 1605 text files, no hygiene/link/heuristic secret-pattern errors |

Application suites are not rerun for documentation upkeep. Upstream tests,
skips, failures and explicit scoped deferrals retain their original meaning.
