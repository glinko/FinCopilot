import assert from "node:assert/strict";
import test from "node:test";
import { phaseForTask, progressPresentation } from "../../apps/web/tests/tenant-progress-contract.mjs";

function phase(count = 26, accepted = 19) {
  return {
    accepted, mandatory: null, progress: null,
    tasks: Array.from({ length: count }, (_, i) => ({
      status: i < accepted ? "completed" : "pending",
      acceptance: i < accepted ? { accepted: true } : null,
    })),
  };
}
test("Phase1 keeps nineteen completions and an unknown denominator", () => {
  assert.deepEqual(progressPresentation(phase()), {
    value: "—", suffix: "", label: "19 steps completed · phase total awaits approval",
  });
});
test("approved numerical progress retains the supplied percentage and count", () => {
  assert.deepEqual(progressPresentation({ ...phase(16, 7), mandatory: 16, progress: 43.75 }), {
    value: "43.75", suffix: "%", label: "7 of 16 mandatory tasks accepted",
  });
});
test("an empty unapproved phase does not invent an empty ratio", () => {
  assert.deepEqual(progressPresentation(phase(0, 0)), {
    value: "—", suffix: "", label: "Phase total awaits approval",
  });
});
test("unknown denominators reject fabricated percentages", () => {
  assert.throws(() => progressPresentation({ ...phase(), progress: 73.08 }));
});
test("known denominators reject missing or malformed percentages", () => {
  for (const progress of [null, NaN, Infinity, -1, 101, "43.75"]) {
    assert.throws(() => progressPresentation({ ...phase(16, 7), mandatory: 16, progress }));
  }
});
test("completed counts and denominators must match actual task evidence", () => {
  assert.throws(() => progressPresentation({ ...phase(), accepted: 20 }));
  assert.throws(() => progressPresentation({ ...phase(), mandatory: 27, progress: 70 }));
  const missing = phase(); missing.tasks[0].acceptance = null;
  assert.throws(() => progressPresentation(missing));
});
test("historical task resolves to its own phase when another phase is current", () => {
  const previous = { id: 0, tasks: [{ id: "P0-07" }] };
  assert.equal(phaseForTask({ current_phase: 1, phases: [previous, { id: 1, tasks: [{ id: "P1-19" }] }] }, "P0-07"), previous);
});
test("missing, duplicated or invalid task phases fail instead of choosing a default", () => {
  for (const phases of [[], [{ id: 0, tasks: [] }], [{ id: 0, tasks: [{ id: "P0-07" }] }, { id: 1, tasks: [{ id: "P0-07" }] }], [{ id: "0", tasks: [{ id: "P0-07" }] }]]) {
    assert.throws(() => phaseForTask({ phases }, "P0-07"));
  }
});
