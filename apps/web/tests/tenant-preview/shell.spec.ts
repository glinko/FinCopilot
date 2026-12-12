import { test, expect, type Page } from "@playwright/test";
const A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";

for (const busy of ["session", "organization"])
  test(`temporary ${busy}503 preserves mobile organization and draft during focus verification`, async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/settings");
    await choose(page);
    const draft = page.getByLabel("Preferred presentation");
    await draft.selectOption("CLASSIC");
    const element = await draft.elementHandle();
    let failures = busy === "session" ? 2 : 1;
    const route =
      busy === "session" ? "**/api/auth/session" : "**/api/v1/tenants?*";
    await page.route(route, async (request) => {
      if (failures > 0) {
        failures--;
        await request.fulfill({
          status: 503,
          contentType: "application/json",
          body: "{}",
        });
      } else await request.continue();
    });
    await page.evaluate(() => window.dispatchEvent(new Event("focus")));
    await expect.poll(() => failures).toBe(0);
    await page.waitForTimeout(700);
    await expect(draft).toHaveValue("CLASSIC");
    expect(await element!.evaluate((node) => node.isConnected)).toBe(true);
    await expect(
      page.getByRole("heading", {
        name: "Organization unavailable",
        exact: true,
      }),
    ).toHaveCount(0);
    await expect(
      page.getByRole("heading", {
        name: "Verifying your session",
        exact: true,
      }),
    ).toHaveCount(0);
    await expect(page.locator(".tenant-theme")).toHaveAttribute(
      "style",
      /--blue/,
    );
  });

test("principal presentation settings preserve responsive drafts and server choice", async ({
  page,
}) => {
  await page.goto("/settings");
  await choose(page);
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 800 });
    await expect(page.getByLabel("Preferred presentation")).toBeVisible();
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth + 1,
      ),
    ).toBe(true);
  }
  await page.getByLabel("Preferred presentation").selectOption("CLASSIC");
  await page.evaluate(() =>
    window.dispatchEvent(new Event("fincopilot-session-verified")),
  );
  await expect(page.getByLabel("Preferred presentation")).toHaveValue(
    "CLASSIC",
  );
  await page
    .getByRole("button", { name: "Save presentation", exact: true })
    .click();
  await expect(
    page.getByText("Presentation preference saved.", { exact: true }),
  ).toBeVisible();
  await choose(page, B);
  await expect(page.getByLabel("Preferred presentation")).toHaveValue(
    "CLASSIC",
  );
  await page.reload();
  await expect(page.getByLabel("Preferred presentation")).toHaveValue(
    "CLASSIC",
  );
});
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
  const state = await (await request.get("/api/v1/_fixture")).json();
  expect(state.forbidden, JSON.stringify(state.unexpected)).toBe(0);
});
test("current routes and unavailable features retain the shell", async ({
  page,
}) => {
  for (const path of [
    "/",
    "/today",
    "/understand",
    "/future",
    "/transactions",
    "/review",
    "/journey",
    "/ask-ai",
    "/accounts",
    "/connections",
    "/business-shares",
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
    if (["/journey", "/ask-ai"].includes(path))
      await expect(
        page.getByText("Not available yet", { exact: true }),
      ).toBeVisible();
    if (path === "/onboarding") {
      await expect(
        page.getByRole("heading", { name: "Choose your workspace" }),
      ).toBeVisible();
      await page.getByLabel("Financial context").selectOption("both");
      await expect(page.getByLabel("Personal workspace name")).toBeVisible();
      await expect(page.getByLabel("Business workspace name")).toBeVisible();
    }
    if (path === "/settings/workspace")
      await expect(
        page.getByRole("heading", { name: "No workspace yet" }),
      ).toBeVisible();
    if (path === "/settings/privacy") {
      await expect(
        page.getByText(
          "No human review agreement is recorded for you in this organization. Membership does not create one.",
          { exact: true },
        ),
      ).toBeVisible();
      await expect(
        page.getByRole("button", { name: "Withdraw human review permission" }),
      ).toHaveCount(0);
    }
  }
  await page.goto("/future");
  await choose(page);
  await expect(
    page.getByRole("heading", {
      name: "No Owner planning context",
      exact: true,
    }),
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
      await expect(nav.getByRole("link")).toHaveCount(10);
      await nav.getByRole("link", { name: "Accounts", exact: true }).click();
      await expect(
        page.getByRole("heading", { name: "Authorized accounts" }),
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
  await expect(
    page.getByRole("heading", { name: "Scoped permissions", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("No scoped permissions", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Revoke permission" }),
  ).toHaveCount(0);
  await expect(page.getByLabel("Financial data for AI")).toBeDisabled();
  await expect(
    page.getByRole("region", { name: "Data and access", exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText(
      "No human review agreement is recorded for you in this organization. Membership does not create one.",
      { exact: true },
    ),
  ).toBeVisible();
  await expect(
    page.getByText("No synthetic source review rights are recorded.", {
      exact: true,
    }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Withdraw human review permission" }),
  ).toHaveCount(0);
});
test("synthetic catalog and empty financial states stay tenant scoped", async ({
  page,
}) => {
  await page.goto("/today");
  await choose(page, A);
  await expect(
    page.getByRole("heading", { name: "Your demo activity" }),
  ).toBeVisible();
  await expect(page.getByLabel("Demo persona").locator("option")).toHaveCount(
    6,
  );
  await expect(
    page.getByText("No synthetic records in this workspace yet."),
  ).toBeVisible();
  await choose(page, B);
  await expect(
    page.getByRole("heading", { name: "Your demo activity" }),
  ).toBeVisible();
  await expect(
    page.getByText("No synthetic records in this workspace yet."),
  ).toBeVisible();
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
  await request.patch("/api/v1/_fixture", { data: { delay: 1200 } });
  const started = page.waitForRequest((r) =>
    r.url().endsWith(`/${A}/settings`),
  );
  await page.getByLabel("Organization", { exact: true }).selectOption(A);
  await started;
  await request.patch("/api/v1/_fixture", { data: { delay: 0 } });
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
  await expect(page.locator(".tenant-theme[style*='--blue']")).toHaveCount(0);
  await other.getByRole("button", { name: "Sign out", exact: true }).click();
  await expect(
    other.getByRole("heading", { name: "Verifying your session" }),
  ).toBeVisible();
  await expect(other.locator(".tenant-theme[style*='--blue']")).toHaveCount(0);
  await other.close();
});

test("product polling and tab return retain the draft, scope DOM and scroll", async ({
  page,
  context,
}) => {
  test.setTimeout(60000);
  await page.setViewportSize({ width: 1280, height: 360 });
  await page.goto("/onboarding");
  await choose(page);
  await page.getByLabel("Financial context").selectOption("both");
  await page
    .getByLabel("Personal workspace name")
    .fill("Unsaved personal workspace");
  const draft = page.getByLabel("Business workspace name");
  await draft.fill("Unsaved business workspace");
  const input = await draft.elementHandle();
  const theme = await page.locator(".tenant-theme").elementHandle();
  await page.evaluate(() =>
    window.scrollTo(0, document.documentElement.scrollHeight),
  );
  const y = await page.evaluate(() => scrollY);
  expect(y).toBeGreaterThan(100);
  let checks = 0;
  page.on("response", (r) => {
    if (r.url().endsWith("/api/auth/session") && r.ok()) checks++;
  });
  // Real interval time: two complete 15s rounds, not an accelerated fake clock.
  await page.waitForTimeout(32000);
  expect(checks).toBeGreaterThanOrEqual(2);
  expect(await input!.evaluate((e) => e.isConnected)).toBe(true);
  expect(await theme!.evaluate((e) => e.isConnected)).toBe(true);
  await expect(draft).toHaveValue("Unsaved business workspace");
  await expect(page.getByLabel("Financial context")).toHaveValue("both");
  await expect(page.getByLabel("Personal workspace name")).toHaveValue(
    "Unsaved personal workspace",
  );
  expect(
    Math.abs((await page.evaluate(() => scrollY)) - y),
  ).toBeLessThanOrEqual(2);
  const other = await context.newPage();
  await other.goto("/login");
  await other.bringToFront();
  const verified = page.waitForResponse(
    (r) => r.url().endsWith("/api/auth/session") && r.ok(),
  );
  await page.bringToFront();
  await page.evaluate(() => {
    window.dispatchEvent(new Event("focus"));
    document.dispatchEvent(new Event("visibilitychange"));
  });
  await verified;
  await expect(draft).toHaveValue("Unsaved business workspace");
  expect(await input!.evaluate((e) => e.isConnected)).toBe(true);
  expect(
    Math.abs((await page.evaluate(() => scrollY)) - y),
  ).toBeLessThanOrEqual(2);
  await other.close();
});

test("roadmap tab return retains expanded phase/task, filters, draft and scroll", async ({
  page,
  context,
}) => {
  await page.setViewportSize({ width: 1280, height: 600 });
  await page.goto("/roadmap/");
  const task = page.getByRole("button", {
    name: /P0-07 Synthetic financial model/,
  });
  await task.click();
  await expect(task).toHaveAttribute("aria-expanded", "true");
  await page
    .getByRole("combobox", { name: "Author", exact: true })
    .selectOption("me");
  const draft = page.getByRole("textbox", { name: "Your note", exact: true });
  await draft.fill("Preserve my roadmap feedback");
  const input = await draft.elementHandle();
  await page.evaluate(() =>
    window.scrollTo(0, document.documentElement.scrollHeight),
  );
  const y = await page.evaluate(() => scrollY);
  expect(y).toBeGreaterThan(500);
  const other = await context.newPage();
  await other.goto("/login");
  await other.bringToFront();
  const refreshed = page.waitForResponse(
    (r) =>
      r.url().includes("/portal/projects/synthetic-project/progress") && r.ok(),
  );
  await page.bringToFront();
  await page.evaluate(() => {
    window.dispatchEvent(new Event("focus"));
    document.dispatchEvent(new Event("visibilitychange"));
  });
  await refreshed;
  expect(await input!.evaluate((e) => e.isConnected)).toBe(true);
  await expect(draft).toHaveValue("Preserve my roadmap feedback");
  await expect(task).toHaveAttribute("aria-expanded", "true");
  await expect(
    page.getByRole("button", { name: /00 Synthetic phase 0/ }),
  ).toHaveAttribute("aria-expanded", "true");
  await expect(
    page.getByRole("combobox", { name: "Author", exact: true }),
  ).toHaveValue("me");
  expect(
    Math.abs((await page.evaluate(() => scrollY)) - y),
  ).toBeLessThanOrEqual(2);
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
