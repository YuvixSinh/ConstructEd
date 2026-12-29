import { createTopicPractice } from "./topic-practice.js";
import { createAuthoredPractice } from "./authored-practice.js";
import { createOutcomeCheck } from "./outcome-checks.js";
import { createBeliefEvidence, createLinearWorkingAction } from "./belief-evidence.js";
import { createPhysicsChallenge } from "./physics-challenge.js";
import { createFractionDiagnostic } from "./fraction-diagnostics.js";
import { stopNotesLive } from "./notes-view.js";

export function renderTopicTools({ selection, mode, api, profileId, subjectName, levelName, beliefId }) {
  stopNotesLive();
  const title = document.getElementById("notes-view-title");
  const context = document.getElementById("notes-view-context");
  const body = document.getElementById("notes-view-body");
  title.textContent = selection.topic;
  const label = { practice: "Independent practice", outcome: "Independent learning check", belief: "Teaching evidence" }[mode];
  context.textContent = `${subjectName(selection.subject)} · ${levelName(selection.level)} · ${label}`;
  const options = { selection, api, profileId };
  if (mode === "outcome") {
    body.replaceChildren(createOutcomeCheck(options));
  } else if (mode === "practice") {
    body.replaceChildren(...[createAuthoredPractice(options), createTopicPractice(options),
      createLinearWorkingAction(selection), createPhysicsChallenge(options), createFractionDiagnostic(options)].filter(Boolean));
  } else {
    const status = document.createElement("p");
    status.textContent = "Loading teaching evidence…";
    body.replaceChildren(status);
    api(`/profiles/${encodeURIComponent(profileId)}/bot/notes/overview?${new URLSearchParams(selection)}`, undefined, "GET")
      .then((data) => {
        if (!status.isConnected) return;
        const notes = beliefId ? data.notes.filter((note) => note.id === beliefId) : data.notes;
        if (!notes.length) { status.textContent = "No matching teaching evidence found."; return; }
        body.replaceChildren(...notes.map((note) => createBeliefEvidence({ note, ...options, openRepair: note.id === beliefId })));
        const details = body.querySelector("details");
        if (details && beliefId) details.open = true;
      }).catch(() => { status.textContent = "Teaching evidence could not be loaded."; });
  }
}
