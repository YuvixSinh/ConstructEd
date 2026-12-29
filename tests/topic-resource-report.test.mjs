import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

test("resource coverage report reconciles its totals", () => {
  const script = fileURLToPath(new URL("../tools/topic-resource-report.mjs", import.meta.url));
  const report = JSON.parse(execFileSync(process.execPath, [script, "--json", "--missing", "--missing-selected"], { encoding: "utf8" }));
  const { topics, selectedLevel, relatedLevelOnly, bothTypes, studyOnly, practiceOnly, noLinks } = report.totals;
  assert.equal(topics, selectedLevel + relatedLevelOnly + noLinks);
  assert.equal(topics, bothTypes + studyOnly + practiceOnly + noLinks);
  assert.equal(bothTypes, topics, "Every catalogue topic should have study and practice resources.");
  assert.equal(report.missing.length, studyOnly + practiceOnly + noLinks);
  assert.equal(Object.values(report.subjects).reduce((sum, row) => sum + row.topics, 0), topics);
  assert.equal(report.missingSelected.length, topics - report.totals.bothSelected);
  assert.ok(report.totals.bothSelected <= report.totals.selectedStudy);
  assert.ok(report.totals.bothSelected <= report.totals.selectedPractice);
  assert.ok(report.totals.selectedStudy <= report.totals.selectedLevel);
  assert.ok(report.totals.selectedPractice <= report.totals.selectedLevel);
});
