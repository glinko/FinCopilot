// P2-44, P2-45 and P2-47. The only information returned to the parent is the closed proof below.
const failure = () => new Error("Owned broker check unavailable");
function check(value) {
  if (!value) throw failure();
}

const primary = "/realms/fincopilot-dev/";
const upstream = "/realms/owned-upstream/";
const socialCases = {
  google: [
    "cancel",
    "wrong-nonce",
    "wrong-issuer",
    "wrong-audience",
    "expired",
  ],
  apple: ["cancel", "wrong-nonce", "wrong-issuer", "wrong-audience", "expired"],
  facebook: ["cancel", "wrong-app", "mismatch", "expired", "revoked"],
};

function one(url, name) {
  const values = url.searchParams.getAll(name);
  check(values.length === 1 && values[0].length > 0);
  return values[0];
}

export function verifySocialAuthorization(u, social) {
  check(Object.hasOwn(socialCases, social));
  const client = "owned-" + social;
  if (social === "apple") {
    check(
      u.origin === "https://apple.invalid" &&
        !u.username &&
        !u.password &&
        !u.hash &&
        u.pathname === "/authorize" &&
        u.searchParams.size === 9,
    );
    check(
      one(u, "client_id") === client &&
        one(u, "redirect_uri") ===
          "https://broker.invalid" + primary + "broker/owned-apple/endpoint",
    );
    check(
      one(u, "response_mode") === "form_post" &&
        one(u, "response_type") === "code" &&
        one(u, "scope") === "name email",
    );
    check(
      one(u, "code_challenge_method") === "S256" &&
        /^[A-Za-z0-9_-]{43}$/.test(one(u, "code_challenge")) &&
        /^[A-Za-z0-9_-]{43}$/.test(one(u, "state")),
    );
    one(u, "nonce");
    return;
  }
  check(
    u.origin === "http://localhost:18080" &&
      !u.username &&
      !u.password &&
      !u.hash,
  );
  check(
    u.pathname === "/" + client + "/authorize" &&
      one(u, "client_id") === client,
  );
  check(
    one(u, "redirect_uri") ===
      u.origin + primary + "broker/" + client + "/endpoint",
  );
  check(one(u, "response_type") === "code");
  check(
    one(u, "code_challenge_method") === "S256" &&
      /^[A-Za-z0-9_-]{43}$/.test(one(u, "code_challenge")),
  );
  const scope = one(u, "scope").split(" ").sort().join(" ");
  if (social === "google") {
    check(scope === "email openid" && one(u, "prompt") === "login");
    one(u, "nonce");
  } else {
    check(
      scope === "email" &&
        !u.searchParams.has("prompt") &&
        !u.searchParams.has("nonce"),
    );
  }
  one(u, "state");
  check(u.searchParams.size === (social === "google" ? 9 : 7));
}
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
  const { passwords, social, actors } = input;
  check(social === undefined || Object.hasOwn(socialCases, social));
  const alias = "owned-" + (social ?? "oidc");
  const broker = primary + "broker/" + alias + "/";
  const apple = social === "apple";
  const special = apple ? "relay-twin" : social === "google" ? "hd" : "partial";
  const providerPasswords = social ? actors : passwords;
  const names = ["twin", "upstream", "minimal", "only"];
  if (social) names.push(...socialCases[social], special);
  if (apple) names.push("changed", "relay");
  const secrets = [
    passwords?.local,
    passwords?.other,
    ...names.map((k) => providerPasswords?.[k]),
  ];
  check(
    secrets.every(
      (s) => typeof s === "string" && s.length >= 12 && s.length <= 128,
    ) && new Set(secrets).size === secrets.length,
  );
  const owned = new Set(),
    states = new Set(),
    nonces = new Set();
  let probe;
  let seenUpstream = false;
  async function copyAppleForm(context, post) {
    const copy = await context.newPage();
    const markup = await post.evaluate((el) => el.outerHTML);
    await copy.route("https://apple.invalid/retry", (route) =>
      route.fulfill({ contentType: "text/html", body: markup }),
    );
    await copy.goto("https://apple.invalid/retry");
    return copy;
  }
  async function expectRejectedPost(copy) {
    const [denied] = await Promise.all([
      copy.waitForResponse(
        (r) => r.url() === "https://broker.invalid" + broker + "endpoint",
        wait,
      ),
      copy.locator("#apple-return").click(wait),
    ]);
    check(denied.status() === 400);
    await copy.close();
  }
  function location(raw) {
    check(typeof raw === "string" && raw.length > 0 && raw.length <= 16384);
    const url = new URL(raw, issuer);
    check(url.origin === issuer && !url.username && !url.password && !url.hash);
    return url;
  }
  function authorize(raw, external) {
    const u = external && apple ? new URL(raw) : location(raw);
    if (external && social) {
      verifySocialAuthorization(u, social);
      const state = one(u, "state");
      check(!states.has(state));
      states.add(state);
      if (social === "google" || apple) {
        const nonce = one(u, "nonce");
        check(!nonces.has(nonce));
        nonces.add(nonce);
      }
      return;
    }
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
    if (external && social) {
      check((await f.getAttribute("method"))?.toLowerCase() === "post");
      check(
        (await f.getAttribute("action")) ===
          (apple ? "/authorize" : "/" + alias + "/authorize"),
      );
      check((await f.locator("#kc-login").getAttribute("formaction")) === null);
      check(
        /^[A-Za-z0-9_-]{43}$/.test(
          await f.locator('input[type="hidden"][name="handle"]').inputValue(),
        ),
      );
      return f;
    }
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
  async function start(tenant) {
    stage("broker local entry");
    const c = await context();
    owned.add(c);
    const page = await c.newPage();
    await page.goto(
      origin + "/api/auth/login" + (tenant ? "?tenant=" + tenant.slug : ""),
      wait,
    );
    await form(page, "start");
    stage("broker local policy");
    authorize(page.url(), false);
    return page;
  }
  async function provider(actor, tenant) {
    const page = await start(tenant);
    stage("broker upstream entry");
    const a = page.locator("a#fc-broker-provider");
    await a.waitFor(wait);
    check(location(await a.getAttribute("href")).pathname === broker + "login");
    const nativeAuth = apple
      ? page.waitForRequest(
          (r) => r.url().split("?")[0] === issuer + "/owned-apple/authorize",
          wait,
        )
      : null;
    await a.click(wait);
    const nativeState = apple
      ? one(location((await nativeAuth).url()), "state")
      : null;
    stage("broker provider form " + actor);
    const f = await form(page, "upstream");
    stage("broker upstream policy");
    authorize(page.url(), true);
    stage("broker upstream proof " + actor);
    await f.locator("#username").fill(actor);
    await f.locator("#password").fill(providerPasswords[actor]);
    if (social) {
      const state = apple ? nativeState : one(location(page.url()), "state");
      let submit = f.locator("#kc-login");
      let replay;
      if (apple) {
        const externalState = one(new URL(page.url()), "state");
        check(externalState !== nativeState);
        const [cookie] = await page.context().cookies("https://broker.invalid");
        check(
          cookie.name === "__Host-apple-" + externalState &&
            cookie.httpOnly &&
            cookie.secure &&
            cookie.sameSite === "None",
        );
        await submit.click(wait);
        stage("broker apple post " + actor);
        const post = page.locator("#apple-post");
        await post.waitFor(wait);
        check(
          (await post.getAttribute("action")) ===
            "https://broker.invalid" + broker + "endpoint" &&
            (await post.getAttribute("method")) === "post",
        );
        check(
          (await post.locator('[name="state"]').inputValue()) === externalState,
        );
        if (actor === "upstream" && input.admission === undefined) {
          const first = !seenUpstream;
          check(
            (await post.locator('[name="user"]').count()) === (first ? 1 : 0),
          );
          seenUpstream = true;
          if (first) {
            stage("broker apple browser binding");
            await expectRejectedPost(await copyAppleForm(probe, post));
            replay = await copyAppleForm(page.context(), post);
          }
        }
        if (actor === "cancel") {
          check(
            (await post.locator('[name="error"]').inputValue()) ===
              "user_cancelled_authorize",
          );
          replay = await copyAppleForm(page.context(), post);
        }
        submit = post.locator("#apple-return");
      }
      const [response] = await Promise.all([
        page.waitForResponse(
          (r) =>
            r.url().split("?")[0] === issuer + broker + "endpoint" &&
            r.request().isNavigationRequest(),
          wait,
        ),
        submit.click(wait),
        ...(apple
          ? [
              page
                .waitForResponse(
                  (r) =>
                    r.url() ===
                      "https://broker.invalid" + broker + "endpoint" &&
                    r.request().method() === "POST",
                  wait,
                )
                .then((r) => check(r.status() === 303)),
            ]
          : []),
      ]);
      if (replay) {
        stage("broker apple replay");
        await expectRejectedPost(replay);
      }
      stage("broker callback " + actor);
      const callback = location(response.url());
      check(
        one(callback, "state") === state && callback.searchParams.size === 2,
      );
      if (actor === "cancel") check(one(callback, "error") === "access_denied");
      else check(/^[A-Za-z0-9_-]{43}$/.test(one(callback, "code")));
      stage("broker status " + actor);
      if (response.status() === 502) {
        // Keycloak reports rejected upstream identities as Bad Gateway.
        // A proxy/network failure must never count as a broker denial.
        check(actor !== "cancel" && socialCases[social].includes(actor));
        stage("broker error page " + actor);
        await page.locator("#kc-error-message").waitFor(wait);
      } else {
        check(response.status() >= 200 && response.status() < 500);
      }
    } else {
      await f.locator("#kc-login").click(wait);
    }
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
    if (input.admission !== undefined) return await verifyAdmission();
    probe = await context();
    owned.add(probe);
    const local = await native("local");
    if (social) {
      for (const actor of socialCases[social]) {
        const page = await provider(actor);
        stage("broker denial " + actor);
        await page.waitForLoadState("domcontentloaded", wait);
        const final = new URL(page.url());
        check(
          (final.origin === issuer && final.pathname.startsWith(primary)) ||
            final.href === origin + "/login?auth=retry",
        );
        check(
          (await page
            .locator("#fc-broker-link, #fc-broker-changed")
            .count()) === 0,
        );
        await noSession(page);
        await close(page);
      }
      await submit(await provider(special), special, "cancelled", "cancel");
    }
    // This form predates the link. It cannot remove the new association.
    const stale = await start();
    const staleUnlink = await action(stale, "unlink", "local");
    await submit(await provider("twin"), "same email", "cancelled", "cancel");
    await submit(
      await provider(apple ? "relay" : "upstream"),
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
    if (apple) {
      check((await signed(await provider("changed"))).id === local.id);
      await submit(
        await provider("relay-twin"),
        "other relay",
        "cancelled",
        "cancel",
      );
    }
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
      ...(apple
        ? {
            cross_site_post: true,
            relay_continuity: true,
            callback_replay_denied: true,
          }
        : {}),
    };
  } catch {
    throw failure();
  } finally {
    const results = await Promise.allSettled(
      Array.from(owned, (c) => c.close()),
    );
    check(results.every((r) => r.status === "fulfilled"));
  }

  async function verifyAdmission() {
    const { validateEnrollmentFixture } =
      await import("./customer-enrollment.mjs");
    const { validatePublishedBrand } = await import("./public-brand.mjs");
    check(social && ["minimal", "upstream"].includes(input.admissionActor));
    const fixture = validateEnrollmentFixture(
      input.admission,
      input.admission?.run_id,
    );
    const tenant = fixture.tenants.find((t) => t.mode === "open_customer");
    const admin = await start();
    stage("broker admission publish");
    await (
      await action(admin, "login", "other")
    )();
    await admin.waitForURL(origin + "/today", wait);
    const auth = await api(admin, "/api/auth/session");
    check(auth.status === 200 && auth.data.active_tenant === null);
    const headers = {
      "Content-Type": "application/json",
      "X-CSRF-Token": auth.data.csrf_token,
      "X-Session-Generation": auth.data.session_generation,
    };
    const path = `/api/v1/platform-management/tenants/${tenant.id}/brand-publications`;
    const current = await api(admin, path + "/current", { headers });
    check(current.status === 200 && current.data === null);
    const published = await api(admin, path, {
      method: "POST",
      headers,
      body: JSON.stringify({
        expected_revision: 0,
        request_id: crypto.randomUUID(),
        published: true,
        payload: {
          display_name: "Synthetic customer enrollment",
          logo_asset: "orbit",
          logo_revision: 1,
          accent_color: "#245cbd",
          canvas_color: "#f6f8fb",
          text_color: "#16283f",
          terms_path: "/terms",
          privacy_path: "/privacy",
          support_path: "/support",
          enrollment_mode: tenant.mode,
          allowed_methods: ["username_password"],
        },
      }),
    });
    check(published.status === 200);
    const brand = await api(admin, "/api/v1/public/tenants/" + tenant.slug);
    check(brand.status === 200 && brand.data.enrollment_mode === tenant.mode);
    validatePublishedBrand(brand.data, tenant.slug);
    await close(admin);

    // The final race in the first invocation may already have linked minimal to local.
    const actor = input.admissionActor;
    if (actor === "upstream") {
      await submit(
        await provider(actor),
        "admission link",
        "changed",
        "link",
        "local",
      );
    }
    const linked = await signed(await provider(actor));
    const base = origin + "/t/" + tenant.slug;
    const rejected = await provider(actor, tenant);
    stage("broker bound method rejection");
    await rejected.waitForURL(base + "/error", wait);
    check(
      !(await rejected.context().cookies(origin)).some(
        (c) => c.name === "fc_session",
      ),
    );
    await noSession(rejected);
    await close(rejected);

    const customer = await start(tenant);
    stage("broker bound password proof");
    await (
      await action(customer, "login", "local")
    )();
    await customer.waitForURL(base + "/continue", wait);
    const session = await api(customer, "/api/auth/session");
    const entry = await api(customer, "/api/auth/entry");
    check(
      session.status === 200 &&
        session.data.user.id === linked.id &&
        session.data.active_tenant === null &&
        entry.status === 200 &&
        entry.data.contact_verified === true &&
        entry.data.tenant === null &&
        entry.data.brand.slug === tenant.slug &&
        entry.data.brand.enrollment_mode === tenant.mode,
    );
    stage("broker admission explicit confirmation");
    const confirmation = customer.getByRole("checkbox", {
      name: "I confirm these terms and privacy notice, and want to join this organization.",
      exact: true,
    });
    const join = customer.getByRole("button", {
      name: "Join organization",
      exact: true,
    });
    await confirmation.waitFor(wait);
    const before = await api(customer, "/api/v1/tenants");
    check(
      before.status === 200 &&
        before.data.items.length === 0 &&
        !(await confirmation.isChecked()) &&
        (await join.isDisabled()),
    );
    await confirmation.check(wait);
    const [response] = await Promise.all([
      customer.waitForResponse(
        (r) =>
          r.url() === origin + "/api/v1/customer-enrollment/join" &&
          r.request().method() === "POST",
        wait,
      ),
      join.click(wait),
    ]);
    check(
      response.status() === 200 &&
        response.request().postDataJSON().confirmed === true,
    );
    const result = await response.json();
    check(result.state === "completed" && result.tenant_id === tenant.id);
    const after = await api(customer, "/api/v1/tenants");
    check(
      after.status === 200 &&
        after.data.items.length === 1 &&
        after.data.items[0].id === tenant.id &&
        after.data.items[0].role === "tenant_user",
    );
    await close(customer);
    return { passed: true, method_denied: true, explicit_join: true };
  }
}
