# Getting authorized Quiltt sandbox access

This is the current P0-09 onboarding plan, not an implemented provider adapter.
The [provider note](../providers/quiltt.md) records exact sources and UI evidence.
Current access blocker: developer Dashboard authentication and a verified
SANDBOX Environment/backend secret are missing. No banking access was enabled.

1. Sign in to https://dashboard.quiltt.dev using the intended developer account.
   The observed login form requests Email and also offers Sign Up. The operator
   completes authentication, any new password, binding terms or credential
   generation; do not send sign-in links/codes or secrets through chat.
2. Select an existing development Environment or create one explicitly in
   **SANDBOX** mode. Confirm the actual mode in Dashboard, not merely its name
   or the API hostname. Do not select Production or connect real accounts.
3. Prepare the **API Key secret for that Environment** in approved secret
   storage (e.g. a scoped Bitwarden entry) or a local ignored test configuration
   with restricted access. Do not place it in .env.example, source, frontend,
   command arguments, logs or the deployed review environment. A Plaid key is
   not a substitute for a Quiltt key. Environment metadata may be recorded
   privately; no key or profile/customer ID belongs in a report.
4. For later Connector UI testing, also identify the Connector in the same
   SANDBOX Environment. An initial server API access check does not need bank
   credentials, full account/routing numbers, user PII or a public webhook.
5. Only after mode/key access is verified, define a disposable synthetic profile
   experiment and minimum query fields. Record documented/demonstrated/unknown
   separately; test cleanup and revocation without touching other Profiles.
   Profile deletion and background purge must not be reported as the same event.

https://sandbox.quiltthub.com/ is the supplied demo UI. Its welcome screen is
accessible but does not prove the operator owns a developer Environment or key.
Use Dashboard access for the FinCopilot integration investigation.

Session tokens must be issued server-side after matching local tenant/source/
consent grants; a provider Profile scope can be broader than local source access.
Keep Environment API secrets on the backend. These are design constraints,
not claims that token issuance, provider mapping or authorization is implemented.

Only Core Concepts plus the needed Authentication and Profiles pages were read.
The requested llms.txt index was unavailable; no substitute full-doc crawl was
performed. No API test passed, resource was created, key stored, new infrastructure
provisioned, provider selected or review deployment changed in this checkpoint.
