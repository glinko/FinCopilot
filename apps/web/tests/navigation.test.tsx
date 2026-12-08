import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import { AppShell } from "@/components/app-shell";
import { TenantProvider } from "@/components/tenant-provider";

vi.mock("next/navigation", () => ({ usePathname: () => "/today" }));

it("shows the current routes and never assumes a workspace grant", async () => {
  vi.stubGlobal(
    "fetch",
    async (request: Request) =>
      new Response(
        JSON.stringify(
          request.url.includes("/session")
            ? {
                session_generation: "a".repeat(64),
                active_tenant: null,
                user: {
                  id: "11111111-1111-4111-8111-111111111111",
                  email: null,
                },
              }
            : { items: [], limit: 100, offset: 0, has_more: false },
        ),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
  );
  render(
    <TenantProvider>
      <AppShell>
        <h1>Test page</h1>
      </AppShell>
    </TenantProvider>,
  );
  const navigation = screen.getByRole("navigation", {
    name: "Main navigation",
  });
  const labels = [
    "Today",
    "Understand",
    "Future",
    "Transactions",
    "Review",
    "Journey",
    "Ask AI",
    "Accounts",
    "Connections",
    "Settings",
  ];
  expect(within(navigation).getAllByRole("link")).toHaveLength(labels.length);
  for (const name of labels)
    expect(within(navigation).getByRole("link", { name })).toBeInTheDocument();
  expect(
    within(navigation).getByRole("link", { name: "Today" }),
  ).toHaveAttribute("aria-current", "page");
  expect(
    await screen.findByRole("option", { name: "No organizations available" }),
  ).toBeInTheDocument();
  expect(screen.getByRole("combobox", { name: "Organization" })).toBeDisabled();
  const toggle = screen.getByRole("button", { name: "Open navigation" });
  await userEvent.click(toggle);
  expect(
    screen.getByRole("navigation", { name: "Mobile navigation" }),
  ).toBeVisible();
  expect(toggle).toHaveAttribute("aria-expanded", "true");
});
