import { createTopicPractice } from "./topic-practice.js";
import { catalogueFor, createAuthoredPractice, matchesAuthoredPractice } from "./authored-practice.js";
import { createOutcomeCheck } from "./outcome-checks.js";
import { createBeliefEvidence, createLinearWorkingAction } from "./belief-evidence.js";
import { createPhysicsChallenge, supportsPhysicsChallenge } from "./physics-challenge.js";
import { createFractionDiagnostic, matchesFractionDiagnostic } from "./fraction-diagnostics.js";
import { stopNotesLive } from "./notes-view.js";

const element = (tag, text, cls) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
};

export function supportsLinearWorking(selection = {}) {
  return selection.subject === "maths" && selection.level === "standard" &&
    String(selection.topic || "").trim().toLowerCase() === "linear equations";
}

// These choices open one activity at a time. Availability of the question bank
// is established from its catalogue, independently of the student's notes.
export function practiceChoices(selection, { authored = false } = {}) {
  const choices = [];
  if (authored) choices.push({ mode: "authored", title: "Practice questions", description: "Try questions from the topic bank." });
  choices.push({ mode: "taught", title: "Practice your notes", description: "Test recall of what you taught the bot." });
  choices.push({ mode: "outcome", title: "Structured learning check", description: "Check before and after studying, with a later follow-up." });
  if (supportsLinearWorking(selection)) choices.push({ mode: "working", title: "Practise working", description: "Work through a linear equation step by step." });
  if (supportsPhysicsChallenge(selection)) choices.push({ mode: "challenge", title: "Force model challenge", description: "Compare two predictions." });
  if (matchesFractionDiagnostic(selection)) choices.push({ mode: "diagnostic", title: "Fraction diagnostic", description: "Explore a possible mistake with a follow-up question." });
  return choices;
}

function renderPracticeChoices(body, selection, api, openTools) {
  const section = element("section", undefined, "practice-choices");
  const list = element("div");
  const status = element("p", "Checking available activities…", "small");
  status.setAttribute("role", "status");
  section.append(element("h2", "Choose an activity"), list, status);
  body.replaceChildren(section);
  function choiceButton({ mode, title, description }) {
      const button = element("button", undefined, "practice-choice");
      button.type = "button";
      button.append(element("span", title, "practice-choice-title"),
        element("span", description, "practice-choice-description"));
      button.addEventListener("click", () => {
        if (mode === "working") window.dispatchEvent(new CustomEvent("linear-working", { detail: selection }));
        else openTools(selection, mode);
      });
      return button;
  }
  // Keep note-based practice and any local activities usable during a catalogue outage.
  list.replaceChildren(...practiceChoices(selection).map(choiceButton));
  catalogueFor(api).then((data) => {
    if (!section.isConnected) return;
    if ((data.topics || []).some((entry) => matchesAuthoredPractice(selection, entry))) {
      // Preserve keyboard focus on the choices that were already displayed.
      list.prepend(choiceButton(practiceChoices(selection, { authored: true })[0]));
    }
    status.textContent = "";
    status.hidden = true;
  }).catch(() => {
    if (!section.isConnected) return;
    status.textContent = "The question bank could not be loaded.";
    const retry = element("button", "Retry", "secondary");
    retry.type = "button";
    retry.addEventListener("click", () => renderPracticeChoices(body, selection, api, openTools));
    section.append(retry);
  });
}

export function renderTopicTools({ selection, mode, api, profileId, subjectName, levelName, beliefId, openTools }) {
  stopNotesLive();
  const title = document.getElementById("notes-view-title");
  const context = document.getElementById("notes-view-context");
  const body = document.getElementById("notes-view-body");
  title.textContent = selection.topic;
  const label = { practice: "Independent practice", authored: "Practice questions", taught: "Practice your notes",
    outcome: "Independent learning check", belief: "Teaching evidence", working: "Practise working",
    challenge: "Force model challenge", diagnostic: "Fraction diagnostic" }[mode];
  context.textContent = `${subjectName(selection.subject)} · ${levelName(selection.level)} · ${label || "Practice"}`;
  const options = { selection, api, profileId };
  if (mode === "practice") {
    renderPracticeChoices(body, selection, api, openTools);
  } else if (mode === "belief") {
    const status = element("p", "Loading teaching evidence…");
    body.replaceChildren(status);
    api(`/profiles/${encodeURIComponent(profileId)}/bot/notes/overview?${new URLSearchParams(selection)}`, undefined, "GET")
      .then((data) => {
        if (!status.isConnected) return;
        const notes = beliefId ? data.notes.filter((note) => note.id === beliefId) : data.notes;
        if (!notes.length) { status.textContent = "No matching teaching evidence found."; return; }
        body.replaceChildren(...notes.map((note) => createBeliefEvidence({ note, ...options, openRepair: note.id === beliefId })));
        const details = body.querySelector("details");
        if (details && beliefId) details.open = true;
      }).catch(() => { if (status.isConnected) status.textContent = "Teaching evidence could not be loaded."; });
  } else {
    const factories = { authored: () => createAuthoredPractice(options), taught: () => createTopicPractice(options),
      outcome: () => createOutcomeCheck(options), working: () => createLinearWorkingAction(selection),
      challenge: () => createPhysicsChallenge(options), diagnostic: () => createFractionDiagnostic(options) };
    const activity = factories[mode]?.();
    body.replaceChildren(activity || element("p", "This activity is unavailable for this topic.", "small"));
    // The chooser already selected this activity, so avoid an extra disclosure.
    const disclosure = activity?.querySelector("details");
    if (disclosure && (mode === "taught" || mode === "challenge")) disclosure.open = true;
  }
}
