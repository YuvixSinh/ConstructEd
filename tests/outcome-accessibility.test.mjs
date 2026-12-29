import test from "node:test";
import assert from "node:assert/strict";
import { createOutcomeCheck } from "../static/outcome-checks.js";
import { reconcileChildren } from "../static/notes-view.js";

class Element {
  constructor(tag) { this.tag = tag; this.childNodes = []; this.attributes = {}; this.handlers = {}; this.value = ""; }
  append(...children) { this.childNodes.push(...children); }
  replaceChildren(...children) { this.childNodes = children; }
  setAttribute(name, value) { this.attributes[name] = value; }
  removeAttribute(name) { delete this.attributes[name]; }
  addEventListener(name, handler) { this.handlers[name] = handler; }
  focus() { document.activeElement = this; }
  contains(target) { return this === target || this.childNodes.some((child) => child.contains(target)); }
  querySelector(selector) {
    for (const child of this.childNodes) {
      if (selector === "[data-outcome-heading]" && "data-outcome-heading" in child.attributes) return child;
      const match = child.querySelector(selector);
      if (match) return match;
    }
    return null;
  }
  find(tag, text) {
    if (this.tag === tag && (text === undefined || this.textContent === text)) return this;
    for (const child of this.childNodes) { const match = child.find(tag, text); if (match) return match; }
    return null;
  }
  click() { this.focus(); return this.handlers.click?.({ preventDefault() {} }); }
}
const tick = () => new Promise((resolve) => setImmediate(resolve));
const selection = { subject: "physics", level: "standard", topic: "Forces and motion" };
const topic = { ...selection, id: "forces", basis: "authored", questions_per_form: 3 };

test("notes reconciliation leaves retained controls in place during an async update", () => {
  const nav = {}, loading = {}, check = {}, resources = {}, taught = {};
  const parent = { childNodes: [nav, loading, check, resources], inserted: [], removed: [],
    removeChild(child) { this.removed.push(child); this.childNodes.splice(this.childNodes.indexOf(child), 1); },
    insertBefore(child, before) {
      this.inserted.push(child);
      const old = this.childNodes.indexOf(child);
      if (old >= 0) this.childNodes.splice(old, 1);
      this.childNodes.splice(before === null ? this.childNodes.length : this.childNodes.indexOf(before), 0, child);
    } };
  reconcileChildren(parent, [nav, taught, check, resources]);
  assert.deepEqual(parent.childNodes, [nav, taught, check, resources]);
  assert.deepEqual(parent.removed, [loading]);
  assert.deepEqual(parent.inserted, [taught]);
});

test("check transitions focus the new heading while initial loading does not steal focus", async () => {
  const previous = globalThis.document;
  const outside = {};
  globalThis.document = { activeElement: outside, createElement: (tag) => new Element(tag) };
  const api = async (path) => path.endsWith("/catalogue") ? { topics: [topic] }
    : path.endsWith("/start") ? { topic, phase: "baseline", questions: [] }
      : { topic, phase: "not_started" };
  try {
    const panel = createOutcomeCheck({ api, profileId: "profile", selection });
    await tick();
    assert.equal(document.activeElement, outside);
    panel.find("select").value = "get_it";
    await panel.find("button", "Start baseline check").click();
    assert.equal(document.activeElement.textContent, "Before studying");
    assert.equal(document.activeElement.tabIndex, -1);
  } finally { globalThis.document = previous; }
});

test("a catalogue failure can be retried in place with keyboard focus restored", async () => {
  const previous = globalThis.document;
  globalThis.document = { activeElement: null, createElement: (tag) => new Element(tag) };
  let calls = 0;
  const api = async (path) => {
    if (path.endsWith("/catalogue")) {
      if (++calls === 1) throw new Error("offline");
      return { topics: [topic] };
    }
    return { topic, phase: "not_started" };
  };
  try {
    const panel = createOutcomeCheck({ api, profileId: "profile", selection });
    await tick();
    const retry = panel.find("button", "Try again");
    assert.ok(retry);
    retry.click();
    await tick();
    assert.equal(calls, 2);
    assert.equal(document.activeElement.textContent, "Start your check");
  } finally { globalThis.document = previous; }
});
