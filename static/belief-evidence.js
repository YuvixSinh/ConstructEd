import { randomTurnId } from "./turn-draft.js";

const node = (tag, text, cls) => {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
};
const button = (label, action) => {
  const el = node("button", label, "secondary");
  el.type = "button"; el.addEventListener("click", action);
  return el;
};

export function turnLink(source, profileId, selection) {
  const params = new URLSearchParams({ profile_id: profileId, brain_id: source.brain_id,
    message_id: source.message_id, ...selection });
  return `/static/belief-turn.html?${params}`;
}

export function createLinearWorkingAction(selection) {
  if (selection?.subject !== "maths" || selection?.level !== "standard" ||
      String(selection.topic).trim().toLowerCase() !== "linear equations") return null;
  const section = node("section", undefined, "revision-section");
  section.append(node("h2", "Practise working"), node("p", "Check each typed step of a linear equation.", "small"),
    button("Practise working", () => window.dispatchEvent(new CustomEvent("linear-working", { detail: selection }))));
  return section;
}

export function createBeliefEvidence({ note, api, profileId, selection, openRepair = false }) {
  const card = node("article", undefined, "note-card");
  card.id = `belief-${note.id}`;
  card.append(node("p", note.text), node("p", `${note.status} · ${note.confidence} confidence`, "small"));
  const details = node("details", undefined, "note-history");
  details.append(node("summary", "Inspect teaching evidence"));
  const content = node("div"), status = node("p", "", "small");
  status.setAttribute("role", "status"); details.append(content, status); card.append(details);
  const base = `/profiles/${encodeURIComponent(profileId)}/bot/belief-evidence/${encodeURIComponent(note.id)}`;
  const path = (suffix = "", extra = {}) => `${base}${suffix}?${new URLSearchParams({ ...selection, ...extra })}`;
  let loaded = false, fingerprint, busy = false, pendingId = null, pendingFollowup = null;

  function showChanges(changes, next) {
    const host = node("div");
    for (const change of changes) {
      const item = node("div", undefined, "note-evidence");
      item.append(node("p", `${change.op} · ${change.evidence_type}`, "small"));
      if (change.before || change.after) {
        const comparison = node("div", undefined, "belief-comparison");
        if (change.before) comparison.append(node("p", `Earlier · ${change.before}`));
        if (change.after) comparison.append(node("p", `Revised · ${change.after}`));
        item.append(comparison);
      }
      if (change.source) {
        if (change.source.quote) item.append(node("blockquote", change.source.quote));
        const link = node("a", change.source.kind === "drawing" ? "Open original saved drawing" : "Open original saved turn");
        link.href = turnLink(change.source, profileId, selection); link.target = "_blank"; link.rel = "noopener noreferrer";
        item.append(link);
      } else item.append(node("p", "Original saved turn unavailable.", "small"));
      host.append(item);
    }
    if (next !== null) {
      const more = button("Earlier evidence", async () => {
        more.disabled = true;
        try { const result = await api(path("", { before: next }), undefined, "GET");
          more.replaceWith(showChanges(result.changes, result.next_before));
        } catch (error) { status.textContent = error.message || "Could not load earlier evidence."; more.disabled = false; }
      });
      host.append(more);
    }
    return host;
  }

  function showCheck(check, host, current = false) {
    host.replaceChildren();
    if (check.status === "generating" || check.status === "marking") {
      host.append(node("p", "This check is being prepared or marked.", "small"), button("Refresh checks", loadChecks)); return;
    }
    if (check.status === "answered") {
      const labels = { supported: "Supported by your answer", not_enough_evidence: "Not enough evidence", needs_review: "Needs review" };
      host.append(node("p", check.question.prompt), node("p", `Your answer · ${check.answer}`),
        node("h4", labels[check.feedback.classification] || "Needs review"), node("p", check.feedback.explanation),
        node("p", `Suggested next step · ${check.feedback.next_step}`), node("p", `Example answer · ${check.expected_answer}`));
      const quote = check.feedback.evidence_quote;
      if (quote && check.answer.includes(quote)) {
        const excerpt = node("blockquote");
        excerpt.append(node("mark", quote));
        host.append(node("p", "Supporting excerpt from your answer", "small"), excerpt);
      } else {
        host.append(node("p", "No exact supporting excerpt was identified.", "small"));
      }
      for (const correction of check.feedback.learner_corrections || []) {
        host.append(node("p", `Your correction · ${correction.text}`, "note-evidence"));
      }
      if (current && check.followup_of) host.append(node("p", "Delayed follow-up of an earlier check.", "small"));
      if (current && check.followup_due_at && !check.followup_id) {
        const due = new Date(check.followup_due_at * 1000);
        if (due.getTime() > Date.now()) {
          host.append(node("p", `A fresh delayed check is available ${due.toLocaleString("en-GB")}.`, "small"));
        } else {
          host.append(node("p", "A fresh delayed question can help you revisit this idea without hints. Creating it sends the idea and topic to the AI service.", "small"),
            button("Create delayed follow-up", () => createCheck(check)));
        }
      }
      const details = node("details"), form = node("form"), label = node("label", "How should this interpretation be corrected?");
      const input = node("textarea"); input.required = true; input.maxLength = 600; label.append(input);
      const submit = node("button", "Save your correction", "secondary"); submit.type = "submit";
      form.append(label, submit); details.append(node("summary", "Correct this interpretation"), form); host.append(details);
      let pending = null;
      form.addEventListener("submit", async (event) => {
        event.preventDefault(); if (busy || !input.value.trim()) return;
        const text = input.value.trim();
        if (!pending || pending.text !== text) pending = { correction_id: randomTurnId(), text };
        busy = submit.disabled = true; status.textContent = "Saving your correction…";
        try {
          await api(path(`/repair-checks/${encodeURIComponent(check.attempt_id)}/corrections`), pending);
          await loadChecks(); status.textContent = "Your correction is saved alongside the original feedback.";
        } catch (error) {
          status.textContent = error.message || "Could not save your correction. Please retry.";
        } finally { busy = submit.disabled = false; }
      });
      return;
    }
    if (check.status !== "ready" || !check.question) return;
    const form = node("form"), label = node("label", check.question.prompt), input = node("textarea");
    input.required = true; input.maxLength = 2000; label.append(input);
    const submit = node("button", "Send answer for feedback", "primary"); submit.type = "submit";
    form.append(label, submit); host.append(form);
    form.addEventListener("submit", async (event) => {
      event.preventDefault(); if (busy) return;
      busy = submit.disabled = true; status.textContent = "Checking your answer…";
      try {
        const result = await api(path(`/repair-checks/${encodeURIComponent(check.attempt_id)}/answer`), { answer: input.value });
        if (result.status === "answered") { pendingId = null; await loadChecks(); }
        else showCheck(result, host);
        status.textContent = result.status === "answered" ? "Feedback saved." : "Feedback is being prepared.";
      } catch (error) { status.textContent = error.message || "Could not check your answer. Please retry."; }
      finally { busy = submit.disabled = false; }
    });
  }

  const checks = node("div");
  async function createCheck(parent = null, expired = null) {
    if (busy) return;
    busy = true; status.textContent = "Preparing a fresh question…";
    if (parent) {
      if (pendingFollowup?.parent !== parent.attempt_id) pendingFollowup = { parent: parent.attempt_id, id: expired?.attempt_id || randomTurnId() };
    } else {
      if (expired) pendingId = expired.attempt_id;
      pendingId ||= randomTurnId();
    }
    try {
      const result = await api(path("/repair-checks"), { attempt_id: parent ? pendingFollowup.id : pendingId,
        fingerprint, consent: true, ...(parent ? { followup_of: parent.attempt_id } : {}) });
      if (result.status !== "generating") { if (parent) pendingFollowup = null; else pendingId = null; }
      showCheck(result, checks); status.textContent = "";
    } catch (error) { status.textContent = error.message || "Could not create the check. Please retry."; }
    finally { busy = false; }
  }
  async function loadChecks() {
    status.textContent = "Loading repair checks…";
    try {
      const data = await api(path("/repair-checks"), undefined, "GET");
      const current = data.attempts.find((a) => a.fingerprint === fingerprint);
      if (current && current.status !== "generating") pendingId = null;
      checks.replaceChildren();
      if (current) showCheck(current, checks, true);
      if (!current || current.status === "answered" || current.status === "expired") {
        const create = button(current ? "Create a fresh check" : "Create a focused check", () =>
          createCheck(current?.status === "expired" && current.followup_of ? { attempt_id: current.followup_of } : null,
            current?.status === "expired" ? current : null));
        checks.append(node("p", "Creating a check sends this idea and its topic to the AI service. Your answer is sent when you request feedback.", "small"), create);
      }
      const earlier = data.attempts.filter((a) => a.status === "answered" && a.attempt_id !== current?.attempt_id);
      if (earlier.length) {
        const history = node("details"); history.append(node("summary", "Earlier checks"));
        for (const check of earlier) {
          const entry = node("div", undefined, "note-evidence");
          entry.append(node("p", `Idea at the time · ${check.belief_text}`));
          showCheck(check, entry, check.fingerprint === fingerprint); history.append(entry);
        }
        checks.append(history);
      }
      status.textContent = "";
    } catch (error) { status.textContent = error.message || "Could not load checks."; }
  }

  async function load() {
    status.textContent = "Loading evidence…";
    try {
      const result = await api(path(), undefined, "GET");
      fingerprint = result.belief.fingerprint;
      content.replaceChildren(node("h4", "Current saved belief"), node("p", result.belief.text),
        showChanges(result.changes, result.next_before));
      if (result.belief.status !== "replaced") {
        content.append(button("Teach a correction", () => window.dispatchEvent(new CustomEvent("teach-correction", { detail: selection }))));
        const repair = button("Repair this idea", () => { repair.hidden = true; content.append(checks); loadChecks(); });
        content.append(repair);
        if (openRepair) { repair.hidden = true; content.append(checks); loadChecks(); }
      } else if (result.belief.replaced_by) {
        const replacement = node("a", "Go to the revised belief");
        replacement.href = `#belief-${result.belief.replaced_by}`;
        replacement.addEventListener("click", (event) => {
          event.preventDefault(); const target = document.getElementById(`belief-${result.belief.replaced_by}`);
          if (target) { target.scrollIntoView(); target.querySelector("summary")?.focus(); }
        });
        content.append(replacement);
      }
      status.textContent = ""; loaded = true;
    } catch (error) {
      status.textContent = error.message || "Could not load evidence.";
      content.replaceChildren(button("Retry evidence", load));
    }
  }
  details.addEventListener("toggle", () => { if (details.open && !loaded) load(); });
  return card;
}
