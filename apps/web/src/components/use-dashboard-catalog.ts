"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import type { TenantScope } from "@/lib/tenant-controller";
import { isolatedCatalog } from "@/lib/dashboard-catalog";

type Result<T> = { scope: TenantScope; value: T | null };
export function useDashboardCatalog<T>(
  scope: TenantScope | null,
  read: (scope: TenantScope, signal: AbortSignal) => Promise<T>,
) {
  const [result, setResult] = useState<Result<T>>();
  const [saving, setSaving] = useState(false);
  const current = useRef<AbortController | null>(null);
  const enabled = !!scope && isolatedCatalog();

  const run = useCallback(
    async (target: TenantScope, save?: (signal: AbortSignal) => Promise<T>) => {
      current.current?.abort();
      const ticket = new AbortController();
      current.current = ticket;
      if (save) setSaving(true);
      try {
        const signal = AbortSignal.any([
          ticket.signal,
          AbortSignal.timeout(10000),
        ]);
        const value = await (save ? save(signal) : read(target, signal));
        if (ticket.signal.aborted) return false;
        setResult({ scope: target, value });
        return true;
      } catch {
        if (!ticket.signal.aborted) setResult({ scope: target, value: null });
        return false;
      } finally {
        if (!ticket.signal.aborted) {
          current.current = null;
          setSaving(false);
        }
      }
    },
    [read],
  );
  useEffect(() => {
    if (!scope || !enabled) return;
    function hide() {
      current.current?.abort();
      current.current = null;
      setResult(undefined);
      setSaving(false);
    }
    const refresh = () => {
      if (!document.hidden && !current.current) void run(scope);
    };
    function visible() {
      if (document.hidden) hide();
      else refresh();
    }
    const start = setTimeout(refresh, 0),
      interval = setInterval(refresh, 15000);
    window.addEventListener("pagehide", hide);
    window.addEventListener("pageshow", refresh);
    window.addEventListener("focus", refresh);
    document.addEventListener("visibilitychange", visible);
    return () => {
      current.current?.abort();
      current.current = null;
      clearTimeout(start);
      clearInterval(interval);
      window.removeEventListener("pagehide", hide);
      window.removeEventListener("pageshow", refresh);
      window.removeEventListener("focus", refresh);
      document.removeEventListener("visibilitychange", visible);
    };
  }, [scope, enabled, run]);
  return {
    enabled,
    value: enabled && result?.scope === scope ? result.value : undefined,
    saving,
    retry: () => scope && void run(scope),
    store: (save: (signal: AbortSignal) => Promise<T>) =>
      scope && enabled && !saving ? run(scope, save) : Promise.resolve(false),
  };
}
