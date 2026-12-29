const subjects = new Set(["maths", "science", "biology", "chemistry", "physics", "computing", "english", "history", "geography", "other"]);
const levels = new Set(["foundation", "standard", "challenge"]);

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
