import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { SCIENCE_GAP_RESOURCES } from "../static/topic-resources-science-gaps.js";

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

test("science gap links use catalogue topics and direct provider destinations", () => {
  const seen = new Set();
  const hosts = new Set(["www.savemyexams.com", "cdn.savemyexams.com", "pmt.physicsandmathstutor.com",
    "www.thenational.academy", "downloads.bbc.co.uk"]);
  for (const entry of SCIENCE_GAP_RESOURCES) {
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
      for (const field of ["title", "provider", "type", "board", "access"]) assert.ok(resource[field], field);
    }
  }
});
