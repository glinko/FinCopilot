# Provider webhook security — P1-10

The opt-in receiver is `POST /webhooks/v1/quiltt/{endpoint_id}`. A local random
endpoint UUID selects an operator-owned subscription; it is not a secret or a
tenant/financial permission. No browser session or OIDC identity is impersonated.
Default startup has no registry and returns404. Existing reverse-proxy exposure
and hosted subscriptions are unchanged. Direct Plaid verification is not enabled.

## Verification contract

Checked2026-12-06 against official [Quiltt verification](https://www.quiltt.dev/webhooks)
and [setup examples](https://www.quiltt.dev/webhooks/setup). Version1 signs the
concatenation of ASCII `1`, the original Unix-seconds header and exact body bytes,
without separators. Compare canonical Base64 HMAC-SHA256 using constant-time
digest comparison. Never parse/reserialize JSON to verify a signature.

Timestamp distance from current UTC must be at most300 seconds in either
direction. Reject missing/duplicate headers, noncanonical timestamps/signatures,
content encoding, mismatched Content-Length, non-JSON media, bodies above256KiB
and slow reads. Read and persistence each have a5-second deadline. Verify before
JSON parsing or any database operation. JSON rejects duplicate keys/nonfinite
constants, excessive nesting and more than100 events; whole-batch persistence is
atomic. RequestContext/ErrorBoundary keep bodies, headers and DB errors private.

Each subscription has independent protected keys. At most two keys permit bounded
rotation; both signed time and verification time must be inside a key's explicit
validity interval. Remove the previous key after overlap; restart from the updated
file. Do not reuse API/session/vault keys. A key file is an absolute, owned regular
Linux file, mode0600 or stricter, at most32KiB; final symlinks are refused. Windows
does not silently weaken these filesystem controls. Secret values are never in
SQL, OpenAPI, diagnostics, queue envelopes or examples. Configuration models redact
their representation; loading failures return a fixed error.

## Resolution and authorization

Require SANDBOX mode and exact configured Environment ID. The maintenance-owned
`webhook_subscriptions` row pins tenant, configuration, configuration generation,
Environment and local endpoint generation. Server resolution joins that namespace,
verified binding and exact Profile plus external source/account reference. Reject
unknown or ambiguous references with no ACK and no default tenant/owner fallback.
Payload metadata cannot grant access. A valid signature alone grants no consent.

The narrow database writer checks active tenant/member, independently recorded
source authorizer, actual workspace Owner/membership, current financial_data
consent, original namespace, connection and verified active Profile/configuration/
binding. It locks these roots through commit. A disconnected source, pending
repair or expired/revoked authorization cannot schedule acquisition. It captures
the current consent ID/revision and relevant lifecycle/source/tenant/member/
workspace generations; dispatcher and consumer compare that same proof against
current locked state. Regranting consent or re-enabling a subscription cannot
revive an old hint. Tenant administrators have no additional source authority.

These fixed functions trust application verification as the request-authentication
boundary; database credentials are not an alternative public receiver. They can
write only minimized notification metadata, never bank facts or access grants.
Runtime direct DML, private helpers and subscription/delivery reads are denied.
Existing source-owner RLS still governs inbox reads. Notification workers use the
separate restricted worker role, active tenant-bound principal, explicit assigned
subscription and exact unexpired claim. No general app-table SELECT/DML is granted.

## Supported hints and enablement limits

The [documented schemas](https://www.quiltt.dev/webhooks/schemas) support the
selected connection events, existing mapped account.created/account.reconnected,
and profile.ready with an explicit verified metadata.connectionId. Retain only
event ID/type, occurrence time and an optional exact startDate/endDate pair.
These are pull/reconciliation hints, not ordering, ownership, money, completeness
or deletion evidence. Arbitrary record/status/financial fields are discarded.
Do not infer an empty change feed from absent date metadata.

Profile-wide/deletion, balance, payment/owner-verification, statement, unknown
events and unmapped new/reconnected identities are rejected for explicit operator
or future consumer reconciliation. No profile-wide fan-out or automatic mapping
is introduced. Subscribe only to supported scope after verifying its mappings.
Provider-hosted delivery/rotation/retry and subscription configuration remain
pre-enablement checks; offline vectors do not certify vendor delivery or rights.

Failures use fixed HTTP errors:401 invalid verification,413 size,415 media,
422 malformed/unsupported shape,409 unresolved/stale/conflicting scope,503 storage
or deadline failure. Only a committed minimized batch receives204. Retries within
the timestamp window deduplicate; old signed requests are rejected even if their
event ID is known. A newly signed retry can deduplicate the same event later.

See [inbox/dispatcher](../architecture/WEBHOOK_INBOX.md) for durable recovery and
retention/consumer obligations. Synthetic-only current consent is unchanged; this
does not authorize production, new purposes, data rights or customer records.
