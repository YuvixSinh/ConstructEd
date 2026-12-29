// A local revision schedule based on saved review dates.
export function localDay(value = new Date(), offset = 0) {
  const day = new Date(value.getFullYear(), value.getMonth(), value.getDate() + offset);
  return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, "0")}-${String(day.getDate()).padStart(2, "0")}`;
}

export function displayDay(value, locale) {
  const [year, month, day] = value.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString(locale, { weekday: "short", day: "numeric", month: "short" });
}

export function setupStudyPlan({ api, profileId, show, goHome, openTopic, openReview, openOutcome, openBelief, subjectName, levelName }) {
  const $ = (id) => document.getElementById(id);
  const base = `/profiles/${encodeURIComponent(profileId)}/bot/study-plan`;
  const form = $("plan-form"), exam = $("plan-exam-date"), minutes = $("plan-minutes");
  const subject = $("plan-subject");
  const status = $("plan-status"), host = $("plan-days"), more = $("plan-more");
  let days = [], shown = 0, request = 0, saving = false;

  function node(tag, text, cls) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }

  function button(label, action, cls = "secondary") {
    const el = node("button", label, cls);
    el.type = "button";
    el.addEventListener("click", action);
    return el;
  }

  function appendDays() {
    const end = Math.min(shown + 7, days.length);
    for (const day of days.slice(shown, end)) {
      const card = node("section", undefined, "card plan-day");
      const total = day.items.reduce((sum, item) => sum + item.minutes, 0);
      const header = node("div", undefined, "plan-day-heading");
      header.append(node("h3", displayDay(day.date)), node("span", `${total} min`, "plan-duration"));
      card.append(header);
      for (const item of day.items) {
        const row = node("div", undefined, "plan-item");
        const text = node("div", undefined, "plan-item-copy");
        const reason = { overdue: "Overdue", due: "Due today", upcoming: "Upcoming review" }[item.reason] || "Review";
        const activity = item.kind === "outcome" ? "Independent follow-up · " : item.kind === "belief" ? "Focused follow-up · " : "";
        text.append(node("strong", item.topic), node("p", `${activity}${subjectName(item.subject)} · ${levelName(item.level)} · ${item.minutes} min · ${reason}`, "small"));
        const actions = node("div", undefined, "plan-actions");
        if (item.kind === "outcome") {
          actions.append(button("Open follow-up", () => openOutcome(item)), button("Notes", () => openTopic(item), "link"));
        } else if (item.kind === "belief") {
          actions.append(button("Open idea follow-up", () => openBelief(item)), button("Notes", () => openTopic(item), "link"));
        } else {
          actions.append(button("Review", () => openReview(item.topic_key, open)), button("Notes", () => openTopic(item), "link"));
        }
        row.append(text, actions);
        card.append(row);
      }
      host.append(card);
    }
    shown = end;
    more.hidden = shown >= days.length;
  }

  function render(data, updateForm) {
    if (updateForm) {
      exam.value = data.settings?.exam_date || localDay(new Date(), 14);
      const value = String(data.settings?.daily_minutes || 15);
      if (![...minutes.options].some((option) => option.value === value)) minutes.add(new Option(`${value} minutes`, value));
      minutes.value = value;
      subject.value = data.settings?.subject || "";
    }
    days = data.days || []; shown = 0; host.replaceChildren(); more.hidden = true;
    if (!data.settings) {
      host.append(node("p", "Choose an exam date and daily time to create your plan.", "card plan-empty"));
      status.textContent = "";
    } else if (!days.length) {
      host.append(node("p", "No saved reviews or follow-ups are scheduled before this exam. Teach a topic or adjust the date to add suggestions.", "card plan-empty"));
      status.textContent = data.unscheduled_count ? `${data.unscheduled_count} activities do not fit your daily time.` : "";
    } else {
      appendDays();
      status.textContent = data.unscheduled_count
        ? `${data.unscheduled_count} ${data.unscheduled_count === 1 ? "activity does" : "activities do"} not fit before the exam. Increase daily time or adjust the date.`
        : "Your suggested activities fit within your daily time.";
    }
  }

  function dateQuery() { return `?${new URLSearchParams({ today: localDay() })}`; }
  async function open() {
    show("study-plan");
    exam.min = localDay(); exam.max = localDay(new Date(), 365);
    const mine = ++request;
    status.textContent = "Loading your plan…"; host.replaceChildren(); more.hidden = true;
    try {
      const data = await api(base + dateQuery());
      if (mine === request) render(data, true);
    } catch (error) {
      if (mine === request) {
        status.textContent = error.message || "Your plan could not be loaded.";
        host.append(button("Retry loading plan", open));
      }
    }
  }

  $("plan-open").addEventListener("click", open);
  $("plan-back").addEventListener("click", () => { request++; goHome(); });
  more.addEventListener("click", appendDays);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (saving) return;
    saving = true; $("plan-save").disabled = true; form.setAttribute("aria-busy", "true");
    const mine = ++request;
    status.textContent = "Updating your plan…";
    try {
      const settings = { exam_date: exam.value, daily_minutes: Number(minutes.value) };
      if (subject.value) settings.subject = subject.value;
      const data = await api(base + dateQuery(), settings, "PUT");
      if (mine === request) render(data, true);
    } catch (error) {
      if (mine === request) status.textContent = error.message || "Your plan could not be saved. Try again.";
    } finally { saving = false; $("plan-save").disabled = false; form.setAttribute("aria-busy", "false"); }
  });
}
