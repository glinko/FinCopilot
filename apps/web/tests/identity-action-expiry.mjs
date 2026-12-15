// Separate isolated issuer probe. Decoding can only reject an action.
// The issuer still performs all signature, expiry and mutation decisions.
import {
  validateVerificationUrl,
  waitLifecycleVerification,
} from "./identity-capture.mjs";
import {
  nativeRevocationLogin,
  prepareNativeForgotPassword,
} from "./credential-revocation.mjs";
import {
  openNativeContactForm,
  submitNativeContactAction,
  validateContactIdentity,
} from "./contact-revocation.mjs";

function check(value) {
  if (!value) throw new Error("Owned action evidence unavailable");
}

export function matchesAction(link, purpose) {
  try {
    const token = new URL(validateVerificationUrl(link)).searchParams.get(
      "key",
    );
    const parts = token.split(".");
    if (parts.length !== 3 || !parts.every((p) => /^[A-Za-z0-9_-]+$/.test(p)))
      return false;
    const claims = JSON.parse(
      Buffer.from(parts[1], "base64url").toString("utf8"),
    );
    return (
      ["reset-credentials", "update-email"].includes(purpose) &&
      claims.typ === purpose
    );
  } catch {
    return false;
  }
}

export async function verifyActionExpiry({
  makeContext,
  api,
  origin,
  issuer,
  actor,
  replacement,
  password,
  local,
  subject,
  rpc,
  stage,
  state,
  waitLink,
}) {
  const login = () =>
    nativeRevocationLogin({
      makeContext,
      api,
      origin,
      issuer,
      username: actor.recipient,
      password,
      expectedIdentity: local,
      stage,
      label: "first_old",
    });
  const original = await login();
  const unchanged = () => {
    const value = state();
    check(
      value.subject === subject &&
        value.local_user_id === local &&
        value.memberships === 0 &&
        value.email_verified === true,
    );
    validateContactIdentity(
      rpc("contact_identity", {
        actor_handle: actor.actor_handle,
        cookie: original.cookie,
        recipient_handle: actor.actor_handle,
      }),
    );
  };
  const reject = async (link, expected, wrong) => {
    const reset = expected === "reset-credentials";
    stage(reset ? "expiry reset purpose" : "expiry contact purpose");
    check(matchesAction(link, expected) && !matchesAction(link, wrong));
    await original.page.waitForTimeout(12000);
    stage(
      reset
        ? "expiry reset issuer rejection"
        : "expiry contact issuer rejection",
    );
    const browser = await makeContext(),
      page = await browser.newPage();
    await page.goto(link);
    check(
      new URL(page.url()).origin === issuer &&
        /expired|stale|no longer valid/i.test(
          await page.locator("body").innerText(),
        ),
    );
    check(
      (await page
        .locator("#kc-passwd-update-form, #kc-update-email-form")
        .count()) === 0,
    );
    check(
      (
        await browser.request.get(origin + "/api/auth/session", {
          maxRedirects: 0,
        })
      ).status() === 401,
    );
    unchanged();
  };
  rpc("advance", {
    actor_handle: actor.actor_handle,
    purpose: "password_recovery",
  });
  try {
    check(rpc("profile", { mode: "expiry" }).ttl_seconds === 10);
    const { recovery } = await prepareNativeForgotPassword({
      ...original,
      origin,
      issuer,
      recipient: actor.recipient,
      stage,
      waitLink,
    });
    await reject(recovery, "reset-credentials", "update-email");
    const next = await login();
    rpc("register", {
      actor_handle: replacement.actor_handle,
      purpose: "contact_change",
    });
    await openNativeContactForm(next, { origin, stage, actor, password });
    stage("expiry submit contact");
    await submitNativeContactAction(next.page, replacement.recipient);
    const link = await waitLifecycleVerification({
      page: next.page,
      rpc,
      actor: replacement,
      issuer,
      stage,
    });
    await reject(link, "update-email", "reset-credentials");
  } finally {
    check(rpc("profile", { mode: "normal" }).ttl_seconds === 300);
  }
  return {
    passed: true,
    reset_expired: true,
    contact_expired: true,
    cross_purpose_rejected: true,
    previous_contact_verified: true,
    identity_preserved: true,
  };
}
