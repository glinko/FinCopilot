import { render, screen } from "@testing-library/react";
import { it, expect } from "vitest";
import { Statistics } from "@/app/platform/statistics";

const snapshot = {
  tenant_id: "local",
  source: "mock" as const,
  definition: "synthetic-v1" as const,
  as_of: "2026-12-15T00:00:00Z",
};
const metrics = {
  clients: 40,
  previous_clients: 30,
  new_clients: 10,
  departed_clients: 0,
  previous_new_clients: 10,
  previous_departed_clients: 0,
  accounts: 50,
  personal: 20,
  business: 10,
  mixed: 10,
  unknown_usage: 10,
  active_7d: 10,
  active_30d: 30,
  onboarded: 30,
  connected: 20,
  fresh: 10,
  success: 10,
  error: 10,
  cancel: 0,
};
it("distinguishes customers, unique accounts, attempts and connected customers", () => {
  render(<Statistics snapshot={{ ...snapshot, state: "ready", metrics }} />);
  for (const [name, total] of [
    ["Unknown", 50],
    ["Active in 7 days", 40],
    ["Successful", 20],
    ["Connected and synced within 24 hours", 20],
  ] as const) {
    expect(screen.getByRole("meter", { name })).toHaveAttribute(
      "max",
      String(total),
    );
  }
  expect(screen.getByText("20 of 50 · 40.0%")).toBeVisible();
  expect(screen.getByText("Previous 30 days")).toBeVisible();
  expect(screen.queryByRole("link")).toBeNull();
});
it.each(["suppressed", "stale", "unknown", "partial", "unavailable"] as const)(
  "never renders numbers in %s even on a malformed response",
  (state) => {
    const { container } = render(
      <Statistics snapshot={{ ...snapshot, state, metrics }} />,
    );
    expect(screen.queryByRole("meter")).toBeNull();
    expect(container.textContent).not.toMatch(/\d/);
  },
);
it("withholds ratios for an empty account denominator", () => {
  render(
    <Statistics
      snapshot={{
        ...snapshot,
        state: "ready",
        metrics: {
          ...metrics,
          accounts: 0,
          personal: 0,
          business: 0,
          mixed: 0,
          unknown_usage: 0,
        },
      }}
    />,
  );
  expect(screen.getAllByText(/No percentage/)).toHaveLength(4);
});
