import { Button } from "@fincopilot/ui";
import { AlertCircle, CircleDashed, FlaskConical, Inbox } from "lucide-react";

export type PanelState = "loading" | "empty" | "error" | "demo";
export function StatePanel({
  state,
  onRetry,
}: {
  state: PanelState;
  onRetry?: () => void;
}) {
  if (state === "loading")
    return (
      <div className="state-panel" role="status">
        <CircleDashed aria-hidden="true" className="state-icon" />
        <h2>Loading preview…</h2>
        <p>Checking whether this preview is available.</p>
        <div className="loading-lines" aria-hidden="true">
          <i />
          <i />
        </div>
      </div>
    );
  if (state === "error")
    return (
      <div className="state-panel error-state" role="alert">
        <AlertCircle aria-hidden="true" className="state-icon" />
        <h2>The preview couldn’t load</h2>
        <p>Please try again. Your account data is not displayed here.</p>
        <Button variant="outline" onClick={onRetry}>
          Try again
        </Button>
      </div>
    );
  if (state === "demo")
    return (
      <div className="state-panel">
        <span className="badge demo-badge">
          <FlaskConical size={14} aria-hidden="true" /> Synthetic example
        </span>
        <h2>A preview of what’s ahead</h2>
        <p>
          This sample layout contains no financial records. No account is
          connected.
        </p>
      </div>
    );
  return (
    <div className="state-panel">
      <Inbox aria-hidden="true" className="state-icon" />
      <h2>No financial activity yet</h2>
      <p>
        This foundation preview contains no account data, balances or
        transactions.
      </p>
      <span className="small-note">
        Account connections are not available yet.
      </span>
    </div>
  );
}
