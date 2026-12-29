// Optional reference-based practice. Creating questions requires explicit consent.
export function setupLearnerCheck({ api, profileId, show }) {
  const $ = (id) => document.getElementById(id);
  const screen = $("screen-learner-check"), status = $("check-status");
  const generate = $("check-generate"), consent = $("check-consent"), create = $("check-create");
  const form = $("check-form"), results = $("check-results"), questions = $("check-questions");
  let item = null, data = null, back = null, run = 0, busy = false, attemptId = null, submitted = false;
  const path = () => `/profiles/${encodeURIComponent(profileId)}/bot/materials/${encodeURIComponent(item.id)}/learner-check`;
  function node(tag, text, cls = "") {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }
  function newAttempt() {
    if (crypto.randomUUID) return crypto.randomUUID();
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    bytes[6] = (bytes[6] & 15) | 64; bytes[8] = (bytes[8] & 63) | 128;
    const hex = [...bytes].map((byte) => byte.toString(16).padStart(2, "0")).join("");
    return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
  }
  function reset() {
    generate.hidden = form.hidden = results.hidden = $("check-reload").hidden = true;
    questions.replaceChildren(); $("check-explanations").replaceChildren();
    consent.checked = false; consent.disabled = false; create.disabled = true; data = null;
  }
  function render(next) {
    reset(); data = next;
    $("check-context").textContent = next.title || item.title;
    if (next.status === "ready") {
      attemptId = newAttempt(); submitted = false;
      const progress = next.progress;
      status.textContent = progress?.latest
        ? `${progress.attempts} saved ${progress.attempts === 1 ? "attempt" : "attempts"}. Last score ${progress.latest.score}/${progress.latest.total}.`
        : "Questions are saved for this reference version.";
      for (const [index, question] of next.questions.entries()) {
        const field = node("fieldset", undefined, "check-question");
        field.append(node("legend", `${index + 1}. ${question.question}`));
        for (const [choice, text] of question.options.entries()) {
          const label = node("label", undefined, "check-option");
          const input = node("input"); input.type = "radio"; input.name = `q${index}`;
          input.value = String(choice); input.required = true;
          label.append(input, node("span", text)); field.append(label);
        }
        questions.append(field);
      }
      form.hidden = false;
    } else if (next.status === "generating") {
      status.textContent = "Questions are being prepared. Reload in a moment.";
      $("check-reload").hidden = false;
    } else {
      status.textContent = "No practice check has been created for this version.";
      generate.hidden = false;
      const count = next.source_chars, max = next.max_source_chars;
      const eligible = count >= 40 && count <= max;
      $("check-limits").textContent = eligible ? `${count.toLocaleString()} characters will be sent.`
        : `Choose or edit a reference to contain 40–${max.toLocaleString()} characters before generating a check.`;
      consent.disabled = !eligible;
    }
  }
  async function load() {
    const mine = ++run; reset(); status.textContent = "Loading practice…";
    try {
      const next = await api(path());
      if (mine === run) render(next);
    } catch (error) {
      if (mine === run) { status.textContent = error.message || "Could not load the check."; $("check-reload").hidden = false; }
    }
  }
  function open(reference, onBack) {
    item = reference; back = onBack; busy = false; consent.disabled = false; $("check-submit").disabled = false;
    $("check-context").textContent = reference.title; show("learner-check"); load();
  }
  $("check-back").addEventListener("click", () => { ++run; back?.(); });
  $("check-reload").addEventListener("click", load);
  form.addEventListener("change", () => { if (submitted && !busy) { attemptId = newAttempt(); submitted = false; } });
  consent.addEventListener("change", () => { create.disabled = !consent.checked || busy; });
  create.addEventListener("click", async () => {
    if (!consent.checked || busy || !data) return;
    busy = true; create.disabled = true; consent.disabled = true;
    const mine = ++run; status.textContent = "Generating questions. This may take a minute…";
    try {
      const next = await api(path(), { version: data.version, consent: true });
      if (mine === run) render(next);
    } catch (error) {
      if (mine === run) { status.textContent = error.message || "Question generation failed. Try again."; $("check-reload").hidden = false; }
    } finally { if (mine === run) { busy = false; consent.disabled = false; create.disabled = !consent.checked; } }
  });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (busy || !data) return;
    const values = new FormData(form);
    const answers = data.questions.map((_, i) => Number(values.get(`q${i}`)));
    busy = true; submitted = true; $("check-submit").disabled = true;
    const choices = [...questions.querySelectorAll("input")]; choices.forEach((choice) => { choice.disabled = true; });
    const mine = ++run; status.textContent = "Checking answers…";
    try {
      const scored = await api(path() + "/score", { version: data.version, answers, attempt_id: attemptId });
      if (mine !== run) return;
      data.progress = { attempts: scored.attempts, latest: scored };
      form.hidden = true; results.hidden = false; status.textContent = "Practice result saved to this profile.";
      $("check-score").textContent = `${scored.score} / ${scored.total} correct`;
      const host = $("check-explanations"); host.replaceChildren();
      for (const [i, result] of scored.results.entries()) {
        const part = node("div", undefined, "check-explanation");
        const correct = typeof result.correct_option === "number" ? data.questions[i].options[result.correct_option] : result.correct_option;
        part.append(node("h3", `Question ${i + 1} · ${result.correct ? "Correct" : "Review"}`),
          node("p", `Answer: ${correct}`), node("blockquote", result.quote));
        host.append(part);
      }
      $("check-result-title").focus();
    } catch (error) {
      if (mine === run) { status.textContent = error.message || "Answers could not be checked."; $("check-reload").hidden = false; }
    } finally {
      if (mine === run) {
        busy = false; $("check-submit").disabled = false; choices.forEach((choice) => { choice.disabled = false; });
      }
    }
  });
  $("check-retry").addEventListener("click", () => { if (data) { render(data); $("check-questions").querySelector("input")?.focus(); } });
  return { open };
}
