import test from "node:test";
import assert from "node:assert/strict";
import { formatNotesMarkdown, notesFilename } from "../static/notes-export.js";

test("topic filenames are portable and bounded", () => {
  assert.equal(notesFilename("Café & fractions / notes"), "cafe-fractions-notes-notes.md");
  assert.equal(notesFilename("../"), "topic-notes.md");
  assert.ok(notesFilename("a".repeat(200)).length <= 79);
});

test("export includes current notes, connections and separately labelled annotations", () => {
  const text = formatNotesMarkdown({
    selection: { topic: "Fractions", subject: "maths", level: "standard" },
    revision: { revision: {
      sections: [{ heading: "Rules", points: [{ text: "Use a denominator", uncertain: true }] }],
      diagram: { nodes: [{ id: "a", label: "Part" }, { id: "b", label: "Whole" }],
        edges: [{ source: "a", target: "b", label: "belongs to" }, { source: "x", target: "b" }] },
    } },
    notes: { notes: [{ text: "Parts of a whole", status: "active",
      history: [{ op: "add", quote: "A whole has equal parts" }] }] },
    annotations: { annotations: [{ kind: "correction", text: "Check [example]\nagain" }] },
    resources: { links: [{ title: "Questions", kind: "practice_questions", url: "https://example.org/fractions.pdf" }] },
    curatedResources: [
      { title: "Fraction notes", provider: "Example", type: "Revision notes", board: "GCSE", url: "https://example.org/notes" },
      { title: "Invalid", url: "javascript:alert(1)" },
    ],
  });
  assert.match(text, /# Fractions/);
  assert.match(text, /Use a denominator \(needs review\)/);
  assert.match(text, /Part → belongs to → Whole/);
  assert.match(text, /Original taught ideas/);
  assert.match(text, /Teaching evidence · add · “A whole has equal parts”/);
  assert.match(text, /## Personal annotations/);
  assert.ok(text.includes("Correction — Check \\[example\\] again"));
  assert.ok(text.includes("[Questions](<https://example.org/fractions.pdf>)"));
  assert.ok(text.includes("[Fraction notes](<https://example.org/notes>)"));
  assert.ok(!text.includes("javascript:"));
});

test("falls back to taught ideas when no revision draft is available", () => {
  const text = formatNotesMarkdown({ selection: { topic: "Cells", subject: "biology", level: "standard" },
    notes: { notes: [{ text: "A cell", status: "doubted" }] } });
  assert.match(text, /## Taught ideas/);
  assert.match(text, /A cell \(needs review\)/);
});
