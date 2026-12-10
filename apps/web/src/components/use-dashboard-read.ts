"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { SESSION_VERIFIED } from "@/lib/session-events";
import { analyticsError } from "@/lib/today-analytics";

/** View state only. Every read recollects server authority; no financial cache. */
export function useDashboardRead<T>(
  proof: string,
  read: (signal: AbortSignal) => Promise<T>,
  isCurrent: () => boolean,
  enabled = true,
) {
  const [generation, setGeneration] = useState(0);
  const [state, setState] = useState<{
    proof: string;
    data: T | null;
    busy: boolean;
    error: string;
  }>({ proof: "", data: null, busy: true, error: "" });
  const active = useRef(false),
    version = useRef(0);
  const refresh = useCallback(() => {
    if (active.current) return;
    active.current = true;
    setGeneration((value) => value + 1);
  }, []);
  useEffect(() => {
    const counter = version;
    const controller = new AbortController(),
      request = ++counter.current;
    active.current = enabled;
    queueMicrotask(() => {
      if (!controller.signal.aborted)
        setState((old) => ({
          proof,
          data: enabled && old.proof === proof ? old.data : null,
          busy: enabled,
          error: "",
        }));
    });
    if (enabled)
      void read(
        AbortSignal.any([controller.signal, AbortSignal.timeout(12000)]),
      )
        .then((data) => {
          if (
            !controller.signal.aborted &&
            request === version.current &&
            isCurrent()
          )
            setState({ proof, data, busy: false, error: "" });
        })
        .catch((error: unknown) => {
          if (
            !controller.signal.aborted &&
            request === version.current &&
            isCurrent()
          )
            setState({
              proof,
              data: null,
              busy: false,
              error: analyticsError(error),
            });
        })
        .finally(() => {
          if (request === version.current) active.current = false;
        });
    return () => {
      controller.abort();
      if (request === counter.current) active.current = false;
    };
  }, [proof, read, isCurrent, enabled, generation]);
  useEffect(() => {
    const verify = () => {
      if (enabled) refresh();
    };
    window.addEventListener("focus", verify);
    window.addEventListener(SESSION_VERIFIED, verify);
    return () => {
      window.removeEventListener("focus", verify);
      window.removeEventListener(SESSION_VERIFIED, verify);
    };
  }, [enabled, refresh]);
  return {
    data: enabled && state.proof === proof ? state.data : null,
    busy: !enabled || state.proof !== proof || state.busy,
    error: enabled && state.proof === proof ? state.error : "",
    refresh,
  };
}
