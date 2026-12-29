const $ = (id) => document.getElementById(id);
function node(tag, text = "", className = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  if (className) element.className = className;
  return element;
}

export function questionMark(question) {
  const score = question.after?.score ?? 0;
  const maximum = question.max_score ?? question.after?.max_score ?? 1;
  const full = score >= maximum;
  return { label: `${score}/${maximum} marks`, kind: full ? "yes" : score > 0 ? "partial" : "no", full };
}

export function renderRubric(question) {
  if (!question.mark_points?.length) return null;
  const list = node("ul", "", "rubric-list");
  const earned = new Set(question.after?.earned_points || []);
  question.mark_points.forEach((point, index) => {
    const item = node("li", `${earned.has(index) ? "Awarded" : "Not awarded"} · ${point}`);
    list.append(item);
  });
  return list;
}

export function renderTopicBests(progression, subjectName, levelName, totals) {
  const topics = Array.isArray(progression) ? progression : [];
  $("profile-topic-bests").hidden = !topics.length;
  const points = totals?.points ?? topics.reduce((sum, t) => sum + t.best_score, 0);
  const count = totals?.topics ?? topics.length;
  $("profile-points").textContent = topics.length
    ? `${points} overall points · ${count} completed ${count === 1 ? "topic" : "topics"}${count > topics.length ? ` · Showing ${topics.length} recent topics` : ""}` : "";
  $("topic-bests-list").replaceChildren(...topics.map((topic) =>
    node("li", `${topic.topic} · ${subjectName(topic.subject)} · ${levelName(topic.level)} — ${topic.best_score}/${topic.total} marks`)));
}

export function renderLeaderboard(entries, subjectName, levelName) {
  const list = $("leaderboard-list");
  list.replaceChildren(...entries.map((entry, index) => {
    const row = node("li"), detail = node("div");
    detail.append(node("strong", entry.bot_name), node("span", entry.points == null
      ? `Previous check · ${entry.score}/${entry.total} marks`
      : `${entry.topics_completed} ${entry.topics_completed === 1 ? "topic" : "topics"} completed · Highest topic score: ${entry.best_score}/${entry.total}`));
    if (entry.points != null) detail.append(node("span", `Recent best: ${entry.topic} · ${levelName(entry.level)}`));
    row.append(node("span", String(index + 1), "rank"), detail,
      node("b", entry.points == null ? "Legacy" : `${entry.points} pts`));
    return row;
  }));
}

export function renderProgress(progression) {
  const host = $("result-progress");
  if (!progression) { host.textContent = ""; return; }
  const p = progression;
  host.textContent = `${p.points_gained > 0 ? `+${p.points_gained} points earned` : "No new points this check"} · Topic best: ${p.previous_best} → ${p.best_score}/${p.total} · Overall: ${p.points} points across ${p.topics_completed} ${p.topics_completed === 1 ? "topic" : "topics"}.`;
}
