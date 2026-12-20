# Roadmap and runtime reconciliation — 2026-12-20

Daily documentation upkeep only. Base main
`3aea9cb09803710583f6dc57477fa5971b753460`, clean isolated documentation branch
`codex/roadmap-audit-20261220`. Preserve the original checkout and the active
development branch. No development dispatch, code integration, acceptance
decision, deployment, metadata publication or environment change by this audit.

## Establish the actual published source first

The actual deployed `read_snapshot` already returns fresh source
`1bdb24c3ef00a45e6e97178dabddfbacf95cef49`, checkpoint P2-25, 49 completed,
2 in progress (P2-24, P2-30) and 1 pending (P2-52) out of 52 listed Phase 2
steps. Generated at 2026-12-20T08:53:15.970730Z; the existing successful sync
attempt is 2026-12-20T08:53:16.108496Z. This is ahead of main's 45 closures
and the [previous daily projection](ROADMAP_AUDIT_2026-12-19.md). Do not export
older main or refresh these valid timestamps just to record a daily visit.

Both healthy runtime markers identify `review-p225-progress-3da163c`, source
`3da163c8cd47eefe63a73f7ff9f11f9b556c669b`, released
2026-12-20T06:34:26.292308Z. The protected deployment state at
`/srv/fincopilot/deployment-records/3da163c-deployment-state.private.json`
records schema p229_0070 and true flags for private smoke, private metrics,
preserved existing data/security and empty worker state. All six current
services are healthy. These are original deployment records and observed
health, not those acceptance/migration/security tests rerun by this audit.
No complete CI or new authenticated-browser success is inferred.

The existing metadata receipt at
`/srv/fincopilot/deployment-records/p225-1bdb24c3-stage/receipt.json` records:

- Source 1bdb24c3; previous source 3da163c8.
- accepted: 49; runtime_unchanged: true.
- The same stage retains before-progress.json and before-sync-state.json.

This identifies the earlier metadata-only update separately from the preceding
application release. Runtime source 3da163c8 contains 48 closures. The later
1bdb24c3 revision changes only documentation, planning, public metadata and
manifest state; its P2-25 closure adds no runtime implementation.

## Accepted scope and outstanding work

Source branch `codex/p230-extended-sandbox` is clean at inspected commit
1bdb24c3. It descends from both the previous public ccab1977 and runtime
3da163c8. The audit uses its immutable commit in the owned worktree without
switching or modifying the active development checkout.

The P2-25 report now records explicit maintainer acceptance on 2026-12-20,
limited to isolated read-only Plaid through Quiltt. It reuses managed run 17
at `cc96d89553122b62d47ed88e99c217cbbad86894`: two accounts with balances,
33 transactions on two pages, unchanged replay after sign-in and confirmed
managed cleanup. The source-bound JSON distinguishes restricted direct-worker
execution from broker proof and does not verify a particular institution.

The maintainer's accepted option separates direct Plaid into PLD-DIRECT-01,
deferred outside the 52 listed Phase 2 steps and resumed only by explicit
assignment. The original failed checklist, uncertain direct Item, credential
and same-key questions remain recorded; none is converted into passing evidence.
P2-24/P2-52 retain outstanding integration evidence. Phase acceptance and
general portal activation are separate. This audit records that decision;
it does not make another acceptance decision or change the approved task count.

P2-30 now has actual hosted synthetic MX and Finicity read/replay evidence,
including managed cleanup and qualified observed history spans. Full lifecycle,
history attestation, notification and fallback obligations remain open, so
its status stays in_progress. P2-24 has additional synthetic presentation and
accessibility evidence but retains hosted journeys and catalogue reconciliation.
P2-52 is pending. Load/performance work retains its separate deferral.

These facts come from committed reports/acceptance metadata and existing
receipts. No new bank, financial-data, provider, billing or credential operation
is performed. Historical acceptance logs, reports and receipts are preserved.

## Verify and preserve the existing projection

The trusted main exporter/model are unchanged on the inspected source. Generate
from the clean committed tree, validate the typed snapshot, verify 86 Git-based
completed-task acceptance revisions as ancestors, and validate task paths,
known dependency references and an acyclic 94-task Phase 0–2 graph. The five
historical sealed Phase 0 digests retain their accepted meaning.

An initial Windows regeneration used the default locale. The semantic equality
check failed on seven text fields containing Unicode punctuation, while the
source digest matched. No candidate was published. Rerunning with
`python -X utf8` succeeds: every field matches the installed projection after
excluding only generated_at. This is a text-decoding issue in the local check,
not a live status/source mismatch. Document the explicit UTF-8 invocation for
future Windows exports; do not rewrite valid published metadata to match a
locale-corrupted candidate.

- Source content digest: `8c3269611110bf6d8f197139881db2863d04cd00fd8cb8f5e6a770a2cdc5563a`.
- Existing live snapshot SHA256: `9cde28895927fde662bb53b0129aa6b3735bc6877294d758d49969b55303aab9`.
- Phase 0: 16/16, completed; Phase 1: 26 listed closures, completed.
- Phase 2: 49 completed / 2 in_progress / 1 pending of 52; final task P2-52.
- All 94 visible task IDs, visibility [0,1,2], counting [0] and null Phase 1/2
  mandatory denominators/percentages agree exactly with committed source.

The existing fresh projection is correct. Leave progress.json, sync-state.json,
their previous valid pair, generation/sync timestamps and runtime markers intact.
No publication lock or replacement is needed for this read-only verification.
Normal TLS `/roadmap/` and `/observer` return HTTP 200 from the existing
LAN/hairpin path; this is not fresh off-LAN or authenticated-browser evidence.

Observed runtime images:

- API: `sha256:83d25de0a96d6a45176b1b17065dcbd0ee0ce2c0a2456359f8c96696598e3a65`.
- Web: `sha256:3f4998e2599f9d736ca0fd3c298785e557d943cb60734e10566413af6c745844`.

## Documentation impact and checks

Update README, ROADMAP, Phase 2 README and operations summaries to distinguish
49 public closures, 45 main closures and the 48-closure runtime source. Link
the immutable accepted branch's P2-25 report and PLD-DIRECT-01 backlog, without
copying its implementation or rewriting main manifests. Preserve older release
receipts as history. Add the Windows UTF-8 verification requirement to the
operations instructions. No app, database, issuer, worker, access/consent,
secret, infrastructure or schedule changes occur.

PLAN-03-001/PLAN-04-001 remain existing proposals; broader Phase 3 authoring stays
deferred. PLAN-P1-HISTORY-001/HIST-01–07 remain proposed. No new pack, phase
authorization or repeated unchanged provider follow-up is introduced.

Actual checks with project Python on Windows:

| Check | Result |
|---|---|
| Default-locale semantic comparison | Exit 1; seven punctuation fields differ; no publication |
| UTF-8 trusted `generate(...).validate_consistency()` and semantic comparison | Exit 0; exact committed source/digest and all semantic fields match live |
| Completed-task Git ancestry | Exit 0; 86 Git-based closure revisions are source ancestors |
| Manifest task paths, references and graph | Passed within inspection; 94 unique tasks and acyclic dependencies |
| Actual deployed reader, protected receipt/state and normal-TLS routes | Fresh 1bdb24c3/P2-25/49; markers healthy, six services healthy; both routes 200 |
| Final deployed-reader and byte/runtime preservation check | Exit 0; same fresh source, progress/sync/release/deployment hashes and all six container IDs/images/start times unchanged |
| `git diff --check` | Exit 0 |
| `python -X utf8 scripts/check_repository.py` | Exit 0; 1581 text files, no hygiene/link/heuristic secret-pattern errors |

Application suites are not rerun for documentation upkeep. Their upstream
results, skips, failures and scoped deferrals retain their original meaning.
