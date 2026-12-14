import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import Login from "@/app/login/page";
import Register from "@/app/register/page";

const recovery =
  "We couldn’t finish signing you in. Start sign-in again. If you just registered, sign in to continue.";

it("keeps the normal sign-in shell and fixed sign-in action", async () => {
  render(await Login({ searchParams: Promise.resolve({}) }));
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
    "A clearer picture awaits.",
  );
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
  expect(
    screen.getByRole("link", { name: "Sign in with Keycloak" }),
  ).toHaveAttribute("href", "/api/auth/login");
});

it("explains a failed browser callback with an explicit fresh sign-in action", async () => {
  render(await Login({ searchParams: Promise.resolve({ auth: "retry" }) }));
  expect(screen.getByRole("status")).toHaveTextContent(recovery);
  expect(
    screen.getByRole("link", { name: "Sign in with Keycloak" }),
  ).toHaveAttribute("href", "/api/auth/login");
  expect(
    screen.getByRole("link", { name: "Create a development account" }),
  ).toHaveAttribute("href", "/register");
});

it("does not reflect other callback query values or use a supplied redirect", async () => {
  const query = {
    auth: "retry",
    error: "untrusted-private-marker",
    returnTo: "https://untrusted.example.invalid/private-marker",
  };
  const { container } = render(
    await Login({ searchParams: Promise.resolve(query) }),
  );
  expect(screen.getByRole("status")).toHaveTextContent(recovery);
  expect(container).not.toHaveTextContent("untrusted-private-marker");
  expect(
    screen.getByRole("link", { name: "Sign in with Keycloak" }),
  ).toHaveAttribute("href", "/api/auth/login");
  expect(container.querySelectorAll('a[href*="untrusted"]')).toHaveLength(0);
});

it.each([
  "untrusted-private-marker",
  "RETRY",
  "",
  ["retry"],
  ["retry", "untrusted-private-marker"],
])("ignores non-exact or repeated recovery query values: %j", async (auth) => {
  const { container } = render(
    await Login({ searchParams: Promise.resolve({ auth }) }),
  );
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
  expect(container).not.toHaveTextContent("untrusted-private-marker");
  expect(
    screen.getByRole("link", { name: "Sign in with Keycloak" }),
  ).toHaveAttribute("href", "/api/auth/login");
});

it("leaves registration copy and its fixed identity-provider action unchanged", () => {
  render(Register());
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
    "Your next chapter starts here.",
  );
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
  expect(
    screen.getByRole("link", { name: "Create an account with Keycloak" }),
  ).toHaveAttribute("href", "/api/auth/login?mode=register");
});
