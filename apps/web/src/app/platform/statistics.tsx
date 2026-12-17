import type { components } from "@fincopilot/api-client";
type Snapshot = components["schemas"]["TenantStatistics"];

const states = {
  denied: "A separate statistics grant is required for this organization.",
  unavailable: "No authorized snapshot is available.",
  suppressed:
    "The entire snapshot is hidden to protect small groups or prevent comparisons from revealing them.",
  stale:
    "The snapshot is at least six hours old. Current figures are unavailable.",
  partial: "Source coverage is incomplete. No totals are shown.",
  unknown: "Source quality is unknown. No totals are shown.",
};

function Distribution({
  label,
  count,
  total,
}: {
  label: string;
  count: number;
  total: number;
}) {
  return (
    <div className="org-distribution">
      <span>{label}</span>
      {total > 0 && (
        <meter aria-label={label} min={0} max={total} value={count} />
      )}
      <span>
        {count} of {total}
        {total > 0
          ? " · " + ((count * 100) / total).toFixed(1) + "%"
          : " · No percentage"}
      </span>
    </div>
  );
}

export function Statistics({
  snapshot,
}: {
  snapshot: Snapshot | "denied" | "unavailable";
}) {
  const status = typeof snapshot === "string" ? snapshot : snapshot.state;
  const m =
    typeof snapshot === "object" && snapshot.state === "ready" && snapshot.as_of
      ? snapshot.metrics
      : null;
  return (
    <section aria-label="Organization statistics">
      <h2>Organization statistics</h2>
      {!m || typeof snapshot === "string" || !snapshot.as_of ? (
        <p>{states[status === "ready" ? "unavailable" : status]}</p>
      ) : (
        <>
          <p>
            Mock data · Synthetic customers only · As of{" "}
            <time dateTime={snapshot.as_of}>
              {new Date(snapshot.as_of).toUTCString()}
            </time>
          </p>
          <h3>Customer growth</h3>
          <p>
            Unique eligible customers in this organization. Staff roles, test
            identities and unaccepted invitations do not count as customer
            enrollment.
          </p>
          <table>
            <caption>Changes between 30-day boundaries</caption>
            <thead>
              <tr>
                <th scope="col">Period</th>
                <th scope="col">At end</th>
                <th scope="col">Joined</th>
                <th scope="col">Left</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <th scope="row">Last 30 days</th>
                <td>{m.clients}</td>
                <td>{m.new_clients}</td>
                <td>{m.departed_clients}</td>
              </tr>
              <tr>
                <th scope="row">Previous 30 days</th>
                <td>{m.previous_clients}</td>
                <td>{m.previous_new_clients}</td>
                <td>{m.previous_departed_clients}</td>
              </tr>
            </tbody>
          </table>
          <h3>Account use</h3>
          <p>
            Each eligible account counts once, including accounts without an
            explicit designation. Percentages are rounded independently to one
            decimal place.
          </p>
          <Distribution
            label="Personal"
            count={m.personal}
            total={m.accounts}
          />
          <Distribution
            label="Business"
            count={m.business}
            total={m.accounts}
          />
          <Distribution label="Mixed" count={m.mixed} total={m.accounts} />
          <Distribution
            label="Unknown"
            count={m.unknown_usage}
            total={m.accounts}
          />
          <h3>Current customers</h3>
          <Distribution
            label="Active in 7 days"
            count={m.active_7d}
            total={m.clients}
          />
          <Distribution
            label="Active in 30 days"
            count={m.active_30d}
            total={m.clients}
          />
          <Distribution
            label="Onboarding completed"
            count={m.onboarded}
            total={m.clients}
          />
          <Distribution
            label="Connected"
            count={m.connected}
            total={m.clients}
          />
          <p>
            Activity means at least one recorded sign-in in the stated period.
            Missing completion does not establish abandonment.
          </p>
          <h3>Connection quality</h3>
          <p>
            Last connection attempt per customer over 30 days. A recent sync
            does not establish complete history.
          </p>
          <Distribution
            label="Successful"
            count={m.success}
            total={m.success + m.error + m.cancel}
          />
          <Distribution
            label="Failed"
            count={m.error}
            total={m.success + m.error + m.cancel}
          />
          <Distribution
            label="Cancelled"
            count={m.cancel}
            total={m.success + m.error + m.cancel}
          />
          <Distribution
            label="Connected and synced within 24 hours"
            count={m.fresh}
            total={m.connected}
          />
        </>
      )}
    </section>
  );
}
