import test from "node:test";
import assert from "node:assert/strict";
import { checkPredictions, createPhysicsChallenge, forcePredictions, recordPrediction,
  supportsPhysicsChallenge } from "../static/physics-challenge.js";

test("the challenge only appears for the supported GCSE physics topics", () => {
  assert.ok(supportsPhysicsChallenge({ subject: "physics", level: "standard", topic: "Newton's laws" }));
  assert.ok(supportsPhysicsChallenge({ subject: "physics", level: "standard", topic: "Forces and motion" }));
  assert.ok(!supportsPhysicsChallenge({ subject: "physics", level: "challenge", topic: "Newton's laws" }));
  assert.ok(!supportsPhysicsChallenge({ subject: "chemistry", level: "standard", topic: "Forces and motion" }));
  assert.equal(createPhysicsChallenge({ selection: {} }), null);
});

test("changing mass separates the correct and proposed rules", () => {
  assert.deepEqual(forcePredictions(4), { correct: 3, proposed: 12 });
  assert.deepEqual(forcePredictions(6), { correct: 2, proposed: 18 });
  assert.deepEqual(forcePredictions(8), { correct: 1.5, proposed: 24 });
  assert.deepEqual(checkPredictions(4, 3, 12), { correct: 3, proposed: 12, correctMatch: true, proposedMatch: true });
  assert.equal(checkPredictions(4, 12, 3).correctMatch, false);
  assert.throws(() => forcePredictions(2), RangeError);
  assert.throws(() => checkPredictions(4, NaN, 12), RangeError);
});

test("an assisted retry leaves the first response unchanged", () => {
  const first = checkPredictions(4, 12, 12);
  const retry = checkPredictions(4, 3, 12);
  const records = recordPrediction(recordPrediction({}, 4, first), 4, retry);
  assert.deepEqual(records[4], { first, assisted: retry });
  assert.deepEqual(recordPrediction(records, 6, checkPredictions(6, 2, 18))[4], records[4]);
});

class Element {
  constructor(tag) { this.tag = tag; this.children = []; this.handlers = {}; this.value = ""; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  setAttribute(name, value) { this[name] = value; }
  addEventListener(name, handler) { this.handlers[name] = handler; }
  fire(name) { this.handlers[name]?.({ preventDefault() {} }); }
  all(tag) { return [...(this.tag === tag ? [this] : []), ...this.children.flatMap((child) => child.all(tag))]; }
}

test("the text interaction reveals only after a response and keeps first attempts on reload", () => {
  const previous = globalThis.document;
  globalThis.document = { createElement: (tag) => new Element(tag) };
  const values = new Map();
  const storage = { getItem: (key) => values.get(key), setItem: (key, value) => values.set(key, value) };
  const options = { selection: { subject: "physics", level: "standard", topic: "Forces and motion" }, profileId: "one", storage };
  try {
    const panel = createPhysicsChallenge(options);
    const mass = panel.all("select")[0], inputs = panel.all("input"), form = panel.all("form")[0];
    mass.value = "4"; mass.fire("change");
    assert.equal(panel.all("div")[0].children.length, 0);
    inputs[0].value = "12"; inputs[1].value = "12"; form.fire("submit");
    assert.equal(panel.all("button")[0].textContent, "Submit assisted retry");
    inputs[0].value = "3"; inputs[1].value = "12"; form.fire("submit");
    const reloaded = createPhysicsChallenge(options);
    const selected = reloaded.all("select")[0]; selected.value = "4"; selected.fire("change");
    const text = reloaded.all("p").map((p) => p.textContent).join(" ");
    assert.match(text, /First prediction · A: 12, B: 12/);
    assert.match(text, /Assisted retry · A: 3, B: 12/);
    assert.match(text, /fails this counterexample/);
  } finally { globalThis.document = previous; }
});
