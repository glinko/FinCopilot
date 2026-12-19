import { startAppleGateway } from "./apple-gateway.mjs";
import { installIdentityConnect } from "./identity-proxy.mjs";
import {
  identityFailureLine,
  installIdentityFailureGuard,
} from "./identity-failure.mjs";
import { verifyCustomerEnrollment } from "./customer-enrollment.mjs";
import { writeEnrollmentMilestone } from "./enrollment-milestone.mjs";
import { verifyPlatformManagement } from "./platform-management.mjs";
import { verifyPublicBrand } from "./public-brand.mjs";
import { verifyIdentityCapture } from "./identity-capture.mjs";
import { verifyTenantMembers } from "./tenant-members.mjs";
// Actual isolated Keycloak browser flow. Never print raw failures/URLs/credentials.
import { chromium } from "@playwright/test";
import {
  closeSync,
  fstatSync,
  ftruncateSync,
  lstatSync,
  openSync,
  readFileSync,
  writeSync,
} from "node:fs";
import { basename, dirname, isAbsolute, join } from "node:path";
import { spawnSync } from "node:child_process";
import { createServer, request as httpRequest } from "node:http";
import {
  phaseForTask,
  progressPresentation,
} from "./tenant-progress-contract.mjs";
import { verifyPrivacyLifecycle } from "./privacy-lifecycle.mjs";
import { verifyDataAndAccess } from "./data-and-access.mjs";
const input = JSON.parse(readFileSync(0, "utf8"));
const origin = "http://localhost:13000",
  issuer = "http://localhost:18080";
let browser,
  proxy,
  disposeIdentityConnect,
  appleGateway,
  stage = "launch";
let lastHttp = 0;
let unifiedDiagnostic;
installIdentityFailureGuard({
  currentStage: () => stage,
  currentHttp: () => lastHttp,
  close: async () => {
    await browser?.close();
  },
});
const serverFailures = [];
const financialResponses = new Map();
const clientErrors = [];
const probe = "/__isolated_proxy_probe_" + crypto.randomUUID();
function require(value) {
  if (!value) throw new Error("check failed");
}
// P2-24. Compare only in memory. No financial text in diagnostics or files.
// Check the populated regions, not the unrelated controls in the demo shell.
async function financialPresentation(page, mode) {
  const cash = page.getByRole("region", {
    name: "Recorded cash balances",
    exact: true,
  });
  const activity = page.getByRole("region", {
    name: "Recorded activity",
    exact: true,
  });
  const balances = page.getByRole("region", {
    name: "Cash, debt & coverage",
    exact: true,
  });
  const link = activity.getByRole("link", {
    name: "View transactions",
    exact: true,
  });
  stage = `P2-24 ${mode} named financial regions`;
  await cash.getByText("1.00 USD", { exact: true }).waitFor();
  await cash.getByText("Freshness unverified", { exact: true }).waitFor();
  await cash.getByText("Observation time unknown", { exact: true }).waitFor();
  await activity.getByText("−90071992547409.93 USD", { exact: true }).waitFor();
  await balances
    .getByRole("article", { name: "Available cash", exact: true })
    .getByText("Unknown", { exact: true })
    .waitFor();
  require((await link.getAttribute("href")) === "/transactions");
  const original = page.viewportSize();
  require(original);
  try {
    // 640 CSS pixels also covers the layout width of a 1280px viewport
    // at 200% zoom. This tests reflow, not the browser zoom control.
    for (const width of [320, 390, 768, 640, original.width]) {
      stage = `P2-24 ${mode} financial reflow ${width}`;
      await page.setViewportSize({ width, height: original.height });
      for (const region of [cash, activity, balances]) {
        require(
          await region.evaluate((element) => {
            const bounds = element.getBoundingClientRect();
            const values = element.querySelectorAll(
              ".today-money, .today-record-money",
            );
            return (
              bounds.width > 0 &&
              bounds.left >= -1 &&
              bounds.right <= innerWidth + 1 &&
              values.length > 0 &&
              Array.from(values).every((value) => {
                const box = value.getBoundingClientRect();
                return (
                  box.width > 0 &&
                  box.height > 0 &&
                  box.left >= bounds.left - 1 &&
                  box.right <= bounds.right + 1 &&
                  value.scrollWidth <= value.clientWidth + 1 &&
                  value.scrollHeight <= value.clientHeight + 1
                );
              })
            );
          }),
        );
      }
    }
    stage = `P2-24 ${mode} keyboard activity navigation`;
    await link.focus();
    await page.keyboard.press("Shift+Tab");
    require(
      await link.evaluate((element) => document.activeElement !== element),
    );
    await page.keyboard.press("Tab");
    require(
      await link.evaluate((element) => {
        const style = getComputedStyle(element);
        return (
          document.activeElement === element &&
          element.matches(":focus-visible") &&
          style.outlineStyle !== "none" &&
          parseFloat(style.outlineWidth) > 0
        );
      }),
    );
    stage = `P2-24 ${mode} qualified balance parity`;
    const metrics = [];
    for (const name of [
      "Recorded current cash",
      "Available cash",
      "Liabilities",
      "Net position",
    ]) {
      const metric = balances.getByRole("article", { name, exact: true });
      await metric.getByRole("heading", { name, exact: true }).waitFor();
      metrics.push(await metric.innerText());
    }
    return JSON.stringify([
      await cash.locator(".today-cash-card").innerText(),
      await activity.getByRole("listitem").innerText(),
      metrics,
    ]);
  } finally {
    await page.setViewportSize(original);
  }
}
function control(op, extra = {}) {
  const result = spawnSync("python3", [input.control], {
    input: JSON.stringify({ op, ...extra }),
    encoding: "utf8",
    timeout: 20000,
  });
  if (result.status !== 0) {
    const diagnostic =
      /^fixture-control-(sql-[A-Z0-9]{5}|guard|command|control)$/m.exec(
        result.stderr || "",
      );
    if (diagnostic) stage += " " + diagnostic[1];
  }
  require(result.status === 0 && result.stdout.trim() === "ok");
}
async function context() {
  const c = await browser.newContext();
  c.on("page", (p) =>
    p.on("pageerror", (error) =>
      clientErrors.push(
        ["TypeError", "ReferenceError", "Error"].includes(error.name)
          ? error.name
          : "Error",
      ),
    ),
  );
  c.on("response", (response) => {
    const url = new URL(response.url());
    if (
      url.origin === origin &&
      url.pathname.startsWith("/api/v1/financial/")
    ) {
      const kind = url.pathname.endsWith("/categories")
        ? "catalogue"
        : url.pathname.endsWith("/history")
          ? "history"
          : /\/transactions\/[^/]+$/.test(url.pathname)
            ? "detail"
            : "other";
      financialResponses.set(kind, response.status());
    }
    if (
      url.origin === origin &&
      url.pathname.startsWith("/api/") &&
      response.status() >= 500
    ) {
      // Closed route categories only: never print a URL, identifier or payload.
      const operation = [
        "/api/auth/session",
        "/api/auth/tenant",
        "/api/v1/tenants",
        "/api/v1/dashboard-presets",
        "/api/v1/dashboard-presets/navigation",
        "/api/v1/organization-invitations",
        "/api/v1/organization-invitations/inbox",
        "/api/v1/organization-settings",
        "/api/v1/organization-activity",
        "/api/v1/users/me/presentation",
        "/api/v1/workspaces",
        "/api/v1/workspaces/scope",
        "/api/v1/demo/activate",
        "/api/v1/demo/profiles",
        "/api/v1/demo/current",
        "/api/v1/accounts",
        "/api/v1/transactions",
        "/api/v1/summary/cash",
      ].includes(url.pathname)
        ? url.pathname
        : url.pathname.startsWith("/api/v1/analytics/owner/")
          ? "owner-analytics"
          : ([
              "tenants",
              "privacy",
              "analytics",
              "public",
              "platform-management",
              "customer-enrollment",
              "business-shares",
              "operations",
              "transactions",
              "connections",
              "providers",
              "workspaces",
              "accounts",
              "staff",
              "users",
              "demo",
            ].find((key) => url.pathname.startsWith("/api/v1/" + key + "/")) ??
            "other");
      serverFailures.push(
        response.status() +
          ":" +
          operation +
          ":" +
          (stage === "actual Salaried demo activation and workspace retention"
            ? "activation"
            : "other-scenario"),
      );
    }
  });
  return c;
}
async function startProxy() {
  proxy = createServer((incoming, outgoing) => {
    let url;
    try {
      url = new URL(incoming.url);
    } catch {
      outgoing.writeHead(400);
      outgoing.end();
      return;
    }
    const upstream =
      url.origin === origin
        ? input.web
        : url.origin === issuer
          ? input.idp
          : null;
    if (
      !upstream ||
      (appleGateway &&
        url.origin === issuer &&
        url.pathname.startsWith("/owned-apple/") &&
        !(
          incoming.method === "GET" && url.pathname === "/owned-apple/authorize"
        ))
    ) {
      outgoing.writeHead(403);
      outgoing.end();
      return;
    }
    if (url.pathname === probe) {
      outgoing.writeHead(200, { "Content-Type": "text/plain" });
      outgoing.end(probe);
      return;
    }
    const target = new URL(upstream);
    if (
      target.hostname !== "127.0.0.1" ||
      target.protocol !== "http:" ||
      ["13000", "18000", "18080"].includes(target.port)
    ) {
      outgoing.writeHead(403);
      outgoing.end();
      return;
    }
    const headers = { ...incoming.headers, host: url.host };
    delete headers["proxy-connection"];
    delete headers.connection;
    const forwarded = httpRequest(
      {
        hostname: target.hostname,
        port: target.port,
        path: url.pathname + url.search,
        method: incoming.method,
        headers,
      },
      (result) => {
        const responseHeaders = { ...result.headers };
        delete responseHeaders.connection;
        // Actual HTTP preserves separate Set-Cookie fields. Chromium owns the
        // sole cookie jar and processes redirects on canonical origins normally.
        outgoing.writeHead(result.statusCode, responseHeaders);
        result.pipe(outgoing);
        result.on("error", () => outgoing.destroy());
      },
    );
    incoming.on("error", () => {
      forwarded.destroy();
      outgoing.destroy();
    });
    outgoing.on("error", () => forwarded.destroy());
    outgoing.on("close", () => forwarded.destroy());
    forwarded.setTimeout(10000, () =>
      forwarded.destroy(new Error("Preview timeout")),
    );
    forwarded.on("error", () => {
      if (!outgoing.headersSent) outgoing.writeHead(502);
      outgoing.end();
    });
    incoming.pipe(forwarded);
  });
  const configuration = { web: input.web, idp: input.idp };
  if (input.social === "apple") {
    require(input.broker_lifecycle === true);
    appleGateway = await startAppleGateway(input.tls, configuration);
    delete input.tls;
  } else require(input.tls === undefined);
  disposeIdentityConnect = installIdentityConnect(
    proxy,
    configuration,
    appleGateway?.server,
  );
  await new Promise((resolve) => proxy.listen(0, "127.0.0.1", resolve));
  return "http://127.0.0.1:" + proxy.address().port;
}
async function api(page, path, options = {}) {
  const response = await page.evaluate(
    async ({ path, options }) => {
      const r = await fetch(path, { ...options, cache: "no-store" });
      let data = null;
      try {
        data = await r.json();
      } catch {}
      return { status: r.status, data };
    },
    { path, options },
  );
  lastHttp = response.status;
  return response;
}
async function session(page) {
  const r = await api(page, "/api/auth/session");
  if (r.status !== 200) stage += " session HTTP " + r.status;
  require(r.status === 200);
  return r.data;
}
async function parallelSessions(page, expected) {
  const responses = await Promise.all(
    Array.from({ length: 4 }, () => api(page, "/api/auth/session")),
  );
  stage += " HTTP " + responses.map((response) => response.status).join(" ");
  require(responses.every((response) => response.status === 200));
  require(
    responses.every(
      ({ data }) =>
        data.user.id === expected.user.id &&
        data.session_generation === expected.session_generation &&
        JSON.stringify(data.active_tenant) ===
          JSON.stringify(expected.active_tenant),
    ),
  );
}
function proofs(s, tenant) {
  return {
    "X-CSRF-Token": s.csrf_token,
    "X-Tenant-Id": tenant,
    "X-Session-Generation": s.session_generation,
  };
}
// Formatting only: expected financial values are supplied by the actual API.
function displayedMoney(value) {
  require(
    value &&
      value.currency_exponent === 2 &&
      /^(0|-?[1-9][0-9]*)$/.test(value.amount_minor),
  );
  const negative = value.amount_minor.startsWith("-");
  const digits = value.amount_minor.replace(/^-/, "").padStart(3, "0");
  return (
    (negative ? "−" : "") +
    digits.slice(0, -2) +
    "." +
    digits.slice(-2) +
    " " +
    value.currency
  );
}
function observeFreshUnified(page, dataset) {
  if (typeof input.diagnostic_path !== "string") return null;
  require(
    dataset.config.persona === "multiple_businesses" &&
      dataset.workspace_ids.length === 3 &&
      new Set(dataset.workspace_ids).size === 3,
  );
  const path = input.diagnostic_path,
    parent = lstatSync(dirname(path));
  require(
    isAbsolute(path) &&
      basename(path) === "unified.json" &&
      parent.isDirectory() &&
      !parent.isSymbolicLink() &&
      typeof process.getuid === "function" &&
      parent.uid === process.getuid() &&
      (parent.mode & 0o777) === 0o700,
  );
  const fd = openSync(path, "wx", 0o600),
    file = fstatSync(fd);
  require(
    file.isFile() &&
      file.uid === process.getuid() &&
      (file.mode & 0o777) === 0o600,
  );
  const names = ["balances", "spending", "cashflow"],
    requests = new Map();
  const responses = Object.fromEntries(
    names.map((name) => [
      name,
      { status: 0, elapsed_ms: 0, aborted: false, dto: null },
    ]),
  );
  let query = null,
    errorClass = null,
    active = true;
  const save = () => {
    if (!active) return;
    const aborted_requests = [...requests.values()]
      .filter((value) => value.record.aborted)
      .map((value) => ({
        operation: value.operation,
        elapsed_ms: value.record.elapsed_ms,
      }));
    const request_history = [...requests.values()].map((value) => ({
      operation: value.operation,
      status: value.record.status,
      elapsed_ms: value.record.elapsed_ms,
      aborted: value.record.aborted,
    }));
    const value = JSON.stringify({
      query,
      responses,
      request_history,
      aborted_requests,
      error_class: errorClass,
    });
    ftruncateSync(fd, 0);
    writeSync(fd, value, 0, "utf8");
  };
  const selected = dataset.workspace_ids.slice().sort().join(",");
  const request = (req) => {
    const url = new URL(req.url()),
      operation = url.pathname.split("/").at(-1);
    if (
      url.origin !== origin ||
      url.pathname !== "/api/v1/analytics/owner/" + operation ||
      !names.includes(operation) ||
      req.method() !== "POST"
    )
      return;
    let q;
    try {
      q = req.postDataJSON()?.query;
    } catch {
      return;
    }
    if (
      !q ||
      q.view !== "unified" ||
      !Array.isArray(q.workspace_ids) ||
      q.workspace_ids.length !== 3 ||
      q.workspace_ids.slice().sort().join(",") !== selected ||
      q.account_ids !== null ||
      ![null, "USD", "EUR"].includes(q.currency) ||
      !["account_activity", "economic_purpose"].includes(q.basis) ||
      typeof q.include_pending !== "boolean" ||
      !/^\d{4}-\d{2}-\d{2}$/.test(q.start) ||
      !/^\d{4}-\d{2}-\d{2}$/.test(q.end_exclusive)
    )
      return;
    const safeQuery = {
      view: q.view,
      workspace_ids: q.workspace_ids.slice(),
      account_ids: null,
      start: q.start,
      end_exclusive: q.end_exclusive,
      basis: q.basis,
      currency: q.currency,
      include_pending: q.include_pending,
    };
    if (query && JSON.stringify(query) !== JSON.stringify(safeQuery)) return;
    query = safeQuery;
    const record = { status: 0, elapsed_ms: 0, aborted: false, dto: null };
    requests.set(req, { operation, record, started: performance.now() });
    responses[operation] = record;
    save();
  };
  const completed = (response) => {
    const value = requests.get(response.request());
    if (!value || !active) return;
    value.record.status = response.status();
    value.record.elapsed_ms = Math.round(performance.now() - value.started);
    save();
    // Existing UI response only; no request, header, cookie or identity capture.
    void response
      .json()
      .then((dto) => {
        if (!active || response.status() !== 200) return;
        const forbidden =
          /^(?:headers?|cookie|authorization|(?:access|refresh|id)_token|password|profile|session|user|user_id|principal_id|username|email|oidc_subject)$/i;
        const clean = (value) =>
          !value ||
          typeof value !== "object" ||
          Object.entries(value).every(
            ([key, child]) => !forbidden.test(key) && clean(child),
          );
        if (!clean(dto)) return;
        value.record.dto = dto;
        value.record.elapsed_ms = Math.round(performance.now() - value.started);
        save();
      })
      .catch(() => {});
  };
  const failed = (req) => {
    const value = requests.get(req);
    if (!value || !active) return;
    value.record.aborted = /abort|cancel/i.test(req.failure()?.errorText ?? "");
    value.record.elapsed_ms = Math.round(performance.now() - value.started);
    save();
  };
  page.on("request", request);
  page.on("response", completed);
  page.on("requestfailed", failed);
  save();
  return {
    fail(kind) {
      require(
        [
          "source-denied",
          "access-denied",
          "revision-conflict",
          "analytics-unavailable",
        ].includes(kind),
      );
      errorClass = kind;
      for (const value of requests.values())
        if (!value.record.status && !value.record.elapsed_ms)
          value.record.elapsed_ms = Math.round(
            performance.now() - value.started,
          );
      save();
      return (
        names
          .map(
            (name) =>
              name[0] +
              responses[name].status +
              "-" +
              responses[name].elapsed_ms +
              "ms",
          )
          .join(" ") +
        " abort" +
        [...requests.values()].filter((value) => value.record.aborted).length
      );
    },
    close() {
      if (!active) return;
      save();
      active = false;
      page.off("request", request);
      page.off("response", completed);
      page.off("requestfailed", failed);
      closeSync(fd);
    },
  };
}
async function choose(page, tenant, internalName) {
  const select = page.getByLabel("Organization", { exact: true });
  await select.waitFor();
  const name = await select.locator(`option[value="${tenant}"]`).textContent();
  await select.selectOption(tenant);
  await page.waitForFunction(
    (name) =>
      document
        .getElementById("organization-scope-note")
        ?.textContent?.startsWith(name + " ·"),
    internalName ?? name,
  );
  const s = await session(page);
  if (s.active_tenant?.tenant_id !== tenant)
    stage += " selected session mismatch";
  require(s.active_tenant?.tenant_id === tenant);
  return s;
}
async function signIn(c, username = "demo", password = input.password) {
  const p = await c.newPage();
  let callback, callbackStatus;
  p.on("response", (r) => {
    if (r.url().startsWith(origin + "/api/auth/callback?")) {
      callback = r.url();
      callbackStatus = r.status();
      stage = "hosted callback HTTP " + r.status();
    }
  });
  stage = "hosted login page";
  const loginResponse = await p.goto(origin + "/api/auth/login");
  stage = "hosted login form HTTP " + loginResponse.status();
  const location = new URL(p.url());
  stage +=
    " at " +
    (location.origin === issuer ? "provider" : "app") +
    location.pathname.replace(/[^a-zA-Z0-9/-]/g, "-") +
    " inputs " +
    (await p.locator("input").count());
  if (!(await p.locator("#username").count())) {
    const text = await p.locator("body").innerText();
    for (const [pattern, label] of [
      ["redirect_uri", "redirect rejected"],
      ["Invalid scopes", "scope rejected"],
      ["HTTPS required", "TLS required"],
      ["not ready", "API unavailable"],
      ["Cookie not found", "cookie missing"],
    ]) {
      if (text.includes(pattern)) {
        stage += " " + label;
        break;
      }
    }
  }
  stage = "hosted username entry";
  await p.locator("#username").fill(username);
  stage = "hosted password entry";
  await p.locator("#password").fill(password);
  require((await p.locator("#username").inputValue()) === username);
  require((await p.locator("#password").inputValue()) === password);
  stage = "hosted credential submission";
  await p.locator("#kc-login").click();
  const after = new URL(p.url());
  stage =
    "hosted callback HTTP " +
    (callbackStatus ?? 0) +
    " at " +
    (after.origin === issuer ? "provider" : "app") +
    after.pathname.replace(/[^a-zA-Z0-9/-]/g, "-");
  await p.waitForURL(origin + "/today", { timeout: 15000 });
  const checked = await api(p, "/api/auth/session");
  stage = "hosted browser session HTTP " + checked.status;
  require(checked.status === 200);
  stage = "hosted empty membership shell";
  await p
    .getByRole("heading", { name: "No organization access yet" })
    .waitFor();
  return { page: p, callback };
}
async function freshDashboard(principal, a, suffix) {
  stage = "P2-17 fresh dashboard principal browser context";
  const dashboardContext = await context();
  const dashboardPage = await dashboardContext.newPage();
  stage = "P2-17 fresh dashboard principal OIDC registration page";
  await dashboardPage.goto(origin + "/api/auth/login?mode=register");
  for (const [fieldIndex, [id, value]] of [
    ["username", input.username + suffix],
    ["email", input.username + suffix + "@example.invalid"],
    ["firstName", "Synthetic"],
    ["lastName", "Context Owner"],
    ["password", input.registration_password],
    ["password-confirm", input.registration_password],
  ].entries()) {
    stage = "P2-17 fresh dashboard registration field index " + fieldIndex;
    if (await dashboardPage.locator("#" + id).count())
      await dashboardPage.locator("#" + id).fill(value);
  }
  stage = "P2-17 fresh dashboard principal registration submit";
  await dashboardPage.locator('input[type="submit"]').click();
  stage = "P2-17 fresh dashboard principal actual OIDC callback";
  await dashboardPage.waitForURL(origin + "/today", { timeout: 15000 });
  stage = "P2-17 fresh dashboard principal has no organization";
  await dashboardPage
    .getByRole("heading", { name: "No organization access yet", exact: true })
    .waitFor();
  const dashboardIdentity = await session(dashboardPage);
  stage = "P2-17 fresh dashboard principal no implicit enrollment";
  require(
    dashboardIdentity.user.id !== principal &&
      dashboardIdentity.active_tenant === null &&
      (await api(dashboardPage, "/api/v1/tenants")).data.items.length === 0,
  );
  stage = "P2-17 fresh dashboard principal default preference";
  const dashboardDefault = await api(
    dashboardPage,
    "/api/v1/users/me/presentation",
  );
  stage = "P2-17 fresh dashboard principal actual Modern default";
  require(
    dashboardDefault.status === 200 &&
      dashboardDefault.data.choice === null &&
      dashboardDefault.data.revision === 0 &&
      dashboardDefault.data.default_mode === "MODERN" &&
      dashboardDefault.data.effective_mode === "MODERN" &&
      dashboardDefault.data.modern_available === true &&
      dashboardDefault.data.principal_id === dashboardIdentity.user.id,
  );
  stage = "P2-17 fresh dashboard principal explicit tenant user enrollment";
  control("enroll_context_member", { member: dashboardIdentity.user.id });
  stage = "P2-17 fresh dashboard principal chooses existing tenant";
  await dashboardPage.reload();
  const dashboardSession = await choose(dashboardPage, a);
  stage = "P2-17 fresh dashboard principal empty Owner catalogue response";
  const emptyDashboardSpaces = await api(
    dashboardPage,
    "/api/v1/workspaces?limit=100",
    { headers: proofs(dashboardSession, a) },
  );
  stage = "P2-17 fresh dashboard principal empty Owner inventory";
  require(
    emptyDashboardSpaces.status === 200 &&
      emptyDashboardSpaces.data.items.length === 0 &&
      emptyDashboardSpaces.data.has_more === false,
  );
  stage = "P2-17 fresh dashboard principal actual Modern navigation";
  await dashboardPage
    .getByRole("navigation", { name: "Modern perspectives", exact: true })
    .waitFor();
  stage = "P2-17 fresh dashboard principal ready Activate button";
  await dashboardPage.waitForFunction(() => {
    const button = Array.from(document.querySelectorAll("button")).find(
      (button) => button.textContent === "Activate synthetic demo",
    );
    return button && !button.disabled;
  });
  stage = "P2-17 fresh dashboard principal no existing active demo control";
  require(
    (await dashboardPage
      .getByRole("button", { name: "Reset this dataset", exact: true })
      .count()) === 0,
  );
  return { dashboardContext, dashboardPage };
}
browserRun: try {
  const address = await startProxy();
  browser = await chromium.launch({
    headless: !input.native_matrix,
    ...(input.native_matrix
      ? { args: ["--force-renderer-accessibility=complete"] }
      : {}),
    proxy: { server: address, bypass: "<-loopback>" },
    ...(appleGateway
      ? {
          args: [
            "--ignore-certificate-errors-spki-list=" + appleGateway.pin,
            "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
          ],
        }
      : {}),
  });
  stage = "isolated transport probes";
  const verification = await context(),
    verifyPage = await verification.newPage();
  for (const host of [origin, issuer]) {
    const response = await verifyPage.goto(host + probe);
    require(
      response.status() === 200 &&
        (await verifyPage.locator("body").innerText()) === probe,
    );
  }
  await verification.close();
  if (input.platform_registry === true) {
    const { verifyPlatformRegistry } = await import("./platform-registry.mjs");
    let step = "operator-login";
    try {
      await verifyPlatformRegistry({
        choose,
        context,
        origin,
        input,
        control,
        require,
        signIn,
        session,
        api,
        stage: (value) => {
          step = value;
        },
      });
      step = "transport";
      require(!clientErrors.length && !serverFailures.length);
    } catch (error) {
      process.stderr.write("registry-stage: " + step + "\n");
      throw error;
    }
    process.stdout.write(JSON.stringify({ platform_registry: true }));
    break browserRun;
  }
  if (input.broker_lifecycle === true) {
    const { verifyBrokerLifecycle } = await import("./broker-lifecycle.mjs");
    const proof = await verifyBrokerLifecycle({
      context,
      api,
      origin,
      issuer,
      input,
      stage: (value) => {
        stage = value;
      },
    });
    require(serverFailures.length === 0);
    process.stdout.write(JSON.stringify(proof));
    break browserRun;
  }
  if (input.phone_lifecycle === true) {
    const { verifyPhoneLifecycle } = await import("./phone-lifecycle.mjs");
    const proof = await verifyPhoneLifecycle({
      context,
      api,
      origin,
      issuer,
      input,
      stage: (value) => {
        stage = value;
      },
    });
    require(serverFailures.length === 0);
    process.stdout.write(JSON.stringify(proof));
    break browserRun;
  }
  // Opt-in delivery verification finishes and restores the owned issuer before
  // the unchanged full six-service identity regression starts.
  let customerEnrollmentEvidence;
  const enrollmentRpc = (op, customer, actor_handle, extra = {}) => {
    require(typeof input.enrollment_control === "string");
    const result = spawnSync("python3", [input.enrollment_control], {
      input: JSON.stringify({ op, customer, actor_handle, ...extra }),
      encoding: "utf8",
      timeout: 60000,
      maxBuffer: 262144,
    });
    require(result.status === 0 && result.stdout.length <= 262144);
    return JSON.parse(result.stdout);
  };
  const captureEvidence = input.capture_control
    ? await verifyIdentityCapture({
        context,
        api,
        origin,
        issuer,
        input,
        stage: (value) => {
          stage = value;
        },
        ...(input.enrollment_control
          ? {
              onVerifiedCustomer: async (customer, actorHandle) => {
                customerEnrollmentEvidence = await verifyCustomerEnrollment({
                  context,
                  api,
                  session,
                  origin,
                  issuer,
                  customer,
                  stage: (value) => {
                    stage = value;
                  },
                  adminAuthenticate: async (target) => {
                    await target.goto(origin + "/api/auth/login");
                    await target.locator("#username").fill("demo");
                    await target.locator("#password").fill(input.password);
                    await target.locator("#kc-login").click();
                    await target.waitForURL(origin + "/today");
                  },
                  fixtureControl: (phase) =>
                    enrollmentRpc(phase, customer, actorHandle),
                  invitationCapture: async ({
                    adminPage,
                    customerPage,
                    invitation_id,
                    tenant_id,
                  }) => {
                    const cookie = async (p) => {
                      const found = (await p.context().cookies(origin)).filter(
                        (x) => x.name === "fc_session",
                      );
                      require(
                        found.length === 1 &&
                          /^[a-f0-9]{64}$/.test(found[0].value),
                      );
                      return found[0].value;
                    };
                    const auth = await session(adminPage);
                    return enrollmentRpc("capture", customer, actorHandle, {
                      admin_cookie: await cookie(adminPage),
                      customer_cookie: await cookie(customerPage),
                      session_generation: auth.session_generation,
                      invitation_id,
                      tenant_id,
                    });
                  },
                });
                if (input.enrollment_evidence_path !== undefined)
                  writeEnrollmentMilestone(
                    input.enrollment_evidence_path,
                    customerEnrollmentEvidence,
                  );
              },
            }
          : {}),
      })
    : null;
  // The parent verifies persistent revocation while both controls are live.
  // It must separately require the full tenant regression after recovery.
  if (input.lifecycle_only === true) {
    require(input.email_lifecycle === true && captureEvidence?.passed === true);
    require(
      customerEnrollmentEvidence?.passed === true &&
        serverFailures.length === 0,
    );
    process.stdout.write(
      JSON.stringify({
        identity_capture: captureEvidence,
        customer_enrollment: customerEnrollmentEvidence,
      }),
    );
    break browserRun;
  }
  stage = "anonymous protection";
  const anonymous = await context(),
    anon = await anonymous.newPage();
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
    await anon.goto(origin + path);
    require(anon.url() === origin + "/login");
  }
  require((await api(anon, "/api/auth/session")).status === 401);
  require(
    (await api(anon, "/api/auth/login?return_to=https://evil.invalid"))
      .status === 400,
  );
  await anonymous.close();
  stage = "hosted code PKCE login and no enrollment";
  const c = await context();
  const { page, callback } = await signIn(c);
  const initial = await session(page),
    principal = initial.user.id;
  require(initial.active_tenant === null);
  stage = "concurrent unenrolled session reads";
  await parallelSessions(page, initial);
  require((await api(page, "/api/v1/tenants")).data.items.length === 0);
  require(
    (await page.evaluate(() => localStorage.length + sessionStorage.length)) ===
      0,
  );
  const cookie = (await c.cookies(origin)).find((x) => x.name === "fc_session");
  require(
    cookie?.httpOnly &&
      cookie.sameSite === "Lax" &&
      /^[a-f0-9]{64}$/.test(cookie.value),
  );
  stage = "one-use callback replay rejection and fixed browser recovery";
  const replay = await c.newPage();
  require(callback);
  const replayPage = await replay.goto(callback);
  require(
    replayPage.status() === 200 &&
      replay.url() === origin + "/login?auth=retry",
  );
  const rejectedRequest = replayPage.request().redirectedFrom();
  require(rejectedRequest?.url() === callback);
  const rejectedResponse = await rejectedRequest.response();
  const rejectedHeaders = await rejectedResponse.allHeaders();
  require(rejectedResponse.status() === 303);
  require(rejectedHeaders.location === origin + "/login?auth=retry");
  require(
    rejectedHeaders["cache-control"] === "no-store" &&
      rejectedHeaders["referrer-policy"] === "no-referrer",
  );
  require(
    (await replay.getByRole("status").textContent()).includes(
      "Start sign-in again.",
    ),
  );
  const replaySession = await session(replay);
  require(
    replaySession.user.id === initial.user.id &&
      replaySession.session_generation === initial.session_generation &&
      replaySession.csrf_token === initial.csrf_token &&
      replaySession.active_tenant === null,
  );
  const replayCookies = await c.cookies(origin);
  require(
    replayCookies.find((item) => item.name === "fc_session")?.value ===
      cookie.value,
  );
  require(!replayCookies.some((item) => item.name === "fc_login"));
  const replayUrl = new URL(callback);
  require(
    (await api(replay, replayUrl.pathname + replayUrl.search)).status === 401,
  );
  await replay.close();
  stage = "explicit synthetic enrollment control";
  control("enroll");
  stage = "A B tenant option refresh";
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await page
    .getByRole("option", { name: "Harbor", exact: true })
    .waitFor({ state: "attached" });
  stage = "A B tenant membership inventory";
  const items = (await api(page, "/api/v1/tenants")).data.items;
  require(items.length === 2);
  const a = items.find((t) => t.slug === "fincopilot").id,
    b = items.find((t) => t.slug === "harbor-review").id;
  if (input.demo_matrix === true) {
    control("presentation_available", { enabled: true });
    const { verifyDemoMatrix } = await import("./demo-matrix.mjs");
    await c.close();
    require(
      Boolean(input.native_matrix) ===
        Boolean(process.env.FINCOPILOT_MATRIX_DISPLAY),
    );
    const rows = [];
    for (const [index, persona] of input.personas.entries()) {
      const { dashboardContext, dashboardPage } = await freshDashboard(
        principal,
        a,
        "-matrix-" + index,
      );
      try {
        const result = await verifyDemoMatrix(dashboardPage, {
          stage: (value) => {
            stage = value;
          },
          origin,
          api,
          session,
          proofs,
          tenant: a,
          persona,
        });
        rows.push(...result);
        require(serverFailures.length === 0 && clientErrors.length === 0);
      } finally {
        await dashboardContext.close();
      }
    }
    process.stdout.write(JSON.stringify({ demo_matrix: rows }));
    break browserRun;
  }
  let publicBrandEvidence;
  if (input.public_brand === true) {
    publicBrandEvidence = await verifyPublicBrand({
      page,
      origin,
      api,
      session,
      control,
      context,
      tenants: [
        { id: a, slug: "fincopilot" },
        { id: b, slug: "harbor-review" },
      ],
      authenticate: async (target) => {
        await target.locator("#username").fill("demo");
        await target.locator("#password").fill(input.password);
        await target.locator("#kc-login").click();
      },
      stage: (value) => {
        stage = value;
      },
      screenshot:
        typeof input.diagnostic_path === "string"
          ? async (locator, label) => {
              await locator.screenshot({
                path: join(dirname(input.diagnostic_path), label + ".png"),
              });
            }
          : undefined,
    });
    require(publicBrandEvidence.passed === true);
  }
  stage = "A B tenant selection request";
  let active = await choose(page, a);
  stage = "concurrent explicitly selected session reads";
  await parallelSessions(page, active);
  stage = "A B selected session rotation";
  require(
    active.user.id === principal &&
      active.session_generation !== initial.session_generation &&
      active.csrf_token !== initial.csrf_token,
  );
  stage = "A B selected tenant settings positive";
  require(
    (
      await api(page, `/api/v1/tenants/${a}/settings`, {
        headers: proofs(active, a),
      })
    ).status === 200,
  );
  stage = "A B selected tenant mismatched selector denied";
  require(
    (
      await api(page, `/api/v1/tenants/${a}/settings`, {
        headers: proofs(active, b),
      })
    ).status === 404,
  );
  stage = "A B unselected tenant settings denied";
  require(
    (
      await api(page, `/api/v1/tenants/${b}/settings`, {
        headers: proofs(active, b),
      })
    ).status === 404,
  );
  stage = "A B missing CSRF denied";
  require(
    (
      await api(page, "/api/auth/tenant", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          tenant_id: b,
          session_generation: active.session_generation,
        }),
      })
    ).status === 403,
  );
  const old = active;
  stage = "A B second tenant selection";
  active = await choose(page, b);
  require(
    active.user.id === principal &&
      active.session_generation !== old.session_generation,
  );
  require(
    (
      await api(page, `/api/v1/tenants/${a}/settings`, {
        headers: proofs(old, a),
      })
    ).status === 409,
  );
  stage = "admin and feature cannot open financial fallback";
  for (const path of ["/api/v1/accounts", "/api/v1/transactions"]) {
    const response = await api(page, path + "?mode=unified", {
      headers: proofs(active, b),
    });
    stage =
      "empty admin financial " +
      path.split("/").at(-1) +
      " HTTP " +
      response.status;
    require(
      response.status === 200 &&
        Array.isArray(response.data) &&
        response.data.length === 0,
    );
  }
  stage = "tenant scoped workspace creation selectors and settings";
  active = await choose(page, a);
  const spaces = [];
  for (const [kind, name] of [
    ["personal", "Synthetic Personal"],
    ["household", "Synthetic Household"],
    ["business", "Synthetic Business One"],
    ["business", "Synthetic Business Two"],
  ]) {
    stage = "workspace creation " + kind;
    await page.goto(origin + "/onboarding");
    await page
      .getByLabel("Financial context", { exact: true })
      .selectOption(kind);
    await page
      .getByLabel(
        `${kind === "personal" ? "Personal" : kind === "household" ? "Household" : "Business"} workspace name`,
        { exact: true },
      )
      .fill(name);
    await page
      .getByRole("button", { name: "Create workspace", exact: true })
      .click();
    await page
      .getByRole("heading", { name: "Explore your demo", exact: true })
      .waitFor();
    await page
      .getByRole("button", { name: "Continue without demo", exact: true })
      .click();
    await page.waitForURL(origin + "/today");
    await page
      .locator("#workspace-scope-note")
      .filter({ hasText: name })
      .waitFor();
  }
  active = await session(page);
  const list = await api(page, "/api/v1/workspaces", {
    headers: proofs(active, a),
  });
  require(
    list.status === 200 && list.data.items.length === 4 && !list.data.has_more,
  );
  spaces.push(...list.data.items);
  require(
    spaces.every((w) => w.tenant_id === a && w.role === "Owner") &&
      spaces
        .filter((w) => w.type === "business")
        .every((w) => w.business.verification_status === "unverified"),
  );
  await page.getByLabel("Workspace", { exact: true }).selectOption("unified");
  await page
    .locator("#workspace-scope-note")
    .filter({ hasText: "4 authorized spaces" })
    .waitFor();
  await page
    .getByLabel("Workspace", { exact: true })
    .selectOption(spaces[0].id);
  stage = "principal presentation persistence real identity and PostgreSQL";
  const startingPresentation = await api(page, "/api/v1/users/me/presentation");
  require(
    startingPresentation.status === 200 &&
      startingPresentation.data.principal_id === principal &&
      Number.isSafeInteger(startingPresentation.data.revision),
  );
  const startingPresentationRevision = startingPresentation.data.revision;
  await page.goto(origin + "/settings");
  await page.getByLabel("Preferred presentation").selectOption("CLASSIC");
  await page
    .getByRole("button", { name: "Save presentation", exact: true })
    .click();
  await page
    .getByText("Presentation preference saved.", { exact: true })
    .waitFor();
  const savedPresentation = await api(page, "/api/v1/users/me/presentation");
  require(
    savedPresentation.status === 200 &&
      savedPresentation.data.choice === "CLASSIC" &&
      savedPresentation.data.revision === startingPresentationRevision + 1,
  );
  const currentSession = await session(page);
  require(
    (
      await api(page, "/api/v1/users/me/presentation", {
        method: "PATCH",
        headers: {
          "Content-Type": "application/json",
          "X-Preference-Principal": currentSession.user.id,
        },
        body: JSON.stringify({
          choice: null,
          expected_revision: savedPresentation.data.revision,
        }),
      })
    ).status === 403,
  );
  for (const [principalBinding, revision] of [
    [currentSession.user.id, startingPresentationRevision],
    [a, savedPresentation.data.revision],
  ]) {
    require(
      (
        await api(page, "/api/v1/users/me/presentation", {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
            "X-Preference-Principal": principalBinding,
            "X-CSRF-Token": currentSession.csrf_token,
          },
          body: JSON.stringify({ choice: null, expected_revision: revision }),
        })
      ).status === 409,
    );
  }
  await page.reload();
  await page.getByLabel("Preferred presentation").waitFor();
  require(
    (await page.getByLabel("Preferred presentation").inputValue()) ===
      "CLASSIC",
  );
  active = await choose(page, b);
  require(
    (await api(page, "/api/v1/users/me/presentation")).data.choice ===
      "CLASSIC",
  );
  active = await choose(page, a);
  require(
    (await api(page, "/api/v1/users/me/presentation")).data.revision ===
      savedPresentation.data.revision,
  );
  stage = "tenant scoped workspace settings resume";
  await page.goto(origin + "/settings/workspace");
  await page
    .getByLabel("Workspace name", { exact: true })
    .fill("Synthetic Renamed");
  await page.getByRole("button", { name: "Save changes", exact: true }).click();
  await page.getByText("Workspace saved.", { exact: true }).waitFor();
  stage = "workspace stale version denial";
  const staleUpdate = await api(page, "/api/v1/workspaces/" + spaces[0].id, {
    method: "PATCH",
    headers: { ...proofs(active, a), "Content-Type": "application/json" },
    body: JSON.stringify({ version: 1, name: "Lost update" }),
  });
  require(staleUpdate.status === 409);
  await page
    .getByLabel("Workspace name", { exact: true })
    .fill("Private unsaved A draft");
  stage = "healthy periodic workspace proof preserves draft and scroll";
  await page.setViewportSize({ width: 1280, height: 500 });
  const workspaceDraft = await page
    .getByLabel("Workspace name", { exact: true })
    .elementHandle();
  const tenantView = await page.locator(".tenant-theme").elementHandle();
  await page.evaluate(() =>
    window.scrollTo(0, document.documentElement.scrollHeight),
  );
  const workspaceScroll = await page.evaluate(() => scrollY);
  require(workspaceScroll > 100);
  await page.waitForTimeout(32000);
  require(await workspaceDraft.evaluate((element) => element.isConnected));
  require(await tenantView.evaluate((element) => element.isConnected));
  require(
    (await page.getByLabel("Workspace name", { exact: true }).inputValue()) ===
      "Private unsaved A draft",
  );
  require(
    Math.abs((await page.evaluate(() => scrollY)) - workspaceScroll) <= 2,
  );
  stage = "workspace tenant switch clears draft";
  const proofA = active;
  active = await choose(page, b);
  await page
    .getByRole("heading", { name: "No workspace yet", exact: true })
    .waitFor();
  require(
    !(await page.locator("body").innerText()).includes(
      "Private unsaved A draft",
    ),
  );
  require(
    (await api(page, "/api/v1/workspaces", { headers: proofs(active, b) })).data
      .items.length === 0,
  );
  for (const id of [spaces[0].id, crypto.randomUUID()]) {
    require(
      (
        await api(page, "/api/v1/workspaces/" + id, {
          headers: proofs(active, b),
        })
      ).status === 404,
    );
    require(
      (
        await api(page, "/api/v1/workspaces/" + id, {
          method: "PATCH",
          headers: { ...proofs(active, b), "Content-Type": "application/json" },
          body: JSON.stringify({ version: 2, name: "Denied" }),
        })
      ).status === 404,
    );
  }
  require(
    (
      await api(page, "/api/v1/workspaces/" + spaces[0].id, {
        headers: proofs(proofA, a),
      })
    ).status === 409,
  );
  require(
    (
      await api(
        page,
        "/api/v1/workspaces/scope?mode=unified&workspace_id=" + spaces[0].id,
        { headers: proofs(active, b) },
      )
    ).status === 404,
  );
  await page.goto(origin + "/onboarding");
  await page
    .getByLabel("Personal workspace name", { exact: true })
    .fill("Synthetic Harbor Only");
  await page
    .getByRole("button", { name: "Create workspace", exact: true })
    .click();
  await page
    .getByRole("heading", { name: "Explore your demo", exact: true })
    .waitFor();
  await page
    .getByRole("button", { name: "Continue without demo", exact: true })
    .click();
  await page.waitForURL(origin + "/today");
  await page
    .locator("#workspace-scope-note")
    .filter({ hasText: "Synthetic Harbor Only" })
    .waitFor();
  require(
    (await api(page, "/api/v1/workspaces", { headers: proofs(active, b) })).data
      .items.length === 1,
  );
  active = await choose(page, a);
  await page.goto(origin + "/settings/workspace");
  await page
    .getByLabel("Workspace", { exact: true })
    .selectOption(spaces[0].id);
  await page.getByLabel("Workspace name", { exact: true }).waitFor();
  require(
    (await page.getByLabel("Workspace name", { exact: true }).inputValue()) ===
      "Synthetic Renamed",
  );
  stage = "explicit purpose consent before isolated financial fixture";
  active = await session(page);
  const beforeConsent = await api(page, "/api/v1/consents", {
    headers: proofs(active, a),
  });
  require(
    beforeConsent.status === 200 && beforeConsent.data.items.length === 0,
  );
  const explicitConsent = await api(page, "/api/v1/consents", {
    method: "POST",
    headers: { ...proofs(active, a), "Content-Type": "application/json" },
    body: JSON.stringify({
      workspace_id: spaces[0].id,
      purpose: "financial_data",
      policy_version: "phase0-synthetic-v1",
    }),
  });
  require(
    explicitConsent.status === 200 &&
      explicitConsent.data.workspace_id === spaces[0].id &&
      explicitConsent.data.purpose === "financial_data" &&
      explicitConsent.data.revoked_at === null,
  );
  stage = "actual tenant scoped financial API and source privacy";
  control("seed_finance", { workspace: spaces[0].id });
  await verifyPrivacyLifecycle({
    page,
    origin,
    password: input.password,
    workspace: spaces[0].id,
    require,
    stage: (value) => {
      stage = value;
    },
  });
  active = await session(page);
  const accountRows = await api(page, "/api/v1/accounts?mode=unified", {
    headers: proofs(active, a),
  });
  require(
    accountRows.status === 200 &&
      accountRows.data.length === 1 &&
      accountRows.data[0].tenant_id === a,
  );
  const financial = await api(page, "/api/v1/transactions?mode=unified", {
    headers: proofs(active, a),
  });
  require(
    financial.status === 200 &&
      financial.data.length === 1 &&
      financial.data[0].amount.amount_minor === "-9007199254740993",
  );
  const financialId = financial.data[0].id;
  const observed = await api(
    page,
    "/api/v1/accounts/" + accountRows.data[0].id + "/balances?mode=unified",
    { headers: proofs(active, a) },
  );
  require(
    observed.status === 200 &&
      observed.data[0].available === null &&
      observed.data[0].observed_at === null &&
      observed.data[0].current.amount_minor === "100",
  );
  const interpreted = await api(
    page,
    "/api/v1/transactions/" + financialId + "/classification?mode=unified",
    {
      method: "POST",
      headers: { ...proofs(active, a), "Content-Type": "application/json" },
      body: JSON.stringify({
        source_revision: 1,
        classification_revision: 0,
        purpose: "personal",
        economic_type: "expense",
        tax_review_status: "not_reviewed",
      }),
    },
  );
  require(
    interpreted.status === 200 &&
      interpreted.data.classification.provenance === "user_confirmed" &&
      interpreted.data.amount.amount_minor === "-9007199254740993",
  );
  stage = "P2-16 actual personal source observations, not available cash";
  await page.goto(origin + "/today");
  await page
    .getByRole("heading", { name: "Your account snapshot.", exact: true })
    .waitFor();
  await page
    .locator(".today-cash-grid")
    .getByText("1.00 USD", { exact: true })
    .waitFor();
  await page.getByText("Freshness unverified", { exact: true }).waitFor();
  await page.getByText("Observation time unknown", { exact: true }).waitFor();
  await page.getByText("−90071992547409.93 USD", { exact: true }).waitFor();
  await page
    .getByRole("heading", { name: "Cash, debt & coverage", exact: true })
    .waitFor();
  const availableMetric = page.locator(".today-metric").filter({
    has: page.getByRole("heading", { name: "Available cash", exact: true }),
  });
  await availableMetric.getByText("Unknown", { exact: true }).waitFor();
  require(
    (await availableMetric.getByText("1.00 USD", { exact: true }).count()) ===
      0,
  );
  await page
    .getByRole("heading", { name: "Safe to Spend", exact: true })
    .waitFor();
  stage = "P2-16 populated Today survives actual periodic authority checks";
  const populatedToday = await page
    .getByRole("heading", { name: "Cash, debt & coverage", exact: true })
    .elementHandle();
  const populatedTheme = await page.locator(".tenant-theme").elementHandle();
  await page.waitForTimeout(32000);
  require(await populatedToday.evaluate((element) => element.isConnected));
  require(await populatedTheme.evaluate((element) => element.isConnected));
  require(
    (await page
      .getByRole("heading", { name: "Organization unavailable", exact: true })
      .count()) === 0,
  );
  require(
    (await page
      .getByRole("heading", { name: "Verifying your session", exact: true })
      .count()) === 0,
  );
  require(
    (await availableMetric.getByText("Unknown", { exact: true }).count()) === 1,
  );
  const classicPresentation = await financialPresentation(page, "Classic");
  stage = "P2-27 protected isolated cutover and existing principal default";
  control("presentation_available", { enabled: true });
  await page.goto(origin + "/settings");
  await page.waitForFunction(() => {
    const option = document.querySelector(
      '#presentation-choice option[value="MODERN"]',
    );
    return option && !option.disabled;
  });
  const existingDefault = await api(page, "/api/v1/users/me/presentation");
  require(
    existingDefault.status === 200 &&
      existingDefault.data.default_mode === "CLASSIC" &&
      existingDefault.data.choice === "CLASSIC",
  );
  const classicDetail = await api(
    page,
    "/api/v1/financial/transactions/" + financialId + "?mode=unified",
    { headers: proofs(await session(page), a) },
  );
  require(classicDetail.status === 200);
  stage = "P2-27 actual saved Modern preference and reload";
  await page.getByLabel("Preferred presentation").selectOption("MODERN");
  await page
    .getByRole("button", { name: "Save presentation", exact: true })
    .click();
  await page
    .getByText("Presentation preference saved.", { exact: true })
    .waitFor();
  await page.reload();
  const modernNav = page.getByRole("navigation", {
    name: "Modern perspectives",
    exact: true,
  });
  await modernNav.waitFor();
  const modernPreference = await api(page, "/api/v1/users/me/presentation");
  require(
    modernPreference.status === 200 &&
      modernPreference.data.choice === "MODERN" &&
      modernPreference.data.effective_mode === "MODERN" &&
      modernPreference.data.principal_id === principal,
  );
  stage = "P2-27 actual Present and Past canonical financial parity";
  await modernNav.getByRole("link", { name: "Present", exact: true }).click();
  await page
    .getByRole("heading", { name: "Cash, debt & coverage", exact: true })
    .waitFor();
  await page.getByText("−90071992547409.93 USD", { exact: true }).waitFor();
  require(
    (await financialPresentation(page, "Modern")) === classicPresentation,
  );
  stage = "P2-27 actual Past canonical financial parity";
  await modernNav.getByRole("link", { name: "Past", exact: true }).click();
  await page.getByText("−90071992547409.93 USD", { exact: true }).waitFor();
  const canonicalDetailLink = page.locator(
    `a[href="/transactions/${financialId}"]`,
  );
  await canonicalDetailLink.waitFor();
  await canonicalDetailLink.click();
  await page
    .getByRole("region", { name: "Transaction details", exact: true })
    .getByText(/Bank amount:.*90071992547409\.93 USD/)
    .waitFor();
  const modernDetail = await api(
    page,
    "/api/v1/financial/transactions/" + financialId + "?mode=unified",
    { headers: proofs(await session(page), a) },
  );
  require(
    modernDetail.status === 200 &&
      JSON.stringify(modernDetail.data) === JSON.stringify(classicDetail.data),
  );
  stage = "P2-27 unavailable Modern retains choice and falls back";
  control("presentation_available", { enabled: false });
  await page.goto(origin + "/settings");
  await page
    .getByText(
      "MODERN is unavailable. CLASSIC is shown; your saved choice is retained.",
      { exact: true },
    )
    .waitFor();
  const fallback = await api(page, "/api/v1/users/me/presentation");
  require(
    fallback.status === 200 &&
      fallback.data.choice === "MODERN" &&
      fallback.data.effective_mode === "CLASSIC" &&
      fallback.data.fallback_reason === "modern_unavailable" &&
      fallback.data.revision === modernPreference.data.revision,
  );
  require((await modernNav.count()) === 0);
  stage = "P2-27 restored rollout preserves Modern selection";
  control("presentation_available", { enabled: true });
  await page.reload();
  await modernNav.waitFor();
  require(
    (await api(page, "/api/v1/users/me/presentation")).data.choice === "MODERN",
  );
  // The rest of the existing regression keeps its original Classic rendering.
  await page.getByLabel("Preferred presentation").selectOption("CLASSIC");
  await page
    .getByRole("button", { name: "Save presentation", exact: true })
    .click();
  await page
    .getByText("Presentation preference saved.", { exact: true })
    .waitFor();
  await page.goto(origin + "/today");
  await page
    .getByRole("heading", { name: "Cash, debt & coverage", exact: true })
    .waitFor();
  stage = "P2-16 actual household selection cannot inherit personal records";
  await page
    .getByLabel("Workspace", { exact: true })
    .selectOption(spaces[1].id);
  await page
    .getByRole("heading", { name: "Your household, in view.", exact: true })
    .waitFor();
  await page
    .getByRole("heading", {
      name: "A clearer picture starts with your accounts",
      exact: true,
    })
    .waitFor();
  require((await page.getByText("1.00 USD", { exact: true }).count()) === 0);
  require(
    (await page
      .getByText("−90071992547409.93 USD", { exact: true })
      .count()) === 0,
  );
  stage = "P1-20 actual account detail and unknown balance";
  await page.goto(origin + "/accounts/" + accountRows.data[0].id);
  await page
    .getByRole("heading", { name: "Balance observations", exact: true })
    .waitFor();
  await page.getByText(/available: Unknown.*observed: Unknown/).waitFor();
  stage = "P1-20 database-backed history and exact bank money";
  await page.goto(origin + "/transactions");
  await page.getByText("−90071992547409.93 USD", { exact: true }).waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  require(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  );
  await page.setViewportSize({ width: 1440, height: 950 });
  await page.getByLabel("Merchant search").fill("absent synthetic merchant");
  await page
    .getByRole("button", { name: "Apply filters", exact: true })
    .click();
  await page
    .getByText("No matching transactions in this window.", { exact: true })
    .waitFor();
  await page.getByLabel("Merchant search").fill("");
  await page
    .getByRole("button", { name: "Apply filters", exact: true })
    .click();
  await page.getByText("−90071992547409.93 USD", { exact: true }).waitFor();
  stage = "P1-20 explicit category save with keyboard";
  const editableRecord = await api(
    page,
    "/api/v1/financial/transactions/" + financialId + "?mode=unified",
    { headers: proofs(active, a) },
  );
  require(editableRecord.status === 200);
  stage =
    "P1-20 category revision " +
    (editableRecord.data.category_revision === null
      ? "unavailable"
      : "available");
  require(editableRecord.data.category_revision !== null);
  stage = "P1-20 source history identity contract";
  const bankIdentity = await api(
    page,
    "/api/v1/financial/transactions/" + financialId + "/history?mode=unified",
    { headers: proofs(active, a) },
  );
  require(
    bankIdentity.status === 200 &&
      bankIdentity.data.tenant_id === a &&
      bankIdentity.data.items.every(
        (row) => row.id === financialId && row.tenant_id === a,
      ),
  );
  await page.goto(origin + "/transactions/" + financialId);
  stage = "P1-20 standalone transaction heading";
  await page
    .getByRole("heading", { name: "Transaction", exact: true })
    .waitFor();
  stage = "P1-20 standalone transaction category control";
  await page
    .getByRole("combobox", { name: "Internal category", exact: true })
    .waitFor();
  require(
    await page
      .getByRole("combobox", { name: "Internal category", exact: true })
      .isEnabled(),
  );
  stage = "P1-20 choosing category";
  await page
    .getByRole("combobox", { name: "Internal category", exact: true })
    .selectOption("expenses.equipment");
  stage = "P1-20 keyboard category submit";
  const categorySaved = page.waitForResponse((r) =>
    new URL(r.url()).pathname.endsWith(
      "/financial/transactions/" + financialId + "/category",
    ),
  );
  await page
    .getByRole("button", { name: "Save category", exact: true })
    .focus();
  await page.keyboard.press("Enter");
  stage = "P1-20 category save response";
  require((await categorySaved).status() === 200);
  stage = "P1-20 allocation validation and atomic purpose save";
  await page.getByLabel("Update allocations with this purpose").check();
  await page
    .getByRole("combobox", { name: "Transaction purpose", exact: true })
    .selectOption("personal");
  await page
    .getByLabel("Allocation amount 1 (USD)", { exact: true })
    .fill("-0.01");
  const rejectedParts = page.waitForResponse((r) =>
    new URL(r.url()).pathname.endsWith(
      "/financial/transactions/" + financialId + "/purpose",
    ),
  );
  await page.getByRole("button", { name: "Save purpose", exact: true }).click();
  require((await rejectedParts).status() === 422);
  await page.getByRole("alert").filter({ hasText: "exactly match" }).waitFor();
  await page
    .getByLabel("Allocation amount 1 (USD)", { exact: true })
    .fill("-90071992547409.93");
  const purposeSaved = page.waitForResponse((r) =>
    new URL(r.url()).pathname.endsWith(
      "/financial/transactions/" + financialId + "/purpose",
    ),
  );
  await page.getByRole("button", { name: "Save purpose", exact: true }).click();
  const savedPurpose = await purposeSaved;
  require(
    savedPurpose.status() === 200 &&
      (await savedPurpose.json()).transaction.amount.amount_minor ===
        "-9007199254740993",
  );
  stage = "P1-20 concurrent category correction preserves draft on conflict";
  const beforeConflict = await api(
    page,
    "/api/v1/financial/transactions/" + financialId + "?mode=unified",
    { headers: proofs(active, a) },
  );
  require(beforeConflict.status === 200);
  const intervening = await api(
    page,
    "/api/v1/financial/transactions/" + financialId + "/category?mode=unified",
    {
      method: "POST",
      headers: { ...proofs(active, a), "Content-Type": "application/json" },
      body: JSON.stringify({
        source_revision: 1,
        classification_revision: 1,
        category_revision: beforeConflict.data.category_revision,
        category_code: "expenses.food.groceries",
        request_id: crypto.randomUUID(),
      }),
    },
  );
  require(intervening.status === 200);
  await page
    .getByRole("combobox", { name: "Internal category", exact: true })
    .selectOption("expenses.software");
  const conflicted = page.waitForResponse((r) =>
    new URL(r.url()).pathname.endsWith(
      "/financial/transactions/" + financialId + "/category",
    ),
  );
  await page
    .getByRole("button", { name: "Save category", exact: true })
    .click();
  require((await conflicted).status() === 409);
  await page
    .getByRole("alert")
    .filter({ hasText: "Your draft was kept" })
    .waitFor();
  require(
    (await page
      .getByRole("combobox", { name: "Internal category", exact: true })
      .inputValue()) === "expenses.software",
  );
  await page
    .getByRole("button", { name: "Cancel category", exact: true })
    .click();
  require(
    (await page
      .getByRole("combobox", { name: "Internal category", exact: true })
      .inputValue()) === "expenses.equipment",
  );
  stage = "P1-20 foreign tenant cannot read stored history or source revisions";
  active = await choose(page, b);
  for (const suffix of ["", "/history"]) {
    require(
      (
        await api(
          page,
          "/api/v1/financial/transactions/" +
            financialId +
            suffix +
            "?mode=unified",
          { headers: proofs(active, b) },
        )
      ).status === 404,
    );
  }
  require(
    (
      await api(page, "/api/v1/transactions?mode=unified", {
        headers: proofs(active, b),
      })
    ).data.length === 0,
  );
  require(
    (
      await api(page, "/api/v1/transactions/" + financialId + "?mode=unified", {
        headers: proofs(active, b),
      })
    ).status === 404,
  );
  active = await choose(page, a);
  require(
    (
      await api(page, "/api/v1/transactions/" + financialId + "?mode=unified", {
        headers: proofs(active, a),
      })
    ).data.amount.amount_minor === "-9007199254740993",
  );
  stage = "P1-20 actual Mock connect and verified account import";
  await page.goto(origin + "/accounts");
  await page
    .getByLabel("I authorize this synthetic connection attempt.", {
      exact: true,
    })
    .check();
  await page
    .getByRole("button", { name: "Connect demo bank", exact: true })
    .click();
  await page
    .getByRole("dialog")
    .getByRole("button", { name: "Verify demo accounts", exact: true })
    .click();
  const discovered = page.waitForResponse((r) =>
    new URL(r.url()).pathname.startsWith("/api/v1/account-discovery/"),
  );
  await page
    .getByRole("button", { name: "Set up verified accounts", exact: true })
    .click();
  const discoveredResponse = await discovered;
  require(discoveredResponse.status() === 200);
  const discoveredRows = (await discoveredResponse.json()).items;
  require(
    discoveredRows.length === 2 && discoveredRows.every((r) => r.account_id),
  );
  active = await session(page);
  const importedAccount = await api(
    page,
    "/api/v1/accounts/" + discoveredRows[0].account_id + "?mode=unified",
    { headers: proofs(active, a) },
  );
  require(importedAccount.status === 200);
  const lifecycles = await api(
    page,
    "/api/v1/connections?workspace_id=" + spaces[0].id + "&limit=50",
    { headers: proofs(active, a) },
  );
  require(lifecycles.status === 200);
  const importedIndex = lifecycles.data.findIndex(
    (r) => r.id === importedAccount.data.connection_id,
  );
  require(importedIndex >= 0);
  stage = "P1-20 actual Mock repair and disconnect preserve unrelated history";
  await page.goto(origin + "/connections");
  const connectionCard = page.getByRole("article", {
    name: "Connection " + (importedIndex + 1),
    exact: true,
  });
  await connectionCard
    .getByLabel("I authorize repair of this synthetic connection.", {
      exact: true,
    })
    .check();
  await connectionCard
    .getByRole("button", { name: "Repair connection", exact: true })
    .click();
  const repaired = page.waitForResponse(
    (r) =>
      new URL(r.url()).pathname.includes("/repair/") &&
      new URL(r.url()).pathname.endsWith("/complete"),
  );
  await connectionCard
    .getByRole("button", { name: "Verify Mock repair", exact: true })
    .click();
  require((await repaired).status() === 200);
  const disconnected = page.waitForResponse((r) =>
    new URL(r.url()).pathname.endsWith(
      "/connections/" + importedAccount.data.connection_id + "/disconnect",
    ),
  );
  await connectionCard
    .getByRole("button", { name: "Disconnect in this app", exact: true })
    .click();
  require((await disconnected).status() === 200);
  const retained = await api(
    page,
    "/api/v1/financial/transactions/" + financialId + "?mode=unified",
    { headers: proofs(active, a) },
  );
  require(
    retained.status === 200 &&
      retained.data.transaction.amount.amount_minor === "-9007199254740993",
  );
  stage = "P1-20 recipient registration without implicit enrollment";
  const recipientContext = await context(),
    recipientPage = await recipientContext.newPage();
  await recipientPage.goto(origin + "/api/auth/login?mode=register");
  for (const [id, value] of [
    ["username", input.username + "-business"],
    ["email", input.username + "-business@example.invalid"],
    ["firstName", "Synthetic"],
    ["lastName", "Business Recipient"],
    ["password", input.registration_password],
    ["password-confirm", input.registration_password],
  ])
    if (await recipientPage.locator("#" + id).count())
      await recipientPage.locator("#" + id).fill(value);
  await recipientPage.locator('input[type="submit"]').click();
  await recipientPage.waitForURL(origin + "/today", { timeout: 15000 });
  await recipientPage
    .getByRole("heading", { name: "No organization access yet" })
    .waitFor();
  const unenrolled = await session(recipientPage);
  require(
    unenrolled.active_tenant === null &&
      (await api(recipientPage, "/api/v1/tenants")).data.items.length === 0,
  );
  stage = "P2-27 actual new principal Modern account default";
  const recipientDefault = await api(
    recipientPage,
    "/api/v1/users/me/presentation",
  );
  require(
    recipientDefault.status === 200 &&
      recipientDefault.data.choice === null &&
      recipientDefault.data.revision === 0 &&
      recipientDefault.data.default_mode === "MODERN" &&
      recipientDefault.data.effective_mode === "MODERN" &&
      recipientDefault.data.modern_available === true &&
      recipientDefault.data.principal_id === unenrolled.user.id,
  );
  const sharedBusiness = spaces.find((w) => w.type === "business");
  require(sharedBusiness);
  stage = "P1-20 synthetic Owner grant for actual Accountant recipient";
  control("share_business", {
    workspace: spaces[0].id,
    business: sharedBusiness.id,
    recipient: unenrolled.user.id,
  });
  await recipientPage.goto(
    origin + "/business-shares?business=" + sharedBusiness.id,
  );
  const grantedResponse = recipientPage.waitForResponse(
    (response) =>
      new URL(response.url()).pathname ===
        "/api/v1/analytics/recipient/summary" &&
      response.request().method() === "POST",
  );
  const recipientSession = await choose(recipientPage, a);
  stage = "P1-20 real permitted business list and strict eight fields";
  const permitted = await api(
    recipientPage,
    "/api/v1/business-projections?business_id=" + sharedBusiness.id,
    { headers: proofs(recipientSession, a) },
  );
  require(
    permitted.status === 200 &&
      permitted.data.items.length === 1 &&
      permitted.data.next_offset === null,
  );
  const businessEntry = permitted.data.items[0];
  require(
    Object.keys(businessEntry).sort().join(",") ===
      [
        "id",
        "business_id",
        "amount_minor",
        "currency",
        "currency_exponent",
        "date",
        "merchant",
        "purpose",
      ]
        .sort()
        .join(","),
  );
  require(
    businessEntry.amount_minor === "-84000" &&
      businessEntry.purpose === "business",
  );
  stage = "P2-17 actual granted expense summary and minimized evidence";
  const summaryResponse = await grantedResponse;
  stage = "P2-17 recipient summary HTTP " + summaryResponse.status();
  require(summaryResponse.status() === 200);
  const summaryRequest = summaryResponse.request().postDataJSON();
  stage = "P2-17 recipient summary exact selected page request";
  require(
    summaryRequest.business_id === sharedBusiness.id &&
      JSON.stringify(summaryRequest.projection_ids) ===
        JSON.stringify([businessEntry.id]),
  );
  const granted = await summaryResponse.json();
  stage = "P2-17 recipient summary outer envelope keys";
  require(
    Object.keys(granted).sort().join(",") ===
      ["data", "evidence", "scope_key", "cache_key"].sort().join(","),
  );
  const grantedStatus = ["ready", "withheld"].includes(granted.data?.status)
    ? granted.data.status
    : "invalid";
  const grantedReason =
    granted.data?.reason === null
      ? "none"
      : ["unproven_overlap", "canonical_proof_unavailable"].includes(
            granted.data?.reason,
          )
        ? granted.data.reason
        : "invalid";
  stage =
    "P2-17 recipient summary state " +
    grantedStatus +
    " reason " +
    grantedReason;
  require(
    granted.data.status === "ready" &&
      granted.data.reason === null &&
      granted.data.metric === "granted_business_expenses_v1" &&
      granted.data.coverage === "selected_grants_only",
  );
  const grantedCounts = [
    granted.data.items,
    granted.data.totals,
    granted.evidence,
  ].map((value) => (Array.isArray(value) ? value.length : -1));
  stage =
    "P2-17 recipient summary item total evidence counts " +
    grantedCounts.join(" ");
  require(
    granted.data.items.length === 1 &&
      granted.data.totals.length === 1 &&
      granted.evidence.length === 1,
  );
  stage = "P2-17 recipient summary strict eight field parity";
  require(
    Object.keys(granted.data.items[0]).sort().join(",") ===
      Object.keys(businessEntry).sort().join(",") &&
      Object.keys(businessEntry).every(
        (key) => granted.data.items[0][key] === businessEntry[key],
      ),
  );
  stage = "P2-17 recipient summary evidence field keys";
  require(
    Object.keys(granted.evidence[0]).sort().join(",") ===
      ["kind", "object_id", "scope_key", "revision"].sort().join(","),
  );
  stage = "P2-17 recipient summary evidence identity and scope";
  require(
    granted.evidence[0].kind === "recipient" &&
      granted.evidence[0].object_id === businessEntry.id &&
      granted.evidence[0].scope_key === granted.scope_key,
  );
  stage = "P2-17 recipient summary exact positive total shape";
  require(
    granted.data.totals[0].amount_minor === "84000" &&
      granted.data.totals[0].currency === "USD" &&
      granted.data.totals[0].business_id === sharedBusiness.id &&
      granted.data.totals[0].count === 1,
  );
  const grantedRegion = recipientPage.getByRole("region", {
    name: "Granted business activity",
    exact: true,
  });
  stage = "P2-17 recipient summary rendered total card";
  await grantedRegion
    .getByRole("article", { name: "Granted portions · USD", exact: true })
    .getByText("840.00 USD", { exact: true })
    .waitFor();
  stage = "P2-17 recipient summary rendered partial disclosure";
  require(
    await grantedRegion
      .getByText(
        "Selected granted portions on this page. This is a partial view.",
        { exact: true },
      )
      .isVisible(),
  );
  stage = "P2-17 recipient summary no Owner source links";
  require(
    (await recipientPage
      .locator('a[href^="/accounts/"],a[href^="/transactions/"]')
      .count()) === 0,
  );
  stage = "P2-17 recipient summary no private source field";
  require(
    !(await grantedRegion.textContent()).includes("Synthetic hosted cash"),
  );
  stage = "P2-17 recipient summary new principal Modern navigation";
  require(
    await recipientPage
      .getByRole("navigation", { name: "Modern perspectives", exact: true })
      .isVisible(),
  );
  stage = "P1-20 actual permitted business detail after granted summary";
  await recipientPage.getByText("−840.00 USD", { exact: true }).waitFor();
  await recipientPage
    .getByRole("link", { name: "Open permitted entry", exact: true })
    .click();
  await recipientPage
    .getByRole("heading", {
      name: "Synthetic shared business merchant",
      exact: true,
    })
    .waitFor();
  require(
    await recipientPage.getByText("−840.00 USD", { exact: true }).isVisible(),
  );
  require(
    (await recipientPage
      .getByRole("button", { name: /Save|Edit|Export|Connect/ })
      .count()) === 0,
  );
  require(
    !(await recipientPage.locator("main").textContent()).includes(
      "Synthetic hosted cash",
    ),
  );
  for (const path of [
    "/accounts/" + accountRows.data[0].id,
    "/financial/transactions/" + financialId,
    "/financial/transactions/" + financialId + "/history",
  ]) {
    require(
      (
        await api(recipientPage, "/api/v1" + path + "?mode=unified", {
          headers: proofs(recipientSession, a),
        })
      ).status === 404,
    );
  }
  await verifyDataAndAccess({
    page,
    origin,
    api,
    session,
    proofs,
    tenant: a,
    workspace: spaces[0].id,
    require,
    stage: (value) => {
      stage = value;
    },
  });
  stage = "P1-20 actual privacy withdrawal denies retained source reads";
  await page.goto(origin + "/settings/privacy");
  const withdrawn = page.waitForResponse((r) =>
    new URL(r.url()).pathname.endsWith(
      "/consents/" + explicitConsent.data.id + "/revoke",
    ),
  );
  await page
    .getByRole("button", { name: "Revoke permission", exact: true })
    .click();
  require((await withdrawn).status() === 204);
  stage = "P1-20 consent withdrawal removes recipient projection";
  await recipientPage.evaluate(() => window.dispatchEvent(new Event("focus")));
  await recipientPage
    .getByRole("alert")
    .filter({ hasText: "Shared entry unavailable" })
    .waitFor();
  require(
    (await recipientPage
      .getByRole("heading", {
        name: "Synthetic shared business merchant",
        exact: true,
      })
      .count()) === 0,
  );
  const recipientAfter = await session(recipientPage);
  require(
    (
      await api(
        recipientPage,
        "/api/v1/business-projections/" + businessEntry.id,
        { headers: proofs(recipientAfter, a) },
      )
    ).status === 404,
  );
  const withdrawnList = await api(
    recipientPage,
    "/api/v1/business-projections?business_id=" + sharedBusiness.id,
    { headers: proofs(recipientAfter, a) },
  );
  require(
    withdrawnList.status === 200 && withdrawnList.data.items.length === 0,
  );
  stage = "P2-17 consent withdrawal denies previous granted summary";
  const withdrawnSummary = await api(
    recipientPage,
    "/api/v1/analytics/recipient/summary",
    {
      method: "POST",
      headers: {
        ...proofs(recipientAfter, a),
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        business_id: sharedBusiness.id,
        projection_ids: [businessEntry.id],
      }),
    },
  );
  require(withdrawnSummary.status === 404);
  await recipientPage.goto(
    origin + "/business-shares?business=" + sharedBusiness.id,
  );
  await recipientPage
    .getByText(
      "No currently granted portions on this page. This does not establish whole-business spending.",
      { exact: true },
    )
    .waitFor();
  require(
    (await recipientPage.getByText("840.00 USD", { exact: true }).count()) ===
      0,
  );
  require(
    (await recipientPage
      .getByRole("article", { name: "Shared business portion", exact: true })
      .count()) === 0,
  );
  await recipientContext.close();
  active = await session(page);
  require(
    (
      await api(
        page,
        "/api/v1/financial/transactions/" +
          financialId +
          "/history?mode=unified",
        { headers: proofs(active, a) },
      )
    ).status === 404,
  );
  await page.goto(origin + "/transactions");
  await page
    .getByText("No matching transactions in this window.", { exact: true })
    .waitFor();
  stage = "actual repository progress and persistent project feedback";
  control("seed_portal");
  stage = "portal repository snapshot rendering";
  await page.goto(origin + "/roadmap/");
  await page
    .getByRole("heading", { name: "Building Financial Copilot" })
    .waitFor();
  const projects = await api(page, "/api/v1/portal/projects");
  require(projects.status === 200 && projects.data.length === 1);
  const projectId = projects.data[0].id;
  const portalProof = await session(page);
  stage = "portal repository snapshot API";
  const repositoryProgress = await api(
    page,
    "/api/v1/portal/projects/" + projectId + "/progress",
    { headers: { "X-Session-Generation": portalProof.session_generation } },
  );
  require(repositoryProgress.status === 200);
  const actualSnapshot = repositoryProgress.data.snapshot;
  require(
    actualSnapshot.schema_version === 1 && actualSnapshot.phases.length === 9,
  );
  const actualPhase = actualSnapshot.phases.find(
    (candidate) => candidate.id === actualSnapshot.current_phase,
  );
  const expectedAcceptance = progressPresentation(actualPhase);
  stage = "portal repository snapshot rendering";
  const acceptanceCard = page.locator(".pp-stats > div").filter({
    has: page.getByText("Current phase acceptance", { exact: true }),
  });
  await acceptanceCard
    .getByText(expectedAcceptance.label, { exact: true })
    .waitFor();
  require(
    (await acceptanceCard
      .locator("strong")
      .evaluate((element) => element.childNodes[0].textContent.trim())) ===
      expectedAcceptance.value,
  );
  require(
    (await acceptanceCard.locator("em").textContent()) ===
      expectedAcceptance.suffix,
  );
  stage = "portal persistent feedback submission";
  const portalHeaders = {
    "X-Session-Generation": portalProof.session_generation,
    "X-CSRF-Token": portalProof.csrf_token,
    "Content-Type": "application/json",
  };
  const saved = await api(
    page,
    "/api/v1/portal/projects/" + projectId + "/notes",
    {
      method: "POST",
      headers: portalHeaders,
      body: JSON.stringify({
        target: "P0-07",
        kind: "customer_feedback",
        title: "Hosted persistent feedback",
        body: "Synthetic proposal only; no automatic specification change.",
        visibility: "customer",
      }),
    },
  );
  require(saved.status === 201);
  await page.reload();
  await page.getByLabel("Related to").selectOption("P0-07");
  await page
    .getByRole("heading", { name: "Hosted persistent feedback", exact: true })
    .waitFor();
  await page.getByLabel("Related to").selectOption("project");
  await page
    .getByRole("heading", { name: "Internal hosted sentinel", exact: true })
    .waitFor();
  stage = "historical roadmap task phase expansion";
  const taskPhase = phaseForTask(actualSnapshot, "P0-07");
  const phaseToggle = page.locator(
    `#phase-${taskPhase.id} > button[aria-controls="phase-body-${taskPhase.id}"]`,
  );
  if ((await phaseToggle.getAttribute("aria-expanded")) !== "true") {
    await phaseToggle.click();
  }
  const taskToggle = page.getByRole("button", {
    name: /P0-07 Financial Domain Model/,
  });
  await taskToggle.click();
  require((await phaseToggle.getAttribute("aria-expanded")) === "true");
  stage = "healthy roadmap tab return preserves draft expansion and scroll";
  await page
    .getByRole("combobox", { name: "Author", exact: true })
    .selectOption("me");
  // Wait for this filtered result before capturing scroll: a pending list
  // response changes document height independently of a tab refresh.
  await page
    .getByRole("heading", { name: "Hosted persistent feedback", exact: true })
    .waitFor();
  await page
    .getByRole("textbox", { name: "Your note", exact: true })
    .fill("Unsaved hosted roadmap draft");
  const portalDraft = await page
    .getByRole("textbox", { name: "Your note", exact: true })
    .elementHandle();
  await page.evaluate(() =>
    window.scrollTo(0, document.documentElement.scrollHeight),
  );
  const portalScroll = await page.evaluate(() => scrollY);
  stage = "portal scroll baseline";
  require(portalScroll > 500);
  const alternate = await c.newPage();
  await alternate.bringToFront();
  const verifiedPortal = page.waitForResponse(
    (r) =>
      r.url().endsWith("/portal/projects/" + projectId + "/progress") && r.ok(),
  );
  await page.bringToFront();
  await page.evaluate(() => {
    window.dispatchEvent(new Event("focus"));
    document.dispatchEvent(new Event("visibilitychange"));
  });
  await verifiedPortal;
  stage = "portal retained draft DOM";
  require(await portalDraft.evaluate((element) => element.isConnected));
  stage = "portal retained draft value";
  require(
    (await page
      .getByRole("textbox", { name: "Your note", exact: true })
      .inputValue()) === "Unsaved hosted roadmap draft",
  );
  stage = "portal retained task expansion";
  require((await taskToggle.getAttribute("aria-expanded")) === "true");
  require((await phaseToggle.getAttribute("aria-expanded")) === "true");
  stage = "portal retained author filter";
  require(
    (await page
      .getByRole("combobox", { name: "Author", exact: true })
      .inputValue()) === "me",
  );
  stage = "portal retained scroll position";
  require(Math.abs((await page.evaluate(() => scrollY)) - portalScroll) <= 2);
  await alternate.close();
  // Restore the project/internal-note view before testing an actual grant change.
  await page.getByLabel("Related to").selectOption("project");
  await page
    .getByRole("heading", { name: "Internal hosted sentinel", exact: true })
    .waitFor();
  control("portal_reviewer");
  stage = "portal internal note permission revocation";
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await page
    .getByRole("heading", { name: "Internal hosted sentinel", exact: true })
    .waitFor({ state: "hidden" });
  await page.getByText("Your note", { exact: true }).waitFor();
  require(
    (await page
      .getByRole("heading", { name: "Internal hosted sentinel", exact: true })
      .count()) === 0,
  );
  await page.getByLabel("Related to").selectOption("P0-07");
  await page
    .getByRole("heading", { name: "Hosted persistent feedback", exact: true })
    .waitFor();
  await page.goto(origin + "/today");
  stage = "membership revocation and tenant suspension";
  await choose(page, a);
  stage = "actual Salaried demo activation and workspace retention";
  const activateDemo = page.getByRole("button", {
    name: "Activate synthetic demo",
    exact: true,
  });
  await activateDemo.waitFor();
  await page.waitForFunction(
    () =>
      !Array.from(document.querySelectorAll("button")).find(
        (button) => button.textContent === "Activate synthetic demo",
      )?.disabled,
  );
  await page
    .getByLabel("Demo persona", { exact: true })
    .selectOption("salaried");
  let demoWorkspace;
  // Observe the user's actual verification request. An extra raw fetch here
  // would bypass the tab's scheduler and race the populated analytics read.
  const activatedScope = page
    .waitForResponse((r) => {
      const url = new URL(r.url());
      return (
        url.origin === origin &&
        url.pathname === "/api/v1/workspaces/scope" &&
        demoWorkspace &&
        url.searchParams.get("workspace_id") === demoWorkspace
      );
    })
    .then(
      (response) => ({ response }),
      () => ({ response: null }),
    );
  const activationResponse = page.waitForResponse(
    (r) =>
      r.url() === origin + "/api/v1/demo/activate" &&
      r.request().method() === "POST",
  );
  await activateDemo.click();
  const activated = await activationResponse;
  stage = "Salaried activation HTTP " + activated.status();
  require(activated.ok());
  const activatedDataset = await activated.json();
  demoWorkspace = activatedDataset.workspace_ids[0];
  stage = "Salaried returned workspace identity";
  require(typeof demoWorkspace === "string" && demoWorkspace !== spaces[0].id);
  await page.waitForFunction(
    (id) =>
      document.getElementById("workspace-choice")?.value === id &&
      document
        .getElementById("workspace-scope-note")
        ?.textContent?.includes("Owner access"),
    demoWorkspace,
  );
  const scopeResponse = (await activatedScope).response;
  stage = "Salaried actual scope response observed";
  require(scopeResponse);
  stage = "Salaried verified scope HTTP " + scopeResponse.status();
  require(scopeResponse.status() === 200);
  const demoSelected = await scopeResponse.json();
  stage = "Salaried exact authorized scope";
  require(
    demoSelected.tenant_id === a &&
      demoSelected.workspace_ids.length === 1 &&
      demoSelected.workspace_ids[0] === demoWorkspace,
  );
  stage = "Salaried populated analytics";
  await page
    .getByRole("heading", { name: "Cash, debt & coverage", exact: true })
    .waitFor();
  const periodicSession = page.waitForResponse(
    (r) =>
      r.url() === origin + "/api/auth/session" &&
      r.request().method() === "GET",
  );
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  const verifiedSession = await periodicSession;
  stage = "Salaried actual session HTTP " + verifiedSession.status();
  require(
    verifiedSession.status() === 200 &&
      (await verifiedSession.json()).active_tenant?.tenant_id === a,
  );
  await page.waitForTimeout(16000);
  stage = "Salaried selected workspace survives periodic verification";
  require(
    (await page.getByLabel("Workspace", { exact: true }).inputValue()) ===
      demoWorkspace,
  );
  stage = "Salaried workspace proof remains verified";
  require(
    !(await page.locator("#workspace-scope-note").textContent()).includes(
      "could not be verified",
    ),
  );
  stage = "Salaried organization remains selected";
  require(
    (await page.getByLabel("Organization", { exact: true }).inputValue()) === a,
  );
  stage = "Salaried route remains Today";
  require(page.url() === origin + "/today");
  stage = "P2-17 owned Salaried reset button presence";
  const resetDemo = page.getByRole("button", {
    name: "Reset this dataset",
    exact: true,
  });
  await resetDemo.waitFor({ state: "visible" });
  stage = "P2-17 owned Salaried reset button enabled";
  await page.waitForFunction(() => {
    const button = Array.from(document.querySelectorAll("button")).find(
      (button) => button.textContent === "Reset this dataset",
    );
    return button && !button.disabled;
  });
  page.once("dialog", (dialog) => dialog.accept());
  const resetResponse = page.waitForResponse(
    (response) =>
      new URL(response.url()).pathname === "/api/v1/demo/reset" &&
      response.request().method() === "POST",
  );
  stage = "P2-17 owned Salaried reset click with explicit confirmation";
  await resetDemo.click();
  stage = "P2-17 owned Salaried actual reset POST response";
  const resetResult = await resetResponse;
  stage = "P2-17 owned Salaried actual reset HTTP " + resetResult.status();
  require(resetResult.status() === 204);
  // Reset removed the selected synthetic shell. The provider deliberately
  // refuses to turn that missing remembered choice into another Owner scope.
  stage = "P2-17 completed reset removes old synthetic context option";
  await page.waitForFunction((id) => {
    const select = document.getElementById("workspace-choice");
    return (
      select &&
      !Array.from(select.options).some((option) => option.value === id)
    );
  }, demoWorkspace);
  require(
    (await page
      .locator(`#workspace-choice option[value="${demoWorkspace}"]`)
      .count()) === 0,
  );
  stage = "P2-17 completed reset leaves no selected financial context";
  require(
    (await page.getByLabel("Workspace", { exact: true }).inputValue()) === "",
  );
  stage = "P2-17 explicit surviving Owner context after reset";
  await page.waitForFunction((id) => {
    const select = document.getElementById("workspace-choice");
    return (
      select &&
      !select.disabled &&
      Array.from(select.options).some((option) => option.value === id)
    );
  }, spaces[0].id);
  await page
    .getByLabel("Workspace", { exact: true })
    .selectOption(spaces[0].id);
  stage = "P2-17 surviving manual Owner context verifies after reset";
  await page.waitForFunction(
    (id) =>
      document.getElementById("workspace-choice")?.value === id &&
      document
        .getElementById("workspace-scope-note")
        ?.textContent?.includes("Owner access"),
    spaces[0].id,
  );
  require(
    (await page.getByLabel("Workspace", { exact: true }).inputValue()) ===
      spaces[0].id,
  );
  stage = "P2-17 completed reset ready Activate button";
  await page.waitForFunction(() => {
    const button = Array.from(document.querySelectorAll("button")).find(
      (button) => button.textContent === "Activate synthetic demo",
    );
    return button && !button.disabled;
  });
  // The original Owner intentionally retains a revoked manual source. Its
  // Unified scope must keep failing closed; do not regrant that consent to make
  // a positive dashboard scenario pass. Use another actual synthetic principal.
  const { dashboardContext, dashboardPage } = await freshDashboard(
    principal,
    a,
    "-contexts",
  );
  stage = "P2-17 fresh principal selects Multiple businesses profile";
  await dashboardPage
    .getByLabel("Demo persona", { exact: true })
    .selectOption("multiple_businesses");
  const multipleResponse = dashboardPage.waitForResponse(
    (response) =>
      new URL(response.url()).pathname === "/api/v1/demo/activate" &&
      response.request().method() === "POST",
  );
  stage = "P2-17 actual Multiple businesses activation click";
  await dashboardPage
    .getByRole("button", { name: "Activate synthetic demo", exact: true })
    .click();
  stage = "P2-17 actual Multiple businesses activation POST response";
  const multipleActivated = await multipleResponse;
  stage =
    "P2-17 multiple businesses activation HTTP " + multipleActivated.status();
  require(multipleActivated.status() === 200);
  stage = "P2-17 Multiple businesses activation receipt JSON";
  const multipleDataset = await multipleActivated.json();
  stage = "P2-17 Multiple businesses activation receipt shape";
  require(
    multipleDataset.config.persona === "multiple_businesses" &&
      multipleDataset.workspace_ids.length === 3 &&
      multipleDataset.account_count > 3 &&
      multipleDataset.transaction_count > 0,
  );
  stage = "P2-17 Multiple businesses initial Owner context proof";
  await dashboardPage.waitForFunction(
    (id) =>
      document.getElementById("workspace-choice")?.value === id &&
      document
        .getElementById("workspace-scope-note")
        ?.textContent?.includes("Owner access"),
    multipleDataset.workspace_ids[0],
  );
  stage = "P2-17 Multiple businesses current Owner session";
  const ownerSession = await session(dashboardPage);
  stage = "P2-17 Multiple businesses actual workspace catalogue response";
  const multipleSpaces = await api(
    dashboardPage,
    "/api/v1/workspaces?limit=100",
    { headers: proofs(ownerSession, a) },
  );
  stage =
    "P2-17 Multiple businesses workspace catalogue HTTP " +
    multipleSpaces.status;
  require(multipleSpaces.status === 200);
  stage = "P2-17 fresh principal exact dataset Owner catalogue only";
  require(
    multipleSpaces.data.items.length === 3 &&
      multipleSpaces.data.has_more === false &&
      new Set(multipleDataset.workspace_ids).size === 3 &&
      JSON.stringify(
        multipleSpaces.data.items.map((workspace) => workspace.id).sort(),
      ) === JSON.stringify([...multipleDataset.workspace_ids].sort()) &&
      multipleSpaces.data.items.every(
        (workspace) =>
          workspace.role === "Owner" &&
          workspace.tenant_id === a &&
          !spaces.some((previous) => previous.id === workspace.id),
      ),
  );
  const demoBusinesses = multipleSpaces.data.items.filter(
    (workspace) =>
      multipleDataset.workspace_ids.includes(workspace.id) &&
      workspace.type === "business",
  );
  stage =
    "P2-17 Multiple businesses catalogue Owner count " + demoBusinesses.length;
  require(
    demoBusinesses.length === 2 &&
      demoBusinesses.every(
        (workspace) => workspace.role === "Owner" && workspace.tenant_id === a,
      ),
  );
  const waitBalances = (predicate) =>
    dashboardPage.waitForResponse((response) => {
      if (
        new URL(response.url()).pathname !==
          "/api/v1/analytics/owner/balances" ||
        response.request().method() !== "POST"
      )
        return false;
      return predicate(response.request().postDataJSON().query);
    });
  for (const [businessIndex, business] of demoBusinesses.entries()) {
    const businessBalances = waitBalances(
      (query) =>
        query.view === "business" &&
        query.workspace_ids.length === 1 &&
        query.workspace_ids[0] === business.id,
    );
    stage = "P2-17 Business context selection index " + businessIndex;
    await dashboardPage
      .getByLabel("Workspace", { exact: true })
      .selectOption(business.id);
    stage = "P2-17 Business balance response index " + businessIndex;
    const balancesResponse = await businessBalances;
    stage =
      "P2-17 Business balance HTTP " +
      balancesResponse.status() +
      " index " +
      businessIndex;
    require(balancesResponse.status() === 200);
    stage = "P2-17 Business balance JSON index " + businessIndex;
    const balanceData = await balancesResponse.json();
    stage = "P2-17 Business exact account source scope index " + businessIndex;
    require(
      balanceData.report.accounts.length > 0 &&
        balanceData.report.accounts.every(
          (account) => account.workspace_id === business.id,
        ),
    );
    stage = "P2-17 Business exact balance group scope index " + businessIndex;
    require(
      balanceData.report.workspace_groups.length > 0 &&
        balanceData.report.workspace_groups.every(
          (group) => group.workspace_id === business.id,
        ),
    );
    const businessRegion = dashboardPage.getByRole("region", {
      name: "Business cash & activity",
      exact: true,
    });
    stage =
      "P2-17 Business rendered selected context heading index " + businessIndex;
    await businessRegion
      .getByRole("heading", { name: business.name + " · USD", exact: true })
      .waitFor();
    stage = "P2-17 Business source scope disclosure index " + businessIndex;
    require(
      await businessRegion
        .getByText(/This report covers the selected source accounts/)
        .isVisible(),
    );
    stage = "P2-17 Business observed cash presence index " + businessIndex;
    const currentCash = balanceData.report.workspace_groups.find(
      (group) => group.currency === "USD",
    ).cash_current.observed;
    require(currentCash);
    stage = "P2-17 Business rendered backend cash index " + businessIndex;
    await businessRegion
      .getByText(displayedMoney(currentCash), { exact: true })
      .first()
      .waitFor();
    const other = demoBusinesses.find(
      (candidate) => candidate.id !== business.id,
    );
    stage = "P2-17 Business other context absent index " + businessIndex;
    require(
      (await businessRegion
        .getByRole("heading", { name: other.name + " · USD", exact: true })
        .count()) === 0,
    );
    stage = "P2-17 Business no inferred profit index " + businessIndex;
    require(
      (await businessRegion
        .getByRole("heading", { name: /^(profit|taxable income)$/i })
        .count()) === 0,
    );
  }
  unifiedDiagnostic = observeFreshUnified(dashboardPage, multipleDataset);
  const unifiedBalances = waitBalances(
    (query) =>
      query.view === "unified" &&
      multipleDataset.workspace_ids.every((id) =>
        query.workspace_ids.includes(id),
      ),
  );
  stage = "P2-17 Unified explicit context selection";
  await dashboardPage
    .getByLabel("Workspace", { exact: true })
    .selectOption("unified");
  stage = "P2-17 Unified balance response";
  const unifiedResponse = await unifiedBalances;
  stage = "P2-17 Unified balance HTTP " + unifiedResponse.status();
  require(unifiedResponse.status() === 200);
  stage = "P2-17 Unified balance JSON";
  const unifiedData = await unifiedResponse.json();
  const unifiedQuery = unifiedResponse.request().postDataJSON().query;
  stage = "P2-17 Unified query contains only fresh principal dataset contexts";
  require(
    JSON.stringify([...unifiedQuery.workspace_ids].sort()) ===
      JSON.stringify([...multipleDataset.workspace_ids].sort()),
  );
  stage = "P2-17 Unified account payload authorized context bounds";
  require(
    unifiedData.report.accounts.every((account) =>
      unifiedQuery.workspace_ids.includes(account.workspace_id),
    ),
  );
  stage = "P2-17 Unified balance group authorized context bounds";
  require(
    unifiedData.report.workspace_groups.every((group) =>
      unifiedQuery.workspace_ids.includes(group.workspace_id),
    ),
  );
  stage = "P2-17 Unified payload has separate USD and EUR groups";
  require(
    unifiedData.report.groups.some((group) => group.currency === "USD") &&
      unifiedData.report.groups.some((group) => group.currency === "EUR"),
  );
  const unifiedRegion = dashboardPage.getByRole("region", {
    name: "Unified financial overview",
    exact: true,
  });
  const waitUnifiedHeading = async (locator, label) => {
    try {
      await locator.waitFor();
    } catch (error) {
      const alerts = await unifiedRegion
        .getByRole("alert")
        .allTextContents()
        .catch(() => []);
      const text = alerts.join(" ");
      const kind = /Source access could not be verified/.test(text)
        ? "source-denied"
        : /Access could not be verified|session needs renewal/.test(text)
          ? "access-denied"
          : /source or selection changed/.test(text)
            ? "revision-conflict"
            : "analytics-unavailable";
      const timing = unifiedDiagnostic?.fail(kind) ?? "capture-disabled";
      stage = ("P2-17 Unified UI " + label + " " + kind + " " + timing).slice(
        0,
        150,
      );
      throw error;
    }
  };
  stage = "P2-17 Unified rendered financial context section";
  await waitUnifiedHeading(
    unifiedRegion.getByRole("heading", {
      name: "Balances by financial context",
      exact: true,
    }),
    "section",
  );
  for (const [businessIndex, business] of demoBusinesses.entries()) {
    stage =
      "P2-17 Unified rendered business USD context index " + businessIndex;
    await waitUnifiedHeading(
      unifiedRegion.getByRole("heading", {
        name: business.name + " · USD",
        exact: true,
      }),
      "business" + businessIndex,
    );
  }
  stage = "P2-17 Unified personal context metadata";
  const personalDemo = multipleSpaces.data.items.find(
    (workspace) =>
      multipleDataset.workspace_ids.includes(workspace.id) &&
      workspace.type === "personal",
  );
  require(personalDemo);
  stage = "P2-17 Unified rendered personal EUR context";
  await waitUnifiedHeading(
    unifiedRegion.getByRole("heading", {
      name: personalDemo.name + " · EUR",
      exact: true,
    }),
    "personal-eur",
  );
  stage = "P2-17 Unified business money separation disclosure";
  require(
    await unifiedRegion
      .getByText(/Business funds remain separate from personal spending money/)
      .isVisible(),
  );
  stage = "P2-17 Unified no inferred spendable aggregate or profit";
  require(
    (await unifiedRegion
      .getByRole("heading", {
        name: /combined spendable|total spendable|free business cash|^profit$/i,
      })
      .count()) === 0,
  );
  // The original latency defect also queued session verification behind the
  // report. Retain this exact Unified DOM across focus and a real poll interval.
  stage =
    "P2-17 Unified retains exact current context across session verification";
  const retainedUnified = await unifiedRegion.elementHandle();
  const verifiedUnified = dashboardPage.waitForResponse(
    (response) =>
      new URL(response.url()).pathname === "/api/auth/session" && response.ok(),
  );
  await dashboardPage.evaluate(() => {
    window.dispatchEvent(new Event("focus"));
    document.dispatchEvent(new Event("visibilitychange"));
  });
  const focusedSession = await (await verifiedUnified).json();
  require(focusedSession.active_tenant?.tenant_id === a);
  await dashboardPage.waitForTimeout(16000);
  require(await retainedUnified.evaluate((element) => element.isConnected));
  require(
    (await dashboardPage
      .getByLabel("Workspace", { exact: true })
      .inputValue()) === "unified",
  );
  require(
    await unifiedRegion
      .getByRole("heading", {
        name: "Balances by financial context",
        exact: true,
      })
      .isVisible(),
  );
  require(
    (await dashboardPage
      .getByLabel("Organization", { exact: true })
      .inputValue()) === a,
  );
  const euroBalances = waitBalances(
    (query) => query.view === "unified" && query.currency === "EUR",
  );
  stage = "P2-17 Unified narrow reporting currency selection";
  await unifiedRegion
    .getByRole("combobox", { name: "Reporting currency", exact: true })
    .selectOption("EUR");
  stage = "P2-17 Unified apply exact EUR report selection";
  await unifiedRegion
    .getByRole("button", { name: "Apply report selection", exact: true })
    .click();
  stage = "P2-17 Unified exact EUR balance response";
  const euroResponse = await euroBalances;
  stage = "P2-17 Unified exact EUR balance HTTP " + euroResponse.status();
  require(euroResponse.status() === 200);
  stage = "P2-17 Unified exact EUR balance JSON";
  const euroData = await euroResponse.json();
  stage = "P2-17 Unified exact EUR payload groups";
  require(
    euroData.report.workspace_groups.length > 0 &&
      euroData.report.workspace_groups.every(
        (group) => group.currency === "EUR",
      ),
  );
  stage = "P2-17 Unified exact EUR rendered context";
  await waitUnifiedHeading(
    unifiedRegion.getByRole("heading", {
      name: personalDemo.name + " · EUR",
      exact: true,
    }),
    "filtered-eur",
  );
  for (const [businessIndex, business] of demoBusinesses.entries()) {
    stage =
      "P2-17 Unified exact EUR excludes business USD context index " +
      businessIndex;
    require(
      (await unifiedRegion
        .getByRole("heading", { name: business.name + " · USD", exact: true })
        .count()) === 0,
    );
  }
  stage = "P2-17 close isolated fresh dashboard principal context";
  unifiedDiagnostic?.close();
  await dashboardContext.close();
  stage = "membership revocation and tenant suspension";
  control("revoke");
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await page
    .getByRole("heading", { name: "Choose an organization", exact: true })
    .waitFor();
  require((await session(page)).active_tenant === null);
  await choose(page, b);
  control("suspend");
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await page
    .getByRole("heading", { name: "No organization access yet" })
    .waitFor();
  require((await api(page, "/api/v1/users/me")).status === 200);
  stage = "provider hosted registration without implicit membership";
  const signup = await context(),
    registration = await signup.newPage();
  await registration.goto(origin + "/api/auth/login?mode=register");
  for (const [id, value] of [
    ["username", input.username],
    ["email", input.username + "@example.invalid"],
    ["firstName", "Synthetic"],
    ["lastName", "Tenant Review"],
    ["password", input.registration_password],
    ["password-confirm", input.registration_password],
  ])
    if (await registration.locator("#" + id).count())
      await registration.locator("#" + id).fill(value);
  await registration.locator('input[type="submit"]').click();
  await registration.waitForURL(origin + "/today", { timeout: 15000 });
  await registration
    .getByRole("heading", { name: "No organization access yet" })
    .waitFor();
  const registered = await session(registration);
  require(
    registered.user.id !== principal && registered.active_tenant === null,
  );
  require((await api(registration, "/api/v1/tenants")).data.items.length === 0);
  await signup.close();
  stage = "actual Redis TTL expiry";
  control("expire", { cookie: cookie.value });
  await page.waitForTimeout(1200);
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await page.waitForURL(origin + "/login", { timeout: 10000 });
  require((await api(page, "/api/v1/users/me")).status === 401);
  await c.close();
  stage = "repeated principal local provider logout and replay denial";
  const again = await context(),
    login = await signIn(again);
  require((await session(login.page)).user.id === principal);
  const previous = (await again.cookies(origin)).find(
    (x) => x.name === "fc_session",
  );
  await login.page
    .getByRole("button", { name: "Sign out", exact: true })
    .click();
  const confirm = login.page.locator("#kc-logout");
  await Promise.race([
    login.page.waitForURL(origin + "/login"),
    confirm.waitFor({ state: "visible" }),
  ]);
  if (await confirm.isVisible()) await confirm.click();
  await login.page.waitForURL(origin + "/login", { timeout: 10000 });
  const stale = await context();
  await stale.addCookies([{ ...previous, domain: "localhost" }]);
  const stalePage = await stale.newPage();
  await stalePage.goto(origin + "/today");
  require(stalePage.url() === origin + "/login");
  require((await api(stalePage, "/api/v1/users/me")).status === 401);
  await stale.close();
  await again.close();
  const memberContext = await context();
  const memberLogin = await signIn(memberContext);
  await verifyTenantMembers({
    page: memberLogin.page,
    origin,
    api,
    session,
    proofs,
    tenant: b,
    control,
    require,
    stage: (value) => {
      stage = value;
    },
    screenshot:
      typeof input.diagnostic_path === "string"
        ? join(dirname(input.diagnostic_path), "members-390.png")
        : undefined,
  });
  await verifyPlatformManagement({
    page: memberLogin.page,
    api,
    session,
    control,
    require,
    stage: (value) => {
      stage = value;
    },
  });
  await memberContext.close();
  stage =
    "no hidden browser API server failures count " +
    serverFailures.length +
    " HTTP " +
    serverFailures.slice(0, 8).join(" ");
  require(serverFailures.length === 0);
  process.stdout.write(
    JSON.stringify({
      passed: true,
      privacy_lifecycle: true,
      context_dashboards: true,
      modern_presentation: true,
      data_access_privacy: true,
      tenant_member_management: true,
      platform_management: true,
      ...(publicBrandEvidence ? { public_brand: publicBrandEvidence } : {}),
      ...(captureEvidence ? { identity_capture: captureEvidence } : {}),
      ...(customerEnrollmentEvidence
        ? { customer_enrollment: customerEnrollmentEvidence }
        : {}),
    }),
  );
} catch (error) {
  if (stage.startsWith("P2-17") || stage.startsWith("P2-27")) {
    stage +=
      " server failures " +
      serverFailures.length +
      " client " +
      (clientErrors[0] ?? "none");
  }
  if (stage.startsWith("Salaried") || stage.startsWith("actual Salaried")) {
    stage +=
      " server failures " +
      serverFailures.slice(0, 8).join(" ") +
      " client errors " +
      clientErrors.slice(0, 3).join(" ");
  }
  if (stage.startsWith("P1-20")) {
    stage +=
      " catalogue " +
      (financialResponses.get("catalogue") ?? 0) +
      " detail " +
      (financialResponses.get("detail") ?? 0) +
      " history " +
      (financialResponses.get("history") ?? 0) +
      " client " +
      (clientErrors[0] ?? "none") +
      " server " +
      serverFailures.length;
  }
  if (input.demo_matrix) {
    const frames = Array.from(
      (error?.stack ?? "").matchAll(
        /(demo-matrix|financial-accessibility|tenant-identity)\.mjs:(\d{1,5}):/g,
      ),
      (m) => "/" + m[1] + ".mjs:" + m[2] + ":0",
    );
    process.stderr.write("\n" + frames.slice(0, 5).join("\n") + "\n");
  }
  process.stderr.write(identityFailureLine(stage, lastHttp, error));
  process.exitCode = 1;
} finally {
  await browser?.close();
  unifiedDiagnostic?.close();
  if (proxy) {
    disposeIdentityConnect?.();
    proxy.closeAllConnections();
    await new Promise((resolve) => proxy.close(resolve));
  }
  await appleGateway?.close();
}
