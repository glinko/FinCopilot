"use client";
import { StatePanel } from "@/components/state-panel";
export default function ErrorPage({ reset }: { reset: () => void }) {
  return (
    <div className="page-content">
      <StatePanel state="error" onRetry={reset} />
    </div>
  );
}
