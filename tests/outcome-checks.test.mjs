import test from "node:test";
import assert from "node:assert/strict";
import { formatOutcomeDate, matchesOutcome, createOutcomeCheck, prioritizedOutcomeReview } from "../static/outcome-checks.js";

test("independent checks match levels and science umbrella topics", () => {
  const entry = { subject: "biology", level: "standard", topic: "Cell structure", aliases: ["cells"] };
  assert.equal(matchesOutcome(entry, entry), true);
  assert.equal(matchesOutcome({ subject: "science", level: "standard", topic: "cells" }, entry), true);
  assert.equal(matchesOutcome({ subject: "other", level: "standard", topic: "Cell structure" }, entry), true);
  assert.equal(matchesOutcome({ subject: "chemistry", level: "standard", topic: "cells" }, entry), false);
  assert.equal(matchesOutcome({ subject: "science", level: "challenge", topic: "cells" }, entry), false);
  assert.equal(createOutcomeCheck({ selection: {} }), null);
});

test("follow-up dates are formatted from Unix seconds", () => {
  assert.equal(typeof formatOutcomeDate(1800000000), "string");
  assert.ok(!formatOutcomeDate(1800000000).includes("Invalid"));
});

test("review prioritises actual missed answers from the latest stage", () => {
  const review = {
    baseline: [{ selected_index: 0, correct_index: 1 }],
    immediate: [{ selected_index: 2, correct_index: 2 }, { selected_index: 1, correct_index: 0 }],
    delayed: [{ selected_index: 0, correct_index: 2, confidence: "high" }, { correct_index: 1 }],
  };
  const items = prioritizedOutcomeReview(review);
  assert.deepEqual(items.map(({ stage, index }) => [stage, index]), [["delayed", 0], ["immediate", 1], ["baseline", 0]]);
  assert.equal(items[0].question.confidence, "high");
  assert.deepEqual(prioritizedOutcomeReview(), []);
});
