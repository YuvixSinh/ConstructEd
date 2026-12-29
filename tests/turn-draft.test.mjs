import test from "node:test";
import assert from "node:assert/strict";
import { createTurnDraft } from "../static/turn-draft.js";

test("retries reuse a turn ID until success, a changed payload or a new session", () => {
  let count = 0;
  const draft = createTurnDraft(() => `id-${++count}`);
  const first = draft.idFor("session", "A fraction", "drawing");
  assert.equal(draft.idFor("session", "A fraction", "drawing"), first);
  const changed = draft.idFor("session", "A fraction", "different drawing");
  assert.notEqual(changed, first);
  const text = draft.idFor("session", "A numerator", "different drawing");
  assert.notEqual(text, changed);
  assert.notEqual(draft.idFor("another session", "A numerator", "different drawing"), text);
  const current = draft.idFor("another session", "A numerator", "different drawing");
  draft.complete(first);
  assert.equal(draft.idFor("another session", "A numerator", "different drawing"), current);
  draft.complete(current);
  assert.notEqual(draft.idFor("another session", "A numerator", "different drawing"), current);
});
