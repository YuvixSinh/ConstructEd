import test from "node:test";
import assert from "node:assert/strict";
import { setupNotesSidebar } from "../static/notes-sidebar.js";

class Element extends EventTarget {
  constructor() { super(); this.children = []; this.dataset = {}; this.attributes = {}; this.textContent = ""; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  setAttribute(key, value) { this.attributes[key] = value; }
  removeAttribute(key) { delete this.attributes[key]; }
  querySelectorAll() { return []; }
  contains() { return false; }
  focus() {}
}

test("an untaught catalogue topic opens for personal annotations", async (t) => {
  const elements = Object.fromEntries(["notes-sidebar", "notes-toggle", "notes-close", "notes-backdrop", "notes-tree", "notes-search", "notes-search-results", "notes-search-status"]
    .map((id) => [id, new Element()]));
  globalThis.document = Object.assign(new EventTarget(), {
    getElementById: (id) => elements[id], createElement: () => new Element(),
    body: { classList: { toggle() {} } }, querySelector: () => null,
  });
  globalThis.matchMedia = () => ({ matches: false, addEventListener() {} });
  t.after(() => { delete globalThis.document; delete globalThis.matchMedia; });
  const opened = [], calls = [];
  const sidebar = setupNotesSidebar({
    api: async (path) => { calls.push(path); return { topics: [{ topic: "Angles", subject: "maths" }] }; },
    subjectName: (s) => s, levelName: (s) => s, openTopic: (topic) => opened.push(topic),
  });
  sidebar.update([]);
  const maths = elements["notes-tree"].children.find((item) => item.dataset.key === '["maths"]');
  const level = maths.children.find((item) => item.dataset.key === '["maths","standard"]');
  level.open = true;
  level.dispatchEvent(new Event("toggle"));
  await new Promise((resolve) => setImmediate(resolve));
  const content = level.children[1], topic = content.children[0];
  topic.dispatchEvent(new Event("click"));
  assert.equal(opened.length, 1);
  assert.equal(opened[0].topic, "Angles");
  assert.equal(calls.length, 1);
});
