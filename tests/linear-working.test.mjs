import test from "node:test";
import assert from "node:assert/strict";
import { checkLinearStep, checkLinearLines } from "../static/linear-working.js";

const status = (a, b) => checkLinearStep(a, b).status;

test("accepts equivalent linear equations using exact arithmetic", () => {
  for (const [a, b] of [
    ["3x + 5 = 17", "3x = 12"],
    ["3x = 12", "x = 4"],
    ["2(x + 3) = 10", "x + 3 = 5"],
    ["x/3 + 1 = 2", "x = 3"],
    ["0.1x = 0.3", "x = 3"],
    ["(x - 2)/4 = 1/2", "x = 4"],
    ["-2x + 1 = 7", "x = -3"],
    ["2 × (x − 1) = 6", "x = 4"],
    ["x + 1 = x + 1", "0 = 0"],
    ["x = x + 1", "1 = 0"]
  ]) assert.equal(status(a, b), "valid", a + " -> " + b);
});

test("flags changed solutions and changed solution sets", () => {
  for (const [a, b] of [
    ["3x + 5 = 17", "3x = 22"],
    ["x/2 = 3", "x = 3/2"],
    ["0.1x = 0.3", "x = 2.9999999999"],
    ["x = 2", "0 = 0"],
    ["x = x + 1", "x = 1"]
  ]) assert.equal(status(a, b), "questionable", a + " -> " + b);
});

test("unsupported notation and nonlinear steps remain uncertain", () => {
  for (const b of ["x^2 = 4", "x*x = 4", "1/x = 2", "x = 1/0", "x + = 3",
    "x = 2 = 3", "sqrt(x) = 2", "x < 3", "x = 1 2", "x = ", "x = 1234567890123"]) {
    assert.equal(status("x = 2", b), "uncertain", b);
  }
  assert.equal(status("x^2 = 4", "x = 2"), "uncertain");
});

test("retains the first divergence and checks later lines against their predecessor", () => {
  const checked = checkLinearLines("3x + 5 = 17", ["3x = 12", "x = 5", "2x = 10"]);
  assert.equal(checked.first, 1);
  assert.deepEqual(checked.results.map(r => r.status), ["valid", "questionable", "valid"]);
  const uncertain = checkLinearLines("x = 2", ["x^2 = 4", "x = 2"]);
  assert.equal(uncertain.first, 0);
  assert.deepEqual(uncertain.results.map(r => r.status), ["uncertain", "uncertain"]);
});
