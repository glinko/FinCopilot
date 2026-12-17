import type { IncidentChange, Queue } from "./client";

const states = {
  open: "Open",
  acknowledged: "Acknowledged",
  in_progress: "In progress",
  resolved: "Resolved",
};
const notes = {
  investigating: "Investigating",
  waiting: "Waiting for review",
  reviewed: "Reviewed",
};
const actions = {
  acknowledge: "Acknowledged",
  start: "Started work",
  assign: "Assigned",
  unassign: "Removed assignment",
  note: "Added note",
  resolve: "Resolved",
  reopen: "Reopened",
};

export function IncidentPanel({
  queue,
  send,
}: {
  queue: Queue;
  send: (change: IncidentChange) => void;
}) {
  const item = queue.items[0];
  if (!item)
    return <p>No restore review incident was reported at the last check.</p>;
  const mine = queue.responders.find((r) => r.me);
  const others = queue.responders.filter(
    (r) => !r.me && r.id !== item.assignee_id,
  );
  const assignedToMe = mine && mine.id === item.assignee_id;
  const resolved = item.state === "resolved";
  function describe(id: string) {
    return mine?.id === id ? "You" : "Responder " + id.slice(0, 8);
  }
  function change(
    action: IncidentChange["action"],
    details: Pick<IncidentChange, "note" | "assignee_id"> = {},
  ) {
    send({
      action,
      code: "restore_review",
      tenant_id: null,
      proof: item.proof,
      expected_revision: item.revision,
      ...details,
    });
  }
  return (
    <div key={item.proof}>
      <div className="ops-line">
        <h3>Restore review</h3>
        <strong data-state={resolved ? "ready" : "unavailable"}>
          {states[item.state]}
        </strong>
      </div>
      <p>
        {item.severity === "critical" ? "Critical" : "Warning"} · Revision{" "}
        {item.revision} ·{" "}
        {item.reassign
          ? "Needs reassignment"
          : item.assignee_id
            ? "Assigned to " +
              (assignedToMe ? "you" : describe(item.assignee_id))
            : "Unassigned"}
      </p>
      <p>
        {item.source === "healthy"
          ? "The latest check found no grants in quarantine."
          : item.source === "failing"
            ? "Grants remain in quarantine. The platform owner must review them before resolution."
            : "The quarantine state is unknown. Refresh status before resolving."}
      </p>
      {!queue.can_write ? (
        <p>Read-only access</p>
      ) : resolved ? (
        item.source === "failing" && (
          <button type="button" onClick={() => change("reopen")}>
            Reopen incident
          </button>
        )
      ) : (
        <>
          <p>
            Updates affect the incident record only. No repair runs and no
            message is sent.
          </p>
          <div className="ops-actions">
            {item.state === "open" && (
              <button type="button" onClick={() => change("acknowledge")}>
                Acknowledge
              </button>
            )}
            {mine && !assignedToMe && (
              <button
                type="button"
                onClick={() => change("assign", { assignee_id: mine.id })}
              >
                Assign to me
              </button>
            )}
            {assignedToMe && item.state !== "in_progress" && (
              <button type="button" onClick={() => change("start")}>
                Start work
              </button>
            )}
            {item.assignee_id && (
              <button type="button" onClick={() => change("unassign")}>
                Unassign
              </button>
            )}
            {item.source === "healthy" && (
              <button type="button" onClick={() => change("resolve")}>
                Resolve incident
              </button>
            )}
          </div>
          {others.length > 0 && (
            <form
              onSubmit={(event) => {
                event.preventDefault();
                const selected = new FormData(event.currentTarget).get(
                  "responder",
                );
                const eligible = others.find((r) => r.id === selected);
                if (eligible) change("assign", { assignee_id: eligible.id });
              }}
            >
              <label>
                Eligible responder
                <select name="responder" required defaultValue="">
                  <option value="">Select a responder</option>
                  {others.map((r) => (
                    <option key={r.id} value={r.id}>
                      {describe(r.id)}
                    </option>
                  ))}
                </select>
              </label>
              <button>Assign responder</button>
            </form>
          )}
          <form
            onSubmit={(event) => {
              event.preventDefault();
              const note = new FormData(event.currentTarget).get("note");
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
              <select required defaultValue="" name="note">
                <option value="">Select an update</option>
                {Object.entries(notes).map(([value, text]) => (
                  <option key={value} value={value}>
                    {text}
                  </option>
                ))}
              </select>
            </label>
            <button>Add sanitized note</button>
          </form>
        </>
      )}
      {item.history.length > 0 && (
        <details>
          <summary>Recent incident history</summary>
          <ol>
            {item.history.map((event) => (
              <li key={event.revision}>
                <time dateTime={event.at}>
                  {new Date(event.at)
                    .toISOString()
                    .slice(0, 16)
                    .replace("T", " ")}{" "}
                  UTC
                </time>
                <div>
                  {describe(event.actor_id)} · {actions[event.action]}
                  {event.note && " · " + notes[event.note]}
                  {event.assignee_id && " · " + describe(event.assignee_id)}
                </div>
              </li>
            ))}
          </ol>
        </details>
      )}
    </div>
  );
}
