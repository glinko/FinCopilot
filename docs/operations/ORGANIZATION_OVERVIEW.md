# Organization management and staff views

Use the isolated development site with synthetic data. Sign in and select
the organization. Current authority controls the list in **Organization roles**.
Opening a group does not grant a role. A platform operator has no implied
membership. The shared review site does not enable these isolated tools.

- **Administrator dashboard** opens /organization/. Counts refer to the
  current page when the member directory extends past 25 entries. The
  preview shows at most three people and five membership changes. Use
  **Manage participants** for current role and activation controls.
- Customer enrollment and staff invitations are different. P2-32 owns
  staff invitation delivery and acceptance. Do not infer a pending count
  from enrollment. The organization name and logo are read-only pending
  P2-33. **Dashboard presets** requires current entitlement. Brand
  publication remains a separate, explicitly authorized operation.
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
