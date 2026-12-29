import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { LITERARY_ANALYSIS_RESOURCES } from "../static/topic-resources-literary-analysis.js";

test("literary analysis resources name catalogue topics and distinguish text-specific practice", () => {
  const rows = readFileSync(new URL("../app/data/catalogue_topics.psv", import.meta.url), "utf8")
    .split(/\r?\n/).filter(Boolean).map((line) => line.split("|"));
  const hosts = new Set(["www.savemyexams.com", "cdn.savemyexams.com", "pmt.physicsandmathstutor.com"]);
  const seen = new Set();
  for (const { subject, level, topic, resources } of LITERARY_ANALYSIS_RESOURCES) {
    assert.equal(subject, "english");
    assert.equal(level, "challenge");
    assert.ok(rows.some(([s, codes, t]) => s === subject && codes.includes("C") && t === topic), topic);
    assert.ok(!seen.has(topic), topic);
    seen.add(topic);
    assert.ok(resources.some((r) => r.type === "Revision notes"));
    assert.ok(resources.some((r) => r.type === "Practice questions"));
    for (const r of resources) {
      const url = new URL(r.url);
      assert.equal(url.protocol, "https:");
      assert.ok(hosts.has(url.hostname));
      assert.ok(r.title && r.board && r.provider && r.access);
      if (url.pathname.endsWith(".pdf")) assert.match(url.hash, /^#page=\d+$/);
    }
  }
});
