// Actual published-entry/BFF checks. Credentials and callback URLs stay in memory.
const fields = [
  "slug",
  "revision",
  "policy_revision",
  "display_name",
  "logo_asset",
  "logo_revision",
  "accent_color",
  "canvas_color",
  "text_color",
  "terms_path",
  "privacy_path",
  "support_path",
  "enrollment_mode",
  "methods",
];
const states = {
  username_password: "verified",
  email_password: "compatibility_unverified",
  phone: "not_configured",
  google: "not_configured",
  apple: "not_configured",
  facebook: "not_configured",
};
const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
function check(value) {
  if (!value) throw new Error("Public brand verification failed");
}
export function validatePublishedBrand(value, slug) {
  check(value && typeof value === "object" && !Array.isArray(value));
  check(Object.keys(value).sort().join(",") === [...fields].sort().join(","));
  check(
    typeof slug === "string" &&
      /^[a-z][a-z0-9-]{0,62}$/.test(slug) &&
      value.slug === slug,
  );
  check(
    Number.isSafeInteger(value.revision) &&
      value.revision > 0 &&
      value.policy_revision === value.revision,
  );
  check(
    typeof value.display_name === "string" &&
      value.display_name.length > 0 &&
      value.display_name.length <= 100 &&
      !/[<>\p{C}]/u.test(value.display_name),
  );
  check(value.logo_asset === "orbit" && value.logo_revision === 1);
  for (const key of ["accent_color", "canvas_color", "text_color"])
    check(/^#[0-9a-fA-F]{6}$/.test(value[key]));
  for (const key of ["terms", "privacy", "support"])
    check(value[key + "_path"] === "/" + key);
  check(
    ["closed", "invite_only", "approval_required", "open_customer"].includes(
      value.enrollment_mode,
    ),
  );
  check(
    Array.isArray(value.methods) &&
      value.methods.length > 0 &&
      value.methods.length <= 6,
  );
  const seen = new Set();
  for (const method of value.methods) {
    check(
      method && Object.keys(method).sort().join(",") === "level,method,state",
    );
    check(Object.hasOwn(states, method.method) && !seen.has(method.method));
    check(method.level === "L1" && method.state === states[method.method]);
    seen.add(method.method);
  }
  return value;
}
export function publicBrandOperatorCommand(phase) {
  check(
    typeof phase === "string" &&
      ["enroll", "suspend_second", "restore_second", "restore"].includes(phase),
  );
  return { op: "public_brand", phase };
}
export function validatePublicEntryLocation(value, origin, slug, state) {
  check(
    origin === "http://localhost:13000" &&
      ["login", "register", "verify", "reset", "error", "continue"].includes(
        state,
      ),
  );
  check(typeof slug === "string" && /^[a-z][a-z0-9-]{0,62}$/.test(slug));
  let target;
  try {
    target = new URL(value);
  } catch {
    check(false);
  }
  check(
    target.origin === origin &&
      target.pathname === `/t/${slug}/${state}` &&
      !target.search &&
      !target.hash &&
      !target.username &&
      !target.password,
  );
  return true;
}
export function validateUnavailableBrand(value) {
  check(value && Object.keys(value).join(",") === "error");
  const error = value.error;
  check(
    error && Object.keys(error).sort().join(",") === "code,message,request_id",
  );
  check(
    error.code === "not_found" &&
      error.message === "Resource was not found." &&
      uuid.test(error.request_id),
  );
  return true;
}

export function publicBrandGuardStage(guard, status) {
  check(["origin", "csrf", "generation"].includes(guard));
  check(
    status === "request" ||
      status === "transport_unavailable" ||
      (Number.isInteger(status) && status >= 100 && status <= 599),
  );
  return `P2-40 publication ${guard} guard ${typeof status === "number" ? "HTTP" + status : status}`;
}

export function validateBrandPresentation(
  value,
  principal,
  choice = undefined,
) {
  check(value && uuid.test(principal) && value.principal_id === principal);
  check(
    [null, "CLASSIC", "MODERN"].includes(value.choice) &&
      ["CLASSIC", "MODERN"].includes(value.default_mode),
  );
  check(
    Number.isSafeInteger(value.revision) &&
      value.revision >= 0 &&
      value.revision <= 2147483646 &&
      typeof value.modern_available === "boolean",
  );
  const requested = value.choice ?? value.default_mode;
  const fallback = requested === "MODERN" && !value.modern_available;
  check(
    value.effective_mode === (fallback ? "CLASSIC" : requested) &&
      value.fallback_reason === (fallback ? "modern_unavailable" : null),
  );
  if (choice !== undefined) check(value.choice === choice);
  return value;
}

export async function setBrandPresentation({
  api,
  page,
  session,
  principal,
  choice,
}) {
  check([null, "CLASSIC", "MODERN"].includes(choice));
  const current = await api(page, "/api/v1/users/me/presentation");
  check(current.status === 200);
  const before = validateBrandPresentation(current.data, principal);
  const auth = await session(page);
  check(auth.user.id === principal);
  const changed = await api(page, "/api/v1/users/me/presentation", {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      "X-CSRF-Token": auth.csrf_token,
      "X-Preference-Principal": principal,
    },
    body: JSON.stringify({ choice, expected_revision: before.revision }),
  });
  check(changed.status === 200);
  const result = validateBrandPresentation(changed.data, principal, choice);
  check(result.revision === before.revision + 1);
  return result;
}

export async function verifyBrandPresentationDestination({
  page,
  session,
  presentation,
  principal,
  tenant,
  mode,
  revision,
}) {
  check(["CLASSIC", "MODERN"].includes(mode) && uuid.test(tenant));
  await page
    .getByRole("button", { name: "Continue to Today", exact: true })
    .click();
  await page.waitForURL("http://localhost:13000/today", { timeout: 15000 });
  const destination = await session(page);
  check(
    destination.user.id === principal &&
      destination.active_tenant?.tenant_id === tenant,
  );
  const saved = validateBrandPresentation(
    await presentation(page),
    principal,
    mode,
  );
  check(saved.revision === revision && saved.effective_mode === mode);
  if (mode === "MODERN")
    await page
      .getByRole("navigation", { name: "Modern perspectives", exact: true })
      .waitFor();
  else {
    await page
      .getByRole("navigation", { name: "Main navigation", exact: true })
      .waitFor();
    check(
      (await page
        .getByRole("navigation", { name: "Modern perspectives", exact: true })
        .count()) === 0,
    );
  }
  return { preserved: true };
}

export async function verifyPublicBrand({
  page,
  origin,
  api,
  session,
  control,
  context,
  authenticate,
  tenants,
  stage,
  screenshot,
}) {
  check(origin === "http://localhost:13000");
  check(
    Array.isArray(tenants) &&
      tenants.length === 2 &&
      new Set(tenants.map((t) => t.id)).size === 2,
  );
  check(
    tenants[0].slug === "fincopilot" && tenants[1].slug === "harbor-review",
  );
  check(tenants.every((t) => typeof t.id === "string" && uuid.test(t.id)));
  for (const callback of [api, session, control, context, authenticate, stage])
    check(typeof callback === "function");
  check(screenshot === undefined || typeof screenshot === "function");
  const operator = (phase) => {
    const command = publicBrandOperatorCommand(phase);
    return control(command.op, { phase: command.phase });
  };
  const endpoint = (tenant) =>
    `/api/v1/platform-management/tenants/${tenant.id}/brand-publications`;
  const current = async (tenant) => {
    const auth = await session(page);
    const response = await api(page, endpoint(tenant) + "/current", {
      headers: { "X-Session-Generation": auth.session_generation },
    });
    check(response.status === 200);
    return response.data;
  };
  const publish = async (tenant, payload, published = true) => {
    const previous = await current(tenant),
      auth = await session(page);
    const response = await api(page, endpoint(tenant), {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRF-Token": auth.csrf_token,
        "X-Session-Generation": auth.session_generation,
      },
      body: JSON.stringify({
        expected_revision: previous?.revision ?? 0,
        request_id: crypto.randomUUID(),
        published,
        payload,
      }),
    });
    check(
      response.status === 200 &&
        response.data?.tenant_id === tenant.id &&
        response.data.revision === (previous?.revision ?? 0) + 1,
    );
    return response.data;
  };
  const payloads = tenants.map((_tenant, index) => ({
    display_name: index
      ? "Published Synthetic Orchard"
      : "Published Synthetic Harbor",
    logo_asset: "orbit",
    logo_revision: 1,
    accent_color: index ? "#14532d" : "#245cbd",
    canvas_color: "#f6f8fb",
    text_color: "#16283f",
    terms_path: "/terms",
    privacy_path: "/privacy",
    support_path: "/support",
    enrollment_mode: "invite_only",
    allowed_methods: ["username_password", "email_password", "google"],
  }));
  const opened = [],
    prior = [];
  const baseline = await session(page);
  check(baseline.active_tenant === null);
  const inventory = await api(page, "/api/v1/tenants");
  check(inventory.status === 200);
  const membershipState = (items) =>
    items
      .map(({ id, role, membership_version }) => ({
        id,
        role,
        membership_version,
      }))
      .sort((a, b) => a.id.localeCompare(b.id));
  const memberships = membershipState(inventory.data.items);
  let primaryError,
    operatorAttempted = false,
    completed = false,
    automaticJoins = 0,
    priorPresentation = null,
    presentationChanged = false,
    availabilityChanged = false,
    savedPresentationPreserved = false;
  const presentation = async (target = page) => {
    const response = await api(target, "/api/v1/users/me/presentation");
    check(response.status === 200);
    return validateBrandPresentation(response.data, baseline.user.id);
  };
  const anonymous = async () => {
    const c = await context();
    opened.push(c);
    return c;
  };
  const publicApi = async (c, slug) => {
    const response = await c.request.get(
      origin + "/api/v1/public/tenants/" + slug,
    );
    let data = null;
    try {
      data = await response.json();
    } catch {
      /* Never echo response bodies. */
    }
    return { status: response.status(), data };
  };
  const unavailable = async (c, slug) => {
    const response = await publicApi(c, slug);
    check(response.status === 404);
    validateUnavailableBrand(response.data);
    const p = await c.newPage();
    await p.goto(origin + `/t/${slug}/login`);
    await p
      .getByRole("heading", {
        name: "Organization entry unavailable",
        exact: true,
      })
      .waitFor();
    check(
      (await p
        .getByRole("link", { name: "Continue with Keycloak", exact: true })
        .count()) === 0,
    );
    await p.close();
  };
  try {
    stage("P2-40 explicit scoped publication fixture enrollment");
    operatorAttempted = true;
    operator("enroll");
    for (const tenant of tenants) prior.push(await current(tenant));
    stage("P2-40 actual publication Origin CSRF and generation rejection");
    const auth = await session(page);
    const headers = {
      Origin: origin,
      "X-CSRF-Token": auth.csrf_token,
      "X-Session-Generation": auth.session_generation,
    };
    const body = {
      expected_revision: prior[0]?.revision ?? 0,
      request_id: crypto.randomUUID(),
      published: true,
      payload: payloads[0],
    };
    const different = (value) =>
      (value[0] === "0" ? "1" : "0") + value.slice(1);
    for (const [guard, changed, expected] of [
      ["origin", { Origin: "https://foreign.invalid" }, 403],
      ["csrf", { "X-CSRF-Token": different(auth.csrf_token) }, 403],
      [
        "generation",
        { "X-Session-Generation": different(auth.session_generation) },
        409,
      ],
    ]) {
      stage(publicBrandGuardStage(guard, "request"));
      let response;
      try {
        response = await page
          .context()
          .request.post(origin + endpoint(tenants[0]), {
            headers: { ...headers, ...changed },
            data: body,
          });
      } catch {
        stage(publicBrandGuardStage(guard, "transport_unavailable"));
        throw new Error("Public brand verification failed");
      }
      const status = response.status();
      stage(publicBrandGuardStage(guard, status));
      check(status === expected);
    }
    stage("P2-40 publication guards unchanged head");
    check(
      JSON.stringify(await current(tenants[0])) === JSON.stringify(prior[0]),
    );
    for (let index = 0; index < 2; index++)
      await publish(tenants[index], payloads[index]);
    const anon = await anonymous();
    check(
      (await anon.request.get(origin + "/api/auth/session")).status() === 401,
    );
    stage(
      "P2-40 two actual anonymous published entries and safe method descriptors",
    );
    for (let index = 0; index < 2; index++) {
      const tenant = tenants[index],
        response = await publicApi(anon, tenant.slug);
      check(response.status === 200);
      const value = validatePublishedBrand(response.data, tenant.slug);
      check(
        value.display_name === payloads[index].display_name &&
          value.accent_color === payloads[index].accent_color,
      );
      check(
        value.methods.map((item) => item.state).join(",") ===
          "verified,compatibility_unverified,not_configured",
      );
      const p = await anon.newPage();
      await p.goto(origin + `/t/${tenant.slug}/login`);
      await p.getByRole("heading", { name: "Sign in", exact: true }).waitFor();
      await p
        .getByRole("link", { name: value.display_name, exact: true })
        .waitFor();
      check(
        (await p
          .getByRole("link", { name: "Continue with Keycloak", exact: true })
          .getAttribute("href")) === `/api/auth/login?tenant=${tenant.slug}`,
      );
      for (const [name, path] of [
        ["Terms", value.terms_path],
        ["Privacy", value.privacy_path],
        ["Help", value.support_path],
      ])
        check(
          (await p
            .getByRole("link", { name, exact: true })
            .getAttribute("href")) === path,
        );
      for (const width of [320, 390, 768, 1440]) {
        await p.setViewportSize({ width, height: 950 });
        check(
          await p.evaluate(
            () => document.documentElement.scrollWidth <= innerWidth + 1,
          ),
        );
        if (screenshot && width === 390)
          await screenshot(
            p.locator(".branded-entry"),
            index ? "public-brand-second-390" : "public-brand-first-390",
          );
      }
      await p
        .getByRole("link", { name: "Skip to content", exact: true })
        .focus();
      await p.keyboard.press("Enter");
      check(await p.evaluate(() => document.activeElement?.id === "main"));
      await p.close();
    }
    stage(
      "P2-40 unknown suspended and unpublished entries reveal no private projection",
    );
    await unavailable(anon, "p240-missing-entry");
    operator("suspend_second");
    await unavailable(anon, tenants[1].slug);
    operator("restore_second");
    await publish(tenants[1], payloads[1], false);
    await unavailable(anon, tenants[1].slug);
    priorPresentation = await presentation();
    if (!priorPresentation.modern_available) {
      availabilityChanged = true;
      control("presentation_available", { enabled: true });
      check((await presentation()).modern_available === true);
    }
    for (const mode of ["CLASSIC", "MODERN"]) {
      stage("P2-40 saved global " + mode + " before branded authentication");
      presentationChanged = true;
      const savedMode = await setBrandPresentation({
        api,
        page,
        session,
        principal: baseline.user.id,
        choice: mode,
      });
      check(savedMode.effective_mode === mode);
      stage(
        "P2-40 changed publication rejects a genuine pending issuer callback",
      );
      const stale = await anonymous(),
        stalePage = await stale.newPage();
      await stalePage.goto(
        origin + `/api/auth/login?tenant=${tenants[0].slug}`,
      );
      check(new URL(stalePage.url()).origin === "http://localhost:18080");
      await stalePage.locator("#username").waitFor();
      await publish(tenants[0], { ...payloads[0], enrollment_mode: "closed" });
      const rejectedCallback = stalePage
        .waitForResponse(
          (response) =>
            new URL(response.url()).origin === origin &&
            new URL(response.url()).pathname === "/api/auth/callback",
        )
        .catch(() => null);
      await authenticate(stalePage);
      await stalePage.waitForURL(origin + `/t/${tenants[0].slug}/error`, {
        timeout: 15000,
      });
      const rejected = await rejectedCallback;
      check(
        rejected !== null &&
          rejected.status() === 303 &&
          (await rejected.allHeaders()).location ===
            origin + `/t/${tenants[0].slug}/error`,
      );
      validatePublicEntryLocation(
        stalePage.url(),
        origin,
        tenants[0].slug,
        "error",
      );
      await stalePage
        .getByRole("heading", { name: "Start sign-in again", exact: true })
        .waitFor();
      check((await stalePage.getByRole("main").count()) === 1);
      await stalePage
        .getByRole("status")
        .filter({ hasText: "Your sign-in attempt could not be completed" })
        .waitFor();
      check(
        (await stalePage
          .getByRole("link", { name: "Sign in", exact: true })
          .getAttribute("href")) === `/t/${tenants[0].slug}/login`,
      );
      await stalePage
        .getByRole("link", { name: "Skip to content", exact: true })
        .focus();
      await stalePage.keyboard.press("Enter");
      check(
        await stalePage.evaluate(() => document.activeElement?.id === "main"),
      );
      const afterError = await presentation();
      check(
        afterError.choice === mode &&
          afterError.revision === savedMode.revision,
      );
      check((await api(stalePage, "/api/auth/session")).status === 401);
      check(
        !(await stale.cookies(origin)).some((cookie) =>
          ["fc_session", "fc_login"].includes(cookie.name),
        ),
      );
      stage(
        "P2-40 closed registration keeps normal existing login without automatic enrollment",
      );
      const denied = await anon.request.get(
        origin + `/api/auth/login?tenant=${tenants[0].slug}&mode=register`,
        { maxRedirects: 0 },
      );
      check(denied.status() === 404);
      const closed = await anon.newPage();
      await closed.goto(origin + `/t/${tenants[0].slug}/register`);
      await closed
        .getByRole("heading", { name: "Registration is closed", exact: true })
        .waitFor();
      check(
        (await closed
          .getByRole("link", {
            name: "Create account with Keycloak",
            exact: true,
          })
          .count()) === 0,
      );
      await closed.close();
      const existing = await anonymous(),
        existingPage = await existing.newPage();
      existing.on("request", (request) => {
        if (
          new URL(request.url()).origin === origin &&
          new URL(request.url()).pathname ===
            "/api/v1/customer-enrollment/join" &&
          request.method() === "POST"
        )
          automaticJoins++;
      });
      await existingPage.goto(
        origin + `/api/auth/login?tenant=${tenants[0].slug}`,
      );
      await existingPage.locator("#username").waitFor();
      await authenticate(existingPage);
      await existingPage.waitForURL(origin + `/t/${tenants[0].slug}/continue`, {
        timeout: 15000,
      });
      validatePublicEntryLocation(
        existingPage.url(),
        origin,
        tenants[0].slug,
        "continue",
      );
      const signed = await session(existingPage);
      check(
        signed.user.id === baseline.user.id && signed.active_tenant === null,
      );
      const entry = await api(existingPage, "/api/auth/entry");
      check(
        entry.status === 200 && entry.data.tenant?.tenant_id === tenants[0].id,
      );
      validatePublishedBrand(entry.data.brand, tenants[0].slug);
      const atContinue = await presentation(existingPage);
      check(
        atContinue.choice === mode &&
          atContinue.revision === savedMode.revision &&
          atContinue.effective_mode === mode,
      );
      check((await existingPage.getByRole("main").count()) === 1);
      await existingPage
        .getByRole("heading", {
          name: entry.data.brand.display_name,
          exact: true,
        })
        .waitFor();
      const after = await api(existingPage, "/api/v1/tenants");
      check(
        after.status === 200 &&
          JSON.stringify(membershipState(after.data.items)) ===
            JSON.stringify(memberships),
      );
      check(
        (await api(existingPage, "/api/v1/workspaces")).status === 404 &&
          automaticJoins === 0,
      );
      stage("P2-40 explicit branded destination preserves saved " + mode);
      await verifyBrandPresentationDestination({
        page: existingPage,
        session,
        presentation,
        principal: baseline.user.id,
        tenant: tenants[0].id,
        mode,
        revision: savedMode.revision,
      });
      await stale.close();
      await existing.close();
    }
    savedPresentationPreserved = true;
    completed = true;
  } catch (error) {
    primaryError = error;
  }
  let cleanup = true;
  if (priorPresentation !== null) {
    try {
      if (
        presentationChanged &&
        (await presentation()).choice !== priorPresentation.choice
      )
        await setBrandPresentation({
          api,
          page,
          session,
          principal: baseline.user.id,
          choice: priorPresentation.choice,
        });
    } catch {
      cleanup = false;
    }
    try {
      if (availabilityChanged)
        control("presentation_available", {
          enabled: priorPresentation.modern_available,
        });
      const restored = await presentation();
      check(
        restored.choice === priorPresentation.choice &&
          restored.modern_available === priorPresentation.modern_available,
      );
    } catch {
      cleanup = false;
    }
  }
  if (operatorAttempted) {
    try {
      operator("restore_second");
    } catch {
      cleanup = false;
    }
    for (let index = 0; index < prior.length; index++) {
      try {
        const latest = await current(tenants[index]);
        if (latest)
          await publish(
            tenants[index],
            prior[index]?.payload ?? latest.payload,
            prior[index]?.published ?? false,
          );
      } catch {
        cleanup = false;
      }
    }
    try {
      operator("restore");
    } catch {
      cleanup = false;
    }
  }
  for (const c of opened) {
    try {
      await c.close();
    } catch {
      cleanup = false;
    }
  }
  if (!cleanup) stage("P2-40 fixture restoration could not be confirmed");
  if (primaryError) throw primaryError;
  check(completed && cleanup && savedPresentationPreserved);
  return {
    passed: true,
    two_public_brands: true,
    public_projection_safe: true,
    write_guards: true,
    closed_registration_existing_login: true,
    unavailable_entries: true,
    stale_callback_rejected: true,
    membership_inventory_unchanged: true,
    no_automatic_join_request: true,
    saved_presentation_preserved: true,
    cleanup_verified: true,
  };
}
