import test from "node:test";
import assert from "node:assert/strict";
import { answerWithReflection } from "../static/practice-reflection.js";

test("optional reflection is excluded when skipped and does not replace the answer", () => {
  const data = new Map([["q1", "2"], ["confidence-q1", "low"], ["reason-q1", "  My reason  "]]);
  assert.deepEqual(answerWithReflection("q1", data), { question_id: "q1", option_index: 2,
    confidence: "low", reason: "My reason" });
  assert.deepEqual(answerWithReflection("q1", data, true), { question_id: "q1", option_index: 2 });
  assert.deepEqual(answerWithReflection("q2", new Map([["q2", "1"]])), { question_id: "q2", option_index: 1 });
});
