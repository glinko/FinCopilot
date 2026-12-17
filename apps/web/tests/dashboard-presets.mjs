// First administrator of the freshly provisioned empty organization.
export async function verifyDashboardPresets({
  other: page,
  origin,
  tenant,
  choose,
  require,
  stage,
}) {
  stage("preset-select");
  await page.goto(origin + "/dashboard-presets/");
  await choose(page, tenant);
  const button = (name) => page.getByRole("button", { name, exact: true });
  const select = (name) => page.getByRole("combobox", { name });
  const message = (text) => page.getByText(text, { exact: true }).waitFor();
  async function publish(name, revision) {
    page.once("dialog", async (dialog) => {
      if (dialog.type() === "confirm" && dialog.message().includes(tenant))
        await dialog.accept();
      else await dialog.dismiss();
    });
    await button(name).click();
    await message("Published revision " + revision + ".");
  }
  stage("preset-preview");
  await select("Template").selectOption("cash_focus");
  await select("Density").selectOption("compact");
  await button("Validate and preview").press("Enter");
  await message("Preview validated.");
  await page.getByRole("region", { name: "Synthetic preview" }).waitFor();
  require(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  );
  stage("preset-publish");
  await button("Save draft").click();
  await message("Draft saved.");
  await publish("Publish draft", 1);
  await select("Template").selectOption("review_focus");
  await button("Save draft").click();
  await message("Draft saved.");
  await publish("Publish draft", 2);
  stage("preset-restore");
  await publish("Restore revision 1", 3);
  await page.reload();
  require((await select("Template").inputValue()) === "cash_focus");
  require((await select("Density").inputValue()) === "compact");
  stage("preset-navigation");
  await page.setViewportSize({ width: 1366, height: 900 });
  const group = page.getByRole("button", { name: /Tenant Administrator/ });
  await group.waitFor();
  if ((await group.getAttribute("aria-expanded")) === "true") {
    await group.press("Enter");
    await page
      .locator('.role-navigation button[aria-expanded="false"]:visible')
      .filter({ hasText: "Tenant Administrator" })
      .waitFor();
  }
  await page.reload();
  require((await group.getAttribute("aria-expanded")) === "false");
  await group.press("Space");
  await page
    .getByRole("link", { name: "Dashboard presets", exact: true })
    .waitFor();
  await page.setViewportSize({ width: 375, height: 812 });
}
