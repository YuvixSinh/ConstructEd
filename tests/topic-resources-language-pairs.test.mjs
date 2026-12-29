import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { LANGUAGE_PAIR_RESOURCES } from "../static/topic-resources-language-pairs.js";

const levels = { F: "foundation", S: "standard", C: "challenge" };
const catalogue = new Set(readFileSync(new URL("../app/data/catalogue_topics.psv", import.meta.url), "utf8")
  .split(/\r?\n/).filter(Boolean).flatMap((line) => {
    const [subject, codes, topic] = line.split("|");
    return [...codes].map((code) => [subject, levels[code], topic].join("|"));
  }));

test("language pairs reference catalogue topics and labelled direct resources", () => {
  const seen = new Set();
  for (const { subject, level, topic, resources } of LANGUAGE_PAIR_RESOURCES) {
    const key = [subject, level, topic].join("|");
    assert.ok(catalogue.has(key), key);
    assert.ok(!seen.has(key), key);
    seen.add(key);
    assert.ok(["computing", "english"].includes(subject));
    assert.ok(resources.length);
    for (const resource of resources) {
      const url = new URL(resource.url);
      assert.equal(url.protocol, "https:");
      assert.equal(url.hostname, "www.savemyexams.com");
      assert.match(url.pathname, /\/(revision-notes|topic-questions)\//);
      assert.ok(["Revision notes", "Practice questions"].includes(resource.type));
      assert.ok(resource.title && resource.board && resource.access);
      if (level === "foundation") assert.equal(resource.levelHint, "GCSE extension");
      if (level === "challenge" && /GCSE/.test(resource.board)) assert.equal(resource.levelHint, "GCSE recap");
    }
  }
});
