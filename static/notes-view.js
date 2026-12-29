import { watchNotesUpdates, announceNotesUpdated } from "./notes-updates.js";
import { createTurnDraft, randomTurnId } from "./turn-draft.js";

const element = (tag, text = "", className = "") => {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
};

let stopLive = null;
export function stopNotesLive() {
  stopLive?.();
  stopLive = null;
}

// Preserve connected controls when refreshing a view.
export function reconcileChildren(parent, desired) {
  const keep = new Set(desired);
  for (const child of [...parent.childNodes]) if (!keep.has(child)) parent.removeChild(child);
  desired.forEach((child, index) => {
    const current = parent.childNodes[index] || null;
    if (current !== child) parent.insertBefore(child, current);
  });
}

export function renderNotesView({ selection, api, profileId, subjectName, levelName }) {
  stopNotesLive();
  document.getElementById("notes-view-title").textContent = selection.topic;
  document.getElementById("notes-view-context").textContent =
    `${subjectName(selection.subject)} · ${levelName(selection.level)}`;
  const body = document.getElementById("notes-view-body");
  const notes = element("section", "", "taught-notes");
  notes.append(element("h2", "Your notes"));
  const content = element("div", "Loading notes…", "notes-content");
  content.setAttribute("aria-live", "polite");
  notes.append(content);
  const resources = element("div", "", "notes-resources");
  const annotations = element("details", "", "notes-annotations");
  annotations.append(element("summary", "Add annotations"));
  const form = element("form", "", "annotation-form");
  const label = element("label", "What would you like to add?");
  const input = element("textarea");
  input.id = "topic-annotation";
  label.htmlFor = input.id;
  input.rows = 3; input.maxLength = 600; input.required = true;
  input.placeholder = "Add an explanation or correction…";
  const save = element("button", "Add annotation", "primary");
  save.type = "submit";
  const status = element("p", "", "small");
  status.setAttribute("role", "status");
  form.append(label, input, save, status);
  annotations.append(form);
  body.replaceChildren(notes, resources, annotations);
  import("./topic-resources.js").then(({ createTopicResources }) => {
    resources.replaceChildren(createTopicResources(selection));
  }).catch(() => { resources.replaceChildren(element("p", "Resources could not be loaded.", "small")); });

  const path = `/profiles/${encodeURIComponent(profileId)}/bot/notes`;
  const draft = createTurnDraft(randomTurnId);
  let live = true, running = false, queued = false, signature = null, saving = false;
  function display(data) {
    const revision = data.revision?.revision;
    const next = JSON.stringify(revision || null);
    if (signature === next) return;
    signature = next;
    if (!revision?.sections?.length) {
      content.replaceChildren(element("p", "No notes yet. Teach this topic or add an annotation.", "small"));
      return;
    }
    const groups = [];
    for (const group of revision.sections) {
      const section = element("div", "", "notes-group");
      if (group.heading && revision.sections.length > 1) section.append(element("h3", group.heading));
      const list = element("ul");
      for (const point of group.points || []) {
        list.append(element("li", point.uncertain ? `${point.text} (needs review)` : point.text));
      }
      section.append(list); groups.push(section);
    }
    content.replaceChildren(...groups);
  }
  async function refresh() {
    if (!live) return;
    if (running) { queued = true; return; }
    running = true;
    try {
      const data = await api(`${path}/overview?${new URLSearchParams(selection)}`, undefined, "GET");
      if (live && !saving) display(data);
      else if (live) queued = true;
    } catch {
      if (live && signature === null) {
        const retry = element("button", "Retry", "secondary");
        retry.type = "button"; retry.addEventListener("click", refresh);
        content.replaceChildren(element("p", "Notes could not be loaded.", "small"), retry);
      }
    } finally {
      running = false;
      if (queued && live && !saving) { queued = false; refresh(); }
    }
  }
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const text = input.value.trim();
    if (!text || saving) return;
    const id = draft.idFor(profileId, text);
    saving = true; save.disabled = true; input.disabled = true;
    status.textContent = "Saving…";
    try {
      const data = await api(`${path}/annotations`, { ...selection, text, annotation_id: id });
      draft.complete(id);
      if (!live) return;
      display(data);
      input.value = ""; status.textContent = "Annotation added to your notes.";
      announceNotesUpdated(profileId);
    } catch (error) {
      if (live) status.textContent = error.message || "Could not save the annotation. Try again.";
    } finally {
      saving = false; save.disabled = false; input.disabled = false;
      if (queued && live) { queued = false; refresh(); }
    }
  });
  const unwatch = watchNotesUpdates(profileId, refresh);
  stopLive = () => { live = false; unwatch(); };
  refresh();
}
