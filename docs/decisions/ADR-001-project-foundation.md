# ADR-001 — Monorepo and shared workspace foundation

Status: Proposed. Date:2026-12-02. Review: pending.

## Context

The Phase0 specification proposes Next.js/TypeScript, Python/FastAPI and a
workspace-oriented financial domain. Existing source initially contained
product/planning documents and a separately implemented VM bootstrap. There
is no accepted application package or ADR to replace.

## Alternatives

Separate repositories add contract/release coordination before there are
independent services. Per-package lockfiles allow accidental dependency drift.
A frontend-owned financial calculation engine duplicates authoritative logic.

## Proposed decision

Use the specification's monorepo boundaries, one uv workspace/lock for Python
and one pnpm workspace/lock for JavaScript. Add members only with real metadata
under their assigned tasks. The financial-domain boundary is authoritative
Python code; generated TypeScript clients consume the real API contract.
P0-01 creates conventions/checks, without application features or schemas.

Node24.22.3,pnpm10.34.9,uv0.13.12 and Python3.12 were checked against official
release metadata and installed/tested on the development VM. Exact pins remain
reviewable project data. This record is not an accepted framework/security or
provider decision, and does not mark future ADRs or tasks complete.

## Consequences

Current boundaries have purpose documents rather than fake service code.
Lock changes require coordination. Future tasks must add real dependencies,
tests, server authorization and migrations before exposing behavior. The
compact VM resource budget needs actual service measurements in P0-02.

## Reconsideration

Accepted runtime incompatibility, deployment evidence or genuine independent
release requirements may justify a reviewed change. Preserve existing lock
history and contracts; do not silently replace this proposal with acceptance.
