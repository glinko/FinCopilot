# ADR-025 — Phase02 review decisions and bounded follow-up delivery

Status: **Accepted maintainer product/scope decisions.** Date: 2026-12-08.
Authority: maintainer answers to the ten Phase02 review questions in this chat.
Baseline: `8b11f8ff000f52f7c809f06232f484a8a767e335`.
This records decisions; it is not acceptance of the complete pack, Phase01/02,
implementation, deployment, provider access or production processing.

## Decisions

| Review | Phase02 contract | Later delivery |
|---|---|---|
| 1 / A | Household analytics uses currently authorized records; no new family invitation or financial sharing writer | Early Phase03 HH-01 whole-Household owner invitations with read or edit; fine account/dashboard restrictions in Phase08 HH-02 |
| 2 / B | Restricted business recipients may receive totals/groupings computed only from their currently granted eight-field projections | Broader source fields or permissions require a separate decision |
| 3 / B | Automatic economic-relationship confirmation only with explicit verified source evidence; heuristics propose review | Phase05 AI-REVIEW-01 scoped review/category assistance, with deterministic validation and protected confirmations |
| 4 / A | Main Safe to Spend excludes all future inflows; a separately labeled conditional calculation may include user-confirmed expected income | Predictive income/scenarios remain Phase04 under ADR-024 |
| 5 / A | Unknown/unreliable available cash withholds Safe to Spend; current balance remains an observed fact, not a substitute | LIQ-ADAPT-01 source-specific adaptation only after separately reviewed balance/pending proof; no general fallback |
| 6 / A | One server-persisted presentation preference per authenticated principal, shared across that user's tenant contexts | Phase08 PREF-ORG-01 optional per-organization overrides for advanced users |
| 7 / A | Complete invitation lifecycle with isolated delivery capture; no external mail sending | Early Phase03 MAIL-01 delivery using rootnode.cv; Phase07 MAIL-02 approved production sender-domain transition |
| 8 / A | Tenant membership deactivation/reactivation; no permanent removal, identity deletion or automatic financial ownership transfer | Full offboarding requires a later explicit scope/lifecycle decision |
| 9 / A | Operations enrollment/revocation through protected platform-owner procedure; no product grant-management UI | Early Phase03 OPS-UI-01 grant-management UI after the Phase02 grant contract |
| 10 / A | Verified unsupported same-key Quiltt Sandbox configuration is a valid PLD-03 finding; direct Plaid and mediated Plaid still need their own functional proof | No Production fallback; other provider limitations need their own evidence and disposition |

The previously accepted default remains: new users MODERN after availability;
existing users CLASSIC until an explicit switch. Joining a new tenant does not
make an existing principal a new user or replace their saved preference.

## Restricted recipient analytics

Retain the ADR-021/022 source projection: id, business_id, amount_minor, currency,
currency_exponent, date, merchant and purpose=business. Compute only over the
recipient's currently visible, verified selected contributions, per business and
currency. Totals may group by date period and permitted merchant. Do not add
category, source account, original amount, personal remainder, notes or balances.
Do not label the result complete business finances, income, profit or cash.

Recheck authorization, consent, grant/source revisions and recipient binding at
calculation and delivery. Deduplicate using verified canonical contribution
identity without exposing hidden references; unresolved overlap withholds the
affected total. Filter counts, drill-down and cached results follow the same scope.
This adds a derived read result, not a broader source grant or recipient write.

The Phase01 ADR-022 list/read endpoint retains its no-total response contract.
ADR-025 explicitly authorizes a separate future Phase02 derived read surface; it
does not silently add totals or fields to that accepted endpoint.

## Household future boundary

HH-01 targets a selected same-tenant Household financial workspace. Its owner may
explicitly invite a family member with whole-Household read or edit permission.
No per-account or per-dashboard permission selector is included initially.
Personal and Business resources outside that Household remain outside the grant.
Membership, invitation and financial consent remain independent. An owner cannot
grant rights they do not hold; every contributed source needs its owner's valid
consent/authority. Bank facts and legal ownership remain immutable. Edit means
authorized local financial decisions/planning, never bank transfers or rewriting
source amounts/dates. New source/administrative privileges are not implied.

The Phase03 contract must define grant revisions/revocation, verified recipient
binding, joint-account identity/deduplication, editing conflicts, export/erasure and
late-response/worker/cache invalidation before implementation. Its controls must
be versioned so future HH-02 restrictions can be added without widening grants.

## Planning, acceptance and impact

The maintainer authorized choosing a phase/stage for follow-ups. The bounded
[delivery register](../implementation/FUTURE_ACCESS_AND_OPERATIONS_DELIVERY.md)
places MAIL-01, HH-01 and OPS-UI-01 in the early Phase03 access/operations stage
after P3-02 contract reconciliation. These are planning references, not invented
accepted task IDs or a Phase03 pack. Existing P3-01–17 identifiers are preserved.
Broader Phase03 authoring stays deferred; this targeted scheduling amendment is
authorized by the newer request. No new Phase02 task or denominator is introduced.

Remove stale optional-deferral language conflicting with ADR-024. Pin per-task
evidence in the Phase02 test matrix. Historical reports retain their source-bound
facts. A documented provider limitation is not a passing hosted test, nor a waiver
of financial correctness, authorization, consent or required cleanup. PLD-03 may
record supported, verified_unsupported, or blocked/unverified; only the first two
complete that investigation. P2-25 as a whole still needs its mandatory results.

Current-source reconciliation after accepted P1-26, independent pack review and
explicit execution authority remain. No already supplied decision needs another
confirmation merely because it touches finance or security.
