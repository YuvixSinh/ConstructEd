import { formatOutcomeDate } from "./outcome-checks.js";

export function outcomeScoreLines(scores = {}) {
  const labels = { baseline: "Before study", immediate: "After study", delayed: "Seven-day follow-up" };
  return Object.entries(labels).filter(([stage]) => scores[stage]).map(([stage, label]) => {
    const result = scores[stage];
    return `${label} · ${result.score}/${result.total}`;
  });
}

// The three views share a single bounded read. Switching views never calls the API.
export function setupLearningProgress({ api, profileId, container, openReview, openTopic, openPractice, openBelief,
  openOutcome = openTopic, subjectName = (x) => x, levelName = (x) => x }) {
  const host = typeof container === "string" ? document.getElementById(container) : container;
  if (!host) throw new Error("A progress container is required.");
  const node = (tag, text, cls) => {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  };
  const button = (label, action, cls = "secondary") => {
    const el = node("button", label, cls);
    el.type = "button"; el.addEventListener("click", action); return el;
  };
  const date = (stamp) => {
    const value = new Date(stamp * 1000);
    const el = node("time", value.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" }));
    el.dateTime = value.toISOString(); return el;
  };
  const status = node("p", "", "small");
  status.setAttribute("role", "status");
  const body = node("div", undefined, "learning-progress-content");
  const retry = button("Try again", () => refresh());
  retry.hidden = true;
  host.replaceChildren(status, body, retry);
  let run = 0, selected = "learning";
  const controls = node("div", undefined, "progress-view-switch");
  controls.setAttribute("role", "group"); controls.setAttribute("aria-label", "Progress view");
  const panels = {}, buttons = {}, contents = {};
  for (const [key, label] of [["learning", "Your learning"], ["bot", "Your bot"], ["upcoming", "Upcoming"]]) {
    const panel = node("div", undefined, "progress-view-panel");
    panel.setAttribute("aria-label", label); panel.setAttribute("data-view", key); panels[key] = panel;
    contents[key] = node("div", undefined, "progress-view-content");
    panel.append(contents[key]);
    buttons[key] = button(label, () => select(key), "progress-view-button");
    controls.append(buttons[key]);
  }
  function select(key) {
    selected = key;
    for (const name of Object.keys(panels)) {
      panels[name].hidden = name !== key;
      buttons[name].setAttribute("aria-pressed", String(name === key));
    }
  }
  // Move the existing controls rather than recreating them. Their listeners,
  // status updates and visibility managed by other modules remain attached.
  const byId = (id) => document.getElementById?.(id);
  const extras = {
    bot: [byId("brain-hero")?.closest(".shell-disclosure")],
    upcoming: [byId("review-banner"), byId("plan-open")?.closest(".plan-banner")],
  };
  for (const [key, nodes] of Object.entries(extras)) {
    for (const extra of nodes) if (extra) panels[key].append(extra);
  }
  select(selected);
  body.replaceChildren(controls, panels.learning, panels.bot, panels.upcoming);

  function metrics(parent, entries) {
    const list = node("dl", undefined, "progress-overview-metrics learning-progress-summary");
    for (const [label, value] of entries) {
      const pair = node("div");
      pair.append(node("dt", label), node("dd", String(value || 0))); list.append(pair);
    }
    parent.append(list);
  }
  const section = (parent, heading) => {
    const el = node("section", undefined, "revision-section");
    el.append(node("h2", heading)); parent.append(el); return el;
  };
  function activity(parent, data, kinds) {
    const area = section(parent, "Recent activity");
    const list = node("ol");
    const labels = { teaching: "Topic notes saved", learner_practice: "Taught-note practice", worked_practice: "Worked practice",
      self_rated_review: "Self-rated review", bot_assessment: "Bot knowledge check" };
    for (const event of data.activity.filter((item) => kinds.includes(item.kind))) {
      const result = event.score != null ? ` · ${event.score}/${event.total}` : event.rating ? ` · ${event.rating}` : "";
      const row = node("li");
      row.append(node("span", `${labels[event.kind] || "Activity"} · ${event.topic}${result} · `), date(event.at));
      list.append(row);
    }
    area.append(list.childNodes.length ? list : node("p", "No activity here yet.", "small"));
  }

  function render(data) {
    for (const content of Object.values(contents)) content.replaceChildren();
    const summary = data.summary;
    const { learning, bot, upcoming } = contents;
    metrics(learning, [["Saved topics", summary.saved_topics], ["Practice attempts", summary.practice_attempts],
      ["Worked attempts", summary.worked_practice_attempts], ["Self-rated reviews", summary.reviews_completed]]);
    const topics = section(learning, "Topic progress");
    topics.className += " progress-topics";
    const list = node("ul");
    for (const topic of data.topics.filter((item) => item.taught_at != null || item.practice || item.worked_practice || item.review)) {
      const row = node("li");
      row.append(node("strong", topic.topic), node("p", `${subjectName(topic.subject)} · ${levelName(topic.level)}`, "small"));
      const details = node("ul");
      if (topic.practice) {
        const p = topic.practice;
        details.append(node("li", `Taught-note practice · ${p.latest.score}/${p.latest.total} on latest attempt · ${p.attempts} ${p.attempts === 1 ? "attempt" : "attempts"}`));
      }
      if (topic.worked_practice) {
        const p = topic.worked_practice;
        details.append(node("li", `Worked practice · ${p.latest.score}/${p.latest.total} on latest attempt · ${p.attempts} ${p.attempts === 1 ? "attempt" : "attempts"}`));
      }
      if (topic.review) {
        const r = topic.review;
        details.append(node("li", `Self-rated review · ${r.last_rating || "Not yet rated"}${r.due ? " · Due now" : ""}`));
      }
      if (details.childNodes.length) row.append(details);
      const actions = node("div", undefined, "learning-progress-actions");
      if (openTopic && topic.taught_at != null) actions.append(button("Open notes", () => openTopic(topic)));
      if (openPractice && (topic.taught_at != null || topic.worked_practice)) actions.append(button("Open practice", () => openPractice(topic)));
      if (openReview && topic.review?.due_at != null) actions.append(button("Review topic", () => openReview(topic.topic_key)));
      if (actions.childNodes.length) row.append(actions);
      list.append(row);
    }
    topics.append(list.childNodes.length ? list : node("p", "Your study activity will appear here.", "small"));
    if (data.has_more) topics.append(node("p", "Showing the most recently active topics.", "small"));
    if (data.outcome_checks?.length) {
      const checks = section(learning, "Independent learning checks");
      checks.append(node("p", "Scores describe these questions only. They do not establish exam grades or the effect of studying.", "small"));
      const checkList = node("ul");
      const appendCheck = (check) => {
        const row = node("li"), marks = outcomeScoreLines(check.scores).join(" · ");
        row.append(node("strong", check.topic.topic), node("p", `${levelName(check.topic.level)} · ${marks || "No scores yet"}`, "small"));
        if (check.phase === "waiting") row.append(node("p", `Follow-up opens ${formatOutcomeDate(check.due_at)}.`, "small"));
        if (openOutcome) row.append(button("Open learning check", () => openOutcome(check.topic)));
        checkList.append(row);
      };
      data.outcome_checks.forEach(appendCheck);
      checks.append(checkList);
      let cursor = data.outcome_next_cursor;
      const current = run;
      if (cursor) {
        const message = node("p", "", "small"); message.setAttribute("role", "status");
        const more = button("Load older checks", async () => {
          if (!cursor || more.disabled) return;
          more.disabled = true; message.textContent = "Loading older checks…";
          try {
            const page = await api(`/profiles/${encodeURIComponent(profileId)}/outcome-checks?limit=20&cursor=${encodeURIComponent(cursor)}`, undefined, "GET");
            if (current !== run) return;
            page.checks.forEach(appendCheck); cursor = page.next_cursor;
            message.textContent = cursor ? "Older checks loaded." : "All checks are shown.";
            if (!cursor) more.hidden = true;
          } catch {
            if (current === run) message.textContent = "Could not load older checks. Try again.";
          } finally { if (current === run) more.disabled = false; }
        });
        checks.append(more, message);
      }
    }
    metrics(bot, [["Topics checked", summary.bot_assessed_topics]]);
    const botTopics = section(bot, "Bot knowledge checks");
    const botList = node("ul");
    for (const topic of data.topics.filter((item) => item.bot_assessment)) {
      const row = node("li"), a = topic.bot_assessment;
      row.append(node("strong", topic.topic), node("p", `${subjectName(topic.subject)} · ${levelName(topic.level)}`, "small"),
        node("p", `Bot knowledge check · Best ${a.best_score}/${a.total}`));
      if (openTopic && topic.taught_at != null) row.append(button("Open notes", () => openTopic(topic)));
      botList.append(row);
    }
    botTopics.append(botList.childNodes.length ? botList : node("p", "Bot knowledge checks will appear after you teach and test your bot.", "small"));
    activity(learning, data, ["learner_practice", "worked_practice", "self_rated_review"]);
    activity(bot, data, ["teaching", "bot_assessment"]);
    const review = section(upcoming, "Next review");
    if (data.next_review) {
      const next = data.next_review;
      review.append(node("p", `${next.topic} · ${subjectName(next.subject)} · ${levelName(next.level)}`));
      const when = node("p", next.due ? "Ready now" : "Scheduled for ", "small");
      if (!next.due) when.append(date(next.due_at));
      review.append(when);
      if (openReview) review.append(button(next.due ? "Start review" : "Review early", () => openReview(next.topic_key)));
    } else review.append(node("p", "No reviews scheduled yet.", "small"));
    if (data.belief_followups?.length && openBelief) {
      const due = section(upcoming, "Focused follow-ups due"), dueList = node("ul");
      for (const item of data.belief_followups) {
        const row = node("li");
        row.append(node("strong", item.topic), node("p", `${subjectName(item.subject)} · ${levelName(item.level)}`, "small"),
          button("Open idea follow-up", () => openBelief(item)));
        dueList.append(row);
      }
      due.append(dueList);
    }
    const waiting = (data.outcome_checks || []).filter((check) => check.phase === "waiting");
    if (waiting.length) {
      const followups = section(upcoming, "Scheduled learning follow-ups"), followupList = node("ul");
      for (const check of waiting) {
        const row = node("li");
        row.append(node("strong", check.topic.topic), node("p", `Follow-up opens ${formatOutcomeDate(check.due_at)}.`, "small"));
        if (openOutcome) row.append(button("Open learning check", () => openOutcome(check.topic)));
        followupList.append(row);
      }
      followups.append(followupList);
    }
  }

  async function refresh() {
    const mine = ++run;
    status.textContent = "Loading progress…"; retry.disabled = true; retry.hidden = true;
    try {
      const data = await api(`/profiles/${encodeURIComponent(profileId)}/learning-progress`, undefined, "GET");
      if (mine !== run) return;
      render(data); status.textContent = "";
    } catch {
      if (mine === run) { status.textContent = "Could not load progress."; retry.hidden = false; }
    } finally { if (mine === run) retry.disabled = false; }
  }
  return { refresh };
}
