import test from "node:test";
import assert from "node:assert/strict";
import { matchesFractionDiagnostic, validFractionAnswer, formatFractionQuestion, diagnosticLabel } from "../static/fraction-diagnostics.js";

test("only GCSE maths fractions receive the diagnostic", () => {
  for (const topic of ["Fractions", "Adding fractions", "fraction arithmetic"]) {
    assert.equal(matchesFractionDiagnostic({ subject: "maths", level: "standard", topic }), true);
  }
  for (const selection of [null, { subject: "biology", level: "standard", topic: "Fractions" },
    { subject: "maths", level: "challenge", topic: "Fractions" },
    { subject: "maths", level: "standard", topic: "Algebraic fractions" }]) {
    assert.equal(matchesFractionDiagnostic(selection), false);
  }
});

test("accepts supported answers and explicit uncertainty", () => {
  for (const answer of ["0", "5/6", "-2 / 3", "+1", "unsure", "  UNSURE  "]) assert.equal(validFractionAnswer(answer), true, answer);
  for (const answer of ["", "1/0", "1/-00", "1/2/3", "0.5", "1 1/2", "1234567", "anything"]) {
    assert.equal(validFractionAnswer(answer), false, answer);
  }
});

test("formats only the question and labels hypotheses cautiously", () => {
  assert.equal(formatFractionQuestion({ left: "1/2", right: "1/3" }), "1/2 + 1/3");
  assert.equal(formatFractionQuestion(null), "");
  assert.equal(diagnosticLabel("supported"), "Pattern supported by these answers");
  assert.equal(diagnosticLabel("not_enough_evidence"), "Not enough evidence");
  assert.equal(diagnosticLabel("unknown"), "Needs review");
});
