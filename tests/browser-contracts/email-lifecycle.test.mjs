import assert from "node:assert/strict";
import test from "node:test";
import {
  finishNativePasswordScreen,
  createVerifiedCustomerCompletion,
  completeEmailLifecycleProof,
  customerEnrollmentOnly,
  lifecycleCaptureIds,
  readLifecycleIssuerState,
  submitLifecycleRegistration,
  submitNativePasswordAction,
  validateLifecycleContinuation,
  validateLifecycleFormAction,
  validateCustomerEnrollmentProof,
  verifyEmailLifecycle,
  waitLifecycleVerification,
} from "../../apps/web/tests/identity-capture.mjs";

const base = "http://localhost:18080/realms/fincopilot-dev";
const action =
  base +
  "/login-actions/required-action?client_id=fincopilot-bff&tab_id=owned&execution=UPDATE_PASSWORD";
const password = "private-unit-password-01234567890123456789";
const error = { message: "Private identity capture check failed" };

function passwordPage({
  count = 1,
  target = action,
  body,
  logoutCount = 1,
  submitKind = "input",
  submitCount = 1,
  waitFailure = false,
  clickFailure = false,
} = {}) {
  const values = {},
    observed = { clicked: 0, logout: false, requests: 0 };
  const form = {
    count: async () => count,
    getAttribute: async () => target,
    locator: (selector) =>
      selector.includes("logout-sessions")
        ? {
            count: async () => logoutCount,
            check: async () => {
              observed.logout = true;
            },
          }
        : {
            count: async () =>
              selector.includes(submitKind + '[type="submit"]') &&
              selector.includes('[name="login"]')
                ? submitCount
                : 0,
            click: async () => {
              if (clickFailure) throw Error("private-click-failure");
              observed.clicked++;
            },
          },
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
      if (waitFailure) throw Error("private-wait-failure");
      const request = {
        method: () => "POST",
        url: () => action,
        postData: () =>
          body ??
          new URLSearchParams({
            "password-new": values["#password-new"],
            "password-confirm": values["#password-confirm"],
            ...(observed.logout ? { "logout-sessions": "on" } : {}),
          }).toString(),
      };
      assert.equal(predicate(request), true);
      return request;
    },
  };
  return { page, observed };
}

test("native lifecycle actions retain exact issuer, realm, client and fixed endpoint", () => {
  assert.equal(validateLifecycleFormAction(action), action);
  assert.equal(
    validateLifecycleFormAction(
      action.replace("required-action", "reset-credentials"),
      "reset-credentials",
    ),
    action.replace("required-action", "reset-credentials"),
  );
  for (const candidate of [
    action.replace("localhost", "127.0.0.1"),
    action.replace("http:", "https:"),
    action.replace("fincopilot-dev", "foreign"),
    action.replace("fincopilot-bff", "foreign"),
    action + "&client_id=fincopilot-bff",
    action + "&redirect_uri=https://foreign.invalid",
    action + "#secret",
    action + "%0A",
    action.replace("required-action", "registration"),
  ])
    assert.throws(() => validateLifecycleFormAction(candidate), error);
});

test("continuation accepts genuine issuer destinations and never an app callback or arbitrary redirect", () => {
  assert.equal(validateLifecycleContinuation(action), action);
  const normal =
    base +
    "/protocol/openid-connect/auth?client_id=fincopilot-bff&redirect_uri=" +
    encodeURIComponent("http://localhost:13000/api/auth/callback") +
    "&response_type=code&scope=openid";
  assert.equal(validateLifecycleContinuation(normal), normal);
  for (const scope of ["openid+email", "openid%20email"]) {
    const actual = normal.replace("scope=openid", "scope=" + scope);
    assert.equal(validateLifecycleContinuation(actual), actual);
  }
  for (const scope of [
    "openid+offline_access",
    "openid%09email",
    "openid%0Aemail",
    "openid+email+",
    "openid+email&scope=openid",
  ]) {
    assert.throws(
      () =>
        validateLifecycleContinuation(
          normal.replace("scope=openid", "scope=" + scope),
        ),
      error,
    );
  }
  for (const candidate of [
    normal.replace("localhost%3A13000", "foreign.invalid"),
    normal + "&redirect_uri=other",
    normal + "&kc_action=DELETE_ACCOUNT",
    "http://localhost:13000/api/auth/callback?code=private",
    "https://foreign.invalid/",
  ]) {
    assert.throws(() => validateLifecycleContinuation(candidate), error);
  }
});

test("password helper proves exact private native POST only, never verifier or revocation completion", async () => {
  const { page, observed } = passwordPage();
  assert.deepEqual(await submitNativePasswordAction(page, password), {
    submitted: true,
  });
  assert.deepEqual(observed, { clicked: 1, logout: true, requests: 1 });
});

test("base input and v2 button password submit both retain the primary name and exclude cancellation", async () => {
  for (const submitKind of ["input", "button"]) {
    const fixture = passwordPage({ submitKind });
    assert.deepEqual(await submitNativePasswordAction(fixture.page, password), {
      submitted: true,
    });
    assert.equal(fixture.observed.clicked, 1);
  }
  for (const submitCount of [0, 2]) {
    const fixture = passwordPage({ submitCount });
    await assert.rejects(
      () => submitNativePasswordAction(fixture.page, password),
      error,
    );
    assert.equal(fixture.observed.clicked, 0);
    assert.equal(fixture.observed.requests, 0);
  }
});

test("teardown or failed password click cannot leave a rejected native request unhandled", async () => {
  for (const clickFailure of [false, true]) {
    const fixture = passwordPage({ waitFailure: true, clickFailure });
    await assert.rejects(
      () => submitNativePasswordAction(fixture.page, password),
      error,
    );
    await new Promise((resolve) => setImmediate(resolve));
  }
});

test("ambiguous form, foreign action and missing requested logout control cannot be submitted", async () => {
  for (const options of [
    { count: 2 },
    { target: "https://foreign.invalid/" },
    { logoutCount: 0 },
  ]) {
    const { page, observed } = passwordPage(options);
    await assert.rejects(
      () => submitNativePasswordAction(page, password),
      error,
    );
    assert.equal(observed.clicked, 0);
  }
});

test("modified or duplicate password POST and unchecked logout are not reported as submissions", async () => {
  for (const body of [
    "password-new=changed&password-confirm=changed&logout-sessions=on",
    new URLSearchParams({
      "password-new": password,
      "password-confirm": password,
    }).toString(),
    new URLSearchParams({
      "password-new": password,
      "password-confirm": password,
      "logout-sessions": "on",
    }).toString() + "&password-new=other",
    new URLSearchParams({
      "password-new": password,
      "password-confirm": password,
      "logout-sessions": "on",
      "cancel-aia": "true",
    }).toString(),
  ]) {
    const { page } = passwordPage({ body });
    await assert.rejects(
      () => submitNativePasswordAction(page, password),
      error,
    );
  }
});

test("native post-verification continuation follows one genuine action then the password screen", async () => {
  const { page, observed } = passwordPage();
  const locate = page.locator;
  let ready = false;
  page.locator = (selector) => {
    if (selector === "#kc-passwd-update-form") {
      const form = locate(selector);
      return { ...form, count: async () => (ready ? 1 : 0) };
    }
    if (selector === "#kc-info-message a, #loginContinueLink")
      return {
        count: async () => 1,
        nth: () => ({
          getAttribute: async () => action,
          click: async () => {
            ready = true;
          },
        }),
      };
    return locate(selector);
  };
  assert.deepEqual(await finishNativePasswordScreen(page, password), {
    submitted: true,
  });
  assert.equal(observed.clicked, 1);
});

function registrationPage({
  status = 200,
  formCount = 1,
  input = 1,
  button = 0,
  counts = {},
  target,
  body,
  changed = false,
  postStatus = 200,
  postPasswordForm = 0,
  nativeErrors = 0,
} = {}) {
  const fields = {
    username: 1,
    email: 1,
    firstName: 0,
    lastName: 0,
    password: 0,
    "password-confirm": 0,
    ...counts,
  };
  const values = {},
    observed = { clicked: 0 },
    stages = [];
  const registration =
    target ??
    base +
      "/login-actions/registration?client_id=fincopilot-bff&tab_id=owned&session_code=private-code&execution=registration&client_data=private-metadata";
  const submit = {
    count: async () => input + button,
    click: async () => {
      observed.clicked++;
    },
  };
  const form = {
    count: async () => formCount,
    getAttribute: async () => registration,
    locator: (selector) =>
      selector === 'input[type="submit"]'
        ? { count: async () => input }
        : selector === 'button[type="submit"]'
          ? { count: async () => button }
          : submit,
  };
  const page = {
    goto: async () => ({ status: () => status }),
    locator: (selector) =>
      selector === "#kc-register-form"
        ? form
        : {
            count: async () =>
              selector === "#kc-passwd-update-form"
                ? postPasswordForm
                : selector.includes("#input-error-")
                  ? nativeErrors
                  : (fields[selector.slice(1)] ?? 0),
            fill: async (value) => {
              values[selector.slice(1)] = value;
            },
            inputValue: async () =>
              changed ? "changed" : values[selector.slice(1)],
          },
    waitForRequest: async (predicate) => {
      const request = {
        method: () => "POST",
        url: () => registration,
        postData: () => body ?? new URLSearchParams(values).toString(),
      };
      assert.equal(predicate(request), true);
      return request;
    },
    waitForResponse: async (predicate) => {
      const response = {
        request: () => ({ method: () => "POST" }),
        url: () => registration,
        status: () => postStatus,
      };
      assert.equal(predicate(response), true);
      return response;
    },
  };
  return {
    page,
    actor: {
      username: "private-synthetic-user",
      recipient: "private-synthetic@example.invalid",
    },
    origin: "http://localhost:13000",
    stage: (value) => stages.push(value),
    stages,
    observed,
  };
}

test("native registration supports the pinned input and button submit variants without claiming verification", async () => {
  for (const options of [
    {},
    { input: 0, button: 1, counts: { firstName: 1, lastName: 1 } },
  ]) {
    const fixture = registrationPage(options);
    assert.deepEqual(await submitLifecycleRegistration(fixture), {
      submitted: true,
    });
    assert.equal(fixture.observed.clicked, 1);
    assert.equal(
      fixture.stages.at(-1),
      "email lifecycle registration native POST submitted",
    );
    const diagnostics = fixture.stages.join(" ");
    for (const value of [
      fixture.actor.username,
      fixture.actor.recipient,
      "private-code",
      "private-metadata",
    ])
      assert.equal(diagnostics.includes(value), false);
  }
});

test("navigation and genuine registration action failures leave exact closed phases", async () => {
  for (const [options, phase] of [
    [{ status: 503 }, "email lifecycle registration navigation HTTP503"],
    [{ formCount: 0 }, "email lifecycle registration form count=0"],
    [{ formCount: 2 }, "email lifecycle registration form count=multiple"],
    [
      { target: "https://foreign.invalid/private-token" },
      "email lifecycle registration action validation",
    ],
  ]) {
    const fixture = registrationPage(options);
    await assert.rejects(() => submitLifecycleRegistration(fixture), error);
    assert.equal(fixture.stages.at(-1), phase);
    assert.equal(fixture.observed.clicked, 0);
  }
});

test("ambiguous fields, changed password policy and duplicate submit controls fail before private fill or POST", async () => {
  for (const options of [
    { counts: { username: 0 } },
    { counts: { email: 2 } },
    { counts: { firstName: 2 } },
    { counts: { password: 1, "password-confirm": 1 } },
    { input: 1, button: 1 },
    { input: 0, button: 0 },
  ]) {
    const fixture = registrationPage(options);
    await assert.rejects(() => submitLifecycleRegistration(fixture), error);
    assert.match(
      fixture.stages.at(-1),
      /^email lifecycle registration counts username=(0|1|multiple) email=(0|1|multiple) firstName=(0|1|multiple) lastName=(0|1|multiple) password=(0|1|multiple) password-confirm=(0|1|multiple) submitInput=(0|1|multiple) submitButton=(0|1|multiple)$/,
    );
    assert.equal(fixture.observed.clicked, 0);
  }
});

test("private fill rejection and changed/duplicate native POST cannot pass as registration submission", async () => {
  const changed = registrationPage({ changed: true });
  await assert.rejects(() => submitLifecycleRegistration(changed), error);
  assert.equal(
    changed.stages.at(-1),
    "email lifecycle registration fill username",
  );
  assert.equal(changed.observed.clicked, 0);
  for (const body of [
    "username=changed&email=changed",
    "username=private-synthetic-user&username=other&email=private-synthetic%40example.invalid",
  ]) {
    const fixture = registrationPage({ body });
    await assert.rejects(() => submitLifecycleRegistration(fixture), error);
    assert.equal(
      fixture.stages.at(-1),
      "email lifecycle registration native submit",
    );
  }
});

test("post-submit HTTP and field errors stay distinguishable from a waiting password action", async () => {
  for (const [options, expected] of [
    [
      { postStatus: 500 },
      "email lifecycle registration native HTTP500 form=1 passwordForm=0 errors=0",
    ],
    [
      { nativeErrors: 2 },
      "email lifecycle registration native HTTP200 form=1 passwordForm=0 errors=multiple",
    ],
  ]) {
    const fixture = registrationPage(options);
    await assert.rejects(() => submitLifecycleRegistration(fixture), error);
    assert.equal(fixture.stages.at(-1), expected);
  }
  const passwordPending = registrationPage({ postPasswordForm: 1 });
  assert.deepEqual(await submitLifecycleRegistration(passwordPending), {
    submitted: true,
  });
  assert.ok(
    passwordPending.stages.includes(
      "email lifecycle registration native HTTP200 form=1 passwordForm=1 errors=0",
    ),
  );
});

const captureActor = {
  actor_handle: "10000000-0000-4000-8000-000000000001",
  recipient: "private-synthetic@example.invalid",
};
const captureId = "10000000-0000-4000-8000-000000000002";
const verification =
  base +
  "/login-actions/action-token?client_id=fincopilot-bff&key=eyJhbGciOiJSUzI1NiJ9.eyJ0eXAiOiJ2ZXJpZnktZW1haWwifQ.c2lnbmF0dXJl";

test("capture phases distinguish private list/read/recipient/extraction and never echo content", async () => {
  const calls = [],
    stages = [];
  const link = await waitLifecycleVerification({
    page: {},
    rpc: (op, extra) => {
      calls.push({ op, ...extra });
      return op === "captures"
        ? { request_ids: [captureId] }
        : {
            recipient: captureActor.recipient,
            content:
              "Content-Type: text/plain; charset=UTF-8\r\n\r\n" +
              verification +
              "\r\n",
          };
    },
    actor: captureActor,
    issuer: "http://localhost:18080",
    stage: (value) => stages.push(value),
  });
  assert.equal(link, verification);
  assert.deepEqual(
    calls.map((value) => value.op),
    ["captures", "read"],
  );
  assert.equal(calls[1].consume, true);
  assert.equal(stages.at(-1), "email lifecycle capture action extracted");
  for (const privateValue of [captureId, captureActor.recipient, verification])
    assert.equal(stages.join(" ").includes(privateValue), false);
});

test("list failure, recipient mismatch and parser rejection retain their own safe phase", async () => {
  for (const [kind, expected] of [
    ["list", "email lifecycle capture list request"],
    ["recipient", "email lifecycle capture recipient comparison"],
    ["parser", "email lifecycle capture action extraction"],
  ]) {
    const stages = [];
    const rpc = (op) => {
      if (kind === "list") throw Error("private-marker");
      return op === "captures"
        ? { request_ids: [captureId] }
        : {
            recipient:
              kind === "recipient"
                ? "foreign@example.invalid"
                : captureActor.recipient,
            content: "private-marker",
          };
    };
    await assert.rejects(
      () =>
        waitLifecycleVerification({
          page: {},
          rpc,
          actor: captureActor,
          issuer: "http://localhost:18080",
          stage: (value) => stages.push(value),
        }),
      error,
    );
    assert.equal(stages.at(-1), expected);
    assert.equal(stages.join(" ").includes("private-marker"), false);
  }
});

test("pre-registration capture must be empty and multiple messages are never silently selected", () => {
  const stages = [],
    options = { actor: captureActor, stage: (value) => stages.push(value) };
  assert.deepEqual(
    lifecycleCaptureIds({
      ...options,
      rpc: () => ({ request_ids: [] }),
      beforeRegistration: true,
    }),
    [],
  );
  assert.throws(
    () =>
      lifecycleCaptureIds({
        ...options,
        rpc: () => ({ request_ids: [captureId] }),
        beforeRegistration: true,
      }),
    error,
  );
  assert.equal(
    stages.at(-1),
    "email lifecycle capture before registration list count=1",
  );
  assert.throws(
    () =>
      lifecycleCaptureIds({
        ...options,
        rpc: () => ({ request_ids: [captureId, captureId] }),
      }),
    error,
  );
  assert.equal(stages.at(-1), "email lifecycle capture list count=multiple");
});

test("no-mail timeout records the actual pending password screen without fabricating its cause", async () => {
  let time = 0;
  const stages = [];
  const page = {
    waitForTimeout: async () => {
      time += 10001;
    },
    locator: (selector) => ({
      count: async () => (selector === "#kc-passwd-update-form" ? 1 : 0),
    }),
  };
  await assert.rejects(
    () =>
      waitLifecycleVerification({
        page,
        rpc: () => ({ request_ids: [] }),
        actor: captureActor,
        issuer: "http://localhost:18080",
        stage: (value) => stages.push(value),
        now: () => time,
      }),
    error,
  );
  assert.equal(
    stages.at(-1),
    "email lifecycle capture list timeout count=0 registerForm=0 passwordForm=1 errors=0",
  );
});

test("issuer state diagnostics preserve only presence/verification/count facts before assertion", () => {
  const stages = [];
  const state = {
    subject: captureId,
    email_verified: false,
    local_user_id: null,
    memberships: 0,
  };
  assert.deepEqual(
    readLifecycleIssuerState({
      rpc: () => state,
      actor: captureActor,
      stage: (value) => stages.push(value),
    }),
    state,
  );
  assert.equal(
    stages.at(-1),
    "email lifecycle issuer state subject=present email=unverified local=absent memberships=0",
  );
  assert.throws(
    () =>
      readLifecycleIssuerState({
        rpc: () => ({ ...state, memberships: 2 }),
        actor: captureActor,
        stage: (value) => stages.push(value),
      }),
    error,
  );
  assert.equal(
    stages.at(-1),
    "email lifecycle issuer state subject=present email=unverified local=absent memberships=multiple",
  );
  assert.equal(stages.join(" ").includes(captureId), false);
});

test("customer completion waits for genuine verified subject and fresh password identity, executes once, then requires cleanup", async () => {
  const subject = "10000000-0000-4000-8000-000000000003",
    local = "10000000-0000-4000-8000-000000000004",
    run = "10000000-0000-4000-8000-000000000005";
  const input = {
    enrollment_run_id: run,
    registration_password: password,
    recovery_password: password + "new",
  };
  const actor = { ...captureActor },
    events = [],
    calls = [];
  let state = {
      subject,
      email_verified: false,
      local_user_id: null,
      memberships: 0,
    },
    release;
  const complete = createVerifiedCustomerCompletion({
    input,
    actor,
    subject,
    readState: () => ({ ...state }),
    freshLogin: async (supplied) => {
      assert.equal(supplied, password);
      events.push("fresh_password_login");
      return new Promise((resolve) => {
        release = resolve;
      });
    },
    onVerifiedCustomer: async (customer, actorHandle) => {
      events.push("customer_callback");
      calls.push({ customer, actorHandle });
      assert.equal(Object.isFrozen(customer), true);
    },
  });
  await assert.rejects(() => complete(), error);
  assert.deepEqual(events, []);
  assert.equal(calls.length, 0);
  state.email_verified = true;
  const pending = complete();
  await Promise.resolve();
  assert.deepEqual(events, ["fresh_password_login"]);
  assert.equal(calls.length, 0);
  await assert.rejects(() => complete(), error);
  // The payload must retain the credentials and identifiers actually used at
  // entry, even if an unrelated later lifecycle stage changes its input object.
  input.registration_password = "changed-private-value";
  actor.recipient = "changed@example.invalid";
  state.local_user_id = local;
  release(local);
  assert.deepEqual(await pending, {
    localUserId: local,
    enrollmentCompleted: true,
  });
  assert.deepEqual(events, ["fresh_password_login", "customer_callback"]);
  assert.deepEqual(calls, [
    {
      customer: {
        run_id: run,
        subject,
        local_user_id: local,
        recipient: captureActor.recipient,
        password,
      },
      actorHandle: captureActor.actor_handle,
    },
  ]);
  await assert.rejects(() => complete(), error);
  assert.equal(calls.length, 1);
});

test("foreign fresh identity or uncleared enrollment membership cannot be acknowledged as completed", async () => {
  const subject = "10000000-0000-4000-8000-000000000003",
    local = "10000000-0000-4000-8000-000000000004",
    foreign = "10000000-0000-4000-8000-000000000006";
  for (const kind of [
    "foreign_login",
    "foreign_subject",
    "uncleared_membership",
  ]) {
    let calls = 0;
    const state = {
      subject,
      email_verified: true,
      local_user_id: local,
      memberships: 0,
    };
    const complete = createVerifiedCustomerCompletion({
      input: { enrollment_run_id: captureId, registration_password: password },
      actor: captureActor,
      subject,
      readState: () => ({ ...state }),
      freshLogin: async () => {
        if (kind === "foreign_subject") state.subject = foreign;
        return kind === "foreign_login" ? foreign : local;
      },
      onVerifiedCustomer: async () => {
        calls++;
        state.memberships = 1;
      },
    });
    await assert.rejects(() => complete(), error);
    assert.equal(calls, kind === "uncleared_membership" ? 1 : 0);
    await assert.rejects(() => complete(), error);
    assert.equal(calls, kind === "uncleared_membership" ? 1 : 0);
  }
});

test("unconfigured enrollment remains pending while normal fresh identity proof is preserved", async () => {
  const subject = captureId,
    local = "10000000-0000-4000-8000-000000000004";
  let logins = 0;
  const complete = createVerifiedCustomerCompletion({
    input: { registration_password: password },
    subject,
    freshLogin: async (supplied) => {
      assert.equal(supplied, password);
      logins++;
      return local;
    },
    readState: () => ({
      subject,
      local_user_id: local,
      email_verified: true,
      memberships: 0,
    }),
  });
  assert.deepEqual(await complete(), {
    localUserId: local,
    enrollmentCompleted: false,
  });
  assert.equal(logins, 1);
});

test("customer-only flag is strictly optional boolean and requires an actual callback before any IO", async () => {
  assert.equal(customerEnrollmentOnly({}), false);
  assert.equal(
    customerEnrollmentOnly({ customer_enrollment_only: false }),
    false,
  );
  assert.equal(
    customerEnrollmentOnly({ customer_enrollment_only: true }, async () => {}),
    true,
  );
  for (const flag of [null, 1, "true", [], {}])
    assert.throws(
      () =>
        customerEnrollmentOnly(
          { customer_enrollment_only: flag },
          async () => {},
        ),
      error,
    );
  for (const callback of [undefined, true, {}])
    assert.throws(
      () =>
        customerEnrollmentOnly({ customer_enrollment_only: true }, callback),
      error,
    );
  let io = 0;
  const operations = {
    context: async () => {
      io++;
      assert.fail("No IO before valid scope");
    },
    api: async () => {
      io++;
    },
    origin: "http://localhost:13000",
    issuer: "http://localhost:18080",
    stage: () => {},
  };
  await assert.rejects(
    () =>
      verifyEmailLifecycle({
        ...operations,
        input: {
          email_lifecycle: true,
          customer_enrollment_only: true,
          registration_password: password,
        },
      }),
    error,
  );
  await assert.rejects(
    () =>
      verifyEmailLifecycle({
        ...operations,
        input: {
          email_lifecycle: true,
          customer_enrollment_only: false,
          registration_password: password,
        },
        onVerifiedCustomer: async () => {},
      }),
    error,
  );
  assert.equal(io, 0);
});

test("narrow proof requires actual completed enrollment and never runs recovery or revocation", async () => {
  let credentials = 0;
  const proof = await completeEmailLifecycleProof({
    customerOnly: true,
    enrollmentCompleted: true,
    credentials: async () => {
      credentials++;
      assert.fail("No credential experiment in P241-only");
    },
  });
  assert.deepEqual(proof, {
    passed: true,
    scope: "owned-L1-email-signup-and-customer-enrollment",
    email_verified: true,
    password_set_after_verification: true,
    signup_password_login: true,
    immutable_identity_preserved: true,
    enrollment: "verified-owned-fixture",
    automatic_memberships: 0,
    external_delivery_verified: false,
    recovery: "not_executed",
    revocation: "not_executed",
    pending: ["P2-42-credential-recovery-and-revocation"],
  });
  assert.equal(credentials, 0);
  for (const enrollmentCompleted of [false, 1, undefined])
    await assert.rejects(
      () =>
        completeEmailLifecycleProof({
          customerOnly: true,
          enrollmentCompleted,
          credentials: async () => {
            credentials++;
          },
        }),
      error,
    );
  assert.equal(credentials, 0);
});

test("full mode always executes its mandatory credential proof and preserves its failure", async () => {
  const events = [],
    original = Error("closed mandatory reset failure");
  for (const enrollmentCompleted of [false, true]) {
    const sentinel = { full_oracles: "executed", enrollmentCompleted };
    assert.equal(
      await completeEmailLifecycleProof({
        customerOnly: false,
        enrollmentCompleted,
        credentials: async () => {
          events.push("reset/rollback/contact");
          return sentinel;
        },
      }),
      sentinel,
    );
  }
  assert.deepEqual(events, [
    "reset/rollback/contact",
    "reset/rollback/contact",
  ]);
  await assert.rejects(
    () =>
      completeEmailLifecycleProof({
        customerOnly: false,
        enrollmentCompleted: true,
        credentials: async () => {
          throw original;
        },
      }),
    (value) => value === original,
  );
  await assert.rejects(
    () =>
      completeEmailLifecycleProof({
        customerOnly: false,
        enrollmentCompleted: true,
      }),
    error,
  );
});

test("customer-only receipt cannot claim recovery, full revocation, external delivery or hide its pending step", async () => {
  const proof = await completeEmailLifecycleProof({
    customerOnly: true,
    enrollmentCompleted: true,
  });
  for (const change of [
    { recovery: "verified" },
    { revocation: "verified" },
    { external_delivery_verified: true },
    { automatic_memberships: 1 },
    { passed: 1 },
    { scope: "owned-L1-email-password-probe" },
    { pending: [] },
    { credential_revocation: { passed: true } },
    { token: "private-marker" },
  ])
    assert.throws(
      () => validateCustomerEnrollmentProof({ ...proof, ...change }),
      error,
    );
});
