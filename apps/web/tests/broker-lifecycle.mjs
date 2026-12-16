// P2-44. The only information returned to the parent is the closed proof below.
const failure = () => new Error("Owned broker check unavailable");
function check(value) {
  if (!value) throw failure();
}

const primary = "/realms/fincopilot-dev/";
const upstream = "/realms/owned-upstream/";
const broker = primary + "broker/owned-oidc/";
const wait = { timeout: 20000 };

export async function verifyBrokerLifecycle({
  context,
  api,
  origin,
  issuer,
  input,
  stage,
}) {
  check(
    origin === "http://localhost:13000" && issuer === "http://localhost:18080",
  );
  const { passwords } = input;
  const secrets = ["local", "other", "twin", "upstream", "minimal", "only"].map(
    (k) => passwords[k],
  );
  check(
    secrets.every(
      (s) => typeof s === "string" && s.length >= 12 && s.length <= 128,
    ) && new Set(secrets).size === secrets.length,
  );
  const owned = new Set(),
    states = new Set(),
    nonces = new Set();
  let probe;
  function location(raw) {
    check(typeof raw === "string" && raw.length > 0 && raw.length <= 16384);
    const url = new URL(raw, issuer);
    check(url.origin === issuer && !url.username && !url.password && !url.hash);
    return url;
  }
  function one(url, name) {
    const values = url.searchParams.getAll(name);
    check(values.length === 1 && values[0].length > 0);
    return values[0];
  }
  function authorize(raw, external) {
    const u = location(raw);
    check(
      u.pathname ===
        (external ? upstream : primary) + "protocol/openid-connect/auth",
    );
    check(
      one(u, "client_id") === (external ? "owned-broker" : "fincopilot-bff"),
    );
    check(
      one(u, "redirect_uri") ===
        (external
          ? issuer + broker + "endpoint"
          : origin + "/api/auth/callback"),
    );
    check(one(u, "response_type") === "code");
    if (external) check(one(u, "prompt") === "login");
    check(
      one(u, "code_challenge_method") === "S256" &&
        /^[A-Za-z0-9_-]{43}$/.test(one(u, "code_challenge")),
    );
    const state = one(u, "state"),
      nonce = one(u, "nonce");
    check(!states.has(state) && !nonces.has(nonce));
    states.add(state);
    nonces.add(nonce);
  }
  async function form(page, kind) {
    const external = kind === "upstream";
    const f = page.locator(external ? "#kc-form-login" : "#fc-broker-" + kind);
    await f.waitFor(wait);
    check(
      location(page.url()).pathname.startsWith(external ? upstream : primary),
    );
    check((await f.getAttribute("method"))?.toLowerCase() === "post");
    const url = location(await f.getAttribute("action"));
    check(
      url.pathname ===
        (external ? upstream : primary) +
          "login-actions/" +
          (kind === "link" ? "first-broker-login" : "authenticate"),
    );
    check(
      one(url, "client_id") === (external ? "owned-broker" : "fincopilot-bff"),
    );
    for (const key of ["tab_id", "execution", "session_code"]) one(url, key);
    return f;
  }
  async function close(page) {
    const c = page.context();
    await c.close();
    owned.delete(c);
  }
  async function start() {
    stage("broker local entry");
    const c = await context();
    owned.add(c);
    const page = await c.newPage();
    await page.goto(origin + "/api/auth/login", wait);
    await form(page, "start");
    stage("broker local policy");
    authorize(page.url(), false);
    return page;
  }
  async function provider(actor) {
    const page = await start();
    stage("broker upstream entry");
    const a = page.locator("a#fc-broker-provider");
    await a.waitFor(wait);
    check(location(await a.getAttribute("href")).pathname === broker + "login");
    await a.click(wait);
    const f = await form(page, "upstream");
    stage("broker upstream policy");
    authorize(page.url(), true);
    stage("broker upstream proof");
    await f.locator("#username").fill(actor);
    await f.locator("#password").fill(passwords[actor]);
    await f.locator("#kc-login").click(wait);
    return page;
  }
  async function deny(cookie) {
    const response = await probe.request.get(origin + "/api/auth/session", {
      maxRedirects: 0,
      timeout: 10000,
      headers: { Cookie: "fc_session=" + cookie },
    });
    check(response.status() === 401);
    await response.dispose();
  }
  async function noSession(page) {
    const response = await page
      .context()
      .request.get(origin + "/api/auth/session", {
        maxRedirects: 0,
        timeout: 10000,
      });
    check(response.status() === 401);
    await response.dispose();
  }
  async function action(page, operation, user, proof = user) {
    const f = await form(
      page,
      operation === "link" || operation === "cancel" ? "link" : "start",
    );
    if (operation !== "cancel") {
      await f.locator("[name=username]").fill(user);
      await f.locator("[name=password]").fill(passwords[proof]);
    }
    const button = f.locator('button[name=action][value="' + operation + '"]');
    check((await button.getAttribute("formaction")) === null);
    return () => button.click(wait);
  }
  async function outcome(page) {
    await page
      .locator("#fc-broker-error, #fc-broker-changed, #fc-broker-cancelled")
      .waitFor(wait);
    check(location(page.url()).pathname.startsWith(primary));
    const result = (await page.locator("#fc-broker-changed").isVisible())
      ? "changed"
      : (await page.locator("#fc-broker-cancelled").isVisible())
        ? "cancelled"
        : "error";
    await noSession(page);
    await close(page);
    return result;
  }
  async function submit(page, scenario, expected, operation, user, proof) {
    stage("broker " + scenario + " submit");
    await (
      await action(page, operation, user, proof)
    )();
    stage("broker " + scenario + " outcome");
    check((await outcome(page)) === expected);
  }
  async function signed(page) {
    stage("broker application identity");
    await page.waitForURL(origin + "/today", wait);
    const session = await api(page, "/api/auth/session");
    check(session.status === 200 && session.data.active_tenant === null);
    const id = session.data.user.id;
    check(
      typeof id === "string" &&
        /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(id),
    );
    const tenants = await api(page, "/api/v1/tenants");
    check(tenants.status === 200 && tenants.data.items.length === 0);
    const cookies = (await page.context().cookies(origin)).filter(
      (c) => c.name === "fc_session",
    );
    check(
      cookies.length === 1 &&
        cookies[0].httpOnly &&
        /^[a-f0-9]{64}$/.test(cookies[0].value),
    );
    const cookie = cookies[0].value;
    await close(page);
    return { id, cookie };
  }
  async function native(user) {
    const page = await start();
    stage("broker local proof");
    await (
      await action(page, "login", user)
    )();
    return signed(page);
  }
  try {
    probe = await context();
    owned.add(probe);
    const local = await native("local");
    // This form predates the link. It cannot remove the new association.
    const stale = await start();
    const staleUnlink = await action(stale, "unlink", "local");
    await submit(await provider("twin"), "same email", "cancelled", "cancel");
    await submit(
      await provider("upstream"),
      "bad password",
      "error",
      "link",
      "local",
      "other",
    );
    await submit(
      await provider("upstream"),
      "link",
      "changed",
      "link",
      "local",
    );
    stage("broker link revocation");
    await deny(local.cookie);
    stage("broker stale unlink");
    await staleUnlink();
    check((await outcome(stale)) === "error");
    await submit(
      await provider("minimal"),
      "conflict",
      "error",
      "link",
      "local",
    );
    const linked = await signed(await provider("upstream"));
    check(linked.id === local.id);
    await submit(await start(), "unlink", "changed", "unlink", "local");
    stage("broker unlink revocation");
    await deny(linked.cookie);
    await submit(
      await provider("upstream"),
      "retired link",
      "cancelled",
      "cancel",
    );
    check((await native("local")).id === local.id);
    const locked = await signed(await provider("only"));
    check(locked.id !== local.id);
    await submit(
      await start(),
      "last method",
      "error",
      "unlink",
      "locked",
      "local",
    );
    check((await signed(await provider("only"))).id === locked.id);
    const other = await native("other");
    check(other.id !== local.id && other.id !== locked.id);
    // Two valid proofs for the same external subject race for different owners.
    const a = await provider("minimal"),
      b = await provider("minimal");
    stage("broker race prepare");
    const first = await action(a, "link", "local"),
      second = await action(b, "link", "other");
    stage("broker race submit");
    await Promise.all([first(), second()]);
    stage("broker race outcome");
    const results = await Promise.all([outcome(a), outcome(b)]);
    check(results.includes("changed") && results.includes("error"));
    const winner = results[0] === "changed" ? local : other;
    check((await signed(await provider("minimal"))).id === winner.id);
    return {
      passed: true,
      local_login: true,
      same_email_unlinked: true,
      cancellation_denied: true,
      wrong_proof_denied: true,
      missing_email_linked: true,
      old_sessions_denied: true,
      conflict_denied: true,
      unlink_verified: true,
      last_method_preserved: true,
      stable_identity: true,
      automatic_membership_absent: true,
      race_one_winner: true,
      stale_unlink_denied: true,
    };
  } catch {
    throw failure();
  } finally {
    const results = await Promise.allSettled(
      Array.from(owned, (c) => c.close()),
    );
    check(results.every((r) => r.status === "fulfilled"));
  }
}
