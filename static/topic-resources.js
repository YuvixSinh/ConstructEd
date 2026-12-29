import { HISTORY_PRACTICE_TOPIC_RESOURCES } from "./topic-resources-history-practice.js";
import { LITERARY_ANALYSIS_RESOURCES } from "./topic-resources-literary-analysis.js";
import { SCIENCE_PRACTICE_RESOURCES } from "./topic-resources-science-practice.js";
import { HISTORY_EXTENDED_TOPIC_RESOURCES } from "./topic-resources-history-extended.js";
import { LANGUAGE_COVERAGE_RESOURCES } from "./topic-resources-language-coverage.js";
import { HUMANITIES_GAP_TOPIC_RESOURCES } from "./topic-resources-humanities-gaps.js";
import { LANGUAGE_PAIR_RESOURCES } from "./topic-resources-language-pairs.js";
import { SCIENCE_GAP_RESOURCES } from "./topic-resources-science-gaps.js";
import { LANGUAGE_GAP_RESOURCES } from "./topic-resources-language-gaps.js";
import { SCIENCE_TOPIC_RESOURCES } from "./topic-resources-science.js";
import { GCSE_TOPIC_RESOURCES } from "./topic-resources-gcse.js";
import { EXTRA_TOPIC_RESOURCES } from "./topic-resources-extra.js";
import { EXTRA_CHEMISTRY_PHYSICS_RESOURCES } from "./resources-extra-chemistry-physics.js";
import { EXTRA_HISTORY_GEOGRAPHY_RESOURCES } from "./resources-extra-history-geography.js";
import { EXTRA_MATHS_BIOLOGY_RESOURCES } from "./resources-extra-maths-biology.js";
import { MATHS_LEVEL_RESOURCES } from "./topic-resources-maths-levels.js";
import { SOCIAL_SUBJECT_RESOURCES } from "./topic-resources-social.js";
import { languageResources } from "./topic-resources-languages.js";

// Match only the catalogue topic, subject and level. A loose keyword match
// could send a learner to a different subject or qualification.
const normalize = (value) => String(value || "").trim().toLocaleLowerCase().replace(/\s+/g, " ");
const key = ({ subject, level, topic }) => [subject, level, topic].map(normalize).join("\u0000");
const entries = new Map();
for (const entry of [...SCIENCE_TOPIC_RESOURCES, ...GCSE_TOPIC_RESOURCES, ...EXTRA_TOPIC_RESOURCES, ...LANGUAGE_GAP_RESOURCES, ...SCIENCE_GAP_RESOURCES, ...LANGUAGE_PAIR_RESOURCES, ...HUMANITIES_GAP_TOPIC_RESOURCES, ...LANGUAGE_COVERAGE_RESOURCES, ...HISTORY_EXTENDED_TOPIC_RESOURCES, ...SCIENCE_PRACTICE_RESOURCES, ...HISTORY_PRACTICE_TOPIC_RESOURCES, ...LITERARY_ANALYSIS_RESOURCES, ...EXTRA_CHEMISTRY_PHYSICS_RESOURCES, ...EXTRA_HISTORY_GEOGRAPHY_RESOURCES, ...EXTRA_MATHS_BIOLOGY_RESOURCES, ...MATHS_LEVEL_RESOURCES, ...SOCIAL_SUBJECT_RESOURCES, ...languageResources]) {
  const id = key(entry);
  entries.set(id, [...(entries.get(id) || []), ...entry.resources]);
}

const resourceKinds = (resource) => /^(lesson|notes) and practice/i.test(resource.type) ? ["notes", "practice"]
  : /^(practice|worksheet)/i.test(resource.type) ? ["practice"] : ["notes"];
const resourceKind = (resource) => resourceKinds(resource).length === 1 && resourceKinds(resource)[0] === "practice" ? "practice" : "notes";

function combineResources(resources) {
  const byUrl = new Map();
  for (const resource of resources) {
    const previous = byUrl.get(resource.url);
    if (!previous) { byUrl.set(resource.url, resource); continue; }
    const kinds = new Set([...resourceKinds(previous), ...resourceKinds(resource)]);
    if (kinds.size === 2 && resourceKinds(previous).length === 1) {
      byUrl.set(resource.url, { ...resource, ...previous, type: "Notes and practice",
        scopeHint: previous.scopeHint || resource.scopeHint });
    }
  }
  return [...byUrl.values()];
}

function relatedLevelHint(resource, target, fallback) {
  const board = resource.board || "";
  const actual = /a[ -]?level/i.test(board) ? "challenge" : /gcse|igcse/i.test(board) ? "standard" : /ks3/i.test(board) ? "foundation" : null;
  if (!actual) return resource.levelHint || fallback;
  if (actual === target) return undefined;
  if (actual === "challenge") return "A level extension";
  if (actual === "standard") return target === "foundation" ? "GCSE extension" : "GCSE recap";
  return "KS3 recap";
}

export function topicResources(selection) {
  const alternatives = {
    foundation: [["standard", "GCSE extension"], ["challenge", "A level extension"]],
    standard: [["foundation", "KS3 recap"], ["challenge", "A level extension"]],
    challenge: [["standard", "GCSE recap"], ["foundation", "KS3 recap"]],
  };
  const target = normalize(selection.level);
  const result = combineResources(entries.get(key(selection)) || []).map((resource) => {
    if (resource.levelHint) return resource;
    const hint = relatedLevelHint(resource, target);
    return hint ? { ...resource, levelHint: hint } : resource;
  });
  const urls = new Set(result.map((resource) => resource.url));
  const kinds = new Set(result.flatMap(resourceKinds));
  for (const [level, levelHint] of alternatives[normalize(selection.level)] || []) {
    if (kinds.size >= 2) break;
    const related = entries.get(key({ ...selection, level })) || [];
    const missing = new Set(related.flatMap(resourceKinds).filter((kind) => !kinds.has(kind)));
    for (const resource of related) {
      if (!resourceKinds(resource).some((kind) => missing.has(kind)) || urls.has(resource.url)) continue;
      const hint = relatedLevelHint(resource, normalize(selection.level), levelHint);
      const { levelHint: previousHint, ...base } = resource;
      result.push(hint ? { ...base, levelHint: hint } : base);
      urls.add(resource.url);
    }
    for (const resource of result) for (const kind of resourceKinds(resource)) kinds.add(kind);
  }
  return result.filter((resource, index) => result.findIndex((other) => other.url === resource.url) === index)
    .sort((a, b) => Number(resourceKind(a) === "practice") - Number(resourceKind(b) === "practice"));
}

// Broad computing topics can use explicitly named subtopics when a whole-topic
// page is unavailable. Keep the scope visible beside each destination.
const relatedComputingTopics = {
  "Programming": "Programming constructs",
  "Databases": "Relational databases",
  "Algorithms": "Binary search",
  "Boolean logic": "Logic gates",
};
for (const [topic, relatedTopic] of Object.entries(relatedComputingTopics)) {
  for (const level of ["foundation", "standard", "challenge"]) {
    const selection = { subject: "computing", level, topic };
    const id = key(selection);
    const existing = entries.get(id) || [];
    const kinds = new Set(existing.flatMap(resourceKinds));
    const related = topicResources({ ...selection, topic: relatedTopic });
    const additions = related.filter((resource) => resourceKinds(resource).some((kind) => !kinds.has(kind)))
      .map((resource) => ({ ...resource, scopeHint: `Related subtopic · ${relatedTopic}` }));
    if (additions.length) entries.set(id, [...existing, ...additions]);
  }
}

export function createTopicResources(selection) {
  const section = document.createElement("section");
  section.className = "revision-section topic-resources";
  const heading = document.createElement("h2");
  heading.textContent = "External revision resources";
  section.append(heading);
  const resources = topicResources(selection);
  const description = document.createElement("p");
  description.className = "small";
  description.textContent = resources.length
    ? "Links cover the named topic or a related subtopic. Check the exam board and tier before using them. Links open in a new tab."
    : "No verified external links for this topic and level yet.";
  section.append(description);
  if (resources.length) {
    const list = document.createElement("ul");
    list.className = "topic-resource-list";
    for (const resource of resources) {
      const item = document.createElement("li");
      const link = document.createElement("a");
      link.href = resource.url;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      link.textContent = resource.title || resource.type;
      const detail = document.createElement("span");
      detail.className = "small";
      detail.textContent = [resource.provider, resource.type, resource.board, resource.levelHint, resource.scopeHint, resource.access].filter(Boolean).join(" · ");
      item.append(link, detail);
      list.append(item);
    }
    section.append(list);
    const kinds = new Set(resources.flatMap(resourceKinds));
    if (kinds.size < 2) {
      const missing = document.createElement("p");
      missing.className = "small";
      missing.textContent = kinds.has("practice")
        ? "No verified revision notes link yet. You can add your own below."
        : "No verified practice questions link yet. You can add your own below.";
      section.append(missing);
    }
  }
  return section;
}
