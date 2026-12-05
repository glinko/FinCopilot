import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import { OnboardingJourney } from "@/components/onboarding-journey";

const { pair, single, reload, post, push } = vi.hoisted(() => ({
  pair: vi.fn(), single: vi.fn(), reload: vi.fn().mockResolvedValue(undefined),
  post: vi.fn(), push: vi.fn(),
}));
const scope = { tenant: "11111111-1111-4111-8111-111111111111", sessionGeneration: "a".repeat(64) };
const first = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const second = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";

vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => ({ tenantScope: scope, isCurrent: () => true,
    reload, status: "ready" }),
}));
vi.mock("@/lib/workspaces", () => ({
  createWorkspace: single,
  createWorkspacePair: pair,
  csrfHeaders: async () => ({ "X-CSRF-Token": "synthetic" }),
  checkResponse: () => { throw new Error("Request failed"); },
  workspaceApi: () => ({
    GET: async () => ({ data: [{ key: "salaried", label: "Salaried" }], response: { status: 200 } }),
    POST: post,
  }),
}));

it("creates Personal and Business together before a scoped synthetic demo", async () => {
  pair.mockResolvedValue([{ id: first }, { id: second }]);
  post.mockResolvedValue({ data: { dataset_id: first, workspace_ids: [first] }, response: { status: 200 } });
  const user = userEvent.setup();
  render(<OnboardingJourney />);
  await user.selectOptions(screen.getByLabelText("Financial context"), "both");
  await user.type(screen.getByLabelText("Personal workspace name"), "Sample Home");
  await user.type(screen.getByLabelText("Business workspace name"), "Sample Studio");
  await user.click(screen.getByRole("button", { name: "Create workspace" }));
  await screen.findByRole("heading", { name: "Explore your demo" });
  expect(pair).toHaveBeenCalledWith(scope,
    { name: "Sample Home", type: "personal" },
    { name: "Sample Studio", type: "business" });
  expect(single).not.toHaveBeenCalled();
  await user.click(screen.getByLabelText("Understand spending"));
  expect(screen.getByLabelText("Understand spending")).toBeChecked();
  await user.click(screen.getByRole("button", { name: "Activate synthetic demo" }));
  await waitFor(() => expect(post).toHaveBeenCalledWith("/api/v1/demo/activate",
    expect.objectContaining({ body: expect.objectContaining({ persona: "salaried",
      consent_version: "phase0-synthetic-v1" }) })));
  await waitFor(() => expect(push).toHaveBeenCalledWith("/today"));
});
