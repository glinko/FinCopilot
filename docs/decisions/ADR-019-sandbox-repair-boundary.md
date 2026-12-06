# ADR-019 — Existing Sandbox Profile repair

Status: accepted design, 2026-12-06. P1-07, base fb1a0ca. Maintainer:
«Да, разрешаю этот ограниченный Sandbox repair». This accepts the bounded
client-capability design below, not deployment, new vendor experiments or phase closure.

The Phase 1 lifecycle plan calls for repair of an existing connection. Accepted
ADR-018 authorizes P1-05 browser tokens for fresh empty exclusively owned Profiles:
"use only a newly created independently owned context whose actual remote Profile
is verified empty". This proposal leaves that initial-link boundary unchanged.

Quiltt repair uses the existing connection and its populated Profile. Its SDK
still requires a Profile-wide token. Replacing that Profile to satisfy the empty
check would lose verified identity and is not an acceptable repair implementation.

Proposed bounded extension for synthetic Sandbox only:

- Explicit repair consent and current BFF/Owner/tenant/source generations.
- Exact existing configured Sandbox Profile, one authorized source workspace and
  one connection. Independently verify the entire current remote inventory belongs
  to this source and actor; deny extra/unmapped/unknown/subset/shared scope.
- Token in browser memory only; reuse authenticated encrypted revocation escrow,
  independent cleanup capability, real provider expiry and crash/uncertainty rules.
- Repair references the existing verified connection. Callback is only a hint;
  backend verification controls success. Unknown/replaced connection/account IDs
  require explicit identity evidence, never suffix/name matching or new bank facts.
- No production/customer data, new providers, payments, runtime activation,
  external mutation experiment or deployment is authorized by a design decision.

Alternative: implement Mock repair, durable lifecycle/local disconnect and honest
Quiltt unavailable/approval feedback now; retain external browser repair as an
unapproved follow-up. Do not label that alternative a verified Quiltt repair.

Cancellation of repair withdraws only that attempt/token, never the entire source
Profile or historical data. P1-05 cancellation retains its original fresh-Profile
behavior. Replaced IDs remain an explicit unresolved identity result, not success.
This resolves the client-capability question; ordinary P1-07 implementation may
continue under delegated step completion without a second approval of this design.
