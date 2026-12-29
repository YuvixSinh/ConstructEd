import test from "node:test";
import assert from "node:assert/strict";
import { buildNotesHash, parseNotesHash } from "../static/notes-route.js";

test("notes routes round-trip custom topic text without treating it as URL structure", () => {
  const selection = { subject: "other", level: "challenge", topic: "Energy / matter #1 · naïve 50%" };
  const hash = buildNotesHash(selection);
  assert.ok(hash.startsWith("#notes/"));
  assert.deepEqual(parseNotesHash(hash), selection);
});

test("notes routes reject incomplete, malformed and unrelated hashes", () => {
  for (const hash of ["", "#home", "#notes", "#notes/maths/standard", "#notes/maths/standard/%E0%A4%A",
    "#notes/maths/standard/", "#notes/maths/unknown/Fractions", "#notes/unknown/standard/Fractions"]) {
    assert.equal(parseNotesHash(hash), null, hash);
  }
});
