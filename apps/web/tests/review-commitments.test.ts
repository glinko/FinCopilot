import { beforeEach, expect, it, vi } from "vitest";
import {
  readCommitments,
  readOccurrence,
  readCommitmentSeries,
  readSettlementChoices,
  settleOccurrence,
  validateOccurrence,
  validateOccurrenceInput,
  writeOccurrence,
} from "@/lib/review-commitments";
import { A, O, P, HASH, tenant, workspace, plan, usd } from "./future-fixtures";
import {
  PAYMENT,
  commitmentResult,
  occurrence,
  payment,
  paymentPage,
} from "./review-commitment-fixtures";
const calls = vi.hoisted(() => ({
  post: vi.fn(),
  get: vi.fn(),
  headers: vi.fn(),
}));
vi.mock("@/lib/workspaces", async (original) => ({
  ...(await original<object>()),
  workspaceApi: () => ({ POST: calls.post, GET: calls.get }),
  csrfHeaders: calls.headers,
}));
const ok = (data: unknown) => ({
  data,
  response: new Response(null, { status: 200 }),
});
const signal = () => new AbortController().signal;
const current = () => true;
beforeEach(() => {
  vi.clearAllMocks();
  calls.headers.mockResolvedValue({ "X-CSRF-Token": "synthetic-only" });
});
it("preserves exact huge amounts and unknown dates/amounts without replacing unknown with zero", () => {
  const item = occurrence();
  expect(
    validateOccurrence(item, plan(), tenant, workspace).amount!.minimum
      .amount_minor,
  ).toBe("9007199254740993");
  item.amount = null;
  item.due = null;
  expect(validateOccurrenceInput(item, plan())).toMatchObject({
    amount: null,
    due: null,
  });
});
it.each([
  "tenant",
  "workspace",
  "plan",
  "account",
  "currency",
  "fraction",
  "zero",
  "overflow",
  "inverted-amount",
  "inverted-date",
  "series",
  "revision",
  "proof",
])("rejects substituted or invalid occurrence %s", (kind) => {
  const item = occurrence();
  if (kind === "tenant") item.tenant_id = PAYMENT;
  if (kind === "workspace") item.workspace_id = PAYMENT;
  if (kind === "plan") item.plan_id = PAYMENT;
  if (kind === "account") item.account_id = PAYMENT;
  if (kind === "currency") item.amount!.maximum.currency = "EUR";
  if (kind === "fraction") item.amount!.minimum.amount_minor = "1.2";
  if (kind === "zero") item.amount!.minimum.amount_minor = "0";
  if (kind === "overflow")
    item.amount!.maximum.amount_minor = "9223372036854775808";
  if (kind === "inverted-amount") item.amount!.maximum.amount_minor = "1";
  if (kind === "inverted-date") item.due!.start = "2027-01-01";
  if (kind === "series") item.origin = "recurring";
  if (kind === "revision") item.revision = 0;
  if (kind === "proof") item.current_evidence_revision = "b".repeat(64);
  expect(() => validateOccurrence(item, plan(), tenant, workspace)).toThrow();
});
it("returns trusted calendar entries bound to exact current plan and occurrence", async () => {
  const value = commitmentResult();
  calls.post.mockImplementation(async (path: string) =>
    ok(path.endsWith("plans/read") ? value.plan : value.calendar),
  );
  expect(await readCommitments(tenant, workspace, plan(), signal())).toEqual(
    value,
  );
  expect(calls.post.mock.calls[1][1].body.query.workspace_ids).toEqual([
    workspace.id,
  ]);
});
it.each([
  "revision",
  "evidence",
  "foreign-item",
  "duplicate",
  "prepared-amount",
  "prepared-state",
])("rejects inconsistent calendar %s before rendering", async (kind) => {
  const value = commitmentResult();
  if (kind === "revision") value.calendar.plan_revision = 2;
  if (kind === "evidence") value.calendar.evidence_revision = "b".repeat(64);
  if (kind === "foreign-item") value.calendar.items[0].workspace_id = PAYMENT;
  if (kind === "duplicate")
    value.calendar.items.push(structuredClone(value.calendar.items[0]));
  if (kind === "prepared-amount")
    value.calendar.prepared.calendar[0].occurrence.amount!.maximum = usd("1");
  if (kind === "prepared-state")
    value.calendar.prepared.calendar[0].occurrence.state = "settled";
  calls.post.mockImplementation(async (path: string) =>
    ok(path.endsWith("plans/read") ? value.plan : value.calendar),
  );
  await expect(
    readCommitments(tenant, workspace, plan(), signal()),
  ).rejects.toThrow();
});
it("distinguishes missing trusted calendar from an empty calendar and propagates revoked access", async () => {
  calls.post.mockImplementation(async (path: string) =>
    path.endsWith("plans/read")
      ? ok(plan())
      : { response: new Response(null, { status: 503 }) },
  );
  expect(
    (await readCommitments(tenant, workspace, plan(), signal())).calendar,
  ).toBeNull();
  calls.post.mockImplementation(async (path: string) =>
    path.endsWith("plans/read")
      ? ok(plan())
      : { response: new Response(null, { status: 404 }) },
  );
  await expect(
    readCommitments(tenant, workspace, plan(), signal()),
  ).rejects.toMatchObject({ status: 404 });
});
it("rejects a changed plan before even requesting its calendar", async () => {
  calls.post.mockResolvedValue(ok({ ...plan(), revision: 2 }));
  await expect(
    readCommitments(tenant, workspace, plan(), signal()),
  ).rejects.toMatchObject({ status: 409 });
  expect(calls.post).toHaveBeenCalledTimes(1);
});
it("rejects a different current authorized plan ID before requesting its calendar", async () => {
  calls.post.mockResolvedValue(ok({ ...plan(), id: PAYMENT }));
  await expect(
    readCommitments(tenant, workspace, plan(), signal()),
  ).rejects.toMatchObject({ status: 409 });
  expect(calls.post).toHaveBeenCalledTimes(1);
});
it("requires occurrence read identity to match requested object", async () => {
  calls.post.mockResolvedValue(ok({ ...occurrence(), id: PAYMENT }));
  await expect(
    readOccurrence(tenant, workspace, plan(), O, signal()),
  ).rejects.toThrow();
});
it("creates an explicitly confirmed exact occurrence with CAS0 and one request identity", async () => {
  calls.post.mockResolvedValue(ok(occurrence()));
  expect(
    await writeOccurrence(
      tenant,
      workspace,
      plan(),
      occurrence(),
      null,
      PAYMENT,
      signal(),
      current,
    ),
  ).toMatchObject({ id: O, revision: 1 });
  expect(calls.post.mock.calls[0][1].body).toMatchObject({
    plan_id: P,
    confirmed: true,
    data: { id: O, amount: { minimum: usd("9007199254740993") } },
    decision: {
      request_id: PAYMENT,
      expected_revision: 0,
      evidence_revision: HASH,
      confirmed: true,
    },
  });
});
it("rereads current occurrence and refuses changed revision before edit", async () => {
  calls.post.mockResolvedValue(ok({ ...occurrence(), revision: 2 }));
  await expect(
    writeOccurrence(
      tenant,
      workspace,
      plan(),
      occurrence(),
      occurrence(),
      PAYMENT,
      signal(),
      current,
    ),
  ).rejects.toMatchObject({ status: 409 });
  expect(calls.post).toHaveBeenCalledTimes(1);
});
it("sends matching current source revision for explicit payment settlement and preserves pending result", async () => {
  const saved = {
    ...occurrence(),
    revision: 2,
    effective_state: "matched_pending",
    settlement_id: PAYMENT,
    settlement: {
      transaction_id: PAYMENT,
      source_revision: 3,
      status: "pending",
      cash_reflection: "unverified",
    },
  };
  calls.post.mockImplementation(async (path: string) =>
    ok(path.endsWith("occurrences/read") ? occurrence() : saved),
  );
  const result = await settleOccurrence(
    tenant,
    workspace,
    plan(),
    occurrence(),
    payment(),
    P,
    signal(),
    current,
  );
  expect(result.effective_state).toBe("matched_pending");
  expect(calls.post.mock.calls[1][1].body).toMatchObject({
    confirmed: true,
    decision: {
      expected_revision: 1,
      evidence_revision: HASH,
      transaction_id: PAYMENT,
      source_revision: 3,
      request_id: P,
      confirmed: true,
    },
  });
});
it("clears a payment link explicitly using paired null source fields", async () => {
  calls.post.mockImplementation(async (path: string) =>
    ok(
      path.endsWith("occurrences/read")
        ? occurrence()
        : { ...occurrence(), revision: 2 },
    ),
  );
  await settleOccurrence(
    tenant,
    workspace,
    plan(),
    occurrence(),
    null,
    P,
    signal(),
    current,
  );
  expect(calls.post.mock.calls[1][1].body.decision).toMatchObject({
    transaction_id: null,
    source_revision: null,
  });
});
it("does not write settlement after authorization becomes stale during reread", async () => {
  let active = true;
  calls.post.mockImplementation(async () => {
    active = false;
    return ok(occurrence());
  });
  await expect(
    settleOccurrence(
      tenant,
      workspace,
      plan(),
      occurrence(),
      payment(),
      P,
      signal(),
      () => active,
    ),
  ).rejects.toMatchObject({ status: 409 });
  expect(calls.post).toHaveBeenCalledTimes(1);
});
it("does not write settlement after its signal is cancelled during reread", async () => {
  const abort = new AbortController();
  calls.post.mockImplementation(async () => {
    abort.abort();
    return ok(occurrence());
  });
  await expect(
    settleOccurrence(
      tenant,
      workspace,
      plan(),
      occurrence(),
      payment(),
      P,
      abort.signal,
      current,
    ),
  ).rejects.toThrow();
  expect(calls.post).toHaveBeenCalledTimes(1);
});
it("rejects a foreign payment even when the occurrence remains authorized", async () => {
  calls.post.mockResolvedValue(ok(occurrence()));
  const source = payment();
  source.transaction.tenant_id = O;
  await expect(
    settleOccurrence(
      tenant,
      workspace,
      plan(),
      occurrence(),
      source,
      P,
      signal(),
      current,
    ),
  ).rejects.toMatchObject({ status: 404 });
  expect(calls.post).toHaveBeenCalledTimes(1);
});
it("preserves pagination while filtering removed, other currency and other plan account choices", async () => {
  const page = paymentPage();
  page.next_cursor = "opaque-current-cursor";
  const foreign = payment();
  foreign.transaction.account_id = O;
  foreign.transaction.id = O;
  const eur = payment();
  eur.transaction.amount.currency = "EUR";
  eur.transaction.id = P;
  const removed = payment();
  removed.transaction.status = "removed";
  removed.transaction.id = A;
  page.items.push(foreign, eur, removed);
  calls.get.mockResolvedValue(ok(page));
  const value = await readSettlementChoices(
    tenant,
    workspace,
    plan(),
    signal(),
    "previous",
  );
  expect(value.items).toHaveLength(1);
  expect(value.next_cursor).toBe("opaque-current-cursor");
  expect(calls.get.mock.calls[0][1].params.query).toMatchObject({
    workspace_id: [workspace.id],
    limit: 25,
    cursor: "previous",
  });
});
it("does not disguise foreign history as an empty payment page", async () => {
  const page = paymentPage();
  page.items[0].transaction.tenant_id = O;
  calls.get.mockResolvedValue(ok(page));
  await expect(
    readSettlementChoices(tenant, workspace, plan(), signal()),
  ).rejects.toMatchObject({ status: 404 });
});
it.each(["duplicate", "workspace"])(
  "rejects payment picker %s substitution before filtering",
  async (kind) => {
    const page = paymentPage();
    if (kind === "duplicate") page.items.push(structuredClone(page.items[0]));
    else page.items[0].transaction.source_workspace_id = O;
    calls.get.mockResolvedValue(ok(page));
    await expect(
      readSettlementChoices(tenant, workspace, plan(), signal()),
    ).rejects.toMatchObject({ status: 404 });
  },
);
it("rejects recurring series from outside the selected account set", async () => {
  calls.post.mockResolvedValue(
    ok({
      items: [
        {
          id: P,
          tenant_id: tenant.tenant,
          workspace_id: workspace.id,
          account_id: O,
          revision: 1,
          current_evidence_revision: HASH,
          candidate: {
            evidence_status: "incompatible",
            requires_refresh: true,
          },
          override: { amount_minor: null },
        },
      ],
      next_cursor: null,
    }),
  );
  await expect(
    readCommitmentSeries(tenant, workspace, plan(), signal()),
  ).rejects.toMatchObject({ status: 404 });
  expect(calls.post.mock.calls[0][1].body).toMatchObject({
    limit: 25,
    cursor: null,
  });
  expect(plan().account_ids).toEqual([A]);
});
