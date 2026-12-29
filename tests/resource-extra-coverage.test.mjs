import test from "node:test";
import assert from "node:assert/strict";
import { topicResources } from "../static/topic-resources.js";
import { EXTRA_MATHS_BIOLOGY_RESOURCES } from "../static/resources-extra-maths-biology.js";
import { EXTRA_CHEMISTRY_PHYSICS_RESOURCES } from "../static/resources-extra-chemistry-physics.js";
import { EXTRA_HISTORY_GEOGRAPHY_RESOURCES } from "../static/resources-extra-history-geography.js";

test("new resources resolve to specific, labelled destinations", () => {
  for (const entry of [...EXTRA_MATHS_BIOLOGY_RESOURCES, ...EXTRA_CHEMISTRY_PHYSICS_RESOURCES, ...EXTRA_HISTORY_GEOGRAPHY_RESOURCES]) {
    const links = topicResources(entry);
    for (const resource of entry.resources) {
      assert.equal(new URL(resource.url).protocol, "https:");
      assert.ok(resource.title && resource.provider && resource.board && resource.type);
      assert.ok(links.some((link) => link.url === resource.url), `${entry.topic}: missing ${resource.url}`);
    }
    assert.equal(new Set(links.map((link) => link.url)).size, links.length);
  }
});

test("a shared lesson and quiz destination retains both resource types", () => {
  const links = topicResources({ subject: "chemistry", level: "foundation", topic: "Neutralisation reactions" });
  assert.ok(links.some((link) => /notes and practice/i.test(link.type)));
});
