export function searchNoteTopics(catalogue, personal, query, levelName = (value) => value, subjectName = (value) => value) {
  const normalize = (value) => String(value || "").toLocaleLowerCase().trim().replace(/\s+/g, " ");
  const term = normalize(query);
  if (term.length < 2) return [];
  const found = new Map();
  for (const topic of [...catalogue, ...personal]) {
    if (!topic.topic || !topic.subject || !topic.level) continue;
    const id = [topic.subject, topic.level, normalize(topic.topic)].join("\u0000");
    if (!found.has(id)) found.set(id, topic);
  }
  const words = term.split(" ");
  return [...found.values()].map((topic) => {
    const title = normalize(topic.topic);
    const searchable = normalize([title, subjectName(topic.subject), levelName(topic.level), ...(topic.aliases || [])].join(" "));
    const score = title === term ? 0 : title.startsWith(term) ? 1 : title.includes(term) ? 2
      : words.every((word) => searchable.includes(word)) ? 3 : 4;
    return { topic, score };
  }).filter(({ score }) => score < 4)
    .sort((a, b) => a.score - b.score || a.topic.topic.localeCompare(b.topic.topic)
      || a.topic.subject.localeCompare(b.topic.subject) || a.topic.level.localeCompare(b.topic.level))
    .map(({ topic }) => topic);
}
