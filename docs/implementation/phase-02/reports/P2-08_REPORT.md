# P2-08 — Income, balances and cash-flow analytics

## Status and review
Status: in_progress. Single selected step under approved Phase2; user accepted
P206/P207 and requested continuation with parallel development where possible.
Parallelism is within P208: income/cash, balance domain, independent tests. No
second task, phase acceptance, push/main merge, Actions or app rollout authorized.
Normal STEP_ACCEPTANCE_POLICY implementer_verified route applies after checks.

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
