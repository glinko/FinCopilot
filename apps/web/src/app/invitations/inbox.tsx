"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { isolatedCatalog } from "@/lib/dashboard-catalog";
import { signalTenantReset } from "@/lib/tenant-events";
import { invitationInbox } from "@/lib/participant-invitations";

type Inbox = Awaited<ReturnType<typeof invitationInbox>>;
type State = Inbox | "loading" | "failed" | "accepting" | "accepted";

export function InvitationInbox() {
  const [state, setState] = useState<State>("loading");
  const pending = useRef<AbortController | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const run = useCallback(async (item?: Inbox[number]) => {
    if (document.hidden || !isolatedCatalog() || pending.current) return;
    const ticket = new AbortController();
    pending.current = ticket;
    if (item) setState("accepting");
    try {
      const signal = AbortSignal.any([
        ticket.signal,
        AbortSignal.timeout(12000),
      ]);
      if (item) {
        await item.accept(signal);
        signal.throwIfAborted();
        signalTenantReset();
        setState("accepted");
      } else {
        const fresh = await invitationInbox(signal);
        signal.throwIfAborted();
        setState(fresh);
      }
    } catch {
      if (!ticket.signal.aborted) setState("failed");
    } finally {
      if (pending.current === ticket) pending.current = null;
      if (item && !ticket.signal.aborted) heading.current?.focus();
    }
  }, []);
  useEffect(() => {
    function clear() {
      pending.current?.abort();
      pending.current = null;
      setState("loading");
    }
    function refresh() {
      if (document.hidden) clear();
      else void run();
    }
    const timer = setTimeout(refresh, 0);
    document.addEventListener("visibilitychange", refresh);
    window.addEventListener("pagehide", clear);
    window.addEventListener("pageshow", refresh);
    return () => {
      pending.current?.abort();
      pending.current = null;
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", refresh);
      window.removeEventListener("pagehide", clear);
      window.removeEventListener("pageshow", refresh);
    };
  }, [run]);
  useEffect(() => {
    if (!Array.isArray(state)) return;
    const timer = setTimeout(() => void run(), 15000);
    window.addEventListener("focus", runRefresh);
    function runRefresh() {
      void run();
    }
    return () => {
      clearTimeout(timer);
      window.removeEventListener("focus", runRefresh);
    };
  }, [run, state]);
  if (!isolatedCatalog())
    return <p>Participant invitations are unavailable here.</p>;
  return (
    <section aria-labelledby="inbox-title">
      <h2 id="inbox-title" tabIndex={-1} ref={heading}>
        Organization membership
      </h2>
      <p>
        Accepting makes you a participant. It does not grant administrator
        privileges or financial access.
      </p>
      {state === "loading" && <p role="status">Checking invitations…</p>}
      {state === "accepting" && <p role="status">Checking your invitation…</p>}
      {state === "failed" && (
        <p role="alert">
          The invitation could not be verified. Refresh to check your current
          invitations.
        </p>
      )}
      {state === "accepted" && <p role="status">Invitation accepted.</p>}
      {Array.isArray(state) &&
        (state.length ? (
          <ol>
            {state.map((item) => (
              <li key={item.id}>
                <div>
                  <strong>{item.organization}</strong>
                  <small>
                    Expires{" "}
                    <time dateTime={item.expires}>
                      {new Date(item.expires).toLocaleString("en-US")}
                    </time>
                  </small>
                </div>
                <button
                  onClick={() => {
                    if (
                      window.confirm(
                        "Accept participant access for " +
                          item.organization +
                          "?",
                      )
                    )
                      void run(item);
                  }}
                >
                  Accept invitation
                </button>
              </li>
            ))}
          </ol>
        ) : (
          <p>No pending invitations for this account.</p>
        ))}
      {(state === "failed" || state === "accepted") && (
        <button
          onClick={() => {
            setState("loading");
            void run();
          }}
        >
          Refresh invitations
        </button>
      )}
      <Link href="/" prefetch={false}>
        Return to the app
      </Link>
    </section>
  );
}
