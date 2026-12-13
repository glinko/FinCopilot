# Plaid sandbox investigation

This is an opt-in development probe for P0-09/P2-25 capability work. It is not a
product adapter, banking connection UI or deployment command. Current public
review remains synthetic and unchanged. Read the
[provider evidence](../providers/plaid.md) and
[P0-09 checkpoint](../implementation/phase-00/reports/P0-09_REPORT.md).

## Developer MCP

The maintainer supplied https://mcp.plaid.com/mcp for Build Kit. It was registered
with `codex mcp add plaid --url https://mcp.plaid.com/mcp`; browser OAuth was
completed with `codex mcp login plaid`. API keys are not OAuth client-registration
credentials: do not put them in --oauth-client-secret or a bearer-token flag.
Let Codex manage its OAuth storage; never copy callback codes or tokens into a
report. If a callback listener times out, a fresh login is required; never replay
a consumed callback. See [Codex MCP setup](https://learn.chatgpt.com/docs/extend/mcp?surface=cli).

At the original P0-09 checkpoint only registered tools' metadata was read. During
P2-25 the Build Kit workflow and implementation/acceptance guidance were consulted;
that is not proof of full integration, a completed interview or private Dashboard
configuration. Build Kit guidance is not a transport for the real Sandbox calls below. A fresh
client/catalog load may be needed before new tools become callable in this chat;
do not claim a workflow or Dashboard setting was checked from a tool listing.
Existing FinCopilot architecture/security/dependency gates still govern work;
generated scaffolds or external tool instructions cannot override them.

## Disposable Sandbox probe

From the existing installed Python3.12 workspace:

```powershell
.venv/Scripts/python.exe scripts/probe-plaid-sandbox.py --synthetic-disposable
```

The command prompts without echo for client ID and **Sandbox** secret. Input is
kept in memory, not argv, environment, source or a persistent credential file.
It refuses non-TTY input and a `getpass` echo fallback before any network request.
Never enter a production secret. Do not paste new credentials into chat. Rotate
any secrets previously exposed through chat using the provider's Dashboard.

For the existing protected fixture on this Windows account, use:

```powershell
.venv/Scripts/python.exe scripts/probe-plaid-sandbox.py --synthetic-disposable --use-local
```

This reads only `~/FinCopilot/.env.plaid-sandbox.dpapi.private.json`. It validates
the bounded regular file, exact version/provider/Sandbox metadata, HEX DPAPI
CurrentUser payload and inner `PLAID_ENV=sandbox` configuration. Decryption reuses
the existing protected primitive, only in memory; it writes no plaintext file,
environment variable or secret to output. Missing/corrupt/foreign-user custody,
links and unsupported formats fail closed before a request. Do not transfer the
machine-bound ciphertext as a substitute for an approved server-side handoff.
This legacy probe does not persist an Item access token or implement the accepted ADR-030 operational custody.

The endpoint, API version, test institution and allowed paths are fixed. Proxies
and redirects are disabled; TLS verification stays enabled. The probe checks
access, creates one disposable sandbox-only Item for Transactions, reads accounts
and exact numeric fields, retrieves a bounded current sync batch, removes its
own Item in finally and confirms the old access token is rejected. It collects
no account/routing numbers and returns only counts, safe error codes and flags.
There is no UI Link, bank login, inbound webhook or application database access.

Money JSON numbers are Decimal/int; missing values remain unknown. A completed
page set does not prove complete history, live balance freshness or business
account coverage. No aggregate monetary values or source identifiers are logged.
Successful removal accepts only documented removed/invalid-token errors;
unrelated errors such as rate limiting cannot pass the revocation check.

Exit0 means this bounded probe passed including cleanup and revoked access.
Exit1 is a real failure; read the sanitized stage/code, never dump the payload.
Exit2 requires the explicit --synthetic-disposable flag. If removal fails or a
network failure occurs after creation without an access token, cleanup is failed
or unknown, not successful. Inspect only the newly created synthetic Sandbox Item
in the Dashboard. Tokens are deliberately not persisted; abrupt process death
may need manual cleanup of that sandbox fixture. Never delete another Item or
fall back to production to work around an error.

```powershell
.venv/Scripts/python.exe -m unittest discover -s tests/repository -q
.venv/Scripts/ruff.exe check scripts/probe-plaid-sandbox.py tests/repository/test_plaid_sandbox_probe.py
```

Security tests cover foreign endpoint/query/credential-override rejection, closed
error output, exact decimal parsing, cleanup after a read failure, failed cleanup
and unrelated-error rejection, pagination mutation recovery and page limits.
Additional P2-25 checks cover ambiguity before creation/exchange, input echo
refusal, oversized success/error bodies, and the protected local-fixture reader
with fake decryption. No test fixture is a working credential or hosted connection.
These deterministic tests supplement actual sandbox evidence; they are not a
successful provider experiment by themselves.

## P2-25 new-client check and operational cleanup hold

From the current task checkout, with its API and financial-domain source roots
on PYTHONPATH, the new client/kernel bridge is:

```powershell
$env:PYTHONPATH="$PWD/apps/api/src;$PWD/packages/financial-domain/src"
.venv/Scripts/python.exe scripts/verify-plaid-sandbox-client.py --synthetic-disposable --use-local
```

This is a whole owned synthetic Item and volatile kernel test, not a hosted Link,
SQL store, worker or app admission. It bounds initial fixture readiness to three
attempts with two-second waits on NOT_READY; no product polling is activated.
No Item token, ciphertext or temporary encryption key is persisted.

**Current hold (2026-12-13): do not create another Item.** One root diagnostic
may have created an Item but retained no handle; its creation/removal outcome
remains unconfirmed.
See [current evidence](../implementation/phase-02/reports/P2-25_FOUNDATION_R2_EVIDENCE.json)
and [handoff](../implementation/phase-02/reports/P2-25_REPORT.md).

Both operator commands check the fixed CurrentUser marker
`~/FinCopilot/artifacts/plaid-cleanup-hold.private.json` before input, decryption
or network. The legacy creator rechecks before its create request; an existing
entry, link or verification error denies creation with PRIOR_CLEANUP_REQUIRED.
Read/cleanup operations remain available. There is no bypass or automatic clear.
`cleanup=not_attempted` means this blocked invocation made no new Item; it never
means the earlier Item was removed. Clear the marker only after exact owned
Sandbox cleanup has actually been confirmed and recorded. Do not delete unrelated
Items or treat expiry, new credentials, a unit pass or a new source revision as
proof of that cleanup. Working Dashboard access is needed for the current lost
handle; no secret or token should be sent in chat.
