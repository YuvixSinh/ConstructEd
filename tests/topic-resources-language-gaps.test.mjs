import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { LANGUAGE_GAP_RESOURCES } from "../static/topic-resources-language-gaps.js";

const rows = readFileSync(new URL("../app/data/catalogue_topics.psv", import.meta.url), "utf8")
  .split(/\r?\n/).filter(Boolean).map((line) => line.split("|"));
const levels = { F: "foundation", S: "standard", C: "challenge" };
const catalogue = new Set(rows.flatMap(([subject, codes, topic]) =>
  [...codes].map((code) => [subject, levels[code], topic].join("|"))));

test("language gap resources name real catalogue topics and direct provider pages", () => {
  const seen = new Set();
  for (const { subject, level, topic, resources } of LANGUAGE_GAP_RESOURCES) {
    const key = [subject, level, topic].join("|");
    assert.ok(catalogue.has(key), key);
    assert.ok(!seen.has(key), key);
    seen.add(key);
    assert.ok(resources.length);
    for (const resource of resources) {
      const url = new URL(resource.url);
      assert.equal(url.protocol, "https:");
      assert.equal(url.hostname, "www.savemyexams.com");
      assert.ok(/\/(revision-notes|topic-questions|exam-guides)\//.test(url.pathname), url.pathname);
      assert.ok(resource.title && resource.board && resource.access);
      if (level === "foundation") assert.equal(resource.levelHint, "GCSE extension");
    }
  }
});
