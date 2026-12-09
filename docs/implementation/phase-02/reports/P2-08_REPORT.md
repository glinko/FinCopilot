# P2-08 — Income, balances and cash-flow analytics

## Status and review
Status: completed; closure_mode: implementer_verified. Verified implementation/test
revision: 22094aa60a45074a5e679d96102440fb21c1dedc. Single selected step under approved Phase2; user accepted
P206/P207 and requested continuation with parallel development where possible.
Parallelism is within P208: income/cash, balance domain, independent tests. No
second task, phase acceptance, push/main merge, Actions or app rollout authorized.
Normal STEP_ACCEPTANCE_POLICY implementer_verified route applies after checks.
Current verified closure and exact results are recorded below. Earlier checkpoints
preserve the state and evidence available at that time; they are not current blockers.

## Git and environment
Basec04298cef85a9eda1fd2553d69415dc0e787706e; branch
codex/p2-08-income-balances-cashflow, isolated
C:/Users/admin/.codex/worktrees/p208-integration/FinCopilot. Clean atentry; original
dirty C:/Users/admin/FinCopilot left untouched. Mainccbeb12, appb055940/schema0032
review/synthetic. P206/P207 actualtested15067db:1091units/224PG-broker and real
clean/0006upgrade/privacyrestore; metadata0a9da0cc livePhase2/P2078of52, no percent.
User now confirms that scoped result. Current root baseline actual readiness/economic/spending90passed/1.60s exit0,
WindowsPython3.12 with explicitcurrentworktreePYTHONPATH. Independentincome
baseline90/1.12s and independenttests90/0.92s; balance52/2.60s. No currentP208
native execution claimed.

## Audit and reuse
Read effectiveAGENTS, execution/advisory/step/documentation/planning/infra policies,
vision/roadmap, currentphase §§2.7-2.10, P208/matrix and relevantacceptedADRs,
CR0001closedrecord, acceptedP206/P207/P213 and P114 actualbalance interfaces.
Reconcile against actualcanonical source, exactMoney, currentOwner/source/consent,
P204relationships, P206typedmeaning, P207exactspending and P213 actualcoverage.
Existing RLSbalance_history/current-source semantics and quality_lock support a
readconsumer; no newfinancial store/sourcewriter or duplicate calculation engine.

## Ownership and plan
Income agent ONLYnew financial-domain income_cashflow.py in p208-income;
balance agent ONLYnew balance_analytics.py in p208-balances; independenttests ONLY
four NEW income/balance unit/PG files in p208-tests. Root owns shared backend
collectors/readiness/docs/manifest/harness/native operator. Allworktrees samebase,
serialintegration; rootsoleSSH, no concurrentsharedschema/lock/client edits.

Implement explicitA/E economicincome and surplus using actual sameP207spending;
C literalcash account flows, financing and verified visiblecontext legs separate.
Confirmedincome sources/dates/exactboundedstatistics neverpredictfutureincome.
No category/sign/unknownP2P loan refund becomes earned income. Realpurposeparts
conserve money; no guessed partial allocation. Cash basis never usesEfilters to
rewritebankflow. Balancecurrent/available/debt/netposition remain separate exact
currency+owner groups. Currentqueryindependenttransactiondates; sourceclock,
unknown/null/zero/creditcapacity and debt-sign provenance preserved. Historical
observations havegaps, sameactualsourcefamily, no reconstructed dailyseries.

Tentative0038 withdrawn after inspecting existing RLSview/quality-lock/currentOwner:
reuse bounded restricted SELECTs rather than addredundantdefiner or schema. If a
concretemissing interface appears, assesscompatibleadditivechange beforewriting;
all37applied migrations stayimmutable. No newrole/rights/consent/retention/default
ages/provider activation. Known operationalprofile absence yields qualifieddata,
not an artificialcodegate. Actualsource/head proofs and currentauthority required
before anycomplete metric. Legacyunknown debt sign never blindabs().

## Test plan and evidence
F2-006 economicincome1180000/surplus1065000 vs observedcash1330000 including
200000financing, personal380000/business950000; F2-007/008/009/013 settlement,
transfers/crossentityfinancing; F2-024/025 unknownavailable/creditcapacity;
F2-058 cashanalytics notprofit/taxableincome/networth. Independent literal units,
actualrestrictedPG/currentOwner/revoke/source/canonical/DDL orhistory races and
actualP213 acquisition/policy positives. Nativefullunits/types/repository/hygiene/
format/OpenAPI/secrets plus existingPG-broker regression; no load/1M or hosted
provider experiments. No collection-as-execution, skips-as-pass or stale receipts.

## Documentation impact
Create focused income/cashflow and balanceanalytics contracts; update existing
metric/readiness/balance/scope contracts, README/ROADMAP/phaseREADME/manifest/report,
reconciliation and actualpublicprogress afterverifiedclosure. No newHTTP/client
contract inthisstep; assesssecurity/privacydocs for actualnewflow, no changewhere
existing currentrights/retention alreadycoverephemeral derivedmetrics. Mandatory
documentation and exactevidence stillrequired beforeclosure.

## Rolling-wave planning / side question
ActualPhase2:8verified of52listed; projected9ifP208closes, no approvedmandatory
numericaldenominator/percentage, no50/75milestoneasserted. Phase3broad-authoring
staysdeferred; Phase4proposalunchanged. Nextsteps revalidate actualinterfaces.

API-EXT-01 proposed (notimplementationapproval): useraskedwhether tenants canbuild
independentfrontends. CurrentactualOpenAPI86operations/75paths includes service/
identity/demo/project endpoints, NOT86financialfeatures. TypedTSclientavailable;
financeusescookie-onlyselectedtenant/generation/CSRF/canonicalhost, not arbitrary
Bearerclient. CORSno crossorigincredentials. NewPhase2analyticsstillinternal;
P215HTTPdelivery pending. Recommend reconcile P215 external-client scope with
registered application identity/scopeddelegation, redirect/origin policy, revocation,
versioning/limits/developerexample. This is a materialfutureauth/clientdecision,
not silentauthorization toadd APIkeys/roles/CORSexceptions inP208. Ownermaintainer/
P215planning; revisit beforeexternalclient/HTTPpubliccontract iscommitted. Side
question doesnotreplaceactiveP208. No neednewcredentialsnow.

## Handoff and stop
Currentworkimplementationpending. Stopafter one verifiedP208 closure or real
unresolveddecision/blocker, notan automaticchain. Metadata-onlyroadmap refresh
keepsstandingauthorization; application review/synthetic and loaddeferral unchanged.

## Integrated pre-native checkpoint

Purebalance8a98ba2/b57a72c/36546d6 integratedef813a8/c2927e9/839b408;
income8994364 integrated4de2031; independent48newunits integrated0b68182/b19e5bb,
actualroot48passed/0.47s; producer/API4files targetedmypy and Ruff pass. Root's
first mypy singleAPI invocation misresolved untypededitableimports; checking the
actualdomain targets alongsideAPI fixes module discovery without ignores. Earlier
newservice missingtypeargs/imports/redundantcast/optionalbounds errors corrected,
then4files passed. Balanceunit first2failures refined actualacceptedcontracts:
creditavailableDTO rejection is required (notignored); knownsame-sourceanchor delta
remains known evenwhenintermediatehistory truncated (warnings persist). No product
sourcechanged tofitthoseoracles. Purebaseline52/90passed; firstnonexistentbalance
unitfilenamewasacorrectedcollection error, not a productpass.

Readconsumer APIs nowcurrentOwner/reconciliation/quality locks plus restrictedRLS
SELECT, atmost25canonicalaccounts and100historypoints/each plusactualcurrent and
anchors, explicittruncation. Latestisglobalindependenttransactionperiod; historical
familyusesactualselectedsourceaccount/binding/rule, no alternatepooling. Debtproof
comesfromactual0022protectednormalizedrows, never a callerflag. Snapshotreadiness
usesactualselectedbalance metadata directly (no unrelatedtransactionfailuregate),
existingpermetricprofile withno defaultages; complete values stillrequireknown
semantics andcurrentclocks. Income/cash readinessreusesactualP213coverage withcash
accountsubset independentlyofEpurposefilters. Crosscontextinputonlycurrentfull
confirmedvisiblepairproof, deduped<=100; no hiddenleg or heuristicconfirmation.

Historicalcashreconciliation isexplicitlyqualified. No acceptedworkspacecalendar
configuration exists inthissource. Internal ReportingCalendar(version,zone,
workspace_ids) is a trustedserverpolicy input withNO operationaldefault/newHTTP
proof. Withoutit keepactualsnapshots/delta but marknot_comparable. Explicitnamed
syntheticUTCfixture canexerciseexact samequerydates/instants/currentcanonicalcash
account/source-family andactualcompleteP213cashhistory. Exactanchor mismatch,
missingclock/source/history ortruncation staysnot_comparable; truecomparison
mismatch yieldswarning/cause_unresolved, no balancingtransaction or guessedcause.
This implementsapproveddate/calendarcapability, not an adoptedlive timezone.

Independentread-only crossreviews report no confirmedpure financialdefect; real
PG/currentauthority/alias/revoke/clock/reconciliation checks stillpending. Required
focusedcontracts/docs andnativeevidence mustcompletebeforestepclosure.

## Final pre-native source pin

Rootlatecompatibility refinements bind source-choice/route revisions and actual
selected-source lifecycle qualifiers evenwhen valuesunchanged; opaquehistory
sourcefamilyhashremainsstable (notauthority/reselectionversion). P213typedEpurpose
checks nowonlyrelevantincome/surpluskinds; provenunrelatedfinancing/settlement
purpose cannotartificiallywithholdincome. Newactualaliasconsumer test uses guarded
pre-observation fictionalaccount subtype setup (sameacceptedP114fixture), REAL
normalizercommit/canonicalidentity/sourcechoice APIs. No fakecanonicalproof or
hostedproviderclaim. Checksselectedsourceonly22200not33300, NoOpchoice revision,
source revert11100 and revokedcurrentaccess. Rootall37sealedmigrationbyte/hash
comparisonagainstc042passed; no0038/newtables/retention/state change.

Current48newunits/0.47s, combinedP208/readiness76/0.61s, allbackend/domain/testRuff,
5targetedproducer/readinessfilesmypy pass. Actual16PGcasescollected and pinned
static128task/240brokeridentities (no reducedminimum/skip/timeout). Repository
validator16+export12 tests and hygiene runthisinvocation; exactfinalresultsbelow.
Nativecurrent task worker/broker and fullpython/OpenAPI/secret checks next. Existing
P206/P207 actualclean/0006restore/privacyrestore at15067 remains prior-source
schema37 evidence, NOTa newP208migrationrun. No persistent/schema/writer change
inP208, so no newmigration/restore behavior claimed or needed; actualcurrent
RLS/source/alias/revoke/concurrency consumers MUSTstillpass realPostgreSQL.

## Current-source result and retained failed run

Verified on 2026-12-09 at **22094aa60a45074a5e679d96102440fb21c1dedc**.
Existing private dev VM, isolated synthetic PostgreSQL/RabbitMQ resources,
restricted application role and existing migrator; root was the sole SSH operator.
Operator Python3.12.3, locked test image Python3.12.16. Installed worker/domain
source hashes match this checkout. No Actions or hosted provider call.

First native run at444f0b9: all240 test bodies passed, but teardown failed with
ForeignKeyViolation after437.72s. The new calendar test left two balance children
referencing its trusted source binding. This correctly prevented parent deletion;
that run exited1 and has no passing worker receipt. Added a dependent fixture in
the NEW test file: verify development/synthetic/project/instance, least-privilege
migrator, exact nonce tenant/mock namespace/Owner/binding/workspace, then remove
only that fixture's balance children before parent cleanup. No product, old fixture,
FK, financial assertion, SQL deadline or process timeout was weakened. Failed log
`/srv/fincopilot/deployment-records/p208-worker-444f0b9.log` is retained.

| Check | Exact command / artifact | Exit | Actual result |
|---|---|---|---|
| Restricted database and broker | `scripts/verify-workers.py --task-checks --evidence-dir <private>` | 0 | 240passed/423.98s, zero skips;16 new income/balance cases plus prior224 |
| Unit calculations and regressions | `scripts/ci-check.py python`, including `pytest -q tests/backend/unit --junitxml=artifacts/ci-unit.xml` | 0 | 1139passed/64.12s, zero skips;48 new independent units |
| Types/style/source | same Python pipeline | 0 | mypy165source files; Ruff;233format files;94 unchanged legacy files; applied migrations immutable |
| Repository/infrastructure | same pipeline unittest discoveries | 0 | 167repository/3.358s, one existing Windows-only omission;22bootstrap/0.009s;26infrastructure/0.301s; no mandatory financial/broker omission |
| API compatibility | `scripts/export-openapi.py --check` | 0 | actual schema equivalent; no new route or generated-client contract |
| Secret scanner controls | `ci-check.verify_secret_scanner` with existing checksum-installed Gitleaks | 0 | public hash allowed, adjacent key and synthetic canary rejected |
| Secret diff | `gitleaks git --redact=100 --no-banner --log-opts=c04298c..22094aa --report-format=json --report-path=<private>` | 0 | zero findings; unchanged scanner policy; not a CVE certification |
| Immutable migrations | byte comparison of all37 files againstc042 and accepted fingerprints | 0 | no changed migration/schema, no new migration/recovery claim |

Logs are private `p208-{worker,python-quality,openapi,scanner-self-test,secrets}-22094aa.log`
under `/srv/fincopilot/deployment-records/`. Sanitized source-bound XML/receipts in
`p208-worker-evidence-22094aa` and `p208-unit-evidence-22094aa` were freshly exported
and `verify_saved` checked while the native checkout remained clean at EXACT tested
HEAD, before metadata changes. Cases240/1139, skips0; validator SHA256
`4446a1a902450752e2c9a6ac7c93aceeb6e206a8dfb290104bd28fb962917fda`.
Unit XML SHA256 `d668308ab4b8fd2a8019b3d8f5bee44d6bcea6f4ac219142a2d450069d8a9c70`;
worker XML SHA256 `424db82ab1fdd41b63f604f55b3d16c7f6817d28eb14d593a6333278604b4389`.
No failed/older run receipt was reused. Existing15067db clean/0006upgrade/privacy
restore remains prior-source evidence only; no persistent/schema/source-writer
change in this step requires a new recovery behavior.

## Acceptance evidence

| Criterion | Actual current evidence |
|---|---|
| F2-006 | actual PG golden income1180000, same-basis surplus1065000, literal cash1330000 incl200000financing; personal380000/business950000; source hashes unchanged |
| F2-007 | independent card purchase/settlement case: one economic expense; only real checking repayment enters cash |
| F2-008/F2-009 | actual confirmed full current transfer, both visible legs; no new income, selected contexts retain their own cash; unselected/stale proof never exposes or fabricates a counter-leg |
| F2-013 | actual loan proceeds and repayments are separate financing; unknown deposits/categories never establish earned income or unsupported principal/interest split |
| F2-024 | actual zero available stays known; missing/newer null remains unknown without old-field backfill; unknown account remains in completeness inventory |
| F2-025 | actual credit capacity excluded from cash; source-bound normalizer proves debt sign, legacy unbound sign stays unknown and verified overpayment is not liquid cash |
| F2-058 | qualified income/surplus, literal cash and per-owner balances have no profit, taxable income, distributable cash or full-net-worth contract |
| History/reconciliation | actual sparse observations and exact source-family anchors; explicit fixture calendar plus genuine current Mock history yields mismatch/cause_unresolved without new bank records; missing policy/history remains not_comparable |
| Current authority/source | actual Owner denial/revocation races, real canonical alias/source choice, no alternate-source sum, same-value choice revision changes; prior access/consent/tenant regressions repeat in240 profile |
| Exact values | separate currency/exponent groups, large integer minor units, deterministic duplicate handling/overflow rejection and exact rational variability; no frontend or float calculator |

Income and balance agents reviewed the integrated contracts read-only; the final
scope audit of22094aa found no confirmed mandatory-case gap. Those audits are
step evidence, not independent phase acceptance. All current mandatory checks and
documentation are complete; no unresolved P208 decision or deviation remains.

## Implemented files, preservation and rollback

New domain `income_cashflow.py`/`balance_analytics.py` and corresponding API internal
services; compatible per-metric purpose readiness refinement; four new independent
test files. Existing harness/source-identity and static evidence sets now include
the16 real cases: backend-task-checks128/workers-task-checks240. No reduced minimum,
skip allowance or deadline. Shared changes integrated serially; no migration/client/
dependency conflict across agents. No new persisted entity, cache, event producer,
role or provider/consent/retention policy. Rollback removes these new read consumers
and their evidence registrations; existing source facts, mappings and schema remain.
Never reset a non-demo database. Future caches/exports must reuse current rights
and privacy controls; this ephemeral result is not a grant.

## Documentation impact assessment and rolling-wave closure

| Trigger | Document/action | Result / owner |
|---|---|---|
| First income/cash and balance consumers | create INCOME_AND_CASHFLOW_ANALYTICS and BALANCE_ANALYTICS contracts | done; source facts, bases, provenance, unknowns and calendar qualification explicit |
| Existing shared consumers | update ANALYTICS_READINESS and BALANCE_SYNCHRONIZATION | done; compatible producer/readiness handoff |
| Verified step and planning state | update README/ROADMAP/phaseREADME/manifest/reconciliation/report/public progress | done;9 of52 listed closed,43pending, no approved mandatory denominator/percentage |
| Trust/privacy/storage review | inspect ACCESS_CONTROL/THREAT_MODEL/DATA_CLASSIFICATION/CONSENT_MODEL/DATA_RETENTION and existing architecture | no policy change needed: no new right, field destination, role, duration, external flow or persistent derivative |
| HTTP/API compatibility | compare actual OpenAPI/client | unchanged; new analytics transport remains P215 |
| External frontend side question | API-EXT-01 proposal in report and ROADMAP | maintainer/P215 planning; revisit before adopting an external-client contract, no implementation approval inferred |
| Migration/recovery | verify37 immutable migration bytes and existing schema | no new schema run needed/claimed; prior tested recovery stays prior evidence |

Phase2 remains in_progress. No50/75percent milestone or independent phase acceptance
is inferred from9/52 listed tasks. Phase3 broad authoring stays deferred, its early
access/operations placement unchanged; Phase4 remains a proposal. Existing hosted
provider/commercial/privacy/P0-security follow-ups retain their owners and triggers.
Load/1M testing remains explicitly deferred, not passed or attributed solely to weak
hardware. This step introduces no new external provider evidence.

Operational freshness ages and reporting calendar remain unconfigured: observed
facts are useful but completeness/comparability is withheld where policy/proof is
absent. P209 can consume these results with current authority and compatible history;
P210 owns recurrence, P211/12 commitments/liquidity, P215 HTTP/client. No next task
is started. Original dirty checkout untouched; no push, main merge, Actions, app
rollout or infrastructure change. Runtime remainsb055940/schema0032 review/synthetic.

Step closes under [STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md), not
self-acceptance of Phase2. Standing metadata-only roadmap publication follows;
its final checks/receipt are recorded separately below.

## Final metadata checks and actual roadmap publication

Metadata revision `c4b54abd99fe59c671977b73062356230f3194ee` differs from the actual
tested22094aa ONLY in seven scoped documentation/manifest/public-projection files.
No API/domain/test/harness/migration/client byte changes. All prior task acceptances
and the existing CR registry are preserved exactly; only P2-08 closes, tied to the
actual tested source rather than the metadata commit.

Final Linux checks all exit0:167repository/3.691s (one existing Windows-only
omission),29progressunits/7.83s,233formatfiles plus94unchanged legacy, repository
syntax/link hygiene, actual OpenAPI equivalence, incremental redacted Gitleaks
zero findings and committed snapshot generation. No financial test rerun is claimed
for this documentation-only delta; exact source-bound receipts remain22094aa.

Published2026-12-09T15:08:05.812384+00:00 (Dec9,10:08 America/New_York).
SnapshotSHA256 `44c99592973788e11359e0aa62a9e86bb1983b4adca7c22b9c19bf92fea58ce3`.
Private actual receipt:
`/srv/fincopilot/deployment-records/p208-step-metadata-c4b54abd-publication/receipt.json`.
Previous metadata0a9da0cc; actual deployed API parser and `read_snapshot` report
Phase2/checkpointP2-08,9closed of52listed, mandatory/progress null, stale=false;
canonical HTTPS200. P0/P1 and all other P2 acceptances unchanged. All six runtime
container identities/images/start times/healthy states and release/deployment
marker bytes unchanged. Appb055940/schema0032 review/synthetic is not redeployed.

Root handoff: `codex/p2-08-income-balances-cashflow` in
`C:/Users/admin/.codex/worktrees/p208-integration/FinCopilot`. One verified step
complete. No push, main merge, Actions, app rollout, load test, provider activation
or next-step execution. API-EXT-01 remains a visible proposal for maintainer/P215
planning; no new external-app authorization was implemented by answering the
frontend question. The next continuation can assess P2-09 under current contracts.
