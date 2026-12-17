// @vitest-environment-options {"url":"http://localhost:13000/"}
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, it, expect, vi } from "vitest";
import { OrganizationPreferences } from "@/app/organization/settings/preferences";
import { A, ACTOR, B, config } from "./tenant-fixtures";

const scope = {
  actor: ACTOR,
  tenant: B.id,
  sessionGeneration: "1".padStart(64, "0"),
  tenantVersion: 1,
  membershipVersion: 1,
  settingsVersion: 1,
  generation: 1,
  instance: "test",
};
const state = () => ({
  status: "ready",
  scope,
  configuration: config(B),
  items: [B],
  controller: { accepts: () => true, reload: vi.fn() },
});
let context = state();
vi.mock("@/components/tenant-provider", () => ({ useTenant: () => context }));
const base = {
  tenant_id: B.id,
  settings_version: 1,
  proof: "a".repeat(64),
  display_name: "Harbor",
  logo_asset: null,
};
let foreign: boolean, conflict: boolean;
const writes: unknown[] = [];
beforeEach(() => {
  context = state();
  foreign = conflict = false;
  writes.length = 0;
  vi.stubGlobal("confirm", () => true);
  vi.stubGlobal(
    "fetch",
    vi.fn(async (r: Request) => {
      const path = new URL(r.url).pathname;
      if (path.endsWith("/session"))
        return Response.json({
          user: { id: ACTOR },
          csrf_token: "test",
          session_generation: scope.sessionGeneration,
          active_tenant: {
            tenant_id: B.id,
            tenant_version: 1,
            membership_version: 1,
          },
        });
      if (path.endsWith("/organization-activity"))
        return Response.json({
          tenant_id: foreign ? A.id : B.id,
          items: [
            {
              actor_id: ACTOR,
              recorded_at: "2026-12-17T15:04:00Z",
              action: "settings.update",
              fields: ["logo_asset", "display_name"],
              revision: 2,
            },
          ],
          next_offset: null,
        });
      if (r.method === "GET") return Response.json(base);
      writes.push([r.headers.get("X-CSRF-Token"), await r.json()]);
      return conflict
        ? Response.json({}, { status: 409 })
        : Response.json({
            ...base,
            settings_version: 2,
            proof: "b".repeat(64),
            logo_asset: "orbit",
          });
    }),
  );
});
afterEach(() => vi.unstubAllGlobals());
it("denies participants before requesting settings", () => {
  context.items = [{ ...B, role: "tenant_user" }];
  render(<OrganizationPreferences />);
  expect(screen.getByRole("alert")).toBeVisible();
  expect(fetch).not.toHaveBeenCalled();
});
it("blocks unchanged and unsafe values and drops foreign history", async () => {
  foreign = true;
  render(<OrganizationPreferences />);
  const button = await screen.findByRole("button", { name: "Save settings" });
  expect(button).toBeDisabled();
  expect(await screen.findByText(/Activity unavailable/)).toBeVisible();
  expect(screen.queryByText("Settings updated")).toBeNull();
  await userEvent.type(screen.getByRole("textbox"), "<x>");
  expect(button).toBeDisabled();
  expect(screen.getByText(/Enter a valid/)).toBeVisible();
});
async function change() {
  render(<OrganizationPreferences />);
  await userEvent.selectOptions(await screen.findByRole("combobox"), "orbit");
  await userEvent.click(screen.getByRole("button", { name: "Save settings" }));
}
it("binds a confirmed edit to its version and refreshes the organization", async () => {
  await change();
  await waitFor(() => expect(context.controller.reload).toHaveBeenCalledOnce());
  expect(writes).toEqual([
    [
      "test",
      {
        expected_version: 1,
        proof: base.proof,
        display_name: "Harbor",
        logo_asset: "orbit",
      },
    ],
  ]);
  expect(await screen.findByText("Settings updated")).toBeVisible();
});
it("drops conflicting edits and requires reload", async () => {
  conflict = true;
  await change();
  expect(await screen.findByText(/These settings changed/)).toBeVisible();
  expect(screen.queryByRole("textbox")).toBeNull();
  await userEvent.click(
    screen.getByRole("button", { name: "Reload settings" }),
  );
  expect(await screen.findByRole("combobox")).toHaveValue("");
  expect(writes).toHaveLength(1);
});
it("stops before writing when the scope changes", async () => {
  context.controller.accepts = () => false;
  await change();
  await screen.findByText(/Unable to verify/);
  expect(writes).toHaveLength(0);
});
