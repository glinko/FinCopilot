# P0-05 — Identity & Authentication

| Field | Value |
|---|---|
| Phase | 0 — Product & Technical Foundation |
| Status | Proposed; implementation not verified |
| Criticality | Critical |
| Source | [PHASE_00_FOUNDATION.md](../../phases/PHASE_00_FOUNDATION.md), sections 0.3, 0.11, 0.13 |
| Hard dependencies for acceptance | P0-02, P0-03, P0-04 |
| Start dependencies | P0-02, P0-03, P0-04 |
| Review required | Yes |

Follow the shared [Execution Protocol](../EXECUTION_PROTOCOL.md) and [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md). The existing repository may differ from this specification; reconcile before implementing and do not silently weaken invariants.

## 1. Objective

Implement OIDC-based identity and secure session handling without building a custom password system.

## 2. Context and dependency readiness

Read PROJECT_VISION, Phase 0, AGENTS.md (where present), relevant ADRs and accepted dependency reports. Hard dependencies must be verified before acceptance. Start dependencies permit preliminary work only; cross-cutting tasks must return for final integration review. P0-09 sandbox exceptions require explicit approval, not a fictional pass.

## 3. Pre-implementation audit

Inspect OIDC realm, client registration, discovery/JWKS, API auth middleware, frontend routing, cookie/session strategy and existing user model. Decide browser/BFF or equivalent documented token flow.

Record base revision, baseline checks, existing implementation, gaps, reuse and proposed deviations before editing code.

## 4. Functional requirements

- Use OIDC authorization code flow with PKCE and state/nonce where applicable; provider-hosted registration/sign-in. Validate issuer, audience, expiration, signature and applicable claims on backend; reject ID tokens as API access tokens unless a reviewed protocol explicitly permits them.
- Map identity using immutable (issuer, subject), not email; create internal UUID idempotently and store only required email/metadata. Handle concurrent first sign-in safely.
- Implement /api/v1/users/me, protected API dependencies and protected app routes. Implement logout/session expiry, cookie security (HttpOnly, Secure in TLS environments, appropriate SameSite), CSRF defenses and restrictive redirect/CORS policy.
- Do not grant workspace or banking permission from authentication alone. No self-assigned roles in tokens or request bodies. Document MFA availability and session/revocation limitations.

## 5. Technical requirements and architecture constraints

Use the Phase 0 modular monolith and accepted ADRs; prefer existing interfaces and pinned dependencies. All changes must satisfy the task-specific requirements above, shared execution protocol, and existing security and financial invariants. Use explicit types, bounded inputs and deterministic tests. Where names or paths differ, document the mapping rather than duplicating components. Do not introduce production integrations or future-phase features.

## 6. Implementation steps

1. Record ADR for identity flow and threat assumptions; configure test clients and redirects.
2. Create user migration and unique identity constraint; implement token verification and principal mapping.
3. Wire frontend login/register/logout and authenticated API requests.
4. Test invalid claims, expired tokens, cross-user access, concurrent provisioning, CSRF and redirects.

## 7. Deliverables

OIDC config, identity module, user migration, authentication dependency, login/register/logout flows, tests and API docs.

## 8. Security requirements

No password storage, token logging, persistent browser tokens without approved design, open redirects or insecure production cookie settings. Use controlled JWKS caching/rotation and fail closed for unverifiable tokens.

## 9. Test scenarios

| Test ID | Scenario | Expected result | Evidence status |
|---|---|---|---|
| P0-05-TEST-001 | Valid OIDC sign-in and /users/me | Correct internal principal returned | Pending |
| P0-05-TEST-002 | Wrong issuer/audience/signature or expired token | 401; no data returned | Pending |
| P0-05-TEST-003 | Concurrent first login for same issuer/subject | One internal user record | Pending |
| P0-05-TEST-004 | Different subjects with same email | No account takeover or automatic merge | Pending |
| P0-05-TEST-005 | Invalid state/nonce or unauthorized redirect | Flow rejected | Pending |
| P0-05-TEST-006 | Expired/logged-out browser session | Protected UI/API no longer usable within documented session semantics | Pending |

Execute relevant existing regression checks in addition to these cases. Record exact commands and outcomes in the task report. Pending evidence is not a passing test.

## 10. Acceptance criteria

- [ ] Provider-backed registration and sign-in work in dev.
- [ ] Backend verifies tokens and maps immutable identity.
- [ ] Unauthorized requests fail closed and session protections are tested.
- [ ] User schema and migration verified; no passwords or real tokens stored in Git.
- [ ] Known provider logout/revocation limitations documented.
- [ ] Task report documents actual implementation, evidence, deviations, known limitations and handoff.
- [ ] Reviewer accepts the change against the current repository revision.

## 11. Out of scope

Custom identity provider, production Cognito provisioning, account recovery beyond OIDC, workspace access rules.

## 12. Documentation and ADR updates

ADR-008; authentication flow and session/security documentation.

## 13. Completion report and handoff

Create `reports/P0-05_REPORT.md` using the shared template. Record implemented and deferred work, actual test results, migration considerations, security review and unresolved blockers. Do not mark completed until reviewed.

P0-06/07/11/15 receive authenticated principal contract and protected routing.

Do not automatically start another task.

## CR-0001 approved amendment — 2026-12-02

Authority: [approved scope](CR-0001_APPROVAL.md) and [ADR-014](../../decisions/ADR-014-tenancy.md). Original requirements/test IDs remain mandatory.

Retain issuer+subject OIDC/PKCE/BFF/CSRF. Add explicit active tenant membership/enrollment/selection, scoped session generation and revocation/suspension revalidation; no email/domain/login fallback or financial admin bypass. Preserve truly global auth/JWKS/revocation. WL-02/03/04/05/20 and hosted regressions.
