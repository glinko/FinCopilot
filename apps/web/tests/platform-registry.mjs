// Two different real OIDC subjects and browser contexts, disposable issuer only.
export async function verifyPlatformRegistry({
  context,
  origin,
  input,
  control,
  require,
  signIn,
  session,
  api,
  stage,
}) {
  const { page } = await signIn(await context());
  stage("recipient-login");
  const { page: other } = await signIn(
    await context(),
    "first-admin",
    input.recipient_password,
  );
  require((await session(page)).user.id !== (await session(other)).user.id);
  const button = (target, name) =>
    target.getByRole("button", { name, exact: true });
  const click = (name) => button(page, name).click();
  const detail = (status) =>
    page
      .locator(".org-line span")
      .filter({ hasText: new RegExp("^" + status + " · revision ") })
      .waitFor();
  const url = origin + "/platform";
  const empty = (p) =>
    p.getByText("No pending invitations.", { exact: true }).waitFor();
  const noRegistry = async (p) => {
    await empty(p);
    require(
      (await p
        .getByRole("heading", { name: "Registry", exact: true })
        .count()) === 0,
    );
    require((await button(p, "Create draft").count()) === 0);
  };
  const checkLayout = async (p) => {
    require(
      await p
        .getByRole("main")
        .evaluate(
          (main) =>
            document.documentElement.scrollWidth <= innerWidth &&
            main.querySelectorAll("h1").length === 1 &&
            [...main.querySelectorAll("input,select")].every(
              (field) =>
                field.labels?.length && field.labels[0].innerText.trim(),
            ) &&
            [...main.querySelectorAll("button")].every(
              (button) =>
                (button.innerText.trim() ||
                  button.getAttribute("aria-label")?.trim()) &&
                button.getBoundingClientRect().height >= 44,
            ),
        ),
    );
  };
  await other.setViewportSize({ width: 375, height: 812 });
  stage("unprivileged");
  await page.goto(url);
  await noRegistry(page);
  stage("operator-enrollment");
  control("registry_enroll");
  await page.reload();
  stage("create");
  await page.getByLabel("Display name").fill("Estuary");
  await page.locator("[name=slug]").fill("estuary-test");
  await checkLayout(page);
  stage("keyboard-create");
  await page.keyboard.press("Tab");
  require(
    await button(page, "Create draft").evaluate(
      (button) =>
        button === document.activeElement &&
        getComputedStyle(button).outlineStyle !== "none",
    ),
  );
  await page.keyboard.press("Enter");
  await detail("draft");
  require(
    await page
      .getByRole("heading", { name: "Estuary", exact: true })
      .evaluate((h) => h === document.activeElement),
  );
  const confirm = async (target, name) => {
    target.once("dialog", async (d) => {
      if (d.type() === "confirm" && d.message().includes("Estuary"))
        await d.accept();
      else await d.dismiss();
    });
    await button(target, name).click();
  };
  const invite = async () => {
    await page.locator("[name=subject]").fill(input.recipient);
    await confirm(page, "Invite for 24 hours");
    await button(page, "Revoke invitation").waitFor();
    await other.goto(url);
    await button(other, "Accept invitation").waitFor();
  };
  stage("issue");
  await invite();
  stage("mobile-recipient");
  await checkLayout(other);
  stage("revoke");
  await click("Revoke invitation");
  await button(page, "Invite for 24 hours").waitFor();
  await other.reload();
  await noRegistry(other);
  stage("reissue");
  await invite();
  stage("accept");
  await confirm(other, "Accept invitation");
  await noRegistry(other);
  await other
    .getByRole("status")
    .filter({ hasText: "Estuary · active" })
    .waitFor();
  const current = await session(other);
  require(!current.active_tenant);
  require(
    (
      await api(other, "/api/v1/workspaces", {
        headers: { "X-Session-Generation": current.session_generation },
      })
    ).status === 404,
  );
  stage("save-filter");
  await page.reload();
  await page.locator("[name=q]").fill("estuary-test");
  await page.locator("[name=status]").selectOption("active");
  await click("Apply filters");
  await page.getByText(/Showing 1 organization/).waitFor();
  await page.getByLabel("Personal filter name").fill("Estuaries");
  await click("Save applied filters");
  await button(page, "Estuaries").waitFor();
  stage("pin");
  await click("Pin Estuary");
  await button(page, "Estuary").waitFor();
  await page.reload();
  await click("Estuaries");
  await page.getByText(/Showing 1 organization/).waitFor();
  stage("mobile-registry");
  await page.setViewportSize({ width: 375, height: 812 });
  await checkLayout(page);
  require((await page.locator("[name=q]").inputValue()) === "estuary-test");
  await click("Estuary");
  await detail("active");
  await checkLayout(page);
  await page.getByText("Administrator assigned", { exact: true }).waitFor();
  stage("statistics");
  await page.getByText(/A separate statistics grant/).waitFor();
  control("registry_statistics");
  await page.reload();
  await click("Estuary");
  await page.getByRole("heading", { name: "Customer growth" }).waitFor();
  await page.getByRole("meter", { name: "Personal", exact: true }).waitFor();
  await page.getByText("10 of 10 · 100.0%", { exact: true }).first().waitFor();
  await checkLayout(page);
  for (const [action, status] of [
    ["suspend", "suspended"],
    ["archive", "archived"],
    ["reactivate", "active"],
  ]) {
    stage(action);
    await page.locator("[name=action]").selectOption(action);
    await page
      .locator("[name=reason]")
      .selectOption(action === "reactivate" ? "recovery" : "maintenance");
    await confirm(page, "Review change");
    await detail(status);
  }
  await page.getByText(/A separate statistics grant/).waitFor();
  require(
    (await page.getByRole("heading", { name: "Customer growth" }).count()) ===
      0,
  );
  stage("stale-pin");
  await click("Back to registry");
  await button(page, "Pin Estuary").waitFor();
  require((await button(page, "Estuary").count()) === 0);
  stage("registry-revocation");
  control("management_revoke");
  await page.reload();
  await noRegistry(page);
  require((await button(page, "Estuaries").count()) === 0);
}
