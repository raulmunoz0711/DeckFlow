import assert from "node:assert/strict";
import { test } from "node:test";
import { scoreStatus } from "./reportScores.mjs";

test("the lowest measured metric controls the report ring", () => {
  for (const [score, color] of [[39, "#b91c1c"], [40, "#b45309"], [74, "#b45309"], [75, "#166534"]]) {
    assert.equal(scoreStatus({ "Photo quality": 99, Corners: score }).color, color);
    assert.equal(scoreStatus({ "Photo quality": score, Corners: 99 }).color, color);
  }
});

test("missing and invalid metrics do not count as zero", () => {
  assert.equal(scoreStatus().label, "Not measured");
  assert.equal(scoreStatus({ Corners: null, Edges: NaN, Centering: 101 }).label, "Not measured");
});
