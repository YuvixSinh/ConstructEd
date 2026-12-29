import { HUMANITIES_GAP_TOPIC_RESOURCES } from "./topic-resources-humanities-gaps.js";
import { LANGUAGE_PAIR_RESOURCES } from "./topic-resources-language-pairs.js";
import { SCIENCE_GAP_RESOURCES } from "./topic-resources-science-gaps.js";
import { LANGUAGE_GAP_RESOURCES } from "./topic-resources-language-gaps.js";
import { SCIENCE_TOPIC_RESOURCES } from "./topic-resources-science.js";
import { GCSE_TOPIC_RESOURCES } from "./topic-resources-gcse.js";
import { EXTRA_TOPIC_RESOURCES } from "./topic-resources-extra.js";

// Match only the catalogue topic, subject and level. A loose keyword match
// could send a learner to a different subject or qualification.
const normalize = (value) => String(value || "").trim().toLocaleLowerCase().replace(/\s+/g, " ");
const key = ({ subject, level, topic }) => [subject, level, topic].map(normalize).join("\u0000");
const entries = new Map();
for (const entry of [...SCIENCE_TOPIC_RESOURCES, ...GCSE_TOPIC_RESOURCES, ...EXTRA_TOPIC_RESOURCES, ...LANGUAGE_GAP_RESOURCES, ...SCIENCE_GAP_RESOURCES, ...LANGUAGE_PAIR_RESOURCES, ...HUMANITIES_GAP_TOPIC_RESOURCES]) {
  const id = key(entry);
  entries.set(id, [...(entries.get(id) || []), ...entry.resources]);
}

const resourceKind = (resource) => /^(practice|worksheet)/i.test(resource.type) ? "practice" : "notes";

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
  const result = [...(entries.get(key(selection)) || [])];
  const urls = new Set(result.map((resource) => resource.url));
  const kinds = new Set(result.map(resourceKind));
  for (const [level, levelHint] of alternatives[normalize(selection.level)] || []) {
    if (kinds.size >= 2) break;
    const related = entries.get(key({ ...selection, level })) || [];
    const missing = new Set(related.map(resourceKind).filter((kind) => !kinds.has(kind)));
    for (const resource of related) {
      if (!missing.has(resourceKind(resource)) || urls.has(resource.url)) continue;
      const hint = relatedLevelHint(resource, normalize(selection.level), levelHint);
      const { levelHint: previousHint, ...base } = resource;
      result.push(hint ? { ...base, levelHint: hint } : base);
      urls.add(resource.url);
    }
    for (const resource of result) kinds.add(resourceKind(resource));
  }
  return result.filter((resource, index) => result.findIndex((other) => other.url === resource.url) === index)
    .sort((a, b) => Number(resourceKind(a) === "practice") - Number(resourceKind(b) === "practice"));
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
      detail.textContent = [resource.provider, resource.type, resource.board, resource.levelHint, resource.access].filter(Boolean).join(" · ");
      item.append(link, detail);
      list.append(item);
    }
    section.append(list);
    const kinds = new Set(resources.map(resourceKind));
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
