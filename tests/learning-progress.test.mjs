import test from "node:test";
import assert from "node:assert/strict";
import { outcomeScoreLines, setupLearningProgress } from "../static/learning-progress.js";

class Element {
  constructor(tag) { this.tag = tag; this.childNodes = []; this.listeners = {}; this.attributes = {}; this.textContent = ""; }
  append(...nodes) { this.childNodes.push(...nodes); }
  replaceChildren(...nodes) { this.childNodes = nodes; }
  setAttribute(key, value) { this.attributes[key] = value; }
  addEventListener(key, fn) { this.listeners[key] = fn; }
  click() { return this.listeners.click?.(); }
}
const walk = (el) => [el, ...el.childNodes.flatMap(walk)];
const payload = {
  summary: { saved_topics: 1, reviews_due: 1, reviews_completed: 2, practice_attempts: 3,
    practiced_topics: 1, worked_practice_attempts: 2, worked_practice_topics: 1, bot_assessed_topics: 1, bot_points: 30 },
  next_review: { topic_key: "maths:standard:fractions", topic: "Fractions", subject: "maths", level: "standard", due: true, due_at: 1 },
  topics: [{ topic_key: "maths:standard:fractions", topic: "Fractions", subject: "maths", level: "standard", taught_at: 1,
    practice: { attempts: 3, latest: { score: 4, total: 5 } }, review: { last_rating: "hard", due: true, due_at: 1 },
    worked_practice: { attempts: 2, latest: { score: 3, total: 4 } },
    bot_assessment: { best_score: 30, total: 50 } }],
  activity: [{ kind: "learner_practice", topic: "Fractions", score: 4, total: 5, at: 1 }], has_more: false,
};

test("independent scores use study order and omit unfinished stages", () => {
  assert.deepEqual(outcomeScoreLines({ delayed: { score: 2, total: 3 }, baseline: { score: 1, total: 3 } }),
    ["Before study · 1/3", "Seven-day follow-up · 2/3"]);
  assert.deepEqual(outcomeScoreLines(), []);
});

test("progress labels result types and opens existing study actions", async (t) => {
  const original = globalThis.document;
  globalThis.document = { createElement: (tag) => new Element(tag) };
  t.after(() => { globalThis.document = original; });
  const host = new Element("div"), calls = [];
  const ui = setupLearningProgress({ container: host, profileId: "profile", api: async (path) => {
    assert.equal(path, "/profiles/profile/learning-progress"); return payload;
  }, openReview: (key) => calls.push(["review", key]), openTopic: (topic) => calls.push(["notes", topic]),
  openPractice: (topic) => calls.push(["practice", topic]) });
  await ui.refresh();
  const nodes = walk(host), text = nodes.map((n) => n.textContent).join(" ");
  assert.match(text, /Taught-note practice · 4\/5/);
  assert.match(text, /Worked practice · 3\/4/);
  assert.match(text, /Self-rated review · hard/);
  assert.match(text, /Bot knowledge check · Best 30\/50/);
  assert.ok(nodes.some((n) => n.attributes.role === "status"));
  for (const label of ["Start review", "Open notes", "Open practice"]) nodes.find((n) => n.textContent === label).click();
  assert.deepEqual(calls.map(([kind]) => kind), ["review", "notes", "practice"]);
  assert.equal(calls[0][1], payload.next_review.topic_key);
});

test("progress reports failed reads and permits a retry", async (t) => {
  const original = globalThis.document;
  globalThis.document = { createElement: (tag) => new Element(tag) };
  t.after(() => { globalThis.document = original; });
  const host = new Element("div");
  let fail = true;
  const ui = setupLearningProgress({ container: host, profileId: "profile", api: async () => {
    if (fail) throw Error("offline"); return payload;
  } });
  await ui.refresh();
  assert.match(walk(host).map((n) => n.textContent).join(" "), /Could not load progress/);
  fail = false;
  await walk(host).find((n) => n.textContent === "Try again").click();
  assert.doesNotMatch(walk(host).map((n) => n.textContent).join(" "), /Could not load progress/);
});

test("older independent checks load on demand and can be retried", async (t) => {
  const original = globalThis.document;
  globalThis.document = { createElement: (tag) => new Element(tag) };
  t.after(() => { globalThis.document = original; });
  const host = new Element("div");
  const check = (topic) => ({ topic: { topic, level: "standard" }, scores: {}, phase: "baseline" });
  let fail = true;
  const ui = setupLearningProgress({ container: host, profileId: "profile", api: async (path) => {
    if (path.includes("learning-progress")) return { ...payload, outcome_checks: [check("First")], outcome_next_cursor: "abc" };
    if (path.includes("outcome-checks?")) {
      assert.match(path, /limit=20&cursor=abc/);
      if (fail) throw Error("offline");
      return { checks: [check("Older")], next_cursor: null };
    }
    return { topics: [] };
  } });
  await ui.refresh();
  const more = walk(host).find((n) => n.textContent === "Load older checks");
  await more.click();
  assert.match(walk(host).map((n) => n.textContent).join(" "), /Could not load older checks/);
  fail = false;
  await more.click();
  assert.ok(walk(host).some((n) => n.textContent === "Older"));
  assert.equal(more.hidden, true);
});
