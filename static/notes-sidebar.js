import { searchNoteTopics } from "./notes-search.js";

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
  let open = false, signature = null, savedTopics = [], expandedKeys = new Set();
  const catalogueCache = new Map();
  const search = $("notes-search"), results = $("notes-search-results"), searchStatus = $("notes-search-status");
  let allCatalogue = null, searchRun = 0, searchTimer = null;

  function loadSearchCatalogue() {
    if (!allCatalogue) {
      allCatalogue = Promise.all(["foundation", "standard", "challenge"].map((level) =>
        api(`/curriculum?${new URLSearchParams({ subject: "other", level })}`, undefined, "GET")
          .then((data) => data.topics || [])))
        .then((groups) => groups.flat()).catch((error) => { allCatalogue = null; throw error; });
    }
    return allCatalogue;
  }

  async function runSearch(term, mine) {
    searchStatus.textContent = "Searching topics…";
    try {
      const [catalogue, personal] = await Promise.all([
        loadSearchCatalogue(),
        profileId ? api(`/profiles/${encodeURIComponent(profileId)}/bot/topic-search?${new URLSearchParams({ q: term })}`,
          undefined, "GET").then((data) => data.topics || []) : [],
      ]);
      if (mine !== searchRun) return;
      const matches = searchNoteTopics(catalogue, personal, term, levelName, subjectName);
      results.replaceChildren();
      for (const topic of matches.slice(0, 40)) {
        const button = node("button", "", "notes-topic-link search-result");
        button.type = "button";
        button.append(node("span", topic.topic), node("span", `${subjectName(topic.subject)} · ${levelName(topic.level)}`, "note-count"));
        button.addEventListener("click", () => { setOpen(false); openTopic(topic); });
        results.append(button);
      }
      searchStatus.textContent = matches.length > 40 ? `Showing 40 of ${matches.length} matches. Refine your search.`
        : matches.length ? `${matches.length} matching topics.` : "No matching topics.";
    } catch {
      if (mine === searchRun) searchStatus.textContent = "Search is unavailable. Please try again.";
    }
  }

  search.addEventListener("input", () => {
    const term = search.value.trim(), mine = ++searchRun;
    clearTimeout(searchTimer);
    results.replaceChildren();
    const active = term.length >= 2;
    tree.hidden = active; results.hidden = !active;
    searchStatus.textContent = term && !active ? "Enter at least two characters." : "";
    if (active) searchTimer = setTimeout(() => runSearch(term, mine), 200);
  });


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
    link.type = "button";
    link.setAttribute("aria-label", `View notes for ${topic.topic}`);
    link.append(node("span", topic.topic));
    if (topic.node_count) link.append(node("span", `${topic.node_count} ideas`, "note-count"));
    link.addEventListener("click", () => {
      setOpen(false);
      openTopic(topic);
    });
    parent.append(link);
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
          catalogueCache.set(cacheKey, api(`/curriculum?${query}`, undefined, "GET")
            .then((data) => selectCatalogueTopics(data.topics || [], subject)));
        }
        const catalogue = await catalogueCache.get(cacheKey);
        let saved = savedTopics.filter((t) => t.subject === subject && t.level === level), next = null;
        let annotated = [];
        const fetchPage = async (after = "") => {
          const query = new URLSearchParams({ subject, level, after });
          return api(`/profiles/${encodeURIComponent(profileId)}/bot/topics?${query}`, undefined, "GET");
        };
        if (profileId) {
          const query = new URLSearchParams({ subject, level });
          const [page, annotations] = await Promise.all([
            fetchPage().catch((error) => { if (error.status === 404) return { topics: [], next: null }; throw error; }),
            api(`/profiles/${encodeURIComponent(profileId)}/bot/personal-topics?${query}`, undefined, "GET"),
          ]);
          saved = page.topics || []; next = page.next; annotated = annotations.topics || [];
        }
        const render = () => {
          const entries = mergeTopics(catalogue, [...annotated, ...saved]);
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
    const subjects = new Set(["maths", "science", "biology", "chemistry", "physics", "computing", "english", "history", "geography", "other"]);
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
