import assert from "node:assert/strict";
import test from "node:test";
import { recordAnalysisUiDecision } from "../../apps/web/tests/data-and-access.mjs";

const expected = {
  workspace_ids: ["33333333-3333-4333-8333-333333333333"],
  expected_revision: 2,
  start: "2025-01-01",
  end_exclusive: "2027-01-01",
  document_id: "sandbox-human-review-v1",
  document_version: 1,
  document_digest: "d".repeat(64),
  fields: ["merchant", "currency"],
};
const actor = "11111111-1111-4111-8111-111111111111";
const workspaceLabel = "Owned workspace · personal";
const affirmationLabel =
  "I accept the current human review terms for only the workspaces, dates and fields I selected.";
const labels = [
  workspaceLabel,
  "Transaction merchant",
  "Currency",
  affirmationLabel,
];
const failure = { message: "Human review UI verification failed" };

function fixture(options = {}) {
  const events = [],
    checked = new Set(options.prechecked ? [options.prechecked] : []),
    values = {};
  let complete;
  const response = new Promise((resolve, reject) => {
    complete = options.canceled
      ? () => reject(new Error("private-cancellation-marker"))
      : resolve;
  });
  const valid = () =>
    checked.has(workspaceLabel) &&
    checked.has("Transaction merchant") &&
    checked.has("Currency") &&
    values["First review date"] &&
    values["End date (excluded)"];
  const controls = Object.fromEntries(
    labels.map((name) => [
      name,
      {
        isChecked: async () => checked.has(name),
        count: async () =>
          options.ambiguous && name === workspaceLabel ? 2 : 1,
        check: async () => {
          events.push("check:" + name);
          checked.add(name);
        },
      },
    ]),
  );
  const choice = {
    getByRole(role, { name } = {}) {
      if (role === "checkbox" && !name)
        return {
          count: async () => labels.length,
          all: async () => Object.values(controls),
        };
      if (role === "checkbox") return controls[name];
      if (role === "button") {
        const action = name.startsWith("Accept") ? "accept" : "refuse";
        return {
          isDisabled: async () =>
            !valid() || (action === "accept" && !checked.has(affirmationLabel)),
          click: async () => {
            events.push("click:" + action);
            if (options.clickFailure) {
              complete(null);
              throw new Error("private-click-marker");
            }
            const body = {
              ...expected,
              workspace_ids: [...expected.workspace_ids],
              fields: [...expected.fields],
              action,
              later_sources: false,
              request_id: "44444444-4444-4444-8444-444444444444",
              ...options.body,
            };
            const received = {
              ...body,
              customer_id: actor,
              state: action === "accept" ? "accepted" : "refused",
              revision: 3,
              account_ids: [],
              ...options.received,
            };
            const reply = {
              url: () =>
                "http://localhost:13000/api/v1/staff-analysis/agreement",
              request: () => ({
                method: () => "POST",
                postDataJSON: () => body,
              }),
              status: () => options.status ?? 200,
              json: async () => received,
            };
            assert.equal(options.predicate(reply), true);
            complete(reply);
          },
        };
      }
      throw new Error("Unexpected locator");
    },
    getByLabel(name) {
      return {
        fill: async (value) => {
          events.push("fill:" + name);
          values[name] = value;
        },
      };
    },
  };
  const panel = {
    getByRole(role, details) {
      assert.equal(role, "region");
      assert.equal(details.name, "Choose human review permission");
      return choice;
    },
  };
  const page = {
    waitForResponse(predicate) {
      events.push("wait:response");
      options.predicate = predicate;
      return response;
    },
  };
  return { page, panel, expected, actor, workspaceLabel, events, checked };
}

test("genuine UI helper records scoped refusal with no acceptance checkbox", async () => {
  const value = fixture();
  const result = await recordAnalysisUiDecision({ ...value, action: "refuse" });
  assert.equal(result.state, "refused");
  assert.equal(result.later_sources, false);
  assert.equal(value.checked.has(affirmationLabel), false);
  assert.ok(
    value.events.indexOf("wait:response") <
      value.events.indexOf("click:refuse"),
  );
  assert.equal(
    value.events.filter((event) => event.startsWith("click:")).length,
    1,
  );
});

test("genuine UI helper affirms only after explicit workspace, period and field selection", async () => {
  const value = fixture();
  const result = await recordAnalysisUiDecision({ ...value, action: "accept" });
  assert.equal(result.state, "accepted");
  const affirmation = value.events.indexOf("check:" + affirmationLabel);
  assert.ok(affirmation > value.events.indexOf("check:Currency"));
  assert.ok(affirmation > value.events.indexOf("fill:End date (excluded)"));
  assert.ok(value.events.indexOf("click:accept") > affirmation);
});

test("UI helper refuses defaults or ambiguous workspace selection before a mutation", async () => {
  for (const options of [
    { prechecked: workspaceLabel },
    { prechecked: affirmationLabel },
    { ambiguous: true },
  ]) {
    const value = fixture(options);
    await assert.rejects(
      recordAnalysisUiDecision({ ...value, action: "accept" }),
      failure,
    );
    assert.equal(
      value.events.some((event) => event.startsWith("click:")),
      false,
    );
  }
});

test("native request oracle rejects stale CAS, foreign scope, changed terms, grants and extra private fields", async () => {
  for (const body of [
    { expected_revision: 0 },
    { workspace_ids: [] },
    { fields: ["provider_token"] },
    { document_digest: "e".repeat(64) },
    { document_version: 2 },
    { later_sources: true },
    { request_id: "not-a-fresh-uuid" },
    { action: "accept" },
    { private: "private-marker" },
  ]) {
    const value = fixture({ body });
    await assert.rejects(
      recordAnalysisUiDecision({ ...value, action: "refuse" }),
      failure,
    );
    assert.equal(
      value.events.filter((event) => event.startsWith("click:")).length,
      1,
    );
  }
});

test("native response cannot claim a different actor, scope, document or revision", async () => {
  for (const received of [
    { customer_id: "foreign" },
    { workspace_ids: [] },
    { fields: ["merchant"] },
    { document_id: "different" },
    { revision: 7 },
    { state: "accepted" },
    { later_sources: true },
  ]) {
    const value = fixture({ received });
    await assert.rejects(
      recordAnalysisUiDecision({ ...value, action: "refuse" }),
      failure,
    );
  }
});

test("HTTP rejection, pending cancellation and click teardown stay closed and never retry", async () => {
  for (const options of [
    { status: 409 },
    { canceled: true },
    { clickFailure: true },
  ]) {
    const value = fixture(options);
    await assert.rejects(
      recordAnalysisUiDecision({ ...value, action: "refuse" }),
      failure,
    );
    assert.equal(
      value.events.filter((event) => event.startsWith("click:")).length,
      1,
    );
  }
});
