// P2-24. Authenticated synthetic UI only. Keep snapshots, amounts and record
// references in memory. Surface a fixed stage rather than Playwright call logs.
import { spawnSync } from "node:child_process";

function nativeCheck(action, input = "") {
  const run = spawnSync(
    "/usr/bin/python3",
    ["scripts/demo-accessibility.py", action],
    {
      input,
      timeout: 15000,
      stdio: ["pipe", "ignore", "ignore"],
    },
  );
  check(run.status === 0);
}

function check(ok) {
  if (!ok) throw new Error("Financial accessibility check failed");
}

const named = (root, role, name) => root.getByRole(role, { name, exact: true });

async function keyboardFocus(page, button) {
  await button.focus();
  await page.keyboard.press("Shift+Tab");
  check(await button.evaluate((el) => document.activeElement !== el));
  await page.keyboard.press("Tab");
  if (process.env.FINCOPILOT_MATRIX_DISPLAY) {
    const name =
      (await button.getAttribute("aria-label")) || (await button.innerText());
    nativeCheck("speech", name);
  }
  check(
    await button.evaluate((el) => {
      const style = getComputedStyle(el);
      return (
        document.activeElement === el &&
        el.matches(":focus-visible") &&
        style.outlineStyle !== "none" &&
        parseFloat(style.outlineWidth) > 0
      );
    }),
  );
}

async function reflow(page, stage, surface, scroll, viewport) {
  const native = Boolean(process.env.FINCOPILOT_MATRIX_DISPLAY);
  try {
    for (const width of [320, 390, 768, 640, viewport.width]) {
      stage("P2-24 " + surface + " reflow " + width);
      await page.setViewportSize({
        width: native && width === 640 ? 1280 : width,
        height: width === 640 ? (native ? 900 : 450) : viewport.height,
      });
      if (native && width === 640) {
        stage("P2-24 " + surface + " native zoom");
        await page.bringToFront();
        nativeCheck("zoom");
        await page.waitForFunction(
          () =>
            devicePixelRatio === 2 && innerWidth === 640 && innerHeight === 450,
        );
      }
      check(
        await scroll.evaluate((el) => {
          const box = el.getBoundingClientRect();
          return (
            box.width > 0 &&
            box.left >= -1 &&
            box.right <= innerWidth + 1 &&
            el.tabIndex === 0 &&
            (el.scrollWidth <= el.clientWidth + 1 ||
              ["auto", "scroll"].includes(getComputedStyle(el).overflowX))
          );
        }),
      );
      if (native && width === 640) {
        nativeCheck("restore");
        await page.waitForFunction(
          () => devicePixelRatio === 1 && innerWidth === 1280,
        );
      }
      if (
        width === 320 &&
        (await scroll.evaluate((el) => el.scrollWidth > el.clientWidth + 1))
      ) {
        await scroll.focus();
        await page.keyboard.press("ArrowRight");
        await page.waitForFunction(
          (el) => el.scrollLeft > 0,
          await scroll.elementHandle(),
          { timeout: 3000 },
        );
        await scroll.evaluate((el) => {
          el.scrollLeft = 0;
        });
      }
    }
  } finally {
    await page.setViewportSize(viewport);
  }
}

async function evidence(page, action, amount) {
  await keyboardFocus(page, action);
  await page.keyboard.press("Enter");
  const panel = page.getByRole("region", { name: /Contribution evidence$/ });
  const heading = panel.getByRole("heading", { level: 3 });
  await heading.waitFor();
  await page.waitForFunction(
    (el) => document.activeElement === el,
    await heading.elementHandle(),
    { timeout: 3000 },
  );
  await panel.getByRole("article").first().waitFor();
  check((await panel.locator("strong").first().innerText()) === amount);
  const links = await named(
    panel,
    "link",
    "Open current transaction details and source history",
  ).evaluateAll((nodes) => nodes.map((el) => el.getAttribute("href")));
  check(
    links.length > 0 &&
      links.every((href) => /^\/transactions\/[0-9a-f-]{36}$/.test(href)) &&
      new Set(links).size === links.length,
  );
  await page.keyboard.press("Tab");
  check(
    await named(panel, "button", "Close evidence").evaluate(
      (el) => el === document.activeElement,
    ),
  );
  await page.keyboard.press("Enter");
  await panel.waitFor({ state: "detached" });
  return links;
}

export async function verifyFinancialAccessibility(page, stage) {
  const viewport = page.viewportSize();
  const entry = new URL(page.url());
  check(viewport && entry.pathname === "/understand");
  try {
    stage("P2-24 chart and table accessible equivalents");
    const chart = named(
      page,
      "group",
      "Observed net cash movement by period · USD",
    );
    const scroll = named(page, "region", "Cash movement table · USD");
    const table = named(scroll, "table", "Exact observed cash movement · USD");
    const bar = chart.getByRole("button").first();
    await bar.waitFor();
    await named(table, "columnheader", "Net").waitFor();
    const period = await bar.innerText();
    const row = table
      .getByRole("row")
      .filter({ has: named(page, "button", period) });
    const amount = await row.getByRole("cell").nth(2).innerText();
    check(/^−?\d+\.\d{2} USD$/.test(amount));
    check((await chart.locator("strong").first().innerText()) === amount);
    for (const region of [chart, row]) {
      const tree = await region.ariaSnapshot();
      check(
        tree.includes(period) &&
          tree.includes(amount) &&
          tree.includes("button"),
      );
    }
    await reflow(page, stage, "cash movement", scroll, viewport);
    stage("P2-24 keyboard chart and table evidence");
    const chartLinks = await evidence(page, bar, amount);
    const tableLinks = await evidence(
      page,
      named(row, "button", period),
      amount,
    );
    check(JSON.stringify(chartLinks) === JSON.stringify(tableLinks));

    stage("P2-24 Review candidates accessible table");
    await page.goto(new URL("/review", entry).href);
    const review = named(page, "region", "Transaction review table");
    const candidates = named(
      review,
      "table",
      "Review candidates in this window",
    );
    await named(candidates, "columnheader", "Amount").waitFor();
    const first = candidates
      .getByRole("row")
      .filter({ has: page.getByRole("button", { name: /^Review / }) })
      .first();
    const action = first.getByRole("button", { name: /^Review / });
    await action.waitFor();
    const bankAmount = await first.getByRole("cell").nth(2).innerText();
    check(/^−?\d+\.\d{2} (USD|EUR)$/.test(bankAmount));
    check((await first.ariaSnapshot()).includes(bankAmount));
    await reflow(page, stage, "Review", review, viewport);
    stage("P2-24 Review keyboard inspect without editing");
    await keyboardFocus(page, action);
    check((await action.getAttribute("aria-expanded")) === "false");
    await page.keyboard.press("Enter");
    const details = named(page, "region", "Transaction details");
    await details.getByRole("heading", { level: 3 }).waitFor();
    check((await action.getAttribute("aria-expanded")) === "true");
    const tree = await details.ariaSnapshot();
    check(
      tree.includes("Bank amount: " + bankAmount) &&
        tree.includes("Bank facts are read-only."),
    );
    stage("P2-24 return to Understand");
    await page.goto(entry.href);
    await bar.waitFor();
    check(
      (await bar.innerText()) === period &&
        (await chart.locator("strong").first().innerText()) === amount,
    );
  } catch {
    throw new Error("Financial accessibility verification failed");
  }
}
