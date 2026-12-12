// Actual isolated OIDC, product member writers and rendered shared settings.
export async function verifyTenantMembers({
  page, origin, api, session, proofs, tenant, control, require, stage, screenshot,
}) {
  const participant = "23100000-0000-4000-8000-000000000001";
  stage("P2-31 owned synthetic participant and actual admin directory");
  control("seed_member", { member: participant });
  let current = await session(page);
  const selection = await api(page, "/api/auth/tenant", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRF-Token": current.csrf_token },
    body: JSON.stringify({ tenant_id: tenant, session_generation: current.session_generation }),
  });
  require(selection.status === 200);
  current = await session(page);
  require(current.active_tenant?.tenant_id === tenant);
  const endpoint = "/api/v1/tenants/" + tenant + "/members";
  const directory = await api(page, endpoint, { headers: proofs(current, tenant) });
  require(directory.status === 200 && directory.data.items.length === 2);
  require(directory.data.items.every(member =>
    Object.keys(member).sort().join(",") === "active,role,tenant_id,user_id,version"));
  await page.goto(origin + "/settings/organization");
  const panel = page.getByRole("region", { name: "Participants", exact: true });
  const participantRow = panel.getByRole("listitem").filter({ hasText: participant });
  await participantRow.getByRole("button", { name: "Edit participant " + participant }).waitFor();
  for (const width of [320, 390, 768, 1440]) {
    await page.setViewportSize({ width, height: 950 });
    await page.evaluate(() => document.fonts.ready);
    require(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    if (screenshot && width === 390) await panel.screenshot({ path: screenshot });
  }
  await page.setViewportSize({ width: 1440, height: 950 });
  stage("P2-31 last administrator rejection and explicit current participant edits");
  let editorLayoutChecked = false;
  async function edit(userId, role, active, expected, label) {
    stage("P2-31 " + label + " open editor");
    await panel.getByRole("button", { name: "Edit participant " + userId, exact: true }).click();
    const editor = panel.getByRole("group", { name: "Edit participant", exact: true });
    await editor.getByLabel("Role", { exact: true }).selectOption(role);
    await editor.getByLabel("Status", { exact: true }).selectOption(active ? "active" : "inactive");
    const save = editor.getByRole("button", { name: "Save membership change", exact: true });
    require(await save.isDisabled());
    if (!editorLayoutChecked) {
      stage("P2-31 " + label + " editor viewport and keyboard checks");
      for (const width of [320, 390, 768, 1440]) {
        await page.setViewportSize({ width, height: 950 });
        require(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
        if (screenshot && width === 390) {
          await panel.screenshot({ path: screenshot.replace("members-390.png", "member-editor-390.png") });
        }
      }
      const confirmation = editor.getByRole("checkbox");
      await confirmation.focus();
      await confirmation.press("Space");
      require(await confirmation.isChecked() && await save.isEnabled());
      await confirmation.press("Space");
      require(!await confirmation.isChecked() && await save.isDisabled());
      // Explicit CSS 200% reflow check, distinct from physical-device/browser zoom.
      await page.evaluate(() => { document.documentElement.style.zoom = "2"; });
      try {
        require(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
      } finally {
        await page.evaluate(() => { document.documentElement.style.zoom = ""; });
      }
      editorLayoutChecked = true;
    }
    stage("P2-31 " + label + " confirm request");
    await editor.getByRole("checkbox").check();
    const response = page.waitForResponse(r => r.url() === origin + endpoint + "/" + userId && r.request().method() === "POST");
    await save.click();
    stage("P2-31 " + label + " actual mutation response");
    require((await response).status() === expected);
  }
  // The only active administrator cannot deactivate itself.
  await edit(current.user.id, "tenant_admin", false, 422, "last administrator");
  stage("P2-31 visible validation rejection and explicit fresh directory recovery");
  await panel.getByRole("alert").filter({ hasText: "The organization must keep an active administrator." }).waitFor();
  require(await panel.getByRole("listitem").count() === 0);
  await panel.getByRole("button", { name: "Refresh participants", exact: true }).click();
  await panel.getByRole("button", { name: "Edit participant " + participant, exact: true }).waitFor();
  await edit(participant, "tenant_user", false, 200, "participant deactivation");
  stage("P2-31 current inactive directory after actual successful mutation");
  await participantRow.getByText("Inactive", { exact: true }).waitFor();
  await edit(participant, "tenant_admin", true, 200, "participant promotion");
  stage("P2-31 current administrator directory after actual successful mutation");
  await participantRow.getByText("Administrator", { exact: true }).waitFor();
  const beforeSelf = await session(page);
  await edit(beforeSelf.user.id, "tenant_user", true, 200, "self demotion");
  stage("P2-31 self-demotion rotates browser proof and denies stale admin reads");
  await page.getByRole("heading", { name: "Choose an organization", exact: true }).waitFor();
  const after = await session(page);
  require(after.active_tenant === null && after.session_generation !== beforeSelf.session_generation);
  const stale = await api(page, endpoint, { headers: proofs(beforeSelf, tenant) });
  require(stale.status === 409 || stale.status === 404);
  const fresh = await api(page, "/api/auth/tenant", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRF-Token": after.csrf_token },
    body: JSON.stringify({ tenant_id: tenant, session_generation: after.session_generation }),
  });
  require(fresh.status === 200);
  const memberSession = await session(page);
  require((await api(page, endpoint, { headers: proofs(memberSession, tenant) })).status === 404);
  await page.goto(origin + "/settings/organization");
  await panel.getByText("Participant management is available to active organization administrators.", { exact: true }).waitFor();
  require(await panel.getByRole("listitem").count() === 0);
}
