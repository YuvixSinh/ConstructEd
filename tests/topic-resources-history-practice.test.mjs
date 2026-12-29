import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { HISTORY_PRACTICE_TOPIC_RESOURCES } from "../static/topic-resources-history-practice.js";

test("history practice links use catalogue topics and labelled direct destinations", () => {
  const key = (subject, level, topic) => JSON.stringify([subject, level, topic]);
  const rows = readFileSync(new URL("../app/data/catalogue_topics.psv", import.meta.url), "utf8")
    .split(/\r?\n/).filter((line) => line && !line.startsWith("#")).map((line) => line.split("|"));
  const catalogue = new Set(rows.flatMap(([subject, levels, topic]) =>
    [...levels].map((code) => key(subject, { F: "foundation", S: "standard", C: "challenge" }[code], topic))));
  const hosts = new Set(["www.thenational.academy", "www.savemyexams.com"]);
  const seen = new Set();
  for (const entry of HISTORY_PRACTICE_TOPIC_RESOURCES) {
    const id = key(entry.subject, entry.level, entry.topic);
    assert.ok(catalogue.has(id), id);
    assert.ok(!seen.has(id), id);
    seen.add(id);
    assert.ok(entry.resources.length, id);
    for (const resource of entry.resources) {
      const url = new URL(resource.url);
      assert.equal(url.protocol, "https:");
      assert.ok(hosts.has(url.hostname), url.hostname);
      assert.equal(resource.type, "Practice questions");
      for (const field of ["title", "provider", "board", "access"]) assert.ok(resource[field], field);
    }
  }
});
