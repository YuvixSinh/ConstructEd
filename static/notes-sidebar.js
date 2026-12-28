const $ = (id) => document.getElementById(id);
function node(tag, text = "", className = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  if (className) element.className = className;
  return element;
}

function branch(label, key) {
  const detail = node("details", "", "notes-branch");
  detail.dataset.key = key;
  detail.append(node("summary", label));
  return detail;
}

function noteCard(note) {
  const card = node("article", "", "note-card");
  card.append(node("p", note.text), node("p", `${note.status} · ${note.confidence} confidence`, "small"));
  if (note.history?.length) {
    const history = node("details", "", "note-history");
    history.append(node("summary", "Teaching evidence"));
    for (const change of note.history) {
      const entry = node("div", "", "note-evidence");
      entry.append(node("p", `${change.op} · ${change.evidence_type}${change.from_drawing ? " · Drawing" : ""}`, "small"));
      if (change.before && change.after) entry.append(node("p", `${change.before} → ${change.after}`));
      if (change.quote) entry.append(node("blockquote", change.quote));
      history.append(entry);
    }
    card.append(history);
  }
  return card;
}

export function setupNotesSidebar({ api, profileId, subjectName, levelName }) {
  const sidebar = $("notes-sidebar"), toggle = $("notes-toggle"), close = $("notes-close");
  const backdrop = $("notes-backdrop"), tree = $("notes-tree");
  const compact = matchMedia("(max-width: 999px)");
  let open = false, signature = null;

  function syncViewport() {
    const modal = open && compact.matches;
    document.body.classList.toggle("notes-modal", modal);
    if (modal) {
      sidebar.setAttribute("role", "dialog");
      sidebar.setAttribute("aria-modal", "true");
      if (!sidebar.contains(document.activeElement)) close.focus();
    } else {
      sidebar.removeAttribute("role");
      sidebar.removeAttribute("aria-modal");
    }
  }
  function setOpen(value) {
    open = value;
    document.body.classList.toggle("notes-open", value);
    sidebar.inert = !value;
    sidebar.setAttribute("aria-hidden", String(!value));
    toggle.setAttribute("aria-expanded", String(value));
    backdrop.hidden = !value;
    syncViewport();
    (value ? close : toggle).focus();
  }
  compact.addEventListener("change", syncViewport);
  toggle.addEventListener("click", () => setOpen(!open));
  close.addEventListener("click", () => setOpen(false));
  backdrop.addEventListener("click", () => setOpen(false));
  document.addEventListener("keydown", (event) => {
    if (!open || document.querySelector("dialog[open]")) return;
    if (event.key === "Escape") { event.preventDefault(); setOpen(false); return; }
    if (event.key !== "Tab" || !compact.matches) return;
    const controls = [...sidebar.querySelectorAll("button:not([disabled]), a[href], summary, input:not([disabled])")]
      .filter((control) => {
        for (let parent = control.parentElement; parent && parent !== sidebar; parent = parent.parentElement) {
          if (parent.matches("details:not([open])") && control !== parent.querySelector(":scope > summary")) return false;
        }
        return true;
      });
    const first = controls[0], last = controls[controls.length - 1];
    if (!first) return;
    if (event.shiftKey && (document.activeElement === first || !sidebar.contains(document.activeElement))) {
      event.preventDefault(); last.focus();
    } else if (!event.shiftKey && (document.activeElement === last || !sidebar.contains(document.activeElement))) {
      event.preventDefault(); first.focus();
    }
  });

  function addTopic(parent, topic) {
    const detail = branch(topic.topic, JSON.stringify([topic.subject, topic.level, topic.topic]));
    const content = node("div", "", "note-content");
    detail.append(content);
    let loaded = false;
    detail.addEventListener("toggle", async () => {
      if (!detail.open || loaded) return;
      loaded = true;
      content.replaceChildren(node("p", "Loading notes…", "small"));
      try {
        const query = new URLSearchParams({ subject: topic.subject, level: topic.level, topic: topic.topic });
        const data = await api(`/profiles/${encodeURIComponent(profileId)}/bot/notes?${query}`);
        const notes = Array.isArray(data.notes) ? data.notes : [];
        content.replaceChildren(...(notes.length ? notes.map(noteCard) : [node("p", "No saved ideas for this topic.", "small")]));
      } catch {
        loaded = false;
        const retry = node("button", "Try again", "secondary");
        retry.type = "button";
        retry.addEventListener("click", () => { detail.open = false; detail.open = true; });
        content.replaceChildren(node("p", "Notes could not be loaded.", "small"), retry);
      }
    });
    parent.append(detail);
  }

  function update(topics) {
    const saved = topics.filter((topic) => topic.node_count > 0);
    const next = JSON.stringify(saved);
    if (next === signature) return;
    signature = next;
    const expanded = new Set([...tree.querySelectorAll("details[data-key][open]")].map((d) => d.dataset.key));
    tree.replaceChildren();
    if (!saved.length) { tree.append(node("p", "No taught ideas yet. Start a lesson to build your bot's notes.", "small")); return; }
    const subjects = new Map();
    for (const topic of saved) {
      if (!subjects.has(topic.subject)) subjects.set(topic.subject, new Map());
      const levels = subjects.get(topic.subject);
      if (!levels.has(topic.level)) levels.set(topic.level, []);
      levels.get(topic.level).push(topic);
    }
    for (const [subject, levels] of [...subjects].sort(([a], [b]) => subjectName(a).localeCompare(subjectName(b)))) {
      const subjectBranch = branch(subjectName(subject), JSON.stringify([subject]));
      for (const [level, entries] of [...levels].sort(([a], [b]) => levelName(a).localeCompare(levelName(b)))) {
        const levelBranch = branch(levelName(level), JSON.stringify([subject, level]));
        entries.sort((a, b) => a.topic.localeCompare(b.topic)).forEach((topic) => addTopic(levelBranch, topic));
        subjectBranch.append(levelBranch);
      }
      tree.append(subjectBranch);
    }
    tree.querySelectorAll("details[data-key]").forEach((detail) => { if (expanded.has(detail.dataset.key)) detail.open = true; });
  }
  return { update };
}
