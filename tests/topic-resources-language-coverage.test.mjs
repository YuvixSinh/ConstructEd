import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { LANGUAGE_COVERAGE_RESOURCES } from "../static/topic-resources-language-coverage.js";

const levels = { F: "foundation", S: "standard", C: "challenge" };
const catalogue = new Set(readFileSync(new URL("../app/data/catalogue_topics.psv", import.meta.url), "utf8")
  .split(/\r?\n/).filter(Boolean).flatMap((line) => {
    const [subject, codes, topic] = line.split("|");
    return [...codes].map((code) => [subject, levels[code], topic].join("|"));
  }));

test("language coverage uses real topics and clearly labelled direct learning and practice links", () => {
  const hosts = new Set(["www.savemyexams.com", "studyrocket.co.uk", "pmt.physicsandmathstutor.com", "www.thenational.academy"]);
  const seen = new Set();
  for (const { subject, level, topic, resources } of LANGUAGE_COVERAGE_RESOURCES) {
    const key = [subject, level, topic].join("|");
    assert.ok(catalogue.has(key), key);
    assert.ok(!seen.has(key), key);
    seen.add(key);
    assert.ok(["computing", "english"].includes(subject));
    assert.equal(new Set(resources.map((r) => r.url)).size, resources.length, key);
    for (const resource of resources) {
      const url = new URL(resource.url);
      assert.equal(url.protocol, "https:");
      assert.ok(hosts.has(url.hostname), url.hostname);
      assert.ok(resource.title && resource.board && resource.provider && resource.access);
      assert.ok(/^(Revision notes|Practice questions|Worksheet)/.test(resource.type));
      if (level === "foundation") assert.equal(resource.levelHint, "GCSE extension");
    }
    if (key !== "english|standard|Spoken language") {
      assert.ok(resources.some((r) => r.type === "Revision notes"), key);
      assert.ok(resources.some((r) => /^(Practice|Worksheet)/.test(r.type)), key);
    }
  }
});
