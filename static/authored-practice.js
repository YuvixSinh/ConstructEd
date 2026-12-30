import { randomTurnId } from "./turn-draft.js";

function normalizeTopic(value) {
  return String(value || "").normalize("NFKC").toLowerCase().match(/[\p{L}\p{N}]+/gu)?.join(" ")
    .replace(/^(?:an? introduction to|introduction to|basics of|explain|what is) /, "") || "";
}

// Match against the catalogue metadata, including curriculum aliases.
export function matchesAuthoredPractice(selection = {}, entry = {}) {
  const name = normalizeTopic(selection.topic);
  return Boolean(name && selection.subject === entry.subject && selection.level === entry.level &&
    [entry.topic, entry.title, ...(entry.aliases || [])].some((alias) => normalizeTopic(alias) === name));
}

const catalogues = new WeakMap();
export function catalogueFor(api) {
  if (!catalogues.has(api)) {
    const request = Promise.resolve().then(() => api("/authored-practice/catalogue", undefined, "GET"))
      .catch((error) => { catalogues.delete(api); throw error; });
    catalogues.set(api, request);
  }
  return catalogues.get(api);
}

// Reuse the same identifier after a lost response, and rotate it when answers change.
export function createPracticeAttempt(makeId = randomTurnId) {
  let pending = null;
  return {
    idFor(topic, answers) {
      const key = JSON.stringify([topic, answers]);
      if (!pending || pending.key !== key) pending = { key, id: makeId() };
      return pending.id;
    },
    complete(id) { if (pending?.id === id) pending = null; },
  };
}

export function practiceReviewItems(topic, result, answers, mistakesOnly = false) {
  const questions = new Map((topic.questions || []).map((q) => [q.id, q]));
  return (result.results || []).flatMap((mark, index) => {
    const question = questions.get(mark.question_id);
    if (!question || (mistakesOnly && mark.correct)) return [];
    return [{ number: index + 1, prompt: question.prompt, correct: mark.correct,
      selected: question.options[answers[mark.question_id]],
      answer: question.options[mark.correct_index], explanation: mark.explanation }];
  });
}

export function createAuthoredPractice({ api, profileId, selection }) {
  if (!selection?.subject || !selection?.level || !selection?.topic || typeof api !== "function") return null;
  const node = (tag, text, cls = "") => {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  };
  const button = (text, action) => {
    const el = node("button", text, "secondary");
    el.type = "button";
    el.addEventListener("click", action);
    return el;
  };
  const section = node("section", undefined, "revision-section authored-practice");
  section.hidden = true;
  const status = node("p", "Loading the practice bank…", "small");
  status.setAttribute("role", "status");
  const content = node("div", undefined, "authored-practice-content");
  const description = node("p", "Answers are marked locally and saved to your profile.", "small");
  section.append(node("h2", "Worked practice questions"),
    description, content, status);
  const attempt = createPracticeAttempt();
  const base = "/authored-practice";
  const attemptsPath = (id) => `/profiles/${encodeURIComponent(profileId)}/authored-practice/${encodeURIComponent(id)}/attempts`;
  let run = 0, busy = false;

  function renderReview(host, topic, result, answers, mistakesOnly) {
    const items = practiceReviewItems(topic, result, answers, mistakesOnly);
    host.replaceChildren();
    for (const item of items) {
      const card = node("article", undefined, "check-explanation");
      card.append(node("h3", `Question ${item.number} · ${item.correct ? "Correct" : "Review"}`),
        node("p", item.prompt), node("p", `Your answer · ${item.selected ?? "Unavailable"}`),
        node("p", `Correct answer · ${item.answer ?? "Unavailable"}`), node("p", item.explanation));
      host.append(card);
    }
    if (!items.length) host.append(node("p", "No matching answers to review.", "small"));
  }

  function showHistory(host, attempts, topic, topicId, mine) {
    host.replaceChildren();
    if (!attempts.length) {
      host.append(node("p", "No saved attempts for this subtopic yet.", "small"));
      return;
    }
    host.append(node("h3", "Saved attempts"));
    const list = node("ul", undefined, "authored-attempt-list");
    for (const item of attempts) {
      const date = new Date(item.completed_at * 1000);
      const when = Number.isNaN(date.getTime()) ? "Saved attempt" : date.toLocaleString();
      const row = node("li");
      const review = node("div", undefined, "authored-attempt-review");
      review.hidden = true;
      let loaded = false, loading = false;
      const label = item.score < item.total ? "Review mistakes" : "Review answers";
      const open = button(label, async () => {
        if (loading) return;
        if (!review.hidden) {
          review.hidden = true; open.textContent = label; open.setAttribute("aria-expanded", "false"); return;
        }
        review.hidden = false; open.textContent = "Hide review"; open.setAttribute("aria-expanded", "true");
        if (loaded) return;
        loading = true; review.replaceChildren(node("p", "Loading saved answers…", "small"));
        try {
          const data = await api(`${attemptsPath(topicId)}/${encodeURIComponent(item.attempt_id)}/review`, undefined, "GET");
          if (mine !== run) return;
          renderReview(review, topic, data.result, data.answers, item.score < item.total);
          loaded = true;
        } catch (error) {
          review.replaceChildren(node("p", error.message || "The review could not be loaded.", "small"),
            button("Try review again", () => { review.hidden = true; open.click(); }));
        } finally { loading = false; }
      });
      open.setAttribute("aria-expanded", "false");
      row.append(node("span", `${when} · ${item.score}/${item.total} correct`), open, review);
      list.append(row);
    }
    host.append(list);
  }

  async function loadTopic(topicId, sectionId, host, mine) {
    status.textContent = "Loading questions and saved attempts…";
    host.replaceChildren();
    try {
      const query = sectionId ? `?${new URLSearchParams({ section: sectionId })}` : "";
      const [topic, history] = await Promise.all([
        api(`${base}/${encodeURIComponent(topicId)}${query}`, undefined, "GET"),
        api(attemptsPath(topicId), undefined, "GET"),
      ]);
      if (mine !== run) return;
      status.textContent = "Choose one answer for each question.";
      const form = node("form", undefined, "authored-practice-form");
      for (const [index, question] of topic.questions.entries()) {
        const field = node("fieldset", undefined, "check-question");
        field.append(node("legend", `${index + 1}. ${question.prompt}`));
        for (const [choice, text] of question.options.entries()) {
          const label = node("label", undefined, "check-option");
          const input = node("input");
          input.type = "radio"; input.name = `authored-${index}`; input.value = String(choice); input.required = true;
          label.append(input, node("span", text)); field.append(label);
        }
        form.append(field);
      }
      const submit = node("button", "Mark answers", "primary"); submit.type = "submit";
      form.append(submit);
      const results = node("div", undefined, "authored-practice-results");
      const historyHost = node("div", undefined, "authored-practice-history");
      let saved = history.attempts || [];
      const filtered = () => sectionId ? saved.filter((a) => a.section_id === sectionId) : saved;
      showHistory(historyHost, filtered(), topic, topicId, mine);
      host.append(form, results, historyHost);
      form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (busy || mine !== run) return;
        const data = new FormData(form);
        const answers = topic.questions.map((q, index) => ({ question_id: q.id, option_index: Number(data.get(`authored-${index}`)) }));
        const attemptId = attempt.idFor([topicId, sectionId], answers);
        busy = true; select.disabled = submit.disabled = true;
        const inputs = [...form.querySelectorAll("input")]; inputs.forEach((input) => { input.disabled = true; });
        status.textContent = "Marking your answers…";
        try {
          const scored = await api(attemptsPath(topicId), { attempt_id: attemptId, answers, section_id: sectionId || null });
          attempt.complete(attemptId);
          if (mine !== run) return;
          form.hidden = true;
          const feedback = node("div");
          renderReview(feedback, topic, scored, Object.fromEntries(answers.map((a) => [a.question_id, a.option_index])), false);
          results.replaceChildren(node("h3", `${scored.score} / ${scored.total} correct`), feedback);
          const again = button("Try this subtopic again", () => {
            form.reset(); form.hidden = false; results.replaceChildren(); status.textContent = "Choose one answer for each question.";
            form.querySelector("input")?.focus();
          });
          results.append(again);
          status.textContent = "Your result has been saved.";
          saved = [scored, ...saved.filter((a) => a.attempt_id !== scored.attempt_id)];
          showHistory(historyHost, filtered(), topic, topicId, mine);
          again.focus();
        } catch (error) {
          status.textContent = `${error.message || "Your result could not be saved."} You can retry the same answers.`;
        } finally {
          busy = false; select.disabled = submit.disabled = false; inputs.forEach((input) => { input.disabled = false; });
        }
      });
    } catch (error) {
      if (mine !== run) return;
      status.textContent = error.message || "Could not load this subtopic.";
      host.append(button("Try loading again", () => loadTopic(topicId, sectionId, host, ++run)));
    }
  }

  const select = node("select");
  select.id = "authored-practice-subtopic";
  async function loadCatalogue() {
    const mine = ++run;
    status.textContent = "Loading the practice bank…";
    content.replaceChildren();
    try {
      const data = await catalogueFor(api);
      if (mine !== run) return;
      const topic = (data.topics || []).find((entry) => matchesAuthoredPractice(selection, entry));
      if (!topic) { section.hidden = true; return; }
      section.hidden = false;
      description.textContent = `Practise ${topic.title} · ${topic.level_label}. Answers are marked locally and saved to your profile.`;
      const label = node("label", "Choose a subtopic"); label.htmlFor = select.id;
      select.replaceChildren();
      const placeholder = node("option", "Select a subtopic"); placeholder.value = ""; select.append(placeholder);
      const all = node("option", `All questions · ${topic.question_count} questions`); all.value = "all"; select.append(all);
      for (const group of topic.sections || []) {
        const option = node("option", `${group.title} · ${group.question_count} questions`);
        option.value = group.id; select.append(option);
      }
      const host = node("div", undefined, "authored-practice-questions");
      select.onchange = () => {
        if (!select.value) { ++run; host.replaceChildren(); status.textContent = "Choose a subtopic to begin."; return; }
        loadTopic(topic.id, select.value === "all" ? "" : select.value, host, ++run);
      };
      content.append(label, select, host);
      status.textContent = "Choose a subtopic to begin.";
    } catch (error) {
      if (mine !== run) return;
      section.hidden = false;
      status.textContent = error.message || "Could not load the practice bank.";
      content.append(button("Try loading again", loadCatalogue));
    }
  }
  loadCatalogue();
  return section;
}
