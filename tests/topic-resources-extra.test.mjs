import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { EXTRA_TOPIC_RESOURCES } from "../static/topic-resources-extra.js";

test("supplemental resources refer to real catalogue topics at the right level", () => {
  const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8").split(/\r?\n/)
    .filter((row) => row && !row.startsWith("#")).map((row) => row.split("|"));
  const base = read("../app/data/curriculum.psv");
  const extra = read("../app/data/catalogue_topics.psv");
  const levels = { foundation: "F", standard: "S", challenge: "C" };
  const seen = new Set();
  for (const item of EXTRA_TOPIC_RESOURCES) {
    const key = [item.subject, item.level, item.topic].join("|");
    assert.ok(!seen.has(key), `Duplicate resource entry ${key}`); seen.add(key);
    assert.ok(base.some(([subject, topic]) => subject === item.subject && topic === item.topic)
      || extra.some(([subject, codes, topic]) => subject === item.subject && topic === item.topic && codes.includes(levels[item.level])),
    `Unknown catalogue entry ${key}`);
    assert.ok(item.resources.length);
    for (const resource of item.resources) {
      const url = new URL(resource.url);
      assert.equal(url.protocol, "https:");
      assert.ok(["www.savemyexams.com", "cdn.savemyexams.com"].includes(url.hostname));
      assert.ok(url.pathname.includes("/revision-notes/") || url.pathname.includes("/topic-questions/") || url.pathname.endsWith(".pdf"));
      assert.ok(resource.title && resource.board && resource.access);
    }
  }
});
