# P1-13 — Transaction reconciliation

Status: completed; implementer_verified under STEP_ACCEPTANCE_POLICY.
Verified implementation/tests: 74b42d947fd790ece78c7293b3080513cc088dfe. Exactly one full Phase1 task selected on maintainer
continuation. Base099fecc (full revision in Git), branch
codex/p1-13-transaction-reconciliation. Two untracked transfer files preserved.
No concurrent implementation claim/nested agent instructions found.

## Audit, baseline and reconciliation

Read root AGENTS and effective advisory/step policies, execution/documentation/
planning/report protocols, vision and Phase1 §§1.11/1.17/1.22/test catalog, P1-13
specification/manifest, P1-09/12 source reports, CR closure and accepted ADR-014/
016/017/018/019. P1-09 verified582f818 and P1-12 verifiededfe27f are reusable.
The preceding roadmap correction is maintainer-accepted at099fecc; no phase gate
or numerical denominator is inferred. Baseline112 unit cases pass (exit0):
`.venv/Scripts/python.exe -m pytest tests/backend/unit/test_initial_sync.py
 tests/backend/unit/test_normalization.py tests/backend/unit/test_financial_domain.py -q`.

Reuse existing exact SourceFacts/versioned writer, user-classification precedence,
allocation invalidation/constraints, scoped external refs, work leases/consent,
page transaction and outbox. Currently changed records are issues only; no durable
bank facts are retained for explicit reconciliation. New external IDs stay distinct.
Quiltt selected wire fields do not establish source revision order, pending links
or removal semantics. No unsupported field/change-feed inference will be added.

## Implementation plan and scope

Append0021, preserving20 predecessors. Capture minimal normalized bank observations
atomically with the original page/checkpoint/outbox; never raw payload/enrichment.
A fixed Owner operation selects an observed version with optimistic revision,
current source proof/consent and immutable idempotent receipt. Same-source revisions,
explicit Mock removals, confirmed one-to-one pending/posting and source/account
identity links retain provenance/history and canonical IDs. No caller-supplied
money. Uncertain matches remain candidates; no merchant/date/amount merge.

Keep observed duplicate shadow records as historical facts, with explicit identity
links excluding them from current listings. Preserve canonical confirmed decisions;
reject merging a shadow with unresolved independent decisions. Source changes reuse
existing amount/removal allocation invalidation. Confirmed account identity plus
versioned selected-source cutover/rollback fence stale-source reconciliation, retain
old references and never reuse provider checkpoints. Both source scopes must be
independently accessible; identity does not grant access.

Actual PG tests: pending75→posted90 exactly once/history, revision/allocation
revalidation, explicit removal/no absent-record deletion, genuine identical
purchases, ambiguity, reconnect/cross-provider identity/cutover/rollback, CAS and
revoked/wrong tenant/Owner/private helper denials, atomic page failure. Reuse real
worker regression and clean/protected0006→0021 recovery harness. No live provider,
new service/paid calls, public API/client change, deployment or task batch.

## Documentation and planning impact

Create TRANSACTION_LIFECYCLE contract; extend source storage/sync runbook, access,
consent/data-classification/retention/threat model, README and task/progress evidence.
No new retention period/consent purpose/provider right or material ADR change.
P1-14 balances, P1-15 enrichment, P1-17 attribution, P1-18 events, P1-19 quality,
P1-20 UI and P1-21 privacy consume explicit identity/version history.
Phase1 currently12 closed steps, denominator unknown. Phase2/3 provisional specs
and PLAN-02-001/03-001 remain; do not infer50/75% or new phase authorization.

## Verification and handoff

Pending implementation/evidence. Stop after this task under delegated step policy;
P1-26 remains independent. No main push/merge, Actions or app rollout authorized.


## Intermediate verification and refinement

Initial implementation checkpoint e585228: native Linux full Python gate exited0,
503 units/zero omissions, all type/lint/frozen-lock/repository/infrastructure checks
pass. The Windows full-unit exploratory run had495 passed/2 skipped/6 failures:
POSIX O_NOFOLLOW/fcntl and a default-codepage document read, not financial failures.
The required native run passes those real POSIX cases. No skip/assertion weakening.
Windows targeted initial/normalization/domain baseline112 and CI-evidence10 pass.

During local review added a captured canonical revision for already confirmed
source aliases, not just the shadow's revision, so competing canonical changes
cannot be rebased through a stale second-provider observation. Scoped external
identity receipts also support a new reference that has not been imported as a
shadow record. This preserves original raw references and avoids a guessed merge.
Added explicit Mock-versus-Quiltt removal units plus partial/multiple capture and
page rollback integration scenarios. All eleven new worker case IDs are explicitly
enumerated; ordinary backend permits66 exact broker omissions, all required in the
strict actual-worker profile. Two new removal units/ten CI-evidence tests pass.
The complete PostgreSQL/broker, fresh migration and protected restore checks for
the final refined source remain pending; no earlier-source run substitutes for it.


Documentation housekeeping within the required roadmap update: restored proper
UTF-8 punctuation from the last known correct aec8f28 ROADMAP content while
retaining the accepted active-phase/publication notice. A previous Windows
codepage read had double-encoded its punctuation. New document reads/writes use
explicit UTF-8. Source progress regression now checks the curated accepted
checkpoint as it advances; its pending-checkpoint negative uses P1-26 and still
rejects uncompleted work. No runtime/exporter security check was relaxed.
The reconnect test additionally exercises a new proved source reference that
cannot be auto-imported from the original account location; explicit confirmation
preserves both canonical account and transaction IDs, then accepts a new observed
revision. Twelve new actual worker cases are enumerated, ordinary omissions67.


## Actual first integration receipt and final-source verification checkpoint

At e585228, `python3 scripts/verify-workers.py` exited0:317 passed in579.03s,
zero omissions; installed-source audit and nonce-only cleanup passed. This includes
all308 prior integration cases and the first9 P1-13 cases. It does not validate
later canonical-capture/ref mapping/cutover refinements.

Final source is1e78d9b (full SHA to be recorded after validation). Native
`.venv/bin/python scripts/ci-check.py python` exited0:505 units,zero omissions,
104-source type/lint/frozen-lock gates, repository/bootstrap/infrastructure checks
and93 formatted files/110 unchanged legacy-format entries pass. Twenty migration
pins remain unchanged; new0021 remains unpinned until actual final PG/recovery.
Windows removal/CI evidence targeted26 tests/12 subtests pass; OpenAPI export check
exited0 with unchanged HTTP schema/client. All12 new integration cases collect.

Pending at this checkpoint: final320-case restricted PostgreSQL/broker profile,
current/clean/protected recovery/database-loss profiles, final source secret scan
and committed projection validation. Do not substitute the first-source317 pass.

## Delivered criterion mapping

| Requirement | Implementation / exact scenario |
|---|---|
| F1-013 pending/posting | Explicit pending75→posted90 on stable canonical UUID, original versions/shadow history, retained user confirmation, invalidated allocation and exact current USD total |
| F1-014 revisions | Owner selects only bank-observed facts; current base/canonical revision CAS rejects competing or rebased stale observations |
| F1-015 removals | Explicit Mock tombstone only; empty/exhausted snapshot preserves current record, fabricated removal rejected, retained removed revision excluded from active totals |
| F1-016 identical purchases | Separate canonical records and exact total until explicit identity confirmation; shadow read-only history retained |
| F1-017 reconnection | New source reference without an importable original-location proof maps to original canonical account/transaction, then accepts observed revision |
| F1-018 source overlap | Independent Mock/Quiltt account/source proofs and explicit identity; versioned source choice/rollback, exact canonical count, late old-source page cannot import new facts |
| F1-038 partial/stale | No inferred partial/multiple-capture pairing, no snapshot deletion; atomic late page failure rolls back observations/facts/checkpoint/outbox |
| Authorization | Wrong Owner/tenant and revoked consent deny; direct private evidence reads denied; source proof and selected-source checks fence all new effects |

The final-source tests, not this mapping alone, must provide passing evidence.
Financial transactions and facts retain original source rows; canonical selection
is explicit, never a rewritten external ID. Both source scopes remain required.
No financial HTTP route or new provider capability is claimed. Cutover/rollback
never copies another source's cursor or changes existing bank authorizations.


Rolling-wave refresh: actual Phase2 provisional specification §§2.0/canonical
transactions, pending/removed/duplicate catalog and provenance; actual Phase3
provisional §§3.0/3.2/3.4 source-revision, exclusion and review-invalidation rules
were checked against this lifecycle. Both remain provisional and need future
reconciliation/packs under PLAN-02-001/03-001. Future analytics must consume the
confirmed canonical projection and independently scoped identity/decision history,
exclude removed facts from active totals and revalidate allocations/reviews after
material revisions. A provider's original identity metadata is not the selected
replacement source; resolve its explicit source-choice/receipt. No future-phase
specification or denominator is silently approved and no Phase2 code is started.


## Final-source worker receipt

Verified implementation/tests `1e78d9b7956f4d2395639d430824297a9dd33d6d`:
`python3 scripts/verify-workers.py` passed320 cases in597.67s; strict worker
JUnit320/zero omissions and installed-source parity pass. All308 original cases
plus all12 P1-13 cases executed on real restricted PostgreSQL/RabbitMQ, including
the actual source-choice/page-commit fence and exact per-currency golden totals.
No scanner/time limit was lowered. Protected diagnostic: p113-workers2.log.
Final current/clean/protected restore/database-loss verification follows at the
same frozen source; those results are not yet claimed passed.


## Large-pagination regression and compatible query repair

At1e78d9b, final worker320 passed, but the separate current backend profile failed
its maximum synthetic pagination test with QueryCanceled under the original
statement deadline (124 passed/36 exact broker omissions before --maxfail=1).
Protected log p113-backend2.log preserves the failure. No clean/restore success
is inferred from that interrupted run.

The row-wise reconciliation_current predicate added repeated Owner/consent/identity
lookups inside the global header scan, causing excessive work for large offsets.
Replace it in current account/transaction/cash listings with one uncorrelated,
bounded, scoped exclusion-set query before pagination. The fixed private reader
returns only shadow IDs in the actual tenant's Owner workspaces with current
financial-data consent; base table RLS and global UUID ordering remain. Nullable
reference-only links are excluded from the set. Direct evidence tables remain
private. A specific negative verifies a different workspace Owner receives no IDs.
No statement timeout, page/oracle assertion, ordering or authorization predicate
was relaxed. Required profiles must now pass at the repaired source.


The scoped exclusion reader is STABLE so its actual identity/data SELECTs use the
same statement snapshot as bank headers/current versions, rather than mixing a
new alias with an older bank version during concurrent confirmation. Existing
verify_tenant is still called for its tenant/membership validation and locks; its
volatile nested SELECT does not change the stable reader's data snapshot. This
follows PostgreSQL's documented function snapshot semantics. The current backend
profile was allowed to finish atbd68105 before source change; only its owning test
driver was paused at the profile boundary so the subsequent worker build can test
the final source. No running test's checkout/image is changed. Final source needs
its own worker and backend receipts; no mixed-source all-green claim.


## Bulk-reset regression and equivalent referential guards

Atbd68105, backend current passed the original large global-pagination check,
then failed maximum24-month multiple-business demo reset with57014 under the
unchanged deadline:215 passed/53 exact broker omissions before --maxfail=1.
p113-backend3.log retains it. Clean/recovery and the next worker stage did not run.
The paused owning driver was resumed to collect this actual failure and exited1;
no suspended process or modified running test checkout was left behind.

Five new metadata-to-transactions FKs added per-row RI work to every unrelated
bulk demo reset. Preserve the same tenant/transaction reference invariant with
DB BEFORE INSERT checks under parent FOR KEY SHARE locks, immutable metadata,
parent referenced-ID update guard and a set-based AFTER DELETE transition-table
guard. Keep tenant/account/run FKs and actual privacy/role isolation. This checks
references on their writes and rejects dangling parent deletion as one batch,
rather than adding five scans to every unrelated bank-header removal. Index both
observation references, link canonical reference and decision transaction.

New actual PG scenario rejects missing and foreign-tenant references, rejects
changing a referenced canonical UUID and races an uncommitted reference insertion
against parent deletion: the parent waits for the key lock then must reject23503.
No table access grant, timeout, fixture bound or expected assertion is lowered.
This is a compatible constraint implementation change, not a waived integrity
criterion. Thirteen new worker cases are enumerated; ordinary broker omissions68.
Full repaired source Python/backend/worker and protected recovery still pending.


## Final native-FK reference design

The custom insert/key-lock and parent transition-check candidate was superseded
before acceptance by a minimal UUID reference anchor. Native composite FKs protect
all audit references through one tenant/transaction root, whose single native FK
points to app.transactions. This preserves PostgreSQL's own cross-tenant, key-update
and concurrent-deletion/isolation guarantees, while avoiding five independent
parent RI checks on every unrelated demo transaction. No bank facts are copied and
no table/permission/timeout is weakened. Six private tables remain forced-RLS.

The candidate26b89a2 Python gate passed505 units, but its obsolete backend profile
was explicitly cancelled via SIGINT to its uniquely verified owned verifier PID;
the harness performs its normal nonce cleanup. No passing backend/worker evidence
is claimed for that superseded design. The owning driver exits on cancellation;
no application/test-service scheduling change or suspended process is retained.

Final native-FK source will rerun all required profiles. Old P1-11 cleanup helpers
now remove orphan UUID anchors after their child metadata, preserving original
bank/lease/checkpoint assertions. The new integrity scenario checks missing and
actual foreign-tenant parent IDs, referenced-ID mutation, and a parent delete racing
an uncommitted reference insert. Direct-table denial includes the UUID anchor.


## Final verified closure

All final evidence is bound to `74b42d947fd790ece78c7293b3080513cc088dfe`, native-FK source, branch
codex/p1-13-transaction-reconciliation. Earlier failures/cancelled candidates stay
above and are superseded only by these actual final-source results:

| Command/profile | Exit | Actual final result |
|---|---|---|
| `.venv/bin/python scripts/ci-check.py python` |0|505 units,zero omissions;104-source types/lint/frozen locks, repository/bootstrap/infrastructure and93-file format gates pass |
| `python3 scripts/verify-backend.py --isolated-only`, current |0|253 passed/68 exact broker omissions in319.64s; strict321-case collection |
| Same harness clean/recovery |0|1 clean/1 recovery; protected nonempty0006 pg_dump/restore then0021 upgrade/idempotence, owner/ACL fidelity, stable IDs/history/nulls/exact separate-currency totals and runtime RLS pass; original source unchanged |
| Same harness DB-loss |0|Bounded sanitized readiness503/liveness200; only nonce-owned test PostgreSQL stopped |
| `python3 scripts/verify-workers.py` |0|321 actual restricted PG/broker cases in582.50s,zero omissions, all13 P1-13 cases; installed-source audit and nonce-only cleanup pass |
| Actual OpenAPI export check |0|HTTP schema/generated client unchanged |

Protected logs: deployment-records/p113-python5.log, p113-backend5.log,
p113-workers5.log. The large pagination oracle and every maximal24-month persona
import/reset pass under original statement/harness deadlines. All68 ordinary
broker omissions executed in the strict worker profile; no omission is called a
pass. Native composite FK checks reject missing/actual foreign-tenant parents,
referenced-ID changes and concurrent deletion after uncommitted reference insertion.
No permission, expected assertion, deadline, scanner rule or fixture bound was
weakened. All20 predecessor migrations unchanged;0021 pinned after actual final
clean/recovery/worker evidence. Legacy format debt remains unchanged.

Close this ordinary step under delegated completion: approved plan unchanged,
mandatory checks/docs complete and no unresolved question/plan departure remains.
No independent/human acceptance invented; independent phase gateP1-26 retained.
Thirteen Phase1 steps are closed, mandatory denominator still unknown. P1-14 awaits
a fresh continuation; no second implementation task, main push/merge/Actions or
application rollout. Portal-only progress may be refreshed under its standing
accepted update scope; actual receipt follows. Current runtime remains P1-10.

Quiltt selected fields still prove no source ordering/removal protocol. Explicit
Mock removals and Owner selection of observed bank versions are the verified
synthetic contract. Both binding scopes must remain verifiable. Operators stop old
polling before cutover; source choice fences financial commits, not vendor links
or network processes. Full vendor retirement/rights/E2E, P1-18 delivery, P1-19/20
readiness/review/UI and P1-21 privacy lifecycle remain explicit handoffs. No new paid
call/provider activation or retention purpose/period. Not production readiness.


## Committed metadata and portal publication receipt

Closure metadata `bd0c70f2981d16295a1d8f037415cf85364dd35f` preserves the tested
financial/API/worker/test/tooling source74b42d9 unchanged. Safe-YAML checks pass
schema1/unique IDs/status/spec/report paths/dependency DAG: Phase0 sixteen scoped
completions, Phase1 thirteen, P1-14 pending and P1-26 independent. All21 migration
hashes match;20 predecessors and legacy-format entries unchanged. Native final
format gate:92 checked files/110 unchanged debt; unchanged detector/canary passes,
Gitleaks8.30.1 new range099fecc..bd0c70f exits0/zero findings. The existing four
full-history alerts remain FOLLOWUP-SECRET-BASELINE-01; no full-security-green claim.

Windows final repository hygiene exits0/613 text files; repository tests exit0,
99 passed/21 platform omissions/41 subtests (native Linux equivalents already
passed in the full Python gate). Native committed metadata/projection regressions
exit0:28 passed/12 subtests,zero omissions. Projection is committed Phase1/P1-13,
Phase0 sixteen scoped tasks; only public_pack_phases=[0], no Phase1 percentage.
The first local draft of a closure-helper string had a quoting SyntaxError before
execution; it changed no task status. Direct structured file edits replaced it.

At2026-12-07T03:39:38.790627Z published only progress.json/sync-state.json from
bd0c70f, previous9003bd3. The actual deployed API parsed the staged snapshot and
then read live current_phase1/checkpointP1-13/stale=false. Canonical HTTPS/roadmap/
returns200 with normal TLS verification. Existing operation→sync locks, protected
previous pair and atomic replacement/rollback were used. Exact six service IDs,
images/start times and release/deployment marker hashes are unchanged; app remains
P1-10 review-20261206-p110-23ea159/p110_0018. No migration, DB data access, application
restart, worker/subscription/provider activation or schedule change occurred.
Protected recovery pair/minimal receipt: deployment-records/p113-bd0c70f-publication/.
No authenticated browser journey is claimed; frontend already maps the validated
current phase/checkpoint. Automatic main polling remains an uninstalled candidate;
this authorized one-off metadata refresh is not timer activation or main promotion.
No GitHub push/main merge/Actions. Stop after P1-13; P1-14 is the next candidate.
