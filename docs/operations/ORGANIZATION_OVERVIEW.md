# Organization management and staff views

Use the isolated development site with synthetic data. Sign in and select
the organization. Current authority controls the list in **Organization roles**.
Opening a group does not grant a role. A platform operator has no implied
membership. The shared review site does not enable these isolated tools.

- **Administrator dashboard** opens /organization/. Counts refer to the
  current page when the member directory extends past 25 entries. The
  preview shows at most three people and five membership changes. Use
  **Manage participants** for current role and activation controls.
- **Manage invitations** opens /organization/invitations/. Enter the
  exact synthetic account subject from the isolated issuer. Issuance does
  not confirm an account exists. The recipient opens /invitations/ under
  that identity. Acceptance creates participant access only. Choose the
  organization explicitly. A revoked participant cannot rejoin this way.
  Cancel incorrect invitations. Only the author can resend after a minute.
  A replacement invalidates the older invitation. See
  [ADR-036](../decisions/ADR-036-isolated-organization-administration.md).
- **Edit settings and view history** opens /organization/settings/.
  Confirm the organization before saving. After a conflict, reload, review
  the current values and reapply only intended changes. The history shows
  membership, invitation and settings actions. Public branding and
  **Dashboard presets** remain separate.
- **Account review** and **Transaction analysis** open /staff/accounts/
  and /staff/transactions/. Select a date range with an exclusive end
  date, request only the fields needed, and search within that permission.
  A tenant administrator needs no self-delegation. Every identified record
  still requires the customer's current agreement and eligible source.
  Specialists require the matching current delegation. A filtered refusal
  does not establish whether the customer or account exists.
- **Organization statistics** opens /staff/statistics/ only with a current
  statistics_read grant for that exact organization. Suppressed statistics
  stay unavailable. This view provides no customer drill-down.

Queries are read-only and results clear after 30 seconds or when the view
loses its context. Recheck the current scope on access errors. Never use a
different organization as a fallback. No browser tokens or customer records
belong in incident reports.

## Database change

Apply p234_0067 after p250_0066. Only the private navigation function is
replaced. Existing membership, staff delegation, source permissions,
aggregate publication and financial policies remain authoritative.
For rollback deploy the compatible prior consumer and restore the previous
private navigation function through the reviewed downgrade. Do not reset
membership, change grants or rewind financial data.

Apply p232_0068 and then p233_0069 after p234_0067. Once installed,
disable the isolated tools if necessary and forward-fix or recover from
a protected copy. Downgrades across these two revisions refuse to discard
history. Run platform management quarantine before reopening a restored
copy. Check that old invitations are unusable and reissue explicitly.

## Role refresh

When the menu is empty, the shell waits for focus, page return, reload
or a new scope before looking for newly assigned tools. Refocus or reload
after the first role grant. Visible tools still refresh every 15 seconds.
Server authorization remains mandatory on every request. A failed check
does not permit reusing a previous role.
