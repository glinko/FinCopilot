// @vitest-environment-options {"url":"http://localhost:13000/"}
import { render, screen, waitFor, act } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, it, expect, vi } from "vitest";
import { OrganizationInvitations } from "@/app/organization/invitations/admin";
import { InvitationInbox } from "@/app/invitations/inbox";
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
let active = true;
vi.mock("@/components/tenant-provider", () => ({
  useTenant: () => ({
    status: "ready",
    scope,
    configuration: config(B),
    items: [active ? B : A],
    controller: { accepts: () => active },
  }),
}));
const path = "/api/v1/organization-invitations";
const invitation = {
  tenant_id: B.id,
  invitation_id: A.id,
  status: "pending",
  revision: 3,
  can_resend: true,
  expires_at: "2032-05-05T00:00:00Z",
};
const captured = {
  tenant_id: B.id,
  display_name: B.display_name,
  invitation_id: A.id,
  expires_at: invitation.expires_at,
  token: "a".repeat(64),
};
const requests: Request[] = [];
const writes = () => requests.filter((r) => r.method === "POST");
let generation: string;
let admin: (typeof invitation)[];
let failure = false;
beforeEach(() => {
  active = true;
  failure = false;
  requests.length = 0;
  generation = scope.sessionGeneration;
  admin = [invitation];
  vi.stubGlobal("fetch", async (r: Request) => {
    requests.push(r);
    const url = new URL(r.url);
    if (url.pathname === "/api/auth/session")
      return Response.json({
        user: { id: ACTOR },
        session_generation: generation,
        csrf_token: "test",
        active_tenant: r.headers.has("X-Tenant-Id")
          ? { tenant_id: B.id, tenant_version: 1, membership_version: 1 }
          : null,
      });
    if (url.pathname === path + "/inbox")
      return Response.json({ items: [captured] });
    if (url.pathname === path + "/accept")
      return Response.json({ tenant_id: B.id });
    if (url.pathname === path) {
      if (r.method === "GET")
        return Response.json({ tenant_id: B.id, items: admin });
      if (failure) return Response.json({}, { status: 409 });
      return Response.json(invitation);
    }
    throw new Error("Unexpected request");
  });
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

it("requires administrator access before fetching participant invitations", () => {
  active = false;
  render(<OrganizationInvitations />);
  expect(screen.getByRole("alert")).toBeVisible();
  expect(requests).toHaveLength(0);
});
it("resets confirmation on edits and posts the exact subject under the selected organization", async () => {
  admin = [];
  const user = userEvent.setup();
  render(<OrganizationInvitations />);
  const input = await screen.findByLabelText("Recipient subject");
  const submit = screen.getByRole("button", { name: "Invite participant" });
  await user.type(input, "tester");
  await user.click(screen.getByRole("checkbox"));
  await user.type(input, "2");
  expect(submit).toBeDisabled();
  await user.click(screen.getByRole("checkbox"));
  await user.click(submit);
  expect(await screen.findByText("Invitation issued.")).toBeVisible();
  expect(input).toHaveValue("");
  const [post] = writes();
  expect(post.headers.get("X-Tenant-Id")).toBe(B.id);
  expect(post.headers.get("X-CSRF-Token")).toBe("test");
  expect(await post.json()).toEqual({
    action: "issue",
    request_id: expect.any(String),
    recipient_subject: "tester2",
  });
});
it.each([
  ["Resend invitation", "resend"],
  ["Cancel invitation", "cancel"],
])("confirms %s and removes stale rows on conflict", async (label, action) => {
  failure = true;
  const user = userEvent.setup();
  const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
  render(<OrganizationInvitations />);
  const button = await screen.findByRole("button", { name: label });
  await user.click(button);
  expect(writes()).toHaveLength(0);
  confirm.mockReturnValue(true);
  await user.click(button);
  expect(await screen.findByRole("alert")).toHaveTextContent("changed");
  expect(screen.queryByText("Pending")).toBeNull();
  expect(await writes()[0].json()).toEqual({
    action,
    request_id: expect.any(String),
    invitation_id: A.id,
    expected_revision: 3,
  });
});
it("refuses a foreign list and clears pending details after loss of administrator access", async () => {
  admin = [{ ...invitation, tenant_id: A.id }];
  const page = render(<OrganizationInvitations />);
  expect(await screen.findByRole("alert")).toBeVisible();
  expect(screen.queryByText("Pending")).toBeNull();
  admin = [{ ...invitation, can_resend: false }];
  await userEvent
    .setup()
    .click(screen.getByRole("button", { name: "Refresh invitations" }));
  expect(
    await screen.findByRole("button", { name: "Resend invitation" }),
  ).toBeDisabled();
  active = false;
  page.rerender(<OrganizationInvitations />);
  expect(screen.queryByText("Pending")).toBeNull();
});
it("accepts only after confirmation without a selected tenant or a visible token", async () => {
  const user = userEvent.setup();
  const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
  render(<InvitationInbox />);
  const button = await screen.findByRole("button", {
    name: "Accept invitation",
  });
  expect(document.body.innerHTML).not.toContain(captured.token);
  await user.click(button);
  expect(writes()).toHaveLength(0);
  confirm.mockReturnValue(true);
  button.focus();
  await user.keyboard("{Enter}");
  expect(await screen.findByText("Invitation accepted.")).toBeVisible();
  expect(screen.queryByText(B.display_name)).toBeNull();
  expect(writes()).toHaveLength(1);
  const [post] = writes();
  expect(post.url).toBe(window.location.origin + path + "/accept");
  expect(post.headers.has("X-Tenant-Id")).toBe(false);
  expect(post.headers.get("X-Session-Generation")).toBe(generation);
  expect(post.headers.get("X-CSRF-Token")).toBe("test");
  const body = await post.json();
  expect(body.token === captured.token).toBe(true);
  expect(body.tenant_id).toBe(B.id);
  expect(body.invitation_id).toBe(A.id);
});
it("rejects changed sessions before sending acceptance and discards the capability", async () => {
  vi.spyOn(window, "confirm").mockReturnValue(true);
  render(<InvitationInbox />);
  const button = await screen.findByRole("button", {
    name: "Accept invitation",
  });
  generation = "b".repeat(64);
  await userEvent.setup().click(button);
  await waitFor(() => expect(screen.getByRole("alert")).toBeVisible());
  expect(writes()).toHaveLength(0);
  expect(screen.queryByText(B.display_name)).toBeNull();
});
it("clears invitations before page restoration", async () => {
  render(<InvitationInbox />);
  await screen.findByText(B.display_name);
  act(() => {
    window.dispatchEvent(new Event("pagehide"));
  });
  expect(screen.queryByText(B.display_name)).toBeNull();
});
