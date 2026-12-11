import { beforeEach, expect, it, vi } from "vitest";
import {
  defaultReviewQuery,
  validateReviewQuery,
  validateReviewSeries,
  readReviewSeries,
  readReviewSeriesDetail,
  refreshReviewSeries,
  writeReviewSeries,
  validateReviewRelationship,
  readReviewRelationships,
  writeReviewRelationship,
  readReviewTransactions,
  proposeReviewRelationship,
} from "@/lib/review-inbox";
import {
  query,
  tenant,
  workspace,
  series,
  relationship,
  HASH,
  O,
  W,
  A,
} from "./review-fixtures";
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
const signal = () => new AbortController().signal;
const ok = (data: unknown) => ({
  data,
  response: new Response(null, { status: 200 }),
});
beforeEach(() => {
  vi.clearAllMocks();
  calls.headers.mockResolvedValue({ "X-CSRF-Token": "synthetic-only" });
});
it("builds an explicit stored evidence window for a single workspace", () => {
  expect(defaultReviewQuery(workspace)).toMatchObject({
    workspace_ids: [W],
    view: "personal",
    currency: "USD",
    basis: "cash_movement",
    include_pending: false,
  });
  expect(validateReviewQuery(query, workspace)).toBe(query);
});
it.each(["workspace", "view", "date", "currency", "basis", "pending"])(
  "rejects invalid %s review scope",
  (kind) => {
    const value = structuredClone(query);
    if (kind === "workspace") value.workspace_ids = [O];
    if (kind === "view") value.view = "business";
    if (kind === "date") value.end_exclusive = value.start;
    if (kind === "currency") value.currency = null;
    if (kind === "basis") value.basis = "account_activity";
    if (kind === "pending") value.include_pending = true;
    expect(() => validateReviewQuery(value, workspace)).toThrow();
  },
);
it("validates exact recurrence amounts and nullable overrides without replacing suggestions", () => {
  const row = series();
  expect(validateReviewSeries(row, tenant, query)).toBe(row);
  expect(
    "typical_amount" in row.candidate &&
      row.candidate.typical_amount.amount_minor,
  ).toBe("9007199254740993");
  row.candidate = { evidence_status: "incompatible", requires_refresh: true };
  expect(validateReviewSeries(row, tenant, query)).toBe(row);
});
it.each([
  "tenant",
  "workspace",
  "revision",
  "currency",
  "transaction-evidence",
  "override",
])("rejects substituted recurring %s", (kind) => {
  const row = series();
  if (kind === "tenant") row.tenant_id = O;
  if (kind === "workspace") row.workspace_id = O;
  if (kind === "revision") row.current_evidence_revision = "old";
  if (kind === "currency" && "merchant" in row.candidate)
    row.candidate.min_amount.currency = "EUR";
  if (kind === "transaction-evidence" && "merchant" in row.candidate)
    row.candidate.source_revisions = [];
  if (kind === "override") row.override.amount_minor = "0.25";
  expect(() => validateReviewSeries(row, tenant, query)).toThrow();
});
it("reads bounded recurrence with account_activity instead of an economic basis and never refreshes implicitly", async () => {
  calls.post.mockResolvedValue(ok({ items: [series()], next_cursor: O }));
  const data = await readReviewSeries(tenant, query, null, signal());
  expect(data.next_cursor).toBe(O);
  expect(calls.post).toHaveBeenCalledOnce();
  expect(calls.post).toHaveBeenCalledWith(
    "/api/v1/analytics/owner/recurring/page",
    expect.objectContaining({
      body: {
        query: { ...query, basis: "account_activity" },
        cursor: null,
        limit: 25,
      },
      cache: "no-store",
    }),
  );
});
it("reads source-bound recurring history without trusting page evidence for writes", async () => {
  calls.post.mockImplementation(async (path: string) =>
    ok(
      path.endsWith("/history")
        ? {
            items: [
              {
                revision: 1,
                state: "inferred",
                recorded_at: null,
                updated_at: null,
                reason: null,
              },
            ],
            next_revision: null,
            coverage: "current_authorized",
          }
        : series(),
    ),
  );
  const data = await readReviewSeriesDetail(
    tenant,
    query,
    series().id,
    signal(),
  );
  expect(data.history.items[0].state).toBe("inferred");
  expect(
    calls.post.mock.calls.every(
      (call) => call[1].body.query.basis === "account_activity",
    ),
  ).toBe(true);
});
it("requires explicit local refresh and preserves bounded source warnings", async () => {
  calls.post.mockResolvedValue(
    ok({
      items: [series()],
      scope_key: HASH,
      authority_revision: HASH,
      revision: HASH,
      evaluated_at: "2026-12-11T12:00:00Z",
      truncated: true,
      warnings: ["complete_selected_period"],
      ignored_transaction_ids: [],
      method_version: "test-only",
    }),
  );
  expect((await refreshReviewSeries(tenant, query, signal())).truncated).toBe(
    true,
  );
  expect(calls.post.mock.calls[0][1].body.confirmed).toBe(true);
});
it.each(["revision", "evidence", "current"])(
  "prevents recurring write after %s changes",
  async (kind) => {
    const row = series(),
      fresh = series();
    if (kind === "revision") fresh.revision += 1;
    if (kind === "evidence") fresh.current_evidence_revision = "b".repeat(64);
    calls.post.mockResolvedValue(ok(fresh));
    await expect(
      writeReviewSeries(
        tenant,
        query,
        row,
        { state: "confirmed", confirmed: true },
        O,
        signal(),
        () => kind !== "current",
      ),
    ).rejects.toThrow();
    expect(calls.post).toHaveBeenCalledOnce();
  },
);
it("saves a single explicit recurring decision with current CAS and one request identity", async () => {
  const row = series();
  calls.post.mockResolvedValueOnce(ok(row)).mockResolvedValueOnce(
    ok({
      ...row,
      revision: 2,
      state: "confirmed",
      effective_state: "confirmed",
    }),
  );
  const result = await writeReviewSeries(
    tenant,
    query,
    row,
    { state: "confirmed", confirmed: true, amount_minor: "9007199254740993" },
    O,
    signal(),
    () => true,
  );
  expect(result.state).toBe("confirmed");
  expect(calls.post.mock.calls[1][1].body.decision).toEqual({
    state: "confirmed",
    confirmed: true,
    amount_minor: "9007199254740993",
    expected_revision: 1,
    evidence_revision: HASH,
    request_id: O,
  });
});
it("does not retry a failed recurring write", async () => {
  calls.post
    .mockResolvedValueOnce(ok(series()))
    .mockResolvedValueOnce({ response: new Response(null, { status: 503 }) });
  await expect(
    writeReviewSeries(
      tenant,
      query,
      series(),
      { state: "confirmed", confirmed: true },
      O,
      signal(),
      () => true,
    ),
  ).rejects.toThrow();
  expect(calls.post).toHaveBeenCalledTimes(2);
});
it.each(["tenant", "workspace", "target", "amount", "currency"])(
  "rejects relationship %s substitution",
  (kind) => {
    const row = relationship();
    if (kind === "tenant") row.tenant_id = O;
    if (kind === "workspace") row.workspace_id = O;
    if (kind === "target") row.target_workspace_id = O;
    if (kind === "amount") row.matched_amount_minor = "1.1";
    if (kind === "currency") row.currency = "EUR";
    expect(() => validateReviewRelationship(row, tenant, query)).toThrow();
  },
);
it("reads current protected relationship candidates with bounded continuation", async () => {
  calls.post.mockResolvedValue(
    ok({
      items: [relationship()],
      next_cursor: O,
      scope_key: HASH,
      authority_revision: HASH,
      coverage: "bounded_local_window",
    }),
  );
  expect(
    (await readReviewRelationships(tenant, query, null, signal())).items[0]
      .auto_confirm_eligible,
  ).toBe(false);
});
it("does not confirm a relationship after another reviewer changes it", async () => {
  calls.post.mockResolvedValue(
    ok({
      relationship: { ...relationship(), revision: 2 },
      scope_key: HASH,
      authority_revision: HASH,
    }),
  );
  await expect(
    writeReviewRelationship(
      tenant,
      query,
      relationship(),
      "confirmed",
      "100",
      O,
      signal(),
      () => true,
    ),
  ).rejects.toThrow();
  expect(calls.post).toHaveBeenCalledOnce();
});
it("saves an exact partial refund decision with source-bound evidence", async () => {
  const row = { ...relationship(), kind: "refund" as const };
  calls.post
    .mockResolvedValueOnce(
      ok({ relationship: row, scope_key: HASH, authority_revision: HASH }),
    )
    .mockResolvedValueOnce(
      ok({
        relationship: {
          ...row,
          state: "confirmed",
          revision: 2,
          matched_amount_minor: "9007199254740993",
        },
        scope_key: HASH,
        authority_revision: HASH,
      }),
    );
  expect(
    (
      await writeReviewRelationship(
        tenant,
        query,
        row,
        "confirmed",
        "9007199254740993",
        O,
        signal(),
        () => true,
      )
    ).state,
  ).toBe("confirmed");
  expect(calls.post.mock.calls[1][1].body.decision).toMatchObject({
    matched_amount_minor: "9007199254740993",
    expected_revision: 1,
    evidence_revision: HASH,
    request_id: O,
  });
});
it("proposes only after current pair proof and does not implicitly confirm", async () => {
  calls.post
    .mockResolvedValueOnce(
      ok({
        source_id: A,
        target_id: O,
        evidence_revision: HASH,
        scope_key: HASH,
        authority_revision: HASH,
      }),
    )
    .mockResolvedValueOnce(
      ok({
        relationship: relationship(),
        scope_key: HASH,
        authority_revision: HASH,
      }),
    );
  const result = await proposeReviewRelationship(
    tenant,
    query,
    A,
    O,
    "internal_transfer",
    "9007199254740993",
    O,
    signal(),
    () => true,
  );
  expect(result.state).toBe("candidate");
  expect(calls.post).toHaveBeenCalledTimes(2);
  expect(calls.post.mock.calls[1][1].body.data).toMatchObject({
    kind: "internal_transfer",
    matched_amount_minor: "9007199254740993",
    evidence_revision: HASH,
  });
});
it("does not propose after mismatched pair proof", async () => {
  calls.post.mockResolvedValue(
    ok({
      source_id: A,
      target_id: null,
      evidence_revision: HASH,
      scope_key: HASH,
      authority_revision: HASH,
    }),
  );
  await expect(
    proposeReviewRelationship(
      tenant,
      query,
      A,
      O,
      "refund",
      "100",
      O,
      signal(),
      () => true,
    ),
  ).rejects.toThrow();
  expect(calls.post).toHaveBeenCalledOnce();
});
it("preserves an existing confirmed relationship returned by idempotent reproposal", async () => {
  calls.post
    .mockResolvedValueOnce(
      ok({
        source_id: A,
        target_id: O,
        evidence_revision: HASH,
        scope_key: HASH,
        authority_revision: HASH,
      }),
    )
    .mockResolvedValueOnce(
      ok({
        relationship: { ...relationship(), state: "confirmed" },
        scope_key: HASH,
        authority_revision: HASH,
      }),
    );
  expect(
    (
      await proposeReviewRelationship(
        tenant,
        query,
        A,
        O,
        "internal_transfer",
        "9007199254740993",
        O,
        signal(),
        () => true,
      )
    ).state,
  ).toBe("confirmed");
  expect(calls.post).toHaveBeenCalledTimes(2);
});
it("filters a legitimate other-currency recurring row without dropping its continuation cursor", async () => {
  const eur = series();
  eur.id = O;
  if ("typical_amount" in eur.candidate) {
    eur.candidate.typical_amount.currency = "EUR";
    eur.candidate.min_amount.currency = "EUR";
    eur.candidate.max_amount.currency = "EUR";
  }
  calls.post.mockResolvedValue(ok({ items: [eur], next_cursor: O }));
  const result = await readReviewSeries(tenant, query, null, signal());
  expect(result.items).toEqual([]);
  expect(result.next_cursor).toBe(O);
});
it("rejects source picker rows from a foreign workspace", async () => {
  calls.get.mockResolvedValue(
    ok({
      tenant_id: tenant.tenant,
      items: [
        { transaction: { tenant_id: tenant.tenant, source_workspace_id: O } },
      ],
    }),
  );
  await expect(
    readReviewTransactions(tenant, query, signal()),
  ).rejects.toThrow();
});
