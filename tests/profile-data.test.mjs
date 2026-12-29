import test from "node:test";
import assert from "node:assert/strict";
import { deleteProfileData, forgetBrowserProfile, profileExportJson } from "../static/profile-data.js";

function storage(entries) {
  const values = new Map(Object.entries(entries));
  return { getItem: (key) => values.get(key) ?? null, removeItem: (key) => values.delete(key) };
}

test("export serialises the recognised profile format as JSON", () => {
  const data = { format: "constructed-profile-v1", profile_id: "p", lessons: [{ text: "A note" }] };
  assert.deepEqual(JSON.parse(profileExportJson(data)), data);
  assert.throws(() => profileExportJson({ detail: "Unavailable" }), /unrecognised/);
});

test("deletion only forgets the browser after the server confirms completion", async () => {
  const local = storage({ "gotit-profile": "p" }), session = storage({ gotit: "lesson" });
  const forget = () => forgetBrowserProfile("p", local, session);
  const failure = async () => { throw new Error("Deletion pending"); };
  await assert.rejects(deleteProfileData(failure, "p", forget), /pending/);
  await assert.rejects(deleteProfileData(async () => ({ ok: false }), "p", forget), /not confirmed/);
  assert.equal(local.getItem("gotit-profile"), "p");
  assert.equal(session.getItem("gotit"), "lesson");
  await deleteProfileData(async (path, body) => {
    assert.equal(path, "/profiles/p/data/delete");
    assert.deepEqual(body, { confirm: true });
    return { ok: true };
  }, "p", forget);
  assert.equal(local.getItem("gotit-profile"), null);
  assert.equal(session.getItem("gotit"), null);
});

test("a different browser profile is preserved and unavailable storage is tolerated", () => {
  const local = storage({ "gotit-profile": "new" });
  const session = storage({ gotit: "new-lesson" });
  forgetBrowserProfile("old", local, session);
  assert.equal(local.getItem("gotit-profile"), "new");
  assert.equal(session.getItem("gotit"), "new-lesson");
  assert.doesNotThrow(() => forgetBrowserProfile("old", undefined, undefined));
});
