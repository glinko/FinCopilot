# Limited Sandbox analytics jobs

[ADR-028](../decisions/ADR-028-sandbox-analytics-job-authority.md) authorizes this
bounded P2-21 implementation. Current implementation and actual verification are
recorded in the [task report](../implementation/phase-02/reports/P2-21_REPORT.md).
This contract does not establish deployment, production connectivity or phase
acceptance. Load testing remains deferred by the maintainer.

## Explicit authority

An actual authenticated Owner enrolls selected canonical accounts, workspaces,
currency, report period, supporting history and a trusted server policy identity.
The grant is opt-in and revocable. Tenant administrator status, membership alone,
an event receipt or a broker hint never provides financial access.

The registry starts empty. Migrations do not create or activate a service login,
seed a principal or enroll accounts. Grants to an optional service role are
conditional; ordinary application migrations must also work without that role.
The disposable verification harness creates its own restricted login and fresh
secret. It never modifies a shared review role or starts a shared service.

`fincopilot_analytics` is separate from the existing receipt worker. It receives
no canonical table SELECT/DML, role administration, BYPASSRLS or bank-source
mutation capability. Fixed functions expose only the columns required by the
canonical readers. The existing receipt worker retains financial denial.

## Dates, support data and policy

Bank transaction dates remain original date-only facts. Supporting observation
authorization uses the explicit UTC interval `[history_start 00:00Z,
history_end 00:00Z)`. This technical permission interval does not infer a user's
reporting timezone. A metric that needs a reporting calendar receives the
explicit, versioned calendar from the trusted policy registry.

Supporting history does not authorize arbitrary reporting periods. Comparison
policies explicitly enroll the current period, previous period and their proof
span. Supporting plans are explicitly selected; the evaluated plan is distinct
from plans needed only to verify the canonical evidence. No plan is silently
discovered and added to consent. Required data outside the grant fails closed;
the service must not manufacture a partial proof as complete.

Canonical liquidity preparation may narrow a unified selection to one enrolled
workspace's actual kind and a subset of enrolled accounts. An unspecified
currency may narrow to an explicit currency only when every requested account
matches it. A fixed currency stays fixed. Tenant, source rights, periods, allowed
bases and pending-data permissions remain bounded by enrollment; mismatched
workspace kinds, extra accounts or silently omitted currencies are rejected.

Verified canonical balance aliases retain their existing reconciliation and
source-right checks. An arbitrary other account is not a supporting balance
source. Additional source coordinates never authorize its unrelated transactions.

Policies come from trusted application startup, not from a message. Their stable
identity includes the explicit rule, readiness, comparison and calendar inputs.
The database captures the evaluation clock once per attempt; retrying that
attempt preserves its clock and policy. No numerical freshness, retention or
product SLA default is introduced by this feature.

## Verified execution

`VerifiedAnalyticsJobTransaction` is a separate capability, not a human Principal
or `VerifiedTenantTransaction`. It refuses the human mutation guard. Its private
lifetime binds the actual session, issued subject, grant/job/claim/principal and
all issued bounds. Copying or replacing those fields invalidates the context.

The SQL guard derives the subject from the actual login, private principal
registry and stored grant/claim. Caller-set Owner/tenant settings do not authorize
it; normal human identity getters return null for the service login.

Financial service transactions require PostgreSQL Repeatable Read before their
first SQL. Preflight and projection therefore share a snapshot. Current rights
roots are locked, and publication rechecks rights plus input epochs. Concurrent
changes conflict rather than publishing data from mixed snapshots. Human
transactions and existing statement/lock deadlines remain unchanged.

The runner invokes the existing recurring/insight producer once. It introduces
no second monetary calculation engine or replayed financial deltas. Current
effects and the generation-fenced job completion commit together. Deferred
history constraints reject automatic writes committed without the matching
completed job, principal and claim.

Automatic history has a null human actor and explicit executor job, principal
and claim. Existing manual confirmations, overrides, dismissals and history are
preserved. The service cannot finish insights belonging to an unselected period
or an unevaluated plan. Human completion receipts are not reused for service work.

## Delivery and recovery

The dedicated durable task transports exactly four opaque UUIDs: principal,
grant, job and claim. These are routing references, never a data grant. Policies,
financial records, bearer tokens and source credentials do not enter messages.

Confirmed publication, late acknowledgement and bounded retries use the existing
Celery/RabbitMQ mechanisms. Repeated delivery checks current rights before
returning metadata-only completion. Completed jobs cannot reopen financial reads.

Private identity helpers project only the subject/tenant UUID from the genuine
backend/transaction-bound database context, under the real analytics login and
Repeatable Read. They authorize no financial read and remain unavailable for
direct service execution. Every closed reader/writer retains its full operation
guard, argument scope checks and current job/claim/lease/generation checks.

Bounded reconciliation discovers dirty generations from the atomic invalidation
metadata. A stable attempt identity permits safe recovery after publication or
acknowledgement failure. Ordinary source changes require a fresh attempt under
the same still-valid grant; withdrawn authority cannot be resurrected by retry.

Discovery uses private rotating metadata cursors. Inspecting an unknown policy
still advances the cursor, so one unconfigured grant cannot starve later work.
Pending recovery filters revoked and obsolete attempts before its bounded page.
Cursor changes never modify principal authority or financial input generations.

A permanently denied current scope or exhausted bounded retry records a terminal
generation marker under the exact still-live claim. This is a failure, never a
completed financial result. Reconciliation does not continuously republish that
generation; a later input generation may be attempted again. Unknown runtime
policies remain recoverable after trusted configuration becomes available.

## Privacy lifecycle

Grant withdrawal stops service reads and publication. It is distinct from deleting
the Owner's financial data or withdrawing the Owner's independent access.
Completion metadata never authorizes a human read; those reads still require
current source, consent and Owner rights.

Source/workspace erasure, dataset reset, export minimization and protected restore
include the new job metadata. Restore quarantines authority even when the external
suppression head is unchanged. Old claims, transaction contexts and completions
cannot reestablish service access. Applied migrations remain immutable; the job
and history schema uses forward repair or protected restore.
