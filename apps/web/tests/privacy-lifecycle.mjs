// Called by the existing isolated native Keycloak harness. No synthetic IdP or
// preinstalled action proof: the browser submits real hosted reauthentication.
export async function verifyPrivacyLifecycle({
  page,
  origin,
  password,
  workspace,
  require,
  stage,
}) {
  stage("P1-21 hosted privacy source selection");
  await page.goto(origin + "/settings/privacy");
  const panel = page.getByRole("region", { name: "Privacy data lifecycle" });
  await panel
    .getByRole("button", { name: "Refresh privacy requests", exact: true })
    .waitFor();
  await panel
    .getByLabel("Source workspace", { exact: true })
    .selectOption(workspace);
  await panel.getByLabel("Action", { exact: true }).selectOption("export");
  await panel.getByRole("checkbox").check();
  const authorization = page.waitForRequest(
    (request) =>
      request.url().includes("/protocol/openid-connect/auth?") &&
      request.isNavigationRequest(),
  );
  await panel
    .getByRole("button", {
      name: "Reauthenticate for selected action",
      exact: true,
    })
    .click();
  const target = new URL((await authorization).url());
  require(
    target.searchParams.get("prompt") === "login" &&
      target.searchParams.get("max_age") === "0",
  );
  require(target.searchParams.get("code_challenge_method") === "S256");
  stage("P1-21 real hosted forced password reauthentication");
  await page.locator("#password").waitFor();
  if (await page.locator("#username").count())
    await page.locator("#username").fill("demo");
  await page.locator("#password").fill(password);
  await page.locator("#kc-login").click();
  await page.waitForURL(origin + "/settings/privacy", { timeout: 15000 });
  stage("P1-21 real signed auth_time proof and one-use request");
  await page
    .getByRole("button", { name: "Create export request", exact: true })
    .click();
  const request = panel.getByRole("listitem", { name: "Privacy request" });
  await request.first().waitFor();
  require((await request.count()) === 1);
  require((await request.first().innerText()).includes(workspace));
  require(
    (await page
      .getByRole("button", { name: "Create export request", exact: true })
      .count()) === 0,
  );
  require(
    (await page
      .getByRole("button", { name: "Download private export", exact: true })
      .count()) === 0,
  );
  stage("P1-21 privacy mobile layout");
  await page.setViewportSize({ width: 390, height: 844 });
  require(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await page.setViewportSize({ width: 1440, height: 950 });
}
