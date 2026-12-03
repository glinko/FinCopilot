import { expect, it, vi } from "vitest";
import { loadPreview } from "@/lib/foundation-client";

it.each(["network", "malformed", "wrong-version"])(
  "rejects %s without a fake demo fallback",
  async (kind) => {
    const fetcher = vi.fn();
    if (kind === "network")
      fetcher.mockRejectedValue(new Error("private-network-diagnostic"));
    else if (kind === "malformed")
      fetcher.mockResolvedValue(
        new Response("invalid-private-response", { status: 200 }),
      );
    else
      fetcher.mockResolvedValue(
        new Response(
          JSON.stringify({ api_version: "wrong", capabilities: [] }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        ),
      );
    expect(await loadPreview(undefined, fetcher)).toEqual({ kind: "error" });
  },
);
