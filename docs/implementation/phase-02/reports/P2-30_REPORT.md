# P2-30 · MX and Finicity hosted verification

2026-12-18 · **in_progress** · codex/p230-hosted-evidence in p225-plaid.
Clean start 4d0e373f. [P2-29](P2-29_REPORT.md) accepted in 0c2ef6a6.
[P2-15](P2-15_REPORT.md) covers the authorized local API.
Implementation and tests 5f16c168133f80170c2e801fec7153623ed3b634.

## Current evidence

| Check | MX | Finicity |
|---|---|---|
| QMF-01, PROV-01 owned environment and schema | passed metadata | passed metadata |
| Dedicated Connector settings | confirmed by maintainer | confirmed by maintainer |
| No-charge terms including extended history | unconfirmed | unconfirmed |
| QMF-02/13 login, SDK exit, verified selection, import and second login | not_run | not_run |
| QMF-03–12 canonical reads, amounts, replay, history, scope, recovery, outage, enrichment and overlap | isolated P2-29 only | isolated P2-29 only |
| QMF-14 notification, QMF-17 same-attempt fallback | not_run | not_run |
| QMF-15 no disclosure | local checks only | local checks only |
| QMF-16 upgrade and restore | unchanged P2-29 evidence | unchanged P2-29 evidence |
| QMF-18 cleanup | local journal tested, no remote resources created | local journal tested, no remote resources created |

USR-05-AC1–3, USR-06-AC1–3, USR-07-AC1–3 and USR-18-AC1–3
remain open for each hosted route. No evidence of extended history,
upstream refresh, fallback or external deletion. No customer account,
session, bank credential, Profile or external notification receiver used.
Direct Plaid and load testing remain deferred. The older mediated Plaid
run is separate. Keep MX Enrichment off and FinGoal independent.

## Reconciliation and test procedure

The existing issuer launcher, private journal and import controller assumed
the prior mediated route. Three parallel work streams adapted those scripts
and their tests. Require the explicit launch choice to match the protected
intake twice, then pin the tenant, environment, Connector, configuration UUID,
reference and origin through bootstrap, activation, import and restart.
Reject drift before reads. No new SQL schema, public endpoint, worker
activation, permission, product, retention or identity change. Retain
ADR-016/018/019/020, canonical amounts and current consent checks.

1. Recheck the [dedicated Connector and rights](../../../providers/QUILTT_MX_FINICITY_CAPABILITIES.md)
   immediately before launch. The maintainer rechecked the settings. Browser control failed to initialize here.
   [MX](https://www.quiltt.dev/integrations/connectivity/mx) and
   [Finicity](https://www.quiltt.dev/integrations/connectivity/finicity)
   describe premium extended history. Public documentation cannot
   establish this account's entitlement. Stop on unknown cost or drift.
2. Use a new private directory per provider under the existing p225-hosted
   custody root. Prepare HostedFixture with a fresh nonce and tested revision.
   Supply the six established fields plus reviewed_sandbox through the
   private intake. Only pass the operator-verified origin, environment_id,
   connector_id, schema_sha256 and attestation flags to that object.
   The issuer assigns tenant, configuration and reference. Never pass keys
   on the command line. Use the API environment with current API and domain
   source roots on PYTHONPATH. Verify the tracked import module is readable
   by the container API account. Keep all private descriptors at 0600.
3. Run `python scripts/verify-tenant-identity.py --quiltt-hosted-run-dir <owned-directory> --quiltt-expected-origin MX`
   or use FINICITY separately. Use the existing interactive issuer flow,
   a new empty owned Profile and synthetic institution only. Verify consent,
   actual origin, complete inventory, scoped selection, canonical balances,
   history and idempotent repeat through the API and browser. Never treat
   separate runs as fallback. Do not change the Connector to force a failure.
4. Stop intake, drain and revoke sessions and reconcile only the recorded
   resource. If interrupted, retain the tested code and journal for
   `python scripts/verify-tenant-identity.py --quiltt-hosted-cleanup <owned-directory>`.
   Keep unresolved deletion pending. Do not roll back scripts until all
   owned runs have been reconciled. Restore the prior SDK pair only with
   new attempts disabled. No deployment or phase transition.

## Verification record

- Windows, `python scripts/verify-quiltt-capabilities.py --private-directory <protected-directory>`
  exited 0. Owned Sandbox metadata matched the P2-28 fingerprint.
- Standard Python CDN request got HTTP 403. Two direct curl HTTPS requests
  returned identical bytes different from both old pins. Reviewed the
  differences and rotated one pin. Local Chrome via the existing operator
  smoke harness loaded the pinned SDK under application CSP with all four
  methods and zero management requests. [Audit](../../../providers/QUILTT_CONNECTOR_SDK_AUDIT.md).
  This local test page does not exercise the Dashboard or a hosted bank.
- Windows and isolated Linux at 5f16c168, exit 0 on each, 245 tests and
  44 subtests. Linux first had 244 passes and one failure because the
  checkout created scripts/quiltt-hosted-import.py at 0600. Granted read
  on that tracked source only in the isolated clone and repeated. Native
  Linux journal restart tested for all three routes with simulated API
  ownership transfer. No change to private file modes.

```sh
python -m pytest -q -p no:cacheprovider --tb=no tests/repository/test_quiltt_hosted_carrier.py tests/repository/test_quiltt_hosted_fixture.py tests/repository/test_quiltt_hosted_import_carrier.py tests/repository/test_quiltt_hosted_import.py
pnpm --filter @fincopilot/web exec vitest run quiltt --maxWorkers=2
pnpm --filter @fincopilot/web run typecheck
pnpm --filter @fincopilot/web exec eslint src/lib/quiltt-sdk.ts
pnpm --filter @fincopilot/web exec prettier --check src/lib/quiltt-sdk.ts
```

Windows used --tb=short. Web checks exited 0 including 30 tests. Ruff
passed for the changed Python files. No new hosted bank evidence for
P2-23/24/38. Phase 3 planning remains unchanged.

Repository syntax scan, manifest graph, OpenAPI export and generated client
checks passed. The local projection retains P2-29 with 47 completed steps.

## Maintainer recheck and zero additional spend

The maintainer confirmed the dedicated settings and authorized only tests
with no additional charges. See [product bundling and cost checks](../../../providers/QUILTT_MX_FINICITY_CAPABILITIES.md).
No new Profile or bank link, no paid operation and no Dashboard edit.
The Linux custody directory contained zero pending run directories.
The prior mediated route's Connector ID is unsuitable. Confirm the public
ID of the dedicated Connector separately. No operator credential should be
sent through chat.

At 14eb1095 the four-file pytest command above passed on Windows and Linux,
255 tests plus 44 subtests per platform, exit 0. Windows used --tb=line.
Ten new cases passed the real issuer entry point a simulated prepared
intake with missing, null, false, numeric or string cost confirmation.
Both providers stopped before startup. No live provider was exercised.
Ruff passed. No change to the default-off runtime, database or API.
