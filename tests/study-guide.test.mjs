import test from "node:test";
import assert from "node:assert/strict";
import { studyGuidePath } from "../static/study-guide.js";
import { formatNotesMarkdown } from "../static/notes-export.js";

test("study guide paths encode the selected curriculum scope", () => {
  const path = studyGuidePath({ topic: "Linear equations", subject: "maths", level: "standard" });
  const url = new URL(path, "https://example.org");
  assert.equal(url.searchParams.get("topic"), "Linear equations");
  assert.equal(url.searchParams.get("subject"), "maths");
  assert.equal(studyGuidePath({ topic: "Cells" }), null);
});

test("download includes a saved generated guide and its worked example", () => {
  const guide = { title: "Cells", sections: [{ heading: "Structures", points: ["Cells have membranes."] }],
    worked_example: { question: "What encloses a cell?", steps: ["Identify the boundary."], answer: "A membrane." },
    common_mistake: { mistake: "All cells have walls.", correction: "Animal cells lack cell walls." } };
  const markdown = formatNotesMarkdown({ selection: { topic: "Cells", subject: "biology", level: "standard" }, guide });
  for (const part of ["## Curriculum study guide", "### Structures", "A membrane.", "Animal cells lack cell walls."]) {
    assert.ok(markdown.includes(part));
  }
});
