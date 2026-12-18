// Private P2-43 synthetic issuer. Never emit phones, form contents or auth URLs.
import { spawnSync } from "node:child_process";
import { randomInt } from "node:crypto";
import { validateLifecycleFormAction } from "./identity-capture.mjs";

const PHONES = { primary: "+12025550123", replacement: "+12025550124" };
const failure = () => new Error("Owned phone check unavailable");
function check(value) {
  if (!value) throw failure();
}

export async function verifyPhoneLifecycle({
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
  check(
    typeof input.phone_control === "string" &&
      input.phone_control.startsWith("/"),
  );
  const oldPassword = input.registration_password,
    newPassword = input.recovery_password;
  check(
    [oldPassword, newPassword].every(
      (v) => typeof v === "string" && v.length >= 12 && v.length <= 128,
    ) && oldPassword !== newPassword,
  );
  const owned = [],
    sent = new Map();
  let identity, key;
  const poll = (actor, purpose) => {
    const r = spawnSync("python3", [input.phone_control], {
      input: JSON.stringify({ op: "read", actor, purpose }),
      encoding: "utf8",
      timeout: 8000,
      maxBuffer: 1024,
    });
    check(r.status === 0);
    const value = JSON.parse(r.stdout);
    if (value?.ok === false && Object.keys(value).length === 1) return null;
    check(
      value?.ok === true && Object.keys(value).sort().join(",") === "code,ok",
    );
    check(
      typeof value.code === "string" &&
        (purpose === "notice"
          ? value.code === ""
          : /^[0-9]{6}$/.test(value.code)),
    );
    return value.code;
  };
  async function capture(actor, purpose) {
    stage("phone " + purpose + " capture");
    const deadline = performance.now() + 15000;
    do {
      const code = poll(actor, purpose);
      if (code !== null) {
        if (purpose !== "notice") sent.set(actor, performance.now());
        return code;
      }
      await new Promise((resolve) => setTimeout(resolve, 300));
    } while (performance.now() < deadline);
    throw failure();
  }
  async function form(page, id) {
    const f = page.locator("#fc-phone-" + id);
    await f.waitFor({ timeout: 15000 });
    check(
      new URL(page.url()).origin === issuer &&
        (await f
          .getAttribute("method")
          .then((m) => m?.toLowerCase() === "post")),
    );
    validateLifecycleFormAction(await f.getAttribute("action"), "authenticate");
    return f;
  }
  async function submit(f) {
    const button = f.locator('button[type="submit"]');
    check((await button.count()) === 1);
    await button.click({ timeout: 15000 });
  }
  async function start(purpose, actor, { password, recovery } = {}) {
    const destination = purpose === "change" ? "replacement" : actor;
    if (sent.has(destination)) {
      stage("phone " + purpose + " cooldown");
      const delay = 61000 - (performance.now() - sent.get(destination));
      if (delay > 0) await new Promise((resolve) => setTimeout(resolve, delay));
    }
    stage("phone " + purpose + " entry");
    const c = await context();
    owned.push(c);
    const page = await c.newPage();
    if (purpose === "signup") {
      for (const suffix of [
        "",
        "?tenant=other",
        "?tenant=other&tenant=fincopilot",
      ]) {
        const denied = await c.request.get(
          origin + "/api/auth/login" + suffix,
          { maxRedirects: 0 },
        );
        check(denied.status() === 404);
      }
    }
    await page.goto(origin + "/api/auth/login?tenant=fincopilot");
    const f = await form(page, "start");
    await f.locator("[name=purpose]").selectOption(purpose);
    await f.locator("[name=phone]").fill(PHONES[actor]);
    if (purpose === "change")
      await f.locator("[name=replacement]").fill(PHONES.replacement);
    if (password) await f.locator("[name=password]").fill(password);
    if (recovery) await f.locator("[name=recovery]").fill(recovery);
    stage("phone " + purpose + " submit");
    await submit(f);
    await form(page, "code");
    return { page, c, purpose, destination };
  }
  async function denySession(c, cookie) {
    const res = await c.request.get(origin + "/api/auth/session", {
      maxRedirects: 0,
      timeout: 10000,
      headers: cookie ? { Cookie: "fc_session=" + cookie } : {},
    });
    check(res.status() === 401);
  }
  async function enter(flow, code, wrong = false) {
    stage(
      "phone " + flow.purpose + (wrong ? " wrong challenge" : " challenge"),
    );
    const f = await form(flow.page, "code");
    await f.locator("[name=code]").fill(code);
    await submit(f);
    if (wrong) {
      stage("phone " + flow.purpose + " rejection");
      await flow.page.locator("#fc-phone-error").waitFor({ timeout: 15000 });
      await form(flow.page, "code");
      stage("phone " + flow.purpose + " session denial");
      await denySession(flow.c);
    }
  }
  async function decoy(purpose, actor, values) {
    const flow = await start(purpose, actor, values);
    check(poll(actor, purpose) === null);
    await enter(flow, String(randomInt(1000000)).padStart(6, "0"), true);
    stage("phone " + purpose + " capture denial");
    check(poll(actor, purpose) === null);
  }
  async function confirm(flow, password) {
    stage("phone " + flow.purpose + " key");
    const f = await form(flow.page, "confirm");
    const next = (
      await flow.page.locator("#fc-recovery-key").textContent()
    )?.trim();
    check(
      typeof next === "string" &&
        /^[a-zA-Z0-9_-]{43}$/.test(next) &&
        next !== key,
    );
    await f.locator("[name=confirmKey]").fill(next);
    if (password) await f.locator("[name=newPassword]").fill(password);
    check(
      (await f.locator("[name=newPassword]").count()) === (password ? 1 : 0),
    );
    check(await f.evaluate((element) => element.checkValidity()));
    const [response] = await Promise.all([
      flow.page.waitForResponse(
        (r) =>
          r.request().method() === "POST" && new URL(r.url()).origin === issuer,
        { timeout: 15000 },
      ),
      submit(f),
    ]);
    check(response.status() >= 200 && response.status() < 400);
    key = next;
    if (flow.purpose !== "signup") {
      stage("phone " + flow.purpose + " completed");
      await flow.page.locator("#fc-phone-changed").waitFor({ timeout: 15000 });
      check(new URL(flow.page.url()).origin === issuer);
      stage("phone " + flow.purpose + " after change");
      await denySession(flow.c);
      await capture(
        flow.purpose === "change" ? "primary" : "replacement",
        "notice",
      );
    }
  }
  async function signedIn(flow) {
    stage("phone " + flow.purpose + " application identity");
    await flow.page.waitForURL(origin + "/today", { timeout: 15000 });
    const session = await api(flow.page, "/api/auth/session");
    check(session.status === 200 && session.data.active_tenant === null);
    const id = session.data.user.id;
    check(
      typeof id === "string" &&
        /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(id),
    );
    if (identity) check(id === identity);
    identity = id;
    const tenants = await api(flow.page, "/api/v1/tenants");
    check(tenants.status === 200 && tenants.data.items.length === 0);
    for (const path of ["/api/v1/workspaces", "/api/auth/entry"]) {
      check((await api(flow.page, path)).status === 404);
    }
    const cookies = (await flow.c.cookies(origin)).filter(
      (value) => value.name === "fc_session",
    );
    check(cookies.length === 1 && /^[a-f0-9]{64}$/.test(cookies[0].value));
    return cookies[0].value;
  }
  try {
    const signup = await start("signup", "primary");
    const code = await capture("primary", "signup");
    await enter(signup, (code[0] === "0" ? "1" : "0") + code.slice(1), true);
    await enter(signup, code);
    await confirm(signup, oldPassword);
    const first = await signedIn(signup);
    const retired = key;
    const change = await start("change", "primary", {
      password: oldPassword,
      recovery: key,
    });
    await enter(change, await capture("replacement", "change"));
    await confirm(change);
    stage("phone change old session denial");
    await denySession(signup.c, first);

    await decoy("login", "primary", { password: oldPassword });
    await decoy("recovery", "replacement", {
      recovery: retired,
    });
    const recovery = await start("recovery", "replacement", { recovery: key });
    await enter(recovery, await capture("replacement", "recovery"));
    await confirm(recovery, newPassword);
    await decoy("login", "replacement", { password: oldPassword });

    const updated = await start("login", "replacement", {
      password: newPassword,
    });
    await enter(updated, await capture("replacement", "login"));
    await signedIn(updated);

    // Wait out the cooldown before attributing this denial to the rolling limit.
    await decoy("login", "replacement", { password: newPassword });
    stage("phone login final checks");
    return {
      passed: true,
      wrong_code_denied: true,
      signup_verified: true,
      automatic_membership_absent: true,
      independent_proof_required: true,
      recovery_verified: true,
      retired_key_denied: true,
      prior_password_denied: true,
      old_sessions_denied: true,
      contact_change_verified: true,
      stable_identity: true,
      quota_denied: true,
    };
  } catch {
    throw failure();
  } finally {
    key = undefined;
    const results = await Promise.allSettled(owned.map((c) => c.close()));
    check(results.every((r) => r.status === "fulfilled"));
  }
}
