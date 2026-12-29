import test from "node:test";
import assert from "node:assert/strict";
import { createAuthoredPractice, createPracticeAttempt, matchesAuthoredPractice } from "../static/authored-practice.js";

test("authored practice matches each catalogue entry by subject, level, topic and aliases", () => {
  const entries = [
    { subject: "maths", level: "challenge", topic: "Differentiation", aliases: ["derivatives"] },
    { subject: "maths", level: "standard", topic: "Fractions", aliases: ["adding fractions"] },
    { subject: "maths", level: "standard", topic: "Linear equations", aliases: ["solving equations"] },
  ];
  for (const entry of entries) {
    assert.equal(matchesAuthoredPractice(entry, entry), true);
    assert.equal(matchesAuthoredPractice({ ...entry, topic: `  ${entry.aliases[0].toUpperCase()}  ` }, entry), true);
    assert.equal(matchesAuthoredPractice({ ...entry, subject: "physics" }, entry), false);
    assert.equal(matchesAuthoredPractice({ ...entry, level: "foundation" }, entry), false);
    assert.equal(matchesAuthoredPractice({ ...entry, topic: "Integration" }, entry), false);
    assert.equal(entries.filter((other) => matchesAuthoredPractice(entry, other)).length, 1);
  }
  assert.equal(createAuthoredPractice({ selection: {} }), null);
  assert.equal(matchesAuthoredPractice({}), false);
});

test("attempt IDs survive retries and rotate for changed answers or sections", () => {
  let n = 0;
  const attempt = createPracticeAttempt(() => `id-${++n}`);
  const answers = [{ question_id: "q1", option_index: 1 }];
  const first = attempt.idFor(["topic", "chain-rule"], answers);
  assert.equal(attempt.idFor(["topic", "chain-rule"], answers), first);
  const second = attempt.idFor(["topic", "product-rule"], answers);
  assert.notEqual(second, first);
  attempt.complete(first);
  assert.equal(attempt.idFor(["topic", "product-rule"], answers), second);
  const changed = attempt.idFor(["topic", "product-rule"], [{ ...answers[0], option_index: 0 }]);
  assert.notEqual(changed, second);
  attempt.complete(changed);
  assert.notEqual(attempt.idFor(["topic", "product-rule"], [{ ...answers[0], option_index: 0 }]), changed);
});
