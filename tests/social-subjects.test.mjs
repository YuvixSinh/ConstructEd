import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { SUBJECTS } from "../static/subjects.js";
import { buildNotesHash, parseNotesHash } from "../static/notes-route.js";
import { SOCIAL_SUBJECT_RESOURCES } from "../static/topic-resources-social.js";
import { topicResources } from "../static/topic-resources.js";

test("subject selectors and notes routes use the same catalogue subjects", () => {
  const html = readFileSync(new URL("../static/index.html", import.meta.url), "utf8");
  for (const id of ["subject", "plan-subject"]) {
    const select = html.match(new RegExp(`<select id="${id}"[^>]*>(.*?)</select>`))?.[1];
    assert.ok(select, id);
    const values = [...select.matchAll(/<option value="([^"]*)"/g)].map((match) => match[1]).filter(Boolean);
    assert.deepEqual(values, SUBJECTS);
  }
  for (const subject of SUBJECTS) {
    const selection = { subject, level: "standard", topic: "Example" };
    assert.deepEqual(parseNotesHash(buildNotesHash(selection)), selection);
  }
});

test("new subject resources have direct destinations and disclose related scope", () => {
  const subjects = ["business", "economics", "psychology", "sociology", "religious_studies"];
  const hosts = new Set(["www.savemyexams.com", "cdn.savemyexams.com", "filestore.aqa.org.uk", "store.aqa.org.uk",
    "pmt.physicsandmathstutor.com", "philosophyalevel.com", "simplestudy.com"]);
  for (const subject of subjects) for (const level of ["foundation", "standard", "challenge"]) {
    const entries = SOCIAL_SUBJECT_RESOURCES.filter((entry) => entry.subject === subject && entry.level === level);
    assert.equal(entries.length, 4, `${subject} ${level}`);
    for (const entry of entries) {
      const links = topicResources(entry);
      assert.ok(links.some((link) => link.type === "Revision notes"));
      assert.ok(links.some((link) => link.type === "Practice questions"));
      for (const link of links) {
        const url = new URL(link.url);
        assert.equal(url.protocol, "https:");
        assert.ok(hosts.has(url.hostname), url.hostname);
        assert.ok(link.scopeHint);
        if (level === "foundation") assert.equal(link.levelHint, "GCSE extension");
      }
    }
  }
});
