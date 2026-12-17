// Reuse the newly active first administrator. No financial workspace is required.
export async function verifyOrganizationOverview(page, origin, require, stage) {
  const heading = (name) => page.getByRole("heading", { name, exact: true });
  const fits = async () =>
    require(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth + 1,
      ),
    );
  stage("organization-overview");
  await page.setViewportSize({ width: 1366, height: 900 });
  const admin = page.getByRole("link", {
    name: "Administrator dashboard",
    exact: true,
  });
  await admin.press("Enter");
  for (const label of [
    "Participants",
    "Invitations",
    "Organization settings",
    "Administrative activity",
  ])
    await heading(label).waitFor();
  await page.getByRole("link", { name: "Manage participants" }).waitFor();
  require((await admin.getAttribute("aria-current")) === "page");
  for (const width of [1366, 768, 683, 390, 320]) {
    stage("organization-layout-" + width);
    await page.setViewportSize({ width, height: 812 });
    await fits();
  }
  stage("organization-stats-denied");
  await page.goto(origin + "/staff/statistics/");
  await page
    .getByText(/This tool is unavailable for your current access/)
    .waitFor();
  require((await heading("Statistical overview").count()) === 0);
  for (const [kind, name] of [
    ["accounts", "Account review"],
    ["transactions", "Transaction analysis"],
  ]) {
    stage("organization-" + kind);
    await page.goto(origin + "/staff/" + kind + "/");
    await heading(name).waitFor();
    await page.locator("input[name=start]").fill("2026-10-01");
    await page.locator("input[name=end]").fill("2026-11-01");
    const response = page.waitForResponse(
      (r) =>
        r.url().endsWith("/staff-analysis/" + kind + "/query") &&
        r.request().method() === "POST",
    );
    await page.getByRole("button", { name: "Search " + kind }).press("Enter");
    require((await response).status() === 200);
    await page
      .getByText(/No matching records in the authorized selection/)
      .waitFor();
    await fits();
  }
  await page.setViewportSize({ width: 375, height: 812 });
}
