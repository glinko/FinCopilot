"use client";
import { useEffect, useState } from "react";
import { loadPreview } from "@/lib/foundation-client";
import { StatePanel, type PanelState } from "./state-panel";

export function PreviewPanel() {
  const [state, setState] = useState<PanelState>("loading");
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    loadPreview(controller.signal).then((result) => {
      if (!controller.signal.aborted) setState(result.kind);
    });
    return () => controller.abort();
  }, [attempt]);
  return (
    <StatePanel
      state={state}
      onRetry={() => {
        setState("loading");
        setAttempt((value) => value + 1);
      }}
    />
  );
}
