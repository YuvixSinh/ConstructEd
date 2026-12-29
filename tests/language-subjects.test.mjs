import test from "node:test";
import assert from "node:assert/strict";
import { SUBJECT_NAMES } from "../static/subjects.js";
import { referenceNotes } from "../static/reference-notes.js";
import { topicResources } from "../static/topic-resources.js";
import { parseNotesHash, buildNotesHash } from "../static/notes-route.js";

test("each language and level has notes, scoped resources and a notes route", () => {
  for (const subject of ["french", "spanish", "german"]) {
    assert.ok(SUBJECT_NAMES[subject]);
    for (const level of ["foundation", "standard", "challenge"]) {
      const topic = level === "foundation" ? "Present tense of regular verbs" : level === "standard" ? "Past tense narration"
        : subject === "german" ? "Subordinate clause word order" : "Subjunctive triggers";
      const selection = { subject, level, topic };
      assert.deepEqual(parseNotesHash(buildNotesHash(selection)), selection);
      const note = referenceNotes(selection);
      assert.ok(note?.sections.length && note.example.steps.length && note.mistake);
      const resources = topicResources(selection);
      assert.ok(resources.length && resources.every((r) => r.url.startsWith("https://") && r.scopeHint));
    }
  }
});
