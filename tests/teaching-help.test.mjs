import test from "node:test";
import assert from "node:assert/strict";
import { helpPayload } from "../static/teaching-help.js";

test("help sends no draft unless explicitly selected", () => {
  assert.deepEqual(helpPayload("question", false, "private draft"), { kind: "question", draft: "" });
  assert.deepEqual(helpPayload("analogy", true, "  draft  "), { kind: "analogy", draft: "draft" });
  assert.equal(helpPayload("explanation", true, "x".repeat(700)).draft.length, 600);
  assert.throws(() => helpPayload("unknown", true));
});
