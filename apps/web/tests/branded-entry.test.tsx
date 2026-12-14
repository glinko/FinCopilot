import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  cleanup,
} from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { BrandedEntry } from "@/components/branded-entry";
import { publicBrand } from "@/lib/public-brand";

const brand = (changes = {}) => ({
  slug: "harbor",
  revision: 1,
  policy_revision: 1,
  display_name: "Harbor Financial",
  logo_asset: "orbit",
  logo_revision: 1,
  accent_color: "#245cbd",
  canvas_color: "#f6f8fb",
  text_color: "#16283f",
  terms_path: "/terms",
  privacy_path: "/privacy",
  support_path: "/support",
  enrollment_mode: "invite_only",
  methods: [
    { method: "username_password", level: "L1", state: "verified" },
    { method: "google", level: "L1", state: "not_configured" },
  ],
  ...changes,
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});
const response = (value: unknown, status = 200) =>
  new Response(JSON.stringify(value), { status });

it("uses the published tenant and fixed provider action, never a disabled provider", async () => {
  const fetch = vi.fn().mockResolvedValue(response(brand()));
  vi.stubGlobal("fetch", fetch);
  render(<BrandedEntry slug="harbor" stage="login" />);
  expect(await screen.findByText("Harbor Financial")).toBeInTheDocument();
  expect(
    screen.getByRole("link", { name: "Continue with Keycloak" }),
  ).toHaveAttribute("href", "/api/auth/login?tenant=harbor");
  expect(
    screen.queryByRole("link", { name: /google/i }),
  ).not.toBeInTheDocument();
  expect(fetch).toHaveBeenCalledWith(
    "/api/v1/public/tenants/harbor",
    expect.objectContaining({ credentials: "omit", cache: "no-store" }),
  );
});

it("closed registration retains an existing-member sign-in path", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(response(brand({ enrollment_mode: "closed" }))),
  );
  render(<BrandedEntry slug="harbor" stage="register" />);
  expect(
    await screen.findByRole("heading", { name: "Registration is closed" }),
  ).toBeInTheDocument();
  expect(
    screen.queryByRole("link", { name: "Create account with Keycloak" }),
  ).not.toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Sign in" })).toHaveAttribute(
    "href",
    "/t/harbor/login",
  );
});

it.each(["verify", "reset", "error"] as const)(
  "%s has a reachable fresh provider sign-in path",
  async (stage) => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response(brand())));
    render(<BrandedEntry slug="harbor" stage={stage} />);
    expect(
      await screen.findByRole("link", { name: "Continue with Keycloak" }),
    ).toHaveAttribute("href", "/api/auth/login?tenant=harbor");
  },
);

it("an unavailable entry has an explicit retry and no provider launch", async () => {
  const fetch = vi
    .fn()
    .mockResolvedValueOnce(response({}, 404))
    .mockResolvedValueOnce(response(brand()));
  vi.stubGlobal("fetch", fetch);
  render(<BrandedEntry slug="harbor" stage="login" />);
  expect(
    await screen.findByRole("heading", {
      name: "Organization entry unavailable",
    }),
  ).toBeInTheDocument();
  expect(
    screen.queryByRole("link", { name: "Continue with Keycloak" }),
  ).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Retry" }));
  expect(
    await screen.findByRole("link", { name: "Continue with Keycloak" }),
  ).toBeInTheDocument();
});

it("a late previous tenant response cannot replace the current entry", async () => {
  let finish!: (value: Response) => void;
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockImplementationOnce(
        () =>
          new Promise<Response>((resolve) => {
            finish = resolve;
          }),
      )
      .mockResolvedValueOnce(
        response(brand({ slug: "orchard", display_name: "Orchard" })),
      ),
  );
  const { rerender } = render(<BrandedEntry slug="harbor" stage="login" />);
  rerender(<BrandedEntry slug="orchard" stage="login" />);
  await screen.findByText("Orchard");
  await act(async () => finish(response(brand())));
  await waitFor(() =>
    expect(screen.queryByText("Harbor Financial")).not.toBeInTheDocument(),
  );
});

it.each([
  { slug: "foreign" },
  { logo_revision: 2 },
  { logo_asset: "https://foreign.invalid/logo" },
  { terms_path: "//foreign.invalid/" },
  { display_name: "<script>unsafe</script>" },
  { accent_color: "red;background:url(https://foreign.invalid)" },
  { text_color: "#f6f8fb" },
  { policy_revision: 2 },
  { methods: [{ method: "google", level: "L1", state: "verified" }] },
])("rejects an unsafe or unavailable public descriptor %j", (changes) => {
  expect(() => publicBrand(brand(changes), "harbor")).toThrow(
    "Entry unavailable",
  );
});
