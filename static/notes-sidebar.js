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

export function mergeTopics(catalogue, saved) {
  const key = (topic) => topic.trim().toLocaleLowerCase();
  const merged = new Map(catalogue.map((entry) => [key(entry.topic), { ...entry, node_count: 0 }]));
  for (const entry of saved) {
    const existing = merged.get(key(entry.topic));
    merged.set(key(entry.topic), existing
      ? { ...existing, ...entry, topic: existing.topic }
      : { ...entry });
  }
  return [...merged.values()].sort((a, b) => a.topic.localeCompare(b.topic));
}

export function selectCatalogueTopics(catalogue, subject) {
  return catalogue.filter((entry) => entry.subject === subject);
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
  let open = false, signature = null, savedTopics = [], expandedKeys = new Set();
  const catalogueCache = new Map();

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
    if (topic.node_count) {
      detail.querySelector("summary").append(node("span", ` · ${topic.node_count} ideas`, "note-count"));
    }
    const content = node("div", "", "note-content");
    detail.append(content);
    let loaded = false;
    detail.addEventListener("toggle", async () => {
      if (!detail.open || loaded) return;
      loaded = true;
      const scope = node("div", "", "note-scope");
      if (topic.focus) scope.append(node("p", `Curriculum scope · ${topic.focus}`, "small"));
      if (topic.objectives?.length) {
        const objectives = node("ul", "", "scope-objectives");
        topic.objectives.forEach((objective) => objectives.append(node("li", objective)));
        scope.append(objectives);
      }
      if (topic.source) {
        const source = node("a", "View curriculum source", "small");
        source.href = topic.source; source.target = "_blank"; source.rel = "noopener noreferrer";
        scope.append(source);
      }
      if (!topic.node_count) {
        content.replaceChildren(scope, node("p", "No taught ideas for this topic yet.", "small"));
        return;
      }
      content.replaceChildren(scope, node("p", "Loading notes…", "small"));
      try {
        const query = new URLSearchParams({ subject: topic.subject, level: topic.level, topic: topic.topic });
        const data = await api(`/profiles/${encodeURIComponent(profileId)}/bot/notes?${query}`);
        const notes = Array.isArray(data.notes) ? data.notes : [];
        content.replaceChildren(scope, ...(notes.length ? notes.map(noteCard) : [node("p", "No saved ideas for this topic.", "small")]));
      } catch {
        loaded = false;
        const retry = node("button", "Try again", "secondary");
        retry.type = "button";
        retry.addEventListener("click", () => { detail.open = false; detail.open = true; });
        content.replaceChildren(node("p", "Notes could not be loaded.", "small"), retry);
      }
    });
    parent.append(detail);
    if (expandedKeys.has(detail.dataset.key)) detail.open = true;
  }

  function addLevel(parent, subject, level) {
    const detail = branch(levelName(level), JSON.stringify([subject, level]));
    const content = node("div", "", "notes-level-content");
    detail.append(content);
    let loaded = false;
    async function load() {
      if (!detail.open || loaded) return;
      loaded = true;
      content.replaceChildren(node("p", "Loading topics…", "small"));
      const cacheKey = JSON.stringify([subject, level]);
      try {
        if (!catalogueCache.has(cacheKey)) {
          const query = new URLSearchParams({ subject, level });
          catalogueCache.set(cacheKey, api(`/curriculum?${query}`)
            .then((data) => selectCatalogueTopics(data.topics || [], subject)));
        }
        const catalogue = await catalogueCache.get(cacheKey);
        const saved = savedTopics.filter((t) => t.subject === subject && t.level === level);
        const entries = mergeTopics(catalogue, saved);
        content.replaceChildren();
        if (!entries.length) content.append(node("p", "No topics available.", "small"));
        for (const topic of entries) addTopic(content, { ...topic, subject, level });
      } catch {
        catalogueCache.delete(cacheKey);
        loaded = false;
        const retry = node("button", "Try again", "secondary");
        retry.type = "button"; retry.addEventListener("click", load);
        content.replaceChildren(node("p", "Topics could not be loaded.", "small"), retry);
      }
    }
    detail.addEventListener("toggle", load);
    parent.append(detail);
  }

  function update(topics) {
    const saved = Array.isArray(topics) ? topics : [];
    const next = JSON.stringify(saved);
    if (next === signature) return;
    signature = next;
    savedTopics = saved;
    expandedKeys = new Set([...tree.querySelectorAll("details[data-key][open]")].map((d) => d.dataset.key));
    tree.replaceChildren();
    const subjects = new Set(["maths", "biology", "chemistry", "physics", "computing", "english", "history", "geography"]);
    for (const topic of saved) subjects.add(topic.subject);
    for (const subject of [...subjects].sort((a, b) => subjectName(a).localeCompare(subjectName(b)))) {
      const subjectBranch = branch(subjectName(subject), JSON.stringify([subject]));
      for (const level of ["foundation", "standard", "challenge"]) addLevel(subjectBranch, subject, level);
      tree.append(subjectBranch);
    }
    tree.querySelectorAll("details[data-key]").forEach((detail) => { if (expandedKeys.has(detail.dataset.key)) detail.open = true; });
  }
  return { update };
}
