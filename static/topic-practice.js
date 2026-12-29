import { randomTurnId } from "./turn-draft.js";

// Practice uses a saved snapshot of taught ideas. Creating questions is an
// explicit action because it sends those ideas to the model provider.
export function createTopicPractice({ api, profileId, selection }) {
  const node = (tag, text, className) => {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (className) el.className = className;
    return el;
  };
  const button = (text, action) => {
    const el = node("button", text, "secondary");
    el.type = "button";
    el.addEventListener("click", action);
    return el;
  };
  const section = node("section", undefined, "revision-section topic-practice");
  const details = node("details");
  details.append(node("summary", "Open topic practice"));
  const content = node("div", undefined, "topic-practice-content");
  const status = node("p", "", "small");
  status.setAttribute("role", "status");
  details.append(content, status);
  section.append(node("h2", "Practice your taught notes"),
    node("p", "Test your recall of the ideas saved for this topic. Results reflect your notes, which may need checking against course materials.", "small"), details);

  const base = `/profiles/${encodeURIComponent(profileId)}/bot/topic-practice`;
  const query = new URLSearchParams(selection);
  const path = (suffix = "") => `${base}${suffix}?${query}`;
  let loaded = false, busy = false, run = 0;

  function render(next) {
    content.replaceChildren();
    status.textContent = "";
    if (next.status === "unavailable") {
      content.append(node("p", `Teach at least three distinct ideas totalling 80 characters to create a check. ${next.idea_count || 0} ideas are currently available.`, "small"),
        button("Refresh availability", load));
      return;
    }
    if (next.status === "generating") {
      status.textContent = "Questions are being prepared. Refresh in a moment.";
      content.append(button("Refresh practice", load));
      return;
    }
    if (next.status !== "ready") {
      const consent = node("input");
      consent.type = "checkbox";
      const label = node("label", undefined, "topic-practice-consent");
      label.append(consent, node("span", `Send ${next.source_chars.toLocaleString()} characters of selected taught ideas to Gemini to create five questions.`));
      const create = button("Create practice questions", async () => {
        if (!consent.checked || busy) return;
        busy = true; create.disabled = true; consent.disabled = true;
        status.textContent = "Creating questions. This may take a moment…";
        const mine = ++run;
        try {
          const result = await api(path(), { fingerprint: next.fingerprint, consent: true });
          if (mine === run) render(result);
        } catch (error) {
          if (mine === run) {
            status.textContent = error.message || "Could not create questions.";
            content.append(button("Reload practice", load));
          }
        } finally { busy = false; }
      });
      create.disabled = true;
      consent.addEventListener("change", () => { create.disabled = !consent.checked; });
      content.append(label, create);
      return;
    }

    const progress = next.progress;
    if (progress?.latest) {
      status.textContent = `${progress.attempts} saved attempts. Last score ${progress.latest.score}/${progress.latest.total}.`;
    } else status.textContent = "Questions are saved for the current version of these notes.";
    const form = node("form", undefined, "topic-practice-form");
    for (const [index, question] of next.questions.entries()) {
      const field = node("fieldset", undefined, "check-question");
      field.append(node("legend", `${index + 1}. ${question.question}`));
      for (const [choice, option] of question.options.entries()) {
        const label = node("label", undefined, "check-option");
        const input = node("input");
        input.type = "radio"; input.name = `topic-q${index}`; input.value = String(choice); input.required = true;
        label.append(input, node("span", option)); field.append(label);
      }
      form.append(field);
    }
    const submit = node("button", "Check answers", "primary");
    submit.type = "submit"; form.append(submit);
    const resultArea = node("div", undefined, "topic-practice-results");
    let attemptId = null, answerKey = null, submitted = false;
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (busy) return;
      const values = new FormData(form);
      const answers = next.questions.map((_, index) => Number(values.get(`topic-q${index}`)));
      const key = answers.join(",");
      if (!attemptId || answerKey !== key || submitted) { attemptId = randomTurnId(); answerKey = key; }
      busy = true; submit.disabled = true; status.textContent = "Checking answers…";
      const inputs = [...form.querySelectorAll("input")];
      inputs.forEach((input) => { input.disabled = true; });
      try {
        const scored = await api(path("/score"), { fingerprint: next.fingerprint, answers, attempt_id: attemptId });
        submitted = true;
        form.hidden = true; resultArea.replaceChildren();
        status.textContent = `${scored.score}/${scored.total} correct. Result saved.`;
        for (const [index, result] of scored.results.entries()) {
          const item = node("div", undefined, "check-explanation");
          item.append(node("h3", `Question ${index + 1} · ${result.correct ? "Correct" : "Review"}`),
            node("p", `Answer: ${next.questions[index].options[result.correct_option]}`),
            node("blockquote", result.quote));
          resultArea.append(item);
        }
        resultArea.append(button("Try again", () => {
          form.reset(); form.hidden = false; resultArea.replaceChildren();
          status.textContent = "Try the questions again."; form.querySelector("input")?.focus();
        }));
        resultArea.querySelector("button")?.focus();
      } catch (error) {
        status.textContent = error.message || "Could not save the result. Try again.";
        resultArea.replaceChildren(button("Reload practice", load));
      } finally {
        busy = false; submit.disabled = false; inputs.forEach((input) => { input.disabled = false; });
      }
    });
    content.append(form, resultArea, button("Refresh practice", load));
  }

  async function load() {
    if (busy) return;
    busy = true;
    const mine = ++run;
    status.textContent = "Loading practice…";
    try {
      const next = await api(path(), undefined, "GET");
      if (mine === run) { loaded = true; render(next); }
    } catch (error) {
      if (mine === run) {
        status.textContent = error.message || "Could not load practice.";
        content.replaceChildren(button("Try again", load));
      }
    } finally { busy = false; }
  }
  details.addEventListener("toggle", () => { if (details.open && !loaded) load(); });
  return section;
}
