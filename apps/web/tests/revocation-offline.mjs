// The negative owned-issuer probe never redeems codes or configures offline grants.
import {
  fillCredentialFields,
  validateLifecycleContinuation,
  validateLifecycleFormAction,
} from "./identity-capture.mjs";

const origin = "http://localhost:13000",
  issuer = "http://localhost:18080";
const authorizationPath = "/realms/fincopilot-dev/protocol/openid-connect/auth";
const issuerName = issuer + "/realms/fincopilot-dev";
const UUID = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const fail = () => new Error("Owned offline grant denial check failed");
const check = (value) => {
  if (!value) throw fail();
};

export function offlineAuthorization(value) {
  try {
    const initial = new URL(validateLifecycleContinuation(value));
    check(
      initial.origin === issuer &&
        initial.pathname === authorizationPath &&
        initial.searchParams.get("scope") === "openid email",
    );
    check(
      initial.searchParams.get("code_challenge_method") === "S256" &&
        /^[A-Za-z0-9_-]{43}$/.test(
          initial.searchParams.get("code_challenge") ?? "",
        ),
    );
    for (const key of ["state", "nonce"])
      check(/^[a-f0-9]{64}$/.test(initial.searchParams.get(key) ?? ""));
    const changed = new URL(initial);
    changed.searchParams.set("scope", "openid email offline_access");
    for (const [key, content] of initial.searchParams)
      if (key !== "scope") check(changed.searchParams.get(key) === content);
    check(changed.searchParams.size === initial.searchParams.size);
    return { url: changed.href, state: initial.searchParams.get("state") };
  } catch {
    throw fail();
  }
}

export function validateOfflineDenialCallback(value, state) {
  try {
    check(typeof state === "string" && /^[a-f0-9]{64}$/.test(state));
    check(
      typeof value === "string" &&
        value.length <= 16384 &&
        !/[\u0000-\u0020\u007f]/.test(value),
    );
    const url = new URL(value);
    check(
      url.origin === origin &&
        url.pathname === "/api/auth/callback" &&
        !url.username &&
        !url.password &&
        !url.hash,
    );
    const seen = new Set();
    for (const [key, content] of url.searchParams) {
      check(
        [
          "error",
          "error_description",
          "state",
          "iss",
          "session_state",
        ].includes(key) &&
          !seen.has(key) &&
          content.length > 0 &&
          content.length <= 4096 &&
          !/[\u0000-\u001f\u007f]/.test(content),
      );
      seen.add(key);
    }
    check(
      url.searchParams.get("error") === "invalid_scope" &&
        url.searchParams.get("state") === state,
    );
    if (seen.has("iss")) check(url.searchParams.get("iss") === issuerName);
    return { denied: true };
  } catch {
    throw fail();
  }
}

export function parseOfflineScopeError(raw) {
  try {
    check(typeof raw === "string" && Buffer.byteLength(raw, "utf8") <= 16384);
    const string =
      '"(?:[^"\\\\\\x00-\\x1f]|\\\\(?:["\\\\/bfnrt]|u[0-9a-fA-F]{4}))*"';
    const pattern = new RegExp(
      "^\\s*\\{\\s*(" +
        string +
        ")\\s*:\\s*(" +
        string +
        ")(?:\\s*,\\s*(" +
        string +
        ")\\s*:\\s*(" +
        string +
        "))?\\s*\\}\\s*$",
    );
    const matched = pattern.exec(raw);
    check(matched !== null);
    const keys = [
      JSON.parse(matched[1]),
      ...(matched[3] === undefined ? [] : [JSON.parse(matched[3])]),
    ];
    check(
      new Set(keys).size === keys.length &&
        keys.every((key) => ["error", "error_description"].includes(key)),
    );
    const value = JSON.parse(raw);
    check(value.error === "invalid_scope");
    if (value.error_description !== undefined)
      check(
        typeof value.error_description === "string" &&
          value.error_description.length <= 4096,
      );
    return { denied: true };
  } catch {
    throw fail();
  }
}

export async function observeOfflineAuthorization({
  page,
  authorization,
  stage,
}) {
  try {
    const attempt = offlineAuthorization(authorization);
    let callback = null,
      resolveCallback,
      callbackCount = 0,
      badCallback = false;
    const finishedCallback = new Promise((resolve) => {
      resolveCallback = resolve;
    });
    await page.route(origin + "/api/auth/callback**", async (route) => {
      callbackCount++;
      let valid = false;
      try {
        validateOfflineDenialCallback(route.request().url(), attempt.state);
        valid = true;
      } catch {
        /* Codes and malformed errors are aborted, never redeemed. */
      }
      badCallback ||= !valid || callbackCount !== 1;
      try {
        await route.abort("blockedbyclient");
        callback = { valid: !badCallback, aborted: true };
      } catch {
        callback = { valid: false, aborted: false };
      }
      resolveCallback();
    });
    stage("credential offline actual authorization scope denial");
    let response = null;
    try {
      response = await page.goto(attempt.url, { timeout: 15000 });
    } catch {
      /* A deliberately aborted error callback makes navigation fail. */
    }
    if (response === null && callback === null) {
      let timer;
      try {
        await Promise.race([
          finishedCallback,
          new Promise((resolve) => {
            timer = setTimeout(resolve, 3000);
          }),
        ]);
      } finally {
        clearTimeout(timer);
      }
    }
    if (callback !== null) {
      check(callback.valid && callback.aborted);
      return { denial: "invalid_scope_callback", no_token_redemption: true };
    }
    check(
      response !== null &&
        response.status() === 400 &&
        response.url() === attempt.url,
    );
    const headers = response.headers();
    check(/^application\/json(?:\s*;|$)/i.test(headers["content-type"] ?? ""));
    // Read only an explicitly bounded, non-chunked reply from this same genuine
    // authorize request. Missing length is unavailable evidence, not acceptance.
    const length = headers["content-length"];
    check(
      typeof length === "string" &&
        /^(0|[1-9][0-9]{0,4})$/.test(length) &&
        Number(length) <= 16384 &&
        !headers["transfer-encoding"],
    );
    const body = await response.body();
    check(
      Buffer.isBuffer(body) &&
        body.length === Number(length) &&
        body.length <= 16384,
    );
    const decoded = body.toString("utf8");
    check(Buffer.from(decoded, "utf8").equals(body));
    parseOfflineScopeError(decoded);
    check(callback === null);
    return { denial: "invalid_scope_response", no_token_redemption: true };
  } catch {
    throw fail();
  }
}

export function validateOfflineEvidence(value) {
  check(
    value &&
      Object.keys(value).sort().join(",") ===
        "denial,no_token_redemption,offline_grant_denied,passed,pending,same_identity,scope,scope_only_change",
  );
  check(
    value.scope === "owned-L1-offline-grant-denial-subset" &&
      ["invalid_scope_callback", "invalid_scope_response"].includes(
        value.denial,
      ),
  );
  for (const key of [
    "passed",
    "offline_grant_denied",
    "no_token_redemption",
    "same_identity",
    "scope_only_change",
  ])
    check(value[key] === true);
  check(
    Array.isArray(value.pending) &&
      value.pending.join(",") ===
        "CR-07-restart,CR-07-existing-offline-authority,CR-06,CR-08,CR-10,CR-12-complete",
  );
  return value;
}

export async function verifyRevocationOffline({
  context,
  api,
  origin: actualOrigin,
  issuer: actualIssuer,
  actor,
  localUserId,
  password,
  stage,
}) {
  check(
    actualOrigin === origin &&
      actualIssuer === issuer &&
      UUID.test(actor?.actor_handle) &&
      UUID.test(localUserId) &&
      typeof password === "string" &&
      password.length >= 32 &&
      password.length <= 128,
  );
  let c,
    originalError = null,
    proof;
  try {
    c = await context();
    const page = await c.newPage();
    stage("credential offline genuine normal password login");
    await page.goto(origin + "/api/auth/login");
    const form = page.locator("#kc-form-login");
    check((await form.count()) === 1);
    validateLifecycleFormAction(
      await form.getAttribute("action"),
      "authenticate",
    );
    await fillCredentialFields(page, { username: actor.recipient, password });
    await page.locator("#kc-login").click();
    await page.waitForURL(origin + "/today", { timeout: 15000 });
    const before = await api(page, "/api/auth/session");
    check(
      before.status === 200 &&
        before.data.user.id === localUserId &&
        before.data.active_tenant === null,
    );
    const start = await c.request.get(origin + "/api/auth/login", {
      maxRedirects: 0,
      timeout: 10000,
    });
    check(start.status() === 302);
    const denial = await observeOfflineAuthorization({
      page,
      authorization: start.headers().location,
      stage,
    });
    stage("credential offline original identity remains without new authority");
    const app = await c.newPage();
    await app.goto(origin + "/login");
    const after = await api(app, "/api/auth/session"),
      tenants = await api(app, "/api/v1/tenants");
    check(
      after.status === 200 &&
        after.data.user.id === localUserId &&
        after.data.active_tenant === null &&
        tenants.status === 200 &&
        tenants.data.items.length === 0,
    );
    proof = {
      passed: true,
      scope: "owned-L1-offline-grant-denial-subset",
      offline_grant_denied: true,
      no_token_redemption: denial.no_token_redemption,
      denial: denial.denial,
      same_identity: true,
      scope_only_change: true,
      pending: [
        "CR-07-restart",
        "CR-07-existing-offline-authority",
        "CR-06",
        "CR-08",
        "CR-10",
        "CR-12-complete",
      ],
    };
  } catch {
    originalError = fail();
  } finally {
    if (c) {
      try {
        await c.close();
      } catch {
        if (!originalError) originalError = fail();
      }
    }
  }
  if (originalError) throw originalError;
  return validateOfflineEvidence(proof);
}
