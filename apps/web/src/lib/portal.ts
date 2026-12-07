export type Task = {
  id: string;
  title: string;
  description: string;
  status: string;
  dependencies: string[];
  acceptance: { accepted: boolean; evidence?: string } | null;
  report_summary: string;
  tests: string[];
  limitations: string[];
  blockers: string[];
  changes: string[];
  last_updated: string | null;
};
export type Phase = {
  dependency_summary?: string;
  id: number;
  title: string;
  description: string;
  outcome: string;
  documentation: string;
  status: string;
  dependencies: number[];
  tasks: Task[];
  accepted: number;
  mandatory: number | null;
  progress: number | null;
  last_updated: string | null;
};
export type Note = {
  attachments?: Attachment[];
  redacted?: boolean;
  id: string;
  author_id: string;
  target: string;
  kind: string;
  title: string;
  body: string;
  visibility: string;
  status: string;
  parent_id: string | null;
  version: number;
  created_at: string;
  updated_at: string;
};
export type Attachment = {
  id: string;
  name: string;
  media_type: string;
  size: number;
  state: string;
};
export type PortalData = {
  role: string;
  actor_id: string;
  stale: boolean;
  deployment?: {
    release_id: string;
    source_commit: string;
    started_at: string;
    status: "candidate" | "healthy";
  } | null;
  release: {
    release_id: string;
    source_commit: string;
    released_at: string;
  } | null;
  snapshot: {
    project: string;
    current_phase: number;
    checkpoint: string;
    source_commit: string;
    source_content_digest: string;
    source_state?: "working_tree" | "committed";
    generated_at: string;
    phases: Phase[];
    changes: { id: string; title: string; status: string; summary: string }[];
    changelog: string[];
  };
};
export const kinds = [
  "general_note",
  "customer_feedback",
  "feature_request",
  "question",
  "bug_report",
  "design_suggestion",
  "implementation_note",
  "decision_proposal",
];
export const statuses = [
  "new",
  "under_review",
  "accepted_for_planning",
  "rejected",
  "resolved",
  "archived",
];
export const label = (s: string) => s.replaceAll("_", " ");
export const date = (s: string | null) =>
  s
    ? new Date(s).toLocaleString("en-US", {
        dateStyle: "medium",
        timeStyle: "short",
      })
    : "Not recorded";
export async function proof() {
  const r = await fetch("/api/auth/session", {
    cache: "no-store",
    signal: AbortSignal.timeout(5000),
  });
  if (!r.ok) window.dispatchEvent(new Event("portal-access-invalid"));
  if (!r.ok)
    throw Error("Your session could not be verified. Please sign in again.");
  return r.json();
}
export async function portalApi<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const s = await proof();
  async function send(session: typeof s) {
    const headers = new Headers(options.headers);
    headers.set("X-Session-Generation", session.session_generation);
    headers.set("X-CSRF-Token", session.csrf_token);
    return fetch("/api/v1/portal" + path, {
      ...options,
      headers,
      cache: "no-store",
      signal: options.signal ?? AbortSignal.timeout(25000),
    });
  }
  let r = await send(s);
  // A parallel login/tenant selection can replace the session between the proof
  // and a read. Revalidate the same principal and retry one idempotent GET only.
  // Mutations and a second conflict always require an explicit user action.
  if (r.status === 409 && (options.method ?? "GET").toUpperCase() === "GET") {
    const current = await proof();
    if (!s.user?.id || current.user?.id !== s.user.id) {
      window.dispatchEvent(new Event("portal-access-invalid"));
      throw Error("Your signed-in account changed. Refresh before continuing.");
    }
    r = await send(current);
  }
  if ([401, 403, 404].includes(r.status))
    window.dispatchEvent(new Event("portal-access-invalid"));
  if (!r.ok)
    throw Error(
      r.status === 409
        ? "The session or record changed. Refresh before trying again."
        : r.status === 413
          ? "The file size or storage quota was exceeded."
          : "This item or operation is unavailable. Your permissions may have changed.",
    );
  return (r.status === 204 ? undefined : r.json()) as T;
}
