import test from "node:test";
import assert from "node:assert/strict";
import { createBrainAccess } from "../static/brain-access.js";
import { prepareGraph } from "../static/graph-data.js";

class Element extends EventTarget {
  constructor(tag) { super(); this.tag = tag; this.children = []; this.attributes = new Map(); this.dataset = {}; this.value = ""; }
  setAttribute(name, value) { this.attributes.set(name, String(value)); }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
  after(node) { this.inserted = node; this.nextElementSibling = node; }
  closest() { return null; }
  classList = { contains: () => false };
}

function setup(t, has3d) {
  globalThis.document = { head: new Element("head"), getElementById: () => null, createElement: (tag) => new Element(tag) };
  t.after(() => { delete globalThis.document; });
  const actions = [];
  const access = createBrainAccess({ has3d, rotate: (d) => actions.push(d), reset: () => actions.push("reset"), toggle: () => actions.push("toggle") });
  const host = new Element("div"); access.attach(host);
  return { access, actions, root: host.inserted };
}

test("brain controls operate and reduced motion explains the disabled animation", (t) => {
  const { access, actions, root } = setup(t, true);
  const controls = root.children[0], [left, right, pause, reset, note] = controls.children;
  for (const button of [left, right, pause, reset]) button.dispatchEvent(new Event("click"));
  assert.deepEqual(actions, [-.35, .35, "toggle", "reset"]);
  access.motion(true, false); assert.equal(pause.textContent, "Resume animation");
  access.motion(false, true); assert.equal(pause.disabled, true); assert.equal(note.hidden, false);
  assert.match(note.textContent, /Reduced motion/);
});

test("text alternative remains usable without WebGL and supports search and pages", (t) => {
  const { access, root } = setup(t, false);
  const [controls, browser] = root.children;
  assert.equal(root.hidden, true); assert.equal(controls.hidden, true);
  const nodes = Array.from({ length: 31 }, (_, i) => ({ id: String(i), text: `Idea ${i}`, status: "active" }));
  access.update(prepareGraph({ nodes, edges: [{ source: "0", target: "1", weight: .7 }] }));
  assert.equal(root.hidden, false); assert.equal(browser.hidden, false);
  browser.open = true; browser.dispatchEvent(new Event("toggle"));
  const [, , label, count, list, pages] = browser.children, input = label.children[0];
  assert.equal(list.children.length, 30); assert.match(count.textContent, /30 of 31/);
  pages.children[1].dispatchEvent(new Event("click")); assert.equal(list.children.length, 1);
  input.value = "Idea 30"; input.dispatchEvent(new Event("input"));
  assert.equal(list.children.length, 1); assert.match(count.textContent, /1 of 1/);
});
