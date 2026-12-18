# P2-51 · Management verification and recovery guide

Read with [current execution results](P2-51_REPORT.md), [registration levels](P2-51_REGISTRATION.md)
and the [story ledger](P2-51_STORIES.md). This table maps verification routes.
The browser exercises real internal services. Rejection, race and restore
coverage also depends on the restricted PostgreSQL suites in the linked reports.

| Cases | What to inspect | Evidence route |
|---|---|---|
| TA-01, TA-02 | Explicit enrollment and minimized registry, ordinary user denial | [Registry](P2-48_REPORT.md), platform-registry.mjs |
| TA-03, TA-04 | Cross-tenant and nested resource denials, enforced row security and separate financial authority | [Authorization](P2-31_REPORT.md), [staff](P2-15_REPORT.md), staff-readiness.mjs, PostgreSQL and worker checks |
| TA-05, TA-06 | Bootstrap retry, first admin issue/revoke/reissue/accept, delegation limits and lost authority | [Registry](P2-48_REPORT.md), [invitations](P2-32_REPORT.md), organization-management.mjs |
| TA-07, TA-08, TA-09 | Revision conflicts, asset allowlist, private preview and public restoration | [Publishing](P2-49_REPORT.md), [settings](P2-33_REPORT.md), registry and public brand browser |
| TA-10, TA-11 | Enforced capability ceiling and forbidden activation keys | [Policy](P2-49_REPORT.md), registration guard and publication rejection tests |
| TA-12, TA-13 | Approved dashboard definitions, exact amounts and independent global presentation choice | [Presets](P2-50_REPORT.md), hosted browser and registry |
| TA-14 | Admission after policy changes and explicit membership | [Enrollment](P2-41_REPORT.md), [publication](P2-49_REPORT.md), customer enrollment browser |
| TA-15, TA-16 | Suspension, archive, restoration, stale sessions, write origin and replay | [Lifecycle](P2-48_REPORT.md), registry and hosted identity checks |
| TA-17, TA-18 | Scoped audit history and no reinstatement after restore | [History](P2-33_REPORT.md), [operations](P2-36_REPORT.md), [privacy](P2-22_REPORT.md), restore and worker suites |
| TA-19 | Clean and populated upgrade, existing identity paths | PostgreSQL migration checks and [review receipt](../../review-environment/P2-34_PUBLICATION.md) |
| TA-20 | Mobile keyboard, accessible names, contrast samples, conflict and error handling | management-accessibility.mjs, organization-management.mjs and registry. Accessibility tree inspection does not establish manual screen-reader usability. |

## Operator procedure

1. Pin the source, compare the API schema, client, image fingerprints, issuer
   version and module inventory. Use the existing private verification runner
   with one mode at a time on an isolated database. Confirm free disk and the
   verification lock. Never point fixtures at a shared realm or customer data.
2. Follow the commands in the report. Confirm an ordinary member cannot
   enumerate customers. Inspect allowed rows, suppressed counts, stale role
   denial and UI clearing separately. Check cleanup after each invocation.
3. On interruption stop the affected run, retain only the failed stage, match
   project and nonce to the original resources and use the owned cleanup path.
   Leave ambiguous resources untouched until ownership is established.
4. For an upgrade, rehearse the populated and empty paths, verify existing
   tenant IDs, session invalidation, financial facts and restricted grants.
   On recovery keep entry points closed until deletion and revocation records
   have been replayed, reconciliation succeeds and stale sessions, publications
   and grants remain unavailable. Re-enroll operators manually. Recheck both
   presentation choices before enabling traffic. This test change adds no DDL.
5. Keep real delivery, external social issuers and public test adapters off.
   Follow the separate Phase 3 and Phase 7 decisions in the registration index.
