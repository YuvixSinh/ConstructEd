import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { HUMANITIES_GAP_TOPIC_RESOURCES } from "../static/topic-resources-humanities-gaps.js";

const key = (subject, level, topic) => JSON.stringify([subject, level, topic]);
const catalogue = new Set();
const rows = readFileSync(new URL("../app/data/catalogue_topics.psv", import.meta.url), "utf8")
  .split(/\r?\n/).filter((line) => line && !line.startsWith("#")).map((line) => line.split("|"));
for (const [subject, levels, topic] of rows) {
  for (const code of levels) catalogue.add(key(subject, { F: "foundation", S: "standard", C: "challenge" }[code], topic));
}

test("humanities resources match catalogue keys and use direct, labelled provider links", () => {
  const seen = new Set();
  const hosts = new Set(["www.savemyexams.com", "cdn.savemyexams.com", "pmt.physicsandmathstutor.com"]);
  for (const entry of HUMANITIES_GAP_TOPIC_RESOURCES) {
    const id = key(entry.subject, entry.level, entry.topic);
    assert.ok(catalogue.has(id), id);
    assert.ok(!seen.has(id), id);
    seen.add(id);
    assert.ok(entry.resources.length, id);
    for (const resource of entry.resources) {
      const url = new URL(resource.url);
      assert.equal(url.protocol, "https:");
      assert.ok(hosts.has(url.hostname), url.hostname);
      assert.ok(url.pathname.length > 12, url.pathname);
      for (const field of ["title", "provider", "type", "board", "access"]) assert.ok(resource[field], `${id}: ${field}`);
      assert.match(resource.board, /GCSE|IGCSE|A level|IB/, id);
      if (entry.level === "foundation") assert.ok(resource.levelHint, id);
    }
  }
});
