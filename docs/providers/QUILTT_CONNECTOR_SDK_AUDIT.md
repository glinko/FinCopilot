# Quiltt Connector SDK audit

## P2-30 · 2026-12-19

The current Connector script at the same HTTPS URL was downloaded twice.
Both bodies were identical. Replacing the literal revision 90c408a with
10832d1 in the previously verified 64,794 bytes reproduced the new body
byte for byte. No code, destination, origin policy or API change. Retain
90c408a and retire 9234e73. [Direct Chrome test](QUILTT_SDK_REVISION_DRIFT_P230_EXTENDED.json)
verified the new pair with application CSP and all four methods, without
creating a Profile. This asset test does not establish bank connectivity.
Rollback restores the previous pair and pauses new launches on drift.

## P2-30 · 2026-12-18

Two HTTPS downloads, including one with the loopback origin, gave the
same 64,794 bytes. Compared the formatted source to the retained 9234e73
body after verifying its SHA256 against the run 16 record. Revision
90c408a adds two error descriptions for unsupported or unresolved
institution IDs and passes callback metadata through an identity function.
Other differences are the revision and minified names. No additional
request destination, storage or permission. Keep 9234e73, retire 56674c6.
The [Chrome result](QUILTT_SDK_REVISION_DRIFT_P230.json) exercised the
two-entry integrity list and actual application CSP on a local test page.
No authentication, session, institution or bank data. To roll back restore
the run 16 pair and stop new attempts until a reviewed SDK is available.

## Historical reviewed pair after managed run 16

Chrome could not open the connector and the isolated controller reported
zero profile intents. Two independent request headers returned the same
64,270 bytes from the existing HTTPS URL with CORS enabled. Comparison
against reviewed revision 56674c6 found a single changed region, the
40-character embedded revision. The first 32,421 and last 31,809 bytes
are identical. Roll forward to 9234e73 and retain 56674c6. Remove 6acb63f.
No change to origins, permissions, callbacks or CSP. Unknown bodies still
fail before session acquisition. Roll back to the previous pair if needed,
leaving the connector unavailable for any unreviewed body.

[Chrome verification](QUILTT_SDK_REVISION_DRIFT_RUN16.json) exercised
the pinned loader surface under the application CSP without credentials
or a profile. This alone does not certify the bank journey.

## Historical reviewed pair after managed run6

The actual isolated Chrome run at15b4b0f rejected a third public SDK body before
any Profile intent (count0). Native Console reports a computed SHA384 matching
the newly fetched normal-TLS/no-redirect body. Byte comparison against the
previously reviewed64270-byte body proves only the40-byte embedded revision
changed; the32421-byte prefix and31809-byte suffix are identical. Storage/debug/
callback/CSP behavior is unchanged. [Exact comparison](QUILTT_SDK_REVISION_DRIFT_RUN6.json).

The loader keeps exactly two reviewed SRI values: previous6acb63f and current
56674c6. The oldest a26818b revision is removed, rather than expanding an
unbounded allowlist. Any other unreviewed body still fails before acquisition;
there is no unpinned fallback, public redistribution, CSP or lifetime change.
The actual owned run cleanup returned clean; its private Chrome window and
exact loopback tunnel are closed. Actual connected-bank/import evidence is
still pending against the updated pair. Earlier audit entries below retain
their own historical body and browser evidence.

## Exact reviewed revision allowlist — 2026-12-14

Actual full Chrome loading at107fc53 then received a second64270-byte vendor
revision. SRI correctly refused it before a provider request: the owned carrier
reported0Profile intents. Its explicit cleanup returned clean, removed the owned
directory/containers and closed the test browser; no banking/import result exists.

Both fresh standard and Chrome-like User-Agent requests reproduce that same new
body/ETag. A byte-exact comparison proves the only difference is the40-byte
embedded `revision` value at offset32421; prefix32421 and suffix31809 are identical.
This is evidence of content drift, not proven user-agent-dependent delivery.
[Closed comparison evidence](QUILTT_SDK_REVISION_DRIFT_2026-12-14.json).

The loader now supplies only the two reviewed SHA384 hashes in one standards-based
SRI attribute. Any third unreviewed body still fails before token/Profile
acquisition. No unpinned fallback, cache-busting claim of immutability, dependency
change, CSP weakening or local redistribution is introduced. Official
[HTML documentation](https://www.quiltt.dev/connector/sdk/html) and the
[React loader](https://github.com/quiltt/quiltt-sdks/blob/main/packages/react/src/hooks/useQuilttConnector.ts)
use the floating v1 asset; no supported immutable revision URL was established.

Second exact SRI: `sha384-QUVRIhQO0GTJ05DXdd2DNiB1phVAtXtkjV1qSvUlOc9D8QzTIhzEBpWUG0D2MWm3`.
Second SHA256: `f0b19dc5716f1006c1685616cfd88bf87c95c2e6e8e3645cff7d9e05916d71cb`.
Actual full managed connect/import/cleanup remains pending against this candidate.

## First current-asset refresh — 2026-12-14

During P2-25 continuation the official mutable v1 SDK no longer matched the old
P1-05 SRI value. The existing guard correctly refused loading before token/Profile
acquisition. The same fixed HTTPS URL was fetched with normal certificate checks,
no redirects and verified CORS; the64270-byte public script was statically reviewed
and pinned again. No SDK API, dependency, iframe/debug restriction, callback
validation or fallback behavior was changed.

Current browser SRI: `sha384-QqVfRvzvZMR+bMprYKiyeTPtoWrZYcckN+MUqXAQivbPuIdphr2oQR5a5kNJZijf`.
Public asset SHA256: `ce5872dd7edb854576ee98f83cda51b24654dc366f239d0491d842a648d23c43`.

Actual Windows Chromium loaded these precise SRI bytes: authenticate/connect/
resetConnector are functions. The exact application's current CSP was applied to
an owned local smoke document; both SDK beacon attempts were blocked by connect-src,
with zero API/Auth responses or Profile/session-management calls. No token,
connector flow or test Profile was created by this smoke. Static inspection found
no localStorage/sessionStorage/indexedDB/document.cookie references. Existing SDK
and panel tests:23passed. This proves asset/surface/CSP compatibility only; a real
hosted Plaid-through-Quiltt connection/import/cleanup is still pending. The existing
P1-05/P1-07 storage, token, callback and revocation contracts below remain in force.

## Historical P1-05 audit (previous asset)


Authority: accepted ADR-018 (maintainer option1 against169071b). The application
uses the documented low-level [JavaScript API](https://www.quiltt.dev/connector/javascript)
without React SDK SessionManager/storage utilities. No new npm dependency.

Audited asset: `https://cdn.quiltt.io/v1/connector.js`,64,085 bytes,
SHA256 `298c6ff1a3baed8d503fec6950b651885c071596b7bc038d161240a6f4f43fe6`.
Browser SRI:
`sha384-gS5nKxQhfTK14W0YOofQNkEcUFXEpZjpUmsx7XjWkv9s5MEg8vLj4eg4UgsGqbpO`.
This is an exact asset pin despite the vendor's mutable v1 URL. No fallback to
unpinned content. Changes fail loading before the server mints a session; inspect
the new bytes and repeat storage/callback/CSP tests before changing the hash.

Static inspection of these bytes found no localStorage, sessionStorage, indexedDB
or document.cookie calls. `authenticate` sets an in-memory engine token; options
are sent to the expected vendor iframe by postMessage. Token is not placed in its
URL. Callback metadata is an untrusted hint, not source/ownership evidence. The
vendor SDK accepts a broader domain family than the application callback contract;
FinCopilot additionally checks Connector/Profile identity and server-owned source
connection/account membership, nonce, current rights/generations and expiry.

SDK debug can include message data/token prefixes. FinCopilot refuses SDK launch
in debug-query mode or a framed parent. Its wrapper logs no token or metadata,
clears the mutable launch response token after authenticate, then clears SDK
authentication/Connector on exit, error, expiry and unmount. Late/repeated events
cannot restore an old attempt. API responses are no-store; no token enters browser
storage, query strings, app telemetry, ordinary financial endpoints or database
plaintext. Crypto-at-rest lives only in the revocation vault, under an independent
key. This does not promise physical erasure from JavaScript memory before GC.

The pinned parent SDK contains Honeybadger error reporting. Global document CSP
allows parent connect-src self only, so it cannot send notices or financial
payloads there. The policy is global because SPA navigation to Accounts does not
install a new document policy. Only the pinned CDN script and Quiltt iframe hosts
are allowed for this integration; browser script SRI/CORS enforce the bytes. Vendor
iframe internals, its own processors and deployment are a separate vendor trust
boundary, not certified by this audit. No customer-data or production right.

Live read-only checks using the existing protected Sandbox key confirmed Auth
introspection mode/version and the Account.connection schema field. The financial
API supplies the exact version header; Auth omits it and instead supplies apiVersion
in key introspection. This source-compatible correction preserves all identity/
Environment checks and rejects a conflicting Auth version header. See the
[REST contract](https://www.quiltt.dev/api-reference/rest). Session fields and
revoke/introspection paths remain fixed, not arbitrary HTTP inputs.

Evidence: SDK wrapper/component tests, real PostgreSQL/BFF fixture suites and
source-bound command results in [P1-05 report](../implementation/phase-01/reports/P1-05_REPORT.md).
These do not claim a new live vendor-hosted bank-link E2E run; P1-02's actual
synthetic experiment remains separate historical evidence.

Final read-only direct CDN GET returned200 with ACAO* and the same audited hash;
raw bytes match the committed SRI. Source-bound final validation is in the report.
## P1-07 reconnect extension

Accepted ADR-019 adds the same pinned SDK's documented reconnect invocation with
the exact existing connectionId. Script URL/integrity/CSP/provider configuration
are unchanged. Wrapper permits one active SDK flow, rejects substituted callback
connection/Profile/Connector IDs, clears the token on every exit/factory failure
and never stores it in browser persistence. Backend whole-inventory/generation
proof remains authoritative. New SDK unit negatives and the lifecycle runbook
cover this extension; synthetic browser fixtures do not prove vendor-hosted repair.
