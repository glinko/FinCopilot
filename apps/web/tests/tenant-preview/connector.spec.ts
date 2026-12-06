import { test, expect } from "@playwright/test";

test.beforeEach(async ({ context, request, baseURL }) => {
  await request.post("/api/v1/_fixture", { data: { connector: true } });
  await context.route("**/*", async (route) => {
    if (new URL(route.request().url()).origin !== baseURL) {
      await route.abort();
      throw new Error("Unexpected external call in synthetic Connector");
    }
    await route.continue();
  });
});
test.afterEach(async ({ request }) => {
  const state = await (await request.get("/api/v1/_fixture")).json();
  expect(state.forbidden, JSON.stringify(state.unexpected)).toBe(0);
});

test("explicit synthetic permission, keyboard modal, verified IDs, no durable browser storage", async ({
  page,
}) => {
  await page.goto("/accounts");
  await page
    .getByLabel("Organization", { exact: true })
    .selectOption("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa");
  const launch = page.getByRole("button", { name: "Connect demo bank" });
  await expect(launch).toBeDisabled();
  await page
    .getByLabel("I authorize this synthetic connection attempt.")
    .check();
  await launch.focus();
  await page.keyboard.press("Enter");
  const dialog = page.getByRole("dialog", { name: "Local demo bank" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByText(/Do not enter bank credentials/)).toBeVisible();
  await dialog.getByRole("button", { name: "Verify demo accounts" }).click();
  await expect(dialog).not.toBeVisible();
  await expect(
    page.getByText(/2 synthetic account identities verified/),
  ).toBeVisible();
  await page.getByRole("button", { name: "Set up verified accounts" }).click();
  const setup = page.getByRole("region", { name: "Verified account setup" });
  await expect(
    setup.getByRole("heading", { name: "Connected account 2" }),
  ).toBeVisible();
  await setup
    .getByRole("button", { name: "Edit account usage" })
    .first()
    .click();
  await setup
    .getByRole("combobox", { name: "Usage", exact: true })
    .selectOption("mixed");
  await setup.getByRole("button", { name: "Save account usage" }).click();
  await expect(setup.getByText(/Account usage saved/)).toBeVisible();
  await expect(
    setup.getByText(/Selecting a workspace grants no access/).first(),
  ).toBeVisible();
  expect(
    await page.evaluate(() => [localStorage.length, sessionStorage.length]),
  ).toEqual([0, 0]);
  expect(new URL(page.url()).search).toBe("");
});

test("Escape cancels; errors remain explicit and organization switch discards dialog", async ({
  page,
  request,
}) => {
  await page.goto("/accounts");
  await page
    .getByLabel("Organization", { exact: true })
    .selectOption("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa");
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Connect demo bank" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByText(/Connection cancelled/)).toBeVisible();
  await request.post("/api/v1/_fixture", {
    data: { connector: true, connectorError: true },
  });
  await page.reload();
  await page
    .getByLabel("Organization", { exact: true })
    .selectOption("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa");
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Connect demo bank" }).click();
  await page.getByRole("button", { name: "Verify demo accounts" }).click();
  await expect(page.getByRole("dialog").getByRole("alert")).toContainText(
    "could not be confirmed",
  );
  // Modal focus trapping requires closing the attempt before switching tenants.
  await page.getByRole("button", { name: "Cancel connection" }).click();
  await page
    .getByLabel("Organization", { exact: true })
    .selectOption("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb");
  await expect(page.getByRole("dialog")).not.toBeVisible();
  await expect(page.getByRole("checkbox")).not.toBeChecked();
});
