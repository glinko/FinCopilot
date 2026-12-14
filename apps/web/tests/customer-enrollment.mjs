// Actual owned-browser admission. No credentials, invitation links or IDs in proof.
import { createHash } from "node:crypto";
import {
  fillCredentialFields,
  validateLifecycleFormAction,
} from "./identity-capture.mjs";
import { validatePublishedBrand } from "./public-brand.mjs";

const ORIGIN = "http://localhost:13000",
  ISSUER = "http://localhost:18080";
const UUID = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const MODES = {
  closed: "closed",
  open: "open_customer",
  invite: "invite_only",
  approval: "approval_required",
};
const PROOF = [
  "closed_denied",
  "open_customer_join",
  "invitation_captured",
  "capture_alone_unenrolled",
  "invitation_prefetch_unconsumed",
  "approval_requires_customer_confirmation",
  "exactly_once_workspace",
  "customer_admin_denied",
  "existing_member_not_rejoined",
  "browser_get_without_origin",
  "financial_isolation",
  "fixture_cleanup",
];
const failure = () =>
  new Error("Owned customer enrollment verification failed");
function check(value) {
  if (!value) throw failure();
}

export function fixtureTenantId(nonce, mode) {
  check(
    typeof nonce === "string" &&
      /^[a-f0-9]{32}$/.test(nonce) &&
      Object.values(MODES).includes(mode),
  );
  const digest = createHash("sha1")
    .update(Buffer.from(nonce, "hex"))
    .update("customer-enrollment/v1/" + mode)
    .digest();
  digest[6] = (digest[6] & 0x0f) | 0x50;
  digest[8] = (digest[8] & 0x3f) | 0x80;
  const text = digest.subarray(0, 16).toString("hex");
  return [
    text.slice(0, 8),
    text.slice(8, 12),
    text.slice(12, 16),
    text.slice(16, 20),
    text.slice(20),
  ].join("-");
}

export function validateEnrollmentFixture(value, runId) {
  check(
    value &&
      !Array.isArray(value) &&
      Object.keys(value).sort().join(",") === "instance_id,run_id,tenants" &&
      UUID.test(runId) &&
      value.run_id === runId,
  );
  check(
    /^[a-f0-9]{32}$/.test(value.instance_id) &&
      Array.isArray(value.tenants) &&
      value.tenants.length === 4,
  );
  const seen = new Set();
  for (const tenant of value.tenants) {
    check(tenant && Object.keys(tenant).sort().join(",") === "id,mode,slug");
    const short = Object.keys(MODES).find(
      (name) => MODES[name] === tenant.mode,
    );
    check(
      short &&
        !seen.has(short) &&
        tenant.id === fixtureTenantId(value.instance_id, tenant.mode),
    );
    check(tenant.slug === `p241-${short}-${value.instance_id.slice(0, 12)}`);
    seen.add(short);
  }
  return value;
}

export function validateEnrollmentCustomer(value) {
  check(
    value &&
      !Array.isArray(value) &&
      Object.keys(value).sort().join(",") ===
        "local_user_id,password,recipient,run_id,subject",
  );
  for (const name of ["run_id", "subject", "local_user_id"])
    check(UUID.test(value[name]));
  check(/^owned-[a-f0-9]{32}@example\.invalid$/.test(value.recipient));
  check(
    typeof value.password === "string" && /^[a-f0-9]{64}$/.test(value.password),
  );
  return value;
}

export function validateInvitationCapture(value) {
  check(
    value &&
      !Array.isArray(value) &&
      Object.keys(value).sort().join(",") ===
        "capture_closed,invitation_token,ok",
  );
  check(
    value.ok === true &&
      value.capture_closed === true &&
      typeof value.invitation_token === "string" &&
      /^[a-f0-9]{64}$/.test(value.invitation_token),
  );
  return value.invitation_token;
}

export function enrollmentEvidence(value) {
  check(
    value &&
      !Array.isArray(value) &&
      Object.keys(value).sort().join(",") === [...PROOF].sort().join(","),
  );
  check(PROOF.every((name) => value[name] === true));
  return {
    passed: true,
    scope: "owned-L1-customer-enrollment",
    ...Object.fromEntries(PROOF.map((name) => [name, true])),
    automatic_financial_grants: 0,
    external_delivery_verified: false,
  };
}

function headers(auth, tenant) {
  check(
    auth &&
      /^[a-f0-9]{64}$/.test(auth.csrf_token) &&
      /^[a-f0-9]{64}$/.test(auth.session_generation),
  );
  return {
    "Content-Type": "application/json",
    "X-CSRF-Token": auth.csrf_token,
    "X-Session-Generation": auth.session_generation,
    ...(tenant ? { "X-Tenant-ID": tenant.id } : {}),
  };
}
export function joinBody(documents, extra = {}) {
  const descriptor = (kind) => {
    const value = documents[kind];
    check(
      value?.kind === kind &&
        value.version === 2 &&
        /^[a-f0-9]{64}$/.test(value.digest),
    );
    return { kind, version: value.version, digest: value.digest };
  };
  return {
    request_id: crypto.randomUUID(),
    expected_revision: 0,
    confirmed: true,
    terms: descriptor("terms"),
    privacy: descriptor("privacy"),
    invitation_token: null,
    ...extra,
  };
}

export async function verifyCustomerEnrollment({
  context,
  api,
  session,
  origin,
  issuer,
  adminAuthenticate,
  customer,
  fixtureControl,
  invitationCapture,
  stage,
}) {
  check(origin === ORIGIN && issuer === ISSUER);
  for (const callback of [
    context,
    api,
    session,
    adminAuthenticate,
    fixtureControl,
    invitationCapture,
    stage,
  ])
    check(typeof callback === "function");
  validateEnrollmentCustomer(customer);
  const contexts = [],
    observations = Object.fromEntries(PROOF.map((name) => [name, false]));
  let operatorAttempted = false,
    originalError,
    fixture,
    adminPage;
  const opened = async () => {
    const value = await context();
    contexts.push(value);
    return value;
  };
  const endpoint = (tenant) =>
    `/api/v1/tenants/${tenant.id}/customer-enrollment`;
  const entry = async (page) => {
    const response = await api(page, "/api/auth/entry");
    check(response.status === 200 && response.data.contact_verified === true);
    return response.data;
  };
  const selected = async (page, tenant) => {
    const auth = await session(page);
    const response = await api(page, "/api/auth/tenant", {
      method: "POST",
      headers: headers(auth),
      body: JSON.stringify({
        tenant_id: tenant?.id ?? null,
        session_generation: auth.session_generation,
      }),
    });
    check(
      response.status === 200 &&
        (response.data.active_tenant?.tenant_id ?? null) ===
          (tenant?.id ?? null),
    );
    return response.data;
  };
  const status = async (page) => {
    const auth = await session(page),
      response = await api(page, "/api/v1/customer-enrollment/status", {
        headers: headers(auth),
      });
    check(response.status === 200);
    return response.data;
  };
  const customerLogin = async (tenant) => {
    const c = await opened(),
      page = await c.newPage();
    await page.goto(origin + `/t/${tenant.slug}/login`);
    const link = page.getByRole("link", {
      name: "Continue with Keycloak",
      exact: true,
    });
    await link.waitFor({ timeout: 15000 });
    check(
      (await link.getAttribute("href")) ===
        `/api/auth/login?tenant=${tenant.slug}`,
    );
    await link.click();
    const form = page.locator("#kc-form-login");
    await form.waitFor({ timeout: 15000 });
    validateLifecycleFormAction(
      await form.getAttribute("action"),
      "authenticate",
    );
    await fillCredentialFields(page, {
      username: customer.recipient,
      password: customer.password,
    });
    await page.locator("#kc-login").click();
    await page.waitForURL(origin + `/t/${tenant.slug}/continue`, {
      timeout: 15000,
    });
    const auth = await session(page),
      bound = await entry(page);
    check(
      auth.user.id === customer.local_user_id &&
        auth.active_tenant === null &&
        bound.tenant === null &&
        bound.brand.slug === tenant.slug,
    );
    check(bound.brand.enrollment_mode === tenant.mode);
    return page;
  };
  const responseFor = (page, path) =>
    page.waitForResponse(
      (response) => {
        const url = new URL(response.url());
        return (
          url.origin === origin &&
          url.pathname === path &&
          response.request().method() === "POST"
        );
      },
      { timeout: 15000 },
    );
  const confirmJoin = async (page, tenant, button = "Join organization") => {
    const confirmation = page.getByRole("checkbox", {
      name: "I confirm these terms and privacy notice, and want to join this organization.",
      exact: true,
    });
    await confirmation.waitFor({ timeout: 15000 });
    await confirmation.check();
    const pending = responseFor(page, "/api/v1/customer-enrollment/join");
    await page.getByRole("button", { name: button, exact: true }).click();
    const response = await pending;
    check(response.status() === 200);
    const result = await response.json();
    check(
      result.tenant_id === tenant.id &&
        ["pending", "completed"].includes(result.state),
    );
    return { result, request: response.request().postDataJSON() };
  };
  const finish = async (page, tenant, submitted) => {
    check(
      submitted.result.state === "completed" &&
        UUID.test(submitted.result.workspace_id),
    );
    const auth = await session(page);
    check(auth.active_tenant === null);
    const replay = await api(page, "/api/v1/customer-enrollment/join", {
      method: "POST",
      headers: headers(auth),
      body: JSON.stringify(submitted.request),
    });
    check(
      replay.status === 200 &&
        JSON.stringify(replay.data) === JSON.stringify(submitted.result),
    );
    const button = page.getByRole("button", {
      name: "Continue to Today",
      exact: true,
    });
    await button.waitFor({ timeout: 15000 });
    await button.click();
    await page.waitForURL(origin + "/today", { timeout: 15000 });
    const current = await session(page);
    check(current.active_tenant?.tenant_id === tenant.id);
    const spaces = await api(page, "/api/v1/workspaces", {
      headers: headers(current, tenant),
    });
    check(
      spaces.status === 200 &&
        spaces.data.items.length === 1 &&
        spaces.data.items[0].id === submitted.result.workspace_id &&
        spaces.data.items[0].role === "Owner",
    );
    const accounts = await api(
      page,
      "/api/v1/accounts?workspace_id=" + submitted.result.workspace_id,
      { headers: headers(current, tenant) },
    );
    check(
      accounts.status === 200 &&
        Array.isArray(accounts.data) &&
        accounts.data.length === 0,
    );
    check(
      (
        await api(page, endpoint(tenant) + "/requests", {
          headers: headers(current, tenant),
        })
      ).status === 404,
    );
    observations.customer_admin_denied = true;
    return submitted.result.workspace_id;
  };
  try {
    stage("customer enrollment owned fixture begin");
    const adminContext = await opened();
    adminPage = await adminContext.newPage();
    await adminAuthenticate(adminPage);
    check((await session(adminPage)).active_tenant === null);
    operatorAttempted = true;
    fixture = validateEnrollmentFixture(
      await fixtureControl("begin"),
      customer.run_id,
    );
    const tenant = Object.fromEntries(
      fixture.tenants.map((value) => [value.mode, value]),
    );
    for (const item of fixture.tenants) {
      const auth = await session(adminPage),
        path = `/api/v1/platform-management/tenants/${item.id}/brand-publications`;
      const current = await api(adminPage, path + "/current", {
        headers: headers(auth),
      });
      check(current.status === 200 && current.data === null);
      const payload = {
        display_name: "Synthetic customer enrollment",
        logo_asset: "orbit",
        logo_revision: 1,
        accent_color: "#245cbd",
        canvas_color: "#f6f8fb",
        text_color: "#16283f",
        terms_path: "/terms",
        privacy_path: "/privacy",
        support_path: "/support",
        enrollment_mode: item.mode,
        allowed_methods: ["username_password"],
      };
      const published = await api(adminPage, path, {
        method: "POST",
        headers: headers(auth),
        body: JSON.stringify({
          expected_revision: 0,
          request_id: crypto.randomUUID(),
          published: true,
          payload,
        }),
      });
      check(published.status === 200);
      const publicView = await api(
        adminPage,
        "/api/v1/public/tenants/" + item.slug,
      );
      check(publicView.status === 200);
      validatePublishedBrand(publicView.data, item.slug);
    }
    const docs = await api(adminPage, "/api/v1/customer-enrollment/documents");
    check(docs.status === 200);
    stage("customer enrollment closed actual customer denied");
    const closed = await customerLogin(tenant.closed);
    check((await status(closed)) === null);
    const denied = await api(closed, "/api/v1/customer-enrollment/join", {
      method: "POST",
      headers: headers(await session(closed)),
      body: JSON.stringify(joinBody(docs.data)),
    });
    check(denied.status === 404 && (await status(closed)) === null);
    observations.closed_denied = true;

    stage("customer enrollment open explicit verified join");
    const open = await customerLogin(tenant.open_customer);
    check((await status(open)) === null);
    for (const role of ["tenant_admin", "Accountant"]) {
      const forged = await api(open, "/api/v1/customer-enrollment/join", {
        method: "POST",
        headers: headers(await session(open)),
        body: JSON.stringify({ ...joinBody(docs.data), role }),
      });
      check(forged.status === 422 && (await status(open)) === null);
    }
    const openSpace = await finish(
      open,
      tenant.open_customer,
      await confirmJoin(open, tenant.open_customer),
    );
    observations.open_customer_join = true;

    stage("customer enrollment actual invite capture and prefetch");
    const invite = await customerLogin(tenant.invite_only);
    check((await status(invite)) === null);
    await invite
      .getByText(
        /Reopen your invitation’s original link in this signed-in browser/,
      )
      .waitFor({ timeout: 15000 });
    await selected(adminPage, tenant.invite_only);
    const requestsPath = endpoint(tenant.invite_only) + "/requests";
    const observedGet = adminPage.waitForRequest(
      (request) => {
        const url = new URL(request.url());
        return (
          url.origin === origin &&
          url.pathname === requestsPath &&
          request.method() === "GET"
        );
      },
      { timeout: 15000 },
    );
    const adminAuth = await session(adminPage);
    const list = await api(adminPage, requestsPath, {
      headers: headers(adminAuth, tenant.invite_only),
    });
    check(
      list.status === 200 && (await observedGet).headers().origin === undefined,
    );
    const noGeneration = headers(adminAuth, tenant.invite_only);
    delete noGeneration["X-Session-Generation"];
    check(
      (await api(adminPage, requestsPath, { headers: noGeneration })).status ===
        404,
    );
    observations.browser_get_without_origin = true;
    await adminPage.goto(origin + "/settings/organization");
    const recipient = adminPage.getByRole("textbox", {
      name: "Recipient email address",
      exact: true,
    });
    await recipient.waitFor({ timeout: 15000 });
    await recipient.fill(customer.recipient);
    await adminPage
      .getByRole("checkbox", {
        name: "I confirm this customer-only invitation.",
        exact: true,
      })
      .check();
    const invitationResponse = responseFor(
      adminPage,
      endpoint(tenant.invite_only) + "/invitations",
    );
    await adminPage
      .getByRole("button", { name: "Create invitation", exact: true })
      .click();
    const receipt = await invitationResponse;
    check(receipt.status() === 200);
    const metadata = await receipt.json();
    check(
      Object.keys(metadata).sort().join(",") ===
        "delivery_state,expires_at,invitation_id,revision,state" &&
        UUID.test(metadata.invitation_id) &&
        metadata.state === "pending",
    );
    // Let the UI's own access revalidation finish before the dedicated helper
    // briefly locks this actual BFF session for private capture custody.
    await adminPage
      .getByText(
        "Invitation recorded. Its receipt does not confirm external delivery.",
        { exact: true },
      )
      .waitFor({ timeout: 15000 });
    const token = validateInvitationCapture(
      await invitationCapture({
        adminPage,
        customerPage: invite,
        invitation_id: metadata.invitation_id,
        tenant_id: tenant.invite_only.id,
        customer,
      }),
    );
    check((await status(invite)) === null);
    observations.invitation_captured =
      observations.capture_alone_unenrolled = true;
    await invite.goto(
      origin + `/join/${tenant.invite_only.slug}#invitation=${token}`,
    );
    await invite.waitForFunction(() => !location.hash, undefined, {
      timeout: 15000,
    });
    check((await status(invite)) === null);
    observations.invitation_prefetch_unconsumed = true;
    await finish(
      invite,
      tenant.invite_only,
      await confirmJoin(invite, tenant.invite_only),
    );
    const inviteSession = await session(invite);
    check(
      (
        await api(invite, "/api/v1/accounts?workspace_id=" + openSpace, {
          headers: headers(inviteSession, tenant.invite_only),
        })
      ).status === 404,
    );

    stage("customer enrollment actual approval and customer confirmation");
    const approval = await customerLogin(tenant.approval_required);
    const pending = await confirmJoin(
      approval,
      tenant.approval_required,
      "Request to join",
    );
    check(
      pending.result.state === "pending" &&
        (await entry(approval)).tenant === null,
    );
    await selected(adminPage, tenant.approval_required);
    await adminPage.goto(origin + "/settings/organization");
    const approve = adminPage.getByRole("button", {
      name: "Approve request for " + customer.local_user_id,
      exact: true,
    });
    await approve.waitFor({ timeout: 15000 });
    await approve.click();
    await adminPage
      .getByRole("checkbox", {
        name: "I confirm this enrollment action.",
        exact: true,
      })
      .check();
    const approvedResponse = responseFor(
      adminPage,
      endpoint(tenant.approval_required) +
        "/requests/" +
        customer.local_user_id,
    );
    await adminPage
      .getByRole("button", { name: "Approve request", exact: true })
      .click();
    const approved = await approvedResponse;
    check(
      approved.status() === 200 && (await approved.json()).state === "approved",
    );
    check(
      (await entry(approval)).tenant === null &&
        (await session(approval)).active_tenant === null,
    );
    await approval
      .getByRole("button", { name: "Refresh access", exact: true })
      .click();
    await finish(
      approval,
      tenant.approval_required,
      await confirmJoin(approval, tenant.approval_required),
    );
    observations.approval_requires_customer_confirmation = true;

    stage("customer enrollment existing administrator is not rejoined");
    await selected(adminPage, null);
    await adminPage.goto(
      origin + `/api/auth/login?tenant=${tenant.open_customer.slug}`,
    );
    await adminPage.waitForURL(
      origin + `/t/${tenant.open_customer.slug}/continue`,
      { timeout: 15000 },
    );
    const existing = await api(adminPage, "/api/auth/entry");
    check(
      existing.status === 200 &&
        existing.data.tenant?.tenant_id === tenant.open_customer.id &&
        existing.data.tenant.role === undefined,
    );
    check(
      (await adminPage
        .getByRole("button", { name: "Join organization", exact: true })
        .count()) === 0,
    );
    const repeat = await api(adminPage, "/api/v1/customer-enrollment/join", {
      method: "POST",
      headers: headers(await session(adminPage)),
      body: JSON.stringify(joinBody(docs.data)),
    });
    check(repeat.status === 404);
    await selected(adminPage, tenant.open_customer);
    check(
      (
        await api(adminPage, "/api/v1/accounts?workspace_id=" + openSpace, {
          headers: headers(await session(adminPage), tenant.open_customer),
        })
      ).status === 404,
    );
    observations.existing_member_not_rejoined =
      observations.financial_isolation =
      observations.exactly_once_workspace =
        true;
  } catch (error) {
    originalError = error;
  } finally {
    for (const value of contexts.reverse()) {
      try {
        await value.close();
      } catch {
        if (!originalError) originalError = failure();
      }
    }
    if (operatorAttempted) {
      try {
        stage("customer enrollment exact owned fixture cleanup");
        const cleaned = await fixtureControl("end");
        check(
          cleaned &&
            Object.keys(cleaned).sort().join(",") ===
              "cleaned,custody_closed,customer_memberships,ok" &&
            cleaned.ok === true &&
            cleaned.cleaned === true &&
            cleaned.custody_closed === true &&
            cleaned.customer_memberships === 0,
        );
        observations.fixture_cleanup = true;
      } catch {
        if (!originalError) originalError = failure();
      }
    }
  }
  if (originalError) throw failure();
  return enrollmentEvidence(observations);
}
