import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import { SessionGuard } from "@/components/session-guard";
import { TenantBoundary, TenantProvider } from "@/components/tenant-provider";
import { TenantMembers } from "@/components/tenant-members";
import { TenantController } from "@/lib/tenant-controller";
import { tenantGateway } from "@/lib/tenants";
import {
  SESSION_INVALID,
  SESSION_RECHECK,
  SESSION_VERIFIED,
} from "@/lib/session-events";
import { ACTOR, B, config, deferred } from "./tenant-fixtures";

it.each(["unchanged", "revoked"])(
  "a rejected last-admin change keeps feedback only while a fresh server check confirms %s access",
  async (access) => {
    const fresh = deferred<Response>();
    let rejected = false,
      checking = false;
    const identity = () => ({
      user: { id: ACTOR },
      session_generation:
        rejected && access === "revoked" ? "b".repeat(64) : "a".repeat(64),
      active_tenant:
        rejected && access === "revoked"
          ? null
          : {
              tenant_id: B.id,
              tenant_version: 1,
              membership_version: 1,
            },
      csrf_token: "synthetic-csrf",
    });
    const member = {
      tenant_id: B.id,
      user_id: ACTOR,
      role: "tenant_admin",
      active: true,
      version: 1,
    };
    const fetcher = vi.fn(async (input: RequestInfo | URL) => {
      const path = new URL(
        typeof input === "object" && "url" in input ? input.url : String(input),
        "http://localhost:13000",
      ).pathname;
      const method =
        typeof input === "object" && "method" in input ? input.method : "GET";
      if (path === "/api/auth/session") {
        if (rejected && !checking) {
          checking = true;
          return fresh.promise;
        }
        return Response.json(identity());
      }
      if (path === "/api/v1/tenants")
        return Response.json({
          items:
            rejected && access === "revoked"
              ? [{ ...B, role: "tenant_user", membership_version: 2 }]
              : [B],
          limit: 100,
          offset: 0,
          has_more: false,
        });
      if (path === `/api/v1/tenants/${B.id}/settings`)
        return Response.json(config(B));
      if (path === `/api/v1/tenants/${B.id}/members`)
        return Response.json({
          tenant_id: B.id,
          items: [member],
          limit: 25,
          offset: 0,
          has_more: false,
        });
      if (
        path === `/api/v1/tenants/${B.id}/members/${ACTOR}` &&
        method === "GET"
      )
        return Response.json(member);
      if (
        path === `/api/v1/tenants/${B.id}/members/${ACTOR}` &&
        method === "POST"
      ) {
        rejected = true;
        return Response.json(
          { detail: "private rejected request payload" },
          { status: 422 },
        );
      }
      throw new Error("Unexpected request");
    });
    vi.stubGlobal("fetch", fetcher);
    const controller = new TenantController(tenantGateway);
    const reload = vi.spyOn(controller, "reload");
    const dispatched = vi.spyOn(window, "dispatchEvent");
    render(
      <SessionGuard clearOnUnverified>
        <TenantProvider controller={controller}>
          <TenantBoundary>
            <TenantMembers />
          </TenantBoundary>
        </TenantProvider>
      </SessionGuard>,
    );
    await userEvent.click(
      await screen.findByRole("button", { name: `Edit participant ${ACTOR}` }),
    );
    const priorScope = controller.getSnapshot().scope;
    await screen.findByRole("group", { name: "Edit participant" });
    await userEvent.selectOptions(
      screen.getByRole("combobox", { name: "Status" }),
      "inactive",
    );
    await userEvent.click(screen.getByRole("checkbox", { name: /I confirm/ }));
    await userEvent.click(
      screen.getByRole("button", { name: "Save membership change" }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "The organization must keep an active administrator.",
    );
    await waitFor(() => expect(checking).toBe(true));
    expect(
      screen.queryByRole("group", { name: "Edit participant" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByRole("listitem")).not.toBeInTheDocument();
    expect(
      screen.queryByText("private rejected request payload"),
    ).not.toBeInTheDocument();
    expect(
      dispatched.mock.calls
        .map(([event]) => event.type)
        .filter((type) => type === SESSION_INVALID || type === SESSION_RECHECK),
    ).toEqual([]);
    const verification = reload.mock.results.at(-1)!.value;
    await act(async () => {
      fresh.resolve(Response.json(identity()));
      await verification;
    });
    if (access === "unchanged") {
      expect(controller.getSnapshot().scope).toBe(priorScope);
      expect(screen.getByRole("alert")).toHaveTextContent(
        "The organization must keep an active administrator.",
      );
      await userEvent.click(
        screen.getByRole("button", { name: "Refresh participants" }),
      );
      expect(
        await screen.findByRole("button", {
          name: `Edit participant ${ACTOR}`,
        }),
      ).toBeVisible();
    } else {
      expect(controller.getSnapshot().scope).toBeNull();
      expect(
        await screen.findByRole("heading", { name: "Choose an organization" }),
      ).toBeVisible();
      expect(
        screen.queryByRole("heading", { name: "Participants" }),
      ).not.toBeInTheDocument();
      expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    }
  },
);

it("a successful other-participant change recovers through fresh session and directory reads without synthetic wake events", async () => {
  const other = "33333333-3333-4333-8333-333333333333";
  const fresh = deferred<void>();
  let changed = false,
    checking = false,
    allowVerification = false,
    writes = 0,
    directoryReads = 0;
  const identity = () => ({
    user: { id: ACTOR },
    session_generation: "a".repeat(64),
    active_tenant: {
      tenant_id: B.id,
      tenant_version: 1,
      membership_version: 1,
    },
    csrf_token: "synthetic-csrf",
  });
  const self = {
    tenant_id: B.id,
    user_id: ACTOR,
    role: "tenant_admin",
    active: true,
    version: 1,
  };
  const participant = () => ({
    tenant_id: B.id,
    user_id: other,
    role: "tenant_user",
    active: !changed,
    version: changed ? 2 : 1,
  });
  const fetcher = vi.fn(async (input: RequestInfo | URL) => {
    const path = new URL(
      typeof input === "object" && "url" in input ? input.url : String(input),
      "http://localhost:13000",
    ).pathname;
    const method =
      typeof input === "object" && "method" in input ? input.method : "GET";
    if (path === "/api/auth/session") {
      if (changed && !allowVerification) {
        checking = true;
        await fresh.promise;
      }
      return Response.json(identity());
    }
    if (path === "/api/v1/tenants")
      return Response.json({
        items: [B],
        limit: 100,
        offset: 0,
        has_more: false,
      });
    if (path === `/api/v1/tenants/${B.id}/settings`)
      return Response.json(config(B));
    if (path === `/api/v1/tenants/${B.id}/members`) {
      directoryReads++;
      return Response.json({
        tenant_id: B.id,
        items: [self, participant()],
        limit: 25,
        offset: 0,
        has_more: false,
      });
    }
    if (path === `/api/v1/tenants/${B.id}/members/${other}` && method === "GET")
      return Response.json(participant());
    if (
      path === `/api/v1/tenants/${B.id}/members/${other}` &&
      method === "POST"
    ) {
      writes++;
      changed = true;
      return Response.json(participant());
    }
    throw new Error("Unexpected request");
  });
  vi.stubGlobal("fetch", fetcher);
  const controller = new TenantController(tenantGateway);
  const dispatched = vi.spyOn(window, "dispatchEvent");
  render(
    <SessionGuard clearOnUnverified>
      <TenantProvider controller={controller}>
        <TenantBoundary>
          <TenantMembers />
        </TenantBoundary>
      </TenantProvider>
    </SessionGuard>,
  );
  await userEvent.click(
    await screen.findByRole("button", { name: `Edit participant ${other}` }),
  );
  await screen.findByRole("group", { name: "Edit participant" });
  await userEvent.selectOptions(
    screen.getByRole("combobox", { name: "Status" }),
    "inactive",
  );
  await userEvent.click(screen.getByRole("checkbox", { name: /I confirm/ }));
  await userEvent.click(
    screen.getByRole("button", { name: "Save membership change" }),
  );
  await waitFor(() => expect(checking).toBe(true));
  expect(writes).toBe(1);
  expect(screen.getByText("Verifying your session")).toBeVisible();
  expect(screen.queryByRole("listitem")).not.toBeInTheDocument();
  expect(
    screen.queryByRole("group", { name: "Edit participant" }),
  ).not.toBeInTheDocument();
  expect(
    dispatched.mock.calls
      .map(([event]) => event.type)
      .filter((type) =>
        [SESSION_INVALID, SESSION_RECHECK, SESSION_VERIFIED].includes(type),
      ),
  ).toEqual([SESSION_INVALID, SESSION_RECHECK]);
  await act(async () => {
    allowVerification = true;
    fresh.resolve();
  });
  await screen.findByRole("button", { name: `Edit participant ${other}` });
  const row = screen
    .getAllByRole("listitem")
    .find((item) => item.textContent?.includes(other))!;
  expect(within(row).getByText("Inactive", { exact: true })).toBeVisible();
  expect(controller.getSnapshot().status).toBe("ready");
  expect(controller.getSnapshot().scope?.actor).toBe(ACTOR);
  expect(directoryReads).toBeGreaterThan(1);
  expect(writes).toBe(1);
});
