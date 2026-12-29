import { randomTurnId } from "./turn-draft.js";

export function matchesFractionDiagnostic(selection) {
  const topic = String(selection?.topic || "").trim().toLowerCase();
  return selection?.subject === "maths" && selection?.level === "standard" &&
    ["fractions", "adding fractions", "fraction arithmetic"].includes(topic);
}

export function validFractionAnswer(value) {
  const text = String(value || "").trim();
  if (text.toLowerCase() === "unsure") return true;
  const match = text.match(/^([+-]?\d{1,6})(?:\s*\/\s*([+-]?\d{1,6}))?$/);
  return Boolean(match && (match[2] === undefined || !/^[-+]?0+$/.test(match[2])));
}

export function formatFractionQuestion(question) {
  return question ? String(question.left) + " + " + String(question.right) : "";
}

export function diagnosticLabel(classification) {
  return { supported: "Pattern supported by these answers", not_enough_evidence: "Not enough evidence",
    needs_review: "Needs review" }[classification] || "Needs review";
}

export function createFractionDiagnostic({ api, profileId, selection }) {
  if (!matchesFractionDiagnostic(selection)) return null;
  const node = (tag, text, cls) => {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  };
  const button = (label, action) => {
    const el = node("button", label, "secondary");
    el.type = "button"; el.addEventListener("click", action); return el;
  };
  const section = node("section", undefined, "revision-section fraction-diagnostic");
  const content = node("div", undefined, "fraction-diagnostic-content");
  const status = node("p", "", "small");
  status.setAttribute("role", "status");
  const history = node("details", undefined, "fraction-diagnostic-history");
  const historyList = node("div");
  const historyStatus = node("p", "", "small");
  historyStatus.setAttribute("role", "status");
  const older = button("Load older diagnostics", () => loadHistory(true));
  older.hidden = true;
  history.append(node("summary", "Earlier diagnostics"), historyList, historyStatus, older);
  section.append(node("h2", "Fraction addition diagnostic"),
    node("p", "Try an unaided question and a follow-up. Feedback is tentative and your first answer stays saved.", "small"),
    content, status, history);
  const storageKey = "getit-fraction-diagnostic:" + profileId;
  let id = null, state = null, busy = false;
  let historyCursor = null, historyRequest = 0;
  try { id = sessionStorage.getItem(storageKey); } catch { /* Storage is optional. */ }
  const remember = () => {
    try { if (id) sessionStorage.setItem(storageKey, id); else sessionStorage.removeItem(storageKey); } catch { /* Storage is optional. */ }
  };
  const base = () => "/profiles/" + encodeURIComponent(profileId) + "/fraction-diagnostics";
  const item = () => base() + "/" + encodeURIComponent(id);

  async function loadHistory(append = false) {
    const request = ++historyRequest;
    const cursor = append ? historyCursor : null;
    historyStatus.textContent = "Loading earlier diagnostics…";
    older.disabled = true;
    try {
      const page = await api(base() + "?limit=10" + (cursor ? "&before=" + encodeURIComponent(cursor) : ""), undefined, "GET");
      if (request !== historyRequest) return;
      if (!append) historyList.replaceChildren();
      for (const entry of page.items) {
        const row = node("p", undefined, "fraction-diagnostic-history-row");
        const date = new Date(entry.created_at * 1000).toLocaleDateString("en-GB", { dateStyle: "medium" });
        const stage = { first: "First answer", followup: "Follow-up", complete: "Complete" }[entry.status] || "Saved";
        row.append(node("span", date + " · " + formatFractionQuestion(entry.first_question) + " · " + stage),
          button("Open diagnostic", () => {
            if (busy) return;
            id = entry.id; remember(); start();
          }));
        historyList.append(row);
      }
      historyCursor = page.next_before;
      older.hidden = !historyCursor;
      historyStatus.textContent = !historyList.childElementCount ? "No saved diagnostics yet." : "";
    } catch (error) {
      if (request !== historyRequest) return;
      historyStatus.textContent = error.message || "Could not load earlier diagnostics. Please retry.";
      const retry = button("Retry history", () => { retry.remove(); loadHistory(append); });
      historyList.append(retry);
    } finally {
      if (request === historyRequest) older.disabled = false;
    }
  }
  history.addEventListener("toggle", () => { if (history.open) loadHistory(); });
  const refreshHistory = () => { if (history.open) loadHistory(); };

  function focusHeading() {
    const heading = content.querySelector("h3");
    if (heading) { heading.tabIndex = -1; heading.focus({ preventScroll: true }); }
  }
  function setBusy(value) {
    busy = value;
    for (const control of content.querySelectorAll("button, input")) control.disabled = value;
  }
  async function start(fresh = false) {
    if (busy) return;
    const create = fresh || !id;
    if (create) { id = randomTurnId(); remember(); }
    setBusy(true); status.textContent = "Loading diagnostic…";
    try {
      let next;
      try { next = create ? await api(base(), { attempt_id: id }) : await api(item(), undefined, "GET"); }
      catch (error) {
        if (error.status !== 404) throw error;
        next = await api(base(), { attempt_id: id });
      }
      state = next; render(true); status.textContent = "";
      if (create) refreshHistory();
    } catch (error) {
      status.textContent = error.message || "Could not load the diagnostic. Please retry.";
      renderEntry();
    } finally { setBusy(false); }
  }
  function renderEntry() {
    content.replaceChildren(button(id ? "Resume diagnostic" : "Start diagnostic", () => start()));
  }
  function answerForm(stage, question) {
    const form = node("form", undefined, "fraction-diagnostic-form");
    const label = node("label", "Your answer");
    const input = node("input");
    input.type = "text"; input.required = true; input.maxLength = 32; input.autocomplete = "off";
    input.placeholder = "Whole number or fraction";
    label.append(input);
    const submit = node("button", "Save answer", "secondary"); submit.type = "submit";
    const unsure = button("I'm unsure", () => save("unsure"));
    form.append(node("p", formatFractionQuestion(question), "fraction-diagnostic-question"), label, submit, unsure);
    async function save(answer) {
      if (busy) return;
      if (!validFractionAnswer(answer)) {
        status.textContent = "Enter a whole number or a fraction with a nonzero denominator.";
        input.focus(); return;
      }
      setBusy(true); status.textContent = "Saving your answer…";
      try {
        state = await api(item() + "/answer", { stage, answer });
        render(true); status.textContent = "Answer saved.";
        refreshHistory();
      } catch (error) {
        // A response can be lost after the server saves the answer. Reconcile before retrying.
        try {
          const latest = await api(item(), undefined, "GET");
          const advanced = stage === "assisted" ? Boolean(latest.assisted_result) : latest.status !== stage;
          if (advanced) { state = latest; render(true); status.textContent = "Your answer was saved."; refreshHistory(); return; }
        } catch { /* Keep the typed answer for retry. */ }
        status.textContent = error.message || "Could not save your answer. Please retry.";
      } finally { setBusy(false); }
    }
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      save(input.value.trim());
    });
    return form;
  }
  async function startAssisted() {
    if (busy) return;
    setBusy(true); status.textContent = "Preparing the assisted retry…";
    try { state = await api(item() + "/assisted", {}); render(true); status.textContent = ""; }
    catch (error) { status.textContent = error.message || "Could not prepare the retry. Please try again."; }
    finally { setBusy(false); }
  }
  function render(focus = false) {
    content.replaceChildren();
    if (state.status === "first" || state.status === "followup") {
      const first = state.status === "first";
      content.append(node("h3", first ? "First answer · unaided" : "Follow-up · unaided"),
        node("p", first ? "Answer without hints. Feedback appears after the follow-up." : "Your first answer is saved. Answer this separate question.", "small"),
        answerForm(state.status, state.question));
    } else if (state.status === "complete") {
      content.append(node("h3", "Diagnostic feedback"));
      if (state.first_question) content.append(node("p", "First question · " + formatFractionQuestion(state.first_question)));
      if (state.first_answer != null) content.append(node("p", "First answer · " + state.first_answer, "small"));
      if (state.followup_question) content.append(node("p", "Follow-up question · " + formatFractionQuestion(state.followup_question)));
      if (state.followup_answer != null) content.append(node("p", "Follow-up answer · " + state.followup_answer, "small"));
      const feedback = state.feedback;
      if (feedback) {
        content.append(node("h4", diagnosticLabel(feedback.classification)), node("p", feedback.explanation));
        if (feedback.selection_reason) content.append(node("p", "Why this follow-up was chosen · " + feedback.selection_reason, "small"));
        if (feedback.prediction) content.append(node("p", "Prediction · " + feedback.prediction.expected +
          " · Observed · " + feedback.prediction.observed, "small"));
        if (feedback.next_step) content.append(node("p", "Suggested next step · " + feedback.next_step));
      }
      if (state.worked_examples) {
        const worked = node("details");
        worked.append(node("summary", "Review the worked answers"));
        for (const [name, example] of Object.entries(state.worked_examples)) {
          worked.append(node("p", (name === "first" ? "First question" : "Follow-up") +
            ": use denominator " + example.denominator + ", giving " + example.left + " + " +
            example.right + " = " + example.answer + "."));
        }
        content.append(worked);
      }
      if (state.assisted_result) {
        content.append(node("h4", "Assisted retry saved"),
          state.assisted_answer != null ? node("p", "Your assisted answer · " + state.assisted_answer, "small") : node("span"),
          node("p", state.assisted_result.correct ? "Correct" : "Review this step"),
          node("p", state.assisted_result.explanation));
      } else if (state.assisted_question) {
        content.append(node("h4", "Optional assisted retry"),
          node("p", state.assisted_hint || feedback?.next_step || "Use the feedback above to guide your retry.", "small"),
          answerForm("assisted", state.assisted_question));
      } else {
        content.append(button("Try an assisted question", startAssisted));
      }
      content.append(button("Start a new diagnostic", () => start(true)));
    } else {
      content.append(node("p", "This diagnostic could not be displayed. Please reload."),
        button("Reload diagnostic", () => start()));
    }
    if (focus) focusHeading();
  }
  renderEntry();
  return section;
}
