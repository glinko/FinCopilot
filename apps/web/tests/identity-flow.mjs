// Programmatic browser checks suppress raw errors/call logs containing credentials.
// Inputs and opaque credentials use process pipes; no trace, recording or storage file.
import { chromium } from "@playwright/test";
import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";

const input = JSON.parse(readFileSync(0, "utf8"));
const origin = "http://localhost:13000";
let stage = "launch";
let browser;
function require(value) {
  if (!value) throw new Error("check failed");
}
async function signIn(context) {
  const page = await context.newPage();
  stage = "hosted login page";
  page.on("response", (response) => {
    if (response.url().startsWith(origin + "/api/auth/callback?"))
      stage = "hosted callback HTTP " + response.status();
  });
  await page.goto(origin + "/api/auth/login");
  stage = "hosted login form";
  await page.locator("#username").fill("demo");
  await page.locator("#password").fill(input.password);
  await page.locator("#kc-login").click();
  await page.waitForURL(origin + "/today", { timeout: 10000 });
  await page
    .getByRole("heading", { name: "No financial activity yet" })
    .waitFor();
  stage = "signed in application";
  return page;
}
try {
  browser = await chromium.launch({ headless: true });
  if (input.mode === "expiry") {
    stage = "expired session UI/API";
    const context = await browser.newContext();
    await context.addCookies([
      {
        name: "fc_session",
        value: input.cookie,
        domain: "localhost",
        path: "/",
      },
    ]);
    require(
      (await context.request.get(origin + "/api/v1/users/me")).status() === 401,
    );
    const page = await context.newPage();
    await page.goto(origin + "/today");
    require(page.url() === origin + "/login");
    process.stdout.write(JSON.stringify({ passed: true }));
  } else {
    stage = "anonymous route/API protection";
    const anon = await browser.newContext();
    const page = await anon.newPage();
    for (const path of [
      "/today",
      "/understand",
      "/future",
      "/review",
      "/journey",
      "/ask-ai",
      "/accounts",
      "/settings",
      "/settings/workspace",
      "/settings/privacy",
      "/onboarding",
    ]) {
      await page.goto(origin + path);
      require(page.url() === origin + "/login");
    }
    require(
      (await anon.request.get(origin + "/api/v1/users/me")).status() === 401,
    );
    require(
      (
        await anon.request.get(
          origin + "/api/auth/login?return_to=https://evil.invalid",
          { maxRedirects: 0 },
        )
      ).status() === 400,
    );
    require(
      (
        await anon.request.get(
          origin + "/api/auth/callback?state=invalid&code=invalid",
        )
      ).status() === 401,
    );
    await anon.close();
    stage = "real hosted sign-in and callback replay";
    const context = await browser.newContext();
    let callback;
    context.on("response", (response) => {
      if (response.url().startsWith(origin + "/api/auth/callback?"))
        callback = response.url();
    });
    let signed = await signIn(context);
    require(
      callback &&
        (await context.request.get(callback, { maxRedirects: 0 })).status() ===
          401,
    );
    const me = await context.request.get(origin + "/api/v1/users/me");
    require(me.status() === 200);
    const principal = await me.json();
    require(/^[a-f0-9-]{36}$/.test(principal.id));
    require(
      (await context.request.get(origin + "/api/v1/workspaces")).status() ===
        200,
    );
    const cookie = (await context.cookies(origin)).find(
      (item) => item.name === "fc_session",
    );
    require(
      cookie &&
        cookie.httpOnly &&
        cookie.sameSite === "Lax" &&
        !cookie.secure &&
        /^[a-f0-9]{64}$/.test(cookie.value),
    );
    require(
      await signed.evaluate(
        () =>
          !document.cookie.includes("fc_session") &&
          localStorage.length === 0 &&
          sessionStorage.length === 0,
      ),
    );
    require(
      (
        await context.request.get(origin + "/api/v1/users/me", {
          headers: { Authorization: "Bearer invalid" },
        })
      ).status() === 401,
    );
    stage = "CSRF denial and local/provider logout";
    const session = await (
      await context.request.get(origin + "/api/auth/session")
    ).json();
    require(
      (await context.request.post(origin + "/api/auth/logout")).status() ===
        403,
    );
    require(
      (
        await context.request.post(origin + "/api/auth/logout", {
          headers: {
            Origin: "https://evil.invalid",
            "X-CSRF-Token": session.csrf_token,
          },
        })
      ).status() === 403,
    );
    require(
      (await context.request.get(origin + "/api/v1/users/me")).status() === 200,
    );
    await signed.getByRole("button", { name: "Sign out", exact: true }).click();
    await signed.waitForURL((url) => url.origin === "http://localhost:18080");
    const confirm = signed.locator("#kc-logout");
    if (await confirm.isVisible()) await confirm.click();
    await signed.waitForURL(origin + "/login");
    require(
      (await context.request.get(origin + "/api/v1/users/me")).status() === 401,
    );
    const stolen = await browser.newContext();
    await stolen.addCookies([{ ...cookie, expires: -1 }]);
    require(
      (await stolen.request.get(origin + "/api/v1/users/me")).status() === 401,
    );
    await stolen.close();
    stage = "repeat login preserves internal identity";
    signed = await signIn(context);
    require(
      (await (await context.request.get(origin + "/api/v1/users/me")).json())
        .id === principal.id,
    );
    const activeCookie = (await context.cookies(origin)).find(
      (item) => item.name === "fc_session",
    );
    stage = "authenticated shell regression suite";
    const suite = spawnSync(
      "pnpm",
      [
        "--filter",
        "@fincopilot/web",
        "exec",
        "playwright",
        "test",
        "--reporter=json",
      ],
      {
        cwd: new URL("../../../", import.meta.url),
        encoding: "utf8",
        timeout: 120000,
        env: { ...process.env, FINCOPILOT_BROWSER_COOKIE: activeCookie.value },
      },
    );
    // Runner handles only opaque cookies, never provider passwords or tokens.
    if (suite.status !== 0) {
      try {
        const report = JSON.parse(suite.stdout);
        const failed = report.suites
          .flatMap((item) => item.specs ?? [])
          .findIndex((spec) => !spec.ok);
        stage = "shell regression scenario " + (failed + 1);
      } catch {
        /* Never print the report/config, which can contain the opaque cookie. */
      }
      throw new Error("shell regression failed");
    }
    stage = "real hosted registration";
    const signup = await browser.newContext();
    const registration = await signup.newPage();
    await registration.goto(origin + "/api/auth/login?mode=register");
    for (const [id, value] of [
      ["username", input.username],
      ["email", input.username + "@example.invalid"],
      ["firstName", "Synthetic"],
      ["lastName", "Identity QA"],
      ["password", input.registration_password],
      ["password-confirm", input.registration_password],
    ]) {
      const field = registration.locator("#" + id);
      if (await field.count()) await field.fill(value);
    }
    await registration
      .locator("input[type=submit], button[type=submit]")
      .click();
    await registration.waitForURL(origin + "/today");
    const registered = await (
      await signup.request.get(origin + "/api/v1/users/me")
    ).json();
    require(
      registered.id &&
        registered.id !== principal.id &&
        registered.email === null,
    );
    stage = "workspace creation and owner selection";
    for (const [type, name] of [
      ["personal", "QA Personal"],
      ["household", "QA Household"],
      ["business", "QA Business A"],
      ["business", "QA Business B"],
    ]) {
      await registration.goto(origin + "/onboarding");
      await registration
        .getByLabel("Workspace name", { exact: true })
        .fill(name);
      await registration
        .getByLabel("Workspace type", { exact: true })
        .selectOption(type);
      if (type === "business") {
        await registration
          .getByLabel("Declared legal name (optional)", { exact: true })
          .fill(name + " LLC");
        await registration
          .getByLabel("Declared entity or activity type", { exact: true })
          .selectOption("llc");
      }
      await registration
        .getByRole("button", { name: "Create workspace", exact: true })
        .click();
      await registration.waitForURL(origin + "/today");
      await registration
        .locator("#workspace-scope-note")
        .filter({ hasText: name })
        .waitFor();
    }
    const spaces = await (
      await signup.request.get(origin + "/api/v1/workspaces")
    ).json();
    require(
      spaces.items.length === 4 &&
        spaces.items.every((space) => space.role === "Owner"),
    );
    const businessA = spaces.items.find(
      (space) => space.name === "QA Business A",
    );
    const personal = spaces.items.find((space) => space.type === "personal");
    require(
      businessA.business.verification_status === "unverified" &&
        businessA.id !== personal.id,
    );
    stage = "workspace switch edit and stale write";
    await registration
      .getByRole("combobox", { name: "Workspace", exact: true })
      .selectOption(businessA.id);
    await registration
      .locator("#workspace-scope-note")
      .filter({ hasText: "QA Business A" })
      .waitFor();
    await registration
      .getByRole("navigation", { name: "Main navigation", exact: true })
      .getByRole("link", { name: "Settings", exact: true })
      .click();
    await registration.locator('a[href="/settings/workspace"]').click();
    await registration
      .getByLabel("Workspace name", { exact: true })
      .fill("QA Business A Updated");
    stage = "workspace draft survives focus verification";
    const focusCheck = registration.waitForResponse((response) =>
      response.url().includes("/api/v1/workspaces/scope"),
    );
    await registration.evaluate(() => window.dispatchEvent(new Event("focus")));
    await (await focusCheck).finished();
    await registration.waitForFunction(
      () => document.querySelector("#workspace-choice")?.disabled === false,
    );
    require(
      (await registration
        .getByLabel("Workspace name", { exact: true })
        .inputValue()) === "QA Business A Updated",
    );
    stage = "workspace switch edit and stale write";
    await registration
      .getByRole("button", { name: "Save changes", exact: true })
      .click();
    await registration
      .getByRole("status")
      .filter({ hasText: "Workspace saved." })
      .waitFor();
    const updated = await (
      await signup.request.get(origin + "/api/v1/workspaces/" + businessA.id)
    ).json();
    require(updated.name === "QA Business A Updated" && updated.version === 2);
    const csrf = (
      await (await signup.request.get(origin + "/api/auth/session")).json()
    ).csrf_token;
    require(
      (
        await signup.request.patch(
          origin + "/api/v1/workspaces/" + businessA.id,
          {
            headers: { Origin: origin, "X-CSRF-Token": csrf },
            data: { version: 2, name: "QA External Update" },
          },
        )
      ).status() === 200,
    );
    await registration
      .getByLabel("Workspace name", { exact: true })
      .fill("QA Stale Draft");
    await registration
      .getByRole("button", { name: "Save changes", exact: true })
      .click();
    await registration
      .getByRole("status")
      .filter({ hasText: "Workspace changed. Reload before saving." })
      .waitFor();
    require(
      (await registration
        .getByRole("status")
        .filter({ hasText: "Workspace saved." })
        .count()) === 0,
    );
    require(
      (
        await (
          await signup.request.get(
            origin + "/api/v1/workspaces/" + businessA.id,
          )
        ).json()
      ).name === "QA External Update",
    );
    await registration
      .getByRole("button", { name: "Reload details", exact: true })
      .click();
    await registration
      .getByLabel("Workspace name", { exact: true })
      .filter({ visible: true })
      .waitFor();
    stage = "workspace responsive settings";
    for (const width of [1440, 390, 320]) {
      await registration.setViewportSize({ width, height: 1000 });
      require(
        await registration.evaluate(
          () => document.documentElement.scrollWidth <= window.innerWidth,
        ),
      );
      require(
        await registration
          .getByRole("combobox", { name: "Workspace", exact: true })
          .isVisible(),
      );
      if (width !== 320)
        await registration.screenshot({
          path: `artifacts/frontend/workspace-owner-${width === 1440 ? "desktop" : "mobile"}.png`,
          fullPage: true,
        });
    }
    await registration.setViewportSize({ width: 1440, height: 1000 });
    stage = "unified projection and cross user denial";
    await registration
      .getByRole("combobox", { name: "Workspace", exact: true })
      .selectOption("unified");
    await registration
      .locator("#workspace-scope-note")
      .filter({ hasText: "4 authorized spaces" })
      .waitFor();
    await registration
      .getByRole("heading", { name: "Choose an individual workspace to edit" })
      .waitFor();
    const unified = await (
      await signup.request.get(origin + "/api/v1/workspaces/scope?mode=unified")
    ).json();
    require(unified.workspace_ids.length === 4);
    stage = "scoped financial reads without seeded facts";
    for (const resource of ["accounts", "transactions"]) {
      const response = await signup.request.get(
        origin + "/api/v1/" + resource + "?mode=unified",
      );
      require(response.status() === 200);
      require((await response.json()).length === 0);
      require(
        (await context.request.get(
          origin + "/api/v1/" + resource + "?workspace_id=" + personal.id,
        )).status() === 404,
      );
    }
    stage = "unified projection and cross user denial";
    require(
      (
        await context.request.get(origin + "/api/v1/workspaces/" + personal.id)
      ).status() === 404,
    );
    require(
      (
        await context.request.get(
          origin +
            "/api/v1/workspaces/scope?mode=unified&workspace_id=" +
            personal.id,
        )
      ).status() === 404,
    );
    require(
      !(
        await (await context.request.get(origin + "/api/v1/workspaces")).json()
      ).items.some((space) => space.id === personal.id),
    );
    require(
      (
        await signup.request.post(origin + "/api/v1/workspaces", {
          headers: { Origin: origin, "X-CSRF-Token": csrf },
          data: { name: "Denied", type: "unified", role: "Owner" },
        })
      ).status() === 422,
    );
    const registrationSession = await (
      await signup.request.get(origin + "/api/auth/session")
    ).json();
    require(
      (
        await signup.request.post(origin + "/api/auth/logout", {
          headers: {
            Origin: origin,
            "X-CSRF-Token": registrationSession.csrf_token,
          },
        })
      ).status() === 200,
    );
    await signup.close();
    stage = "open tab cookie expiry guard";
    await context.addCookies([
      { ...activeCookie, expires: Math.floor(Date.now() / 1000) + 1 },
    ]);
    await signed.waitForURL(origin + "/login", { timeout: 25000 });
    require(
      (await context.request.get(origin + "/api/v1/users/me")).status() === 401,
    );
    // Only parent operator receives credentials/IDs through captured stdout.
    process.stdout.write(
      JSON.stringify({
        passed: true,
        shell_tests: 4,
        workspace_flow: true,
        financial_reads: true,
        cookie: activeCookie.value,
        registered_id: registered.id,
      }),
    );
  }
} catch {
  process.stderr.write(
    "Identity browser check failed at: " +
      stage +
      ". Sensitive diagnostics suppressed.\n",
  );
  process.exitCode = 1;
} finally {
  if (browser) await browser.close();
}
