import { test, expect } from "@playwright/test";

test("local disconnect retains history and verified repair does not invent coverage", async ({
  page,
  request,
}) => {
  await request.post("/api/v1/_fixture", {
    data: { connector: true, lifecycle: true },
  });
  await page.goto("/accounts");
  await page
    .getByRole("combobox", { name: "Organization", exact: true })
    .selectOption("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa");
  const card = page.getByRole("article", { name: "Connection 1", exact: true });
  await expect(card.getByText(/History coverage: unknown/)).toBeVisible();
  await card.getByRole("button", { name: "Check provider status" }).click();
  await expect(card.getByText(/Provider connectivity: active/)).toBeVisible();
  await card.getByRole("button", { name: "Disconnect in this app" }).click();
  await expect(card.getByText(/Application acquisition: paused/)).toBeVisible();
  await expect(
    card.getByText(
      /History is retained; upstream authorization is unconfirmed/,
    ),
  ).toBeVisible();
  await card.getByRole("checkbox").check();
  await card
    .getByRole("button", { name: "Repair connection", exact: true })
    .click();
  await card.getByRole("button", { name: "Verify Mock repair" }).click();
  await expect(card.getByText(/Repair verified by the server/)).toBeVisible();
  await expect(card.getByText(/History coverage: unknown/)).toBeVisible();
  await expect(card.getByText(/Provider connectivity: syncing/)).toBeVisible();
  expect(
    await page.evaluate(() => [localStorage.length, sessionStorage.length]),
  ).toEqual([0, 0]);
  expect((await (await request.get("/api/v1/_fixture")).json()).forbidden).toBe(
    0,
  );
});
