# ADR-002 — Typed FastAPI backend foundation

Status: Proposed. Date:2026-12-02. Independent decision reviewer/revision: pending.

## Context

Phase0/P0-03 specify Python/FastAPI/Pydantic in a modular monolith. The accepted
workspace/VM and DB/cache dependencies exist, but identity and financial schemas
remain separate tasks. The compact guest requires bounded development processes.

## Alternatives

A competing language/framework or independent calculation service would duplicate
the approved phase boundaries. A synchronous implementation is viable, but async
PostgreSQL/cache calls allow readiness cancellation without blocking the event loop.

## Decision

Propose the implemented FastAPI factory with typed fail-fast settings,
SQLAlchemy asynchronous sessions, guarded Alembic, fixed error/request-ID/CORS
contracts and actual offline OpenAPI-to-TypeScript generation. Pin versions in
the shared uv/pnpm locks, keep runtime dependencies separate from test tools and
run one non-root API worker on the private development network. This proposal
does not accept itself or authorize authentication/financial features.

## Consequences

Explicit service transactions commit before successful responses; sessions are
not shared across concurrent tasks. Dependency loss affects readiness rather
than liveness. Unavailable routes return501 and no fabricated records. Production
origins, rate limits, identity, observability and domain contracts require their
own evidence. Source and generated-client drift are checked together.

## Reconsideration

P0-05/07/12/13 integration, measured event-loop/pool/load limits, or an independently
approved architecture change. Revert application runtime with the project-owned
container lifecycle, preserving database/identity volumes and migration history.
