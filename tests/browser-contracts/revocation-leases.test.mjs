import assert from "node:assert/strict";
import test from "node:test";
import {
  prepareRevocationLeases,
  validateLeaseAuthorization,
  validateLeaseCallback,
  validateLeaseEvidence,
  validateLeaseOutcome,
  validateLeaseProbe,
} from "../../apps/web/tests/revocation-leases.mjs";

const origin = "http://localhost:13000",
  issuer = "http://localhost:18080";
const uuid = (index) =>
  "00000000-0000-4000-8000-" + String(index).padStart(12, "0");
const actor = { actor_handle: uuid(1) },
  localUserId = uuid(2);
const fail = { message: "Owned revocation lease check failed" };
const issued = (status = 200) => ({
  ok: true,
  outcome: status === 200 ? "issued" : "issued_api_denied",
  api_status: status,
  subject_matches: true,
  expiry_valid: true,
});
const invalid = () => ({ ok: true, outcome: "invalid_grant" });
const probe = (statuses) => ({
  ok: true,
  statuses,
  subject_matches: true,
  expiry_valid: true,
});
const authorization = (index = 1) =>
  issuer +
  "/realms/fincopilot-dev/protocol/openid-connect/auth?" +
  new URLSearchParams({
    client_id: "fincopilot-bff",
    redirect_uri: origin + "/api/auth/callback",
    response_type: "code",
    scope: "openid email",
    state: String(index).repeat(64),
    nonce: "b".repeat(64),
    code_challenge: "c".repeat(43),
    code_challenge_method: "S256",
  });
const callback = (auth = authorization()) =>
  origin +
  "/api/auth/callback?" +
  new URLSearchParams({
    code: "private-genuine-code",
    state: new URL(auth).searchParams.get("state"),
    iss: issuer + "/realms/fincopilot-dev",
    session_state: uuid(20),
  });
const evidence = () => ({
  passed: true,
  scope: "owned-L1-old-refresh-and-pending-code-subset",
  prechange_lease_issued: true,
  prechange_bearer_valid: true,
  pending_native_code_held: true,
  old_bearers_rejected: true,
  unexpired_authority: true,
  concurrent_refresh_issued: true,
  refresh_outcome: "invalid_grant",
  pending_code_outcome: "invalid_grant",
  pending: ["CR-06-concurrent", "CR-07", "CR-08", "CR-10", "CR-12-complete"],
});

function fixture(options = {}) {
  const calls = [],
    clones = [],
    stages = [];
  let begun = 0,
    committed = false;
  const sessions = [1, 2].map((index) => ({
    id: localUserId,
    context: {
      close: () => assert.fail("Existing SSO context must remain open"),
    },
    cookies: [
      {
        name: "KEYCLOAK_SESSION",
        value: "private-sso-" + index,
        domain: "localhost",
        path: "/realms/fincopilot-dev/",
        secure: false,
        httpOnly: true,
        sameSite: "Lax",
      },
      {
        name: "fc_session",
        value: String(index).repeat(64),
        domain: "localhost",
        path: "/",
        secure: false,
        httpOnly: true,
        sameSite: "Lax",
      },
    ],
  }));
  const context = async () => {
    const index = clones.length,
      clone = {
        closed: 0,
        aborted: 0,
        continued: 0,
        fetches: [],
        cookies: null,
        handler: null,
      };
    clones.push(clone);
    clone.addCookies = async (cookies) => {
      clone.cookies = cookies;
      if (options.addCookiesError === index)
        throw Error("private-cookie-value");
    };
    clone.route = async (pattern, handler) => {
      assert.equal(pattern, "**/*");
      clone.handler = handler;
    };
    clone.deliver = async (url, metadata = {}) => {
      await clone.handler({
        request: () => ({
          url: () => url,
          method: () => metadata.method ?? "GET",
          resourceType: () => {
            if (metadata.throw) throw Error("private-request-metadata");
            return metadata.resource ?? "other";
          },
          isNavigationRequest: () => {
            if (metadata.throw) throw Error("private-request-metadata");
            return metadata.navigation ?? false;
          },
        }),
        fetch: async (settings) => {
          assert.deepEqual(settings, {
            maxRedirects: 0,
            maxRetries: 0,
            timeout: 15000,
          });
          clone.fetches.push(settings);
          if (metadata.fetchError) throw Error("private-native-fetch-error");
          assert.ok(
            metadata.response,
            "Explicit native response fixture required",
          );
          return metadata.response;
        },
        abort: async (reason) => {
          assert.equal(reason, "blockedbyclient");
          clone.aborted++;
          if (options.abortError === index)
            throw Error("private-abort-error-and-token");
        },
        continue: async () => {
          clone.continued++;
          if (options.continueError === index)
            throw Error("private-route-error-and-token");
        },
      });
    };
    clone.newPage = async () => ({
      goto: async (url, settings) => {
        assert.deepEqual(settings, {
          waitUntil: "domcontentloaded",
          timeout: 15000,
        });
        assert.equal(
          clone.cookies.find((cookie) => cookie.name === "KEYCLOAK_SESSION")
            .value,
          "private-sso-" + (index + 1),
        );
        await clone.deliver(issuer + "/resources/login.css");
        if (options.navigate) return options.navigate(clone, url, index);
        await clone.deliver(callback(url));
        throw Error("Expected navigation abort with private code");
      },
      locator: () => assert.fail("No login or password fallback is permitted"),
    });
    clone.close = async () => {
      clone.closed++;
      if (options.closeError === index) throw Error("private-close-error");
    };
    return clone;
  };
  const rpc = async (op, value) => {
    calls.push({ op, value });
    if (options.rpc) {
      const custom = await options.rpc(op, value, committed, calls);
      if (custom !== undefined) return custom;
    }
    if (op === "lease_begin") {
      begun++;
      return {
        ok: true,
        lease_handle: uuid(10 + begun),
        authorization_url: authorization(begun),
      };
    }
    if (op === "lease_finish")
      return committed ? (options.pending ?? invalid()) : issued();
    if (op === "lease_refresh") {
      if (!committed) return options.during ?? issued();
      return options.refresh ?? invalid();
    }
    if (op === "lease_probe") {
      if (!committed) return probe([200]);
      if (value.lease_handle === uuid(12)) return probe([401]);
      const refreshed =
        calls.filter((call) => call.op === "lease_refresh").length === 2;
      return probe(
        refreshed && options.refresh?.outcome === "issued_api_denied"
          ? [401, 401, 401]
          : [401, 401],
      );
    }
    assert.fail("Unknown RPC");
  };
  return {
    input: {
      context,
      origin,
      issuer,
      actor,
      localUserId,
      rpc,
      sessions,
      stage: (value) => stages.push(value),
    },
    calls,
    clones,
    stages,
    commit: () => {
      committed = true;
    },
  };
}

function nativeRedirect(authorizationUrl, overrides = {}) {
  const value = {
    disposed: 0,
    url: () => overrides.url ?? authorizationUrl,
    status: () => overrides.status ?? 302,
    headersArray: async () => {
      if (overrides.headerError) throw Error("private-native-header-error");
      return (
        overrides.headers ?? [
          { name: "Location", value: callback(authorizationUrl) },
        ]
      );
    },
    dispose: async () => {
      value.disposed++;
      if (overrides.disposeError) throw Error("private-native-dispose-error");
    },
  };
  return value;
}

test("genuine first SSO redirect is fetched once without following it and is disposed before private exchange", async () => {
  for (const status of [302, 303]) {
    const responses = [];
    const f = fixture({
      navigate: async (clone, url) => {
        const response = nativeRedirect(url, { status });
        responses.push(response);
        await clone.deliver(url, {
          response,
          resource: "document",
          navigation: true,
        });
        throw Error("Expected private native navigation abort");
      },
    });
    const prepared = await prepareRevocationLeases(f.input);
    assert.equal(responses.length, 2);
    assert.ok(responses.every((response) => response.disposed === 1));
    assert.ok(
      f.clones.every(
        (clone) =>
          clone.fetches.length === 1 &&
          clone.aborted === 1 &&
          clone.continued === 1,
      ),
    );
    assert.deepEqual(
      f.calls.map((call) => call.op),
      ["lease_begin", "lease_finish", "lease_probe", "lease_begin"],
    );
    assert.equal(f.calls[1].value.callback_url, callback(authorization(1)));
    assert.ok(
      f.stages.includes(
        "credential revocation lease 0 native redirect HTTP" + status,
      ),
    );
    assert.ok(f.stages.every((value) => value.length <= 160));
    assert.equal(
      f.stages.some((value) =>
        /https?:|private-|code=|state=|nonce=/.test(value),
      ),
      false,
    );
    await prepared.dispose();
  }
});

test("invalid or uncertain first SSO responses never follow redirects or redeem a code", async () => {
  const marker = "private-native-response-and-token";
  const cases = [
    { status: 200 },
    { status: 307 },
    { url: callback(authorization(1)) },
    { url: issuer + "/realms/other/protocol/openid-connect/auth" },
    { headers: [] },
    { headers: [{ name: "Location", value: callback(authorization(2)) }] },
    {
      headers: [{ name: "Location", value: "https://" + marker + ".invalid/" }],
    },
    {
      headers: [
        { name: "Location", value: callback(authorization(1)) },
        { name: "lOcAtIoN", value: marker },
      ],
    },
    { headers: [{ name: "Location", value: "x".repeat(8193) }] },
    {
      headers: Array.from({ length: 129 }, () => ({
        name: "X-Private",
        value: marker,
      })),
    },
    { headers: { Location: callback(authorization(1)) } },
    { headerError: true },
    { disposeError: true },
    { abortError: true },
    { fetchError: true },
    { method: "POST" },
    { navigation: false },
  ];
  for (const settings of cases) {
    let response;
    const f = fixture({
      abortError: settings.abortError ? 0 : undefined,
      navigate: async (clone, url) => {
        response = nativeRedirect(url, settings);
        await clone.deliver(url, {
          response,
          resource: "document",
          navigation: settings.navigation ?? true,
          method: settings.method ?? "GET",
          fetchError: settings.fetchError,
        });
        throw Error(marker);
      },
    });
    await assert.rejects(() => prepareRevocationLeases(f.input), fail);
    const fetched =
      !settings.fetchError &&
      settings.method !== "POST" &&
      settings.navigation !== false;
    assert.equal(response.disposed, fetched ? 1 : 0);
    assert.equal(
      f.clones[0].fetches.length,
      settings.method === "POST" || settings.navigation === false ? 0 : 1,
    );
    assert.equal(f.clones[0].continued, 1); // Only the unrelated issuer stylesheet, never auth or callback.
    assert.equal(f.clones[0].aborted, 1);
    assert.equal(f.clones[0].closed, 1);
    assert.equal(
      f.calls.some((call) => call.op === "lease_finish"),
      false,
    );
    const rendered = JSON.stringify(f.stages);
    for (const secret of [
      marker,
      "private-native",
      "http://",
      "https://",
      "private-genuine-code",
      "code=",
      "state=",
      "nonce=",
    ])
      assert.equal(rendered.includes(secret), false);
    assert.ok(f.stages.every((value) => value.length <= 160));
  }
});

test("a separately routed callback after a captured native redirect remains a duplicate denial", async () => {
  let response;
  const f = fixture({
    navigate: async (clone, url) => {
      response = nativeRedirect(url);
      await clone.deliver(url, {
        response,
        resource: "document",
        navigation: true,
      });
      await clone.deliver(callback(url), {
        resource: "document",
        navigation: true,
      });
    },
  });
  await assert.rejects(() => prepareRevocationLeases(f.input), fail);
  assert.equal(response.disposed, 1);
  assert.equal(f.clones[0].aborted, 2);
  assert.equal(
    f.calls.some((call) => call.op === "lease_finish"),
    false,
  );
  assert.ok(f.stages.at(-1).includes("failure duplicatecallback"));
});

test("prechange diagnostics distinguish both indexed leases without exposing their authority", async () => {
  const f = fixture();
  const prepared = await prepareRevocationLeases(f.input);
  for (const index of [0, 1]) {
    const prefix = "credential revocation lease " + index + " ";
    for (const detail of [
      "begin RPC",
      "begin receipt valid yes",
      "authorization validation",
      "authorization verified context allocation",
      "cookie load",
      "cookies loaded native route setup",
      "native SSO navigation",
      "callback count 1 invalid no captured yes failure none origin none path none res none nav none",
    ])
      assert.ok(f.stages.includes(prefix + detail));
  }
  assert.ok(
    f.stages.includes("credential revocation lease 0 exchange outcome issued"),
  );
  assert.ok(
    f.stages.includes("credential revocation lease 0 bearer probe HTTP200"),
  );
  assert.equal(
    f.stages.at(-1),
    "credential revocation lease 1 pending native code held",
  );
  for (const value of [
    "http://",
    "private-",
    localUserId,
    actor.actor_handle,
    "lease_handle",
    "authorization_url",
  ])
    assert.equal(f.stages.join(" ").includes(value), false);
  assert.ok(
    f.stages.every(
      (value) => value.length <= 160 && /^[a-zA-Z0-9 /_-]+$/.test(value),
    ),
  );
  await prepared.dispose();
});

test("first route failure is a closed reason with coarse origin/path and never reflects authority", async () => {
  const privateMarker = "private-route-material-should-never-escape";
  const cases = [
    {
      reason: "foreignorigin",
      origin: "application",
      path: "login",
      navigate: async (clone) =>
        clone.deliver(origin + "/login?token=" + privateMarker),
    },
    {
      reason: "foreignorigin",
      origin: "application",
      path: "auth-session",
      navigate: async (clone) =>
        clone.deliver(origin + "/api/auth/session?token=" + privateMarker),
    },
    {
      reason: "foreignorigin",
      origin: "application",
      path: "other",
      navigate: async (clone) => clone.deliver(origin + "/" + privateMarker),
    },
    {
      reason: "foreignorigin",
      origin: "other",
      path: "other",
      navigate: async (clone) =>
        clone.deliver("https://" + privateMarker + ".invalid/private"),
    },
    {
      reason: "credentials",
      origin: "issuer",
      path: "other",
      navigate: async (clone) =>
        clone.deliver(
          issuer.replace("://", "://" + privateMarker + ":password@") +
            "/resources/private",
        ),
    },
    {
      reason: "invalidcallback",
      origin: "application",
      path: "callback",
      navigate: async (clone, url) =>
        clone.deliver(callback(url) + "&code=" + privateMarker),
    },
    {
      reason: "duplicatecallback",
      origin: "application",
      path: "callback",
      navigate: async (clone, url) => {
        await clone.deliver(callback(url));
        await clone.deliver(callback(url));
      },
    },
    {
      reason: "abortfailure",
      origin: "application",
      path: "callback",
      abortError: 0,
    },
    {
      reason: "routeexception",
      origin: "other",
      path: "other",
      navigate: async (clone) => clone.deliver(privateMarker),
    },
    {
      reason: "routeexception",
      origin: "issuer",
      path: "other",
      continueError: 0,
    },
  ];
  for (const item of cases) {
    const f = fixture(item);
    await assert.rejects(() => prepareRevocationLeases(f.input), fail);
    assert.equal(
      f.calls.some((call) => call.op === "lease_finish"),
      false,
    );
    assert.equal(f.clones[0].closed, 1);
    const suffix =
      item.reason + " origin " + item.origin + " apppath " + item.path;
    assert.deepEqual(
      f.stages.filter((value) => value.includes("route failure ")),
      [
        "credential revocation lease 0 route failure " +
          suffix +
          " resource other nav no",
      ],
    );
    assert.ok(
      f.stages
        .at(-1)
        .endsWith(
          "failure " + suffix.replace("apppath", "path") + " res other nav no",
        ),
    );
    const rendered = JSON.stringify(f.stages);
    for (const secret of [
      privateMarker,
      "private-genuine-code",
      "private-sso-1",
      "private-abort-error",
      "private-route-error",
      "http://",
      "https://",
    ])
      assert.equal(rendered.includes(secret), false);
    assert.ok(
      f.stages.every(
        (value) => value.length <= 160 && /^[a-zA-Z0-9 /_-]+$/.test(value),
      ),
    );
  }
});

test("route diagnostics retain the first failure and distinguish callbacks after disposal", async () => {
  const f = fixture({
    navigate: async (clone, url) => {
      await clone.deliver(origin + "/api/auth/login?private=never-emit");
      await clone.deliver(callback(url) + "&code=never-emit");
    },
  });
  await assert.rejects(() => prepareRevocationLeases(f.input), fail);
  assert.deepEqual(
    f.stages.filter((value) => value.includes("route failure ")),
    [
      "credential revocation lease 0 route failure foreignorigin origin application apppath login resource other nav no",
    ],
  );
  assert.ok(
    f.stages
      .at(-1)
      .endsWith(
        "failure foreignorigin origin application path login res other nav no",
      ),
  );
  const g = fixture(),
    prepared = await prepareRevocationLeases(g.input);
  await prepared.dispose();
  const before = g.calls.length;
  await g.clones[0].deliver(callback(authorization(1)));
  assert.equal(g.calls.length, before);
  assert.equal(
    g.stages.at(-1),
    "credential revocation lease 0 route failure disposed origin application apppath callback resource other nav no",
  );
  await assert.rejects(prepared.verifyAfterCommit, fail);
});

test("rejected application root favicon and static requests retain bounded final-phase diagnostics", async () => {
  const privateMarker = "private-request-path-and-token";
  for (const [path, category, metadata, resource, navigation] of [
    [
      "/",
      "root",
      { resource: "document", navigation: true },
      "document",
      "yes",
    ],
    [
      "/favicon.ico",
      "favicon",
      { resource: "image", navigation: false },
      "image",
      "no",
    ],
    [
      "/favicon.svg",
      "favicon",
      { resource: "image", navigation: false },
      "image",
      "no",
    ],
    [
      "/_next/static/" + privateMarker + ".js",
      "static",
      { resource: "script", navigation: false },
      "script",
      "no",
    ],
    [
      "/_next/staticity/" + privateMarker,
      "other",
      { resource: "stylesheet", navigation: false },
      "stylesheet",
      "no",
    ],
    [
      "/" + privateMarker + "/favicon.ico",
      "other",
      { resource: "image", navigation: false },
      "image",
      "no",
    ],
    [
      "/_next/static/" + privateMarker,
      "static",
      { resource: privateMarker, navigation: privateMarker },
      "other",
      "unknown",
    ],
    ["/api/auth/session", "auth-session", { throw: true }, "other", "unknown"],
  ]) {
    const f = fixture({
      navigate: async (clone) =>
        clone.deliver(origin + path + "?token=" + privateMarker, metadata),
    });
    await assert.rejects(() => prepareRevocationLeases(f.input), fail);
    const final = f.stages.at(-1);
    assert.equal(
      final,
      "credential revocation lease 0 callback count 0 invalid yes captured no failure foreignorigin origin application path " +
        category +
        " res " +
        resource +
        " nav " +
        navigation,
    );
    assert.ok(final.length <= 160);
    assert.equal(f.clones[0].aborted, 1);
    assert.equal(f.clones[0].closed, 1);
    assert.equal(
      f.calls.some((call) => call.op === "lease_finish"),
      false,
    );
    for (const forbidden of [
      privateMarker,
      "http://",
      "https://",
      "private-request-metadata",
      "_next",
      "favicon.ico",
      "?token=",
    ])
      assert.equal(JSON.stringify(f.stages).includes(forbidden), false);
  }
});

test("unknown or throwing optional request metadata does not change allowed issuer and callback decisions", async () => {
  const f = fixture({
    navigate: async (clone, url) => {
      await clone.deliver(issuer + "/resources/private-style.css", {
        throw: true,
      });
      await clone.deliver(callback(url), {
        resource: "private-resource",
        navigation: "private-navigation",
      });
    },
  });
  const prepared = await prepareRevocationLeases(f.input);
  assert.equal(
    f.stages.some((value) => value.includes("route failure")),
    false,
  );
  assert.equal(f.calls.filter((call) => call.op === "lease_finish").length, 1);
  assert.ok(f.stages.every((value) => value.length <= 160));
  await prepared.dispose();
});

test("prechange failure diagnostics pinpoint RPC, receipt, authorization and cookie loading", async () => {
  const cases = [
    [
      {
        rpc: (op) => {
          if (op === "lease_begin") throw Error("private-rpc-marker");
        },
      },
      "begin RPC",
    ],
    [
      {
        rpc: (op) =>
          op === "lease_begin"
            ? { ok: false, error: "private-receipt-marker" }
            : undefined,
      },
      "begin receipt valid no",
    ],
    [
      {
        rpc: (op) =>
          op === "lease_begin"
            ? {
                ok: true,
                lease_handle: uuid(11),
                authorization_url: "private-authority-marker",
              }
            : undefined,
      },
      "authorization validation",
    ],
    [{ addCookiesError: 0 }, "cookie load"],
  ];
  for (const [options, last] of cases) {
    const f = fixture(options);
    await assert.rejects(() => prepareRevocationLeases(f.input), fail);
    assert.equal(f.stages.at(-1), "credential revocation lease 0 " + last);
    assert.equal(f.stages.join(" ").includes("private-"), false);
    assert.equal(f.calls.filter((call) => call.op === "lease_begin").length, 1);
  }
});

test("native SSO navigation status is separate from missing or invalid callback proof", async () => {
  for (const [navigate, last] of [
    [
      async () => ({ status: () => 200 }),
      "callback count 0 invalid no captured no failure none origin none path none res none nav none",
    ],
    [
      async () => {
        throw Error("private-navigation-marker");
      },
      "callback count 0 invalid no captured no failure none origin none path none res none nav none",
    ],
    [
      async (clone, url) => {
        await clone.deliver(callback(url) + "&code=private-duplicate");
      },
      "callback count 1 invalid yes captured no failure invalidcallback origin application path callback res other nav no",
    ],
  ]) {
    const f = fixture({ navigate });
    await assert.rejects(() => prepareRevocationLeases(f.input), fail);
    assert.equal(f.stages.at(-1), "credential revocation lease 0 " + last);
    assert.equal(
      f.calls.some((call) => call.op === "lease_finish"),
      false,
    );
    assert.equal(f.stages.join(" ").includes("private-"), false);
  }
});

test("prechange exchange and bearer failures expose only allowlisted outcomes and HTTP codes", async () => {
  for (const [op, result, last] of [
    ["lease_finish", invalid(), "exchange outcome invalid_grant"],
    ["lease_finish", issued(401), "exchange outcome issued_api_denied"],
    [
      "lease_finish",
      { ok: false, outcome: "private-token-marker" },
      "exchange outcome unconfirmed",
    ],
    ["lease_probe", probe([401]), "bearer probe HTTP401"],
    [
      "lease_probe",
      { ok: false, statuses: ["private-token-marker"] },
      "bearer probe unconfirmed",
    ],
  ]) {
    const f = fixture({
      rpc: (actual) => (actual === op ? result : undefined),
    });
    await assert.rejects(() => prepareRevocationLeases(f.input), fail);
    assert.equal(f.stages.at(-1), "credential revocation lease 0 " + last);
    assert.equal(f.stages.join(" ").includes("private-"), false);
    assert.equal(f.calls.filter((call) => call.op === "lease_begin").length, 1);
  }
  const f = fixture({
    rpc: (op, _value, _committed, calls) => {
      if (
        op === "lease_begin" &&
        calls.filter((call) => call.op === op).length === 2
      )
        return { ok: false };
    },
  });
  await assert.rejects(() => prepareRevocationLeases(f.input), fail);
  assert.equal(
    f.stages.at(-1),
    "credential revocation lease 1 begin receipt valid no",
  );
  assert.ok(
    f.stages.includes(
      "credential revocation lease 0 prechange bearer verified",
    ),
  );
});

test("authorization is the exact registered genuine code/PKCE route with unique state and nonce", () => {
  assert.equal(validateLeaseAuthorization(authorization()), authorization());
  const changes = {
    client_id: "other",
    redirect_uri: origin + "/login",
    response_type: "token",
    scope: "openid offline_access",
    state: "a".repeat(63),
    nonce: "private",
    code_challenge: "c".repeat(42),
    code_challenge_method: "plain",
  };
  for (const [name, value] of Object.entries(changes)) {
    const url = new URL(authorization());
    url.searchParams.set(name, value);
    assert.throws(() => validateLeaseAuthorization(url.href), fail);
  }
  for (const value of [
    authorization().replace("localhost:18080", "foreign.invalid"),
    authorization().replace("fincopilot-dev", "other"),
    authorization() + "&prompt=none",
    authorization() + "&state=" + "a".repeat(64),
    authorization() + "#private",
    authorization().replace("http://", "http://private:secret@"),
    "\n" + authorization(),
    authorization() + "&private=" + "x".repeat(9000),
  ])
    assert.throws(() => validateLeaseAuthorization(value), fail);
});

test("callback must bind the lease state and issuer and cannot carry errors or duplicate fields", () => {
  assert.equal(validateLeaseCallback(callback(), authorization()), callback());
  for (const value of [
    callback(authorization(2)),
    callback().replace("localhost:13000", "foreign.invalid"),
    callback().replace("fincopilot-dev", "other"),
    callback().replace("/callback?", "/callback-extra?"),
    callback() + "&code=other",
    callback() + "&error=access_denied",
    callback() + "#private",
    callback().replace("code=private-genuine-code", "code="),
    callback().replace("code=private-genuine-code", "code=%00"),
    callback().replace("http://", "http://private:secret@"),
  ])
    assert.throws(() => validateLeaseCallback(value, authorization()), fail);
  const missing = new URL(callback());
  missing.searchParams.delete("iss");
  assert.throws(
    () => validateLeaseCallback(missing.href, authorization()),
    fail,
  );
});

test("only actual invalid_grant or signed unexpired issued API results are accepted", () => {
  assert.equal(validateLeaseOutcome(invalid()), "invalid_grant");
  for (const status of [200, 401])
    assert.equal(
      validateLeaseOutcome(issued(status)),
      status === 200 ? "issued" : "issued_api_denied",
    );
  for (const value of [
    null,
    { ok: false, error: "invalid_grant" },
    { ok: true, outcome: "unavailable" },
    { ...invalid(), raw: "private" },
    { ...issued(401), expiry_valid: false },
    { ...issued(401), subject_matches: false },
    { ...issued(401), api_status: "401" },
    { ...issued(401), api_status: 503 },
    { ...issued(401), outcome: "invalid_grant" },
  ])
    assert.throws(() => validateLeaseOutcome(value), fail);
});

test("probe cannot substitute natural expiry, missing tokens, unknown errors or a partly live bearer", () => {
  assert.equal(validateLeaseProbe(probe([401, 401]), [401, 401]), true);
  for (const value of [
    probe([]),
    probe([401, 200]),
    probe([401]),
    { ...probe([401, 401]), expiry_valid: false },
    { ...probe([401, 401]), subject_matches: 1 },
    { ...probe([401, 401]), token: "private" },
    { ok: false, error: "unavailable" },
  ])
    assert.throws(() => validateLeaseProbe(value, [401, 401]), fail);
});

test("two saved same-subject SSO copies obtain one prechange lease and hold one genuine code without redemption", async () => {
  const f = fixture(),
    prepared = await prepareRevocationLeases(f.input);
  assert.deepEqual(
    f.calls.map((call) => call.op),
    ["lease_begin", "lease_finish", "lease_probe", "lease_begin"],
  );
  assert.equal(f.calls[1].value.callback_url, callback(authorization(1)));
  assert.equal(f.clones.length, 2);
  for (const [index, clone] of f.clones.entries()) {
    assert.equal(clone.aborted, 1);
    assert.equal(clone.continued, 1);
    assert.equal(clone.closed, 0);
    assert.deepEqual(clone.cookies, f.input.sessions[index].cookies);
    assert.notEqual(clone.cookies, f.input.sessions[index].cookies);
  }
  await prepared.refreshDuringReset();
  f.commit();
  assert.deepEqual(await prepared.verifyAfterCommit(), evidence());
  assert.equal(
    f.calls.findLast((call) => call.op === "lease_finish").value.callback_url,
    callback(authorization(2)),
  );
  assert.deepEqual(
    f.clones.map((clone) => clone.closed),
    [1, 1],
  );
  await prepared.dispose();
  assert.deepEqual(
    f.clones.map((clone) => clone.closed),
    [1, 1],
  );
  await assert.rejects(prepared.verifyAfterCommit, fail);
});

test("issued-but-denied outcomes remain distinct and all newly issued unexpired bearers are actually probed", async () => {
  for (const refresh of [invalid(), issued(401)])
    for (const pending of [invalid(), issued(401)]) {
      const f = fixture({ refresh, pending }),
        prepared = await prepareRevocationLeases(f.input);
      await prepared.refreshDuringReset();
      f.commit();
      const before = f.calls.length;
      const result = await prepared.verifyAfterCommit();
      assert.deepEqual(
        f.calls.slice(before).map(({ op, value }) => [op, value.lease_handle]),
        [
          ["lease_finish", uuid(12)],
          ...(pending.outcome === "issued_api_denied"
            ? [["lease_probe", uuid(12)]]
            : []),
          ["lease_probe", uuid(11)],
          ["lease_refresh", uuid(11)],
          ["lease_probe", uuid(11)],
        ],
      );
      assert.equal(result.refresh_outcome, refresh.outcome);
      assert.equal(result.pending_code_outcome, pending.outcome);
      assert.equal(
        f.calls.filter((call) => call.op === "lease_probe").length,
        pending.outcome === "issued_api_denied" ? 4 : 3,
      );
      assert.deepEqual(
        f.clones.map((clone) => clone.closed),
        [1, 1],
      );
    }
});

test("missing SSO, different local user or reused SSO copies fail before private lease allocation", async () => {
  for (const change of [
    (f) => {
      f.input.sessions[0].cookies = [];
    },
    (f) => {
      f.input.sessions[1].id = uuid(3);
    },
    (f) => {
      f.input.sessions[1].cookies = f.input.sessions[0].cookies;
    },
    (f) => {
      f.input.issuer = "http://foreign.invalid";
    },
  ]) {
    const f = fixture();
    change(f);
    await assert.rejects(() => prepareRevocationLeases(f.input), fail);
    assert.equal(f.calls.length, 0);
    assert.equal(f.clones.length, 0);
  }
});

test("an issuer login page or navigation failure without a code cannot trigger password fallback or finish", async () => {
  for (const navigate of [
    async () => {},
    async () => {
      throw Error("Private issuer unavailable");
    },
  ]) {
    const f = fixture({ navigate });
    await assert.rejects(() => prepareRevocationLeases(f.input), fail);
    assert.deepEqual(
      f.calls.map((call) => call.op),
      ["lease_begin"],
    );
    assert.deepEqual(
      f.clones.map((clone) => clone.closed),
      [1],
    );
  }
});

test("prechange issuance and its real bearer must both succeed before a second code is obtained", async () => {
  for (const [op, result] of [
    ["lease_finish", issued(401)],
    ["lease_finish", invalid()],
    ["lease_probe", probe([401])],
    ["lease_probe", { ...probe([200]), expiry_valid: false }],
  ]) {
    const f = fixture({
      rpc: (actual) => (actual === op ? result : undefined),
    });
    await assert.rejects(() => prepareRevocationLeases(f.input), fail);
    assert.equal(f.calls.filter((call) => call.op === "lease_begin").length, 1);
    assert.deepEqual(
      f.clones.map((clone) => clone.closed),
      [1],
    );
  }
});

test("tampered, wrong-issuer, foreign and duplicate callbacks are aborted without redemption", async () => {
  for (const transform of [
    (url) => callback(url).replace("fincopilot-dev", "other"),
    (url) => callback(authorization(2)),
    (url) => callback(url).replace("localhost:13000", "foreign.invalid"),
    (url) => callback(url) + "&code=other",
    (url) => callback(url).replace("/callback?", "/callback-extra?"),
  ]) {
    const f = fixture({
      navigate: async (clone, url) => {
        await clone.deliver(transform(url));
      },
    });
    await assert.rejects(() => prepareRevocationLeases(f.input), fail);
    assert.equal(f.clones[0].aborted, 1);
    assert.equal(f.clones[0].closed, 1);
    assert.equal(
      f.calls.some((call) => call.op === "lease_finish"),
      false,
    );
  }
  const f = fixture({
    navigate: async (clone, url) => {
      await clone.deliver(callback(url));
      await clone.deliver(callback(url));
    },
  });
  await assert.rejects(() => prepareRevocationLeases(f.input), fail);
  assert.equal(f.clones[0].aborted, 2);
  assert.equal(
    f.calls.some((call) => call.op === "lease_finish"),
    false,
  );
});

test("unexpected outbound navigation is blocked and a malformed authorization never reaches a browser", async () => {
  const f = fixture({
    navigate: async (clone) => {
      await clone.deliver("https://foreign.invalid/private");
    },
  });
  await assert.rejects(() => prepareRevocationLeases(f.input), fail);
  assert.equal(f.clones[0].aborted, 1);
  const malformed = fixture({
    rpc: (op) =>
      op === "lease_begin"
        ? {
            ok: true,
            lease_handle: uuid(11),
            authorization_url: authorization().replace(
              "code_challenge_method=S256",
              "code_challenge_method=plain",
            ),
          }
        : undefined,
  });
  await assert.rejects(() => prepareRevocationLeases(malformed.input), fail);
  assert.equal(malformed.clones.length, 0);
});

test("a live old bearer, natural expiry or issuer outage cannot be counted as successful revocation", async () => {
  for (const replacement of [
    probe([200, 401]),
    probe([401, 200]),
    probe([401]),
    { ...probe([401, 401]), expiry_valid: false },
    { ok: false, error: "unavailable" },
  ]) {
    const f = fixture({
      rpc: (op, _value, committed) =>
        op === "lease_probe" && committed ? replacement : undefined,
    });
    const prepared = await prepareRevocationLeases(f.input);
    await prepared.refreshDuringReset();
    f.commit();
    await assert.rejects(prepared.verifyAfterCommit, fail);
    assert.equal(
      f.calls.filter((call) => call.op === "lease_refresh").length,
      1,
    );
    assert.deepEqual(
      f.clones.map((clone) => clone.closed),
      [1, 1],
    );
  }
});

test("refresh and held-code failures never become invalid_grant, and unexpected API200 always fails", async () => {
  for (const op of ["lease_refresh", "lease_finish"])
    for (const result of [
      issued(),
      { ok: false, error: "unavailable" },
      { ...issued(401), expiry_valid: false },
      { ok: true, outcome: "unknown" },
    ]) {
      const f = fixture({
          rpc: (actual, _value, committed) =>
            committed && actual === op ? result : undefined,
        }),
        prepared = await prepareRevocationLeases(f.input);
      await prepared.refreshDuringReset();
      f.commit();
      await assert.rejects(prepared.verifyAfterCommit, fail);
      assert.equal(
        f.stages.at(-1),
        op === "lease_refresh"
          ? "credential revocation saved refresh outcome"
          : result.outcome === "issued"
            ? "credential revocation held code API accepted"
            : "credential revocation held code outcome",
      );
      assert.deepEqual(
        f.clones.map((clone) => clone.closed),
        [1, 1],
      );
    }
  const f = fixture({
      rpc: (op, _value, committed) => {
        if (committed && op === "lease_refresh")
          throw Error("private-token-and-issuer-error");
      },
    }),
    prepared = await prepareRevocationLeases(f.input);
  await prepared.refreshDuringReset();
  f.commit();
  await assert.rejects(prepared.verifyAfterCommit, fail);
  assert.deepEqual(
    f.clones.map((clone) => clone.closed),
    [1, 1],
  );
});

test("late callbacks invalidate the evidence and are still aborted after disposal", async () => {
  const f = fixture(),
    prepared = await prepareRevocationLeases(f.input);
  await prepared.refreshDuringReset();
  await f.clones[1].deliver(callback(authorization(2)));
  f.commit();
  await assert.rejects(prepared.verifyAfterCommit, fail);
  const calls = f.calls.length;
  await f.clones[1].deliver(callback(authorization(2)));
  assert.equal(f.calls.length, calls);
  assert.equal(f.clones[1].aborted, 3);
  assert.deepEqual(
    f.clones.map((clone) => clone.closed),
    [1, 1],
  );
});

test("preparation and cleanup failures close every allocated clone without touching the originals", async () => {
  const f = fixture({ addCookiesError: 1 });
  await assert.rejects(() => prepareRevocationLeases(f.input), fail);
  assert.deepEqual(
    f.clones.map((clone) => clone.closed),
    [1, 1],
  );
  const g = fixture({ closeError: 1 }),
    prepared = await prepareRevocationLeases(g.input);
  await prepared.refreshDuringReset();
  g.commit();
  await assert.rejects(prepared.verifyAfterCommit, fail);
  assert.deepEqual(
    g.clones.map((clone) => clone.closed),
    [1, 1],
  );
  await assert.rejects(prepared.dispose, fail);
  assert.deepEqual(
    g.clones.map((clone) => clone.closed),
    [1, 1],
  );
});

test("closed evidence explicitly retains concurrent, restart, offline, fault and complete-matrix followups", () => {
  assert.deepEqual(validateLeaseEvidence(evidence()), evidence());
  for (const value of [
    { ...evidence(), pending: [] },
    { ...evidence(), concurrent_refresh_issued: false },
    { ...evidence(), scope: "CR-06-complete" },
    { ...evidence(), refresh_outcome: "unavailable" },
    { ...evidence(), private_callback: callback() },
    { ...evidence(), unexpired_authority: 1 },
  ])
    assert.throws(() => validateLeaseEvidence(value), fail);
});

test("requires an issued refresh during reset, once only, and rejects incomplete proof", async () => {
  for (const during of [
    invalid(),
    { ok: false },
    { ...issued(), subject_matches: false },
  ]) {
    const f = fixture({ during }),
      p = await prepareRevocationLeases(f.input);
    await assert.rejects(p.refreshDuringReset, fail);
    await assert.rejects(p.refreshDuringReset, fail);
    f.commit();
    await assert.rejects(p.verifyAfterCommit, fail);
  }
  const f = fixture({ during: issued(401) }),
    p = await prepareRevocationLeases(f.input);
  await p.refreshDuringReset();
  await assert.rejects(p.refreshDuringReset, fail);
  f.commit();
  assert.deepEqual(await p.verifyAfterCommit(), evidence());
});
