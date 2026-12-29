import { readFileSync } from "node:fs";
import { topicResources } from "../static/topic-resources.js";

const rows = (path) => readFileSync(new URL(path, import.meta.url), "utf8")
  .split(/\r?\n/).filter((row) => row && !row.startsWith("#")).map((row) => row.split("|"));
const normalize = (value) => value.normalize("NFKC").toLocaleLowerCase().match(/[\p{L}\p{N}]+/gu)?.join(" ") || "";
const topics = new Map();
function add(subject, level, topic) {
  const key = [subject, level, normalize(topic)].join("\u0000");
  if (!topics.has(key)) topics.set(key, { subject, level, topic });
}
for (const [subject, topic] of rows("../app/data/curriculum.psv")) {
  for (const level of ["foundation", "standard", "challenge"]) {
    if (topic !== "Differentiation" || level === "challenge") add(subject, level, topic);
  }
}
for (const [subject, levels, topic] of rows("../app/data/catalogue_topics.psv")) {
  for (const level of levels) add(subject, { F: "foundation", S: "standard", C: "challenge" }[level], topic);
}

const totals = { topics: 0, selectedLevel: 0, relatedLevelOnly: 0, bothTypes: 0, studyOnly: 0, practiceOnly: 0, noLinks: 0,
  selectedStudy: 0, selectedPractice: 0, bothSelected: 0 };
const subjects = {};
const missing = [];
const missingSelected = [];
for (const topic of topics.values()) {
  const links = topicResources(topic);
  const practice = links.some((link) => /^(practice|worksheet|lesson and practice|notes and practice)/i.test(link.type));
  const study = links.some((link) => !/^(practice|worksheet)/i.test(link.type));
  const selected = links.some((link) => !link.levelHint);
  const selectedStudy = links.some((link) => !link.levelHint && !/^(practice|worksheet)/i.test(link.type));
  const selectedPractice = links.some((link) => !link.levelHint && /^(practice|worksheet|lesson and practice|notes and practice)/i.test(link.type));
  const category = study && practice ? "bothTypes" : study ? "studyOnly" : practice ? "practiceOnly" : "noLinks";
  const counts = subjects[topic.subject] ||= { ...Object.fromEntries(Object.keys(totals).map((key) => [key, 0])) };
  for (const group of [totals, counts]) {
    group.topics++;
    group[category]++;
    if (links.length) group[selected ? "selectedLevel" : "relatedLevelOnly"]++;
    if (selectedStudy) group.selectedStudy++;
    if (selectedPractice) group.selectedPractice++;
    if (selectedStudy && selectedPractice) group.bothSelected++;
  }
  if (!study || !practice) missing.push({ ...topic, missingStudy: !study, missingPractice: !practice });
  if (!selectedStudy || !selectedPractice) missingSelected.push({ ...topic, missingStudy: !selectedStudy, missingPractice: !selectedPractice });
}
if (process.argv.includes("--json")) {
  process.stdout.write(JSON.stringify({ totals, subjects, ...(process.argv.includes("--missing") ? { missing } : {}),
    ...(process.argv.includes("--missing-selected") ? { missingSelected } : {}) }, null, 2) + "\n");
} else {
  process.stdout.write("Topic resource coverage\n" + JSON.stringify(totals, null, 2) + "\n");
  for (const [subject, counts] of Object.entries(subjects)) process.stdout.write(subject + " " + JSON.stringify(counts) + "\n");
  if (process.argv.includes("--missing")) {
    for (const item of missing) process.stdout.write([item.subject, item.level, item.topic,
      item.missingStudy ? "missing study link" : "", item.missingPractice ? "missing practice link" : ""].filter(Boolean).join(" | ") + "\n");
  }
  if (process.argv.includes("--missing-selected")) {
    for (const item of missingSelected) process.stdout.write([item.subject, item.level, item.topic,
      item.missingStudy ? "missing selected-level study" : "", item.missingPractice ? "missing selected-level practice" : ""].filter(Boolean).join(" | ") + "\n");
  }
}
