import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { HISTORY_EXTENDED_TOPIC_RESOURCES } from "../static/topic-resources-history-extended.js";

test("extended history links have catalogue keys and labelled direct destinations", () => {
  const rows = readFileSync(new URL("../app/data/catalogue_topics.psv", import.meta.url), "utf8")
    .split(/\r?\n/).filter((line) => line && !line.startsWith("#")).map((line) => line.split("|"));
  const key = (subject, level, topic) => JSON.stringify([subject, level, topic]);
  const catalogue = new Set(rows.flatMap(([subject, levels, topic]) =>
    [...levels].map((code) => key(subject, { F: "foundation", S: "standard", C: "challenge" }[code], topic))));
  const seen = new Set();
  const hosts = new Set(["www.thenational.academy", "filestore.aqa.org.uk", "www.ocr.org.uk"]);
  for (const entry of HISTORY_EXTENDED_TOPIC_RESOURCES) {
    const id = key(entry.subject, entry.level, entry.topic);
    assert.ok(catalogue.has(id), id);
    assert.ok(!seen.has(id), id);
    seen.add(id);
    assert.ok(entry.resources.length, id);
    for (const resource of entry.resources) {
      const url = new URL(resource.url);
      assert.equal(url.protocol, "https:");
      assert.ok(hosts.has(url.hostname), url.hostname);
      for (const field of ["title", "provider", "board", "type", "access"]) assert.ok(resource[field], field);
    }
  }
});
