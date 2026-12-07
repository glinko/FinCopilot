# Embedded FinGoal observations — P1-15

P1-18 preserves the original run-bound `transaction.enrichment.updated` receipt
and adds a version1 `transaction.enriched` envelope in the same transaction.
See [DOMAIN_EVENTS](../architecture/DOMAIN_EVENTS.md). Its opaque internal
delivery causes no additional provider request or enrichment submission.

Approved owned synthetic/Sandbox scope only. Consume existing Quiltt results;
no direct FinGoal submission, mutation, paid refresh, production key or automatic
worker/fallback activation. This implements [P1-15](../implementation/phase-01/P1-15_FINGOAL.md),
not commercial or production rights.

## Selected field and rights matrix

Quiltt API `2026-04-01`; selected schema
`quiltt/2026-04-01/fingoal-selected-v1`. The fixed transaction read includes exact
bank identity, Profile ID and only these FinGoal fields:

| Wire field | Stored meaning | Missing |
|---|---|---|
| `enrichment.response.category` | Original provider label; no taxonomy inference | Unknown |
| `enrichment.response.isRecurring` | Supplied boolean; false is known | Unknown, not false |
| `enrichment.response.transactionTags` | Supplied bounded strings; empty list is known | Unknown, not empty list |
| `enrichment.timestamp` | Actual provider wrapper observation time | Required for partial/complete |
| Confidence, merchant, model/policy version | Not supplied/selected by this contract | NULL; never synthesized |
| Profile Insights | Independent field/necessity/rights contract unverified | Explicit unsupported; never queried |

`complete` means all three selected response values are supplied; `partial`
means a valid response/time with incomplete selected coverage. Neither asserts
the provider's entire processing pipeline has finished. Missing wrapper/response
is `pending`; absent schema is `unsupported`; transport/invalid-response failure
is `failed`; a known explicitly removed bank version is `not_applicable`. A pending
wrapper may retain its actual timestamp. Retrieval and recording times are separate.

The [FinGoal guide](https://www.quiltt.dev/integrations/enrichment/fingoal) describes
Environment-wide automatic processing and separate production setup. The
[GraphQL reference](https://www.quiltt.dev/api-reference/graphql) defines the
Profile/transaction read. Checked 2026-12-07. Availability grants no production,
AI, advertising, redistribution, retention or business-data rights. Those rights,
coverage and cost remain provider research. Local selection cannot stop upstream
processing or its cost.

## Acquisition and immutable persistence

`enrichment.synchronize` prepares current tenant/Owner/source/consent proof,
closes the DB transaction, performs a bounded read, then commits only after
rechecking proof. The protected existing registry supplies a Sandbox key;
Environment introspection and exact full Profile inventory precede the fixed
server-to-server Basic read. No browser token, arbitrary GraphQL or production.
The actual Sandbox masks absent/foreign transaction IDs with HTTP200 GraphQL
`NOT_FOUND` at path `transaction`. Only that exact error with null transaction
and the expected Profile is mapped to denied. Outages, other paths/codes, mixed
errors and partial financial data are never counted as authorization evidence.

Source transaction/account, exact amount/currency/exponent, date and bank status
must match captured local facts. Identity uses scoped external references, never
an amount/date/merchant guess. A confirmed incoming transaction/account alias may
target the canonical transaction only with both current source authorities and
identical bank facts. Differing/stale shadow/canonical versions fail closed; no
automatic revision repair. A wrapper timestamp does not prove which bank revision
FinGoal processed. Local source/canonical revisions identify the checked facts;
history reports `source_alignment: unknown`, never an upstream causal guarantee.

Additive `p115_0023` reuses forced-RLS append-only `transaction_enrichments`, routes,
sync runs and outbox; nine nullable result columns bind canonical version, replay
identity, supplied recurring/tags, retrieval time, closed reason and source proof.
Existing values are not backfilled. FKs remain tenant/workspace scoped. New private
route-request receipts grant no direct app access; fixed functions grant no DML.
Bounded history requires current canonical Owner/consent and every included
source's current authority. A canonical identity link grants no source access.

Digest identity covers source/target/versions, route and selected result. Repeated
or concurrent reads return the same UUID without another run/event; changed/late
results append immutable revisions. Observation time and recording order differ.
History exposes local-version/selected-route flags and does not choose a confirmed
classification. One minimal `transaction.enrichment.updated` outbox row is atomic
with each new result; delivery remains P1-18. No bank fact, allocation or confirmed
classification is modified; P1-16 owns taxonomy.
An observation run's `complete` means that observation was persisted; consumers
must use the result's own status/unknowns for enrichment coverage. Route flags are
local source-account selection, not a global precedence across canonical aliases.

`enrichment.configure` is an explicit Owner/CAS/request-bound choice to consume
embedded results for an already mapped account. It preserves account, balance
and transaction binding fields; disabling retains history. It does not change the
Quiltt Environment, cancel upstream processing or grant external enrichment rights.
Independent external enrichment requires its separately verified endpoint,
entitlement, mapping and approved rights. Bank-only queries/import remain
independent of malformed/unavailable enrichment. No public mutation API, scheduler,
queue or worker is introduced; P1-17/19/20 own invocation/readiness/UI.

## Verification and lifecycle

Offline defaults: DTO/wire tests and actual non-bypass PostgreSQL authorization,
CAS/replay/concurrency, bank correction, consent/generation loss, confirmed-class
preservation and atomic-outbox tests. The full broker profile additionally runs a
confirmed cross-provider alias scenario. Its single new broker-dependent case is
explicitly omitted only by backend-only verification; all other new tests run there.

Opt-in controlled experiment, with the existing current-user DPAPI Sandbox config:

```text
.venv/Scripts/python.exe scripts/experiment-fingoal-sandbox.py start --verified-sandbox --synthetic-disposable
.venv/Scripts/python.exe scripts/experiment-fingoal-sandbox.py serve --verified-sandbox --synthetic-disposable --connector-id <verified-Mock-only-connector>
.venv/Scripts/python.exe scripts/experiment-fingoal-sandbox.py observe --verified-sandbox --synthetic-disposable
.venv/Scripts/python.exe scripts/experiment-fingoal-sandbox.py cleanup --verified-sandbox --synthetic-disposable
.venv/Scripts/python.exe scripts/experiment-fingoal-sandbox.py purge-status --verified-sandbox --synthetic-disposable
```

No secret in arguments. Creation journals ownership before mutations and creates
exactly two disposable empty Profiles. Never repeat ambiguous creation. The
reviewed legacy helper's ownership/cleanup format and historical display labels
are reused with a separate encrypted `p115-quiltt-experiment.private.json` journal.
Use only its loopback harness and verified Mock Data Connector. A receives Mock
data; B tests isolation. Observation uses the actual new SDK/normalizer; DB
persistence is tested separately, not claimed as a live DB E2E. Output contains
only counts/status/booleans, no raw values or identifiers. Cleanup verifies
ownership before deletion/revocation. Keep the encrypted journal while 410 means
purge pending; remove it only after both return 404. Stop only this harness process.
Actual results: [task report](../implementation/phase-01/reports/P1-15_REPORT.md).

Apply0023 before using the functions; preserve22 predecessor hashes. Rollback is
reviewed forward repair or verified protected restore, never dropping history.
P1-21 must erase/export observations, route receipts, run/outbox/proof derivatives
before their referenced versions/mappings and suppress restored work. No new
retention period or erasure promise; stopping selection is not deletion.

## P1-16 local consumer

[Taxonomy](../architecture/FINANCIAL_TAXONOMY.md) consumes existing selected-route
observations locally. Exact schema-scoped versioned mappings never submit data to
FinGoal or change upstream Environment configuration. Late/tied/multiple-source
results retain uncertainty. Mapped output remains a suggestion; user/accountant
confirmations are protected and conflicts require explicit Owner correction.
No new provider capability or causal bank-revision alignment is inferred.
