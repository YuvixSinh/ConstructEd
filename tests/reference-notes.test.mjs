import test from "node:test";
import assert from "node:assert/strict";
import { referenceNotes } from "../static/reference-notes.js";
import { formatNotesMarkdown } from "../static/notes-export.js";

test("original reference notes match only their subject and level", () => {
  for (const [topic, level] of [["Fractions", "standard"], ["Linear equations", "standard"], ["Differentiation", "challenge"]]) {
    const entry = referenceNotes({ topic, level, subject: "maths" });
    assert.ok(entry.sections.length && entry.example.steps.length && entry.mistake);
    assert.equal(new URL(entry.source).protocol, "https:");
    const otherLevel = level === "challenge" ? "foundation" : "challenge";
    assert.equal(referenceNotes({ topic, level: otherLevel, subject: "maths" }), null);
    assert.equal(referenceNotes({ topic, level, subject: "physics" }), null);
  }
  assert.ok(referenceNotes({ topic: "Fractions", level: "foundation", subject: "maths" }));
  assert.equal(referenceNotes({ topic: "Cell structure", level: "standard", subject: "science" }).subject, "biology");
  assert.equal(referenceNotes({ topic: "Fractions", level: "standard", subject: "science" }), null);
});

test("reference notes and worked example are included in a local download", () => {
  const text = formatNotesMarkdown({ selection: { topic: "Fractions", subject: "maths", level: "standard" } });
  assert.match(text, /## Get It\? reference notes/);
  assert.match(text, /### Worked example/);
  assert.match(text, /11\/12/);
  assert.match(text, /Curriculum scope reference/);
});
