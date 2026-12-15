# Review publication · 2026-12-15

At 07:54:49 UTC the review/synthetic portal moved from 6fe9385 to
`review-p225-progress-d1e522d` from the working branch
`codex/p2-25-plaid-integration` at d1e522dc3110efcb4ecf69f88bdae3f70d8c195c.
API and web source fingerprints matched the tested d0c9b2c builds.
This publication does not merge main or close P2-25, P2-42 or Phase 2.

## Procedure and evidence

- Reclaimed 26 unused build cache entries under lock. Kept images, containers
  and volumes. Free space increased from 2.15 to 4.234 GB.
- Ran the guarded operator release driver `deployment-records/d1e522d-deploy.py`
  with temporary maintenance limited to the review host. Verified encrypted
  backup restoration before migration. The upgrade from p225_0055 to p225_0059
  preserved existing facts and security state. Six added tables were empty
  with forced row security. Recovery requires matching application and database
  revisions and a verified restore under maintenance.
- Private and public browser checks passed including 32 seconds of polling,
  tenant switching, reviewer and observer checks. The roadmap showed 29/52
  through the P2-41 checkpoint. Disabled temporary probes, revoked their
  grants and removed temporary passwords. All six services healthy and three
  timers active after reopening.
- Home and roadmap returned 200, anonymous portal projects 401. Login reached
  the public identity form with registration available. Restored registration
  in the regenerated inactive seed to match the existing active realm.
- No new issuer module, delivery service, privileged worker or bank access
  enabled. The separate contact notice experiment is excluded from this release.
  Load testing remains deferred.

[Branch CI](https://github.com/glinko/FinCopilot/actions/runs/49490269524)
reported a failing image scan (API 64 high, 0 critical). Thresholds unchanged.
This is review-only evidence and carries no production readiness claim.
Quality, isolated browser and PostgreSQL/worker checks passed. The required
aggregate failed because the scanner failed.
