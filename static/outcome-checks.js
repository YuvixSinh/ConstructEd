import { matchesAuthoredPractice, createPracticeAttempt } from "./authored-practice.js";
import { answerWithReflection, reflectionFields } from "./practice-reflection.js";

const catalogues = new WeakMap();
const stages = { baseline: "Before studying", immediate: "After studying", delayed: "Seven-day follow-up" };
const methods = { get_it: "Teaching Get It?", usual: "My usual study method", mixed: "A mixture of both" };

export function matchesOutcome(selection, entry) {
  if (matchesAuthoredPractice(selection, entry)) return true;
  const umbrella = selection?.subject === "science" && ["biology", "chemistry", "physics"].includes(entry.subject);
  const other = selection?.subject === "other";
  return Boolean((umbrella || other) && matchesAuthoredPractice({ ...selection, subject: entry.subject }, entry));
}

export function loadOutcomeCatalogue(api) {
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

// Review the most recent evidence first, without inferring a lasting weakness.
export function prioritizedOutcomeReview(review = {}) {
  return ["delayed", "immediate", "baseline"].flatMap((stage) =>
    (review[stage] || []).flatMap((question, index) =>
      Number.isInteger(question.selected_index) && Number.isInteger(question.correct_index) &&
      question.selected_index !== question.correct_index
        ? [{ stage, index, question }] : []));
}

// The notes page resolves available checks asynchronously after navigation.
export function focusOutcomeCheck(root = document) {
  const section = root.querySelector(".outcome-check");
  if (!section) return;
  const focus = (remaining = 3) => {
    requestAnimationFrame(() => {
      if (!section.isConnected || section.hidden) return;
      section.tabIndex = -1;
      section.focus({ preventScroll: true });
      if (document.activeElement === section) section.scrollIntoView({ block: "start" });
      else if (remaining > 1) focus(remaining - 1);
    });
  };
  if (!section.hidden) { focus(); return; }
  const observer = new MutationObserver(() => {
    if (!section.isConnected) observer.disconnect();
    else if (!section.hidden) { observer.disconnect(); focus(); }
  });
  observer.observe(section, { attributes: true, attributeFilter: ["hidden"] });
  setTimeout(() => observer.disconnect(), 15000);
}

export function createOutcomeCheck({ api, profileId, selection }) {
  if (!selection?.topic || !["foundation", "standard", "challenge"].includes(selection.level)) return null;
  const section = node("section", undefined, "revision-section outcome-check");
  const content = node("div", undefined, "outcome-content");
  const status = node("p", "Loading independent checks…", "small");
  status.setAttribute("role", "status");
  status.setAttribute("aria-atomic", "true");
  section.append(node("h2", "Independent learning check"),
    node("p", "Check your own understanding with three different sets of original questions.", "small"),
    content, status);
  const attempt = createPracticeAttempt();
  let topic, busy = false, initializing = false;
  const path = () => `/profiles/${encodeURIComponent(profileId)}/outcome-checks/${encodeURIComponent(topic.id)}`;
  const query = () => new URLSearchParams({ topic: selection.topic, subject: selection.subject, level: selection.level });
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
  function updateView(view, moveFocus = false) {
    // Move focus only when an action replaces the control the learner is using.
    const restoreFocus = moveFocus && content.contains(document.activeElement);
    render(view);
    if (restoreFocus) content.querySelector("[data-outcome-heading]")?.focus();
  }
  async function action(endpoint, body) {
    if (busy) return;
    busy = true; content.setAttribute("aria-busy", "true"); status.textContent = "Saving…";
    try {
      const view = await api(endpoint, body);
      updateView(view, true);
      status.textContent = "Your progress is saved.";
    } catch (error) {
      status.textContent = error.message || "Could not save. Please try again.";
      if (error.status === 409) content.append(button("Refresh check", () => refresh(true)));
    } finally { busy = false; content.removeAttribute("aria-busy"); }
  }
  async function refresh(moveFocus = false) {
    status.textContent = "Loading your check…";
    try {
      const view = await api(path(), undefined, "GET");
      updateView(view, moveFocus); status.textContent = "";
    } catch (error) {
      status.textContent = error.message || "Could not load your check.";
      const restoreFocus = moveFocus && content.contains(document.activeElement);
      const retry = button("Try again", () => refresh(true));
      content.replaceChildren(retry);
      if (restoreFocus) retry.focus();
    }
  }
  function render(view) {
    content.replaceChildren();
    if (view.topic.basis === "ai_checked") {
      content.append(node("p", "These questions were prepared from the curriculum and checked in a separate AI pass. They have not been reviewed by a teacher and may contain errors.", "small"));
    } else {
      content.append(node("p", "These original questions use a fixed question bank. Their difficulty has not been independently validated.", "small"));
    }
    if (view.topic.source) {
      const source = node("a", "View related curriculum reference");
      source.href = view.topic.source; source.target = "_blank"; source.rel = "noopener noreferrer";
      content.append(source);
    }
    const step = view.phase === "not_started" || view.phase === "baseline" ? 0
      : ["study", "immediate"].includes(view.phase) ? 1 : view.phase === "complete" ? 3 : 2;
    const steps = node("ol", undefined, "outcome-steps");
    ["Baseline", "After study", "Seven-day follow-up"].forEach((label, index) => {
      const item = node("li", label, index < step ? "done" : index === step ? "current" : "");
      if (index === step) item.setAttribute("aria-current", "step");
      steps.append(item);
    });
    content.append(steps);
    const heading = node("h3", ({ not_started: "Start your check", baseline: stages.baseline,
      study: "Study this topic", immediate: stages.immediate, waiting: "Follow-up scheduled",
      delayed: stages.delayed, complete: "Check complete" })[view.phase] || "Learning check");
    heading.setAttribute("data-outcome-heading", "");
    heading.tabIndex = -1;
    content.append(heading);
    if (view.phase === "not_started") {
      content.append(node("p", `Start with ${view.topic.questions_per_form} questions, study as usual, then take a new check. A final set becomes available seven days later.`));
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
        button("Check availability", () => refresh(true)));
      return;
    }
    if (view.phase === "complete") {
      content.append(node("p", "These scores show performance on these questions. They do not establish which study method caused a change.", "small"));
      const targets = new Map();
      const missed = prioritizedOutcomeReview(view.review);
      if (missed.length) {
        const priority = node("section", undefined, "check-explanation");
        priority.append(node("h4", "Questions to revisit"),
          node("p", "Start with missed follow-up questions, then earlier answers. Each item refers to one response.", "small"));
        const list = node("ul");
        const moreList = node("ul");
        for (const [position, item] of missed.entries()) {
          const row = node("li");
          const label = `${stages[item.stage]} · Question ${item.index + 1}`;
          const reviewButton = button("Review answer", () => {
            const target = targets.get(`${item.stage}:${item.index}`);
            if (target) { target.details.open = true; target.item.focus(); }
          });
          reviewButton.setAttribute("aria-label", `Review answer · ${label}`);
          row.append(node("span", label + (item.question.confidence === "high" ? " · High confidence recorded" : "")),
            node("p", item.question.prompt, "small"), reviewButton);
          (position < 3 ? list : moreList).append(row);
        }
        priority.append(list);
        if (missed.length > 3) {
          const more = node("details");
          more.append(node("summary", `More questions to revisit (${missed.length - 3})`), moreList);
          priority.append(more);
        }
        content.append(priority);
      } else {
        content.append(node("p", "All submitted answers matched the keys on these forms.", "small"));
      }
      for (const [stage, label] of Object.entries(stages)) {
        const details = node("details");
        details.append(node("summary", `${label} · answer review`));
        for (const [index, q] of (view.review?.[stage] || []).entries()) {
          const item = node("article", undefined, "check-explanation");
          item.tabIndex = -1;
          targets.set(`${stage}:${index}`, { details, item });
          item.append(node("h3", `${index + 1}. ${q.prompt}`),
            node("p", `Your answer · ${q.options[q.selected_index]}`),
            node("p", `Correct answer · ${q.options[q.correct_index]}`), node("p", q.explanation));
          if (q.confidence) item.append(node("p", `Your confidence · ${q.confidence}`));
          if (q.reason) item.append(node("p", `Your reasoning · ${q.reason}`));
          details.append(item);
        }
        content.append(details);
      }
      return;
    }
    if (!view.questions || !stages[view.phase]) return;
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
      field.append(reflectionFields(q.id, node));
      form.append(field);
    }
    const submit = node("button", "Submit check", "primary"); submit.type = "submit";
    const skip = node("button", "Submit without reflections", "secondary"); skip.type = "submit";
    form.append(node("p", "Confidence and reasoning are optional. They are saved with your answers and do not affect the score.", "small"), submit, skip);
    content.append(form);
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (busy) return;
      const data = new FormData(form);
      const answers = view.questions.map((q) => answerWithReflection(q.id, data, event.submitter === skip));
      const submission_id = attempt.idFor([topic.id, view.phase], answers);
      submit.setAttribute("aria-disabled", "true"); skip.setAttribute("aria-disabled", "true");
      busy = true; content.setAttribute("aria-busy", "true"); status.textContent = "Marking your answers…";
      try {
        const result = await api(`${path()}/submit`, { submission_id, stage: view.phase, answers });
        attempt.complete(submission_id); updateView(result, true); status.textContent = "Your result is saved.";
      } catch (error) {
        status.textContent = `${error.message || "Could not save."} You can retry.`;
        if (error.status === 409) content.append(button("Refresh check", () => refresh(true)));
      } finally {
        busy = false; content.removeAttribute("aria-busy");
        submit.removeAttribute("aria-disabled"); skip.removeAttribute("aria-disabled");
      }
    });
  }
  async function resolveGenerated(moveFocus = false) {
    const result = await api(`/outcome-checks/resolve?${query()}`, undefined, "GET");
    if (result.status === "unsupported") {
      if (section.contains(document.activeElement)) {
        const title = document.getElementById("notes-view-title");
        if (title) { title.tabIndex = -1; title.focus(); }
      }
      section.hidden = true;
      return;
    }
    section.hidden = false;
    if (result.status === "ready") {
      topic = result; await refresh(moveFocus); return;
    }
    status.textContent = "";
    const restoreFocus = moveFocus && content.contains(document.activeElement);
    content.replaceChildren(node("p", "Prepare three curriculum-based question sets. This uses two AI calls the first time a topic is prepared. Results are shared for this topic."));
    const prepare = button("Prepare independent questions", async () => {
      if (busy) return;
      busy = true; prepare.setAttribute("aria-disabled", "true");
      status.textContent = "Preparing and checking questions. This may take a few minutes…";
      try {
        const prepared = await api(`/outcome-checks/prepare?${query()}`, {});
        if (prepared.status === "ready") {
          topic = prepared; await refresh(true);
        } else {
          status.textContent = "Another request is preparing these questions. Check again shortly.";
          prepare.textContent = "Check preparation status";
        }
      } catch (error) {
        status.textContent = error.message || "Questions could not be prepared. Please try again.";
      } finally { busy = false; prepare.removeAttribute("aria-disabled"); }
    });
    content.append(prepare);
    if (restoreFocus) prepare.focus();
  }
  async function initialize(moveFocus = false) {
    if (initializing) return;
    initializing = true;
    status.textContent = "Loading independent checks…";
    try {
      const data = await loadOutcomeCatalogue(api);
      const matches = data.topics.filter((entry) => matchesOutcome(selection, entry));
      topic = matches.length === 1 ? matches[0] : null;
      if (topic) { section.hidden = false; await refresh(moveFocus); }
      else await resolveGenerated(moveFocus);
    } catch {
      section.hidden = false;
      status.textContent = "Independent checks could not be loaded.";
      const restoreFocus = moveFocus && content.contains(document.activeElement);
      const retry = button("Try again", () => initialize(true));
      content.replaceChildren(retry);
      if (restoreFocus) retry.focus();
    } finally { initializing = false; }
  }
  initialize();
  return section;
}
