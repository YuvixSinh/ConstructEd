import test from "node:test";
import assert from "node:assert/strict";
import { focusOutcomeCheck } from "../static/outcome-checks.js";

test("opening a follow-up focuses and scrolls to its visible section", (t) => {
  const previousDocument = globalThis.document;
  const previousFrame = globalThis.requestAnimationFrame;
  t.after(() => {
    globalThis.document = previousDocument;
    globalThis.requestAnimationFrame = previousFrame;
  });
  const frames = [];
  const section = { hidden: false, isConnected: true, focus() { document.activeElement = this; },
    scrollIntoView() { this.scrolled = true; } };
  globalThis.document = { querySelector: () => section, activeElement: null };
  globalThis.requestAnimationFrame = (callback) => frames.push(callback);
  focusOutcomeCheck();
  frames.shift()();
  assert.equal(section.tabIndex, -1);
  assert.equal(document.activeElement, section);
  assert.equal(section.scrolled, true);
});
