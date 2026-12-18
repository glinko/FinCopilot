import { verifyManagementAccessibility } from "./management-accessibility.mjs";
// Isolated real identity stack only. Do not record capabilities or user data.
export async function verifyAdministration({
  context,
  origin,
  other: admin,
  tenant,
  stage,
  signIn,
  api,
  require,
  input,
  choose,
}) {
  const button = (page, name) =>
    page.getByRole("button", { name, exact: true });
  const message = (page, name) =>
    page.getByText(name, { exact: true }).waitFor();
  const confirm = (page, text) =>
    page.once("dialog", async (dialog) => {
      if (dialog.type() === "confirm" && dialog.message().includes(text))
        await dialog.accept();
      else await dialog.dismiss();
    });
  const fits = async (page) =>
    require(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth + 1,
      ),
    );
  stage("settings-organization");
  await admin.goto(origin + "/organization/");
  await verifyManagementAccessibility(admin, "organization", require, stage);
  stage("settings-open");
  await admin
    .getByRole("link", { name: "Edit settings and view history" })
    .click();
  await message(admin, "Current revision 1");
  const name = admin.getByLabel("Display name", { exact: true });
  await name.fill("Estuary Internal");
  await admin.getByRole("combobox", { name: "Logo" }).selectOption("orbit");
  await fits(admin);
  stage("settings-update");
  confirm(admin, tenant);
  await button(admin, "Save settings").press("Enter");
  await message(admin, "Current revision 2");
  await message(admin, "Settings updated");
  require((await name.inputValue()) === "Estuary Internal");
  const publicBrand = await api(admin, "/api/v1/public/tenants/estuary-test");
  require(
    publicBrand.status === 200 &&
      publicBrand.data.revision === 3 &&
      publicBrand.data.display_name === "Estuary East",
  );
  stage("invite-open");
  await admin.goto(origin + "/organization/");
  await admin.getByRole("link", { name: "Manage invitations" }).click();
  const issue = async (subject) => {
    await admin.getByLabel("Recipient subject").fill(subject);
    await admin
      .getByRole("checkbox", { name: /I confirm this participant invitation/ })
      .check();
    await button(admin, "Invite participant").click();
    await message(admin, "Invitation issued.");
  };
  await issue(input.participant_subject);
  await fits(admin);
  stage("invite-cancel");
  confirm(admin, "Cancel invitation");
  await button(admin, "Cancel invitation").click();
  await message(admin, "Invitation canceled.");
  stage("invite-reissue");
  await issue(input.participant_subject);
  const user = await signIn(
    await context(),
    "staff-invitee",
    input.participant_password,
  );
  const member = user.page;
  try {
    stage("invite-accept");
    await member.setViewportSize({ width: 320, height: 812 });
    await member.goto(origin + "/invitations/");
    confirm(member, "Accept participant access");
    await button(member, "Accept invitation").click();
    await message(member, "Invitation accepted.");
    await fits(member);
    stage("invite-new-member");
    await member.goto(origin + "/organization/");
    // The stable registry label and the private settings name can differ.
    await choose(member, tenant, "Estuary Internal");
    stage("invite-member-access");
    require(
      (await member
        .locator(`#organization-choice option[value="${tenant}"]`)
        .textContent()) === "Estuary",
    );
    await message(
      member,
      "Only an active administrator can open this overview.",
    );
    require(
      (await member
        .getByRole("link", { name: "Manage participants" })
        .count()) === 0,
    );
    await member.goto(origin + "/invitations/");
    stage("invite-inbox-empty");
    await member.getByRole("heading", { name: "Your invitations" }).waitFor();
    await message(member, "No pending invitations for this account.");
    require((await button(member, "Accept invitation").count()) === 0);
  } catch (error) {
    await member.close();
    throw error;
  }
  stage("settings-activity");
  await admin.goto(origin + "/organization/settings/");
  await message(admin, "Invitation accepted");
  await message(admin, "Invitation canceled");
  await fits(admin);
  return member;
}
