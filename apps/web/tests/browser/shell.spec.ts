import { test, expect } from "@playwright/test";

const routes = [
  "/",
  "/today",
  "/understand",
  "/future",
  "/review",
  "/journey",
  "/ask-ai",
  "/accounts",
  "/settings",
  "/settings/workspace",
  "/settings/privacy",
  "/login",
  "/register",
  "/onboarding",
];
test("all route shells load and preserve explicit unavailable states", async ({
  page,
}) => {
  for (const route of routes) {
    const response = await page.goto(route);
    expect(response?.status(), route).toBe(200);
    if (!["/", "/login", "/register"].includes(route))
      await expect(
        page.getByRole("button", { name: "Sign out", exact: true }),
      ).toBeVisible();
    await expect(page.locator("h1")).toBeVisible();
  }
  await page.goto("/future");
  await expect(
    page.getByText("Not available yet", { exact: true }),
  ).toBeVisible();
  await page.goto("/login");
  await expect(
    page.getByRole("link", { name: "Sign in with Keycloak" }),
  ).toHaveAttribute("href", "/api/auth/login");
  expect(await page.evaluate(() => Object.keys(localStorage))).toEqual([]);
});

test("desktop and mobile layouts do not overflow and navigation works", async ({
  page,
}) => {
  for (const width of [1440, 390, 320]) {
    await page.setViewportSize({ width, height: 950 });
    await page.goto("/today");
    await expect(
      page.getByRole("heading", { name: "No financial activity yet" }),
    ).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= window.innerWidth,
      ),
      String(width),
    ).toBe(true);
    if (width < 800) {
      await expect(
        page.getByText("Development preview · Synthetic only", { exact: true }),
      ).toBeVisible();
      await page.getByRole("button", { name: "Open navigation" }).click();
      const nav = page.getByRole("navigation", { name: "Mobile navigation" });
      await expect(nav.getByRole("link")).toHaveCount(8);
      await nav.getByRole("link", { name: "Accounts", exact: true }).click();
      await expect(page).toHaveURL(/\/accounts$/);
      await expect(
        page.getByRole("heading", { name: "No accounts are connected" }),
      ).toBeVisible();
    }
  }
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto("/today");
  await page.screenshot({
    path: "../../artifacts/frontend/today-desktop.png",
    fullPage: true,
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({
    path: "../../artifacts/frontend/today-mobile.png",
    fullPage: true,
  });
});

test("keyboard focus, skip link and labelled settings are usable", async ({
  page,
}) => {
  await page.goto("/today");
  await expect(
    page.getByRole("button", { name: "Sign out", exact: true }),
  ).toBeVisible();
  await page.keyboard.press("Tab");
  const skip = page.getByRole("link", { name: "Skip to content" });
  await expect(skip).toBeFocused();
  const outline = await skip.evaluate(
    (element) => getComputedStyle(element).outlineStyle,
  );
  expect(outline).not.toBe("none");
  await page.keyboard.press("Enter");
  await expect(page.locator("main")).toBeFocused();
  await page.goto("/settings/privacy");
  await expect(page.getByLabel("Optional data sharing")).toBeDisabled();
  await expect(page.getByLabel("Financial data for AI")).toBeDisabled();
});

test("an API failure remains a sanitized error and retry recovers", async ({
  page,
}) => {
  let failed = true;
  const privateMessage = "private-upstream-detail-must-never-render";
  await page.route("**/api/v1/meta", (route) =>
    failed
      ? route.fulfill({
          status: 503,
          contentType: "application/json",
          body: JSON.stringify({
            error: { code: "internal_error", message: privateMessage },
          }),
        })
      : route.continue(),
  );
  await page.goto("/today");
  await expect(
    page.getByRole("alert").filter({ hasText: "couldn’t load" }),
  ).toBeVisible();
  await expect(page.getByText(privateMessage)).toHaveCount(0);
  failed = false;
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(
    page.getByRole("heading", { name: "No financial activity yet" }),
  ).toBeVisible();
});
