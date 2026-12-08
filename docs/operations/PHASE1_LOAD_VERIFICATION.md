# P1-25 isolated load verification

Current instruction2026-12-08: the maintainer deferred further load testing on
the current limited host. The commands below are retained for a later explicitly
resumed run on a representative environment. Do not start them automatically.
Keep prior failed API receipts and the unexecuted1M profile distinct from passing
functional/security evidence; see the [report](../implementation/phase-01/reports/P1-25_REPORT.md).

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

The API profile defaults to **one shared BFF session across50clients**. An explicit
API-only `--api-session-count 50` adds a separately labelled control using50
distinct valid BFF sessions for the same authorized actor and selected tenant.
The fixture creates those signed test-identity sessions and selects their tenant
before measurement and diagnostic spies; this is not50users or50real IdP logins.
Each client sends its own matching cookie/headers. The fixed50requests,10krows,
privacy/source/consent checks, original SLO and strict assertions remain intact.
The private receipt records only selected/distinct session counts and separate
session setup duration; cookies, headers and tokens never enter measurements.
The post-burst probe uses the fixture client's final session with its own headers
and remains outside the sealed50request counts, percentiles and stage snapshot.

```sh
python3 scripts/verify-phase1-load.py --profile api --api-session-count 50 \
  --output /srv/fincopilot/deployment-records/p125-api-distinct-sessions.private.json
```

Retain the original shared-session result and a new receipt for this diagnostic
control. A passing distinct-session control does not replace a failed original,
establish network/TLS latency or disable global privacy admission. Source-binding
and all resource/time limits remain unchanged; fresh capacity must match the
merged source before any later aggregate run.

The25k `profile` defaults to PostgreSQL1280MiB and tmpfs1024MiB, requiring
current available memory of at least2048MiB. Both `--postgres-memory-mib` and
`--tmpfs-mib` may be set explicitly together for that profile: memory must cover
tmpfs plus256MiB, and available memory must cover memory plus768MiB. Other
non-aggregate profile defaults remain768/512MiB.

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

The default `--budget-model conservative` preserves the original capacity
receipt's complete conservative floor, including its all-WAL-unrecycled
projection. It does not silently adopt a smaller estimate.

After the approved test-only fit review, `--budget-model checkpoint-bounded` is
an explicit **aggregate-only** alternative. Its exact integer planning floor is:

```text
baseline_database_bytes + projected_relation_growth_bytes
+ ceil(projected_relation_growth_bytes / 10) + 192MiB
```

This is a planning estimate, not a guaranteed filesystem bound. Only that owned
nonce PostgreSQL command sets max_wal_size64MiB/min_wal_size32MiB, keeps32MiB
shared_buffers/20connections and fsync/full_page_writes on. The case must actually
verify those settings, archive_mode off and zero replication slots; expected
configuration in the host receipt is not evidence of actual settings. No other
profile or review instance receives these overrides. Shared test geometry uses
50-row protected reference/EXPLAIN pages and10-row setup batches; SQL/task/pool
limits and financial/workload counts stay fixed.

For the proposed3000MiB tmpfs/3256MiB PostgreSQL trial, the unchanged aggregate
preflight requires at least4280MiB currently available memory, and the selected
measured floor must fit3000MiB. Example explicit syntax, requiring those actual
conditions at execution:

```sh
python3 scripts/verify-phase1-load.py --profile aggregate \
  --budget-model checkpoint-bounded \
  --capacity-receipt /srv/fincopilot/deployment-records/p125-capacity.private.json \
  --postgres-memory-mib 3256 --tmpfs-mib 3000 \
  --output /srv/fincopilot/deployment-records/p125-checkpoint-aggregate.private.json
```

The operator separately monitors real host MemAvailable and aborts only the
owned test process below768MiB, preserving existing live services. No swap,
VM resize, storage provisioning or production configuration change is implied.
Passing the preflight does not guarantee fit or complete this measurement.

PostgreSQL retains its existing0.5CPU limit by default for every profile.
`--postgres-cpus 1.0` is an explicit **aggregate-only** option on the existing
authorized host: the fresh preflight requires at least4logical CPUs and a
one-minute host load average strictly below `logical_cpus - 1`. Unknown CPU/load
capacity fails closed. Memory/tmpfs/reserve guards above remain unchanged.
Only this run's nonce-owned PostgreSQL service receives the1.0CPU override;
other services, default Compose files and the review instance remain unchanged.
The private receipt records selected `postgres_cpus` and actually inspected
`HostConfig.NanoCpus` as `postgres_nano_cpus`; a mismatch fails before pytest.
The inspection selects that numeric property only, without container environment
or secrets. Keep the selected CPU, host load and measurement geometry explicit
when comparing timings; an extra CPU does not establish a successful1M run.

Example explicit option, added to the preceding guarded aggregate command:

```sh
python3 scripts/verify-phase1-load.py --profile aggregate \
  --budget-model checkpoint-bounded --postgres-cpus 1.0 \
  --capacity-receipt /srv/fincopilot/deployment-records/p125-capacity.private.json \
  --postgres-memory-mib 3256 --tmpfs-mib 3000 \
  --output /srv/fincopilot/deployment-records/p125-one-cpu-aggregate.private.json
```

This selects a test-process quota within the existing host; it provisions no VM,
platform, paid service or additional infrastructure. SQL, pool and task deadlines
and all target row counts/oracles remain unchanged.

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
