import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { it, expect, vi } from "vitest";
import { Publication } from "@/app/publication/publication";
import type { Configuration, Snapshot } from "@/app/publication/client";

const tenant = "00000000-0000-4000-8000-000000000100";
const other = "00000000-0000-4000-8000-000000000101";
const brand: Snapshot["brand"] = {
  display_name: "Synthetic East",
  logo_asset: "orbit",
  logo_revision: 1,
  accent_color: "#245cbd",
  canvas_color: "#f6f8fb",
  text_color: "#16283f",
  allowed_methods: ["username_password"],
  terms_path: "/terms",
  privacy_path: "/privacy",
  support_path: "/support",
  enrollment_mode: "closed",
};
const snapshot: Snapshot = {
  brand,
  capabilities: { customer_registration: false, dashboard_analytics: false },
};
function configuration(): Configuration {
  return {
    tenant_id: tenant,
    tenant_revision: 8,
    publication_revision: 3,
    draft_revision: 4,
    catalog_version: 1,
    proof: "b".repeat(64),
    ceiling: { customer_registration: true, dashboard_analytics: true },
    draft: null,
    current: snapshot,
    history: [
      {
        revision: 1,
        at: "2026-12-12T18:00:00Z",
        published: true,
        reason: "policy",
        snapshot,
      },
    ],
    documents: {
      terms: {
        kind: "terms",
        content: "Current terms",
        version: 2,
        digest: "a".repeat(64),
      },
      privacy: {
        kind: "privacy",
        content: "Current privacy policy",
        version: 2,
        digest: "b".repeat(64),
      },
    },
  };
}
function fixture(settings = configuration()) {
  const posts: Request[] = [];
  let generation = "one";
  let rejected = 0;
  vi.stubGlobal("fetch", async (raw: Request) => {
    const req = raw instanceof Request ? raw : new Request(raw);
    const path = new URL(req.url).pathname;
    if (path === "/api/auth/session")
      return Response.json({
        user: { id: other },
        session_generation: generation,
        csrf_token: "test-only",
      });
    if (
      path !==
        "/api/v1/platform-management/tenants/" + tenant + "/configuration" ||
      req.headers.get("X-Session-Generation") !== generation
    )
      return Response.json({}, { status: 404 });
    if (req.method === "GET") return Response.json(settings);
    posts.push(req.clone());
    if (rejected) return Response.json({}, { status: rejected });
    const data = await req.json();
    let preview = null;
    if (data.action === "preview") preview = data.snapshot;
    else {
      settings.proof = "c".repeat(64);
      settings.draft_revision++;
      if (data.action === "save") settings.draft = data.snapshot;
      else {
        settings.publication_revision++;
        settings.current = settings.draft ?? snapshot;
        settings.draft = null;
      }
    }
    return Response.json({
      revision: settings.publication_revision,
      draft_revision: settings.draft_revision,
      preview,
      expires_at: preview ? new Date(Date.now() + 300000).toISOString() : null,
    });
  });
  window.history.replaceState(null, "", "/publication/#" + tenant);
  render(<Publication />);
  return {
    posts,
    rotate() {
      generation = "two";
    },
    reject(code: number) {
      rejected = code;
    },
  };
}
function click(name: string) {
  fireEvent.click(screen.getByRole("button", { name }));
}
function fill(label: string, value: string) {
  fireEvent.change(screen.getByLabelText(label), { target: { value } });
}
async function editor() {
  expect(await screen.findByLabelText("Display name")).toHaveValue(
    "Synthetic East",
  );
}
it("loads only the granted target and clears private state when it changes", async () => {
  fixture();
  await editor();
  click("Reload settings");
  await editor();
  fill("Organization ID", other);
  expect(screen.queryByText("Private draft")).toBeNull();
  click("Open settings");
  expect(await screen.findByRole("alert")).toHaveTextContent(
    /publication grant/,
  );
  expect(screen.queryByText("Synthetic East")).toBeNull();
});
it("rejects a response from another organization", async () => {
  fixture({ ...configuration(), tenant_id: other });
  expect(await screen.findByRole("alert")).toBeVisible();
  expect(screen.queryByLabelText("Display name")).toBeNull();
});
it("refuses markup and low contrast without transmitting invalid drafts", async () => {
  const s = fixture();
  await editor();
  fill("Display name", "<body>");
  click("Save draft");
  expect(screen.getByRole("alert")).toHaveTextContent("markup");
  fill("Display name", "Harbor");
  fill("Accent color", "#f6f8fb");
  click("Validate and preview");
  expect(screen.getByRole("alert")).toHaveTextContent("contrast");
  expect(s.posts).toHaveLength(0);
});
it("renders a server-validated private preview and removes it on edit", async () => {
  const s = fixture();
  await editor();
  fill("Display name", "Private Estuary");
  click("Validate and preview");
  expect(
    await screen.findByRole("region", { name: "Private preview" }),
  ).toHaveTextContent("Private Estuary");
  expect((await s.posts[0].json()).action).toBe("preview");
  fill("Text color", "#102030");
  expect(screen.queryByRole("region", { name: "Private preview" })).toBeNull();
  expect(screen.getByRole("button", { name: "Publish draft" })).toBeDisabled();
});
it("enforces platform ceilings and shows immutable agreements without consent controls", async () => {
  fixture({
    ...configuration(),
    ceiling: { customer_registration: false, dashboard_analytics: false },
  });
  await editor();
  for (const name of [
    "Customer registration",
    "Registration policy",
    "Dashboard analytics",
  ])
    expect(screen.getByLabelText(name)).toBeDisabled();
  fireEvent.click(screen.getByText("Registration agreements"));
  expect(screen.getByText("Current privacy policy")).toBeVisible();
  expect(screen.getByText("Current terms")).toBeVisible();
  expect(screen.getAllByRole("checkbox")).toHaveLength(2);
});
it("saves with current proofs, publishes only the saved revision after confirmation", async () => {
  const s = fixture();
  await editor();
  const confirm = vi.spyOn(window, "confirm").mockReturnValue(false);
  fireEvent.click(screen.getByLabelText("Customer registration"));
  fill("Registration policy", "approval_required");
  fill("Reason for change", "policy");
  click("Save draft");
  await screen.findByText("Draft saved.");
  const first = s.posts[0];
  expect(first.headers.get("X-CSRF-Token")).toBe("test-only");
  expect(first.headers.has("X-Tenant-Id")).toBe(false);
  expect(await first.json()).toMatchObject({
    action: "save",
    reason: "policy",
    proof: "b".repeat(64),
    expected_revision: 3,
    draft_revision: 4,
    tenant_revision: 8,
    snapshot: {
      brand: {
        allowed_methods: ["username_password"],
        enrollment_mode: "approval_required",
      },
    },
  });
  click("Publish draft");
  expect(confirm).toHaveBeenCalled();
  expect(s.posts).toHaveLength(1);
  confirm.mockReturnValue(true);
  click("Publish draft");
  await screen.findByText("Published revision 4.");
  const second = await s.posts[1].json();
  expect(second).toMatchObject({
    action: "publish",
    expected_revision: 3,
    draft_revision: 5,
    proof: "c".repeat(64),
  });
  expect(second.snapshot).toBeUndefined();
});
it("restores through a new revision referencing only the selected historical number", async () => {
  const s = fixture();
  await editor();
  vi.spyOn(window, "confirm").mockReturnValue(true);
  click("Restore revision 1");
  await screen.findByText("Published revision 4.");
  expect(await s.posts[0].json()).toMatchObject({
    action: "restore",
    reason: "recovery",
    restore_revision: 1,
    expected_revision: 3,
  });
});
it("drops the stale editor without replaying a conflicting command", async () => {
  const s = fixture();
  await editor();
  s.reject(409);
  click("Save draft");
  expect(await screen.findByRole("alert")).toHaveTextContent("changed");
  expect(screen.queryByText("Private draft")).toBeNull();
  expect(s.posts).toHaveLength(1);
});
it("does not submit commands from a previous session", async () => {
  const s = fixture();
  await editor();
  s.rotate();
  click("Save draft");
  await waitFor(() =>
    expect(screen.queryByLabelText("Display name")).toBeNull(),
  );
  expect(s.posts).toHaveLength(0);
});
