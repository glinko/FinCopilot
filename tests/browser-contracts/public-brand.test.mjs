import assert from "node:assert/strict";
import test from "node:test";
import {
  publicBrandOperatorCommand,
  publicBrandGuardStage,
  setBrandPresentation,
  validateBrandPresentation,
  validatePublishedBrand,
  validatePublicEntryLocation,
  validateUnavailableBrand,
  verifyPublicBrand,
  verifyBrandPresentationDestination,
} from "../../apps/web/tests/public-brand.mjs";

const failure = { message: "Public brand verification failed" };
function brand(changes = {}) {
  return {
    slug: "fincopilot",
    revision: 1,
    policy_revision: 1,
    display_name: "Published Synthetic Harbor",
    logo_asset: "orbit",
    logo_revision: 1,
    accent_color: "#245cbd",
    canvas_color: "#f6f8fb",
    text_color: "#16283f",
    terms_path: "/terms",
    privacy_path: "/privacy",
    support_path: "/support",
    enrollment_mode: "invite_only",
    methods: [
      { method: "username_password", level: "L1", state: "verified" },
      {
        method: "email_password",
        level: "L1",
        state: "compatibility_unverified",
      },
      { method: "google", level: "L1", state: "not_configured" },
    ],
    ...changes,
  };
}

test("actual public projection oracle accepts distinct brands with honest method readiness", () => {
  assert.equal(validatePublishedBrand(brand(), "fincopilot").revision, 1);
  const second = brand({
    slug: "harbor-review",
    display_name: "Published Synthetic Orchard",
    accent_color: "#14532d",
  });
  assert.equal(
    validatePublishedBrand(second, "harbor-review").display_name,
    second.display_name,
  );
});

test("public projection rejects every private metadata extension without reflecting it", () => {
  for (const key of [
    "tenant_id",
    "actor_id",
    "members",
    "draft",
    "settings",
    "api_key",
    "session_token",
    "contact",
  ]) {
    assert.throws(
      () =>
        validatePublishedBrand(
          brand({ [key]: "private-value-never-output" }),
          "fincopilot",
        ),
      failure,
    );
  }
});

test("public method oracle cannot bless future methods or a duplicated identity method", () => {
  for (const methods of [
    [{ method: "google", level: "L1", state: "verified" }],
    [{ method: "email_password", level: "L1", state: "verified" }],
    [{ method: "magic", level: "L1", state: "verified" }],
    [{ method: "username_password", level: "L2", state: "verified" }],
    [brand().methods[0], brand().methods[0]],
    [],
  ])
    assert.throws(
      () => validatePublishedBrand(brand({ methods }), "fincopilot"),
      failure,
    );
});

test("revision, slug, asset, markup and legal substitutions cannot pass a public brand proof", () => {
  for (const changed of [
    { policy_revision: 2 },
    { revision: 0 },
    { revision: "1" },
    { slug: "other" },
    { logo_asset: "https://private.invalid/pixel.svg" },
    { logo_revision: 2 },
    { display_name: "<script>private-value</script>" },
    { display_name: "Private\u202ename" },
    { terms_path: "//private.invalid" },
    { support_path: "javascript:private-value" },
    { accent_color: "var(--private)" },
    { enrollment_mode: "administrator_open" },
  ])
    assert.throws(
      () => validatePublishedBrand(brand(changed), "fincopilot"),
      failure,
    );
  assert.throws(
    () => validatePublishedBrand(brand({ slug: undefined }), undefined),
    failure,
  );
});

test("the operator seam has exactly one command and four closed phases, without caller IDs", () => {
  for (const phase of [
    "enroll",
    "suspend_second",
    "restore_second",
    "restore",
  ]) {
    assert.deepEqual(publicBrandOperatorCommand(phase), {
      op: "public_brand",
      phase,
    });
  }
  for (const phase of [
    "create_tenant",
    "arbitrary_sql",
    { phase: "enroll", tenant_id: "private" },
    [],
    null,
  ]) {
    assert.throws(() => publicBrandOperatorCommand(phase), failure);
  }
});

test("public page locations allow fixed branded routes without callback capabilities or redirects", () => {
  const origin = "http://localhost:13000";
  for (const state of [
    "login",
    "register",
    "verify",
    "reset",
    "error",
    "continue",
  ]) {
    assert.equal(
      validatePublicEntryLocation(
        `${origin}/t/fincopilot/${state}`,
        origin,
        "fincopilot",
        state,
      ),
      true,
    );
  }
  for (const url of [
    "private-invalid-url",
    "https://private.invalid/t/fincopilot/login",
    `${origin}/t/other/login`,
    `${origin}/t/fincopilot/login?code=private-value`,
    `${origin}/t/fincopilot/login#private-value`,
    `${origin}/api/auth/callback?code=private-value`,
  ]) {
    assert.throws(
      () => validatePublicEntryLocation(url, origin, "fincopilot", "login"),
      failure,
    );
  }
});

test("unavailable entry errors cannot smuggle a private publication, identifier or raw detail", () => {
  const error = {
    code: "not_found",
    message: "Resource was not found.",
    request_id: "10000000-0000-4000-8000-000000000001",
  };
  assert.equal(validateUnavailableBrand({ error }), true);
  for (const payload of [
    { error, tenant_id: "private-value" },
    { error: { ...error, tenant_id: "private-value" } },
    { error: { ...error, message: "private-value" } },
    { error: { ...error, code: "private-value" } },
    null,
    { detail: "private-value" },
  ]) {
    assert.throws(() => validateUnavailableBrand(payload), failure);
  }
});

test("an arbitrary origin or substituted fixture pair is rejected before any browser/operator work", async () => {
  let calls = 0;
  const invoked = () => {
    calls++;
    throw Error("must not call");
  };
  const tenant = {
    id: "10000000-0000-4000-8000-000000000001",
    slug: "fincopilot",
  };
  const second = {
    id: "10000000-0000-4000-8000-000000000002",
    slug: "harbor-review",
  };
  const base = {
    page: {},
    origin: "http://localhost:13000",
    api: invoked,
    session: invoked,
    control: invoked,
    context: invoked,
    authenticate: invoked,
    stage: invoked,
    tenants: [tenant, second],
  };
  for (const changed of [
    { origin: "https://private.invalid" },
    { tenants: [tenant, tenant] },
    { tenants: [tenant, { ...second, slug: "private-target" }] },
  ]) {
    await assert.rejects(
      () => verifyPublicBrand({ ...base, ...changed }),
      failure,
    );
  }
  assert.equal(calls, 0);
});

function earlyFixture() {
  const operations = [],
    requests = [];
  let browserCalls = 0;
  const stages = [];
  const options = {
    page: {
      context: () => ({
        request: {
          post: async (url, options) => {
            requests.push({ url, ...options });
            return { status: () => 403 };
          },
        },
      }),
    },
    origin: "http://localhost:13000",
    tenants: [
      { id: "10000000-0000-4000-8000-000000000001", slug: "fincopilot" },
      { id: "10000000-0000-4000-8000-000000000002", slug: "harbor-review" },
    ],
    session: async () => ({
      active_tenant: null,
      csrf_token: "a".repeat(64),
      session_generation: "b".repeat(64),
      user: { id: "10000000-0000-4000-8000-000000000003" },
    }),
    api: async (_page, path, options) => {
      assert.equal(
        options?.method,
        undefined,
        "negative preflight must never fall through to a publication mutation",
      );
      return {
        status: 200,
        data: path === "/api/v1/tenants" ? { items: [] } : null,
      };
    },
    control: (op, value) => {
      operations.push({ op, ...value });
    },
    context: async () => {
      browserCalls++;
      throw Error("must not open browser after failed HTTP guard");
    },
    authenticate: async () => {
      throw Error("must not authenticate");
    },
    stage: (value) => stages.push(value),
  };
  return {
    options,
    operations,
    requests,
    stages,
    browserCalls: () => browserCalls,
  };
}

test("unexpected actual write-guard status cannot pass and always restores the fixed fixture seam", async () => {
  const fixture = earlyFixture();
  await assert.rejects(() => verifyPublicBrand(fixture.options), failure);
  assert.deepEqual(
    fixture.operations,
    ["enroll", "restore_second", "restore"].map((phase) => ({
      op: "public_brand",
      phase,
    })),
  );
  assert.equal(fixture.browserCalls(), 0);
  assert.equal(fixture.requests.length, 3);
  assert.equal(
    fixture.stages.at(-1),
    "P2-40 publication generation guard HTTP403",
  );
  assert.equal(fixture.requests[0].headers.Origin, "https://foreign.invalid");
  assert.notEqual(fixture.requests[1].headers["X-CSRF-Token"], "a".repeat(64));
  assert.notEqual(
    fixture.requests[2].headers["X-Session-Generation"],
    "b".repeat(64),
  );
});

test("write-guard diagnostics contain only a fixed guard and validated numeric response", () => {
  for (const guard of ["origin", "csrf", "generation"]) {
    for (const status of [200, 403, 409, 503]) {
      assert.equal(
        publicBrandGuardStage(guard, status),
        `P2-40 publication ${guard} guard HTTP${status}`,
      );
    }
  }
  for (const [guard, status] of [
    ["private-marker", 403],
    ["origin", "private-marker"],
    ["csrf", "403"],
    ["generation", null],
    ["origin", 99],
    ["origin", 600],
  ])
    assert.throws(() => publicBrandGuardStage(guard, status), failure);
});

test("an unexpectedly accepted mutation identifies its own guard rather than the previous successful read", async () => {
  const fixture = earlyFixture();
  fixture.options.page.context = () => ({
    request: { post: async () => ({ status: () => 200 }) },
  });
  await assert.rejects(() => verifyPublicBrand(fixture.options), failure);
  assert.equal(fixture.stages.at(-1), "P2-40 publication origin guard HTTP200");
  assert.equal(fixture.browserCalls(), 0);
});

test("transport failures use a fixed label and cannot reflect raw private exceptions", async () => {
  const fixture = earlyFixture();
  fixture.options.page.context = () => ({
    request: {
      post: async () => {
        throw Error("private-marker");
      },
    },
  });
  await assert.rejects(() => verifyPublicBrand(fixture.options), failure);
  assert.equal(
    fixture.stages.at(-1),
    "P2-40 publication origin guard transport_unavailable",
  );
  assert.equal(fixture.stages.join(" ").includes("private-marker"), false);
  assert.equal(fixture.operations.at(-1).phase, "restore");
});

test("partial operator enrollment failure still invokes bounded restoration and preserves failure", async () => {
  const fixture = earlyFixture(),
    original = Error("closed operator failure");
  fixture.options.control = (op, value) => {
    fixture.operations.push({ op, ...value });
    if (value.phase === "enroll") throw original;
  };
  await assert.rejects(
    () => verifyPublicBrand(fixture.options),
    (error) => error === original,
  );
  assert.deepEqual(
    fixture.operations,
    ["enroll", "restore_second", "restore"].map((phase) => ({
      op: "public_brand",
      phase,
    })),
  );
  assert.equal(fixture.requests.length, 0);
  assert.equal(fixture.browserCalls(), 0);
});

const preferencePrincipal = "10000000-0000-4000-8000-000000000003";
const preferenceTenant = "10000000-0000-4000-8000-000000000001";
function preference(changes = {}) {
  return {
    principal_id: preferencePrincipal,
    choice: null,
    revision: 0,
    default_mode: "CLASSIC",
    effective_mode: "CLASSIC",
    modern_available: false,
    fallback_reason: null,
    ...changes,
  };
}

test("saved brand preference oracle distinguishes actual choice from honest unavailable-Modern fallback", () => {
  assert.deepEqual(
    validateBrandPresentation(preference(), preferencePrincipal, null),
    preference(),
  );
  const unavailable = preference({
    choice: "MODERN",
    revision: 7,
    fallback_reason: "modern_unavailable",
  });
  assert.equal(
    validateBrandPresentation(unavailable, preferencePrincipal, "MODERN")
      .effective_mode,
    "CLASSIC",
  );
  for (const change of [
    { principal_id: preferenceTenant },
    { choice: "tenant-MODERN" },
    { revision: "1" },
    { modern_available: 1 },
    { choice: "MODERN", effective_mode: "MODERN" },
    { fallback_reason: "private-marker" },
  ])
    assert.throws(
      () => validateBrandPresentation(preference(change), preferencePrincipal),
      failure,
    );
});

test("normal preference writes carry actual current CAS principal and CSRF, including null restoration", async () => {
  for (const choice of ["CLASSIC", "MODERN", null]) {
    const requests = [],
      before = preference({ revision: 8, modern_available: true });
    const expected = preference({
      revision: 9,
      choice,
      modern_available: true,
      effective_mode: choice ?? "CLASSIC",
    });
    const result = await setBrandPresentation({
      page: {},
      principal: preferencePrincipal,
      choice,
      session: async () => ({
        user: { id: preferencePrincipal },
        csrf_token: "synthetic-csrf",
      }),
      api: async (_page, path, options) => {
        assert.equal(path, "/api/v1/users/me/presentation");
        requests.push(options);
        return { status: 200, data: options ? expected : before };
      },
    });
    assert.deepEqual(result, expected);
    assert.equal(requests.length, 2);
    assert.deepEqual(JSON.parse(requests[1].body), {
      choice,
      expected_revision: 8,
    });
    assert.equal(requests[1].method, "PATCH");
    assert.equal(
      requests[1].headers["X-Preference-Principal"],
      preferencePrincipal,
    );
    assert.equal(requests[1].headers["X-CSRF-Token"], "synthetic-csrf");
  }
});

test("foreign principal stale CAS and ignored preference mutation cannot pass", async () => {
  for (const scenario of [
    "read_principal",
    "session_principal",
    "stale",
    "ignored",
    "revision",
  ]) {
    let writes = 0;
    await assert.rejects(
      () =>
        setBrandPresentation({
          page: {},
          principal: preferencePrincipal,
          choice: "MODERN",
          session: async () => ({
            user: {
              id:
                scenario === "session_principal"
                  ? preferenceTenant
                  : preferencePrincipal,
            },
            csrf_token: "synthetic",
          }),
          api: async (_page, _path, options) => {
            if (!options)
              return {
                status: 200,
                data: preference({
                  revision: 4,
                  modern_available: true,
                  ...(scenario === "read_principal"
                    ? { principal_id: preferenceTenant }
                    : {}),
                }),
              };
            writes++;
            return {
              status: scenario === "stale" ? 409 : 200,
              data: preference({
                revision: scenario === "revision" ? 4 : 5,
                modern_available: true,
                choice: scenario === "ignored" ? "CLASSIC" : "MODERN",
                effective_mode: scenario === "ignored" ? "CLASSIC" : "MODERN",
              }),
            };
          },
        }),
      failure,
    );
    assert.equal(
      writes,
      ["read_principal", "session_principal"].includes(scenario) ? 0 : 1,
    );
  }
});

function destination(mode, changes = {}) {
  const calls = [];
  const page = {
    getByRole: (role, options) => ({
      click: async () => {
        assert.equal(role, "button");
        assert.equal(options.name, "Continue to Today");
        calls.push("explicit_selection");
      },
      waitFor: async () => {
        assert.equal(role, "navigation");
        assert.equal(
          options.name,
          mode === "MODERN" ? "Modern perspectives" : "Main navigation",
        );
        calls.push("navigation");
        if (changes.missingNavigation) throw Error("closed missing navigation");
      },
      count: async () => 0,
    }),
    waitForURL: async (url) => {
      assert.equal(url, "http://localhost:13000/today");
      assert.deepEqual(calls, ["explicit_selection"]);
      calls.push("destination");
    },
  };
  return {
    options: {
      page,
      principal: preferencePrincipal,
      tenant: preferenceTenant,
      mode,
      revision: 5,
      session: async () => ({
        user: { id: preferencePrincipal },
        active_tenant: {
          tenant_id: changes.foreignTenant
            ? preferencePrincipal
            : preferenceTenant,
        },
      }),
      presentation: async () =>
        preference({
          choice: changes.changedChoice ? "CLASSIC" : mode,
          effective_mode: changes.changedChoice ? "CLASSIC" : mode,
          modern_available: true,
          revision: 5,
        }),
    },
    calls,
  };
}

test("both real destination modes require explicit selection matching tenant and saved principal choice", async () => {
  for (const mode of ["CLASSIC", "MODERN"]) {
    const fixture = destination(mode);
    assert.deepEqual(
      await verifyBrandPresentationDestination(fixture.options),
      { preserved: true },
    );
    assert.deepEqual(fixture.calls, [
      "explicit_selection",
      "destination",
      "navigation",
    ]);
  }
  for (const changes of [{ foreignTenant: true }, { changedChoice: true }])
    await assert.rejects(
      () =>
        verifyBrandPresentationDestination(
          destination("MODERN", changes).options,
        ),
      failure,
    );
  await assert.rejects(() =>
    verifyBrandPresentationDestination(
      destination("MODERN", { missingNavigation: true }).options,
    ),
  );
});
