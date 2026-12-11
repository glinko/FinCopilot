import { useState } from "react";
import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import { SessionGuard } from "@/components/session-guard";
import { TenantController } from "@/lib/tenant-controller";
import { tenantGateway } from "@/lib/tenants";
import { A, ACTOR, config } from "./tenant-fixtures";
import { sessionFetch } from "@/lib/session-fetch";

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

it("starts the real session verification deadline after admission and still rejects a late network proof", async () => {
  let delayed = false;
  let finishFinancial!: (response: Response) => void;
  let finishSession!: (response: Response) => void;
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL) => {
      if (input === "/synthetic-financial-read")
        return new Promise<Response>((resolve) => {
          finishFinancial = resolve;
        });
      if (delayed)
        return new Promise<Response>((resolve) => {
          finishSession = resolve;
        });
      return Response.json(identity());
    }),
  );
  render(
    <SessionGuard clearOnUnverified>
      <Draft />
    </SessionGuard>,
  );
  const input = await screen.findByLabelText("Verified draft");
  await userEvent.type(input, "not authority after network deadline");
  vi.useFakeTimers();
  const financial = sessionFetch("/synthetic-financial-read", {
    method: "POST",
  });
  await act(async () => {
    await Promise.resolve();
  });
  delayed = true;
  await act(async () => window.dispatchEvent(new Event("focus")));
  await act(async () => vi.advanceTimersByTimeAsync(6000));
  expect(screen.getByLabelText("Verified draft")).toBe(input);
  expect(input).not.toBeVisible();
  await act(async () => {
    finishFinancial(Response.json({}));
    await financial;
  });
  expect(finishSession).toBeTypeOf("function");
  await act(async () => vi.advanceTimersByTimeAsync(4001));
  expect(screen.queryByLabelText("Verified draft")).not.toBeInTheDocument();
  expect(screen.getByText("Verifying your session")).toBeVisible();
  await act(async () => finishSession(Response.json(identity())));
  expect(screen.queryByLabelText("Verified draft")).not.toBeInTheDocument();
});
