# Plaid P2-25 workflow state

## Decision on 2026-12-20

The maintainer accepted [P2-25](docs/implementation/phase-02/reports/P2-25_REPORT.md)
for the managed Quiltt read and replay only. [PLD-DIRECT-01](docs/implementation/phase-02/PLD-DIRECT-01.md)
owns the deferred direct route, cleanup hold, credential replacement and
key compatibility. Preserve all recorded failures and open checks below.

## Original goal

Continue the existing FinCopilot P2-25 read-only Plaid Sandbox work through Quiltt,
verify scoped accounts/balances/transactions, canonical import and owned cleanup.
Direct supplied-key work remains deferred at the maintainer's request.
Workflow: `wf_d0662c2e44adcc6a`.

## Scope

- Product: Transactions, for ongoing synthetic transaction history and the
  associated provider balance observations. No guaranteed-fresh Balance product.
- Route: existing owned Plaid-only Quiltt Sandbox Connector, managed credentials.
  A Quiltt session capability is distinct from a direct Plaid access token.
- Platform: existing Next.js/React/TypeScript and Python/FastAPI web application.
- Geography: US Sandbox institutions, no production or real customer records.
- The maintainer confirmed retaining this scope in the guided workflow. No KYC,
  account-ownership product, income verification, payments, investments or
  liabilities add-ons. Recurring candidates remain the accepted independently
  derived analytics, not an assertion of Plaid Recurring Transactions entitlement.

Selection rules reviewed: SELECT-001/005/007/011/015, CONV-001/002 and BAL-001/002.
Transactions is the only current required product (SELECT-001); the generic PFM
add-on recommendation does not override the maintainer's explicit narrower scope
or the accepted data-minimization/consent contract. Real-time Balance, recurring,
Auth, Identity, Assets, Layer, Transfer and Enrich are not added to this task.
Plaid Link array placement and credential/token transport are controlled by
Quiltt on this route; do not silently replace its session/SDK API with direct Link.

## Observed configuration

Live Plaid Dashboard read: Sandbox Transactions access is present; the associated
client also has production entitlements, which grant no authorization to use them
here. All six Dashboard sections were retrieved: default Link customization,
empty redirect URIs, empty webhooks, empty Android packages and an unrelated Layer
template. No settings were modified and no credential values were retrieved.

Live owned Quiltt Dashboard: Sandbox environment, Plaid enabled and managed by
Quiltt; dedicated Connector lists only Plaid and Account Balances & Transactions,
with session authentication supplied by our BFF. Its Dashboard preview is disabled
because Authenticate is intentionally not enabled. Do not enable public profile
authentication or change to another connector merely to make preview launch.
Credentials may be replaced only after disabling the integration; no such change
was made. Managed-key success cannot prove supplied-key use (PLD-03).

## Human tasks

| Task | Why / applicable surface | Where | State |
|---|---|---|---|
| Rotate previously chat-exposed supplied Sandbox API secrets before resumed direct-key calls | GUIDE-006/021/022; direct route only, not Quiltt-managed credentials | https://dashboard.plaid.com/developers/keys | needs_human |
| Reconcile and remove only the exact uncertain owned direct diagnostic Item | Prior cleanup fence forbids blind new direct Item creation | https://dashboard.plaid.com | needs_human |
| Direct OAuth redirect allowlist | Empty on supplied client's Dashboard; needed if direct OAuth is resumed (GUIDE-011/TASK-003); managed Quiltt callback is a separate surface | https://dashboard.plaid.com | not_applicable to current managed route |
| Direct webhook registration | Empty Dashboard section alone does not prove missing Item webhook; current managed route uses Quiltt and no new public ingress is authorized (TASK-003) | https://dashboard.plaid.com | not_applicable to current managed route |
| Android / Layer configuration | Existing web-only task requests neither product | https://dashboard.plaid.com | not_applicable |

## Implementation checklist

- [x] Preserve explicit Sandbox-only environment and strict expected Plaid origin.
- [x] Keep all API keys/direct access tokens backend-only (GUIDE-001/002/003/004).
- [x] Preserve whole-Profile Owner proof, minimal ephemeral session capability,
  nonce, expiry, current consent, independent encrypted custody and owned cleanup.
- [x] Refresh the same trusted SDK asset's stale SRI after byte review and actual
  browser/CSP surface verification; no unpinned fallback.23 focused units pass.
- [ ] Execute the actual hosted Plaid-through-Quiltt UI flow and canonical import.
- [ ] Verify real supported data/lifecycle cases and actual owned Profile cleanup.
- [ ] Record per-route PLD/QMF results; unsupported or untested cases stay explicit.
- [ ] Run current-source acceptance checks and preserve their real verdict.

Direct transport already has versioned contracts and tests. On any later direct
change, review TXN-001/002/004/005/007/008/012/013, GUIDE-005/010/015 and DATA-007:
complete staged sync/restart, exact signs/nulls, pending/removal identities and
no partial cursor advance. Do not apply raw Plaid's positive-debit sign twice to
Quiltt's already-normalized debit-negative observations. An SDK exit is only a
hint; backend origin/inventory/ownership verification is authoritative.

## Acceptance

No full P2-25 or guided-workflow acceptance is claimed. The current static SDK,
backend foundations and historical native regression are separate from missing
actual managed connect/import/cleanup evidence. Sandbox success would not prove
production setup (SANDBOX-006/CHECK-008). The direct cleanup/credential fence stays
in force; no verdict is inherited across relevant source changes (GUIDE-014).

## Maintenance

Consult the connected Plaid build guidance before direct Plaid changes, and run
its acceptance checklist against the actual checked source before reporting them
working. This file records provider workflow state; accepted repository ADRs,
financial/access/consent invariants and maintainer instructions remain governing.
No third-party recommendation activates a new service or changes accepted scope.

## How to test

1. Use the source-bound owned P2-25 Sandbox fixture and its durable cleanup fence.
2. Open the accounts surface in a full top-level browser, not an embedded frame.
3. Use only a synthetic test institution; do not enter real banking credentials.
4. After explicit synthetic read consent, verify SDK success, backend expected
   origin, account selection and actual canonical transaction/balance records.
5. Perform supported lifecycle checks and delete only the exact owned test Profile
   through the recorded recovery path. Never infer deletion from an empty snapshot.

## Decisions made

- Existing route/API/contracts are retained (GUIDE-020); no new direct endpoints
  or production connectivity are introduced by this workflow.
- The maintainer selected the guided workflow and confirmed the current minimal
  product/verification scope. No repeated scope permission is needed.
- Direct supplied keys and managed Quiltt credentials remain independent results.
- Provider privacy, customer admission and account/source authority remain separate.

## Open questions

- Actual managed bank journey and cleanup outcomes remain to be observed.
- Direct supplied-key rotation/uncertain Item cleanup remains a distinct deferred
  route; it does not prevent independent managed-route implementation work.


### Current managed-route check

Actual managed run5 reached the Quiltt modal but did not complete bank selection
or canonical import. Owned Profile/session cleanup and subsequent404 were
verified; these are cleanup evidence only. The connected acceptance service was
re-read after cleanup-transport changes and remains INCOMPLETE: no end-to-end
two-persona/product evidence has been submitted. Direct Link/token/cursor/webhook
and supplied-key rotation items keep their distinct deferred-route scope. No
provider acceptance or secret rotation is inferred from this managed attempt.

### 2026-12-15 · managed run 17

[Managed scenario](docs/implementation/phase-02/reports/P2-25_MEDIATED_R17_EVIDENCE.json)
at cc96d89 verified two scoped accounts with balances and 33 transactions.
Two exhausted reads preserved 33 canonical records. Owned cleanup passed.
The maintainer retained the direct-route deferral. No direct key or Item
was used. Provider-internal exchange and same-key use remain unverified.

The full review returned FAIL with all 15 checks reported. CHECK-008 and
013 passed for the managed journey only. CHECK-001/002/004/005/006/007/014
are outside this one manual managed read. CHECK-003/009 remain open for
previously exposed direct credentials and uncertain Item cleanup. CHECK-010
requires delivery and change coverage. CHECK-011 needs full review.
CHECK-012 still requires customer-facing resumption after session loss.
CHECK-015 lacks a second fully successful persona. Historical run 13
cannot supply that proof. No general acceptance or deployment claim.
