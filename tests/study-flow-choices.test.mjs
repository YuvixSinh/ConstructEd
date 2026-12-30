import test from "node:test";
import assert from "node:assert/strict";
import { practiceChoices, supportsLinearWorking } from "../static/topic-tools-view.js";
import { setupLearningProgress } from "../static/learning-progress.js";

test("practice separates question banks, taught notes and structured checks", () => {
  const selection = { subject: "maths", level: "standard", topic: "Linear equations" };
  assert.equal(supportsLinearWorking(selection), true);
  assert.deepEqual(practiceChoices(selection, { authored: true }).map((item) => item.mode),
    ["authored", "taught", "outcome", "working"]);
  assert.deepEqual(practiceChoices({ subject: "history", level: "foundation", topic: "The Tudors" })
    .map((item) => item.mode), ["taught", "outcome"]);
  assert.deepEqual(practiceChoices({ subject: "maths", level: "standard", topic: "Fractions" })
    .map((item) => item.mode), ["taught", "outcome", "diagnostic"]);
});

test("progress views switch without another request and retain their selection on refresh", async (t) => {
  class Element {
    constructor(tag) { this.tag = tag; this.childNodes = []; this.attributes = {}; this.listeners = {}; }
    append(...nodes) { this.childNodes.push(...nodes); }
    replaceChildren(...nodes) { this.childNodes = nodes; }
    setAttribute(key, value) { this.attributes[key] = value; }
    addEventListener(key, fn) { this.listeners[key] = fn; }
    click() { return this.listeners.click?.(); }
  }
  const original = globalThis.document;
  globalThis.document = { createElement: (tag) => new Element(tag) };
  t.after(() => { globalThis.document = original; });
  const host = new Element("div");
  let reads = 0;
  const ui = setupLearningProgress({ container: host, profileId: "profile", api: async () => {
    reads++;
    return { summary: {}, topics: [], activity: [] };
  } });
  await ui.refresh();
  let [controls, learning, bot, upcoming] = host.childNodes[1].childNodes;
  assert.equal(learning.hidden, false);
  assert.equal(bot.hidden, true);
  controls.childNodes[1].click();
  assert.equal(learning.hidden, true);
  assert.equal(bot.hidden, false);
  assert.equal(upcoming.hidden, true);
  assert.equal(controls.childNodes[1].attributes["aria-pressed"], "true");
  assert.equal(reads, 1);
  await ui.refresh();
  [controls, learning, bot, upcoming] = host.childNodes[1].childNodes;
  assert.equal(bot.hidden, false);
  controls.childNodes[2].click();
  assert.equal(upcoming.hidden, false);
  assert.equal(reads, 2);
});

test("existing progress controls stay in their own view across refreshes", async (t) => {
  class Element {
    constructor(tag) { this.tag = tag; this.childNodes = []; this.listeners = {}; this.attributes = {}; }
    append(...nodes) { this.childNodes.push(...nodes); }
    replaceChildren(...nodes) { this.childNodes = nodes; }
    setAttribute(key, value) { this.attributes[key] = value; }
    addEventListener(key, fn) { this.listeners[key] = fn; }
    closest(selector) { return this.parents?.[selector] || null; }
    click() { return this.listeners.click?.(); }
  }
  const working = new Element("section"), brain = new Element("details");
  const review = new Element("section"), plan = new Element("section");
  const ids = {
    "linear-working-open": { closest: () => working },
    "brain-hero": { closest: () => brain },
    "review-banner": review,
    "plan-open": { closest: () => plan },
  };
  let clicks = 0;
  plan.addEventListener("click", () => { clicks++; });
  const original = globalThis.document;
  globalThis.document = { createElement: (tag) => new Element(tag), getElementById: (id) => ids[id] };
  t.after(() => { globalThis.document = original; });
  const host = new Element("div");
  const ui = setupLearningProgress({ container: host, profileId: "profile",
    api: async () => ({ summary: {}, topics: [], activity: [] }) });
  await ui.refresh();
  let [, learning, bot, upcoming] = host.childNodes[1].childNodes;
  assert.deepEqual(learning.childNodes.slice(1), [working]);
  assert.deepEqual(bot.childNodes.slice(1), [brain]);
  assert.deepEqual(upcoming.childNodes.slice(1), [review, plan]);
  await ui.refresh();
  [, learning, bot, upcoming] = host.childNodes[1].childNodes;
  assert.deepEqual(learning.childNodes.slice(1), [working]);
  assert.deepEqual(bot.childNodes.slice(1), [brain]);
  assert.deepEqual(upcoming.childNodes.slice(1), [review, plan]);
  plan.click();
  assert.equal(clicks, 1);
});
