"use client";

import { useEffect, useRef, useState } from "react";
import type { TenantScope } from "@/lib/tenant-controller";
import type { Workspace } from "@/lib/workspaces";
import {
  analysisFields,
  decideAnalysis,
  validAnalysisSelection,
  type AnalysisAgreement,
  type AnalysisDocument,
} from "@/lib/data-and-access";

export function AnalysisPermissionChoice({
  scope,
  document,
  agreement,
  workspaces,
  isCurrent,
  onRecorded,
  onUnknown,
}: {
  scope: TenantScope;
  document: AnalysisDocument;
  agreement: AnalysisAgreement | null;
  workspaces: readonly Workspace[];
  isCurrent: () => boolean;
  onRecorded: () => void;
  onUnknown: () => void;
}) {
  const [selected, setSelected] = useState<string[]>([]);
  const [fields, setFields] = useState<string[]>([]);
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [saving, setSaving] = useState(false);
  const pending = useRef<AbortController | null>(null);
  const active = useRef(false);
  const locked = useRef(false);
  useEffect(() => {
    active.current = true;
    return () => {
      active.current = false;
      pending.current?.abort();
    };
  }, []);
  const owned = workspaces.filter(
    (item) => item.tenant_id === scope.tenant && item.role === "Owner",
  );
  const selection = {
    workspace_ids: selected,
    fields,
    start,
    end_exclusive: end,
  };
  const valid = validAnalysisSelection(scope, owned, selection);
  function toggle(
    value: string,
    previous: string[],
    set: (next: string[]) => void,
  ) {
    set(
      previous.includes(value)
        ? previous.filter((item) => item !== value)
        : [...previous, value],
    );
    setConfirmed(false);
  }
  async function record(action: "accept" | "refuse") {
    if (
      locked.current ||
      !valid ||
      !isCurrent() ||
      (action === "accept" && !confirmed)
    )
      return;
    locked.current = true;
    setSaving(true);
    const abort = new AbortController();
    pending.current = abort;
    try {
      await decideAnalysis({
        scope,
        document,
        agreement,
        workspaces: owned,
        selection,
        action,
        signal: AbortSignal.any([abort.signal, AbortSignal.timeout(10000)]),
        isCurrent: () => active.current && isCurrent(),
      });
      if (active.current && isCurrent()) onRecorded();
    } catch {
      // An unknown response can follow a committed decision. A new server read,
      // not an automatic replay or another click, must establish its outcome.
      if (active.current && isCurrent()) onUnknown();
    }
  }
  return (
    <section aria-label="Choose human review permission">
      <h3>Choose human review permission</h3>
      <p>
        Select the scope of your decision. Nothing is selected for you.
        Acceptance allows identified review only when all separate source and
        processing rights are current. Refusal does not grant review permission.
      </p>
      <p>
        A new decision replaces your current human review agreement in this
        organization. Refusal stops review under that agreement, including its
        previously accepted scope.
      </p>
      {!owned.length && (
        <p>
          Create or select an owned workspace before recording a scoped
          decision.
        </p>
      )}
      <fieldset disabled={saving}>
        <legend>Your owned workspaces</legend>
        {owned.map((workspace) => (
          <label key={workspace.id}>
            <input
              type="checkbox"
              checked={selected.includes(workspace.id)}
              onChange={() => toggle(workspace.id, selected, setSelected)}
            />
            {workspace.name} · {workspace.type}
          </label>
        ))}
      </fieldset>
      <fieldset disabled={saving}>
        <legend>Review period and fields</legend>
        <label>
          First review date
          <input
            type="date"
            value={start}
            onChange={(event) => {
              setStart(event.target.value);
              setConfirmed(false);
            }}
          />
        </label>
        <label>
          End date (excluded)
          <input
            type="date"
            value={end}
            onChange={(event) => {
              setEnd(event.target.value);
              setConfirmed(false);
            }}
          />
        </label>
        <p>Select up to ten years. The end date is excluded.</p>
        {Object.entries(analysisFields).map(([field, label]) => (
          <label key={field}>
            <input
              type="checkbox"
              checked={fields.includes(field)}
              onChange={() => toggle(field, fields, setFields)}
            />
            {label}
          </label>
        ))}
      </fieldset>
      <p>
        Only the current account inventory in these workspaces is covered. Later
        accounts are not automatically included.
      </p>
      <p>
        This decision concerns document {document.document_id}, version{" "}
        {document.document_version}, shown above. You can refuse or later
        withdraw. Neither action erases financial data or recalls information
        already released; retention and provider disconnection remain separate.
      </p>
      <label>
        <input
          type="checkbox"
          checked={confirmed}
          disabled={saving || !valid}
          onChange={(event) => setConfirmed(event.target.checked)}
        />
        I accept the current human review terms for only the workspaces, dates
        and fields I selected.
      </label>
      <div>
        <button
          type="button"
          disabled={saving || !valid || !confirmed}
          onClick={() => void record("accept")}
        >
          Accept selected human review permission
        </button>
        <button
          type="button"
          disabled={saving || !valid}
          onClick={() => void record("refuse")}
        >
          Refuse selected human review permission
        </button>
      </div>
      {saving && <p role="status">Recording your human review decision…</p>}
    </section>
  );
}
