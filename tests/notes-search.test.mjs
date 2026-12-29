import test from "node:test";
import assert from "node:assert/strict";
import { searchNoteTopics } from "../static/notes-search.js";

test("notes search ranks, deduplicates and includes personal topics", () => {
  const catalogue = [
    { topic: "Fractions", subject: "maths", level: "standard", aliases: ["fraction maths"] },
    { topic: "Adding fractions", subject: "maths", level: "foundation" },
    { topic: "Fractions", subject: "maths", level: "challenge" },
  ];
  const personal = [catalogue[0], { topic: "My custom topic", subject: "other", level: "standard" }];
  const result = searchNoteTopics(catalogue, personal, "  fractions ");
  assert.equal(result.length, 3);
  assert.equal(result[0].topic, "Fractions");
  assert.equal(searchNoteTopics(catalogue, personal, "custom")[0].topic, "My custom topic");
  assert.equal(searchNoteTopics(catalogue, personal, "maths foundation")[0].topic, "Adding fractions");
  assert.deepEqual(searchNoteTopics(catalogue, personal, "f"), []);
});
