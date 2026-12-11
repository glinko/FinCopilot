import { expect, it } from "vitest";
import {
  defaultUnderstandQuery,
  understandBarWidth,
  understandComparison,
  understandContext,
  understandPercent,
  validateUnderstandEvidence,
  validateUnderstandQuery,
  validateUnderstandReport,
  validateUnderstandTrends,
} from "@/lib/understand";
import {
  ACCOUNT,
  PROOF,
  PURCHASE,
  REFUND,
  query,
  report,
  evidence,
  scope,
  tenant,
  trends,
  workspace,
} from "./understand-fixtures";

it("selects current personal/household/business Owner metadata and qualified same-tenant Unified", () => {
  expect(understandContext([workspace], scope, tenant.tenant)?.view).toBe(
    "personal",
  );
  expect(
    understandContext(
      [{ ...workspace, type: "household" }],
      scope,
      tenant.tenant,
    )?.view,
  ).toBe("household");
  expect(
    understandContext(
      [{ ...workspace, type: "business" }],
      scope,
      tenant.tenant,
    )?.view,
  ).toBe("business");
  expect(
    understandContext([workspace], { ...scope, mode: "unified" }, tenant.tenant)
      ?.view,
  ).toBe("unified");
});
it("never makes recipient metadata into an Owner source scope", () => {
  expect(
    understandContext(
      [{ ...workspace, role: "Accountant" } as unknown as typeof workspace],
      scope,
      tenant.tenant,
    ),
  ).toBeNull();
  expect(
    understandContext(
      [workspace],
      { ...scope, tenant_id: ACCOUNT },
      tenant.tenant,
    ),
  ).toBeNull();
  expect(
    understandContext([workspace, workspace], scope, tenant.tenant),
  ).toBeNull();
  expect(
    understandContext(
      [workspace],
      { ...scope, workspace_ids: [workspace.id, workspace.id] },
      tenant.tenant,
    ),
  ).toBeNull();
});
it("defaults to explicit UTC date-only source reporting", () => {
  const value = defaultUnderstandQuery(
    { view: "personal", ids: [workspace.id], names: [workspace.name] },
    new Date("2026-12-31T23:59:00Z"),
  );
  expect(value.start).toBe("2026-12-01");
  expect(value.end_exclusive).toBe("2027-01-01");
  expect(value.basis).toBe("account_activity");
});
it.each(["2026-02-30", "2026-12-01T01:00:00Z", ""])(
  "rejects invalid reporting date %s",
  (start) =>
    expect(() => validateUnderstandQuery({ ...query, start })).toThrow(),
);
it("rejects invented financial basis, cross-workspace selection and duplicate account filters", () => {
  expect(() =>
    validateUnderstandQuery({ ...query, basis: "cash_movement" }),
  ).toThrow();
  expect(() =>
    validateUnderstandQuery({
      ...query,
      workspace_ids: [workspace.id, ACCOUNT],
    }),
  ).toThrow();
  expect(() =>
    validateUnderstandQuery({ ...query, account_ids: [ACCOUNT, ACCOUNT] }),
  ).toThrow();
});
it("accepts exact canonical report without requiring complete coverage", () => {
  const value = report();
  expect(validateUnderstandReport(value, query)).toBe(value);
  expect(value.income.groups[0].spending?.complete).toBeNull();
});
it("rejects imprecise numeric minor units and changed query windows", () => {
  const value = report();
  (value.income.groups[0].income.observed!.amount_minor as unknown) =
    9007199254740993;
  expect(() => validateUnderstandReport(value, query)).toThrow();
  expect(() =>
    validateUnderstandReport(report(), {
      ...query,
      end_exclusive: "2026-12-12",
    }),
  ).toThrow();
});
it("rejects foreign workspace, account, currency and duplicate contribution IDs", () => {
  const value = report();
  value.cash.groups[0].accounts = [
    { ...value.cash.groups[0].periods[0], workspace_id: ACCOUNT },
  ];
  expect(() => validateUnderstandReport(value, query)).toThrow();
  const foreignAccount = report();
  foreignAccount.cash.groups[0].accounts = [
    { ...foreignAccount.cash.groups[0].periods[0], account_id: REFUND },
  ];
  expect(() =>
    validateUnderstandReport(foreignAccount, {
      ...query,
      account_ids: [ACCOUNT],
    }),
  ).toThrow();
  expect(() =>
    validateUnderstandReport(report(), { ...query, currency: "EUR" }),
  ).toThrow();
  const duplicate = report();
  duplicate.income.groups[0].spending!.observed!.transaction_ids = [
    PURCHASE,
    PURCHASE,
  ];
  expect(() => validateUnderstandReport(duplicate, query)).toThrow();
});
it("preserves large signed values in visual-only exact scaling", () => {
  expect(understandBarWidth("900719925474099300", "900719925474099300")).toBe(
    "100%",
  );
  expect(understandBarWidth("-450359962737049650", "900719925474099300")).toBe(
    "50%",
  );
  expect(understandBarWidth("0", "0")).toBe("0%");
});
it.each([
  ["2026-03-31", "2026-03-29", "2026-03-01"],
  ["2028-03-31", "2028-03-30", "2028-03-01"],
  ["2027-01-10", "2027-01-11", "2026-12-11"],
])(
  "clips MTD to equal common elapsed days for %s",
  (day, currentEnd, previousEnd) => {
    const value = understandComparison(
      query,
      "month_to_date",
      new Date(day + "T12:00:00Z"),
    );
    expect(value.query.end_exclusive).toBe(currentEnd);
    expect(value.previous_end_exclusive).toBe(previousEnd);
    expect(
      Date.parse(value.query.end_exclusive) - Date.parse(value.query.start),
    ).toBe(
      Date.parse(value.previous_end_exclusive) -
        Date.parse(value.previous_start),
    );
  },
);
it("compares previous equal elapsed date windows without timezone conversion", () => {
  const value = understandComparison(query, "previous_period");
  expect(value.previous_start).toBe("2026-11-21");
  expect(value.previous_end_exclusive).toBe("2026-12-01");
});
it("shows undefined relative change at zero baseline while retaining the server absolute change", () => {
  expect(
    validateUnderstandTrends(
      trends(),
      understandComparison(query, "previous_period"),
    ).report.groups[0].metrics[0].absolute_change?.amount_minor,
  ).toBe("12000");
  expect(understandPercent(null)).toBe("Undefined");
  expect(understandPercent({ numerator: "33", denominator: "59" })).toBe(
    "55.93%",
  );
  expect(understandPercent({ numerator: "-33", denominator: "59" })).toBe(
    "−55.93%",
  );
});
it("rejects falsely qualified incomplete comparison and different date windows", () => {
  const value = trends();
  value.report.groups[0].metrics[0].comparable = false;
  expect(() =>
    validateUnderstandTrends(
      value,
      understandComparison(query, "previous_period"),
    ),
  ).toThrow();
  expect(() =>
    validateUnderstandTrends(
      trends(),
      understandComparison(
        { ...query, start: "2026-12-02" },
        "previous_period",
      ),
    ),
  ).toThrow();
});
it("binds evidence to report source/scope/authority and exact requested contribution identities", () => {
  const value = evidence();
  expect(
    validateUnderstandEvidence(value, tenant, query, report(), [
      PURCHASE,
      REFUND,
    ]),
  ).toBe(value);
  for (const key of [
    "scope_key",
    "source_revision",
    "authority_revision",
  ] as const) {
    const changed = evidence();
    changed[key] = "c".repeat(64);
    expect(() =>
      validateUnderstandEvidence(changed, tenant, query, report(), [
        PURCHASE,
        REFUND,
      ]),
    ).toThrow();
  }
});
it("keeps the exact pinned prior comparison query and rejects foreign or altered source frames", () => {
  const value = trends(),
    request = understandComparison(query, "previous_period");
  expect(
    validateUnderstandTrends(value, request).previous_query.account_ids,
  ).toEqual([ACCOUNT]);
  for (const key of [
    "current_source_revision",
    "previous_source_revision",
    "previous_scope_key",
  ] as const) {
    const changed = trends();
    changed[key] = "invalid";
    expect(() => validateUnderstandTrends(changed, request)).toThrow();
  }
  for (const patch of [
    { start: "2026-11-20" },
    { workspace_ids: [ACCOUNT] },
    { currency: "EUR" as const },
    { basis: "economic_purpose" as const },
  ]) {
    const changed = trends();
    Object.assign(changed.previous_query, patch);
    expect(() => validateUnderstandTrends(changed, request)).toThrow();
  }
  const differentAccount = trends();
  differentAccount.previous_query.account_ids = [PURCHASE];
  expect(() =>
    validateUnderstandTrends(
      differentAccount,
      understandComparison(
        { ...query, account_ids: [ACCOUNT] },
        "previous_period",
      ),
    ),
  ).toThrow();
});
it("binds each prior evidence record to its own dates, canonical accounts, scope and source proof", () => {
  const comparison = trends(),
    value = evidence([REFUND]);
  value.items[0].transaction.transaction_date = "2026-11-24";
  value.scope_key = comparison.previous_scope_key;
  value.source_revision = comparison.previous_source_revision;
  value.evidence[0].scope_key = comparison.previous_scope_key;
  const proof = {
    scope_key: comparison.previous_scope_key,
    authority_revision: comparison.authority_revision,
    source_revision: comparison.previous_source_revision,
  };
  expect(
    validateUnderstandEvidence(
      value,
      tenant,
      comparison.previous_query,
      proof,
      [REFUND],
    ),
  ).toBe(value);
  expect(() =>
    validateUnderstandEvidence(value, tenant, query, proof, [REFUND]),
  ).toThrow();
  expect(() =>
    validateUnderstandEvidence(
      value,
      tenant,
      comparison.previous_query,
      { ...proof, source_revision: comparison.current_source_revision },
      [REFUND],
    ),
  ).toThrow();
});
it("rejects extra, duplicate, foreign or stale evidence instead of repairing source totals", () => {
  const extra = evidence();
  extra.items.push(extra.items[0]);
  expect(() =>
    validateUnderstandEvidence(extra, tenant, query, report(), [
      PURCHASE,
      REFUND,
    ]),
  ).toThrow();
  const foreign = evidence();
  foreign.items[0].transaction.tenant_id = ACCOUNT;
  expect(() =>
    validateUnderstandEvidence(foreign, tenant, query, report(), [
      PURCHASE,
      REFUND,
    ]),
  ).toThrow();
  const wrongRef = evidence();
  wrongRef.evidence[0].scope_key = "b".repeat(64);
  expect(() =>
    validateUnderstandEvidence(wrongRef, tenant, query, report(), [
      PURCHASE,
      REFUND,
    ]),
  ).toThrow();
  const duplicate = evidence();
  duplicate.evidence[1] = duplicate.evidence[0];
  expect(() =>
    validateUnderstandEvidence(duplicate, tenant, query, report(), [
      PURCHASE,
      REFUND,
    ]),
  ).toThrow();
  expect(PROOF).toHaveLength(64);
});
