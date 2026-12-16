import assert from "node:assert/strict";
import test from "node:test";
import {
  clickNativeRecoverySubmit,
  cookieStatus,
  nativeRevocationLogin,
  prepareNativeForgotPassword,
  submitRevocationPasswordAction,
  validateRevocationCallback,
  validateRevocationEvidence,
  validateRevocationProbe,
  validateRevocationSnapshot,
} from "../../apps/web/tests/credential-revocation.mjs";
import { waitLifecycleVerification } from "../../apps/web/tests/identity-capture.mjs";

const callback =
  "http://localhost:13000/api/auth/callback?code=private-code&state=private-state&iss=http%3A%2F%2Flocalhost%3A18080%2Frealms%2Ffincopilot-dev";
const handle = "00000000-0000-4000-8000-000000000001";

function loginFixture(options = {}) {
  const origin = "http://localhost:13000",
    issuer = "http://localhost:18080";
  const stages = [],
    waits = [],
    apiCalls = [],
    values = {};
  const action =
    issuer +
    "/realms/fincopilot-dev/login-actions/authenticate?client_id=fincopilot-bff&tab_id=owned&execution=owned";
  const request = {
    method: () => "POST",
    url: () => action,
    postData: () =>
      options.body ??
      new URLSearchParams({
        username: values["#username"],
        password: values["#password"],
      }).toString(),
  };
  const response = {
    request: () => request,
    url: () => action,
    status: () => options.nativeStatus ?? 302,
  };
  const form = {
    count: async () =>
      submitted
        ? (options.postFormCount ?? options.formCount ?? 1)
        : (options.formCount ?? 1),
    getAttribute: async () => action,
    isVisible: async () => options.formVisible ?? true,
  };
  let rendered = !options.renderDelay;
  const errors = (selector) => {
    const names = selector.split(",").map((value) => value.trim());
    const visibleOnly = names.every((value) => value.endsWith(":visible"));
    const selected = names.some(
      (value) =>
        value.replace(/:visible$/, "") ===
        (options.errorMarker ?? "#input-error"),
    );
    const value = {
      count: async () =>
        selected && rendered && (!visibleOnly || !options.hiddenError)
          ? (options.errors ?? 1)
          : 0,
      first: () => value,
      waitFor: async (settings) => {
        assert.deepEqual(settings, { state: "visible", timeout: 15000 });
        waits.push(settings);
        if (
          !selected ||
          options.hiddenError ||
          options.errors === 0 ||
          options.renderTimeout
        )
          throw Error("private-render-uncertainty");
        rendered = true;
      },
    };
    return value;
  };
  let submitted = false;
  const page = {
    goto: async () => {},
    locator: (selector) =>
      selector === "#kc-form-login"
        ? form
        : selector === "#kc-login"
          ? {
              click: async () => {
                submitted = true;
                if (options.clickFailure) throw Error("private-click-marker");
              },
            }
          : selector.includes("#input-error") ||
              selector.includes("#kc-error-message")
            ? errors(selector)
            : {
                count: async () => 1,
                fill: async (value) => {
                  values[selector] = value;
                },
                inputValue: async () => values[selector],
              },
    waitForRequest: async (predicate) => {
      if (options.canceled) throw Error("private-request-marker");
      assert.equal(predicate(request), true);
      return request;
    },
    waitForResponse: async (predicate) => {
      if (options.canceled) throw Error("private-response-marker");
      assert.equal(predicate(response), true);
      return response;
    },
    waitForURL: async (value) => {
      assert.equal(value, origin + "/today");
      if (options.redirectFailure) throw Error("private-redirect-marker");
    },
    url: () =>
      options.pageUrl ??
      issuer + "/realms/fincopilot-dev/login-actions/authenticate",
  };
  const c = {
    newPage: async () => page,
    cookies: async () => [{ name: "fc_session", value: "a".repeat(64) }],
  };
  return {
    input: {
      makeContext: async () => c,
      api: async (_page, path) => {
        assert.equal(path, "/api/auth/session");
        apiCalls.push(path);
        return {
          status: options.sessionStatus ?? 200,
          data: {
            user: { id: options.identity ?? handle },
            active_tenant: options.tenant ?? null,
          },
        };
      },
      origin,
      issuer,
      username: "owned@example.invalid",
      password: "private-password-012345678901234567890123456789",
      expected: true,
      expectedIdentity: handle,
      stage: (value) => stages.push(value),
      label: "fresh_new",
    },
    stages,
    waits,
    apiCalls,
    submitted: () => submitted,
  };
}

test("native fresh login emits only closed form, actual POST, HTTP and stable-identity diagnostics", async () => {
  const f = loginFixture();
  const result = await nativeRevocationLogin(f.input);
  assert.equal(result.id, handle);
  assert.ok(
    f.stages.includes(
      "credential revocation login fresh_new native credentials submitted HTTP302",
    ),
  );
  assert.ok(
    f.stages.includes("credential revocation login fresh_new session HTTP200"),
  );
  assert.equal(
    f.stages.at(-1),
    "credential revocation login fresh_new identity same=yes tenant=none",
  );
  for (const privateValue of [
    f.input.username,
    f.input.password,
    handle,
    "a".repeat(64),
  ])
    assert.equal(f.stages.join(" ").includes(privateValue), false);
});

test("native fresh-login failure is localized before silently accepting a changed actor or automatic tenant", async () => {
  for (const options of [
    { formCount: 0 },
    { formCount: 2 },
    { body: "username=owned%40example.invalid&password=wrong" },
    { nativeStatus: 500 },
    { redirectFailure: true },
    { sessionStatus: 401 },
    { identity: "11111111-1111-4111-8111-111111111111" },
    { tenant: { tenant_id: "private-tenant" } },
  ]) {
    const f = loginFixture(options);
    await assert.rejects(() => nativeRevocationLogin(f.input), {
      message: "Owned credential revocation check failed",
    });
    assert.ok(f.stages.length >= 2);
    assert.equal(f.stages.join(" ").includes("private-"), false);
    if (options.identity)
      assert.equal(
        f.stages.at(-1),
        "credential revocation login fresh_new identity same=no tenant=none",
      );
    if (options.tenant)
      assert.equal(
        f.stages.at(-1),
        "credential revocation login fresh_new identity same=yes tenant=present",
      );
  }
});

test("old-password rejection requires actual issuer error and denied application session", async () => {
  for (const options of [
    { sessionStatus: 401 },
    { sessionStatus: 200 },
    { errors: 0, sessionStatus: 401 },
  ]) {
    const f = loginFixture(options);
    f.input.expected = false;
    f.input.expectedIdentity = null;
    f.input.label = "rejected_old";
    if (options.sessionStatus === 401 && options.errors !== 0)
      assert.equal(await nativeRevocationLogin(f.input), null);
    else
      await assert.rejects(() => nativeRevocationLogin(f.input), {
        message: "Owned credential revocation check failed",
      });
  }
});

test("native base and v2 visible field errors after actual old-password POST require denied application session", async () => {
  for (const errorMarker of [
    "#input-error",
    "#input-error-username",
    "#input-error-password",
    "#kc-error-message",
  ]) {
    const f = loginFixture({
      errorMarker,
      nativeStatus: 200,
      sessionStatus: 401,
      renderDelay: true,
    });
    Object.assign(f.input, {
      expected: false,
      expectedIdentity: null,
      label: "rejected_old",
    });
    assert.equal(await nativeRevocationLogin(f.input), null);
    assert.equal(f.submitted(), true);
    assert.deepEqual(f.waits, [{ state: "visible", timeout: 15000 }]);
    assert.deepEqual(f.apiCalls, ["/api/auth/session"]);
    assert.equal(
      f.stages.at(-2),
      "credential revocation login rejected_old rejection origin issuer form=1 visible=yes errors=1 render=ready",
    );
    assert.equal(
      f.stages.at(-1),
      "credential revocation login rejected_old rejected session HTTP401",
    );
    for (const secret of [
      f.input.username,
      f.input.password,
      "private-",
      "http://",
      "https://",
      errorMarker,
    ])
      assert.equal(f.stages.join(" ").includes(secret), false);
    assert.ok(f.stages.every((value) => value.length <= 160));
  }
});

test("hidden absent unknown or unrelated errors and application redirects cannot prove native rejection", async () => {
  const origin = "http://localhost:13000";
  for (const options of [
    { errorMarker: "#input-error-username", hiddenError: true },
    { errorMarker: "#input-error-password", errors: 0 },
    { errorMarker: "#input-error-username", renderTimeout: true },
    { errorMarker: "#arbitrary-error-page" },
    { pageUrl: origin + "/today" },
    { pageUrl: "https://private.invalid/?token=private-value" },
    { formVisible: false },
    { postFormCount: 0 },
    { postFormCount: 2 },
  ]) {
    const f = loginFixture({
      nativeStatus: 200,
      sessionStatus: 401,
      ...options,
    });
    Object.assign(f.input, {
      expected: false,
      expectedIdentity: null,
      label: "rejected_old",
    });
    await assert.rejects(() => nativeRevocationLogin(f.input), {
      message: "Owned credential revocation check failed",
    });
    assert.equal(f.submitted(), true);
    assert.deepEqual(f.waits, [{ state: "visible", timeout: 15000 }]);
    assert.deepEqual(f.apiCalls, []); // A 401 alone cannot replace issuer/visible-form/error proof.
    assert.ok(
      f.stages
        .at(-1)
        .startsWith(
          "credential revocation login rejected_old rejection origin ",
        ),
    );
    for (const secret of [
      f.input.username,
      f.input.password,
      "private-",
      "http://",
      "https://",
    ])
      assert.equal(f.stages.join(" ").includes(secret), false);
  }
});

test("visible native rejection marker cannot hide a live or unknown application session", async () => {
  for (const sessionStatus of [200, 503, "private-session-value"]) {
    const f = loginFixture({
      nativeStatus: 200,
      errorMarker: "#input-error-username",
      sessionStatus,
    });
    Object.assign(f.input, {
      expected: false,
      expectedIdentity: null,
      label: "rejected_old",
    });
    await assert.rejects(() => nativeRevocationLogin(f.input), {
      message: "Owned credential revocation check failed",
    });
    assert.deepEqual(f.apiCalls, ["/api/auth/session"]);
    assert.equal(
      f.stages.at(-1),
      "credential revocation login rejected_old rejected session " +
        (typeof sessionStatus === "number"
          ? "HTTP" + sessionStatus
          : "unconfirmed"),
    );
    assert.equal(f.stages.join(" ").includes("private-"), false);
  }
});

test("native login pending observation cancellation or click teardown never leaks or becomes success", async () => {
  for (const options of [
    { canceled: true },
    { canceled: true, clickFailure: true },
  ]) {
    const f = loginFixture(options);
    await assert.rejects(() => nativeRevocationLogin(f.input), {
      message: "Owned credential revocation check failed",
    });
    assert.equal(f.submitted(), true);
    assert.equal(f.stages.join(" ").includes("private-"), false);
  }
});
test("saved-cookie denial reports the actual closed HTTP status without rendering credentials or bodies", async () => {
  for (const status of [200, 401, 503]) {
    const stages = [];
    const context = {
      request: {
        get: async (url, options) => {
          assert.equal(url, "http://localhost:13000/api/auth/session");
          assert.equal(options.headers.Cookie, "fc_session=" + "a".repeat(64));
          assert.equal(options.maxRedirects, 0);
          return {
            status: () => status,
            json: async () =>
              assert.fail("Never read a denied or unexpected private body"),
          };
        },
      },
    };
    const run = () =>
      cookieStatus(
        context,
        "http://localhost:13000",
        "a".repeat(64),
        401,
        handle,
        (value) => stages.push(value),
      );
    if (status === 401) await run();
    else
      await assert.rejects(run, {
        message: "Owned credential revocation check failed",
      });
    assert.deepEqual(stages, [
      "credential revocation saved cookie HTTP" + status,
    ]);
  }
});

test("malformed cookie probe status cannot enter closed phase output", async () => {
  const stages = [];
  const context = {
    request: { get: async () => ({ status: () => "private-credential" }) },
  };
  await assert.rejects(
    () =>
      cookieStatus(
        context,
        "http://localhost:13000",
        "a".repeat(64),
        401,
        handle,
        (value) => stages.push(value),
      ),
    { message: "Owned credential revocation check failed" },
  );
  assert.deepEqual(stages, []);
});
const evidence = () => ({
  passed: true,
  scope: "owned-L1-password-revocation-subset",
  two_independent_sso: true,
  old_cookies_rejected: true,
  old_bearers_rejected: true,
  old_sso_rejected: true,
  initiating_cookie_rejected: true,
  logout_unchecked: true,
  callback: "dropped",
  native_reset_status: 302,
  unrelated_subject_valid: true,
  fresh_same_identity: true,
  old_password_rejected: true,
  reset_replay_denied: true,
  old_authority_leases: {
    passed: true,
    scope: "owned-L1-old-refresh-and-pending-code-subset",
    prechange_lease_issued: true,
    prechange_bearer_valid: true,
    pending_native_code_held: true,
    old_bearers_rejected: true,
    unexpired_authority: true,
    concurrent_refresh_issued: true,
    refresh_outcome: "invalid_grant",
    pending_code_outcome: "issued_api_denied",
    pending: ["CR-06-concurrent", "CR-07", "CR-08", "CR-10", "CR-12-complete"],
  },
  offline_grant_denial: {
    passed: true,
    scope: "owned-L1-offline-grant-denial-subset",
    offline_grant_denied: true,
    no_token_redemption: true,
    denial: "invalid_scope_response",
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
  },
  pending: [
    "CR-03",
    "CR-04-complete",
    "CR-05",
    "CR-06",
    "CR-07",
    "CR-08",
    "CR-10",
    "CR-12-complete",
  ],
});
const denied = (fn) =>
  assert.throws(fn, { message: "Owned credential revocation check failed" });

test("only the genuine fixed BFF callback with unique bounded successful fields may be dropped", () => {
  assert.equal(validateRevocationCallback(callback), callback);
  assert.equal(
    validateRevocationCallback(callback + "&session_state=opaque"),
    callback + "&session_state=opaque",
  );
  for (const value of [
    callback.replace("localhost:13000", "other.invalid"),
    callback.replace("http:", "https:"),
    callback.replace("/callback?", "/logout?"),
    callback + "#secret",
    callback + "&code=other",
    callback + "&error=secret",
    callback.replace("code=private-code", "code="),
    callback.replace("private-state", "%00"),
    callback.replace("fincopilot-dev", "other"),
    callback.replace("http://", "http://private:secret@"),
    callback + "&return_to=private",
  ])
    denied(() => validateRevocationCallback(value));
});

test("callback validation never reflects private malformed input", () => {
  for (const value of [
    "private-secret-value",
    null,
    callback + "&code=" + "s".repeat(20000),
  ]) {
    denied(() => validateRevocationCallback(value));
  }
});

test("private snapshot returns an opaque handle only", () => {
  assert.equal(
    validateRevocationSnapshot({ ok: true, credential_handle: handle }),
    handle,
  );
  for (const value of [
    { ok: true, credential_handle: handle, token: "private" },
    { ok: true, credential_handle: "private-token" },
    { ok: 1, credential_handle: handle },
    { ok: true },
    null,
  ])
    denied(() => validateRevocationSnapshot(value));
});

test("bearer result requires exact integer status and actual subject match", () => {
  for (const status of [200, 401])
    assert.equal(
      validateRevocationProbe(
        {
          ok: true,
          bearer_status: status,
          subject_matches: true,
          expiry_valid: true,
        },
        status,
      ),
      true,
    );
  for (const value of [
    {
      ok: true,
      bearer_status: 401,
      subject_matches: true,
      expiry_valid: false,
    },
    { ok: true, bearer_status: 401, subject_matches: true, expiry_valid: 1 },
    {
      ok: true,
      bearer_status: 200,
      subject_matches: false,
      expiry_valid: true,
    },
    {
      ok: true,
      bearer_status: "401",
      subject_matches: true,
      expiry_valid: true,
    },
    { ok: true, bearer_status: 503, subject_matches: true, expiry_valid: true },
    {
      ok: true,
      bearer_status: 401,
      subject_matches: true,
      expiry_valid: true,
      raw: "private",
    },
    { ok: true, bearer_status: 200, subject_matches: true, expiry_valid: true },
  ])
    denied(() => validateRevocationProbe(value, 401));
});

test("closed subset evidence preserves pending native race rollback restart and contact cases", () => {
  assert.deepEqual(validateRevocationEvidence(evidence()), evidence());
  for (const callbackState of ["dropped", "not_issued"])
    assert.equal(
      validateRevocationEvidence({ ...evidence(), callback: callbackState })
        .callback,
      callbackState,
    );
  for (const status of [200, 302, 303])
    assert.equal(
      validateRevocationEvidence({ ...evidence(), native_reset_status: status })
        .native_reset_status,
      status,
    );
});

test("a missing revocation boundary or unrelated-user control cannot become a pass", () => {
  for (const name of [
    "old_cookies_rejected",
    "old_bearers_rejected",
    "old_sso_rejected",
    "initiating_cookie_rejected",
    "unrelated_subject_valid",
    "logout_unchecked",
    "fresh_same_identity",
    "old_password_rejected",
  ]) {
    for (const value of [false, 1, "true", undefined])
      denied(() =>
        validateRevocationEvidence({ ...evidence(), [name]: value }),
      );
  }
});

test("receipt cannot hide pending proofs or accept secret output fields", () => {
  for (const value of [
    { ...evidence(), pending: [] },
    { ...evidence(), scope: "all-CR01-12-passed" },
    { ...evidence(), token: "private-token" },
    { ...evidence(), callback: "assumed" },
    { ...evidence(), native_reset_status: 500 },
  ])
    denied(() => validateRevocationEvidence(value));
});

test("full reset evidence requires both strict native extension proofs without broadening pending claims", () => {
  for (const key of ["old_authority_leases", "offline_grant_denial"]) {
    const original = evidence()[key];
    for (const nested of [
      undefined,
      null,
      { ...original, passed: false },
      { ...original, pending: [] },
      { ...original, private_token: "private-marker" },
      { ...original, scope: "all-CR-passed" },
    ]) {
      assert.throws(() =>
        validateRevocationEvidence({ ...evidence(), [key]: nested }),
      );
    }
  }
  assert.equal(
    validateRevocationEvidence(evidence()).old_authority_leases
      .concurrent_refresh_issued,
    true,
  );
  assert.ok(validateRevocationEvidence(evidence()).pending.includes("CR-06"));
  assert.ok(
    validateRevocationEvidence(
      evidence(),
    ).offline_grant_denial.pending.includes("CR-07-restart"),
  );
});

const nativeAction =
  "http://localhost:18080/realms/fincopilot-dev/login-actions/required-action?client_id=fincopilot-bff&tab_id=owned&execution=UPDATE_PASSWORD";
const proposedPassword = "private-password-012345678901234567890123456789";
function nativePasswordPage({
  kind = "input",
  submitCount = 1,
  body,
  rejectWaits = false,
  rejectClick = false,
  waitForRefresh,
} = {}) {
  const values = {},
    observed = { clicked: 0, unchecked: false, requests: 0, responses: 0 };
  const form = {
    count: async () => 1,
    getAttribute: async () => nativeAction,
    locator: (selector) =>
      selector.includes("logout-sessions")
        ? {
            count: async () => 1,
            uncheck: async () => {
              observed.unchecked = true;
            },
            isChecked: async () => !observed.unchecked,
          }
        : {
            count: async () =>
              selector.includes(kind + '[type="submit"]') &&
              selector.includes('[name="login"]')
                ? submitCount
                : 0,
            click: async () => {
              if (rejectClick) throw Error("private-click");
              observed.clicked++;
              await waitForRefresh;
            },
          },
  };
  const request = {
    method: () => "POST",
    url: () => nativeAction,
    postData: () =>
      body ??
      new URLSearchParams({
        "password-new": values["#password-new"],
        "password-confirm": values["#password-confirm"],
      }).toString(),
  };
  const response = {
    request: () => request,
    url: () => nativeAction,
    status: () => 302,
  };
  const page = {
    locator: (selector) =>
      selector === "#kc-passwd-update-form"
        ? form
        : {
            count: async () => 1,
            fill: async (value) => {
              values[selector] = value;
            },
            inputValue: async () => values[selector],
          },
    waitForRequest: async (predicate) => {
      observed.requests++;
      if (rejectWaits) throw Error("private-request");
      assert.equal(predicate(request), true);
      return request;
    },
    waitForResponse: async (predicate) => {
      observed.responses++;
      if (rejectWaits) throw Error("private-response");
      assert.equal(predicate(response), true);
      return response;
    },
  };
  return { page, observed };
}

test("native revocation password submit supports both themes and keeps logout unchecked", async () => {
  for (const kind of ["input", "button"]) {
    const fixture = nativePasswordPage({ kind });
    assert.deepEqual(
      await submitRevocationPasswordAction(
        fixture.page,
        proposedPassword,
        async () => {},
      ),
      { submitted: true, native_status: 302 },
    );
    assert.deepEqual(fixture.observed, {
      clicked: 1,
      unchecked: true,
      requests: 1,
      responses: 1,
    });
  }
});

test("ambiguous or missing primary submit, cancellation and changed private body never pass", async () => {
  for (const submitCount of [0, 2]) {
    const fixture = nativePasswordPage({ submitCount });
    await assert.rejects(
      () =>
        submitRevocationPasswordAction(
          fixture.page,
          proposedPassword,
          async () => {},
        ),
      { message: "Owned credential revocation check failed" },
    );
    assert.equal(fixture.observed.clicked, 0);
    assert.equal(fixture.observed.requests, 0);
  }
  const valid = new URLSearchParams({
    "password-new": proposedPassword,
    "password-confirm": proposedPassword,
  }).toString();
  for (const body of [
    valid + "&cancel-aia=true",
    valid + "&logout-sessions=on",
    valid + "&password-new=changed",
  ])
    await assert.rejects(
      () =>
        submitRevocationPasswordAction(
          nativePasswordPage({ body }).page,
          proposedPassword,
          async () => {},
        ),
      { message: "Owned credential revocation check failed" },
    );
});

test("both pending native observers are handled immediately when click or context fails", async () => {
  for (const rejectClick of [false, true]) {
    const fixture = nativePasswordPage({ rejectWaits: true, rejectClick });
    await assert.rejects(
      () =>
        submitRevocationPasswordAction(
          fixture.page,
          proposedPassword,
          async () => {},
        ),
      { message: "Owned credential revocation check failed" },
    );
    await new Promise((resolve) => setImmediate(resolve));
    assert.equal(fixture.observed.requests, 1);
    assert.equal(fixture.observed.responses, 1);
  }
});

test("forgot-password submit uses exactly one input or button inside the verified reset form", async () => {
  for (const kind of ["input", "button"]) {
    let clicked = false;
    const form = {
      locator: (selector) => ({
        count: async () =>
          selector.includes(kind + '[type="submit"]') ? 1 : 0,
        click: async () => {
          clicked = true;
        },
      }),
    };
    assert.deepEqual(await clickNativeRecoverySubmit(form), { clicked: true });
    assert.equal(clicked, true);
  }
  await assert.rejects(
    () =>
      clickNativeRecoverySubmit({
        locator: () => ({
          count: async () => 2,
          click: async () => assert.fail("Ambiguous submit"),
        }),
      }),
    { message: "Owned credential revocation check failed" },
  );
});

function recoveryPage({
  startStatus = 302,
  loginStatus = 200,
  authorization,
  loginCount = 1,
  usernameCount = 1,
  passwordCount = 1,
  forgotCount = 1,
  forgotTarget,
  resetCount = 1,
  resetTarget,
  kind = "input",
  body,
  nativeStatus = 200,
  nativeErrors = 0,
  changed = false,
  rejectWaits = false,
  rejectClick = false,
  waitForRefresh,
  postForgotDestination,
  forgotStatus = 302,
  delayedRender = false,
  renderFailure = false,
  forkLoginCount = 1,
  infoCount = 0,
  forkUsernameCount,
  forkPasswordCount,
  newPasswordCount = 0,
} = {}) {
  const origin = "http://localhost:13000",
    issuer = "http://localhost:18080",
    base = issuer + "/realms/fincopilot-dev";
  const recipient = "private-synthetic@example.invalid",
    stages = [],
    observed = {
      reset: false,
      submitted: 0,
      values: {},
      authorization: null,
      captureReads: 0,
    };
  const recovery =
    base +
    "/login-actions/action-token?client_id=fincopilot-bff&key=private.signed.action&tab_id=private-tab";
  const target =
    resetTarget ??
    base +
      "/login-actions/reset-credentials?client_id=fincopilot-bff&tab_id=private-tab&session_code=private-code";
  const request = {
    method: () => "POST",
    url: () => target,
    postData: () => body ?? new URLSearchParams(observed.values).toString(),
  };
  const response = {
    request: () => request,
    url: () => target,
    status: () => nativeStatus,
  };
  const form = {
    count: async () => (observed.reset ? resetCount : 0),
    getAttribute: async () => target,
    locator: (selector) => ({
      count: async () => (selector.includes(kind + '[type="submit"]') ? 1 : 0),
      click: async () => {
        if (rejectClick) throw Error("private-click");
        observed.submitted++;
      },
    }),
  };
  const frame = {};
  const forgotUrl =
    forgotTarget ??
    base +
      "/login-actions/reset-credentials?client_id=fincopilot-bff&tab_id=private-tab";
  const page = {
    mainFrame: () => frame,
    evaluate: async () => "complete",
    url: () => postForgotDestination ?? target,
    goto: async (value) => {
      observed.authorization = value;
      return { status: () => loginStatus };
    },
    locator: (selector) => {
      if (selector.startsWith("#kc-reset-password-form:visible"))
        return {
          first: () => ({
            waitFor: async (options) => {
              assert.deepEqual(options, { state: "visible", timeout: 15000 });
              assert.equal(observed.clicked, true);
              if (renderFailure) throw Error("private-render");
              observed.reset = true;
            },
          }),
        };
      if (selector === "#kc-form-login")
        return {
          count: async () => (observed.reset ? forkLoginCount : loginCount),
        };
      if (selector === "#kc-info-message")
        return { count: async () => infoCount };
      if (selector === "#password-new, #password-confirm")
        return { count: async () => newPasswordCount };
      if (selector === "#kc-reset-password-form") return form;
      if (selector.startsWith("a[href"))
        return {
          count: async () => forgotCount,
          getAttribute: async () => forgotUrl,
          click: async () => {
            observed.clicked = true;
            observed.reset = !delayedRender;
          },
        };
      if (
        [
          "#input-error-username, #kc-error-message",
          "#input-error, #input-error-username, #input-error-password, #kc-error-message",
        ].includes(selector)
      )
        return { count: async () => nativeErrors };
      return {
        count: async () =>
          selector === "#username"
            ? observed.reset
              ? (forkUsernameCount ?? (forkLoginCount === 1 ? 1 : 0))
              : usernameCount
            : selector === "#password"
              ? observed.reset
                ? (forkPasswordCount ?? (forkLoginCount === 1 ? 1 : 0))
                : passwordCount
              : 0,
        fill: async (value) => {
          observed.values[selector.slice(1)] = value;
        },
        inputValue: async () =>
          changed ? "changed" : observed.values[selector.slice(1)],
      };
    },
    waitForRequest: async (predicate) => {
      if (rejectWaits) throw Error("private-request");
      assert.equal(predicate(request), true);
      return request;
    },
    waitForResponse: async (predicate) => {
      if (!observed.clicked) {
        const navigation = {
          url: () => forgotUrl,
          request: () => ({
            method: () => "GET",
            isNavigationRequest: () => true,
          }),
          frame: () => frame,
          status: () => forgotStatus,
        };
        assert.equal(predicate({ ...navigation, frame: () => ({}) }), false);
        assert.equal(predicate(navigation), true);
        return navigation;
      }
      if (rejectWaits) throw Error("private-response");
      assert.equal(predicate(response), true);
      return response;
    },
  };
  const context = {
    request: {
      get: async (url, options) => {
        assert.equal(url, origin + "/api/auth/login");
        assert.equal(options.maxRedirects, 0);
        return {
          status: () => startStatus,
          headers: () => ({
            location:
              authorization ??
              base +
                "/protocol/openid-connect/auth?client_id=fincopilot-bff&redirect_uri=" +
                encodeURIComponent(origin + "/api/auth/callback") +
                "&response_type=code&scope=openid%20email&state=private-state&nonce=private-nonce&code_challenge=private-pkce&code_challenge_method=S256",
          }),
        };
      },
    },
  };
  return {
    page,
    context,
    origin,
    issuer,
    recipient,
    stage: (value) => stages.push(value),
    stages,
    observed,
    recovery,
    waitLink: async (selectedPage) => {
      assert.equal(selectedPage, page);
      observed.captureReads++;
      return recovery;
    },
  };
}

test("delayed native recovery renders choose the final form exactly once", async () => {
  for (const resetCount of [0, 1]) {
    const fixture = recoveryPage({
      delayedRender: true,
      resetCount,
      forkLoginCount: 0,
      forkUsernameCount: resetCount,
      infoCount: 1 - resetCount,
    });
    const result = await prepareNativeForgotPassword(fixture);
    assert.equal(
      result.selection,
      resetCount ? "identifier_post" : "existing_sso",
    );
    assert.equal(fixture.observed.submitted, resetCount);
    assert.equal(fixture.observed.captureReads, 1);
  }
});

test("unknown recovery render and failed native navigation never read capture", async () => {
  for (const [options, diagnostic] of [
    [{ renderFailure: true }, "HTTP302 unrecognized render ready=complete"],
    [{ forgotStatus: 503 }, "HTTP503"],
  ]) {
    const fixture = recoveryPage(options);
    await assert.rejects(() => prepareNativeForgotPassword(fixture), {
      message: "Owned credential revocation check failed",
    });
    assert.equal(
      fixture.stages.at(-1),
      "credential recovery forgot " + diagnostic,
    );
    assert.equal(fixture.observed.captureReads, 0);
    assert.equal(fixture.observed.submitted, 0);
    assert.doesNotMatch(fixture.stages.join(" "), /private/);
  }
});

test("genuine forgot preparation preserves BFF state and submits the private recipient through both themes", async () => {
  for (const options of [
    { kind: "input" },
    { kind: "button", usernameCount: 0 },
  ]) {
    const fixture = recoveryPage(options);
    assert.deepEqual(await prepareNativeForgotPassword(fixture), {
      submitted: true,
      native_status: 200,
      selection: "identifier_post",
      recovery: fixture.recovery,
    });
    const authorization = new URL(fixture.observed.authorization);
    assert.equal(authorization.searchParams.get("prompt"), "login");
    assert.equal(authorization.searchParams.get("max_age"), "0");
    assert.equal(authorization.searchParams.get("state"), "private-state");
    assert.equal(fixture.observed.submitted, 1);
    assert.equal(
      fixture.stages.at(-1),
      "credential recovery owned capture action received",
    );
    assert.equal(fixture.observed.captureReads, 1);
    for (const privateValue of [
      fixture.recipient,
      "private-state",
      "private-tab",
      "private-code",
    ])
      assert.equal(fixture.stages.join(" ").includes(privateValue), false);
  }
});

test("unexpected BFF/issuer HTTP and invalid original authorization have exact closed diagnostic stages", async () => {
  for (const [options, stage] of [
    [{ startStatus: 200 }, "credential recovery BFF start HTTP200"],
    [{ startStatus: 503 }, "credential recovery BFF start HTTP503"],
    [
      { authorization: "https://foreign.invalid/private" },
      "credential recovery original authorization validation",
    ],
    [{ loginStatus: 400 }, "credential recovery issuer login HTTP400"],
  ]) {
    const fixture = recoveryPage(options);
    await assert.rejects(() => prepareNativeForgotPassword(fixture), {
      message: "Owned credential revocation check failed",
    });
    assert.equal(fixture.stages.at(-1), stage);
    assert.equal(fixture.observed.submitted, 0);
  }
});

test("missing login or forgot links, foreign recovery URL and reset form/action do not cause arbitrary navigation", async () => {
  for (const [options, phase] of [
    [
      { loginCount: 0 },
      "credential recovery login counts form=0 username=1 password=1 forgot=1",
    ],
    [
      { forgotCount: 0 },
      "credential recovery login counts form=1 username=1 password=1 forgot=0",
    ],
    [
      { forgotCount: 2 },
      "credential recovery login counts form=1 username=1 password=1 forgot=multiple",
    ],
    [
      { forgotTarget: "https://foreign.invalid/private" },
      "credential recovery forgot URL validation",
    ],
    [{ resetCount: 2 }, "credential recovery reset form count=multiple"],
    [
      { resetTarget: "https://foreign.invalid/private" },
      "credential recovery reset action validation",
    ],
  ]) {
    const fixture = recoveryPage(options);
    await assert.rejects(() => prepareNativeForgotPassword(fixture), {
      message: "Owned credential revocation check failed",
    });
    assert.equal(fixture.stages.at(-1), phase);
    assert.equal(fixture.observed.submitted, 0);
  }
});

test("recovery fill mismatch and modified or duplicate native username cannot count as a request", async () => {
  const changed = recoveryPage({ changed: true });
  await assert.rejects(() => prepareNativeForgotPassword(changed), {
    message: "Owned credential revocation check failed",
  });
  assert.equal(changed.stages.at(-1), "credential recovery fill username");
  assert.equal(changed.observed.submitted, 0);
  for (const body of [
    "username=changed",
    "username=private-synthetic%40example.invalid&username=changed",
  ]) {
    const fixture = recoveryPage({ body });
    await assert.rejects(() => prepareNativeForgotPassword(fixture), {
      message: "Owned credential revocation check failed",
    });
    assert.equal(
      fixture.stages.at(-1),
      "credential recovery native POST validation",
    );
  }
});

test("actual native recovery errors and teardown retain a safe failed stage without unhandled waits", async () => {
  for (const [options, phase] of [
    [{ nativeStatus: 500 }, "credential recovery native HTTP500 errors=0"],
    [{ nativeErrors: 1 }, "credential recovery native HTTP200 errors=1"],
    [
      { rejectWaits: true, rejectClick: true },
      "credential recovery native submit",
    ],
  ]) {
    const fixture = recoveryPage(options);
    await assert.rejects(() => prepareNativeForgotPassword(fixture), {
      message: "Owned credential revocation check failed",
    });
    assert.equal(fixture.stages.at(-1), phase);
    await new Promise((resolve) => setImmediate(resolve));
  }
});

test("existing SSO may skip identifier POST only with native login/info and a privately captured action", async () => {
  for (const options of [
    { resetCount: 0 },
    { resetCount: 0, forkLoginCount: 0, infoCount: 1 },
  ]) {
    const fixture = recoveryPage(options);
    const result = await prepareNativeForgotPassword(fixture);
    assert.deepEqual(result, {
      submitted: false,
      native_status: null,
      selection: "existing_sso",
      recovery: fixture.recovery,
    });
    assert.equal(fixture.observed.submitted, 0);
    assert.deepEqual(fixture.observed.values, {});
    assert.equal(fixture.observed.captureReads, 1);
    assert.equal(
      fixture.stages.at(-1),
      "credential recovery owned capture action received",
    );
    assert.equal(fixture.stages.join(" ").includes(fixture.recovery), false);
    assert.equal(fixture.stages.join(" ").includes(fixture.recipient), false);
  }
});

test("a missing identifier form does not excuse foreign or non-native destinations, ambiguous forms or errors", async () => {
  const native =
    "http://localhost:18080/realms/fincopilot-dev/login-actions/reset-credentials?client_id=fincopilot-bff&tab_id=private";
  for (const options of [
    { postForgotDestination: "https://foreign.invalid/private" },
    { postForgotDestination: native.replace("fincopilot-dev", "other") },
    {
      postForgotDestination: native.replace(
        "reset-credentials",
        "required-action",
      ),
    },
    { postForgotDestination: native + "&client_id=other" },
    { postForgotDestination: native + "#private" },
    { forkLoginCount: 0, infoCount: 0 },
    { forkLoginCount: 1, infoCount: 1 },
    { forkLoginCount: 2 },
    { forkUsernameCount: 2 },
    { forkPasswordCount: 0 },
    { newPasswordCount: 1 },
    { nativeErrors: 1 },
  ]) {
    const fixture = recoveryPage({ resetCount: 0, ...options });
    await assert.rejects(() => prepareNativeForgotPassword(fixture), {
      message: "Owned credential revocation check failed",
    });
    assert.equal(fixture.observed.captureReads, 0);
    assert.equal(fixture.observed.submitted, 0);
  }
});

test("both identifier and SSO branches use the real known-actor capture reader exactly once", async () => {
  for (const resetCount of [0, 1]) {
    const fixture = recoveryPage({ resetCount });
    const actor = { actor_handle: handle, recipient: fixture.recipient },
      calls = [];
    fixture.waitLink = (page) =>
      waitLifecycleVerification({
        page,
        actor,
        issuer: fixture.issuer,
        stage: fixture.stage,
        rpc: (op, value) => {
          calls.push({ op, value });
          if (op === "captures") return { request_ids: [handle] };
          assert.equal(op, "read");
          return {
            recipient: actor.recipient,
            content: "Content-Type: text/plain\r\n\r\n" + fixture.recovery,
          };
        },
      });
    const result = await prepareNativeForgotPassword(fixture);
    assert.equal(result.recovery, fixture.recovery);
    assert.deepEqual(calls, [
      { op: "captures", value: { actor_handle: handle } },
      {
        op: "read",
        value: { actor_handle: handle, request_id: handle, consume: true },
      },
    ]);
    assert.equal(result.submitted, resetCount === 1);
  }
});

test("native login/info alone never passes when capture is absent, wrong-recipient, malformed or foreign", async () => {
  for (const resetCount of [0, 1])
    for (const kind of [
      "absent",
      "wrong_recipient",
      "foreign_link",
      "malformed_link",
    ]) {
      const fixture = recoveryPage({ resetCount });
      let reads = 0,
        tick = 0;
      fixture.waitLink = (page) =>
        waitLifecycleVerification({
          page,
          actor: { actor_handle: handle, recipient: fixture.recipient },
          issuer: fixture.issuer,
          stage: fixture.stage,
          now: kind === "absent" ? () => tick++ * 20001 : () => 0,
          rpc: (op) => {
            if (op === "captures") return { request_ids: [handle] };
            reads++;
            return {
              recipient:
                kind === "wrong_recipient"
                  ? "other@example.invalid"
                  : fixture.recipient,
              content:
                "Content-Type: text/plain\r\n\r\n" +
                (kind === "foreign_link"
                  ? fixture.recovery.replace(
                      "localhost:18080",
                      "foreign.invalid",
                    )
                  : kind === "malformed_link"
                    ? "not-a-signed-action"
                    : fixture.recovery),
            };
          },
        });
      await assert.rejects(() => prepareNativeForgotPassword(fixture), {
        message: "Owned credential revocation check failed",
      });
      assert.equal(reads, kind === "absent" ? 0 : 1);
      assert.equal(fixture.observed.submitted, resetCount === 1 ? 1 : 0);
    }
});

test(
  "native POST starts refresh before click completion and requires refresh success",
  { timeout: 2000 },
  async () => {
    const { promise, resolve } = Promise.withResolvers();
    const fixture = nativePasswordPage({ waitForRefresh: promise });
    let calls = 0;
    await submitRevocationPasswordAction(fixture.page, proposedPassword, () => {
      assert.equal(fixture.observed.clicked, 1);
      calls++;
      resolve();
    });
    assert.equal(calls, 1);
    for (const callback of [
      undefined,
      async () => {
        throw Error("private");
      },
    ])
      await assert.rejects(
        () =>
          submitRevocationPasswordAction(
            nativePasswordPage().page,
            proposedPassword,
            callback,
          ),
        { message: "Owned credential revocation check failed" },
      );
  },
);
