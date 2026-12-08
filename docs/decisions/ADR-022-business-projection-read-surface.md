# ADR-022 — Read-only limited business projection API/UI

Status: accepted maintainer decision,2026-12-08. Authority: after the explicit
P1-20 question about extending ADR-021's internal projection to API/UI, the
maintainer answered «Да. Разрешить». Resume baseline48fe5a59731e60044fe767502e4674cc8168b9b1.
This supplements ADR-021's internal-only delivery boundary; its financial,
authorization, revocation, field and synthetic-only restrictions remain unchanged.

Expose only read/list presentation of already issued grants through the existing
locked BFF session/current selected tenant and generation. Call the existing fixed
business_projection_read/list functions as the actual recipient. No Owner
impersonation, workspace-Owner dependency for recipients, generic source query,
table permission, new role or administrative bypass. An Accountant membership
alone still grants nothing. Grant creation/revocation stays in the existing
internal service; no invitation, role enrollment or sharing mutation UI/API is added.

Per-entry fields are exactly id, business_id, amount_minor, currency,
currency_exponent, date, merchant, purpose=business. Return only currently visible
projections, bounded pagination and continuation; no total, hidden identifiers,
source account/transaction/Profile, personal remainder, source amount, category,
tags, balances or notes. Unknown/foreign/revoked direct IDs share404. Recheck
the existing grant/source/consent/membership revision proofs for every read and
list. No cache or authorization inferred from the URL, role or earlier response.

The recipient opens an opaque share link. A permitted entry may link to the
bounded permitted list for its business ID, already included in its allowlist.
No tenant-wide business directory or new membership metadata is exposed. The
browser binds pending/state to the complete tenant/session scope, aborts stale
requests, revalidates on focus/verified-session events and removes data on denial.
There is no bank navigation, editable allocation or deduction claim on this surface.

Use synthetic fixtures only; no migration is needed. Preserve all28 immutable
migrations, SQL/resource limits, existing Owner-only source APIs, provider/worker
activation and separate deployment/phase gates. P1-21 still owns export/erasure/
retention and restore suppression. Approval of this read surface grants none of
those capabilities or real-data rights. Record positive HTTP/UI and negative
source/tenant/revocation/membership tests before P1-20 closure.
