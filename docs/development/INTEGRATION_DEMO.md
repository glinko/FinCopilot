# P0-15 synthetic integration checkpoint

This is a local, review-only integration candidate. It uses the existing
Keycloak sign-in, active tenant, Owner workspace selector and Mock Provider.
Do not enter real financial or identity records. Production deployment and
live banking remain outside this task.

## Try the local demo

1. In the owned development environment, follow the `README.md` setup and
   identity instructions. Sign in through `/register` or `/login`.
2. Select the active tenant and create a Personal or Business workspace at
   `/onboarding`. Create both types separately if needed. The Household type
   is available; collaboration and account sharing are not.
3. At `/today`, choose one of six synthetic personas and activate it. The
   operation requests `phase0-synthetic-v1` processing consent and creates
   only tenant/Owner-scoped Mock Provider data. Repeating the same parameters
   is idempotent.
4. Choose a workspace or Unified in the header. Today shows an exact server
   cash summary and paginated transactions. Accounts shows the same summary
   and paginated account metadata. Each ownership/currency combination stays
   separate; unknown balances and observation times are labelled.
5. Review `/settings/privacy` to inspect or revoke consent. After revocation,
   refresh the screen to verify that inaccessible data is unavailable. Use
   **Reset this dataset** while its activation receipt remains in this tab;
   otherwise use `make reset-demo DATASET_ID=... SESSION_FILE=...` with the
   receipt retained by the owner. Reset is authenticated and scoped.

The UI does not yet persist onboarding goals/interests or offer an atomic
Personal+Business creation choice. Clean bootstrap, worker/restart, browser
and two-tenant end-to-end evidence are pending P0-15 review. P0-14 remains an
open hard dependency for full P0-15 acceptance. The current local checkpoint
must not be interpreted as phase completion.

API additions: `GET /api/v1/demo/profiles` and `GET /api/v1/summary/cash`.
Both require a verified active tenant; cash summary additionally resolves the
Owner workspace scope. `known_current_minor` is the exact sum of accounts
with a current observation, or null if none exists; it is not a guaranteed
complete or spendable balance.
`valued_account_count/account_count` indicates coverage, and
`observation_complete` flags unknown observation time.
