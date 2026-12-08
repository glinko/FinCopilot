# P1-25 isolated load verification

`scripts/verify-phase1-load.py` selects one exact case from `p125_load_cases.py`.
Run it only in a clean committed Linux checkout on the existing authorized test
host. It never reads a live `.env`, provisions a VM, runs a second profile or
changes SQL/task/pool timeouts. The existing backend-verification lock serializes
it with backend/worker/browser verification; do not nest it under that lock.

Prepare a private operator-owned mode0700 evidence directory outside Git, for
example the existing sibling `deployment-records`. Every output name must be new.
The harness creates mode0600 receipts. Do not publish receipts or raw pytest logs.

First run the capacity profile, using the existing golden PostgreSQL limits:
768MiB memory and512MiB tmpfs, with at least1.5GiB currently available memory.

```sh
python3 scripts/verify-phase1-load.py --profile capacity \
  --output /srv/fincopilot/deployment-records/p125-capacity.private.json
```

By default the harness builds a nonce-tagged test image. `--image sha256:<id>`
may reuse an existing immutable test image; all installed API/domain Python and
test/fixture hashes still must match the checkout exactly. The strict evidence
validator runs from the current hash-bound checkout source inside the runner;
a stale validator copied into the image is never used for these profiles.
Source must be committed and clean. Rebuild after relevant changes. No image
inspection label alone substitutes for those installed-source checks.

The capacity test measures10,000 canonical synthetic records, relation/index/WAL
growth and a conservative1M planning envelope. This is setup/capacity evidence,
not provider ingestion throughput. Its numeric receipt is copied out before
cleanup. `passed` additionally requires exact JUnit identity, zero skips/xfails,
database-down readiness503/liveness200 and verified removal of nonce-owned
containers/internal network. An interrupted/pending/failed receipt cannot
authorize the1M profile.

Run other profiles separately, with a new receipt path for every attempt:

```sh
python3 scripts/verify-phase1-load.py --profile profile --output /srv/fincopilot/deployment-records/p125-profile.private.json
python3 scripts/verify-phase1-load.py --profile connections --output /srv/fincopilot/deployment-records/p125-connections.private.json
python3 scripts/verify-phase1-load.py --profile webhooks --output /srv/fincopilot/deployment-records/p125-webhooks.private.json
python3 scripts/verify-phase1-load.py --profile api --output /srv/fincopilot/deployment-records/p125-api.private.json
```

`webhooks` adds the existing pinned real RabbitMQ overlay and least-privilege
worker login; it requires1.75GiB available memory. The exact case starts its real
notification CLI. Other profiles use the restricted DB-only worker alias without
pretending to have a broker. Networks are internal and have no published ports;
PostgreSQL/Redis/RabbitMQ data lives only in this run's tmpfs resources.

The1M aggregate profile never runs automatically. Inspect the successful capacity
receipt first. Supply an explicit PostgreSQL memory limit and tmpfs budget in
MiB; tmpfs must cover the measured planning envelope, memory must exceed tmpfs
by256MiB, and current available memory must cover that limit plus1GiB runner/host
reserve. A budget that does not fit stops before creating containers. Example
syntax (replace both numbers with the measured fitting operator budget):

```sh
python3 scripts/verify-phase1-load.py --profile aggregate \
  --capacity-receipt /srv/fincopilot/deployment-records/p125-capacity.private.json \
  --postgres-memory-mib <measured-memory-budget> --tmpfs-mib <measured-volume-budget> \
  --output /srv/fincopilot/deployment-records/p125-aggregate.private.json
```

Capacity receipt fixture and validation-source digests must match the current
checkout. The planning envelope is explicitly an estimate, never a mathematical
filesystem bound or permission to resize the VM. If no current budget fits,
retain the measurements and request a concrete resource decision.

Default process budgets: capacity/connections/webhooks/api900s, profile1800s,
aggregate10800s. `--process-seconds` accepts60..14400s for the selected workload.
The runner lifetime is that budget plus180s for evidence and cleanup; cleanup
commands remain bounded. These are whole-process budgets, not SQL timeout
increases. Failure diagnostics retain only closed structural types, never raw
assertions, SQL, CSV/provider values or credentials. Existing full backend and
worker regression commands and mandatory evidence gates remain unchanged.

Repository-only verification (no Docker or external resources):

```sh
python -m unittest discover -s tests/repository -p test_phase1_load_harness.py
python -m unittest discover -s tests/repository -p test_ci_pytest_evidence.py
```

This runbook supplies commands, not a claim that any native load profile passed.
