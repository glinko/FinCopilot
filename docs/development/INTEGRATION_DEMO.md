# P0-15 synthetic integration checkpoint

This is a local, review-only integration candidate. It uses the existing
Keycloak sign-in, active tenant, Owner workspace selector and Mock Provider.
Do not enter real financial or identity records. Production deployment and
live banking remain outside this task.

## Try the local demo

1. In the owned development environment, follow the `README.md` setup and
   identity instructions. Sign in through `/register` or `/login`.
2. Select the active tenant and choose Personal, Household, Business or Both at
   `/onboarding`. Both creates a Personal and Business workspace atomically.
   Select goals/interests for this visit, then choose a synthetic demo persona.
   These interests are not persisted or used for advice. Collaboration and
   account sharing are unavailable.
3. Activate there or at `/today` using one of six synthetic personas. The
   operation requests `phase0-synthetic-v1` processing consent and creates
   only tenant/Owner-scoped Mock Provider data. Repeating the same parameters
   is idempotent.
4. Choose a workspace or Unified in the header. Today shows an exact server
   cash summary and paginated transactions. Accounts shows the same summary
   and paginated account metadata. Each ownership/currency combination stays
   separate; unknown balances and observation times are labelled.
5. Review `/settings/privacy` to inspect or revoke consent. After revocation,
   refresh the screen to verify that inaccessible data is unavailable. Use
   **Reset this dataset** even after a refresh; its ID is reloaded from the
   authenticated tenant-scoped registry. The operator can also use
   `make reset-demo DATASET_ID=... SESSION_FILE=...` with the retained receipt.
   Reset is authenticated and scoped.

The UI does not yet persist onboarding goals/interests. Clean bootstrap,
new-demo worker/restart and six-persona browser evidence are pending P0-15
review. P0-14 is accepted with follow-ups; dependencies are advisory under the
[maintainer decision](../implementation/MAINTAINER_CONTINUATION_DECISION.md). The current local checkpoint
must not be interpreted as phase completion.

API additions: `POST /api/v1/workspaces/pair`, `GET /api/v1/demo/profiles`,
`GET /api/v1/demo/current`
and `GET /api/v1/summary/cash`.
Both require a verified active tenant; cash summary additionally resolves the
Owner workspace scope. `known_current_minor` is the exact sum of accounts
with a current observation, or null if none exists; it is not a guaranteed
complete or spendable balance.
`valued_account_count/account_count` indicates coverage, and
`observation_complete` flags unknown observation time.
