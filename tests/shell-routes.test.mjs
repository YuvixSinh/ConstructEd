import test from "node:test";
import assert from "node:assert/strict";
import { DESTINATIONS, shellHash, parseShellHash, screenDestination } from "../static/shell-routes.js";
import { buildNotesHash, parseNotesHash, buildToolsHash, parseToolsHash } from "../static/notes-route.js";

test("workspace routes round trip without consuming topic links", () => {
  assert.equal(parseShellHash(""), "home");
  for (const destination of DESTINATIONS) {
    const hash = shellHash(destination);
    assert.equal(parseShellHash(hash), destination);
    assert.equal(parseNotesHash(hash), null);
    assert.equal(parseToolsHash(hash), null);
  }
  assert.equal(parseShellHash("#/unknown"), null);
  assert.throws(() => shellHash("unknown"));
  const topic = { subject: "maths", level: "standard", topic: "Linear equations" };
  assert.equal(parseShellHash(buildNotesHash(topic)), null);
  assert.deepEqual(parseNotesHash(buildNotesHash(topic)), topic);
  for (const mode of ["practice", "outcome", "belief", "authored", "taught", "working", "challenge", "diagnostic"]) {
    const hash = buildToolsHash(topic, mode);
    assert.equal(parseShellHash(hash), null);
    assert.deepEqual(parseToolsHash(hash), { selection: topic, mode });
  }
});

test("workspace highlights distinguish teaching, notes and independent practice", () => {
  assert.equal(screenDestination("start", "choose"), "home");
  assert.equal(screenDestination("start", "teach"), "teach");
  assert.equal(screenDestination("teach"), "teach");
  assert.equal(screenDestination("learn"), "learn");
  assert.equal(screenDestination("library"), "notes");
  assert.equal(screenDestination("notes"), "notes");
  assert.equal(screenDestination("notes", "choose", "practice"), "learn");
  assert.equal(screenDestination("notes", "choose", "belief"), "progress");
  assert.equal(screenDestination("linear-working"), "learn");
  assert.equal(screenDestination("settings"), "settings");
});
