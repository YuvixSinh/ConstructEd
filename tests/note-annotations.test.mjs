import test from "node:test";
import assert from "node:assert/strict";
import { createAnnotationPanel } from "../static/note-annotations.js";
import { renderNotesView } from "../static/notes-view.js";

class Element {
  constructor(tag) { this.tag = tag; this.children = []; this.handlers = {}; this.value = ""; }
  get childNodes() { return this.children; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  insertBefore(child, before) {
    const previous = this.children.indexOf(child);
    if (previous >= 0) this.children.splice(previous, 1);
    const index = before === null ? this.children.length : this.children.indexOf(before);
    this.children.splice(index, 0, child);
  }
  removeChild(child) { this.children.splice(this.children.indexOf(child), 1); }
  setAttribute(name, value) { this[name] = value; }
  addEventListener(type, handler) { (this.handlers[type] ||= []).push(handler); }
  async fire(type) { await Promise.all((this.handlers[type] || []).map((handler) => handler({ preventDefault() {} }))); }
  focus() {}
  find(predicate) { return predicate(this) ? this : this.children.map((child) => child.find(predicate)).find(Boolean); }
  querySelector(tag) { return this.find((el) => el.tag === tag); }
  contains(child) { return Boolean(this.find((el) => el === child)); }
}
const tick = () => new Promise((resolve) => setImmediate(resolve));
const selection = { topic: "Fractions", subject: "maths", level: "standard" };

test("personal annotations can be added, edited and deleted locally", async () => {
  const previous = globalThis.document;
  globalThis.document = { createElement: (tag) => new Element(tag) };
  let entries = [];
  const calls = [];
  const api = async (path, body, method = "POST") => {
    calls.push({ path, body, method });
    if (method === "GET") return { annotations: [...entries] };
    if (method === "DELETE") { entries = []; return { ok: true }; }
    const item = { id: "one", ...body, version: method === "PUT" ? 2 : 1 };
    entries = [item]; return { annotation: item };
  };
  try {
    const panel = createAnnotationPanel({ api, profileId: "profile", selection });
    await tick();
    const form = panel.find((el) => el.tag === "form");
    const text = panel.find((el) => el.tag === "textarea");
    text.value = "  My explanation  ";
    await form.fire("submit");
    assert.equal(calls[1].body.text, "My explanation");
    await panel.find((el) => el.tag === "button" && el.textContent === "Edit").fire("click");
    text.value = "Corrected explanation";
    await form.fire("submit");
    assert.deepEqual(calls[2].body, { kind: "explanation", text: "Corrected explanation", version: 1 });
    await panel.find((el) => el.tag === "button" && el.textContent === "Delete").fire("click");
    await panel.find((el) => el.tag === "button" && el.textContent === "Confirm delete").fire("click");
    assert.equal(calls[3].method, "DELETE");
    assert.match(calls[3].path, /version=2/);
    assert.deepEqual(entries, []);
  } finally { globalThis.document = previous; }
});

test("topics without taught notes still show the annotation form", async () => {
  const previous = globalThis.document;
  const previousObserver = globalThis.MutationObserver;
  globalThis.MutationObserver = class {
    observe() {}
    disconnect() {}
  };
  const elements = new Map(["notes-view-title", "notes-view-context", "notes-view-body"].map((id) => [id, new Element("div")]));
  globalThis.document = { createElement: (tag) => new Element(tag), getElementById: (id) => elements.get(id) };
  try {
    const api = async (path) => path.includes("note-annotations") ? { annotations: [] } : { notes: [] };
    renderNotesView({ selection, api, profileId: "profile", subjectName: String, levelName: String });
    await tick();
    assert.ok(elements.get("notes-view-body").find((el) => el.tag === "textarea"));
  } finally {
    globalThis.document = previous;
    globalThis.MutationObserver = previousObserver;
  }
});
