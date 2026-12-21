import { verifyManagementAccessibility } from "./management-accessibility.mjs";
import { verifyStaffReads, verifyStatisticsOnly } from "./staff-readiness.mjs";
import { verifyAdministration } from "./organization-management.mjs";
import { verifyOrganizationOverview } from "./organization-overview.mjs";
import { verifyDashboardPresets } from "./dashboard-presets.mjs";
import { verifyPublication } from "./publication.mjs";
// Two different real OIDC subjects and browser contexts, disposable issuer only.
export async function verifyPlatformRegistry({
  context,
  origin,
  input,
  control,
  require,
  signIn,
  choose,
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
  await verifyManagementAccessibility(page, "registry", require, stage);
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
  const operations = async (allowed) => {
    const headers = {
      "X-Session-Generation": (await session(page)).session_generation,
    };
    const status = await api(page, "/api/v1/operations/status", { headers });
    const queue = await api(page, "/api/v1/operations/incidents", { headers });
    if (!allowed) {
      require(status.status === 404 && queue.status === 404);
      return;
    }
    require(
      status.status === 200 &&
        status.data.environment === "development" &&
        status.data.service === "api" &&
        status.data.worker === "unknown" &&
        status.data.broker === "unknown",
    );
    require(
      queue.status === 200 &&
        queue.data.can_write === true &&
        queue.data.items.length === 0 &&
        queue.data.responders.some((x) => x.me),
    );
  };
  const denied = async () => {
    await page.getByText(/A separate incident grant/).waitFor();
    require((await button(page, "Assign to me").count()) === 0);
  };
  const openEstuary = async () => {
    await page.reload();
    await page
      .getByRole("button", { name: /^Estuary\s*estuary-test$/i })
      .click();
  };
  const action = async (name) => {
    const [response] = await Promise.all([
      page.waitForResponse(
        (r) =>
          new URL(r.url()).pathname === "/api/v1/operations/incidents" &&
          r.request().method() === "POST",
      ),
      click(name),
    ]);
    require(response.status() === 200);
    const record = await response.json();
    require(record.code === "tenant_availability");
    if (name === "Start work") {
      stage("reject-unverified-resolution");
      const s = await session(page);
      const impossible = await api(page, "/api/v1/operations/incidents", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": s.csrf_token,
          "X-Session-Generation": s.session_generation,
        },
        body: JSON.stringify({
          tenant_id: response.request().postDataJSON().tenant_id,
          code: record.code,
          proof: record.proof,
          expected_revision: record.revision,
          action: "resolve",
        }),
      });
      require(impossible.status === 409);
    }
    return record;
  };
  stage("separate-operations");
  await denied();
  await operations(false);
  control("registry_findings");
  await openEstuary();
  await detail("draft");
  await operations(true);
  stage("operations-console");
  const listing = await api(
    page,
    "/api/v1/platform-management/tenants?q=estuary-test",
    {
      headers: {
        "X-Session-Generation": (await session(page)).session_generation,
      },
    },
  );
  require(
    listing.status === 200 &&
      listing.data.items.length === 1 &&
      listing.data.items[0].slug === "estuary-test",
  );
  const tenant = listing.data.items[0].tenant_id;
  const consoleUrl = origin + "/operations";
  const consoleDenied = async (target) => {
    await target
      .getByText("Service health access is unavailable.", { exact: true })
      .waitFor();
    await target
      .getByText("Incident access is unavailable.", { exact: true })
      .waitFor();
    require((await target.getByLabel("Organization reference").count()) === 0);
    require(
      (await target
        .getByRole("heading", { name: "Restore review" })
        .count()) === 0,
    );
  };
  await other.goto(consoleUrl);
  await consoleDenied(other);
  await page.goto(consoleUrl);
  await page.getByText(/No restore review incident/).waitFor();
  await page.getByRole("heading", { name: "Usage", exact: true }).waitFor();
  await page.getByRole("heading", { name: "Runbooks", exact: true }).waitFor();
  await checkLayout(page);
  stage("operations-tenant");
  await page.getByLabel("Organization reference").fill(tenant);
  await page.keyboard.press("Tab");
  require(
    await button(page, "Check organization").evaluate(
      (el) =>
        el === document.activeElement &&
        getComputedStyle(el).outlineStyle !== "none",
    ),
  );
  await page.keyboard.press("Enter");
  const scoped = page.getByRole("region", {
    name: "Tenant operations",
    exact: true,
  });
  await scoped.getByRole("heading", { name: "Estuary", exact: true }).waitFor();
  await scoped.getByText("failing", { exact: true }).waitFor();
  stage("operations-incident");
  control("registry_incident_open");
  await click("Refresh status");
  await page.getByText(/Grants remain in quarantine/).waitFor();
  require((await button(page, "Resolve incident").count()) === 0);
  const size = page.viewportSize() ?? { width: 1280, height: 900 };
  for (const width of [320, 390, 768, 1280]) {
    await page.setViewportSize({ width, height: 900 });
    await checkLayout(page);
  }
  await page.evaluate(() => {
    document.documentElement.style.fontSize = "200%";
  });
  await checkLayout(page);
  await page.evaluate(() => {
    document.documentElement.style.fontSize = "";
  });
  await page.setViewportSize(size);
  const send = async (name, state) => {
    const [response] = await Promise.all([
      page.waitForResponse(
        (r) =>
          new URL(r.url()).pathname === "/api/v1/operations/incidents" &&
          r.request().method() === "POST",
      ),
      click(name),
    ]);
    require(response.status() === 200);
    const record = await response.json();
    require(record.code === "restore_review" && record.state === state);
    await page
      .getByText("Revision " + record.revision, { exact: false })
      .waitFor();
    await page.getByText("Incident updated.", { exact: true }).waitFor();
  };
  await send("Acknowledge", "acknowledged");
  await send("Assign to me", "acknowledged");
  await send("Start work", "in_progress");
  await page.getByLabel("Team note").selectOption("investigating");
  await send("Add sanitized note", "in_progress");
  await page.getByText("Recent incident history", { exact: true }).click();
  await page.getByText(/Added note · Investigating/).waitFor();
  control("registry_incident_clear");
  await click("Refresh status");
  await send("Resolve incident", "resolved");
  await page.goto(url);
  await openEstuary();
  await detail("draft");
  stage("finding-assign");
  const assigned = await action("Assign to me");
  require(
    assigned.assignee_id &&
      assigned.source === "failing" &&
      assigned.severity === "warning",
  );
  stage("finding-start");
  const started = await action("Start work");
  require(
    started.state === "in_progress" && started.revision > assigned.revision,
  );
  await page.getByText("In progress", { exact: true }).first().waitFor();
  const blocked = button(page, "Resolve");
  require((await blocked.count()) === 0 || (await blocked.isDisabled()));
  stage("finding-note");
  await page.getByLabel("Team note").selectOption("investigating");
  const noted = await action("Add note");
  require(
    noted.state === "in_progress" &&
      noted.history.some(
        (event) => event.action === "note" && event.note === "investigating",
      ),
  );
  await page.getByText("Recent activity", { exact: true }).click();
  await page.getByText(/Added note · Investigating/).waitFor();
  stage("finding-remind");
  const first = await action("Remind in one hour");
  require(
    Number.isFinite(Date.parse(first.due_at)) && first.state === "in_progress",
  );
  const reminder = page.getByText(/Remind at .*UTC/);
  await reminder.waitFor();
  const label = await reminder.innerText();
  stage("finding-change-reminder");
  const second = await action("Remind tomorrow");
  require(Date.parse(second.due_at) > Date.parse(first.due_at));
  await reminder.filter({ hasNotText: label }).waitFor();
  stage("finding-cancel-reminder");
  const cancelled = await action("Cancel reminder");
  require(cancelled.due_at === null && cancelled.state === "in_progress");
  await detail("draft");
  await reminder.waitFor({ state: "hidden" });
  await checkLayout(page);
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
  await verifyPublication({
    context,
    page,
    other,
    origin,
    control,
    require,
    session,
    api,
    stage,
    tenant,
  });
  await verifyDashboardPresets({
    other,
    origin,
    tenant,
    choose,
    require,
    stage,
  });
  await verifyOrganizationOverview(other, origin, require, stage);
  const member = await verifyAdministration({
    context,
    origin,
    other,
    tenant,
    stage,
    signIn,
    api,
    require,
    input,
    choose,
  });
  const staff = {
    admin: other,
    member,
    api,
    session,
    stage,
    require,
    tenant,
    origin,
  };
  stage("staff-seed");
  control("registry_staff");
  control("presentation_available", { enabled: true });
  try {
    await verifyStaffReads(staff);
  } finally {
    control("presentation_available", { enabled: false });
  }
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
  stage("finding-resolve");
  const resolved = await action("Resolve");
  require(resolved.state === "resolved" && resolved.source === "healthy");
  await page.getByText("Resolved", { exact: true }).first().waitFor();
  stage("statistics");
  await page.getByText(/A separate statistics grant/).waitFor();
  control("registry_statistics");
  await verifyStatisticsOnly(staff);
  await member.close();
  stage("statistics-platform");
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
    if (action === "suspend") {
      stage("finding-recurrence");
      await page
        .getByText("Needs attention", { exact: true })
        .first()
        .waitFor();
      require(
        (await page.getByText("Resolved", { exact: true }).count()) === 0,
      );
      require(
        (await button(page, "Remind in one hour").count()) === 0 ||
          (await button(page, "Remind in one hour").isDisabled()),
      );
    }
  }
  await page.getByText(/A separate statistics grant/).waitFor();
  require(
    (await page.getByRole("heading", { name: "Customer growth" }).count()) ===
      0,
  );
  stage("finding-revocation");
  await page.goto(consoleUrl);
  await page.getByRole("heading", { name: "Restore review" }).waitFor();
  control("registry_findings_revoke");
  await click("Refresh status");
  await consoleDenied(page);
  await page.goto(url);
  await openEstuary();
  await detail("active");
  await denied();
  await operations(false);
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
