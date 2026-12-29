import test from "node:test";
import assert from "node:assert/strict";
import { referenceNotes } from "../static/reference-notes.js";
import { scopeSources } from "../static/reference-scope-sources.js";

test("each authored independent-check scope has original notes and a worked example", () => {
  for (const [key, source] of Object.entries(scopeSources)) {
    const [subject, level, topic] = key.split("|");
    const note = referenceNotes({ subject, level, topic });
    assert.ok(note, key);
    assert.match(source, /^https:\/\//, key);
    assert.match(note.source, /^https:\/\//, key);
    assert.ok(note.sections.some((section) => section.points.length >= 3 || section.points.length === 2), key);
    assert.ok(note.example.question && note.example.steps.length && note.mistake, key);
  }
});
