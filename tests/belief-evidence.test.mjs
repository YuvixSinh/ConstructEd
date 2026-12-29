import test from "node:test";
import assert from "node:assert/strict";
import { createLinearWorkingAction, turnLink } from "../static/belief-evidence.js";

test("saved turn links preserve the profile, original turn and topic", () => {
  const link = new URL(turnLink({ brain_id: "brain", message_id: "m1" }, "profile",
    { subject: "maths", level: "standard", topic: "Linear equations" }), "https://example.test");
  assert.equal(link.pathname, "/static/belief-turn.html");
  assert.equal(link.searchParams.get("brain_id"), "brain");
  assert.equal(link.searchParams.get("message_id"), "m1");
  assert.equal(link.searchParams.get("topic"), "Linear equations");
  assert.equal(link.searchParams.get("profile_id"), "profile");
});

test("typed working is scoped to GCSE maths linear equations", () => {
  assert.equal(createLinearWorkingAction({ subject: "maths", level: "challenge", topic: "Linear equations" }), null);
  assert.equal(createLinearWorkingAction({ subject: "english", level: "standard", topic: "Linear equations" }), null);
  assert.equal(createLinearWorkingAction({ subject: "maths", level: "standard", topic: "Fractions" }), null);
});
