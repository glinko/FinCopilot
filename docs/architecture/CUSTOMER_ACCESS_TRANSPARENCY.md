# Customer access transparency — P2-22

The Privacy settings customer view reuses existing selected-tenant staff-analysis
and Owner privacy APIs. Source/test results are in the P2-22 implementation report;
this contract is not hosted activation or acceptance of the whole phase.

## Current interfaces and authority

Read the existing staff document, own authority and bounded audit endpoints under
the authenticated principal, selected tenant and current browser generation.
Document tenant and agreement/source-rights customer IDs must match the current
session. The audit API legitimately includes both customer and actor activity;
this customer view displays only rows whose customer_id is the current principal.
Offset pagination remains bounded25/10000 and shows that a page is incomplete.
No additional customer, contact, financial amount or source field is introduced.

Show actual document ID/version/digest/purpose and its Sandbox policy text;
recorded agreement state/revision/time/workspaces/accounts/fields/period and
later-source setting; independently recorded synthetic source-review rights.
Recorded acceptance alone is not proof of current staff access. Every financial
read still checks current role, agreement, source/purpose rights and consent.
No customer agreement acceptance/onboarding or staff delegation UI is added here.

## Withdrawal and stale responses

Explicit confirmation submits the existing agreement withdrawal endpoint with
current-session CSRF, exact current document, captured agreement coordinates,
expected revision and a new idempotency request ID. A recorded agreement can be
withdrawn without recapturing a larger current account inventory or regaining
financial processing consent. Migration p222_0050 preserves the original
accept/refuse path; current Owner/document/CAS/replay checks remain mandatory.

Clear displayed authority/audit on reload, tenant/session change and withdrawal.
Abort obsolete requests and suppress late responses. On either withdrawal outcome
invalidate protected sibling views: a lost response can follow a committed action.
Only a fresh actual server read can confirm the resulting state. No optimistic
grant, retained captured response, browser-stored proof or private error payload.

## Separate operations and limitations

Identified staff review permission, financial processing consent, provider
disconnection, scoped financial erasure, membership and global identity are
independent. Existing Owner export/erase uses real OIDC action reauthentication
and separate processing/local/provider/backup receipts. Current customer review
withdrawal does not erase facts, withdraw another person's rights, disconnect a
provider or recall information already released. Permanent membership removal,
ownership transfer and global identity deletion remain unavailable under ADR-025.

The global presentation preference is self-readable/resettable identity metadata;
financial source erasure does not reset it or imply global identity deletion.
Future contact/capture/enrollment/brand/preset and protected statistics producers
must integrate their own approved privacy boundaries before first use. No new
production retention period, external deletion call or provider license is granted.
