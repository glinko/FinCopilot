import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { StatePanel } from "@/components/state-panel";
import { PreviewPanel } from "@/components/preview-panel";
import PrivacyPage from "@/app/(workspace)/settings/privacy/page";

describe("honest preview states", () => {
  it("labels loading without fabricating records", () => {
    render(<StatePanel state="loading" />);
    expect(screen.getByRole("status")).toHaveTextContent("Loading preview");
    expect(screen.queryByText(/balance/i)).not.toBeInTheDocument();
  });
  it("distinguishes empty and explicitly synthetic sample states", () => {
    const { rerender } = render(<StatePanel state="empty" />);
    expect(
      screen.getByRole("heading", { name: "No financial activity yet" }),
    ).toBeVisible();
    rerender(<StatePanel state="demo" />);
    expect(screen.getByText("Synthetic example")).toBeVisible();
    expect(screen.getByText(/No account is connected/)).toBeVisible();
  });
  it("provides an accessible error recovery action", async () => {
    const retry = vi.fn();
    render(<StatePanel state="error" onRetry={retry} />);
    expect(screen.getByRole("alert")).toHaveTextContent("couldn’t load");
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(retry).toHaveBeenCalledOnce();
  });
  it("sanitizes API errors and recovers through the real typed boundary", async () => {
    const privateValue = "private-server-response-must-never-render";
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ error: privateValue }), {
          status: 503,
          headers: { "Content-Type": "application/json" },
        }),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ api_version: "v1", capabilities: ["foundation"] }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        ),
      );
    vi.stubGlobal("fetch", fetcher);
    render(<PreviewPanel />);
    expect(await screen.findByRole("alert")).toHaveTextContent("couldn’t load");
    expect(screen.queryByText(privateValue)).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(
      await screen.findByRole("heading", { name: "No financial activity yet" }),
    ).toBeVisible();
    expect(fetcher).toHaveBeenCalledTimes(2);
  });
  it("has labelled disabled privacy controls with no saved consent", () => {
    render(<PrivacyPage />);
    expect(screen.getByLabelText("Optional data sharing")).toBeDisabled();
    expect(screen.getByLabelText("Financial data for AI")).toBeDisabled();
    expect(
      screen.getByRole("button", { name: "Save preferences" }),
    ).toBeDisabled();
    expect(screen.getByText("No preferences saved")).toBeVisible();
  });
});
