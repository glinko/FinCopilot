# Review registration activation — 2026-12-14

The maintainer explicitly authorized enabling registration for checking on the
existing `https://fincopilot.rootnode.cv` review/synthetic portal. This is an
operational configuration change, not completion of P2-25, P2-41 or P2-42.
Runtime source remains6fe9385, schema p225_0055; no application deployment occurred.

## Observed change and verification

Before the change, live realm `fincopilot-review` and its protected current import
seed had `registrationAllowed=false`. Under the existing operation lock, the
operator sent a partial realm update containing only `registrationAllowed=true`.
The subsequent full realm representation matched the prior representation in
every other field. The protected current realm seed was also updated to true.
No restart, membership/grant assignment, provider activation or new test user was
performed. Existing password-reset, email-verification and client/security
configuration were preserved; they are not claimed newly implemented or enabled.

Actual public HTTPS GET `/api/auth/login?mode=register` reached the same host's
genuine Keycloak registration route with HTTP200 and `kc-register-form`. Username,
email, first/last name, password and password confirmation fields are present.
Certificate validation was normal. No form was submitted: this proves that the
registration form is available, not a new completed signup/enrollment journey.
Use [the portal registration entry](https://fincopilot.rootnode.cv/register).

Protected before/after authority evidence and rollback values are retained at
`/srv/fincopilot/deployment-records/review-registration-activation-20261214.private.json`;
the minimized GET receipt is `review-registration-public-form-20261214.json` in
the same directory. These files contain no material intended for public export.

## Boundaries and handoff

Signup creates an identity, not automatic organization membership or access to
existing accounts. Confirm the genuine principal and explicitly authorized
enrollment before granting access. Never adopt a different identity by matching
email or infer banking/financial consent from registration.

The canonical `review-stack.py` template still defaults registration off; this
approval changes the current realm and its current protected seed only. Reconcile
the recorded operational activation before future prepare/import/restore actions;
do not infer the live setting from the default source template or silently turn
this into a new-instance/production default. To undo this activation, under the
operation lock apply only the saved previous flag and seed value after rechecking
target ownership/current state. Do not delete users or change their credentials.

P2-25 remains the active provider task: verify actual Plaid-through-Quiltt connect,
scoped canonical import and owned cleanup. The registration product sequence
remains P2-40 published entry, P2-41 explicit enrollment/onboarding, and P2-42
email registration/verification/recovery; those full steps are not closed here.
Load testing remains deferred.

Current hosted CI run49259248275 is failed: quality succeeded; restricted backend
integration stopped at the maximum24-month small_business demo case (751passed,
67skipped,1failure/1error); frontend preview failed after identity, and the API-image
audit failed exit2 at its unchanged high threshold. Root causes are not asserted
from these coarse summaries. Diagnose these actual CI defects as focused work;
do not lower SQL/security limits or describe native success as hosted CI success.
