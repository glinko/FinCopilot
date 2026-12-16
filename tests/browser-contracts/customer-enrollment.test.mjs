import assert from "node:assert/strict";
import test from "node:test";
import {
  enrollmentEvidence,
  fixtureTenantId,
  joinBody,
  validateEnrollmentCustomer,
  validateEnrollmentFixture,
  validateInvitationCapture,
} from "../../apps/web/tests/customer-enrollment.mjs";

const nonce = "1".repeat(32),
  run = "24100000-0000-4000-8000-000000000001";
const error = { message: "Owned customer enrollment verification failed" };
const modes = {
  closed: "closed",
  open: "open_customer",
  invite: "invite_only",
  approval: "approval_required",
};
const fixture = () => ({
  instance_id: nonce,
  run_id: run,
  tenants: Object.entries(modes).map(([short, mode]) => ({
    id: fixtureTenantId(nonce, mode),
    slug: `p241-${short}-${nonce.slice(0, 12)}`,
    mode,
  })),
});
const customer = () => ({
  run_id: run,
  local_user_id: "24100000-0000-4000-8000-000000000002",
  subject: "24100000-0000-4000-8000-000000000003",
  recipient: "owned-" + "2".repeat(32) + "@example.invalid",
  password: "3".repeat(64),
});
const observations = () =>
  Object.fromEntries(
    [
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
    ].map((name) => [name, true]),
  );

test("browser carrier requires exact v2 registration descriptors, never silently reaccepts v1", () => {
  const documents = {
    terms: { kind: "terms", version: 2, digest: "a".repeat(64) },
    privacy: { kind: "privacy", version: 2, digest: "b".repeat(64) },
  };
  const body = joinBody(documents);
  assert.deepEqual(body.terms, documents.terms);
  assert.deepEqual(body.privacy, documents.privacy);
  for (const kind of ["terms", "privacy"])
    for (const version of [1, 3, true, "2", null])
      assert.throws(
        () =>
          joinBody({ ...documents, [kind]: { ...documents[kind], version } }),
        error,
      );
});

test("fixed fixture IDs match Python RFC4122 UUID5 and separate every policy/run", () => {
  assert.equal(
    fixtureTenantId(nonce, "closed"),
    "0324f4c5-77a6-50e3-8b45-5a1ecd7980e2",
  );
  assert.equal(
    new Set(Object.values(modes).map((mode) => fixtureTenantId(nonce, mode)))
      .size,
    4,
  );
  assert.notEqual(
    fixtureTenantId(nonce, "closed"),
    fixtureTenantId("2".repeat(32), "closed"),
  );
  for (const [instance, mode] of [
    ["foreign", "closed"],
    [nonce, "tenant_admin"],
    [nonce, "open"],
    [nonce, {}],
  ])
    assert.throws(() => fixtureTenantId(instance, mode), error);
});

test("only all four exact nonce-bound policies form a valid operator fixture", () => {
  assert.deepEqual(validateEnrollmentFixture(fixture(), run), fixture());
  for (const change of [
    (value) => {
      value.tenants[0].id = value.tenants[1].id;
    },
    (value) => {
      value.tenants[0].slug += "-foreign";
    },
    (value) => {
      value.tenants[0] = value.tenants[1];
    },
    (value) => {
      value.tenants.pop();
    },
    (value) => {
      value.run_id = customer().subject;
    },
    (value) => {
      value.secret = "not-public";
    },
    (value) => {
      value.tenants[0].account_id = "foreign";
    },
  ]) {
    const value = fixture();
    change(value);
    assert.throws(() => validateEnrollmentFixture(value, run), error);
  }
});

test("customer callback carries exact existing owned actor credentials, not caller proof claims", () => {
  assert.deepEqual(validateEnrollmentCustomer(customer()), customer());
  for (const changes of [
    { recipient: "real@example.com" },
    { recipient: "capture-" + "2".repeat(32) + "@example.invalid" },
    { recipient: customer().recipient + "\n" },
    { local_user_id: "foreign" },
    { password: "short" },
    { email_verified: true },
    { role: "tenant_admin" },
    { invitation_token: "1".repeat(64) },
  ])
    assert.throws(
      () => validateEnrollmentCustomer({ ...customer(), ...changes }),
      error,
    );
});

test("private capture requires confirmed closure and exactly one bounded capability", () => {
  const token = "4".repeat(64),
    receipt = { ok: true, invitation_token: token, capture_closed: true };
  assert.equal(validateInvitationCapture(receipt), token);
  for (const changes of [
    { ok: 1 },
    { capture_closed: false },
    { invitation_token: "https://foreign.invalid/" },
    { invitation_token: token + "1" },
    { recipient: customer().recipient },
    { ciphertext: "private" },
  ])
    assert.throws(
      () => validateInvitationCapture({ ...receipt, ...changes }),
      error,
    );
});

test("capture receipt and pending cleanup never become complete enrollment evidence", () => {
  for (const field of Object.keys(observations())) {
    for (const value of [false, 1, "true", null])
      assert.throws(
        () => enrollmentEvidence({ ...observations(), [field]: value }),
        error,
      );
  }
  assert.throws(
    () =>
      enrollmentEvidence({
        ...observations(),
        invitation_token: "4".repeat(64),
      }),
    error,
  );
  assert.throws(
    () =>
      enrollmentEvidence({
        ...observations(),
        recipient: customer().recipient,
      }),
    error,
  );
});

test("complete evidence stays closed booleans/counts and explicitly excludes external delivery", () => {
  const proof = enrollmentEvidence(observations());
  assert.equal(proof.passed, true);
  assert.equal(proof.scope, "owned-L1-customer-enrollment");
  assert.equal(proof.automatic_financial_grants, 0);
  assert.equal(proof.external_delivery_verified, false);
  assert.equal(
    Object.keys(proof).length,
    Object.keys(observations()).length + 4,
  );
  const serialized = JSON.stringify(proof);
  for (const secret of [
    nonce,
    run,
    customer().recipient,
    customer().password,
    customer().subject,
  ])
    assert.equal(serialized.includes(secret), false);
});
