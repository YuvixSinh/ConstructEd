import test from "node:test";
import assert from "node:assert/strict";
import { formatPilotPrice } from "../static/pilot-checkout.js";

test("pilot prices are displayed as one fixed GBP amount", () => {
  assert.equal(formatPilotPrice(400), "£4.00");
  assert.equal(formatPilotPrice(499), "£4.99");
  for (const value of [0, -1, 1.5, NaN, "400"]) assert.throws(() => formatPilotPrice(value));
});
