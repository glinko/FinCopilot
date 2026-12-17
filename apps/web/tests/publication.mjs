// Disposable OIDC registry scenario. The recipient is the actual tenant
// administrator. Only the independently provisioned publisher may edit.
export async function verifyPublication({
  page,
  other,
  origin,
  control,
  require,
  session,
  api,
  stage,
  tenant,
}) {
  const publisher = await page.context().newPage();
  const target = origin + "/publication/#" + tenant;
  const publicEntry = () => api(other, "/api/v1/public/tenants/estuary-test");
  const button = (name) => publisher.getByRole("button", { name, exact: true });
  const field = (name) => publisher.getByLabel(name, { exact: true });
  const message = (text) =>
    publisher.getByRole("status").filter({ hasText: text }).waitFor();
  const denied = async () => {
    await publisher
      .getByRole("alert")
      .filter({ hasText: "publication grant" })
      .waitFor();
    require((await field("Display name").count()) === 0);
  };
  const approved = async (name, revision) => {
    publisher.once("dialog", async (dialog) => {
      if (dialog.type() === "confirm" && dialog.message().includes(tenant))
        await dialog.accept();
      else await dialog.dismiss();
    });
    await button(name).click();
    await message("Published revision " + revision + ".");
  };
  const verifyEntry = async (revision, name, mode) => {
    const { status, data } = await publicEntry();
    require(
      status === 200 &&
        data.display_name === name &&
        data.revision === revision &&
        data.enrollment_mode === mode &&
        data.methods.length === 1 &&
        data.methods[0].method === "username_password",
    );
    require(
      ![
        "proof",
        "history",
        "documents",
        "capabilities",
        "draft",
        "ceiling",
        "tenant_id",
      ].some((key) => key in data),
    );
  };
  const checkLayout = async () =>
    require(
      await publisher
        .locator("main")
        .evaluate(
          (main) =>
            document.documentElement.scrollWidth <= innerWidth &&
            [...main.querySelectorAll("input,select")].every((x) =>
              x.labels?.[0]?.innerText.trim(),
            ) &&
            [...main.querySelectorAll("button")].every(
              (x) => x.getBoundingClientRect().height >= 44,
            ),
        ),
    );
  try {
    stage("publication-denied");
    await publisher.goto(target);
    await denied();
    control("registry_publication");
    const recipient = await session(other);
    const unauthorized = await api(
      other,
      "/api/v1/platform-management/tenants/" + tenant + "/configuration",
      { headers: { "X-Session-Generation": recipient.session_generation } },
    );
    require(unauthorized.status === 404);
    await publisher.reload();
    stage("publication-editor");
    await field("Display name").fill("Estuary East");
    stage("publication-focus");
    await publisher.keyboard.press("Tab");
    require(
      await field("Accent color").evaluate(
        (x) =>
          document.activeElement === x &&
          getComputedStyle(x).outlineStyle !== "none",
      ),
    );
    stage("publication-registration");
    await field("Customer registration").check();
    stage("publication-analytics");
    await field("Dashboard analytics").check();
    stage("publication-policy");
    await publisher
      .getByRole("combobox", { name: "Registration policy" })
      .selectOption("approval_required");
    stage("publication-reason");
    await publisher
      .getByRole("combobox", { name: "Reason for change" })
      .selectOption("policy");
    stage("publication-documents");
    await publisher
      .getByText("Registration agreements", { exact: true })
      .click();
    stage("publication-terms");
    await publisher
      .getByRole("heading", { name: "Terms · Version 2" })
      .waitFor();
    stage("publication-layout");
    await checkLayout();
    stage("publication-preview");
    await button("Validate and preview").click();
    await message("Preview validated.");
    await publisher
      .getByRole("region", { name: "Private preview" })
      .getByRole("heading", { name: "Estuary East" })
      .waitFor();
    require((await publicEntry()).status === 404);
    await button("Save draft").click();
    await message("Draft saved.");
    require((await publicEntry()).status === 404);
    stage("publication-first");
    await approved("Publish draft", 1);
    await verifyEntry(1, "Estuary East", "approval_required");
    await publisher.setViewportSize({ width: 375, height: 812 });
    stage("publication-update");
    await field("Display name").fill("Estuary West");
    await publisher
      .getByRole("combobox", { name: "Registration policy" })
      .selectOption("invite_only");
    require(await button("Publish draft").isDisabled());
    await button("Save draft").click();
    await message("Draft saved.");
    await verifyEntry(1, "Estuary East", "approval_required");
    await approved("Publish draft", 2);
    await verifyEntry(2, "Estuary West", "invite_only");
    await checkLayout();
    stage("publication-restore");
    await approved("Restore revision 1", 3);
    await verifyEntry(3, "Estuary East", "approval_required");
    await checkLayout();
    stage("publication-revoked");
    control("registry_publication_revoke");
    await publisher.reload();
    await denied();
    await verifyEntry(3, "Estuary East", "approval_required");
  } finally {
    await publisher.close();
  }
}
