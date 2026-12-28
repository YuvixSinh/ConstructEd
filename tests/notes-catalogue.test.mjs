import test from "node:test";
import assert from "node:assert/strict";
import { mergeTopics, selectCatalogueTopics } from "../static/notes-sidebar.js";

test("catalogue topics include saved custom topics without duplicates", () => {
  const catalogue = [{ topic: "Fractions", focus: "Fraction calculations" }, { topic: "Angles" }];
  const saved = [{ topic: "fractions", node_count: 3 }, { topic: "Custom topic", node_count: 2 }];
  const result = mergeTopics(catalogue, saved);
  assert.deepEqual(result.map((entry) => entry.topic), ["Angles", "Custom topic", "Fractions"]);
  assert.equal(result.find((entry) => entry.topic === "Fractions").node_count, 3);
  assert.equal(result.find((entry) => entry.topic === "Angles").node_count, 0);
});

test("aggregate catalogue results stay in their own subject branches", () => {
  const catalogue = [{ topic: "Cells", subject: "biology" }, { topic: "Forces", subject: "physics" }];
  assert.deepEqual(selectCatalogueTopics(catalogue, "other"), []);
  assert.deepEqual(selectCatalogueTopics(catalogue, "biology"), [catalogue[0]]);
});
