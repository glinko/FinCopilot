"use client";

import { useCallback, useEffect, useId, useRef, useState } from "react";
import { Button } from "@fincopilot/ui";
import { useTenant } from "./tenant-provider";
import {
  tenantQueryKey,
  type TenantController,
  type TenantScope,
} from "@/lib/tenant-controller";
import {
  tenantMember,
  tenantMembers,
  updateTenantMember,
  type TenantMember,
} from "@/lib/tenant-members";
import { WorkspaceError } from "@/lib/workspaces";
import styles from "./tenant-members.module.css";

const roleLabel = (role: TenantMember["role"]) =>
  role === "tenant_admin" ? "Administrator" : "Member";

export function TenantMembers() {
  const { scope, status, items, controller } = useTenant();
  if (status !== "ready" || !scope)
    return (
      <section
        className="panel settings-form"
        aria-labelledby="participants-title"
      >
        <h2 id="participants-title">Participants</h2>
        <p role="status">
          Verify organization access before viewing participants.
        </p>
      </section>
    );
  if (items.find((item) => item.id === scope.tenant)?.role !== "tenant_admin")
    return (
      <section
        className="panel settings-form"
        aria-labelledby="participants-title"
      >
        <h2 id="participants-title">Participants</h2>
        <p>
          Participant management is available to active organization
          administrators.
        </p>
      </section>
    );
  return (
    <MemberDirectory
      key={JSON.stringify(tenantQueryKey(scope, "members"))}
      scope={scope}
      controller={controller}
    />
  );
}

function MemberDirectory({
  scope,
  controller,
}: {
  scope: TenantScope;
  controller: TenantController;
}) {
  const roleId = useId(),
    statusId = useId();
  const [members, setMembers] = useState<TenantMember[]>([]);
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [state, setState] = useState<
    "loading" | "ready" | "editing" | "saving" | "error"
  >("loading");
  const [draft, setDraft] = useState<{
    member: TenantMember;
    role: TenantMember["role"];
    active: boolean;
  } | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [notice, setNotice] = useState("");
  const alive = useRef(false),
    sequence = useRef(0),
    pending = useRef<AbortController | null>(null);
  const editTrigger = useRef<HTMLButtonElement | null>(null);
  const restoreEditFocus = useRef(false);
  const current = useCallback(
    (request: number) =>
      alive.current &&
      controller.accepts(scope) &&
      sequence.current === request,
    [controller, scope],
  );
  const clear = useCallback(() => {
    setMembers([]);
    setHasMore(false);
    setDraft(null);
    setConfirmed(false);
  }, []);
  const load = useCallback(
    async (pageOffset = 0) => {
      pending.current?.abort();
      const abort = new AbortController();
      pending.current = abort;
      const request = ++sequence.current;
      clear();
      setState("loading");
      setNotice("");
      try {
        const page = await tenantMembers(
          scope,
          AbortSignal.any([abort.signal, AbortSignal.timeout(10000)]),
          pageOffset,
        );
        if (!current(request)) return;
        setMembers(page.items);
        setOffset(pageOffset);
        setHasMore(page.has_more);
        setState("ready");
      } catch {
        if (current(request)) {
          clear();
          setState("error");
          setNotice(
            "Participants could not be verified. Refresh before continuing.",
          );
        }
      }
    },
    [clear, current, scope],
  );

  useEffect(() => {
    alive.current = true;
    const requestSequence = sequence;
    const timer = window.setTimeout(() => void load(), 0);
    const refresh = () => void load();
    window.addEventListener("focus", refresh);
    return () => {
      alive.current = false;
      ++requestSequence.current;
      pending.current?.abort();
      window.clearTimeout(timer);
      window.removeEventListener("focus", refresh);
    };
  }, [load]);

  useEffect(() => {
    if (state === "ready" && restoreEditFocus.current) {
      restoreEditFocus.current = false;
      editTrigger.current?.focus();
    }
  }, [state]);

  const edit = async (member: TenantMember, button: HTMLButtonElement) => {
    if (!controller.accepts(scope) || state !== "ready") return;
    editTrigger.current = button;
    pending.current?.abort();
    const abort = new AbortController();
    pending.current = abort;
    const request = ++sequence.current;
    setState("editing");
    setDraft(null);
    setConfirmed(false);
    setNotice("");
    try {
      const fresh = await tenantMember(
        scope,
        member.user_id,
        AbortSignal.any([abort.signal, AbortSignal.timeout(10000)]),
      );
      if (!current(request)) return;
      setMembers((previous) =>
        previous.map((item) => (item.user_id === fresh.user_id ? fresh : item)),
      );
      setDraft({ member: fresh, role: fresh.role, active: fresh.active });
    } catch {
      if (current(request)) {
        clear();
        setState("error");
        setNotice(
          "This participant could not be verified. Refresh before editing.",
        );
      }
    }
  };
  const save = async () => {
    if (
      !draft ||
      !confirmed ||
      state !== "editing" ||
      !controller.accepts(scope)
    )
      return;
    const request = ++sequence.current;
    const change = draft;
    clear();
    setNotice("");
    setState("saving");
    try {
      await updateTenantMember(
        scope,
        change.member,
        change.role,
        change.active,
      );
      if (current(request))
        setNotice("Change recorded. Verifying organization access…");
    } catch (error) {
      if (current(request)) {
        setState("error");
        setNotice(
          error instanceof WorkspaceError && error.status === 409
            ? "This participant or your access changed. Refresh before trying again."
            : error instanceof WorkspaceError && error.status === 422
              ? "This change was not allowed. The organization must keep an active administrator. Refresh before continuing."
              : "The change could not be confirmed. Refresh organization access before trying again.",
        );
      }
    } finally {
      if (controller.accepts(scope)) await controller.reload();
    }
  };
  const changed =
    draft &&
    (draft.role !== draft.member.role || draft.active !== draft.member.active);
  return (
    <section
      className={`panel settings-form ${styles.directory}`}
      aria-labelledby="participants-title"
      aria-busy={state === "loading" || state === "saving"}
    >
      <h2 id="participants-title">Participants</h2>
      <p>
        Manage roles and access for this organization. Account ownership stays
        unchanged.
      </p>
      <p className="small-note">
        Participant IDs identify organization memberships. Contact details and
        financial records are not shown here.
      </p>
      {notice && <p role={state === "error" ? "alert" : "status"}>{notice}</p>}
      {state === "loading" && <p role="status">Verifying participants…</p>}
      {state === "saving" && (
        <p role="status">Saving membership change and verifying access…</p>
      )}
      {state === "editing" && !draft && (
        <p role="status">Verifying participant…</p>
      )}
      {state === "ready" && !members.length && (
        <p>No participants are available on this page.</p>
      )}
      {members.length > 0 && (
        <ul className={styles.members} aria-label="Organization participants">
          {members.map((member) => (
            <li key={member.user_id} className={styles.member}>
              <div className={styles.identity}>
                <span className={styles.label}>Participant ID</span>
                <span>{member.user_id}</span>
                {member.user_id === scope.actor && <strong>You</strong>}
              </div>
              <dl className={styles.facts}>
                <div>
                  <dt>Role</dt>
                  <dd>{roleLabel(member.role)}</dd>
                </div>
                <div>
                  <dt>Status</dt>
                  <dd>{member.active ? "Active" : "Inactive"}</dd>
                </div>
              </dl>
              <Button
                variant="outline"
                type="button"
                disabled={state !== "ready"}
                onClick={(event) => void edit(member, event.currentTarget)}
                aria-label={`Edit participant ${member.user_id}`}
              >
                Edit
              </Button>
            </li>
          ))}
        </ul>
      )}
      {draft && (
        <fieldset className={styles.editor}>
          <legend>Edit participant</legend>
          <p className={styles.identifier}>
            {draft.member.user_id}
            {draft.member.user_id === scope.actor ? " · You" : ""}
          </p>
          {draft.member.user_id === scope.actor && (
            <p>
              Your own role or status change may end access to this
              organization.
            </p>
          )}
          <div className={styles.fields}>
            <div className={styles.field}>
              <label htmlFor={roleId}>Role</label>
              <select
                id={roleId}
                value={draft.role}
                onChange={(event) => {
                  setDraft({
                    ...draft,
                    role: event.target.value as TenantMember["role"],
                  });
                  setConfirmed(false);
                }}
              >
                <option value="tenant_user">Member</option>
                <option value="tenant_admin">Administrator</option>
              </select>
            </div>
            <div className={styles.field}>
              <label htmlFor={statusId}>Status</label>
              <select
                id={statusId}
                value={draft.active ? "active" : "inactive"}
                onChange={(event) => {
                  setDraft({
                    ...draft,
                    active: event.target.value === "active",
                  });
                  setConfirmed(false);
                }}
              >
                <option value="active">Active</option>
                <option value="inactive">Inactive</option>
              </select>
            </div>
          </div>
          <p>
            Proposed change: {roleLabel(draft.role)},{" "}
            {draft.active ? "Active" : "Inactive"}. An organization must keep at
            least one active administrator.
          </p>
          <label className={styles.confirm}>
            <input
              type="checkbox"
              checked={confirmed}
              disabled={!changed}
              onChange={(event) => setConfirmed(event.target.checked)}
            />
            I confirm this participant&apos;s role and status change.
          </label>
          <div className={styles.actions}>
            <Button
              type="button"
              disabled={!changed || !confirmed}
              onClick={() => void save()}
            >
              Save membership change
            </Button>
            <Button
              variant="outline"
              type="button"
              onClick={() => {
                restoreEditFocus.current = true;
                setDraft(null);
                setConfirmed(false);
                setState("ready");
              }}
            >
              Cancel
            </Button>
          </div>
        </fieldset>
      )}
      {(state === "ready" || state === "error") && (
        <div className={styles.actions}>
          <Button
            variant="outline"
            type="button"
            onClick={() => void load(offset)}
          >
            Refresh participants
          </Button>
          {state === "ready" && offset > 0 && (
            <Button
              variant="outline"
              type="button"
              onClick={() => void load(Math.max(0, offset - 25))}
            >
              Previous participants
            </Button>
          )}
          {state === "ready" && hasMore && offset + 25 <= 10000 && (
            <Button
              variant="outline"
              type="button"
              onClick={() => void load(offset + 25)}
            >
              Next participants
            </Button>
          )}
          {state === "ready" && hasMore && offset + 25 > 10000 && (
            <p>
              More participants exist beyond this directory&apos;s page limit.
            </p>
          )}
        </div>
      )}
    </section>
  );
}
