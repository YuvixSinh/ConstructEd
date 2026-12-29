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

export function setupNotesSidebar({ api, profileId, subjectName, levelName, openTopic }) {
  const sidebar = $("notes-sidebar"), toggle = $("notes-toggle"), close = $("notes-close");
  const backdrop = $("notes-backdrop"), tree = $("notes-tree");
  const compact = matchMedia("(max-width: 999px)");
  let open = false, signature = null, savedTopics = [], expandedKeys = new Set(), currentFeedback = null;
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
    const link = node("button", "", "notes-topic-link");
    const feedback = node("p", "", "topic-feedback");
    feedback.setAttribute("role", "status");
    link.type = "button";
    link.setAttribute("aria-label", `View notes for ${topic.topic}`);
    link.append(node("span", topic.topic));
    if (topic.node_count) link.append(node("span", `${topic.node_count} ideas`, "note-count"));
    link.addEventListener("click", async () => {
      if (currentFeedback) currentFeedback.textContent = "";
      currentFeedback = null;
      if (!topic.node_count) {
        if (profileId) {
          try {
            const query = new URLSearchParams({ topic: topic.topic, subject: topic.subject, level: topic.level });
            const result = await api(`/profiles/${encodeURIComponent(profileId)}/bot/notes?${query}`);
            if (result.notes?.length) { setOpen(false); openTopic(topic); return; }
          } catch { feedback.textContent = "Could not check this topic. Try again."; return; }
        }
        feedback.textContent = "No teaching ideas yet";
        currentFeedback = feedback;
        return;
      }
      setOpen(false);
      openTopic(topic);
    });
    parent.append(link, feedback);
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
        let saved = savedTopics.filter((t) => t.subject === subject && t.level === level), next = null;
        const fetchPage = async (after = "") => {
          const query = new URLSearchParams({ subject, level, after });
          return api(`/profiles/${encodeURIComponent(profileId)}/bot/topics?${query}`);
        };
        if (profileId) {
          const page = await fetchPage();
          saved = page.topics || []; next = page.next;
        }
        const render = () => {
          const entries = mergeTopics(catalogue, saved);
          content.replaceChildren();
          if (!entries.length) content.append(node("p", "No topics available.", "small"));
          for (const topic of entries) addTopic(content, { ...topic, subject, level });
          if (next) {
            const more = node("button", "Load more saved topics", "secondary"); more.type = "button";
            more.addEventListener("click", async () => {
              more.disabled = true;
              try { const page = await fetchPage(next); saved.push(...(page.topics || [])); next = page.next; render(); }
              catch { more.textContent = "Try loading more again"; more.disabled = false; }
            });
            content.append(more);
          }
        };
        render();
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
