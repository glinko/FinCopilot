// Real browser identities. Keep synthetic row and session material in memory.
import { randomUUID } from "node:crypto";
const period = { start: "2026-11-01", end_exclusive: "2026-12-01" };
const fields = {
  accounts: [
    "label",
    "account_type",
    "currency",
    "current",
    "available",
    "observed_at",
  ],
  transactions: [
    "merchant",
    "date",
    "amount_minor",
    "status",
    "currency",
    "currency_exponent",
  ],
};

async function post(
  { api, session, tenant, require },
  page,
  operation,
  body,
  selected = tenant,
) {
  const current = await session(page);
  require(current.active_tenant?.tenant_id === tenant);
  return api(page, "/api/v1/staff-analysis/" + operation, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Tenant-Id": selected,
      "X-Session-Generation": current.session_generation,
      "X-CSRF-Token": current.csrf_token,
    },
    body: JSON.stringify(body),
  });
}

async function denied(ctx, page, kind, filters = {}, selected) {
  const response = await post(
    ctx,
    page,
    kind + "/query",
    { kind, ...period, fields: fields[kind], ...filters },
    selected,
  );
  ctx.require(
    response.status === 404 &&
      !response.data?.items &&
      response.data?.total_count === undefined,
  );
}

async function search({ origin, require }, page, kind, slots) {
  await page.goto(origin + "/staff/" + kind + "/");
  await page.locator("input[name=start]").fill(period.start);
  await page.locator("input[name=end]").fill(period.end_exclusive);
  const response = page.waitForResponse(
    (r) =>
      r.url().endsWith("/staff-analysis/" + kind + "/query") &&
      r.request().method() === "POST",
  );
  await page.getByRole("button", { name: "Search " + kind }).press("Enter");
  const result = await response;
  require(result.status() === 200);
  const data = await result.json();
  require(
    data.total_count === slots.length &&
      data.items.length === slots.length &&
      data.next_offset === null,
  );
  const section = page.locator(".staff-review");
  for (const n of slots) {
    const accounts = kind === "accounts";
    const expected = (accounts ? "Synthetic cash " : "Synthetic shop ") + n;
    const row = data.items.find(
      (item) => item[accounts ? "label" : "merchant"] === expected,
    );
    require(!!row);
    await section.getByText(expected, { exact: true }).waitFor();
    if (!accounts) {
      require(row.amount_minor === String(-1000 - n) && row.currency === "USD");
      await section.getByText("−10.0" + n + " USD", { exact: true }).waitFor();
    }
  }
  require(
    !/external_id|provider_token|source_facts|full_number/.test(
      JSON.stringify(data),
    ),
  );
  return data.items;
}

async function selectPresentation(ctx, page, mode) {
  const select = page.locator("#confirmed-presentation");
  await page.waitForFunction(() =>
    document.querySelector(
      '#confirmed-presentation:enabled option[value="MODERN"]:enabled',
    ),
  );
  if ((await select.inputValue()) !== mode) {
    const [saved] = await Promise.all([
      page.waitForResponse(
        (r) =>
          r.url().endsWith("/api/v1/users/me/presentation") &&
          r.request().method() === "PATCH",
      ),
      select.selectOption(mode),
    ]);
    ctx.require(saved.ok() && (await saved.json()).effective_mode === mode);
  }
  return select;
}

async function pairedSearch(ctx, page, kind, slots, checkLimits) {
  let first;
  for (const mode of ["CLASSIC", "MODERN"]) {
    ctx.stage("staff-view-" + mode.toLowerCase() + "-" + kind);
    await page.goto(ctx.origin + "/staff/" + kind + "/");
    const select = await selectPresentation(ctx, page, mode);
    ctx.stage("staff-search-" + mode.toLowerCase() + "-" + kind);
    const items = await search(ctx, page, kind, slots);
    ctx.require((await select.inputValue()) === mode);
    ctx.require(
      (await page.locator(".app-frame.presentation-modern").count()) ===
        (mode === "MODERN" ? 1 : 0),
    );
    const cells = await page
      .locator(".staff-review dt, .staff-review dd")
      .allTextContents();
    ctx.require(cells.length > 0);
    await checkLimits();
    // Compare inside this process only. Do not print customer or source data.
    if (!first) first = { items, cells };
    else
      ctx.require(JSON.stringify(first) === JSON.stringify({ items, cells }));
  }
  return first.items;
}

export async function verifyStaffReads(ctx) {
  const { admin, member, session, stage, require } = ctx;
  stage("staff-admin-accounts");
  const accounts = await pairedSearch(ctx, admin, "accounts", [1, 2, 5], () =>
    denied(ctx, admin, "accounts", {}, randomUUID()),
  );
  const account = (n) =>
    accounts.find((a) => a.label === "Synthetic cash " + n);
  require(
    account(1).customer_id === account(5).customer_id &&
      account(1).customer_id !== account(2).customer_id,
  );
  stage("staff-admin-transactions");
  const transactions = await pairedSearch(
    ctx,
    admin,
    "transactions",
    [1, 2, 5],
    () => denied(ctx, admin, "transactions", {}, randomUUID()),
  );
  for (const tx of transactions)
    require(
      accounts.some(
        (a) => a.id === tx.account_id && a.customer_id === tx.customer_id,
      ),
    );
  stage("staff-denials");
  const recipient_id = (await session(member)).user.id;
  for (const kind of Object.keys(fields)) {
    await denied(ctx, admin, kind, {}, randomUUID());
    await denied(ctx, member, kind);
    await denied(ctx, admin, kind, {
      account_id: account(1).id,
      start: "2026-10-01",
    });
  }
  for (const kind of Object.keys(fields)) {
    const profile =
      kind === "accounts" ? "account_reviewer" : "transaction_analyst";
    const grant = async (active) => {
      const response = await post(ctx, admin, "delegations", {
        recipient_id,
        customer_id: account(1).customer_id,
        expected_revision: active ? 0 : 1,
        profile,
        account_ids: [account(1).id],
        fields: fields[kind],
        ...period,
        active,
        request_id: randomUUID(),
      });
      require(response.status === 200);
    };
    stage("staff-grant-" + kind);
    await grant(true);
    stage("staff-read-" + kind);
    const [row] = await pairedSearch(ctx, member, kind, [1], async () => {
      await denied(ctx, member, kind, { account_id: account(5).id });
      await denied(ctx, member, kind, { customer_id: account(2).customer_id });
    });
    require(row.customer_id === account(1).customer_id);
    stage("staff-limit-" + kind);
    await denied(
      ctx,
      member,
      kind === "accounts" ? "transactions" : "accounts",
    );
    await denied(ctx, member, kind, { account_id: account(5).id });
    await denied(ctx, member, kind, { customer_id: account(2).customer_id });
    stage("staff-revoke-" + kind);
    await grant(false);
    await denied(ctx, member, kind);
    await member.evaluate(() => window.dispatchEvent(new Event("focus")));
    await member
      .getByText(/This tool is unavailable for your current access/)
      .waitFor();
    require((await member.locator(".staff-review dd").count()) === 0);
    stage("staff-revoked-classic-" + kind);
    await selectPresentation(ctx, member, "CLASSIC");
    await member.reload();
    await member
      .getByText(/This tool is unavailable for your current access/)
      .waitFor();
    require(
      (await member.locator("#confirmed-presentation").inputValue()) ===
        "CLASSIC",
    );
    require((await member.locator(".staff-review dd").count()) === 0);
    await denied(ctx, member, kind);
  }
}

export async function verifyStatisticsOnly(ctx) {
  const { member, stage, origin } = ctx;
  stage("staff-aggregate-only");
  await member.goto(origin + "/staff/statistics/");
  await member.getByRole("heading", { name: "Customer growth" }).waitFor();
  await member
    .getByText("10 of 10 · 100.0%", { exact: true })
    .first()
    .waitFor();
  await denied(ctx, member, "accounts");
  await denied(ctx, member, "transactions");
}
