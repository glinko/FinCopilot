# Roadmap audit and guarded metadata publication — 2026-12-19

Daily documentation upkeep only. Base main
`fae5bf0be9724ea601c62ad0c1d23ad167975086`, clean isolated documentation branch
`codex/roadmap-audit-20261219`. Preserve the original checkout and the active
P2-24 worktree. No development dispatch, code integration, acceptance decision,
infrastructure or schedule change occurs in this audit.

## Observed source and evidence

The actual deployed `read_snapshot` initially returns source
`4f08bd8cd1a34d665cb51160256e168df9699255`, checkpoint P2-28, fresh metadata,
46 completed, 5 pending and P2-25 in progress out of 52 listed Phase 2 steps.
The prior [publication audit](ROADMAP_AUDIT_2026-12-18.md) matches this source.
Both healthy release markers retain `review-p225-progress-b6e951a`, source
`b6e951af33ca9a96d1c5e49ff8ee73c46cea56cc`, released
2026-12-18T04:48:15.710589Z. The [application receipt](../P2-34_PUBLICATION.md)
records schema p233_0069 and 44 closures at release. Main still contains 45
closures through P2-51; its [metadata receipt](../P2-51_PUBLICATION.md) changes
neither runtime nor database. Historical acceptance logs remain unchanged.

The latest clean committed development source inspected is
`ccab1977492af0f67a9a793fdfb395ab521b3890`, branch
`codex/p224-synthetic-e2e`. It descends from the observed published source.
Main's later documentation-only audit is not used to replace this newer
implementation evidence. Export the immutable commit in the owned worktree,
without switching or editing the active development checkout.

- P2-29 closes isolated MX and Finicity ingestion with the existing source,
  configuration, access and consent constraints. Report source ad918950 has
  synthetic upstream, real PostgreSQL, exact-money, repair, signed-notification,
  broker and migration/restore evidence. It records the exact subset and skips,
  not a claim of a whole passing worker suite. Closure 4d0e373f is separately
  maintainer-accepted in the subsequent report; its public acceptance revision
  remains the tested ad918950 under implementer_verified. Hosted evidence is
  explicitly separate. No bank connection follows from this tick.
- P2-23 has explicit maintainer acceptance of report revision 9ad34c72, recorded
  in 6bf1f914. Its instrumentation and regression evidence identifies da96258b
  and 79e33e95, actual broker/database/browser results and corrected failed
  attempts. PERF-01 measurements and load tests are deferred by that decision.
  Do not claim measured performance, capacity, SLOs or completed hosted routes.
- P2-24 is in progress. Its integrated synthetic evidence and the newer six-persona
  presentation/keyboard tests do not close the outstanding criterion matrix.
  The source's report explicitly keeps it open. P2-30 is also in progress,
  with pre-consent/local evidence only and provider-specific hosted outcomes
  not_run. Existing entitlement/cost/support follow-up is not a new result.
  P2-25 retains its direct Plaid deferral. P2-52 remains pending.

These are inspected upstream source-bound reports, not application tests rerun
by this maintenance operation. Comparing 79e33e95 with ccab1977 under apps,
packages, workers, infrastructure and lockfiles finds only five web test files;
no later runtime-source change is presented as having passed the earlier tests.

## Frozen candidate and preservation checks

Use the trusted main exporter/model; their bytes are unchanged on the candidate
branch. Clean-tree `generate(...).validate_consistency()` succeeds. Verify every
Git-based completed-task acceptance revision as a source ancestor: 85 pass.
The five historical Phase 0 sealed digests retain their accepted meaning and
are preserved byte-for-byte in the old/new task tuples. Validate unique task
IDs, specification paths, known dependency references and an acyclic graph for
all 94 Phase 0–2 tasks. Phase 2 retains exactly 52 tasks and final P2-52.

- Source: `ccab1977492af0f67a9a793fdfb395ab521b3890`.
- Source digest: `c8d7612a1cee1e93942ab82bd0bbfba36f7bebced6df95354c96e6f7267b1377`.
- Snapshot SHA256: `b5fe0bd8b6b80da979c20fa5ba381214e3de3c6d9c9980aeeed5b9150d0c15b1`, 144167 bytes.
- Checkpoint P2-23: 48 completed, 3 in progress (P2-24, P2-25, P2-30), 1 pending (P2-52).
- Exact allowed closure changes: P2-23 and P2-29, pending to completed with acceptance.
- Exact allowed start changes: P2-24 and P2-30, pending to in_progress with no acceptance.
- All earlier closures and Phase 0/1 status/acceptance tuples are unchanged.
  All 94 visible IDs, visibility [0,1,2] and counting [0] are preserved.
  Phase 1/2 mandatory denominators and percentages remain null.

The checkpoint names the latest accepted step reflected by the source. Moving
from P2-28 to P2-23 does not roll back source ancestry or completed work.
No phase acceptance or new denominator is inferred from 48 listed closures.

## Actual metadata-only publication

Dry run passes the candidate through the actual deployed parser, checks exactly
the four permitted transitions, retains prior closure evidence and exercises an
intentional isolated partial-pair failure/restoration probe. Acquire the existing
operation lock and then sync lock, recheck the prior source and six healthy
services, archive the valid old pair, and replace only progress.json and
sync-state.json. Failed postconditions restore the previous valid pair.

Published 2026-12-19T14:03:18.643601Z. Protected old pair, candidate and receipt:
`/srv/fincopilot/deployment-records/roadmap-audit-20261219-140315`
(directory 0700, retained files 0600). Actual deployed reader confirms
ccab1977/P2-23/48 of 52 and stale=false. Normal TLS `/roadmap/` and `/observer`
return HTTP 200. These are route checks from the existing LAN/hairpin path,
not fresh authenticated, off-LAN or physical-device browser evidence.

Both release/deployment marker hashes and all six container identities, images
and start times are unchanged. The healthy runtime remains b6e951af with:

- API: `sha256:21d0c3c79c06313f892bbc6db1ae8f17df01bdfeb81d2ec80fbc19c6d3b230ff`.
- Web: `sha256:045a35b9e08131b0fa613ad88551e5d98305da15affff613eb3236fa4ee9157e`.

No app deployment/restart, migration, issuer mutation, operator grant, provider
or worker activation, financial-data query, credential or schedule change.

## Documentation impact and validation

Update README, ROADMAP, Phase 2 README and operations summaries to distinguish
48 public closures, 45 main closures and the 44-closure runtime release scope.
Use immutable source links for reports that remain outside main. Preserve main
manifests, acceptance logs, original reports and historical publication receipts.
PLAN-03-001/PLAN-04-001 remain existing proposals; broader Phase 3 authoring stays
deferred. PLAN-P1-HISTORY-001/HIST-01–07 remain proposed. No new planning pack,
phase work, acceptance or repeated unchanged external follow-up is introduced.

Actual checks with project Python on Windows unless noted:

| Check | Result |
|---|---|
| Trusted clean-tree `generate(...).validate_consistency()` | Exit 0; frozen committed source, 48/52 and unchanged unset percentages |
| Acceptance ancestry and manifest graph/path/reference check | Exit 0; 85 Git-based closures and 94 unique tasks with acyclic dependencies |
| `python artifacts/roadmap-20261219/run-publish.py` | Exit 0; deployed parser, exact changes and isolated prior-pair probe |
| Same frozen publisher with `--publish` | Exit 0; actual receipt above, fresh live reader, TLS 200, runtime unchanged |
| `git diff --check` | Exit 0 |
| `python scripts/check_repository.py` | Exit 0; 1580 text files, no hygiene/link/heuristic secret-pattern errors |

Application suites are not rerun for documentation upkeep. Their upstream
results, skips, deferred measurements and external-evidence limits remain intact.
