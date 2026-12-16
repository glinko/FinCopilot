# P2-43 — Private phone verification and recovery

Status: completed, maintainer_accepted after implementer verification at a693edf0 under [step policy](../../STEP_ACCEPTANCE_POLICY.md). Base 2ea4d55f1ca9a55f0b07562f8a2ecaf881e5ed71,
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

### Source-bound results

R31 reached signup, wrong code rejection, BFF identity, replacement proof
and confirmation. The driver stopped at the change completion check and
cleaned the run. No root cause is asserted from that coarse stage. R32 added
a separate post-confirmation check, bounded failure diagnostics, a closed
tenant intent, cross-tenant negatives and an identity-only API boundary.
The owned issuer health probe allows 46 checks within the existing 240 s
startup cap. No authentication, SQL or OTP timeout changed.

R32 db5048fbd4982988986e268fcec87fad533a408d ran
`.venv/bin/python scripts/verify-tenant-identity.py --phone-lifecycle`
on Linux amd64 with the pinned Keycloak image, disposable PostgreSQL,
Redis, BFF, gateway and Chromium. Exit 0 in 509.91 s. Six private messages
(four codes and two previous-contact notifications), no residual messages,
bounded log inspection passed and the entire disposable stack was removed.
The default shared runtime was not used.

| Cases | Observations |
| --- | --- |
| USR-02-AC1, R2-PHONE-01, MR-02 | The owned provider was present and selected, native SMS transport absent. The real form consumed a captured code after denying a wrong code. Other, omitted or duplicate tenant parameters failed. |
| USR-02-AC2, TR-15, TR-19 | No tenant or membership after signup or fresh login. Same application UUID after replacement and recovery. Protected workspace and branded entry excluded. No email claim used. |
| USR-02-AC3, MR-07, TR-14 | Confirmed a standalone key before first login, verified the replacement, denied the saved session cookie and old number, denied recovery with an invalid key, reset with independent proof and denied the old password. Previous contacts notified. |
| MR-04/05/11, TR-13 | JVM driver against exact image jars under assertions includes clock boundaries, wrong bindings, atomic supersession, combined budgets, concurrent issue/consume and replay. Browser denied fourth send after cooldown. No claim of a wall-clock five-minute browser expiry run. |
| MR-16 | Separate private sink and controller keys, no published port, read-once slots, health/ownership and cleanup checks. Actual proof and log checks above. |

For unchanged data-plane cases reuse [P2-41](P2-41_REPORT.md) CI67 restricted
DB, worker and protected upgrade/restore results and [P2-42](P2-42_REPORT.md)
R28 tenant regression, legacy login and revocation evidence. The new profile
denies downstream requests before those handlers. There is no new grant,
export, cache authority or schema. The run applies a clean migration. No
fresh full worker, upgrade or hosted legacy-browser regression is claimed.

### Reproduction

From the checkout on the verification VM with the project environment and
normal command path, use the isolated command above and the following checks.

```sh
export PYTHONPATH=apps/api/src:packages/financial-domain/src
nice -n 19 .venv/bin/python -m pytest -q --tb=short $(find tests/repository tests/backend/unit -maxdepth 1 -name "test_*.py" | grep -E "(identity|session|public_brand|issuer|revoc|capture|keycloak|enroll|progress|review_sync|phone|auth|settings)[^/]*.py$" | sort)
node --test --test-reporter=tap tests/browser-contracts/*.test.mjs
```

Windows targeted suite exit 0, 523 passed with 129 subtests. Broader selection
on Windows exit 1, 1072 passed, 38 skipped, 161 subtests and one missing
POSIX fcntl failure in snapshot locking. Identical selection on Linux at
db5048f exit 0, 1111 passed and 170 subtests. Windows Node contracts exit 0,
189 passed with four platform skips. Ruff check on changed Python files,
`cd apps/web && eslint tests/phone-lifecycle.mjs tests/tenant-identity.mjs`,
`python scripts/check_repository.py --syntax` after adding the report and
`git diff --check 2ea4d55` passed. CI and deployment were not run.

R33 b9fe3e0 added an explicit check of the retired recovery key and actual
confirmation POST. It stopped before provisioning at the 2 GiB free-space
check. Released three exact obsolete R31 build-cache records, retained the
guard and retried the same commit as R34.

R34 on b9fe3e0 passed the browser assertions including refusal of the retired
key but exited 1 during private sink closure. Container removal succeeded.
The parent now waits for the authenticated close reply before releasing
PID 1. Listeners have already closed, and a missing signal fails within ten
seconds. Four additional tests cover owner signal, EOF, wrong value and
timeout. Windows `python -m pytest -q tests/backend/unit/test_identity_phone_capture.py`
passed 23 cases. R34 Linux Python passed 1111 plus 170 subtests. The Node
invocation initially lacked the user binary directory. With $HOME/.local/bin
on PATH the Node command above exited 0, 192 passed and one platform skip.

**Final R35** da48907999904e551f9ef1c58adb3d7a8c1c1b31, same isolated command,
exit 0 in 485.74 s. Entire R32 matrix passed again, including six captured
messages, stable UUID, previous-session and previous-password denial, now
specifically rejecting the actual retired key. Sink exit, empty capture,
bounded service log verification and disposable cleanup passed. The Linux
Python selection above passed 1111 tests and 170 subtests on this revision.
Only test cases and documentation follow. USR-02-AC1, USR-02-AC2 and
USR-02-AC3 are verified for this internal phone slice only. No new
authorization to deploy or to use a real phone. P2-44 owns the later
broker and linking contracts. Phase 2 remains open.
