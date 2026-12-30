// Browse personal topics without loading the entire notebook into the page.
export function setupNotesLibrary({ api, profileId, openTopic, subjectName, levelName }) {
  const $ = (id) => document.getElementById(id);
  const subject = $("library-subject"), level = $("library-level"), search = $("library-search");
  const list = $("library-list"), status = $("library-status"), more = $("library-more");
  const tabs = [...document.querySelectorAll("[data-library-mode]")];
  for (const [target, source] of [[subject, "subject"], [level, "level"]]) {
    target.replaceChildren(...[...$(source).options].map((option) => option.cloneNode(true)));
    target.value = $(source).value;
  }
  const curriculumFilters = { subject: subject.value, level: level.value };
  for (const [select, label] of [[subject, "All subjects"], [level, "All levels"]]) {
    const option = document.createElement("option"); option.value = ""; option.textContent = label;
    select.prepend(option); select.value = "";
  }
  const base = `/profiles/${encodeURIComponent(profileId)}/bot`;
  let mode = "saved", request = 0, next = null, timer = null, loading = false, catalogue = [];
  const savedFilters = { subject: "", level: "" };
  const node = (tag, text, cls) => {
    const element = document.createElement(tag);
    if (text) element.textContent = text;
    if (cls) element.className = cls;
    return element;
  };
  const get = (path) => api(path, undefined, "GET");
  function appendRows(topics) {
    const seen = new Set([...list.children].map((row) => row.dataset.topicKey));
    for (const item of topics) {
      const key = JSON.stringify([item.subject, item.level, item.topic.toLocaleLowerCase()]);
      if (seen.has(key)) continue;
      seen.add(key);
      const row = node("button", "", "library-row");
      row.type = "button"; row.dataset.topicKey = key;
      row.append(node("strong", item.topic), node("span", `${subjectName(item.subject)} · ${levelName(item.level)}`, "small"));
      row.addEventListener("click", () => openTopic(item));
      list.append(row);
    }
  }
  async function refresh(append = false) {
    clearTimeout(timer);
    const mine = ++request, query = search.value.trim(), filters = { subject: subject.value, level: level.value };
    const cursor = append ? next : null;
    loading = true; more.hidden = true;
    if (!append) { list.replaceChildren(); next = null; }
    status.textContent = "Loading topics…";
    try {
      let topics = [], following = null;
      if (mode === "curriculum") {
        if (!append) {
          const params = new URLSearchParams({ ...filters, ...(query ? { q: query } : {}) });
          const data = await get(`/curriculum?${params}`);
          if (mine !== request) return;
          catalogue = data.topics || [];
        }
        const offset = append ? Number(cursor) : 0;
        topics = catalogue.slice(offset, offset + 30);
        following = offset + 30 < catalogue.length ? String(offset + 30) : null;
      } else {
        const params = new URLSearchParams({ limit: "30", ...(filters.subject ? { subject: filters.subject } : {}),
          ...(filters.level ? { level: filters.level } : {}), ...(query ? { q: query } : {}), ...(cursor ? { after: cursor } : {}) });
        const page = await get(`${base}/library?${params}`);
        topics = page.topics || []; following = page.next;
      }
      if (mine !== request) return;
      appendRows(topics); next = following;
      status.textContent = list.childElementCount
        ? `${list.childElementCount} ${list.childElementCount === 1 ? "topic" : "topics"} shown.`
        : mode === "saved" && !query ? "No saved topics here yet. Browse the curriculum or teach your bot."
        : "No matching topics.";
      more.hidden = !next;
    } catch (error) {
      if (mine === request) status.textContent = error.message || "Topics could not be loaded. Try again.";
    } finally { if (mine === request) loading = false; }
  }
  for (const tab of tabs) tab.addEventListener("click", () => {
    if (mode === tab.dataset.libraryMode) return;
    const previous = mode === "saved" ? savedFilters : curriculumFilters;
    previous.subject = subject.value; previous.level = level.value;
    mode = tab.dataset.libraryMode;
    const selected = mode === "saved" ? savedFilters : curriculumFilters;
    for (const select of [subject, level]) {
      select.options[0].hidden = select.options[0].disabled = mode === "curriculum";
    }
    subject.value = selected.subject; level.value = selected.level;
    tabs.forEach((button) => button.setAttribute("aria-pressed", String(button === tab)));
    refresh();
  });
  subject.addEventListener("change", () => refresh());
  level.addEventListener("change", () => refresh());
  search.addEventListener("input", () => {
    ++request; clearTimeout(timer);
    timer = setTimeout(() => refresh(), 200);
  });
  more.addEventListener("click", () => { if (!loading && next) refresh(true); });
  return { refresh };
}
