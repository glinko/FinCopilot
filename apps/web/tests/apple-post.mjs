// Browser-only HTTPS diagnostic. The real issuer has separate acceptance checks.
import { strict as assert } from "node:assert";
import { createHash, randomBytes, X509Certificate } from "node:crypto";
import { readFileSync } from "node:fs";
import { createServer } from "node:https";
import { chromium } from "@playwright/test";

const tls = JSON.parse(readFileSync(0, "utf8"));
const pin = createHash("sha256")
  .update(
    new X509Certificate(tls.cert).publicKey.export({
      type: "spki",
      format: "der",
    }),
  )
  .digest("base64");
const random = () => randomBytes(32).toString("base64url");
const state = random(),
  code = random(),
  binding = random();
const endpoint = "/realms/fincopilot-dev/broker/owned-apple/endpoint";
let used = false;
let broker, apple;
const server = createServer(tls, async (req, res) => {
  res.setHeader("Cache-Control", "no-store");
  res.setHeader("Referrer-Policy", "origin");
  res.setHeader("Content-Type", "text/html");
  const host = "https://" + req.headers.host;
  if (host === broker && req.method === "GET" && req.url === "/start") {
    res.setHeader(
      "Set-Cookie",
      ["None", "Lax", "Strict"].map(
        (mode) =>
          "__Host-proof" +
          mode +
          "=" +
          binding +
          "; Path=/; Secure; HttpOnly; SameSite=" +
          mode,
      ),
    );
    return res.end('<a href="' + apple + '/authorize">Continue</a>');
  }
  if (
    host === apple &&
    req.method === "GET" &&
    ["/authorize", "/opaque"].includes(req.url) &&
    !req.headers.cookie
  ) {
    if (req.url === "/opaque") res.setHeader("Referrer-Policy", "no-referrer");
    return res.end(
      '<form method="post" action="' +
        broker +
        endpoint +
        '"><input type="hidden" name="state" value="' +
        state +
        '"><input type="hidden" name="code" value="' +
        code +
        '"><button>Submit</button></form>',
    );
  }
  if (
    host === broker &&
    req.url === endpoint &&
    req.method === "POST" &&
    req.headers.origin === apple &&
    req.headers["sec-fetch-site"] === "cross-site" &&
    req.headers["content-type"] === "application/x-www-form-urlencoded" &&
    req.headers.cookie === "__Host-proofNone=" + binding &&
    !used
  ) {
    let body = "";
    for await (const part of req) {
      body += part;
      if (body.length > 512) {
        res.writeHead(413);
        return res.end();
      }
    }
    if (body === new URLSearchParams({ state, code }).toString()) {
      used = true;
      return res.end("accepted");
    }
  }
  res.writeHead(403);
  res.end("denied");
});
await new Promise((resolve, reject) =>
  server.once("error", reject).listen(0, "127.0.0.1", resolve),
);
const port = server.address().port;
broker = "https://broker.invalid:" + port;
apple = "https://apple.invalid:" + port;
let browser;
try {
  browser = await chromium.launch({
    args: [
      "--no-proxy-server",
      "--host-resolver-rules=MAP broker.invalid 127.0.0.1, MAP apple.invalid 127.0.0.1, MAP * ~NOTFOUND",
      "--ignore-certificate-errors-spki-list=" + pin,
    ],
  });
  async function open() {
    const page = await browser.newPage({ serviceWorkers: "block" });
    page.setDefaultTimeout(6000);
    await page.route("**/*", (route) =>
      [broker, apple].includes(new URL(route.request().url()).origin)
        ? route.continue()
        : route.abort(),
    );
    return page;
  }
  async function post(page, expected) {
    const [response] = await Promise.all([
      page.waitForResponse(
        (r) => r.url() === broker + endpoint && r.request().method() === "POST",
      ),
      page.getByRole("button").click(),
    ]);
    assert.equal(response.status(), expected);
  }
  const original = await open(),
    stranger = await open();
  await original.goto(broker + "/start");
  assert.equal(await original.evaluate(() => document.cookie), "");
  await original.getByRole("link").click();
  await stranger.goto(apple + "/authorize");
  await post(stranger, 403);
  await original.locator('[name="state"]').evaluate((input) => {
    input.value += "x";
  });
  await post(original, 403);
  await original.goto(apple + "/opaque");
  await post(original, 403);
  await original.goto(apple + "/authorize");
  await post(original, 200);
  await original.goto(apple + "/authorize");
  await post(original, 403);
  assert.equal(used, true);
  process.stdout.write("APPLE_POST_BROWSER_OK");
} finally {
  await browser?.close();
  server.closeAllConnections();
  server.close();
}
