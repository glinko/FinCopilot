# ADR-012 — Background processing proposal

Status: Proposed. Date:2026-12-02. Independent decision reviewer/revision: pending.

## Context

The phase proposes Celery with local RabbitMQ. P0-02 supplies only the broker;
no worker, task execution or delivery guarantee is implemented. Redis is a
separate authenticated cache, not an implicit second queue or result store.

## Alternatives

RabbitMQ matches the current phase and exposes the AMQP contract for P0-12.
Redis transport has different failure/delivery semantics and is not selected.
SQS is the existing production proposal; compatibility and cost are unverified.

## Decision

Propose RabbitMQ in the private development network, stable node name, persistent
volume, isolated `fincopilot_demo` vhost and non-admin generated user. Health checks
include resource alarms. P0-12 must implement the real Celery worker and review
acknowledgments, retry/backoff, timeouts, dead letters, idempotency, authorization
and observability with actual failure tests before accepting this architecture.
No exactly-once execution or durable end-to-end task claim follows from a volume.

## Consequences

The current single broker is development infrastructure and has no HA guarantee.
Its256MiB memory alarm and2GB disk alarm can block publishers; the future API/worker
must surface and handle that state. Data separation across workspaces must also
be enforced in task payloads, worker authorization and DB/cache access, not by the
single development vhost. SQS migration needs separate contract evidence and an
approved deployment decision; no cloud resources are provisioned here.

## Reconsideration

P0-12 worker implementation, P0-11 security review, load/failure measurements, or
an authorized production queue selection. Stop the project with `make down` to
roll back runtime containers while preserving data; no queue deletion is provided.

## P0-12 implementation proposal — 2026-12-03

Preserve Proposed status; independent acceptance remains pending. Use existing API
packaging with separate Celery 5.7.0 process, private RabbitMQ and no result backend.
JSON references, persistent quorum queues/confirms, late ACK and atomic scoped SQL
effect/completion handle at-least-once delivery. Bound application retries and
crash redelivery separately; failed envelopes require operator reconciliation.
No exactly-once claim. Additive p012_0009 supplies private tables/fixed definer
functions. Separate non-bypass role and explicit tenant/service/source/owner/purpose/
generation scope replace user impersonation. No financial access: only a fictional
marker. P0-11/Phase 1 must finalize consent before financial jobs. See the
[worker setup, limits and recovery runbook](../development/WORKERS.md).
