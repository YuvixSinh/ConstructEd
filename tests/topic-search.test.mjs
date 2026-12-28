import test from "node:test";
import assert from "node:assert/strict";
import { setupTopicSearch } from "../static/topic-search.js";

const wait = (ms = 220) => new Promise((resolve) => setTimeout(resolve, ms));

class Element extends EventTarget {
  constructor() { super(); this.children = []; this.attributes = new Map(); this.value = ""; this.hidden = false; }
  setAttribute(key, value) { this.attributes.set(key, String(value)); }
  removeAttribute(key) { this.attributes.delete(key); }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  scrollIntoView() {}
  focus() {
    if (document.activeElement === this) return;
    document.activeElement = this;
    this.dispatchEvent(new Event("focus"));
  }
  blur() { document.activeElement = null; this.dispatchEvent(new Event("blur")); }
}

function setup(t, api) {
  const elements = Object.fromEntries(["topic", "topic-options", "topic-search-status", "subject", "level", "topic-form"]
    .map((id) => [id, new Element()]));
  elements.subject.value = "maths"; elements.level.value = "standard"; elements["topic-options"].hidden = true;
  globalThis.document = { activeElement: null, getElementById: (id) => elements[id], createElement: () => new Element() };
  t.after(() => { delete globalThis.document; });
  setupTopicSearch(api);
  return elements;
}

function key(element, value) {
  const event = Object.assign(new Event("keydown", { cancelable: true }), { key: value });
  element.dispatchEvent(event);
  return event;
}

function type(element, value) { element.value = value; element.dispatchEvent(new Event("input")); }
const found = { topics: [{ topic: "Fractions", focus: "Fraction arithmetic" }] };

test("keyboard selection closes suggestions and does not reopen on refocus", async (t) => {
  let calls = 0;
  const e = setup(t, async () => { calls++; return found; });
  e.topic.focus(); type(e.topic, "frac"); await wait();
  assert.equal(e["topic-options"].hidden, false);
  assert.equal(key(e.topic, "ArrowDown").defaultPrevented, true);
  assert.equal(key(e.topic, "Enter").defaultPrevented, true);
  assert.equal(e.topic.value, "Fractions");
  assert.equal(e["topic-options"].hidden, true);
  e.topic.blur(); e.topic.focus(); await wait();
  assert.equal(calls, 1);
  assert.equal(e["topic-options"].hidden, true);
});

test("pointer selection closes suggestions and submit dismisses the list", async (t) => {
  const e = setup(t, async () => found);
  e.topic.focus(); type(e.topic, "frac"); await wait();
  e["topic-options"].children[0].dispatchEvent(new Event("click"));
  assert.equal(e.topic.value, "Fractions");
  assert.equal(e["topic-options"].hidden, true);
  type(e.topic, "frac"); await wait();
  const submit = new Event("submit", { cancelable: true });
  e["topic-form"].dispatchEvent(submit);
  assert.equal(submit.defaultPrevented, false);
  assert.equal(e["topic-options"].hidden, true);
});

test("late responses cannot reopen suggestions after blur", async (t) => {
  let resolve;
  const e = setup(t, () => new Promise((done) => { resolve = done; }));
  e.topic.focus(); type(e.topic, "frac"); await wait();
  e.topic.blur(); resolve(found); await wait(0);
  assert.equal(e["topic-options"].hidden, true);
});
