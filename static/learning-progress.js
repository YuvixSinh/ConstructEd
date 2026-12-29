import { formatOutcomeDate, loadOutcomeCatalogue } from "./outcome-checks.js";

export function outcomeScoreLines(scores = {}) {
  const labels = { baseline: "Before study", immediate: "After study", delayed: "Seven-day follow-up" };
  return Object.entries(labels).filter(([stage]) => scores[stage]).map(([stage, label]) => {
    const result = scores[stage];
    return `${label} · ${result.score}/${result.total}`;
  });
}

// Read-only progress overview. All actions open existing study flows.
export function setupLearningProgress({ api, profileId, container, openReview, openTopic, openPractice, openBelief,
  subjectName = (x) => x, levelName = (x) => x }) {
  const host = typeof container === "string" ? document.getElementById(container) : container;
  if (!host) throw new Error("A progress container is required.");
  const node = (tag, text, cls) => {
    const element = document.createElement(tag);
    if (text !== undefined) element.textContent = text;
    if (cls) element.className = cls;
    return element;
  };
  const button = (label, action) => {
    const el = node("button", label, "secondary");
    el.type = "button";
    el.addEventListener("click", action);
    return el;
  };
  const date = (stamp) => {
    const value = new Date(stamp * 1000);
    const el = node("time", value.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }));
    el.dateTime = value.toISOString();
    return el;
  };
  const status = node("p", "", "small");
  status.setAttribute("role", "status");
  const body = node("div", undefined, "learning-progress-content");
  const retry = button("Refresh progress", () => refresh());
  host.replaceChildren(status, body, retry);
  let run = 0;

  function showAvailableChecks(data) {
    if (!openTopic || !data.topics?.length) return;
    const section = node("details", undefined, "revision-section");
    section.append(node("summary", "Explore available independent checks"));
    section.append(node("p", "These original question banks are ready to use. Other curriculum topics can be prepared from their notes pages.", "small"));
    for (const level of ["foundation", "standard", "challenge"]) {
      const group = node("ul");
      section.append(node("h3", levelName(level)), group);
      for (const topic of data.topics.filter((item) => item.level === level)
        .sort((a, b) => a.subject.localeCompare(b.subject) || a.topic.localeCompare(b.topic))) {
        const row = node("li");
        row.append(button(`${subjectName(topic.subject)} · ${topic.topic}`, () => openTopic(topic)));
        group.append(row);
      }
    }
    body.append(section);
  }

  function render(data) {
    body.replaceChildren();
    const summary = data.summary;
    const stats = node("dl", undefined, "learning-progress-summary");
    for (const [label, value] of [
      ["Saved topics", summary.saved_topics], ["Reviews due", summary.reviews_due],
      ["Self-rated reviews completed", summary.reviews_completed],
      ["Taught-note practice attempts", summary.practice_attempts],
      ["Topics practised from taught notes", summary.practiced_topics],
      ["Worked practice attempts", summary.worked_practice_attempts || 0],
      ["Worked practice topics", summary.worked_practice_topics || 0],
      ["Bot knowledge checks completed by topic", summary.bot_assessed_topics],
    ]) {
      const pair = node("div");
      pair.append(node("dt", label), node("dd", String(value)));
      stats.append(pair);
    }
    body.append(node("h2", "Progress summary"), stats,
      node("p", "Taught-note practice can contain mistakes from the notes. Worked practice uses original questions. Reviews are self-rated. Bot checks measure the bot’s answers.", "small"));
    if (data.belief_followups?.length && openBelief) {
      const section = node("section", undefined, "revision-section"), list = node("ul");
      section.append(node("h2", "Focused follow-ups due"),
        node("p", "Revisit a previously checked idea with a fresh question. Feedback remains separate from your bot's score.", "small"));
      for (const item of data.belief_followups) {
        const row = node("li");
        row.append(node("strong", item.topic), node("p", `${subjectName(item.subject)} · ${levelName(item.level)}`, "small"),
          button("Open idea follow-up", () => openBelief(item)));
        list.append(row);
      }
      section.append(list); body.append(section);
    }
    if (data.outcome_checks?.length) {
      const section = node("section", undefined, "revision-section");
      section.append(node("h2", "Independent learning checks"));
      section.append(node("p", "Scores describe these questions only. The forms have not been independently equated, and results do not establish exam grades or the effect of studying.", "small"));
      const list = node("ul");
      const appendCheck = (check) => {
        const row = node("li");
        const marks = outcomeScoreLines(check.scores).join(" · ");
        row.append(node("strong", check.topic.topic), node("p", `${levelName(check.topic.level)} · ${marks || "No scores yet"}`, "small"));
        if (check.phase === "waiting") row.append(node("p", `Follow-up opens ${formatOutcomeDate(check.due_at)}.`, "small"));
        if (openTopic) row.append(button("Open learning check", () => openTopic(check.topic)));
        list.append(row);
      };
      data.outcome_checks.forEach(appendCheck);
      let cursor = data.outcome_next_cursor;
      const current = run;
      if (cursor) {
        const message = node("p", "", "small");
        message.setAttribute("role", "status");
        const more = button("Load older checks", async () => {
          if (!cursor || more.disabled) return;
          more.disabled = true;
          message.textContent = "Loading older checks…";
          try {
            const page = await api(`/profiles/${encodeURIComponent(profileId)}/outcome-checks?limit=20&cursor=${encodeURIComponent(cursor)}`, undefined, "GET");
            if (current !== run) return;
            page.checks.forEach(appendCheck);
            cursor = page.next_cursor;
            message.textContent = cursor ? "Older checks loaded." : "All checks are shown.";
            if (!cursor) more.hidden = true;
          } catch {
            if (current === run) message.textContent = "Could not load older checks. Try again.";
          } finally {
            if (current === run) more.disabled = false;
          }
        });
        section.append(list, more, message);
      } else {
        section.append(list);
      }
      body.append(section);
    }
    if (data.next_review) {
      const next = data.next_review;
      const section = node("section", undefined, "revision-section");
      section.append(node("h2", "Next review"), node("p", `${next.topic} · ${subjectName(next.subject)} · ${levelName(next.level)}`));
      const when = node("p", next.due ? "Ready now" : "Scheduled for ", "small");
      if (!next.due) when.append(date(next.due_at));
      section.append(when);
      if (openReview) section.append(button(next.due ? "Start review" : "Review early", () => openReview(next.topic_key)));
      body.append(section);
    }
    const topics = node("section", undefined, "revision-section");
    topics.append(node("h2", "Topic progress"));
    const list = node("ul");
    for (const topic of data.topics) {
      const row = node("li");
      row.append(node("strong", topic.topic), node("p", `${subjectName(topic.subject)} · ${levelName(topic.level)}`, "small"));
      const details = node("ul");
      if (topic.practice) {
        const p = topic.practice;
        details.append(node("li", `Taught-note practice · ${p.latest.score}/${p.latest.total} on latest attempt · ${p.attempts} ${p.attempts === 1 ? "attempt" : "attempts"} across saved versions`));
      }
      if (topic.worked_practice) {
        const p = topic.worked_practice;
        details.append(node("li", `Worked practice · ${p.latest.score}/${p.latest.total} on latest attempt · ${p.attempts} ${p.attempts === 1 ? "attempt" : "attempts"}`));
      }
      if (topic.review) {
        const r = topic.review;
        details.append(node("li", `Self-rated review · ${r.last_rating || "Not yet rated"}${r.due ? " · Due now" : ""}`));
      }
      if (topic.bot_assessment) {
        const a = topic.bot_assessment;
        details.append(node("li", `Bot knowledge check · Best ${a.best_score}/${a.total}`));
      }
      if (details.childNodes.length) row.append(details);
      const actions = node("div", undefined, "learning-progress-actions");
      if (openTopic && (topic.taught_at != null || topic.worked_practice)) {
        actions.append(button(topic.taught_at != null ? "Open notes" : "Open notes and worked practice", () => openTopic(topic)));
      }
      if (openPractice && topic.taught_at != null) actions.append(button("Open practice", () => openPractice(topic)));
      if (openReview && topic.review?.due_at != null) actions.append(button("Review topic", () => openReview(topic.topic_key)));
      if (actions.childNodes.length) row.append(actions);
      list.append(row);
    }
    topics.append(data.topics.length ? list : node("p", "No saved topic activity yet. Teach a topic to get started.", "small"));
    if (data.has_more) topics.append(node("p", "Showing the most recently active topics.", "small"));
    body.append(topics);
    const activity = node("section", undefined, "revision-section");
    activity.append(node("h2", "Recent activity"));
    const history = node("ol");
    const labels = { teaching: "Topic notes saved", learner_practice: "Taught-note practice", worked_practice: "Worked practice",
      self_rated_review: "Self-rated review", bot_assessment: "Bot best knowledge check" };
    for (const event of data.activity) {
      const row = node("li");
      const result = event.score != null ? ` · ${event.score}/${event.total}` : event.rating ? ` · ${event.rating}` : "";
      row.append(node("span", `${labels[event.kind] || "Activity"} · ${event.topic}${result} · `), date(event.at));
      history.append(row);
    }
    activity.append(data.activity.length ? history : node("p", "Activity will appear here as you study.", "small"));
    body.append(activity);
  }

  async function refresh() {
    const mine = ++run;
    status.textContent = "Loading progress…";
    retry.disabled = true;
    try {
      const data = await api(`/profiles/${encodeURIComponent(profileId)}/learning-progress`, undefined, "GET");
      if (mine !== run) return;
      render(data);
      status.textContent = "Progress updated.";
      loadOutcomeCatalogue(api).then((catalogue) => {
        if (mine === run) showAvailableChecks(catalogue);
      }).catch(() => {});
    } catch {
      if (mine === run) status.textContent = "Could not load progress. Refresh to try again.";
    } finally {
      if (mine === run) retry.disabled = false;
    }
  }
  return { refresh };
}
