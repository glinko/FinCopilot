# Phase02 Plaid task and closure numbering amendment

Date: 2026-12-08 (America/New_York). Status: maintainer-requested planning update;
validation, main integration and metadata publication pending.
Baseline: `d039ccb6cadb2ee944d10cdd02f25e597c63c44f`.
Owned branch: `codex/phase02-plaid-plan`; other worktrees preserved.

## Authority and scope

The maintainer explicitly requested moving the former P2-25 phase completion task
to P2-38 and assigning P2-25 to Plaid Sandbox integration. P2-26–37 are unchanged.
The Plaid task must apply the MX/Finicity-equivalent connection/data/lifecycle
checks, validate supplied keys directly and determine whether those same keys
can be used through Quiltt. All new repository material is in English.

This run prepares the task; it does not execute Phase02 or call provider APIs.
The supplied secret pair was placed in ignored local DPAPI CurrentUser-protected
configuration; no values are written to repository/public metadata. Vault status
was locked; no unlock or vault mutation was attempted. Encrypted local custody is
permitted by AGENTS.md Section10. No validity or connectivity claim is made.

## Changes and documentation impact

- Rename closure spec, manifest ID/report destination, current phase references and
  public description/summary/limitations from P2-25 to P2-38. Preserve original
  reports/publication receipts as historical evidence; their37-step facts are not
  rewritten. New graph has38 pending tasks with P2-38 last.
- Add the P2-25 spec with direct, mediated and same-key verdicts, every QMF-01–18
  case, eight Plaid-specific evidence groups, financial/security/privacy invariants,
  exact current authorization, protected credentials and mandatory cleanup.
- P2-23 explicitly covers P2-25; P2-24 integrates that scope before P2-38 review.
  No circular dependency or new counting/phase approval is introduced.
- Update current pack/phase/roadmap/provider links and focused projection test.
  Keep MODERN defaults, existing task acceptance and runtime release unchanged.
- Quiltt's current documentation enables Sandbox integration and explicitly
  describes own keys for Production. Same-key Sandbox support remains unverified;
  managed Plaid success is not evidence of supplied-key use. No Production test.

## Validation and publication

Windows checks at the staged planning revision:

- Task-local `validate-plaid.py`: exit0;38 unique pending tasks, complete acyclic
  closure graph,133 local links, English additions, unchanged P0/P1 acceptance and
  checkpoint, original reference hashes and compatible null-denominator projection.
- API `PYTHONPATH` set; root `.venv/Scripts/python.exe -m pytest
  tests/backend/unit/test_progress_snapshot.py -q -k 'not failed_sync_preserves'`:
  exit0;24 passed, one POSIX-lock case deselected,25.02s.
- Ruff check and format check for the progress tests: exit0.
- `python scripts/check_repository.py`: exit0;808 text files, six binary/large
  references skipped. `git diff --cached --check`: exit0.
- Supplied Client ID/secret absence scan of every tracked file: pass, values
  suppressed. Credential file ignored and DPAPI decryption verified locally without
  printing the contents. No provider credential or API test ran.

At implementation/planning commit `a9e4b6c3`, isolated Linux full progress tests:
exit0;25 passed/5.01s. Native `python -m unittest
tests.repository.test_roadmap_publisher -q`: exit0;17 tests/3.510s. This includes
real locks, Git source handling and publication rollback. The later report and
dependency-prose update changes no tested executable input. Record exact committed
metadata source after publication. No financial/provider implementation regression
is claimed for this planning update.

## Rolling-wave and handoff

Phase01 remains active with its current checkpoint and pending independent closure.
Phase02 is a draft pack; final reconciliation and execution authority remain
separate. Phase03 authoring stays deferred until Phase02 development. No change to
accepted ADRs, migration/schema, runtime images, scheduled control or public ingress.
Other agents must read the amended manifest/spec and protected custody instructions
before an authorized P2-25 implementation run.
