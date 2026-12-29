import test from "node:test";
import assert from "node:assert/strict";
import { buildNotesHash, parseNotesHash, buildToolsHash, parseToolsHash } from "../static/notes-route.js";

test("notes routes round-trip custom topic text without treating it as URL structure", () => {
  const selection = { subject: "other", level: "challenge", topic: "Energy / matter #1 · naïve 50%" };
  const hash = buildNotesHash(selection);
  assert.ok(hash.startsWith("#notes/"));
  assert.deepEqual(parseNotesHash(hash), selection);
});

test("study tools have separate validated routes from topic notes", () => {
  const selection = { subject: "maths", level: "standard", topic: "Fractions / 1" };
  for (const mode of ["practice", "outcome", "belief"]) {
    const hash = buildToolsHash(selection, mode);
    assert.equal(parseNotesHash(hash), null);
    assert.deepEqual(parseToolsHash(hash), { selection, mode });
  }
  assert.equal(parseToolsHash("#study-tools/unknown/maths/standard/Fractions"), null);
  assert.equal(parseToolsHash("#study-tools/practice/maths/invalid/Fractions"), null);
});

test("notes routes reject incomplete, malformed and unrelated hashes", () => {
  for (const hash of ["", "#home", "#notes", "#notes/maths/standard", "#notes/maths/standard/%E0%A4%A",
    "#notes/maths/standard/", "#notes/maths/unknown/Fractions", "#notes/unknown/standard/Fractions"]) {
    assert.equal(parseNotesHash(hash), null, hash);
  }
});
