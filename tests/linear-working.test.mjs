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
    "x = 2 = 3", "sqrt(x) = 2", "x < 3", "x = 1 2", "x = ", "x = 1234567890123",
    "x = 1/2x", "x = 1/2(x + 1)", "x = 0/0", "x/(x - 1) = 2"]) {
    assert.equal(status("x = 2", b), "uncertain", b);
  }
  assert.equal(status("x^2 = 4", "x = 2"), "uncertain");
});

test("checks generated affine rearrangements and changed solutions exactly", () => {
  let seed = 42;
  const rand = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed % 19 - 9; };
  for (let i = 0; i < 2000; i++) {
    const a = rand() || 1, b = rand(), c = rand(), d = rand(), e = rand(), k = rand() || -1;
    const original = "(" + a + ")x + (" + b + ") = " + c;
    const rearranged = "(" + k + ")*((" + a + ")x + (" + b + ") + (" + d + ")x + (" + e + ")) = " +
      "(" + k + ")*((" + c + ") + (" + d + ")x + (" + e + "))";
    const changed = "(" + k + ")*((" + c + ") + (" + d + ")x + (" + e + ") + 1)";
    assert.equal(status(original, rearranged), "valid", original);
    assert.equal(status(original, rearranged.split(" = ")[0] + " = " + changed), "questionable", original);
    assert.equal(status(original, "x = (" + (c - b) + ")/(" + a + ")"), "valid", original);
  }
});

test("retains the first divergence and checks later lines against their predecessor", () => {
  const checked = checkLinearLines("3x + 5 = 17", ["3x = 12", "x = 5", "2x = 10"]);
  assert.equal(checked.first, 1);
  assert.deepEqual(checked.results.map(r => r.status), ["valid", "questionable", "valid"]);
  const uncertain = checkLinearLines("x = 2", ["x^2 = 4", "x = 2"]);
  assert.equal(uncertain.first, 0);
  assert.deepEqual(uncertain.results.map(r => r.status), ["uncertain", "uncertain"]);
});
