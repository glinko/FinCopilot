"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { useTenant } from "./tenant-provider";
import { tenantQueryKey } from "@/lib/tenant-controller";
import { workspaceApi, checkResponse } from "@/lib/workspaces";
import { SESSION_VERIFIED } from "@/lib/session-events";
import { exactMoney } from "@/lib/financial";
import { GrantedBusinessSummary } from "./granted-business-summary";
import {
  shareReference,
  UUID_PATTERN,
  verifiedProjection,
  type BusinessProjection,
  type ProjectionPage,
} from "@/lib/business-shares";

export function BusinessShares({
  projectionId,
  businessId,
}: {
  projectionId?: string;
  businessId?: string;
}) {
  const { scope, status } = useTenant();
  if (status !== "ready" || !scope)
    return (
      <p role="status">
        Select an organization to view a shared business entry.
      </p>
    );
  return (
    <div className="page-content">
      <h1>Shared business entries</h1>
      <p>
        Only an explicitly granted business portion is shown. This does not
        provide access to its bank account or establish tax deductibility.
      </p>
      {!projectionId && !businessId ? (
        <OpenShare />
      ) : !UUID_PATTERN.test(projectionId ?? businessId ?? "") ? (
        <p role="alert">
          Shared entry unavailable. Check the link and selected organization.
        </p>
      ) : (
        <ScopedShares
          key={JSON.stringify([
            tenantQueryKey(scope, "business-shares"),
            projectionId,
            businessId,
          ])}
          projectionId={projectionId?.toLowerCase()}
          businessId={businessId?.toLowerCase()}
        />
      )}
    </div>
  );
}

function OpenShare() {
  const router = useRouter();
  const [error, setError] = useState(false);
  return (
    <section className="panel">
      <h2>Open a shared entry</h2>
      <p>Use the share link or reference supplied for your existing grant.</p>
      <form
        onSubmit={(event) => {
          event.preventDefault();
          setError(false);
          try {
            const value = shareReference(
              String(new FormData(event.currentTarget).get("reference") ?? ""),
              window.location.origin,
            );
            router.push("/business-shares/" + value);
          } catch {
            setError(true);
          }
        }}
      >
        <label htmlFor="share-reference">Shared entry link or reference</label>
        <input
          id="share-reference"
          name="reference"
          required
          maxLength={500}
          autoComplete="off"
        />
        <button type="submit">Open shared entry</button>
      </form>
      {error && (
        <p role="alert">
          Enter a valid share link for this site or an entry reference.
        </p>
      )}
    </section>
  );
}

function ScopedShares({
  projectionId,
  businessId,
}: {
  projectionId?: string;
  businessId?: string;
}) {
  const tenant = useTenant();
  const [pinned] = useState(() => ({
    scope: tenant.scope!,
    controller: tenant.controller,
  }));
  const key = JSON.stringify(tenantQueryKey(pinned.scope, "business-shares"));
  const [rows, setRows] = useState<BusinessProjection[]>([]);
  const [next, setNext] = useState<number | null>(null),
    [offset, setOffset] = useState(0);
  const [status, setStatus] = useState<"loading" | "ready" | "error">(
    "loading",
  );
  const alive = useRef(false),
    sequence = useRef(0),
    pending = useRef<AbortController | null>(null);
  const denySummary = useCallback(() => {
    ++sequence.current;
    pending.current?.abort();
    setRows([]);
    setNext(null);
    setStatus("error");
  }, []);
  const load = useCallback(async () => {
    pending.current?.abort();
    const abort = new AbortController();
    pending.current = abort;
    const request = ++sequence.current;
    const current = () => {
      const snapshot = pinned.controller.getSnapshot();
      return (
        alive.current &&
        !abort.signal.aborted &&
        request === sequence.current &&
        snapshot.status === "ready" &&
        snapshot.scope &&
        JSON.stringify(tenantQueryKey(snapshot.scope, "business-shares")) ===
          key
      );
    };
    try {
      const api = workspaceApi(pinned.scope),
        options = {
          cache: "no-store" as const,
          signal: AbortSignal.any([abort.signal, AbortSignal.timeout(10000)]),
        };
      let items: BusinessProjection[],
        nextOffset: number | null = null;
      if (projectionId) {
        const result = await api.GET(
          "/api/v1/business-projections/{projection_id}",
          { ...options, params: { path: { projection_id: projectionId } } },
        );
        if (!result.data) checkResponse(result.response.status);
        items = [verifiedProjection(result.data!)];
        if (items[0].id !== projectionId) throw new Error("Unavailable share");
      } else {
        const result = await api.GET("/api/v1/business-projections", {
          ...options,
          params: { query: { business_id: businessId!, offset, limit: 25 } },
        });
        if (!result.data) checkResponse(result.response.status);
        const page: ProjectionPage = result.data!;
        if (
          page.items.length > 25 ||
          (page.next_offset !== null &&
            (!Number.isInteger(page.next_offset) ||
              page.next_offset <= offset ||
              page.next_offset > 10000))
        )
          throw new Error("Unavailable window");
        items = page.items.map(verifiedProjection);
        if (items.some((row) => row.business_id !== businessId))
          throw new Error("Unavailable share");
        nextOffset = page.next_offset;
      }
      if (!current()) return;
      setRows(items);
      setNext(nextOffset);
      setStatus("ready");
    } catch {
      if (!current()) return;
      setRows([]);
      setNext(null);
      setStatus("error");
    }
  }, [pinned, key, projectionId, businessId, offset]);
  useEffect(() => {
    alive.current = true;
    const timer = window.setTimeout(() => {
      void load();
    }, 0);
    const verify = () => {
      void load();
    };
    window.addEventListener("focus", verify);
    window.addEventListener(SESSION_VERIFIED, verify);
    const counter = sequence;
    return () => {
      alive.current = false;
      ++counter.current;
      pending.current?.abort();
      window.clearTimeout(timer);
      window.removeEventListener("focus", verify);
      window.removeEventListener(SESSION_VERIFIED, verify);
    };
  }, [load]);
  return (
    <section className="panel" aria-label="Permitted business entries">
      {status === "loading" && <p role="status">Checking the current grant…</p>}
      {status === "error" && (
        <p role="alert">
          Shared entry unavailable. Check the link, organization and current
          permission.{" "}
          <button onClick={() => void load()}>Retry shared entry</button>
        </p>
      )}
      {status === "ready" && (
        <>
          {!projectionId && businessId && (
            <GrantedBusinessSummary
              tenant={pinned.scope}
              businessId={businessId}
              rows={rows}
              onAccessLost={denySummary}
            />
          )}
          {!rows.length && (
            <p>No currently permitted entries in this window.</p>
          )}
          {rows.map((row) => (
            <article key={row.id} aria-label="Shared business portion">
              <h2>{row.merchant ?? "Unknown merchant"}</h2>
              <p>
                {exactMoney(
                  row.amount_minor,
                  row.currency,
                  row.currency_exponent,
                )}
              </p>
              <p>Date: {row.date} · Purpose: business</p>
              <p>Business reference: {row.business_id}</p>
              <p>Entry reference: {row.id}</p>
              <Link href={"/settings/privacy?projection=" + row.id}>
                Export this permitted entry
              </Link>
              <Link
                href={
                  projectionId
                    ? "/business-shares?business=" + row.business_id
                    : "/business-shares/" + row.id
                }
              >
                {projectionId
                  ? "View permitted entries for this business"
                  : "Open permitted entry"}
              </Link>
            </article>
          ))}
          {!projectionId && (
            <>
              <p>
                This window contains currently granted business portions,
                without a bank-history total. Changes in permission can change
                later windows.
              </p>
              <button
                disabled={!offset}
                onClick={() => {
                  setRows([]);
                  setStatus("loading");
                  setOffset(0);
                }}
              >
                First permitted window
              </button>{" "}
              <button
                disabled={next === null}
                onClick={() => {
                  setRows([]);
                  setStatus("loading");
                  setOffset(next ?? 0);
                }}
              >
                Next permitted window
              </button>
            </>
          )}
        </>
      )}
    </section>
  );
}
