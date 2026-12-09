# Transaction-data cost model — 500 and 1,000 connected users

As of 2026-12-04, America/New_York. P0-09 research draft; USD before taxes. Read the [capability comparison](provider-comparison.md). **Published price**, **our arithmetic**, and **hypothetical sensitivity** are different evidence categories. This is not a vendor quote, purchase authorization or production-readiness claim.

## 1. Explicit load assumptions

The maintainer confirmed all 500–1,000 users connect banks and the cohort is predominantly freelancers/small businesses. The remaining values below are assumptions, not observed customer statistics.

| Input | 500 users | 1,000 users | Interpretation |
|---|---:|---:|---|
| Connected users U | 500 | 1,000 | Not total registrations |
| Base bank connections per user c | 2 | 2 | Sensitivities: 1 and 3; a provider may bill multiple logins separately |
| Base connections I = U*c | 1,000 | 2,000 | Approximate billable Items/enrollments; confirm contract semantics |
| Financial accounts per user a | 4 | 4 | Two accounts per connection in this base case; not four connections |
| Financial accounts A = U*a | 2,000 | 4,000 | Relevant to per-account balance endpoints |
| New transactions per user/month t | 300 | 300 | Cohort-wide across accounts; sensitivities 150 and 600 |
| New transactions T = U*t | 150,000 | 300,000 | Before reprocessing/correction overhead |
| Initial 12-month history H = U*t*12 | 1,800,000 | 3,600,000 | Illustrative backfill for the entire cohort; not a guaranteed history window |

T at 150/600 transactions per user is 75,000/300,000 for 500 users and 150,000/600,000 for 1,000. A 24-month backfill doubles H. A real rollout should model new-user cohorts per month rather than paying the entire backfill repeatedly. The initial-history examples below exclude the current month's new transactions to avoid ambiguity.

## 2. Published commercial facts

| Provider / product | Public evidence checked | What remains unknown |
|---|---|---|
| Quiltt Builder | $100/month; 50 monthly active users included; $2 per additional user; month-to-month; pricing card names one Finicity/MX aggregator and one FinGoal/Ntropy enrichment provider | Exact MAU/Profile/account definition; included volumes; contradictory Connector limits; real-time refresh availability; BYO upstream costs |
| Quiltt Startup | $500/month minimum, annual commitment, $500 usage credits and standard-rate overages | The standard usage rate card, credit allocation and actual total at our load; $500 is not a 1,000-user all-inclusive price |
| Plaid Transactions | PAYG has no minimum; Transactions/Recurring are subscription products; live balances and Refresh calls are separate billable events | Our actual Transactions, Recurring, Balance, Refresh and any setup/contract unit rates |
| FinGoal Insights / Link Money | Two separate product families documented | Production billing unit, unit prices, minimums, included enrichment/history/refresh, quote eligibility at our scale |
| Teller Transactions / Balance | $0.30/enrollment/month and $0.10/live Balance API call | Project-specific account coverage, all other contractual/usage restrictions, and any negotiated price |
| MX / Mastercard Finicity / Akoya / Ntropy | Relevant public products identified | No applicable numeric production unit quote established by this research |

Primary references: [Quiltt prices](https://www.quiltt.io/pricing), [Quiltt Connector limits](https://www.quiltt.dev/connector), [Plaid plans](https://plaid.com/pricing/), [Plaid billing units](https://plaid.com/docs/account/billing/), [FinGoal products](https://fingoal.com/developer-documentation), [Teller prices](https://teller.io/), [Akoya plans](https://akoya.com/pricing), [MX access](https://www.mx.com/api-access/), [Mastercard](https://www.mastercard.com/us/en/business/open-finance.html), [Ntropy](https://www.ntropy.com/txen).

## 3. Public-price arithmetic, with scope differences visible

These rows are **not equivalent product bundles**. Teller live balance calls buy live observations; Quiltt Builder is modeled with ordinary synced/cached balances and does not establish on-demand refresh entitlement. Our application must expose freshness honestly.

| Scenario | 500 users / month | 1,000 users / month | Included in this calculation |
|---|---:|---:|---|
| Conditional Quiltt Builder | $1,000 | $2,000 | Published MAU arithmetic only; package/usage confirmation required |
| Teller, 1 enrollment/user | $150 | $300 | Transactions product only |
| Teller, 2 enrollments/user | $300 | $600 | Base transactions product only |
| Teller, 3 enrollments/user | $450 | $900 | Transactions product only |
| Teller base + 1 live balance call/account/month | $500 | $1,000 | Four financial accounts per user; 2,000/4,000 live calls |
| Teller base + 4 live balance calls/account/month | $1,100 | $2,200 | Four scheduled checks, not a calendar-week guarantee; 8,000/16,000 calls |
| Teller base + 30 live balance calls/account/month | $6,300 | $12,600 | Daily in a 30-day model; 60,000/120,000 calls |
| Direct Plaid / direct FinGoal / Quiltt Startup | Unknown | Unknown | Need applicable unit rates; not $0 and not an invented estimate |

Quiltt formula: `100 + 2*max(U-50, 0)`, conditional on billable MAU = U and confirmed package. For these U it equals `2*U`. Do not deduct 50 users a second time. Startup has a different usage/credit model and cannot be extrapolated from Builder.

Teller formula: `0.30*I + 0.10*A*b`, where b is live balance calls per financial account per month. For example, 500 users, c=2, a=4, b=30 gives `300 + 6,000 = 6,300`. Do not assume a nullable transaction running balance replaces a current/available cash balance. Do not subtract the Developer tier's 100 connections from a Production bill: applicability has not been confirmed.

The base annual arithmetic, **if held constant for 12 months**, is $12,000/$24,000 for conditional Quiltt Builder and $3,600/$7,200 for Teller Transactions alone. This ignores growth/churn, one-time costs and live balance calls; it is not a TCO comparison.

## 4. Plaid sensitivity — rates below are hypothetical, not Plaid prices

Let p be the quoted monthly Transactions price per Item. With I=1,000/2,000:

| Hypothetical p / Item-month | 500 users | 1,000 users |
|---|---:|---:|
| $0.30 | $300 | $600 |
| $0.50 | $500 | $1,000 |
| $1.00 | $1,000 | $2,000 |
| $1.50 | $1,500 | $3,000 |
| $2.00 | $2,000 | $4,000 |

This table deliberately supplies no point estimate until we have an actual rate. Transactions already supplies merchant/category context; do not automatically add Plaid Enrich or FinGoal for every Plaid transaction. Enrich is separately designed for data from other sources. [Plaid Enrich](https://plaid.com/docs/enrich/).

First calculate variable usage: `V = I*p + I_recurring*r + N_balance*b_price + N_refresh*x + E*e`. Then apply the actual contract: `invoice = ContractBill(V, minimum, credits) + separately quoted fees`. Do not automatically add a minimum to V or subtract credits twice. A Plaid live-balance call can operate at Item scope, unlike Teller's account-scoped example: do not copy A*b into its invoice model blindly. Error/inactive Items can remain billable until explicitly removed. [Billing](https://plaid.com/docs/account/billing/).

Ignoring all extra fees and product differences, the conditional $2/user Quiltt benchmark equals Plaid Transactions at p=$2 with c=1, p=$1 with c=2, and p=$2/3 with c=3. This is a negotiating threshold, not proof one stack is cheaper or better.

## 5. Direct FinGoal / external enrichment sensitivity — not quoted rates

Insights requires a separate transaction feed. Link Money needs its own full-stack quote. Let e be an illustrative enrichment price **per transaction**, not per 1,000, and assume no minimum or reprocessing fee only for this sensitivity. These dollar values must not be attributed to FinGoal, Plaid or Ntropy.

| Hypothetical e | New monthly data: 500 users | New monthly data: 1,000 users | 12-month initial history: 500 users | 12-month initial history: 1,000 users |
|---|---:|---:|---:|---:|
| $0.001 | $150 | $300 | $1,800 | $3,600 |
| $0.005 | $750 | $1,500 | $9,000 | $18,000 |
| $0.010 | $1,500 | $3,000 | $18,000 | $36,000 |

Add connectivity, minimums and other processing costs. The initial-history column is a separate cohort event, not another recurring monthly charge. At 24 months it doubles if the data actually exists and all is billed. If only fraction f is submitted and reprocessing multiplier k applies, `E = T*f*k`; initial history has its own `E_history = H*f_history*k_history`. Confirm whether the provider permits selective enrichment and bills replays/corrections. A minimum-spend contract can eliminate savings from reducing E.

At c=2, t=300 and zero live-balance calls, Teller's base transaction bill leaves `$2 - $0.60 = $1.40/user` before reaching the conditional Quiltt benchmark. That implies an external-enrichment headroom of `$1.40/300 = $0.004666...` per new transaction before extra fees. This says nothing about comparative quality or whether the bundles are actually equivalent. With four live calls/account/month, Teller is already $2.20/user before external enrichment.

## 6. Total cost and launch considerations

Provider invoice is one part of TCO:

`TCO = provider invoices + new-user history costs + agreed setup/support + engineering amortization + support/reconnect labor + infrastructure + termination/migration costs`.

Do not assign invented engineering hours or negotiate on fictitious price ranges. Capture an agreed hourly cost and measured operations separately. A simple extra $1 per connected user is $500/$1,000 per month; additional provider/context Profiles can change the bill even if application-user count is stable.

Controls to propose for implementation approval: product allowlists; per-tenant usage attribution without cross-tenant identity merging; retention-aware disconnect handling; bounded live refresh; deduplication before optional enrichment; delayed/incomplete backfill visibility; invoice reconciliation; and spending alerts/caps supported by the contract. No control is implemented by these documents. Disabling an API caller does not necessarily end an upstream subscription.

## 7. Comparable quote request and unresolved gates

Request separate 500/1,000-user quotes for c=1/2/3, a=4, t=150/300/600, initial 12/24-month history, and zero/4/30 live balance checks per account-month. Also specify the exact data products, legal entity/tenant configuration, standalone versus BYO upstream arrangement and required support. Ask whether $500 is a minimum credited against usage or a separate platform fee. No automatic support/sales message is authorized by this document.

Open quote fields: unit definition/rates; connected-versus-active accounting; retained/error/relinked connections; connection and transaction allowances; enrichment/backfill/reprocessing; fresh/cached balance product availability; annual minimums; support; setup fees; white-label/embedded, retention, derived-data and AI/subprocessor rights. Actual business coverage and historical completeness remain a separate evidence gate. See the [comparison questionnaire](provider-comparison.md).

P0-09 TEST-001/006 gain dated public evidence and reproducible arithmetic. They do not gain accepted private quotes, rights approval, a production benchmark, live-provider implementation or independent acceptance. Overall P0-09 remains blocked/incomplete.

## 8. Reproduce the table arithmetic

Run the following standard-library Python block from the repository root. It validates the numeric cells against Decimal calculations; it does not call a provider or assert that an unknown price is real. All dollar calculations use exact decimal values; no binary floating-point arithmetic is used.

```python
from decimal import Decimal as D
from pathlib import Path

text = Path('docs/providers/provider-cost-model.md').read_text(encoding='utf-8')
users = (500, 1000)

def cells(label, count):
    line = next(x for x in text.splitlines() if x.startswith('| ' + label + ' |'))
    values = line.split('|')[2:2 + count]
    return tuple(D(x.strip().replace('$', '').replace(',', '')) for x in values)

expected = {
    'Conditional Quiltt Builder': tuple(D(100) + D(2) * (u - 50) for u in users),
}
for c in (1, 2, 3):
    unit = 'enrollment' if c == 1 else 'enrollments'
    expected[f'Teller, {c} {unit}/user'] = tuple(D(u * c) * D('.30') for u in users)
for b in (1, 4, 30):
    unit = 'call' if b == 1 else 'calls'
    label = f'Teller base + {b} live balance {unit}/account/month'
    expected[label] = tuple(D(u * 2) * D('.30') + D(u * 4 * b) * D('.10') for u in users)
for label, values in expected.items():
    assert cells(label, 2) == values, label
for p in ('.30', '.50', '1.00', '1.50', '2.00'):
    label = '$' + format(D(p), '.2f')
    assert cells(label, 2) == tuple(D(u * 2) * D(p) for u in users), label
for e in ('.001', '.005', '.010'):
    label = '$' + format(D(e), '.3f')
    values = tuple(D(u * 300) * D(e) for u in users)
    values += tuple(D(u * 300 * 12) * D(e) for u in users)
    assert cells(label, 4) == values, label
print('Verified 15 table rows / 36 monetary cells with Decimal.')
```
