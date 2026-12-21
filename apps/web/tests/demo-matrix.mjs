import {
  verifyFinancialAccessibility,
  verifyReviewAccessibility,
} from "./financial-accessibility.mjs";

// Each invocation starts with an independently authenticated, empty Owner.
// Only fixed labels leave this file. IDs and exact results stay in memory.
const contexts = {
  salaried: ["personal"],
  family: ["household", "personal", "personal"],
  freelancer: ["business", "personal"],
  small_business: ["business", "personal"],
  financial_stress: ["personal"],
  multiple_businesses: ["business", "business", "personal"],
};
function check(ok) {
  if (!ok) throw new Error("Synthetic financial matrix mismatch");
}
function same(a, b) {
  return JSON.stringify(a) === JSON.stringify(b);
}
function sameSet(a, b) {
  return same([...a].sort(), [...b].sort());
}
const named = (root, role, name) => root.getByRole(role, { name, exact: true });

// The server chooses all amounts. Format strings only, including large minor units.
function money(value) {
  if (value === null) return "Unknown";
  check(
    value.currency_exponent === 2 &&
      typeof value.amount_minor === "string" &&
      /^(0|-?[1-9][0-9]*)$/.test(value.amount_minor),
  );
  const digits = value.amount_minor.replace(/^-/, "").padStart(3, "0");
  return (
    (value.amount_minor.startsWith("-") ? "−" : "") +
    digits.slice(0, -2) +
    "." +
    digits.slice(-2) +
    " " +
    value.currency
  );
}

// Next client-side transitions do not start a new document load. Track only
// the page's own API reads, including queued session verification, so the
// driver does not abandon in-flight work or compete for the same session.
const activity = new WeakMap();
function track(page) {
  const current = { pending: new Set(), last: Date.now() };
  activity.set(page, current);
  page.on("request", (request) => {
    if (new URL(request.url()).pathname.startsWith("/api/"))
      current.pending.add(request);
  });
  const done = (request) => {
    if (current.pending.delete(request)) current.last = Date.now();
  };
  page.on("requestfinished", done);
  page.on("requestfailed", done);
}
async function settled(page) {
  const current = activity.get(page);
  const limit = Date.now() + 30000;
  while (current.pending.size || Date.now() - current.last < 350) {
    check(Date.now() < limit);
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
}

async function observe(page, path, method, action) {
  const [response] = await Promise.all([
    page.waitForResponse(
      (r) =>
        new URL(r.url()).pathname === path && r.request().method() === method,
    ),
    action(),
  ]);
  check(response.ok());
  return response;
}
async function navigate(page, mode, path) {
  const nav = named(
    page,
    "navigation",
    mode === "MODERN" ? "Modern perspectives" : "Main navigation",
  );
  // Let the previous screen finish its authenticated reads before leaving.
  await settled(page);
  await nav.locator(`a[href="/${path}"]`).click();
  await page.waitForURL((url) => url.pathname === "/" + path);
}
async function ready(page, mode) {
  await page.waitForFunction((expected) => {
    const select = document.getElementById("confirmed-presentation");
    return (
      select &&
      !select.disabled &&
      select.value === expected &&
      document
        .querySelector(".app-frame")
        ?.classList.contains("presentation-modern") ===
        (expected === "MODERN")
    );
  }, mode);
}

function scopeOf(response, scope) {
  const query = response.request().postDataJSON().query;
  check(
    query.view === scope.type &&
      sameSet(query.workspace_ids, scope.ids) &&
      query.account_ids === null &&
      query.currency === null &&
      query.basis === "account_activity" &&
      query.include_pending === false,
  );
  return query;
}

async function today(page, response, scope) {
  const query = scopeOf(response, scope);
  const { report } = await response.json();
  check(
    report.accounts.length > 0 &&
      report.accounts.every((a) => scope.ids.includes(a.workspace_id)) &&
      sameSet(
        [...new Set(report.accounts.map((a) => a.workspace_id))],
        scope.ids,
      ) &&
      report.workspace_groups.every((g) => scope.ids.includes(g.workspace_id)),
  );
  const grouped = ["business", "unified"].includes(scope.type);
  const groups = grouped ? report.workspace_groups : report.groups;
  check(groups.length > 0);
  const region = named(
    page,
    "region",
    grouped ? "Balances by financial context" : "Cash, debt & coverage",
  );
  await region.waitFor();
  const cards = region.locator(
    grouped ? ".context-balance-record" : ".today-metric-group",
  );
  check((await cards.count()) === groups.length);
  for (const [index, group] of groups.entries()) {
    const card = cards.nth(index);
    const complete = await card
      .locator(".today-metric .today-money")
      .allTextContents();
    const metrics = [
      group.cash_current,
      group.cash_available,
      group.liabilities,
      group.net_position,
    ];
    check(
      same(
        complete,
        metrics.map((m) => money(m.complete)),
      ),
    );
    check(
      same(
        await card.locator(".today-observed strong").allTextContents(),
        metrics.filter((m) => m.observed).map((m) => money(m.observed)),
      ),
    );
  }
  // Exclude wall-clock evaluation and request signatures, retain source IDs,
  // qualified amounts, observations and the actual bank dates.
  return {
    query,
    accounts: report.accounts,
    groups: report.groups,
    workspaces: report.workspace_groups,
  };
}

async function understand(page, mode, scope) {
  const response = await observe(
    page,
    "/api/v1/analytics/owner/cashflow",
    "POST",
    () => navigate(page, mode, "understand"),
  );
  const query = scopeOf(response, scope);
  const { income, cash } = await response.json();
  await named(page, "heading", "Income, spending & cash flow").waitFor();
  for (const group of cash.groups) {
    const region = named(page, "region", "Cash movement · " + group.currency);
    const metrics = [group.inflows, group.outflows, group.net];
    check(
      same(
        await region.locator(".understand-total-line strong").allTextContents(),
        metrics.map((m) => money(m.complete)),
      ),
    );
    check(
      group.workspaces.every((row) => scope.ids.includes(row.workspace_id)),
    );
  }
  if (!income.groups.length && !cash.groups.length)
    await page
      .getByText(/No observations in this authorized reporting window/)
      .waitFor();
  await settled(page);
  return { query, income: income.groups, cash: cash.groups };
}

async function review(page, mode, scope) {
  const response = await observe(
    page,
    "/api/v1/financial/transactions",
    "GET",
    () => navigate(page, mode, "review"),
  );
  const params = new URL(response.url()).searchParams;
  const unified = scope.type === "unified";
  check(
    params.get("mode") === (unified ? "unified" : "workspace") &&
      sameSet(params.getAll("workspace_id"), unified ? [] : scope.ids),
  );
  const { items } = await response.json();
  check(
    items.length > 0 &&
      items.every((row) =>
        scope.ids.includes(row.transaction.source_workspace_id),
      ),
  );
  const table = named(page, "table", "Review candidates in this window");
  await table.waitFor();
  await named(table, "columnheader", "Amount").waitFor();
  check(
    await table.evaluate((el) => el.closest('[role="region"]')?.tabIndex === 0),
  );
  await named(page, "heading", "Transaction relationships").waitFor();
  await named(page, "heading", "Recurring patterns").waitFor();
  if (unified) {
    check(
      sameSet(
        await page
          .locator(".review-workspace-choice option")
          .evaluateAll((rows) => rows.map((row) => row.value)),
        scope.ids,
      ),
    );
  }
  const amounts = await table
    .locator("tbody tr td:nth-child(3)")
    .allTextContents();
  check(
    same(
      amounts,
      items.map((row) => money(row.transaction.amount)),
    ),
  );
  await settled(page);
  if (amounts.length) check((await table.ariaSnapshot()).includes(amounts[0]));
  return items.map((row) => [
    row.transaction.id,
    row.transaction.source_workspace_id,
    row.transaction.source_revision,
    row.transaction.amount,
    row.transaction.classification_revision,
    row.transaction.allocation_revision,
    row.category_revision,
    row.category.label,
    row.category.confirmed,
    row.purpose.purpose,
  ]);
}

async function future(page, scope) {
  await named(page, "button", "Create a new plan").waitFor();
  await page.getByText(/No saved planning inputs/).waitFor();
  if (scope.type === "unified") {
    const choice = named(page, "combobox", "Planning workspace");
    check(scope.ids.includes(await choice.inputValue()));
    check(
      sameSet(
        await choice
          .locator("option:not([disabled])")
          .evaluateAll((rows) => rows.map((row) => row.value)),
        scope.ids,
      ),
    );
    await page
      .getByText(/Unified does not create a combined spendable balance/)
      .waitFor();
  }
}

export async function verifyDemoMatrix(
  page,
  { stage, origin, api, session, proofs, tenant, persona },
) {
  check(
    Object.hasOwn(contexts, persona) &&
      new URL(page.url()).origin === origin &&
      new URL(page.url()).pathname === "/today",
  );
  track(page);
  const inventory = async () => {
    await settled(page);
    const active = await session(page);
    check(active.active_tenant?.tenant_id === tenant);
    const result = await api(page, "/api/v1/workspaces?limit=100", {
      headers: proofs(active, tenant),
    });
    check(result.status === 200 && result.data.has_more === false);
    return result.data.items;
  };
  stage("P2-24 " + persona + " isolated start");
  await ready(page, "MODERN");
  check((await inventory()).length === 0);
  const reset = named(page, "button", "Reset this dataset");
  check((await reset.count()) === 0);
  const selector = page.getByLabel("Workspace", { exact: true });
  await page.getByLabel("Demo persona", { exact: true }).selectOption(persona);
  const endpoint = "/api/v1/analytics/owner/balances";
  stage("P2-24 " + persona + " activate and select Owner scope");
  let receipt;
  let balances = await observe(page, endpoint, "POST", async () => {
    const activated = await observe(page, "/api/v1/demo/activate", "POST", () =>
      named(page, "button", "Activate synthetic demo").click(),
    );
    receipt = await activated.json();
    check(
      receipt.config.persona === persona &&
        receipt.account_count > 0 &&
        receipt.transaction_count > 0,
    );
  });
  stage("P2-24 " + persona + " initial balance and Owner catalogue");
  await page
    .locator(".today-metric-group, .context-balance-record")
    .first()
    .waitFor();
  const rows = await inventory();
  const ids = receipt.workspace_ids;
  check(
    sameSet(
      rows.map((row) => row.type),
      contexts[persona],
    ) &&
      sameSet(
        rows.map((row) => row.id),
        ids,
      ) &&
      new Set(ids).size === ids.length &&
      rows.every((row) => row.role === "Owner" && row.tenant_id === tenant),
  );
  const scopes = ids.map((id) => ({
    key: id,
    type: rows.find((row) => row.id === id).type,
    ids: [id],
  }));
  scopes.push({ key: "unified", type: "unified", ids });
  const visited = { MODERN: new Map(), CLASSIC: new Map() };
  const inspected = { MODERN: new Map(), CLASSIC: new Map() };
  let mode = "MODERN";
  for (const [index, scope] of scopes.entries()) {
    const mark = (screen) =>
      stage(`P2-24 ${persona} ${index} ${scope.type} ${mode} ${screen}`);
    async function inspectMovement(flow) {
      // Empty periods have disabled controls. Every seeded selection must
      // still expose a real drill-down, including both same-type businesses.
      const group = flow.cash.find((g) => g.currency === "USD");
      const period = group?.periods.find((p) => p.transaction_ids.length > 0);
      check(period && period.net.currency === group.currency);
      // Start the two keyboard journeys just after the next real session
      // check. Its report refresh can otherwise unmount an open drill-down.
      mark("revalidated cashflow");
      const refreshed = await page.waitForResponse(
        (r) =>
          new URL(r.url()).pathname === "/api/v1/analytics/owner/cashflow" &&
          r.request().method() === "POST",
      );
      check(refreshed.ok());
      scopeOf(refreshed, scope);
      check(same((await refreshed.json()).cash.groups, flow.cash));
      await settled(page);
      await verifyFinancialAccessibility(page, mark, {
        period: period.key,
        amount: money(period.net),
        ids: period.transaction_ids.slice(0, 25),
      });
      check(!inspected[mode].has(scope.key));
      inspected[mode].set(scope.key, scope.type);
    }
    mark("Today");
    await settled(page);
    if (index > 0)
      balances = await observe(page, endpoint, "POST", () =>
        selector.selectOption(scope.key),
      );
    check((await selector.inputValue()) === scope.key);
    const first = await today(page, balances, scope);
    mark("Understand");
    const flow = await understand(page, mode, scope);
    await inspectMovement(flow);
    mark("Review");
    const facts = await review(page, mode, scope);
    await verifyReviewAccessibility(page, mark);
    mark("Future");
    await navigate(page, mode, "future");
    await future(page, scope);
    visited[mode].set(scope.key, scope.type);
    // Reverse the journey in the other presentation without reactivating,
    // changing authority or losing the current workspace in a full reload.
    mode = mode === "MODERN" ? "CLASSIC" : "MODERN";
    mark("change presentation");
    await settled(page);
    const saved = await observe(
      page,
      "/api/v1/users/me/presentation",
      "PATCH",
      () => page.locator("#confirmed-presentation").selectOption(mode),
    );
    check((await saved.json()).effective_mode === mode);
    await ready(page, mode);
    check((await selector.inputValue()) === scope.key);
    mark("Future");
    await future(page, scope);
    mark("Review parity");
    check(same(await review(page, mode, scope), facts));
    await verifyReviewAccessibility(page, mark);
    mark("Understand parity");
    check(same(await understand(page, mode, scope), flow));
    await inspectMovement(flow);
    mark("Today parity");
    const again = await observe(page, endpoint, "POST", () =>
      navigate(page, mode, "today"),
    );
    check(same(await today(page, again, scope), first));
    check((await selector.inputValue()) === scope.key);
    visited[mode].set(scope.key, scope.type);
  }
  await settled(page);
  stage("P2-24 " + persona + " owned reset");
  await reset.waitFor();
  page.once("dialog", (dialog) =>
    dialog.type() === "confirm" &&
    dialog.message() === "Remove this synthetic dataset from your workspace?"
      ? dialog.accept()
      : dialog.dismiss(),
  );
  const result = await observe(page, "/api/v1/demo/reset", "POST", () =>
    reset.click(),
  );
  check(
    result.status() === 204 &&
      result.request().postDataJSON().dataset_id === receipt.dataset_id,
  );
  await page.waitForFunction(() => {
    const workspace = document.getElementById("workspace-choice");
    return (
      workspace?.value === "" &&
      workspace.options.length === 1 &&
      workspace.disabled
    );
  });
  check((await inventory()).length === 0);
  return Object.entries(visited).map(([mode, visits]) => {
    check(sameSet([...visits.keys()], [...ids, "unified"]));
    check(sameSet([...inspected[mode].keys()], [...visits.keys()]));
    return {
      persona,
      mode,
      contexts: [...visits.values()].sort(),
      understand: [...inspected[mode].values()].sort(),
    };
  });
}
