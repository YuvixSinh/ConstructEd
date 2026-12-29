import test from "node:test";
import assert from "node:assert/strict";
import { validBotName, suggestedName } from "../static/welcome.js";

test("welcome names follow the bot naming rules", () => {
  assert.equal(validBotName("  Ada Lovelace  "), true);
  assert.equal(validBotName("Éloïse-2"), true);
  for (const name of ["", "   ", "a".repeat(25), "Hello!"]) assert.equal(validBotName(name), false);
  assert.equal(validBotName(suggestedName()), true);
});
