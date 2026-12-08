# P1-21 — Privacy and Data Lifecycle

Status: in_progress in the explicitly authorized P1-21/P1-22/P1-24 parallel batch.
Base fc54fd83b2dd0c4229a1d6393d0d4d14a736d328. Branch codex/p1-21-privacy,
owned worktree p121-privacy/FinCopilot. No original-root user edits are touched.
No closure, external erasure, new infrastructure, push, deployment or next phase.

## Audit, baseline and scope

Read effective AGENTS0.5, vision, execution/documentation/planning protocols and
report template; P1-21 spec/Phase1 privacy requirements, reconciliation including
P1-DEC-03, accepted tenant/source/projection contracts and current consent,
session/OIDC, worker/event, source storage and bounded synthetic reset code.

Reuse explicit financial_data/synthetic_demo consent and current tenant/session,
source Owner and recipient grant boundaries. Existing disconnect is not erasure;
owned demo reset is not a general privacy delete. Current export/delete jobs,
download authorization, step-up and restore suppression are missing. Existing
domain event deletion receipts do not prove complete erase or backup suppression.

The source-workspace slice is explicit, not account-granular consent/deletion or
tenant-wide erasure. One current ADR-022 projection may be exported only with its
eight approved fields; a recipient never deletes a source. Shared canonical or
foreign-owner references require scoped preservation/conflict, never a broad sweep.

Actual Windows baseline with owned API/domain paths on sys.path:
`C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -c "import sys;
sys.path[:0]=['apps/api/src','packages/financial-domain/src'];import pytest;
raise SystemExit(pytest.main(['-q','tests/backend/unit/test_privacy.py',
'tests/backend/unit/test_identity.py','tests/backend/unit/test_domain_events.py']))"`:
exit0,49 passes/5.61s. This does not replace native PG, broker or actual OIDC evidence.

## Plan, coordination and decisions

1. Inventory source/derived/provider/work/usage data and exact erasure/export scopes.
2. Root owns the concrete ADR-023 decision; independent pure receipt validation
   and stage-state checks may proceed before its required response. Dependent
   reauthentication/storage/erasure policy is not inferred from elapsed time.
3. After approval, append p121_0030 after usage agent's p122_0029; preserve all28
   applied migrations and timeouts. Root integrates and runs native migrations.
4. Implement action-bound actual OIDC proof, protected async job/export/download,
   current authorization at every stage and explicit partial erasure outcomes.
5. Verify real restricted DB, worker delivery/revocation, current grant/source
   negatives and restored-old-snapshot replay from an independent authority.

Root owns app.py/router registration, global manifest/progress/roadmap, generated
OpenAPI/client, shared harnesses and native resource lock. P1-22 owns usage0029
and provider transport instrumentation. Usage events/policies/rates are erased by
exact tenant/workspace scope, with no new post-erasure retention right. P1-24
owns deterministic fault scenarios and independent oracles, not privacy SQL.

ADR-023 is maintained by the coordinator in its integration worktree. At this
checkpoint it remains proposed. No artifact/key directory or production service
is provisioned. Existing BFF key is not silently repurposed for financial exports.

## Current independent deliverables and checks

`privacy_lifecycle_contracts.py` defines closed action/scope/job/stage receipts
without retention defaults or persistence. It rejects account/tenant-wide/source
selectors on a recipient projection and deletion of a projection. Pure deletion
status cannot promote local success over an unverified external/backup stage.
No financial payload, storage path/key, public download URL or requester identity
is included in a job receipt.

`test_privacy_lifecycle_contracts.py`:10 passes/0.13s using the owned source;
both new Python files formatted. These checks do not claim runtime lifecycle,
authorization, step-up, artifact, provider or restore completion.

## Documentation and rolling-wave impact

Create/update privacy lifecycle/retention/consent/security and recovery runbooks,
API/UI contracts, actual task evidence; root updates shared coordination and API
generation only after integration. Data inventory must include P1-15 enrichment,
P1-16 decisions, P1-17 grant/snapshot/revocation, P1-18 events/receipts and P1-22 usage.
No retention duration, production/legal right or external deletion SLA is inferred.

Phase1 current accepted source has20 closed steps/26 visible; mandatory denominator
and percentage remain unknown. This task is not yet completed. PLAN-02-001 and
PLAN-03-001 planning remain proposed; privacy/export/grant lineage affects their
analytics/evidence inputs. P1-25/26 retain integrated/independent phase closure.
No Phase2 execution or CSV P1-23 selection is authorized by this batch.

## Remaining evidence and handoff

ADR-023 actual decision; implementation, real HTTP/DB/broker/OIDC/export expiry,
scope isolation and restore anti-resurrection; full combined regression and final
documentation/source verification remain. No mandatory item is relabelled passed.

## Independent storage mechanics checkpoint

`privacy_storage.py` adds independently configured AEAD chunk binding and a private
HMAC-chain journal with a separately held signed head. All TTL/capacity parameters
are explicit caller configuration, with no activated endpoint/policy defaults.
The latest head rejects an authentic older/truncated/reordered/tampered chain.
Write-ahead append/fsync precedes head seal; a missing/mismatched head fails closed.
Explicit operator bootstrap is never invoked by an application route. Private
file checks require native no-follow/owner/mode bounds; config rejects BFF-key
reuse and duplicate JSON keys. No BFF/session secret is reused or logged.

Independent custody remains essential: cryptography cannot detect coherent
rollback of both the chain and the separately trusted operator head/key custody.
The financial backup must not overwrite that authority. Direct operator DB
permission changes need recorded journal/reconciliation in the restore runbook;
no claim covers arbitrary bypass of that operator process.

Windows owned-source combined checks:15 passes/0.34s,2 explicit POSIX file-boundary
omissions (native O_NOFOLLOW unavailable). Those two tests must run on Linux;
they are not reported as passes. Full Linux-platform mypy:126 modules clean.
Initial Ruff found two new test import ordering issues; fixed those imports and
all four new Python files now pass Ruff. No legacy baseline or exclusion changed.
The proposed ADR-023 response and dependent runtime work remain outstanding.

## Approved runtime implementation checkpoint

Maintainer approved the bounded ADR-023 Sandbox policy via the root coordinator.
Earlier proposal-pending paragraphs above are historical checkpoints. Current
draft implements signed OIDC auth_time reauthentication, a five-minute single-use
exact action proof, authenticated current-authority export downloads with encrypted
chunks and at-most-one-hour expiry, separate local/external/backup receipts, and
write-ahead source/projection revocation and deletion suppression. No new external
destructive provider call or backup erasure claim is activated.

Migration p121_0030 follows coordinated P1-22 p122_0029. Initial collection before
that dependency existed failed with KeyError p122_0029; authorized dependency
cherry-picks resolved collection. P1-22 commits are dependency parents, not
P1-21-owned implementation. Shared worker transaction guard is supplied by root
and retains authority through the actual DBAPI commit boundary.

Current owned Windows checks: Ruff passed; Linux-platform mypy checked134 modules.
Last relevant privacy/identity/OIDC/contracts/storage run:64 passed and2 explicit
native POSIX omissions. Root previously ran17 pure privacy/storage tests on native
Linux with zero skips. New migration/worker SQL, HTTP proof flow, broker delivery,
actual expiry and restored database behavior remain unverified at this checkpoint.
They require root native integration.

The erasure walker uses bounded child-first stages. Workspace shells, minimal
authority receipts and profile cleanup coordinates retained for pending external
action do not imply provider erasure. Cross-workspace canonical links, transfers
and allocations attributed to another Owner cause an explicit scope conflict.
Staging accounts, encrypted browser session tokens and connector attempts are
inside local cleanup, together with source facts, derivations and usage ledgers.
No SQL timeout was increased.

OIDC reference: OpenID Connect Core1.0 sections3.1.2.1 and3.1.3.7
(https://openid.net/specs/openid-connect-core-1_0.html): max_age0 requires signed
auth_time. Fresh iat alone is not accepted; missing, boolean, old or future
auth_time is denied, preserving signature/nonce/issuer/audience/PKCE/same-subject.
