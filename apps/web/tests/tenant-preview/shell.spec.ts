import { test, expect, type Page } from "@playwright/test";
const A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
async function choose(page: Page, id = A) {
  await expect(page.getByLabel("Organization", { exact: true })).toBeEnabled();
  await page.getByLabel("Organization", { exact: true }).selectOption(id);
  await expect(page.locator(".tenant-theme")).toHaveAttribute(
    "style",
    /--blue/,
  );
}
test.beforeEach(async ({ context, request, baseURL }) => {
  await request.post("/api/v1/_fixture", { data: {} });
  await context.route("**/*", async (route) => {
    if (new URL(route.request().url()).origin !== baseURL) {
      await route.abort();
      throw new Error("Unexpected outbound request in synthetic preview");
    }
    await route.continue();
  });
});
test.afterEach(async ({ request }) => {
  expect((await (await request.get("/api/v1/_fixture")).json()).forbidden).toBe(
    0,
  );
});
test("all fourteen routes and unavailable features retain the shell", async ({
  page,
}) => {
  for (const path of [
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
  ]) {
    expect((await page.goto(path))?.status(), path).toBe(200);
    if (!["/", "/login", "/register"].includes(path)) await choose(page);
    await expect(page.locator("h1")).toBeVisible();
    if (path === "/onboarding") {
      await expect(
        page.getByRole("heading", { name: "Create a workspace" }),
      ).toBeVisible();
      await expect(page.getByLabel("Workspace name")).toBeVisible();
    }
    if (path === "/settings/workspace")
      await expect(
        page.getByRole("heading", { name: "No workspace yet" }),
      ).toBeVisible();
  }
  await page.goto("/future");
  await choose(page);
  await expect(
    page.getByText("Not available yet", { exact: true }),
  ).toBeVisible();
  expect(
    await page.evaluate(() => [localStorage.length, sessionStorage.length]),
  ).toEqual([0, 0]);
});
test("two themes, responsive navigation and keyboard access", async ({
  page,
}) => {
  for (const width of [1440, 390, 320]) {
    await page.setViewportSize({ width, height: 950 });
    await page.goto("/today");
    await choose(page, B);
    await expect(page.locator(".tenant-theme")).toHaveCSS(
      "background-color",
      "rgb(255, 247, 237)",
    );
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      String(width),
    ).toBe(true);
    if (width < 800) {
      await page.getByRole("button", { name: "Open navigation" }).click();
      const nav = page.getByRole("navigation", { name: "Mobile navigation" });
      await expect(nav.getByRole("link")).toHaveCount(8);
      await nav.getByRole("link", { name: "Accounts", exact: true }).click();
      await expect(
        page.getByRole("heading", { name: "No accounts are connected" }),
      ).toBeVisible();
    }
    await page.screenshot({
      path: `../../artifacts/frontend/tenant-${width}.png`,
      fullPage: true,
    });
  }
  await page.setViewportSize({ width: 1440, height: 950 });
  await page.goto("/today");
  await expect(page.getByLabel("Organization", { exact: true })).toBeEnabled();
  await page.keyboard.press("Tab");
  const skip = page.getByRole("link", { name: "Skip to content" });
  await expect(skip).toBeFocused();
  expect(await skip.evaluate((e) => getComputedStyle(e).outlineStyle)).not.toBe(
    "none",
  );
  await page.keyboard.press("Enter");
  await expect(page.locator("main")).toBeFocused();
  await choose(page);
  await expect(page.locator(".tenant-theme")).toHaveCSS(
    "background-color",
    "rgb(246, 248, 251)",
  );
  await page.goto("/settings/privacy");
  await choose(page);
  await expect(page.getByLabel("Optional data sharing")).toBeDisabled();
  await expect(page.getByLabel("Financial data for AI")).toBeDisabled();
});
test("malicious and denied metadata clears theme and recovers without private details", async ({
  page,
  request,
}) => {
  await page.goto("/today");
  await choose(page, B);
  for (const data of [{ malicious: true }, { denied: true }]) {
    await request.post("/api/v1/_fixture", { data });
    await page.getByLabel("Organization", { exact: true }).selectOption(A);
    await expect(
      page.getByRole("heading", { name: "Organization unavailable" }),
    ).toBeVisible();
    await expect(page.locator(".tenant-theme")).not.toHaveAttribute(
      "style",
      /--blue/,
    );
    await expect(page.getByText(/private-canary|evil.invalid/)).toHaveCount(0);
    await request.post("/api/v1/_fixture", { data: {} });
    await page.getByRole("button", { name: "Retry organizations" }).click();
    await choose(page, B);
  }
});
test("late settings cannot restore the old organization after focus revalidation", async ({
  page,
  request,
}) => {
  await page.goto("/today");
  await choose(page, B);
  await request.post("/api/v1/_fixture", { data: { delay: 1200 } });
  const started = page.waitForRequest((r) =>
    r.url().endsWith(`/${A}/settings`),
  );
  await page.getByLabel("Organization", { exact: true }).selectOption(A);
  await started;
  await request.post("/api/v1/_fixture", { data: {} });
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await choose(page, B);
  await page.waitForTimeout(1400);
  await expect(page.locator(".tenant-theme")).toHaveCSS(
    "background-color",
    "rgb(255, 247, 237)",
  );
  await request.post("/api/v1/_fixture", { data: { empty: true } });
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await expect(
    page.getByRole("heading", { name: "No organization access yet" }),
  ).toBeVisible();
  await expect(page.locator(".tenant-theme")).not.toHaveAttribute(
    "style",
    /--blue/,
  );
});
test("other tabs clear on switch and failed sign-out still removes old scope", async ({
  page,
  context,
}) => {
  await page.goto("/today");
  await choose(page);
  const other = await context.newPage();
  await other.goto("/today");
  await choose(other, B);
  await expect(page.locator(".tenant-theme")).not.toHaveAttribute(
    "style",
    /--blue/,
  );
  await other.getByRole("button", { name: "Sign out", exact: true }).click();
  await expect(
    other.getByRole("alert").filter({ hasText: "Sign-out unavailable" }),
  ).toHaveText("Sign-out unavailable. Try again.");
  await expect(other.locator(".tenant-theme")).not.toHaveAttribute(
    "style",
    /--blue/,
  );
  await other.close();
});

test("history, actor change and expired session never restore prior tenant content", async ({
  page,
  request,
}) => {
  await page.goto("/today");
  await choose(page, B);
  await page
    .getByRole("navigation", { name: "Main navigation", exact: true })
    .getByRole("link", { name: "Future", exact: true })
    .click();
  await expect(page).toHaveURL(/\/future$/);
  await page.goBack();
  await expect(page).toHaveURL(/\/today$/);
  // A BFCache/pageshow recheck may require explicit re-selection.
  if (
    await page
      .getByRole("heading", { name: "Choose an organization", exact: true })
      .isVisible()
  )
    await choose(page, B);
  await request.post("/api/v1/_fixture", {
    data: { actor: "22222222-2222-4222-8222-222222222222" },
  });
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await expect(
    page.getByRole("heading", { name: "Choose an organization", exact: true }),
  ).toBeVisible();
  await expect(page.locator(".tenant-theme")).not.toHaveAttribute(
    "style",
    /--blue/,
  );
  await choose(page);
  await request.post("/api/v1/_fixture", { data: { expired: true } });
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await expect(page).toHaveURL(/\/login$/);
  await expect(page.getByLabel("Organization", { exact: true })).toHaveCount(0);
  expect(
    await page.evaluate(() => [localStorage.length, sessionStorage.length]),
  ).toEqual([0, 0]);
});
