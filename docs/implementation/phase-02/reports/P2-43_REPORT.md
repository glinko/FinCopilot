# P2-43 — Private phone verification and recovery

Status: in_progress. Base 2ea4d55f1ca9a55f0b07562f8a2ecaf881e5ed71,
codex/p2-25-plaid-integration (p225-plaid/FinCopilot). Maintainer accepted
P2-42 and [ADR-032](../../../decisions/ADR-032-sandbox-phone-verification.md)
for one disposable test issuer only. The normal Phase 2 approval gate stays open.

## Reconciliation and implementation

P2-38 found no installed phone verifier. Reuse P2-39's private delivery boundary
and P2-42's pinned JVM, transaction listener, BFF introspection and cleanup
pattern. P2-41's verified email enrollment remains separate. Neither contacts
nor selected organizations link accounts. The owned realm is dedicated to
the single fincopilot fixture with a closed membership policy. Encrypted login
state and the signed issuer marker bind to that instance. The approval does
not publish phone as a general brand method. Access to financial, enrollment
and management routes is excluded on this issuer.

- USR-02, R2-PHONE-01, MR-02. First-party Keycloak authenticator, template,
  private capture and browser driver. No local password endpoint. Random
  usernames and issuer subjects, no fallback email, no changes to the API schema.
- TR-13, MR-04/05/11. PhoneChallenges and its Java driver exercise bound
  consumption, expiry, cross-context rejection, rolling counters and concurrency.
  No real SMS, external service, load test or cost claim.
- TR-14, MR-07. Confirm an independent recovery key at signup, use the old
  password and key for contact replacement, and key plus possession for
  password recovery. Commit identity changes and session removal in the owned
  issuer, notify the prior fixture address after commit. Failed delivery
  is an evidence failure. No restoration of a disposable identity database.
- MR-16. The private Python sink and controller permit only two fixture
  destinations and bounded reads. No durable contact ciphertext is needed
  for the two-codebook fixture. Resolve a keyed index against the two constants
  in memory. Raw contacts and recovery keys are excluded from user attributes.
- TR-15/19. No changes to RLS, membership, staff or source policy, migrations,
  transaction data, exports, workers or public client. No expansion of authority.
  Existing phase-wide regression obligations remain separate.

## Verification log

Clean baseline. Initial scoped Python checks passed (300 before, 342 including
additional contracts and enrollment cases). Isolated network-disabled compiler
build passed on the owned Linux amd64 VM with JDK 21 and Keycloak 26.8.2.
R30 aff5de8 failed before startup because the Observer projection lacked the
accepted P2-42 record. R31 ce190ff includes the missing evidence. No publication
or change to the review portal. Initial local suite passed 517 tests and 129
subtests. Five subsequent boundary tests required the real request-context
middleware in their test fixture. The corrected targeted suite passed 30 tests.
Initial repository scan found the then-missing report links.

Rollback disables the isolated command and disposes of the run. No persistent
schema migration or issuer installation. Direct Plaid, actual SMS-L2-01 and
load remain out of scope. Phase 3 retains external delivery review, Phase 4
requires no financial contract changes.
