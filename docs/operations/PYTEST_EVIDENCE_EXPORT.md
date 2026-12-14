# Retaining source-bound pytest evidence

JUnit export is opt-in. The existing verification commands, strict profiles,
SQL/task limits, isolated services and cleanup checks remain unchanged.
Prepare an existing direct operator-owned mode0700 directory outside Git, then
run from a clean committed checkout:

```sh
python3 scripts/verify-backend.py --isolated-only --evidence-dir /srv/fincopilot/deployment-records/p125-evidence
python3 scripts/verify-workers.py --evidence-dir /srv/fincopilot/deployment-records/p125-evidence
```

The optional exact task profile (35 cases at P2-02: existing manual import/privacy
regressions plus 22 analytics scope and five revocation/SQL-privilege/rollback cases) also supports export:

```sh
python3 scripts/verify-backend.py --isolated-only --task-checks --evidence-dir /srv/fincopilot/deployment-records/p125-task-evidence
```

Every intended output name is checked before image builds. Existing files or
symlinks cause refusal; exports never overwrite a prior attempt. Use a new
private directory for another run. No directory/service/VM is provisioned by
this option. Files are mode0600 and use exclusive creation.

Each successful strict profile produces `<profile>.xml` and
`<profile>.receipt.json` before its runner/database are destroyed. Backend files
are separate for current, golden, clean, recovery, privacy-restore, or task-checks;
workers exports `workers.xml`. A checkpoint XML does not itself prove later
dump/restore operations or the whole command succeeded. Preserve the harness's
separate recovery, readiness and cleanup evidence.

Sanitization runs inside the isolated runner after the existing strict validator
has succeeded. Only suite counters, testcase classname/name/time and the exact
permitted backend-current broker skip remain. No stdout/stderr, properties,
paths, hostnames, assertion diagnostics, SQL or financial payloads are copied.
Original and sanitized reports pass the identical current profile validator;
case counts and identities must match. Host transport is revalidated too.

The receipt binds the clean Git40-character revision, SHA256 of its tracked-tree
inventory, exact validator source, sanitized XML and identities. The existing
installed-image source checks remain separate proof. Source changes during a run
prevent export. A failed or missing strict profile produces no successful export.
An interrupted two-file write may leave an unpaired file; do not use it as evidence.

Before using retained XML for the F1 matrix, call
`pytest-evidence-export.py:verify_saved(root, directory, profile)` from the owned
operator pipeline. It checks private custody, source/validator/hash bindings,
strict counters and unchanged sanitization. Use the all-passing workers, golden
and unit reports for the matrix: backend-current intentionally retains permitted
broker omissions and does not establish their execution.

The same helper's `EvidenceExport(..., ("unit",)).from_local(report, "unit")`
supports the root-owned unit pipeline **after its actual source proof and strict
unit validation**. That receipt explicitly says
`local_report_validated_against_checkout`; it cannot prove that an arbitrary old
JUnit report executed at the current revision. Keep the pipeline's real execution
and installed-source evidence. No old report is relabelled as a new test run.

Local repository checks require no containers:

```sh
python -m unittest discover -s tests/repository -p test_pytest_evidence_export.py
python -m unittest discover -s tests/repository -p test_ci_pytest_evidence.py
```

These commands describe the verification contract; this document does not claim
any native regression or matrix run passed.

P2-02 also adds `--isolated-only --migration-checks`, mutually exclusive with
`--task-checks`. It selects the existing clean, upgrade/recovery and privacy-restore
profiles without running golden/load profiles. The same source proofs, strict
checkpoint validation, SQL deadlines, owned synthetic services and cleanup apply.
Checkpoint XML alone does not prove the subsequent restore; preserve exit0 and
recovery/restore checks from the native harness log. Use a fresh private evidence
directory for each source-bound invocation. Neither option increases SQL timeouts.

For analytics changes that affect sync/privacy, `python scripts/verify-workers.py
--task-checks --evidence-dir <existing-private-directory>` selects an exact bounded
`workers-task-checks` profile on the same disposable real PostgreSQL/RabbitMQ
resources. It includes the current analytics/manual cases and112 reviewed existing
attribution/quality/initial/incremental/reconciliation/privacy cases; each new task
adds its fixed identities. No omission is allowed, and this is not the default full
workers profile. SQL/task/process budgets and ownership/cleanup stay unchanged.
The repeated-erasure authority-rollback fault runs last. No deferred load profile
or production/provider activation is selected by this option.

For P2-40/P2-41 diagnostics, `python scripts/verify-backend.py --isolated-only
--entry-checks --evidence-dir <existing-private-directory>` selects only the two
published-brand/customer-enrollment SQL modules. The strict
`backend-entry-checks` profile requires exactly35 current identities with no
failure, skip, duplicate, substitution or unrelated case. Sanitized export keeps
the usual source/validator/count binding and removes diagnostic payloads. The
same identities are also mandatory in the complete backend and worker profiles.
This subset does not prove complete regression, clean/upgrade/restore, actual
browser/issuer behavior or phase acceptance. Default profiles, SQL deadlines,
resource limits and exact disposable cleanup remain unchanged.
