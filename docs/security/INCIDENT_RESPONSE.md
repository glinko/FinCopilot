# Development incident response — P0-11

## Planned system-administrator workflow

[SYSTEM-ADMIN-2026-12-08](../product/SYSTEM_ADMINISTRATION.md) defines a separate
operations-role boundary; the [delivery plan](../implementation/SYSTEM_ADMINISTRATION_PLAN.md)
proposes an authenticated incident workflow. Acknowledge, assignment to an eligible
responder, sanitized notes and resolve/reopen affect incident records only; they
do not grant operational/financial rights, prove recovery or send notifications.
Recovery actions retain exact target authority and existing change/deployment
gates. No support impersonation, arbitrary log/payload view, external notification
service, staffing rota or SLA is added. The current private process below remains
authoritative until a verified implementation records the corresponding extension.

## Current accountable process

Accountable maintainer: repository owner @glinko through the existing authorized
private project channel in SECURITY.md. No dedicated inbox/on-call rota, public
SLA or private advisory endpoint has been established or verified. Check repository
privacy before its private issue route. This document sends no external message.

## Triage and containment

1. Record minimum affected revision, component, time and closed symptom; use a
   synthetic reproduction and redacted evidence. Never copy production records,
   provider payloads, credentials, keys or unnecessary customer identifiers into
   issues, telemetry, general automation prompts or this repository.
2. Stop affected processing where needed. Revoke the exact compromised local
   session, processing grant or service scope using documented controls. Contain
   the affected principal/tenant/source without granting broad financial access.
3. Escalate through the authorized private maintainer channel. Do not invent
   regulatory classifications, notification deadlines or response SLAs. Real-data
   exposure requires qualified legal/security ownership; fictional data does not
   excuse a credential incident.
4. Preserve minimal protected evidence under explicit operator authority. Audit
   and technical telemetry have separate purposes; neither grants export access.
   A rolled-back transaction may have no durable audit event: record that limit.

## Recovery and verification

Rotate/revoke affected credentials through approved secret/issuer controls; never
paste replacements into logs/source. Recover from reviewed source with separately
authorized protected restoration. Verify current tenant/member/Owner/consent,
queued scopes, sessions and relevant negative/race checks before resuming. Backup
state may predate revocation: reconcile authoritative withdrawals first. Never
wipe or reset a non-demo database to conceal or expedite investigation.

Record cause, affected boundary, concrete fix, actual tests, uncertainty and owner
follow-up in the authorized private report. Public disclosure, provider support
contact, customer notification, external forensics and production rollout retain
their applicable authorization gates. Agents must not send messages on the
maintainer's behalf without authorization.

## Current limits

This development system permits only synthetic fixtures and authorized Sandbox
experiments. There is no completed external security audit, production incident
plan, staffing commitment or compliance certification. Before customer use the
maintainer must establish response/contact coverage, qualified notification review,
provider escalation, evidence periods, managed-key rotation and a rehearsed
recovery runbook with explicit service objectives.
