# Quiltt — Core Concepts and sandbox access checkpoint

Evidence date:2026-12-04. P0-09 bounded access checkpoint only. Authenticated
Dashboard SANDBOX and read-only backend API authentication verified.
No profile, connection or financial data has been obtained in this run.
Provider selection/embedded rights remain unapproved.

## Sources actually read

Requested [Core Concepts](https://www.quiltt.dev/get-started/core-concepts.md)
defines six building blocks: Environment isolates provider data/configuration;
Connector is the embedded onboarding UI; Profile represents an individual;
Connection is an upstream financial-data source; Integration configures a provider;
API Key is backend access to its Environment. SANDBOX uses mock data and permits
50 Profiles; TEST is intended for CI. Their inactivity cleanup differs. These
are provider settings, not local tenant/workspace/access-grant semantics.

Only two additional pages were needed:

- [Authentication](https://www.quiltt.dev/authentication): backend API secret
  authorizes Environment operations; Profile Session tokens scope GraphQL and
  Connector access. Secrets must stay server-side. Profile-scoped does not mean
  restricted to one of FinCopilot's financial sources/workspaces.
- [Profiles](https://www.quiltt.dev/api/profiles): profile CRUD and asynchronous
  deletion semantics; deletion and completed purge are distinct. No actual
  lifecycle behavior has been tested here.

The supplied https://www.quiltt.dev/llms.txt index could not be fetched: ordinary
HTTP reads failed and the browser reported a blocked resource. It was not
bypassed, mirrored or claimed read. Additional pages were selected through actual
Core Concepts/Profile navigation links; no full-doc crawl or speculative fetch.

## UI observations and access needed

https://sandbox.quiltthub.com/ opened /login and an embedded Quiltt Hub Connector
displaying a welcome to its demo. No Get Started/terms action, user data entry or
profile creation was submitted. This public demo has not provided a developer
Environment or API key for FinCopilot.

The official Dashboard from Core Concepts initially redirected to /login.
After the maintainer signed in in the in-app browser, its Environment showed
Sandbox mode, Profiles1/50, Quiltt Mock Data enabled and Request Production Access.
An existing concealed server API key has API version2026-04-01. No key was
created/rotated, production access requested or Account Numbers Connector enabled.
The brief existing-key reveal was followed by hiding it; plaintext was never
emitted to tool output, chat or disk. An initial page-scope WebCrypto attempt was
unavailable. On the maintainer's explicit autonomous-import request, standard
WebCrypto in the automation runtime encrypted the visible DOM text using a local
one-use public key; only ciphertext crossed tool output. Local decryption,
successful authentication and current-user Windows DPAPI storage followed.
No ready Quiltt plugin was found in the available directory. A narrow vault
lookup did not complete in the bounded window; no credential was obtained and
an empty vault is not inferred.

The read-only auth probe returned401 for an invalid token, then404 for the actual
Sandbox key on the same fresh random absent Profile. Reloading the DPAPI secret
with `--use-local` independently repeated that pair at2026-12-04T15:04Z. No existing
Profiles were listed, resources created or financial data read. An initial run
using urllib's default client identity got403 on the negative control and did not
send the key; an explicit truthful FinCopilot User-Agent resolved that response.
This demonstrates authentication, not mock connectivity, permissions isolation,
financial fields or lifecycle behavior. Connector
ID is additionally needed only if the requested experiment includes its UI.
Do not supply production Plaid/Quiltt secrets or bank logins. See the
[access runbook](../development/QUILTT_SANDBOX.md).

## Financial/security contracts to reconcile later

Environment/provider configuration, Profile, local tenant, financial workspace,
source permission, legal ownership and consent are separate identities. A key
or upstream connection cannot establish FinCopilot membership or authorization.
Never provide a Profile-wide token to a client entitled only to a subset of its
sources. No default tenant, admin bypass, profile-email matching or financial
attribution-to-access shortcut follows from these docs.

Quiltt sandbox scope is determined by the selected Environment/key; a familiar
API hostname alone is insufficient proof of sandbox. Verify the actual mode
before any profile/data request. Mock financial access, grants, cleanup, business coverage,
provider/enrichment configuration, webhook verification, prices and contractual
rights remain unknown until authorized isolated experiments and review.
