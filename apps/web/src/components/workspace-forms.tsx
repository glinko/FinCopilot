"use client";
import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@fincopilot/ui";
import {
  createWorkspace,
  updateWorkspace,
  WorkspaceError,
  type Workspace,
  type WorkspaceCreate,
} from "@/lib/workspaces";
import { useWorkspaces } from "@/components/workspace-provider";

const entityTypes = [
  "unknown",
  "sole_proprietorship",
  "llc",
  "corporation",
  "partnership",
  "other",
] as const;
type EntityType = (typeof entityTypes)[number];
function BusinessFields({
  legal,
  kind,
  setLegal,
  setKind,
}: {
  legal: string;
  kind: EntityType;
  setLegal: (value: string) => void;
  setKind: (value: EntityType) => void;
}) {
  return (
    <>
      <label htmlFor="legal-name">Declared legal name (optional)</label>
      <input
        id="legal-name"
        value={legal}
        maxLength={100}
        onChange={(event) => setLegal(event.target.value)}
        aria-describedby="entity-note"
      />
      <label htmlFor="entity-type">Declared entity or activity type</label>
      <select
        id="entity-type"
        value={kind}
        onChange={(event) => setKind(event.target.value as EntityType)}
      >
        {entityTypes.map((type) => (
          <option value={type} key={type}>
            {type.replaceAll("_", " ")}
          </option>
        ))}
      </select>
      <p id="entity-note" className="small-note">
        Unverified metadata. Use synthetic names; do not enter EIN, SSN or
        banking details.
      </p>
    </>
  );
}
export function WorkspaceCreation() {
  const router = useRouter();
  const { reload, tenantScope, isCurrent } = useWorkspaces();
  const [name, setName] = useState("");
  const [type, setType] = useState<WorkspaceCreate["type"]>("personal");
  const [legal, setLegal] = useState("");
  const [kind, setKind] = useState<EntityType>("unknown");
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setFailed(false);
    try {
      const result = await createWorkspace(tenantScope, {
        name: name.trim(),
        type,
        ...(type === "business"
          ? {
              business: { legal_name: legal.trim() || null, entity_type: kind },
            }
          : {}),
      });
      if (!isCurrent()) return;
      await reload(result.id);
      if (!isCurrent()) return;
      router.push("/today");
    } catch {
      setFailed(true);
      setBusy(false);
    }
  }
  return (
    <form
      className="panel settings-form"
      onSubmit={(event) => void submit(event)}
    >
      <span className="badge preview-badge">Synthetic development</span>
      <h2>Create a workspace</h2>
      <p>
        Your Owner membership is created together with this workspace. Household
        membership grants no access to private accounts.
      </p>
      <label htmlFor="new-workspace-name">Workspace name</label>
      <input
        id="new-workspace-name"
        value={name}
        onChange={(event) => setName(event.target.value)}
        required
        maxLength={100}
        autoComplete="off"
      />
      <label htmlFor="workspace-type">Workspace type</label>
      <select
        id="workspace-type"
        value={type}
        onChange={(event) =>
          setType(event.target.value as WorkspaceCreate["type"])
        }
      >
        <option value="personal">Personal</option>
        <option value="household">Household</option>
        <option value="business">Business</option>
      </select>
      {type === "business" && (
        <BusinessFields
          legal={legal}
          kind={kind}
          setLegal={setLegal}
          setKind={setKind}
        />
      )}
      <p className="small-note">
        Only Owner operations are available. Bank connections and invitations
        will be implemented separately.
      </p>
      {failed && (
        <p role="alert">
          We couldn’t confirm creation. Reload your workspaces before retrying.
        </p>
      )}
      <Button type="submit" disabled={busy || !name.trim()}>
        {busy ? "Creating…" : "Create workspace"}
      </Button>
    </form>
  );
}

function EditWorkspace({
  workspace,
  onSaved,
  onSaving,
}: {
  workspace: Workspace;
  onSaved: (value: Workspace) => void;
  onSaving: () => void;
}) {
  const { reload, selection, tenantScope, isCurrent } = useWorkspaces();
  const [name, setName] = useState(workspace.name);
  const [legal, setLegal] = useState(workspace.business?.legal_name ?? "");
  const [kind, setKind] = useState<EntityType>(
    workspace.business?.entity_type ?? "unknown",
  );
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    onSaving();
    try {
      const saved = await updateWorkspace(tenantScope, workspace.id, {
        version: workspace.version,
        name: name.trim(),
        ...(workspace.type === "business"
          ? {
              business: { legal_name: legal.trim() || null, entity_type: kind },
            }
          : {}),
      });
      // Do not overwrite a newer selection with a late response for the old form.
      if (!isCurrent()) return;
      await reload();
      if (!isCurrent()) return;
      onSaved(saved);
    } catch (error) {
      setMessage(
        error instanceof WorkspaceError && error.status === 409
          ? "Workspace changed. Reload before saving."
          : "Save could not be confirmed. Reload details before retrying.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <form
      className="panel settings-form"
      onSubmit={(event) => void submit(event)}
    >
      <span className="badge neutral-badge">Owner · {workspace.type}</span>
      <h2>Workspace details</h2>
      <label htmlFor="workspace-name">Workspace name</label>
      <input
        id="workspace-name"
        value={name}
        onChange={(event) => setName(event.target.value)}
        required
        maxLength={100}
      />
      {workspace.type === "business" && (
        <BusinessFields
          legal={legal}
          kind={kind}
          setLegal={setLegal}
          setKind={setKind}
        />
      )}
      <p className="small-note">
        Ownership and type stay fixed. No membership delegation or banking
        permission is changed.
      </p>
      <Button type="submit" disabled={busy || !name.trim()}>
        {busy ? "Saving…" : "Save changes"}
      </Button>
      <button
        className="text-link"
        type="button"
        onClick={() => void reload(selection)}
      >
        Reload details
      </button>
      {message && <p role="status">{message}</p>}
    </form>
  );
}
export function WorkspaceSettingsForm() {
  const { status, items, selection } = useWorkspaces();
  const [saved, setSaved] = useState<{ id: string; version: number } | null>(
    null,
  );
  const workspace = items.find((row) => row.id === selection);
  if (status === "error" || (!workspace && status === "loading"))
    return (
      <p role="status">
        Workspace details are unavailable until access is verified.
      </p>
    );
  if (!workspace)
    return (
      <section className="panel settings-form">
        <h2>
          {selection === "unified"
            ? "Choose an individual workspace to edit"
            : "No workspace yet"}
        </h2>
        <p>
          Unified is a view of authorized spaces and has no owner or settings.
        </p>
        <Link className="text-link" href="/onboarding">
          Create a workspace
        </Link>
      </section>
    );
  return (
    <div hidden={status !== "ready"} inert={status !== "ready"}>
      {saved?.id === workspace.id && saved.version === workspace.version && (
        <p role="status">Workspace saved.</p>
      )}
      <EditWorkspace
        key={workspace.id + ":" + workspace.version}
        workspace={workspace}
        onSaved={(value) => setSaved({ id: value.id, version: value.version })}
        onSaving={() => setSaved(null)}
      />
    </div>
  );
}
