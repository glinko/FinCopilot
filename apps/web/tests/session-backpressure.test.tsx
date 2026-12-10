import { useState } from "react";
import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import { SessionGuard } from "@/components/session-guard";
import { TenantController } from "@/lib/tenant-controller";
import { tenantGateway } from "@/lib/tenants";
import { A, ACTOR, config } from "./tenant-fixtures";

afterEach(() => vi.useRealTimers());
const identity = () => ({
  user: { id: ACTOR },
  session_generation: "a".repeat(64),
  active_tenant: {
    tenant_id: A.id,
    tenant_version: 1,
    membership_version: 1,
  },
});
function Draft() {
  const [value, setValue] = useState("");
  return (
    <input
      aria-label="Verified draft"
      value={value}
      onChange={(e) => setValue(e.target.value)}
    />
  );
}

it("a transient session503 keeps the verified draft and recovers within the original deadline", async () => {
  const fetcher = vi
    .fn()
    .mockImplementation(async () => Response.json(identity()));
  vi.stubGlobal("fetch", fetcher);
  render(
    <SessionGuard clearOnUnverified>
      <Draft />
    </SessionGuard>,
  );
  const input = await screen.findByLabelText("Verified draft");
  await userEvent.type(input, "keep this verified draft");
  fetcher.mockResolvedValueOnce(new Response("{}", { status: 503 }));
  vi.useFakeTimers();
  await act(async () => window.dispatchEvent(new Event("focus")));
  await act(async () => vi.advanceTimersByTimeAsync(500));
  expect(screen.getByLabelText("Verified draft")).toBe(input);
  expect(input).toHaveValue("keep this verified draft");
  expect(screen.queryByText("Verifying your session")).toBeNull();
});

it("transient tenant metadata503 does not revoke an unchanged authenticated organization", async () => {
  let transient = false;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: Request) => {
      const path = new URL(input.url).pathname;
      if (path === "/api/auth/session") return Response.json(identity());
      if (path === "/api/v1/tenants") {
        if (transient) {
          transient = false;
          return new Response("{}", { status: 503 });
        }
        return Response.json({
          items: [A],
          limit: 100,
          offset: 0,
          has_more: false,
        });
      }
      return Response.json(config(A));
    }),
  );
  const controller = new TenantController(tenantGateway);
  await controller.reload();
  const before = controller.getSnapshot().scope;
  expect(before).not.toBeNull();
  transient = true;
  vi.useFakeTimers();
  const pending = controller.reload();
  await vi.advanceTimersByTimeAsync(500);
  await pending;
  expect(controller.getSnapshot().status).toBe("ready");
  expect(controller.getSnapshot().scope).toBe(before);
  controller.stop();
});
