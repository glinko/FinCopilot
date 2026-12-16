// Feed the JSON result of verify-apple-browser.py:temporary_tls() over stdin.
// No issuer, external network, credential storage or hosted sign-in.
import { startAppleGateway } from "./apple-gateway.mjs";
import { installIdentityConnect } from "./identity-proxy.mjs";
import { chromium } from "@playwright/test";
import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import { once } from "node:events";
import assert from "node:assert/strict";
async function run() {
  const tls = JSON.parse(readFileSync(0, "utf8"));
  const callback = "/realms/fincopilot-dev/broker/owned-apple/endpoint";
  const handle = "x".repeat(43);
  const hits = [];
  const gateway = createServer(async (req, res) => {
    let body = "";
    for await (const part of req) body += part;
    hits.push([
      req.url,
      req.method,
      req.headers.host,
      req.headers.origin,
      req.headers["sec-fetch-site"],
      req.headers.cookie,
      req.headers["content-type"],
      body,
    ]);
    res.setHeader("Content-Type", "text/html");
    if (req.url === "/owned-apple/start?handle=" + handle) {
      res.setHeader(
        "Set-Cookie",
        ["None", "Lax", "Strict"].map(
          (mode) =>
            "__Host-" +
            mode +
            "=sample; Path=/; HttpOnly; Secure; SameSite=" +
            mode,
        ),
      );
      res.end('<a href="https://apple.invalid/authorize?q=s%20t">Next</a>');
    } else if (req.url === "/owned-apple/form?q=s%20t") {
      res.end(
        '<form method="post" action="https://apple.invalid/authorize"><button>Confirm</button></form>',
      );
    } else if (req.url === "/owned-apple/form") {
      res.end(
        '<form method="post" action="https://broker.invalid/' +
          callback.slice(1) +
          '"><input type="hidden" name="code" value="ok"><button>Post</button></form>',
      );
    } else res.end("end");
  });
  const proxy = createServer((req, res) => {
    res.writeHead(403);
    res.end();
  });
  for (const s of [gateway, proxy]) {
    s.listen(0, "127.0.0.1");
    await once(s, "listening");
  }
  const cfg = {
    idp: "http://127.0.0.1:" + gateway.address().port,
    web: "http://127.0.0.1:" + proxy.address().port,
  };
  const a = await startAppleGateway(tls, cfg),
    dispose = installIdentityConnect(proxy, cfg, a.server);
  let browser;
  try {
    browser = await chromium.launch({
      headless: true,
      proxy: { server: cfg.web, bypass: "<-loopback>" },
      args: [
        "--ignore-certificate-errors-spki-list=" + a.pin,
        "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
      ],
    });
    const page = await browser.newPage();
    page.setDefaultTimeout(5000);
    const first = await page.goto(
      "https://broker.invalid/start?handle=" + handle,
    );
    assert.equal(first.status(), 200);
    assert.equal(
      (await page.context().cookies("https://broker.invalid")).length,
      3,
    );
    await page.getByText("Next").click();
    await page.getByText("Confirm").click();
    await page.getByText("Post").click();
    await page.getByText("end").waitFor();
    assert.deepEqual(hits.at(-1), [
      "/owned-apple/return",
      "POST",
      "localhost:18080",
      "https://apple.invalid",
      "cross-site",
      "__Host-None=sample",
      "application/x-www-form-urlencoded",
      "code=ok",
    ]);
    assert.equal(hits.length, 4);
    assert.ok(hits.slice(1, 3).every((hit) => hit[5] === undefined));
    assert.equal(
      (await page.goto("https://broker.invalid" + callback)).status(),
      403,
    );
    assert.equal(
      (await page.goto("https://apple.invalid/return")).status(),
      403,
    );
    assert.equal(hits.length, 4);
    console.log("Chromium CONNECT TLS POST smoke passed");
  } finally {
    await browser?.close();
    dispose();
    for (const s of [proxy, gateway]) {
      s.closeAllConnections();
      s.close();
    }
    await a.close();
  }
}
run().catch(() => {
  process.stderr.write("Apple gateway browser verification failed.\n");
  process.exit(1);
});
