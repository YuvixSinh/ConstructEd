import test from "node:test";
import assert from "node:assert/strict";
import { setupNotesLibrary } from "../static/notes-library.js";

class Element {
  constructor(value = "") { this.value = value; this.children = []; this.dataset = {}; this.attributes = {}; this.events = {}; }
  get options() { return this.children; }
  get childElementCount() { return this.children.length; }
  append(...items) { this.children.push(...items); }
  prepend(item) { this.children.unshift(item); }
  replaceChildren(...items) { this.children = items; }
  cloneNode() { return new Element(this.value); }
  setAttribute(key, value) { this.attributes[key] = value; }
  addEventListener(name, callback) { this.events[name] = callback; }
  fire(name) { this.events[name]?.(); }
}

test("library searches all saved topics, pages results and keeps curriculum filters separate", async (t) => {
  const ids = Object.fromEntries(["subject", "level", "library-subject", "library-level", "library-search",
    "library-list", "library-status", "library-more"].map((id) => [id, new Element()]));
  ids.subject.children = [new Element("maths"), new Element("biology")]; ids.subject.value = "maths";
  ids.level.children = [new Element("foundation"), new Element("standard")]; ids.level.value = "standard";
  const tabs = ["saved", "curriculum"].map((mode) => { const tab = new Element(); tab.dataset.libraryMode = mode; return tab; });
  const original = globalThis.document;
  globalThis.document = { getElementById: (id) => ids[id], createElement: () => new Element(), querySelectorAll: () => tabs };
  t.after(() => { globalThis.document = original; });
  const calls = [], opened = [];
  const topic = (name) => ({ topic: name, subject: "maths", level: "standard" });
  const api = async (path) => {
    const url = new URL(path, "http://local"); calls.push(url);
    if (url.pathname === "/curriculum") return { topics: [topic("Angles")] };
    if (url.searchParams.has("after")) return { topics: [topic("Second")], next: null };
    return { topics: [topic("First")], next: "cursor" };
  };
  const ui = setupNotesLibrary({ api, profileId: "profile", openTopic: (item) => opened.push(item),
    subjectName: (s) => s, levelName: (s) => s });
  const tick = () => new Promise((resolve) => setImmediate(resolve));
  await ui.refresh();
  assert.equal(calls[0].searchParams.has("subject"), false);
  assert.equal(calls[0].searchParams.has("level"), false);
  ids["library-list"].children[0].fire("click"); assert.equal(opened[0].topic, "First");
  ids["library-more"].fire("click"); await tick();
  assert.equal(calls[1].searchParams.get("after"), "cursor");
  assert.equal(ids["library-list"].children.length, 2);
  ids["library-search"].value = "Cells";
  ids["library-subject"].fire("change"); await tick();
  assert.equal(calls[2].searchParams.get("q"), "Cells");
  tabs[1].fire("click"); await tick();
  assert.equal(calls[3].pathname, "/curriculum");
  assert.equal(calls[3].searchParams.get("subject"), "maths");
  assert.equal(calls[3].searchParams.get("level"), "standard");
  assert.equal(tabs[1].attributes["aria-pressed"], "true");
  tabs[0].fire("click"); await tick();
  assert.equal(calls[4].searchParams.has("subject"), false);
});
