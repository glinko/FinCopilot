import type { IncidentQueue, IncidentChange } from "./client";

type Props = {
  queue: IncidentQueue | "denied";
  tenant: string;
  refresh: () => void;
  submit: (change: IncidentChange) => void;
};
const labels = {
  open: "Needs attention",
  acknowledged: "Acknowledged",
  in_progress: "In progress",
  resolved: "Resolved",
};
const actions = {
  assign: "Assigned",
  unassign: "Removed assignment",
  start: "Started work",
  note: "Added note",
  resolve: "Resolved after verification",
  acknowledge: "Acknowledged issue",
  reopen: "Reopened issue",
};
const notes = {
  investigating: "Investigating",
  waiting: "Waiting for review",
  reviewed: "Reviewed",
};
function utc(time: string) {
  return new Date(time).toISOString().slice(0, 16).replace("T", " ") + " UTC";
}
export function Findings({ queue, tenant, refresh, submit }: Props) {
  const heading = (
    <div className="org-line">
      <h2>Organization availability</h2>
      <button type="button" onClick={refresh}>
        Check again
      </button>
    </div>
  );
  if (queue === "denied")
    return (
      <section>
        {heading}
        <p>A separate incident grant is required for this organization.</p>
      </section>
    );
  const item = queue.items[0];
  if (!item)
    return (
      <section>
        {heading}
        <p>No current availability issue.</p>
      </section>
    );
  const self = queue.responders.find((r) => r.me);
  const mine = self && self.id === item.assignee_id;
  const resolved = item.state === "resolved";
  const critical = item.severity === "critical";
  const delayed = item.due_at && !critical && !resolved;
  const editable = queue.can_write && !resolved;
  function responder(id: string) {
    return id === self?.id ? "You" : "Responder " + id.slice(0, 8);
  }
  function change(
    action: IncidentChange["action"],
    options: Pick<IncidentChange, "due_at" | "assignee_id" | "note"> = {},
  ) {
    submit({
      tenant_id: tenant,
      code: "tenant_availability",
      expected_revision: item.revision,
      proof: item.proof,
      action,
      ...options,
    });
  }
  const remind = (hours: number) => {
    change("remind", {
      due_at: new Date(
        Date.parse(queue.server_now) + hours * 3600000,
      ).toISOString(),
    });
  };
  return (
    <section aria-label="Organization availability" key={item.proof}>
      {heading}
      <div className="org-issue">
        <strong>{labels[item.state]}</strong>
        {!resolved && (
          <span className={critical ? "urgent" : ""}>
            {critical ? "Critical" : "Warning"}
          </span>
        )}
        <span>Revision {item.revision}</span>
      </div>
      <p>
        {item.source === "healthy"
          ? "The organization is active."
          : item.source === "unknown"
            ? "Status could not be verified. Check again before resolving."
            : "The organization is unavailable. Changing the issue does not restore access."}
      </p>
      <p>
        {item.reassign
          ? "Reassignment required"
          : item.assignee_id
            ? "Assigned to " + (mine ? "you" : responder(item.assignee_id))
            : "Unassigned"}
      </p>
      {!resolved && (
        <p>
          {delayed && item.due_at
            ? "Remind at " + utc(item.due_at) + ". Still visible to the team."
            : critical
              ? "Critical issues stay in the shared queue."
              : "In your active queue"}
        </p>
      )}
      {editable && (
        <>
          <div className="org-issue">
            {item.state === "open" && (
              <button onClick={() => change("acknowledge")}>Acknowledge</button>
            )}
            {self && !mine && (
              <button
                onClick={() => change("assign", { assignee_id: self.id })}
              >
                Assign to me
              </button>
            )}
            {mine && item.state !== "in_progress" && (
              <button className="org-primary" onClick={() => change("start")}>
                Start work
              </button>
            )}
            {item.assignee_id && (
              <button onClick={() => change("unassign")}>Unassign</button>
            )}
            <button
              disabled={item.source !== "healthy"}
              onClick={() => change("resolve")}
            >
              Resolve
            </button>
          </div>
          {queue.responders.some((r) => !r.me && r.id !== item.assignee_id) && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const id = new FormData(e.currentTarget).get("responder");
                if (
                  typeof id === "string" &&
                  queue.responders.some((r) => r.id === id)
                )
                  change("assign", { assignee_id: id });
              }}
            >
              <label>
                Eligible responder
                <select name="responder" required defaultValue="">
                  <option value="">Choose a responder</option>
                  {queue.responders
                    .filter((r) => !r.me && r.id !== item.assignee_id)
                    .map((r) => (
                      <option key={r.id} value={r.id}>
                        {responder(r.id)}
                      </option>
                    ))}
                </select>
              </label>
              <button>Assign</button>
            </form>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const note = new FormData(e.currentTarget).get("note");
              if (
                note === "investigating" ||
                note === "waiting" ||
                note === "reviewed"
              )
                change("note", { note });
            }}
          >
            <label>
              Team note
              <select name="note" defaultValue="" required>
                <option value="">Choose a note</option>
                {Object.entries(notes).map(([key, label]) => (
                  <option key={key} value={key}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            <button>Add note</button>
          </form>
          {!critical && (
            <>
              <h3>Personal reminder</h3>
              <p>Times are in UTC. Reminders appear here only.</p>
              <div className="org-issue">
                <button onClick={() => remind(1)}>Remind in one hour</button>
                <button onClick={() => remind(24)}>Remind tomorrow</button>
                {item.due_at && (
                  <button onClick={() => change("cancel")}>
                    Cancel reminder
                  </button>
                )}
              </div>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const value = new FormData(e.currentTarget).get("when");
                  if (typeof value === "string" && value)
                    change("remind", {
                      due_at: new Date(value + "Z").toISOString(),
                    });
                }}
              >
                <label>
                  Reminder time (UTC)
                  <input
                    name="when"
                    type="datetime-local"
                    min={new Date(Date.parse(queue.server_now) + 60000)
                      .toISOString()
                      .slice(0, 16)}
                    max={new Date(Date.parse(queue.server_now) + 365 * 86400000)
                      .toISOString()
                      .slice(0, 16)}
                    required
                  />
                </label>
                <button>
                  {item.due_at ? "Change reminder" : "Set reminder"}
                </button>
              </form>
            </>
          )}
        </>
      )}
      {item.history.length > 0 && (
        <details>
          <summary>Recent activity</summary>
          <ol>
            {item.history.map((event) => (
              <li key={event.revision}>
                <time dateTime={event.at}>{utc(event.at)}</time> ·{" "}
                {responder(event.actor_id)} · {actions[event.action]}
                {event.assignee_id && event.action === "assign"
                  ? " to " + responder(event.assignee_id)
                  : ""}
                {event.note ? " · " + notes[event.note] : ""}
              </li>
            ))}
          </ol>
        </details>
      )}
    </section>
  );
}
