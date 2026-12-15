import assert from "node:assert/strict";
import test from "node:test";
import {
  offlineAuthorization,
  observeOfflineAuthorization,
  parseOfflineScopeError,
  validateOfflineDenialCallback,
  validateOfflineEvidence,
} from "../../apps/web/tests/revocation-offline.mjs";

const failure = { message: "Owned offline grant denial check failed" };
const origin = "http://localhost:13000",
  issuer = "http://localhost:18080/realms/fincopilot-dev";
const state = "a".repeat(64);
const authorization =
  issuer +
  "/protocol/openid-connect/auth?" +
  new URLSearchParams({
    client_id: "fincopilot-bff",
    redirect_uri: origin + "/api/auth/callback",
    response_type: "code",
    scope: "openid email",
    state,
    nonce: "b".repeat(64),
    code_challenge: "c".repeat(43),
    code_challenge_method: "S256",
  });
const callback =
  origin +
  "/api/auth/callback?" +
  new URLSearchParams({
    error: "invalid_scope",
    state,
    iss: issuer,
    error_description: "Invalid scopes: offline_access",
  });

test("offline probe changes exactly one scope while retaining genuine BFF state nonce PKCE client and callback", () => {
  const before = new URL(authorization),
    result = offlineAuthorization(authorization),
    after = new URL(result.url);
  assert.equal(result.state, state);
  assert.equal(after.searchParams.get("scope"), "openid email offline_access");
  assert.equal(before.origin + before.pathname, after.origin + after.pathname);
  assert.equal(before.searchParams.size, after.searchParams.size);
  for (const [key, value] of before.searchParams)
    if (key !== "scope") assert.equal(after.searchParams.get(key), value);
  for (const value of [
    authorization.replace("fincopilot-bff", "foreign"),
    authorization.replace("S256", "plain"),
    authorization.replace(
      "scope=openid+email",
      "scope=openid+email+offline_access",
    ),
    authorization.replace("c".repeat(43), "short"),
    authorization.replace("b".repeat(64), "private-nonce"),
    authorization + "&state=other",
    authorization.replace("localhost%3A13000", "foreign.invalid"),
  ])
    assert.throws(() => offlineAuthorization(value), failure);
});

test("denial callback requires unique invalid_scope bound to this exact state and issuer when present", () => {
  assert.deepEqual(validateOfflineDenialCallback(callback, state), {
    denied: true,
  });
  const noIssuer = new URL(callback);
  noIssuer.searchParams.delete("iss");
  assert.deepEqual(validateOfflineDenialCallback(noIssuer.href, state), {
    denied: true,
  });
  for (const value of [
    callback + "&code=private-code",
    callback + "&error=invalid_scope",
    callback + "&state=" + state,
    callback.replace(state, "d".repeat(64)),
    callback.replace("invalid_scope", "access_denied"),
    callback.replace("fincopilot-dev", "foreign"),
    callback.replace("localhost:13000", "foreign.invalid"),
    callback + "#private",
    callback + "&private=marker",
  ])
    assert.throws(() => validateOfflineDenialCallback(value, state), failure);
});

test("direct OAuth JSON parser requires unique allowlisted decoded keys and never returns descriptions", () => {
  for (const value of [
    '{"error":"invalid_scope"}',
    '{"error_description":"Invalid scopes: offline_access","error":"invalid_scope"}',
    String.raw`{"\u0065rror":"invalid_scope"}`,
    JSON.stringify({
      error: "invalid_scope",
      error_description: 'Invalid "scope" \\ synthetic',
    }),
  ])
    assert.deepEqual(parseOfflineScopeError(value), { denied: true });
  for (const value of [
    '{"error":"invalid_scope","error":"invalid_scope"}',
    String.raw`{"error":"invalid_scope","\u0065rror":"invalid_scope"}`,
    '{"error":"invalid_scope","code":"private-code"}',
    '{"error":"invalid_scope","raw":"private-marker"}',
    '{"error":"access_denied"}',
    '{"error":"invalid_scope","error_description":{}}',
    "<html>invalid_scope</html>",
    '{"error":"invalid_scope","error_description":"' + "x".repeat(17000) + '"}',
  ])
    assert.throws(() => parseOfflineScopeError(value), failure);
});

function callbackPage(
  urls = [callback],
  { status = 302, disposeFailure = false } = {},
) {
  const observed = { disposed: 0, redeemed: 0, attempts: 0, stages: [] };
  const page = {
    request: {
      get: async (url, options) => {
        observed.attempts++;
        if (
          url !== offlineAuthorization(authorization).url ||
          options.maxRedirects !== 0
        )
          observed.redeemed++;
        assert.equal(url, offlineAuthorization(authorization).url);
        assert.deepEqual(options, {
          maxRedirects: 0,
          maxRetries: 0,
          timeout: 15000,
        });
        return {
          status: () => status,
          url: () => url,
          headersArray: () =>
            urls.map((value) => ({ name: "Location", value })),
          dispose: async () => {
            observed.disposed++;
            if (disposeFailure) throw Error("private-marker");
          },
        };
      },
    },
  };
  return {
    page,
    authorization,
    stage: (value) => observed.stages.push(value),
    observed,
  };
}

test("observer reads only the initial denial redirect without callback redemption", async () => {
  const fixture = callbackPage();
  assert.deepEqual(await observeOfflineAuthorization(fixture), {
    denial: "invalid_scope_callback",
    no_token_redemption: true,
  });
  assert.deepEqual(
    [
      fixture.observed.attempts,
      fixture.observed.disposed,
      fixture.observed.redeemed,
    ],
    [1, 1, 0],
  );
  assert.equal(fixture.observed.stages.join(" ").includes(state), false);
});

test("unexpected code, mismatched error or repeated Location is rejected and cannot become a negative-grant pass", async () => {
  const code = origin + "/api/auth/callback?code=private-code&state=" + state;
  for (const urls of [
    [code],
    [callback.replace(state, "d".repeat(64))],
    [callback, callback],
    [code, callback],
  ]) {
    const fixture = callbackPage(urls);
    await assert.rejects(() => observeOfflineAuthorization(fixture), failure);
    assert.equal(fixture.observed.redeemed, 0);
    assert.equal(fixture.observed.disposed, 1);
  }
  for (const fixture of [
    callbackPage([]),
    callbackPage([callback], { status: 200 }),
    callbackPage([callback], { disposeFailure: true }),
  ]) {
    await assert.rejects(() => observeOfflineAuthorization(fixture), failure);
    assert.equal(fixture.observed.redeemed, 0);
  }
});

function responsePage({
  raw = '{"error":"invalid_scope"}',
  status = 400,
  contentType = "application/json; charset=UTF-8",
  length,
  transfer,
  url,
} = {}) {
  const body = Buffer.isBuffer(raw) ? raw : Buffer.from(raw);
  const observed = { reads: 0, navigations: 0 };
  const response = {
    status: () => status,
    url: () => url ?? offlineAuthorization(authorization).url,
    headers: () => ({
      "content-type": contentType,
      ...(length === null
        ? {}
        : { "content-length": length ?? String(body.length) }),
      ...(transfer ? { "transfer-encoding": transfer } : {}),
    }),
    body: async () => {
      observed.reads++;
      return body;
    },
  };
  return {
    page: {
      request: {
        get: async (actual, options) => {
          assert.equal(options.maxRedirects, 0);
          assert.equal(options.maxRetries, 0);
          assert.equal(actual, offlineAuthorization(authorization).url);
          observed.navigations++;
          return {
            ...response,
            headersArray: () => [],
            dispose: async () => {},
          };
        },
      },
    },
    authorization,
    stage: () => {},
    observed,
  };
}

test("only the same authorize request's bounded actual HTTP400 JSON can prove direct invalid_scope denial", async () => {
  const fixture = responsePage();
  assert.deepEqual(await observeOfflineAuthorization(fixture), {
    denial: "invalid_scope_response",
    no_token_redemption: true,
  });
  assert.deepEqual(fixture.observed, { reads: 1, navigations: 1 });
});

test("HTML/login page, wrong status/request and unbounded/chunked response fail before reading a body", async () => {
  for (const options of [
    { status: 200 },
    { contentType: "text/html" },
    { url: issuer + "/other" },
    { length: null },
    { length: "16385" },
    { length: "-1" },
    { transfer: "chunked" },
  ]) {
    const fixture = responsePage(options);
    await assert.rejects(() => observeOfflineAuthorization(fixture), failure);
    assert.equal(fixture.observed.reads, 0);
  }
});

test("malformed UTF8, duplicate JSON keys or any token/code payload is never accepted", async () => {
  for (const raw of [
    '{"error":"invalid_scope","code":"private-code"}',
    '{"error":"invalid_scope","error":"invalid_scope"}',
    Buffer.concat([
      Buffer.from('{"error":"invalid_scope","error_description":"'),
      Buffer.from([255]),
      Buffer.from('"}'),
    ]),
  ]) {
    const fixture = responsePage({ raw });
    await assert.rejects(() => observeOfflineAuthorization(fixture), failure);
    assert.equal(fixture.observed.reads, 1);
  }
});

test("closed subset cannot imply restart or existing persistent-offline revocation was verified", () => {
  const evidence = {
    passed: true,
    scope: "owned-L1-offline-grant-denial-subset",
    offline_grant_denied: true,
    no_token_redemption: true,
    denial: "invalid_scope_callback",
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
  assert.deepEqual(validateOfflineEvidence(evidence), evidence);
  for (const change of [
    { no_token_redemption: false },
    { passed: 1 },
    { scope_only_change: false },
    { pending: [] },
    { token: "private-code" },
    { denial: "login_form" },
  ])
    assert.throws(
      () => validateOfflineEvidence({ ...evidence, ...change }),
      failure,
    );
});
