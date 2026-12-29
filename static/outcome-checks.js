import { matchesAuthoredPractice, createPracticeAttempt } from "./authored-practice.js";

const catalogues = new WeakMap();
const stages = { baseline: "Before studying", immediate: "After studying", delayed: "Seven-day follow-up" };
const methods = { get_it: "Teaching Get It?", usual: "My usual study method", mixed: "A mixture of both" };

function catalogue(api) {
  if (!catalogues.has(api)) {
    catalogues.set(api, api("/outcome-checks/catalogue", undefined, "GET")
      .catch((error) => { catalogues.delete(api); throw error; }));
  }
  return catalogues.get(api);
}

const node = (tag, text, cls) => {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
};
const button = (label, action) => {
  const el = node("button", label, "secondary");
  el.type = "button";
  el.addEventListener("click", action);
  return el;
};
export const formatOutcomeDate = (stamp) => new Date(stamp * 1000).toLocaleString(undefined,
  { dateStyle: "medium", timeStyle: "short" });

export function createOutcomeCheck({ api, profileId, selection }) {
  if (!selection?.topic || selection.subject !== "maths" || !["foundation", "standard", "challenge"].includes(selection.level)) return null;
  const section = node("section", undefined, "revision-section outcome-check");
  section.hidden = true;
  const content = node("div");
  const status = node("p", "", "small");
  status.setAttribute("role", "status");
  section.append(node("h2", "Independent learning check"),
    node("p", "Check your own understanding with three different sets of original maths questions.", "small"),
    content, status);
  const attempt = createPracticeAttempt();
  let topic, busy = false;
  const path = () => `/profiles/${encodeURIComponent(profileId)}/outcome-checks/${encodeURIComponent(topic.id)}`;
  const scores = (view) => {
    const list = node("ul");
    for (const [stage, label] of Object.entries(stages)) {
      if (view.scores?.[stage]) {
        const result = view.scores[stage];
        list.append(node("li", `${label} · ${result.score}/${result.total}`));
      }
    }
    return list;
  };
  async function action(endpoint, body) {
    if (busy) return;
    busy = true; status.textContent = "Saving…";
    try {
      const view = await api(endpoint, body);
      render(view);
      status.textContent = "Your progress is saved.";
    } catch (error) {
      status.textContent = error.message || "Could not save. Please try again.";
    } finally { busy = false; }
  }
  async function refresh() {
    status.textContent = "Loading your check…";
    try {
      const view = await api(path(), undefined, "GET");
      render(view); status.textContent = "";
    } catch (error) {
      status.textContent = error.message || "Could not load your check.";
      content.replaceChildren(button("Try again", refresh));
    }
  }
  function render(view) {
    content.replaceChildren();
    if (view.phase === "not_started") {
      content.append(node("p", "Start with six questions, study as usual, then take a new check. A final set becomes available seven days later."));
      const label = node("label", "How do you plan to study?");
      const select = node("select");
      select.required = true;
      const placeholder = node("option", "Choose a method"); placeholder.value = ""; select.append(placeholder);
      for (const [value, text] of Object.entries(methods)) {
        const option = node("option", text); option.value = value; select.append(option);
      }
      label.append(select);
      const start = button("Start baseline check", () => {
        if (!select.value) { select.reportValidity(); return; }
        action(`${path()}/start`, { method: select.value });
      });
      content.append(label, start);
      return;
    }
    content.append(node("p", `Planned study method · ${methods[view.method] || view.method}`, "small"), scores(view));
    if (view.phase === "study") {
      content.append(node("p", "Study this topic using your chosen method. When you finish, start the immediate check."),
        button("Start after-study check", () => action(`${path()}/begin-immediate`, {})));
      return;
    }
    if (view.phase === "waiting") {
      content.append(node("p", `The follow-up opens ${formatOutcomeDate(view.due_at)}.`),
        button("Check availability", refresh));
      return;
    }
    if (view.phase === "complete") {
      content.append(node("p", "These scores show performance on these questions. They do not establish which study method caused a change.", "small"));
      for (const [stage, label] of Object.entries(stages)) {
        const details = node("details");
        details.append(node("summary", `${label} · answer review`));
        for (const [index, q] of (view.review?.[stage] || []).entries()) {
          const item = node("article", undefined, "check-explanation");
          item.append(node("h3", `${index + 1}. ${q.prompt}`),
            node("p", `Your answer · ${q.options[q.selected_index]}`),
            node("p", `Correct answer · ${q.options[q.correct_index]}`), node("p", q.explanation));
          details.append(item);
        }
        content.append(details);
      }
      return;
    }
    if (!view.questions || !stages[view.phase]) return;
    content.append(node("h3", stages[view.phase]));
    const form = node("form", undefined, "authored-practice-form");
    for (const [index, q] of view.questions.entries()) {
      const field = node("fieldset", undefined, "check-question");
      field.append(node("legend", `${index + 1}. ${q.prompt}`));
      for (const [choice, text] of q.options.entries()) {
        const label = node("label", undefined, "check-option");
        const input = node("input");
        input.type = "radio"; input.name = q.id; input.value = String(choice); input.required = true;
        label.append(input, node("span", text)); field.append(label);
      }
      form.append(field);
    }
    const submit = node("button", "Submit check", "primary"); submit.type = "submit";
    form.append(submit); content.append(form);
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (busy) return;
      const data = new FormData(form);
      const answers = view.questions.map((q) => ({ question_id: q.id, option_index: Number(data.get(q.id)) }));
      const submission_id = attempt.idFor([topic.id, view.phase], answers);
      submit.disabled = true;
      busy = true; status.textContent = "Marking your answers…";
      try {
        const result = await api(`${path()}/submit`, { submission_id, stage: view.phase, answers });
        attempt.complete(submission_id); render(result); status.textContent = "Your result is saved.";
      } catch (error) {
        status.textContent = `${error.message || "Could not save."} You can retry.`;
      } finally { busy = false; submit.disabled = false; }
    });
  }
  catalogue(api).then((data) => {
    topic = data.topics.find((entry) => matchesAuthoredPractice(selection, entry));
    if (topic) { section.hidden = false; refresh(); }
  }).catch(() => {
    section.hidden = false;
    status.textContent = "Independent checks could not be loaded. Reopen this page to try again.";
  });
  return section;
}
