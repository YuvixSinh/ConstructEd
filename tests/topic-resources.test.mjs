import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { SCIENCE_TOPIC_RESOURCES } from "../static/topic-resources-science.js";
import { GCSE_TOPIC_RESOURCES } from "../static/topic-resources-gcse.js";
import { EXTRA_TOPIC_RESOURCES } from "../static/topic-resources-extra.js";
import { topicResources } from "../static/topic-resources.js";
import { SCIENCE_GAP_RESOURCES } from "../static/topic-resources-science-gaps.js";
import { LANGUAGE_GAP_RESOURCES } from "../static/topic-resources-language-gaps.js";
import { MATHS_LEVEL_RESOURCES } from "../static/topic-resources-maths-levels.js";

const rows = (path) => readFileSync(new URL(path, import.meta.url), "utf8")
  .split(/\r?\n/).filter((line) => line && !line.startsWith("#")).map((line) => line.split("|"));
const key = (subject, level, topic) => JSON.stringify([subject, level, topic]);
const catalogue = new Set();
for (const [subject, topic] of rows("../app/data/curriculum.psv")) {
  for (const level of ["foundation", "standard", "challenge"]) {
    if (topic !== "Differentiation" || level === "challenge") catalogue.add(key(subject, level, topic));
  }
}
for (const [subject, levels, topic] of rows("../app/data/catalogue_topics.psv")) {
  for (const code of levels) catalogue.add(key(subject, { F: "foundation", S: "standard", C: "challenge" }[code], topic));
}
const entries = [...SCIENCE_TOPIC_RESOURCES, ...GCSE_TOPIC_RESOURCES, ...EXTRA_TOPIC_RESOURCES,
  ...SCIENCE_GAP_RESOURCES, ...LANGUAGE_GAP_RESOURCES, ...MATHS_LEVEL_RESOURCES];

test("curated entries use real catalogue identifiers and direct HTTPS destinations", () => {
  const allowedHosts = new Set(["www.savemyexams.com", "cdn.savemyexams.com", "pmt.physicsandmathstutor.com", "downloads.bbc.co.uk", "www.thenational.academy"]);
  for (const { subject, level, topic, resources } of entries) {
    assert.ok(catalogue.has(key(subject, level, topic)), `Unknown catalogue topic ${key(subject, level, topic)}`);
    assert.ok(resources.length);
    for (const resource of resources) {
      const url = new URL(resource.url);
      assert.equal(url.protocol, "https:");
      assert.ok(allowedHosts.has(url.hostname), url.hostname);
      assert.ok(url.pathname.length > 12);
      for (const field of ["provider", "type", "board", "access"]) assert.ok(resource[field], field);
    }
  }
});

test("exact subject and level are preferred and related-level links are labelled", () => {
  const selection = { subject: "maths", level: "standard", topic: "Fractions" };
  const exact = topicResources(selection);
  assert.ok(exact.some((resource) => resource.type === "Revision notes"));
  assert.ok(exact.every((resource) => !resource.levelHint));
  const recap = topicResources({ ...selection, level: "challenge" });
  assert.ok(recap.length && recap.every((resource) => resource.levelHint === "GCSE recap"));
  const extension = topicResources({ ...selection, level: "foundation" });
  assert.ok(extension.some((resource) => resource.board === "KS3" && !resource.levelHint && resource.type === "Lesson and practice"));
  assert.deepEqual(topicResources({ ...selection, subject: "biology" }), []);
  assert.deepEqual(topicResources({ ...selection, topic: "My custom topic" }), []);
  assert.deepEqual(topicResources({ ...selection, topic: "  FRACTIONS " }), exact);
  exact.pop();
  assert.notEqual(topicResources(selection).length, exact.length);
});

test("maths resources provide qualification-specific practice without hiding partial scope", () => {
  for (const entry of MATHS_LEVEL_RESOURCES) {
    const links = topicResources(entry);
    assert.ok(links.some((link) => !link.levelHint && /practice/i.test(link.type)), entry.topic);
    for (const link of entry.resources) {
      const matching = links.find((item) => item.url === link.url);
      assert.ok(matching && !matching.levelHint, entry.topic);
      assert.equal(matching.scopeHint, link.scopeHint);
    }
  }
});

test("missing resource types can be filled by clearly labelled same-topic alternatives", () => {
  const resources = topicResources({ subject: "maths", level: "foundation", topic: "Statistics" });
  assert.ok(resources.some((item) => item.type.startsWith("Worksheet") && !item.levelHint));
  assert.ok(resources.some((item) => item.type === "Revision notes" && item.levelHint === "GCSE extension"));
  assert.equal(new Set(resources.map((item) => item.url)).size, resources.length);
});

test("broad computing topics disclose the scope of related subtopics", () => {
  const resources = topicResources({ subject: "computing", level: "standard", topic: "Algorithms" });
  assert.ok(resources.some((item) => item.scopeHint === "Related subtopic · Binary search"));
  assert.ok(resources.every((item) => !item.scopeHint || item.scopeHint.startsWith("Related subtopic · ")));
});
