# Getting authorized Quiltt sandbox access

This is the P0-09 access runbook, not an implemented provider adapter.
The [provider note](../providers/quiltt.md) records exact sources and UI evidence.
Dashboard authentication and SANDBOX mode were verified on2026-12-04. Quiltt Mock
Data is enabled; an existing server API key uses version2026-04-01. Its read-only
API auth check and reload from Windows DPAPI storage passed. Plaintext was never
printed or written to disk. No banking connection was enabled.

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

## Local access check (Windows)

After checking that the exact key belongs to the visibly marked Sandbox
Environment, run from the repository root:

```powershell
.venv/Scripts/python.exe scripts/probe-quiltt-sandbox.py --verified-sandbox --save-local
```

Copy the existing Sandbox API secret from Dashboard into the hidden terminal
prompt. No characters appear; press Enter once. Do not paste it in chat or a
shell command. This does not create/rotate a key. The probe sends only two GETs
for the same fresh random nonexistent Profile ID: invalid credential must return
401, the verified key must return404. It never lists existing Profiles, reads
financial records, creates a Profile, issues a Session or deletes anything.
Unexpected responses fail closed; no response body/header or ID is printed.
The shared api.quiltt.io hostname cannot itself prove Sandbox mode.

On success only, `artifacts/quiltt-sandbox.private.json` stores current-Windows-user
DPAPI ciphertext. This ignored file contains no plaintext key; it is tied to this
Windows user/computer and must not be copied into deployments or source control.
Existing files are never overwritten. A later check uses:

```powershell
.venv/Scripts/python.exe scripts/probe-quiltt-sandbox.py --verified-sandbox --use-local
```

Omit `--save-local` for memory-only hidden input. Storage requires Windows;
interactive input refuses an echoing fallback. There is no key/host/path override.
Failures print sanitized statuses only and are not passing evidence. The observed
2026-12-04 run returned401 for the invalid token and404 for the existing Sandbox
key; a second `--use-local` run returned the same pair. Requests identify the
client as `FinCopilot-Sandbox-Access-Probe/1.0`; the earlier default urllib identity
received403 on the negative control, so no real-key request was made in that run.

For this checkpoint the maintainer requested autonomous import of the visible
existing key. DOM text was encrypted in transient memory with standard WebCrypto
RSA-OAEP/SHA-256 before any tool output, then decrypted locally and saved through
DPAPI only after successful authentication. The one-use private transfer key was
itself DPAPI-protected and removed. The Dashboard secret was hidden again. The
unused hidden-input window was closed; no manual key input is now required.

The initial access checkpoint created no provider resources. The assigned
synthetic experiment below extends it. The requested llms.txt index was unavailable;
additional linked API/Connector pages were fetched only as needed, no full crawl.

## Owned synthetic experiment

The maintainer authorized this bounded P0-09 experiment. Existing Windows DPAPI
Sandbox key and matching Dashboard mode are prerequisites. No product adapter,
real institution, Account Numbers, paid signup, public receiver or deployment.

```powershell
.venv/Scripts/python.exe scripts/experiment-quiltt-sandbox.py start --verified-sandbox --synthetic-disposable
.venv/Scripts/python.exe scripts/experiment-quiltt-sandbox.py serve --verified-sandbox --synthetic-disposable --connector-id <existing-mock-transactions-connector>
```

`start` creates exactly two fresh UUID-scoped synthetic Profiles and Sessions,
with no PII. It refuses an existing experiment journal. Creation is not retried;
UUID ownership/nonce is journaled before mutation, verified before destructive
cleanup, and recovery state is current-user DPAPI ciphertext in ignored
`artifacts/quiltt-experiment.private.json`. Start failure attempts owned cleanup;
on process loss/ambiguous failure retain the journal and run cleanup explicitly.

`serve` opens only a random loopback port/path, serves no files and logs no
requests. HTML in memory contains only Profile A's Session, never the Environment
key. No-store, no-referrer, framing restriction and CSP are set. The official CDN
SDK uses preauthentication and the selected existing **Mock Data / Account Balances
& Transactions** Connector. Use its printed local URL; do not publish it. Confirm
only Mock Bank; the observed enrollment needed a reserved `.invalid` synthetic
email but no email OTP. Never supply an actual email or bank credentials to make
this test work. A successful callback must match Profile A. Keep B empty.

The helper's fixed HTTPS destinations disable proxy/redirect and pin version
2026-04-01 (successful API response header checked). Counts/statuses only in
output; financial bodies/amounts/names/IDs/cursors are neither logged nor saved.
JSON numbers are parsed with Decimal, nulls kept unknown; there is no summation,
minor-unit rounding or authoritative financial classification in this helper.

```powershell
.venv/Scripts/python.exe scripts/experiment-quiltt-sandbox.py snapshot --verified-sandbox --synthetic-disposable
.venv/Scripts/python.exe scripts/experiment-quiltt-sandbox.py refresh --verified-sandbox --synthetic-disposable
.venv/Scripts/python.exe scripts/experiment-quiltt-sandbox.py simulate-error --verified-sandbox --synthetic-disposable
```

Snapshot bounds transactions to80 pages of25, rejects repeated cursors/IDs,
changed counts, non-MOCK data and wrong account references/signs. Missing or
partial results are failures. Initial start may precede async data sync: retry
the read only after readiness, never repeat creation blindly. Cross-Profile
denial requires account:null and NOT_FOUND at the account error path, not arbitrary
GraphQL errors. A200 response with errors is not generally success. A later
snapshot compares an encrypted identity digest, including after repair.

After `simulate-error`, restart `serve` to load the owned Connection reference;
use **Reconnect Mock Data** and complete Mock Bank flow. The later snapshot must
show SYNCED and unchanged identities. Stop the server with Ctrl+C and close its
temporary tab when UI testing is done. No hosted infrastructure is changed.

```powershell
.venv/Scripts/python.exe scripts/experiment-quiltt-sandbox.py revoke-control --verified-sandbox --synthetic-disposable
.venv/Scripts/python.exe scripts/experiment-quiltt-sandbox.py disconnect --verified-sandbox --synthetic-disposable
.venv/Scripts/python.exe scripts/experiment-quiltt-sandbox.py verify-disconnect --verified-sandbox --synthetic-disposable
.venv/Scripts/python.exe scripts/experiment-quiltt-sandbox.py cleanup --verified-sandbox --synthetic-disposable
.venv/Scripts/python.exe scripts/experiment-quiltt-sandbox.py purge-status --verified-sandbox --synthetic-disposable
```

Revoke-control verifies token invalidation while A remains authorized; do not run
snapshot afterward, as its B session is deliberately revoked. Disconnect enqueues
work; its helper observes completion without resubmitting the mutation. Detached
data can remain readable. `verify-disconnect` is the read-only recovery check if
an earlier command was interrupted. Refresh202 means accepted, not current data;
the transaction refresh403 was later diagnosed as disabled Environment feature
access (see below), never a success claim.

Always run `cleanup` even after experiment failure. It checks only its owned
UUIDs/nonce, DELETE204, subsequent GET410/404 and old-token401. Failure keeps
recovery state; successful cleanup removes Session tokens from it. Profile purge
may be asynchronous. `purge-status` does only owned GETs and removes the encrypted
journal after both404; retain it if either410. It cannot infer backup retention.

2026-12-04 run observed2 accounts/168 transactions, successful repair and stable
identities, provider Profile isolation, revocation and disconnect; both Profiles
eventually404. See [evidence/limits](../providers/quiltt.md) and the P0-09 report.

## Diagnosing Transactions Refresh403

On an owned fresh Mock Connection after it reaches SYNCED, run:

```powershell
.venv/Scripts/python.exe scripts/experiment-quiltt-sandbox.py diagnose-refresh --verified-sandbox --synthetic-disposable
```

This uses the same encrypted ownership journal and refuses non-MOCK/not-SYNCED
Connections. It reads only Connection metadata, sends a negative credential
control (must be401), sends one real-key refresh request, then reads the same
Connection state. No balance refresh, permission change or automatic retry is
performed. Still run cleanup and purge-status afterward, even on failure.

For this endpoint's HTTP errors only, the helper reads at most16KiB plus one byte
and emits a closed reason code. The body/instruction/message/request ID are not
retained or printed. Oversized/non-JSON/unrecognized403 stays unclassified; a
generic Forbidden is not evidence of beta gating. Other endpoint errors retain
the previous no-body behavior. Authentication, missing Connection, busy/rate-limit,
feature gating, unsupported Mock/Sandbox and Connection state are distinguished.
The generic refresh command also includes the safe diagnostic reason now.

Observed result at15:34Z on2026-12-04: invalid credential401; real Sandbox key403,
reason environment_feature_disabled; SYNCED before/after. The API instruction
confirms Transactions Refresh is disabled for this Environment. Official docs
describe separate beta enablement through Quiltt Support. A valid key, existing
balances and successful balance refresh do not establish this feature entitlement.

Treat this403 as a provider feature prerequisite. Do not repeat/reconnect to
bypass it or classify the key as invalid. Operator-side beta enablement is the
next prerequisite for a successful refresh test; no activation/support request
was made. After approval/enablement, rerun once on owned SYNCED Mock data and
respect202 as async acceptance,409 busy and429 four-hour per-Connection limits.


## P1-02 FinGoal observation

After current Dashboard Sandbox/Connector verification, reuse `start`/`serve` above
with the existing Mock Transactions Connector and fresh owned A/B Profiles. The
legacy helper keeps its P0-09 display/journal label; the P1-02 report records the
new run and timestamps explicitly. Never reuse an unrelated existing Profile.

```powershell
.venv/Scripts/python.exe scripts/verify-quiltt-enrichment.py schema --verified-sandbox --synthetic-disposable
.venv/Scripts/python.exe scripts/verify-quiltt-enrichment.py observe --verified-sandbox --synthetic-disposable
```

`schema` selects actual FinGoal metadata. `observe` reads at most 80 pages of 25
owned Mock transactions, selecting minimal category/recurring/tags and timestamp;
validates B isolation and source-fact repeat stability. It emits only counts/status
and fixed provenance. No category/tag values, amounts, IDs, tokens or confidence
scores are printed. A source fingerprint is added only to the encrypted journal.
Run observe again to check stability, then use revoke-control/cleanup/purge-status
above. A 410 is deletion pending, not completed purge. Keep the journal until 404.
The recorded P1-02 run reached 404 for both Profiles and removed the journal.

Current Sandbox has no webhook subscription. Creating a receiver/subscription,
protecting the signing secret and testing signature/replay/delivery belong to the
scoped P1-10 plan. No public receiver or subscription is silently enabled here.
Real-business coverage and commercial/retention/white-label/AI rights remain
unknown; see the [matrix](../providers/QUILTT_SANDBOX_MATRIX.md).
