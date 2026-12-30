import { SUBJECTS } from "./subjects.js";
const subjects = new Set(SUBJECTS);
const levels = new Set(["foundation", "standard", "challenge"]);
const toolModes = new Set(["practice", "outcome", "belief", "authored", "taught", "working", "challenge", "diagnostic"]);

export function buildNotesHash({ subject, level, topic }) {
  return `#notes/${encodeURIComponent(subject)}/${encodeURIComponent(level)}/${encodeURIComponent(topic)}`;
}

export function parseNotesHash(hash) {
  const parts = hash.split("/");
  if (parts.length !== 4 || parts[0] !== "#notes") return null;
  try {
    const [subject, level, topic] = parts.slice(1).map(decodeURIComponent);
    if (!subjects.has(subject) || !levels.has(level) || !topic.trim() || topic.length > 80) return null;
    return { subject, level, topic };
  } catch { return null; }
}

export function buildToolsHash(selection, mode) {
  if (!toolModes.has(mode)) throw new Error("Unknown study tool");
  return buildNotesHash(selection).replace("#notes/", `#study-tools/${mode}/`);
}

export function parseToolsHash(hash) {
  const [, mode, ...parts] = hash.split("/");
  if (!hash.startsWith("#study-tools/") || !toolModes.has(mode)) return null;
  const selection = parseNotesHash("#notes/" + parts.join("/"));
  return selection ? { selection, mode } : null;
}
