# Roadmap audit and guarded metadata publication — 2026-12-18

Daily documentation upkeep, not development dispatch. Base main
`ceb2d2724528a181b72ce5e54fb5cd391be35470`, clean isolated documentation branch
`codex/roadmap-audit-20261218`. Preserve the original dirty checkout and active
P2-29 branch. No implementation code, manifest or acceptance record is merged
by this audit; no task or phase is accepted here.

## Observed source, acceptance and runtime

Strict SSH through `fincopilot-dev` reaches the existing review VM at
192.168.88.56, using its previously trusted host identity. The actual deployed
`read_snapshot` initially returns fresh source ceb2d272, checkpoint P2-51,
45 completed, 6 pending and P2-25 in progress out of 52 listed Phase 2 steps.
This matches main's manifest and source-bound P2-51 maintainer acceptance.
Historical acceptance logs and previous receipts are preserved.

Both healthy runtime markers identify `review-p225-progress-b6e951a`, source
`b6e951af33ca9a96d1c5e49ff8ee73c46cea56cc`, released
2026-12-18T04:48:15.710589Z. The [application receipt](../P2-34_PUBLICATION.md)
records schema p233_0069 and 44 closures at release, plus migration/recovery,
permissions, browser evidence and the actual CI limitations. Later
[P2-51 publication](../P2-51_PUBLICATION.md) advances metadata only to 45.
The latter existing receipt is mirrored verbatim from source 4f08bd8c;
SHA256 `68b4b1a2739366876e274683eda54ae3e516f5c91c0f729d66ebffedad36b339`.
Its references to main and publication describe the original operation, not
an application rollout performed by this audit.

Clean committed source `4f08bd8cd1a34d665cb51160256e168df9699255` on
`codex/p228-quiltt-capabilities` descends from the observed live source.
Its P2-28 report and public acceptance record identify maintainer acceptance
of a6fe38fc. Code/tests cc8aaef0 have source-bound unit/type/lint evidence;
the report also identifies unchanged baseline PostgreSQL/worker checks and
retains the initial mypy failure and actual Windows skip. These are report
evidence, not tests rerun during maintenance. The accepted scope is capability
contracts: schema support is distinct from configuration, cost, actual history,
bank connection and route acceptance. The dedicated Sandbox Connector and
integrations must be rechecked before any test bank connection. No fresh
Dashboard observation or external provider operation is claimed here.

The active P2-29 branch has newer implementation commits and uncommitted
closure/planning edits. It is excluded; its worktree is neither cleaned nor
modified. No P2-29 tick is inferred from tests or an unfinished report.

## Frozen projection and publication

The trusted main exporter and model are unchanged between main and the
candidate. Generate from the clean detached committed source using the
trusted exporter, then call `validate_consistency()`. All 83 Git-based
completed-task acceptance revisions are ancestors. Historical Phase 0 sealed
digests retain their existing accepted meaning and are not treated as Git IDs.
The Phase 2 manifest has 52 unique tasks, an acyclic intra-phase dependency
graph and final P2-52. No dependency or status is edited.

- Source: `4f08bd8cd1a34d665cb51160256e168df9699255`.
- Source digest: `799636e2ae899f88b5b1d7042e2eb7c2844249b2bfe5c1b449b5a9122614c589`.
- Snapshot SHA256: `0fa9b256cef740ad07ea00414b92c77c1a61350077b4e877feae3df2ce418d39`, 142820 bytes.
- Checkpoint P2-28: 46 completed, 5 pending and P2-25 in progress of 52.
- Pending: P2-23, P2-24, P2-29, P2-30 and P2-52.
- Only P2-28 changes closure/acceptance. Prior closures, Phase 0/1 tuples,
  all 94 visible task IDs and final P2-52 remain intact. Visibility [0,1,2],
  counting [0] and null Phase 1/2 mandatory denominators/percentages are retained.

The actual deployed parser accepts the frozen candidate. Dry run verifies
the exact one-step advancement, healthy six-service runtime and an isolated
intentional partial-pair failure/restoration probe. Under the existing operation
and sync locks, recheck the prior source and archive the valid progress/sync
pair before replacing only those two metadata files. Failed postconditions
restore the previous pair.

Actual publication: 2026-12-18T14:07:22.108027Z. Protected old pair, candidate
and receipt: `/srv/fincopilot/deployment-records/roadmap-audit-20261218-140719`
(directory 0700, retained files 0600). The live reader confirms committed
4f08bd8c/P2-28/46 of 52, stale=false. Normal TLS `/roadmap/` and `/observer`
return HTTP 200. These are LAN/hairpin route checks; they do not replace the
earlier authenticated browser evidence or claim fresh off-LAN verification.

Both marker hashes and all six container IDs, images and start times are
identical before/after. Runtime remains healthy b6e951af with these images:

- API: `sha256:21d0c3c79c06313f892bbc6db1ae8f17df01bdfeb81d2ec80fbc19c6d3b230ff`.
- Web: `sha256:045a35b9e08131b0fa613ad88551e5d98305da15affff613eb3236fa4ee9157e`.

No app deployment/restart, database/issuer modification, provider or worker
activation, authority grant, financial-data query, secret or schedule change.
Main keeps 45 closures; public metadata includes the separately accepted
P2-28 branch. The checkpoint identifies the latest reflected step and does
not imply a numeric or source-ancestry rollback.

## Documentation impact and validation

Update README, ROADMAP, Phase 2 README and operations summaries to distinguish
46 public closures, 45 main closures and the 44-closure runtime release scope.
Mirror the existing P2-51 publication receipt without editing its history.
Keep implementation manifests, acceptance logs and prior audit reports intact.
PLAN-03-001/PLAN-04-001 remain existing proposals; the conservative listed-item
preparation threshold is already crossed. Broader Phase 3 authoring remains
deferred, and no new phase work is authorized. PLAN-P1-HISTORY-001/HIST-01–07
remain proposed. Provider, load and CI follow-ups retain their recorded scope.

Actual checks, with project Python on Windows unless stated otherwise:

| Check | Result |
|---|---|
| Trusted clean-tree `generate(...).validate_consistency()` | Exit 0; exact committed source, 46/52, preserved unset percentages |
| Git acceptance ancestry and Phase 2 graph check | Exit 0; 83 Git-based closures, 52 unique tasks, acyclic graph |
| `python artifacts/roadmap-20261218/run-publish.py` | Exit 0; actual deployed parser, exact P2-28 change, previous-pair probe |
| Same frozen publisher with `--publish` | Exit 0; actual receipt above, fresh live reader, TLS 200, runtime unchanged |
| Initial `python scripts/check_repository.py` before audit file creation | Exit 1; five links to this not-yet-created audit; corrected by creating this file |

Final `git diff --check` exited 0. Final
`python scripts/check_repository.py` exited 0: 1579 text files, no hygiene,
link or heuristic secret-pattern errors. Application suites are not rerun for documentation upkeep;
upstream task and CI evidence retain their original results and limitations.
