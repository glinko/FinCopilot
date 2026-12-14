# Documentation and roadmap audit — 2026-12-14

Scope: the existing daily upkeep, not development/provider execution, application
deployment or phase acceptance. Base main
`1981ecb76d58f009f85dff63d9946c293a31d814`; isolated documentation branch
`codex/roadmap-audit-20261214`. Preserve original dirty checkout, active local
P2-25 work and all unrelated worktrees. No infrastructure, schedule or secret change.

## Verified current source

Read the actual deployed projection/reader first: source
`6fe93859637fe62d3754878f75714205868a6651`, generated2026-12-14T09:40:31.069539Z,
Phase2/P2-39, stale=false. Phase0=16/16, Phase1=26/26, Phase2=27/52 listed closures;
P2-25/P2-41 remain in_progress and23 steps pending. All94 visible task IDs and final
P2-52 are retained. Phase1/2 mandatory denominator/percentage remain null; visibility
[0,1,2], counting[0]. No new acceptance or numerical phase approval.

Release/deployment markers agree on healthy `review-p225-progress-6fe9385`, same
exact source6fe9385, published2026-12-14T09:50:48.079763Z, schema `p225_0055`.
The [actual receipt](../P2-25_PROGRESS_PUBLICATION.md) and
[minimized evidence](../P2-25_PROGRESS_PUBLICATION_EVIDENCE.json) distinguish this
partial, default-off publication from provider/task/phase success. Native regression
uses the recorded mixed frozen revisions and exact unchanged-input proof; this
audit does not relabel it a new-head full rerun or green hosted CI/image audit.
Original failure, forward-resume, uncertainty and cleanup evidence is preserved.

Normal-certificate `/roadmap/` and `/observer` return200. API/web are healthy at
observed image IDs `sha256:5b44787ba0f1691ab625435e53cb0bd27af00d1fbe401b6e06198858d1616560`
and `sha256:629efc5aa8237e83a01dd9e4fac1cfc2c6bb75627177751610cd3a8eeb971cf4`.
These are read-only runtime observations, not new authenticated/off-LAN browser
or image-vulnerability tests. Existing publication/CI/provider follow-ups remain
visible and are not repeated as newly discovered incidents.

## Source and acceptance reconciliation

Compare the live projection to immutable6fe9385 manifests/public acceptance and
reports, then current main manifests. All94 task IDs/statuses match. All69 closed
entries have identical accepted metadata and source-bound reports.64 accepted Git
revisions are ancestors of6fe9385; five historical Phase0 sealed SHA256 digests
match explicit maintainer approval/CR closure records, not Git-object assumptions.
Main adds only reports/publication/runbook documentation after the runtime source.

The newer local P2-25 branch remains incomplete. No accepted closure or progress
denominator change justifies replacing the already correct published projection.
Do not publish newer failed/unverified provider work as accepted, create Items,
inspect tokens/financial payloads, retry provider calls or alter processing flags.
ADR-030 Sandbox custody was already accepted; do not ask again or present its old
pending checkpoint as current. Actual provider, cleanup, import/UI and mediated
route limitations remain separate from that resolved decision.

## Documentation correction and boundaries

README/ROADMAP and the phase README still led with the older P2-38 publication
or local-only/no-publication wording. Add current source-bound publication facts
and explicitly label original dated checkpoints historical. Update the automation
runbook's current source and resolved custody-decision wording. Do not rewrite
historical task/acceptance/publication evidence. The deployment runbook already
references the correct current release and remains unchanged.

The valid projection/sync pair is preserved; no metadata publication is needed.
No runtime image, container, database/realm, provider/capture/worker/privacy flag,
credential, access/consent contract, manifest, acceptance log, schedule or code is
changed. PLAN-P1-HISTORY-001/HIST-01–07 remain proposed. Phase2 remains in_progress;
planning/next-phase acceptance and load deferrals are not changed by this audit.

## Validation

Read-only exact-source/closure/ancestry checks exit0 as described above. Actual
deployed `read_snapshot(Path('/progress'))` exits0 and reports stale=false; both
canonical TLS GETs return200. `git diff --check` exits0. Existing
`python scripts/check_repository.py` exits0:1266text files, no link/hygiene/heuristic
secret-pattern errors. The change set contains documentation only. No full
application/financial regression, new hosted browser, scanner exception or
independent phase review is performed by this audit.
