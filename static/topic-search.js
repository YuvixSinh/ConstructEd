const $ = (id) => document.getElementById(id);

export function setupTopicSearch(api) {
  const input = $("topic"), list = $("topic-options"), status = $("topic-search-status");
  let items = [], active = -1, request = 0, timer = null, composing = false;

  function close() {
    clearTimeout(timer);
    request++;
    active = -1;
    list.hidden = true;
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
  }
  function highlight(index) {
    active = index;
    [...list.children].forEach((option, i) => option.setAttribute("aria-selected", String(i === active)));
    if (active < 0) input.removeAttribute("aria-activedescendant");
    else {
      input.setAttribute("aria-activedescendant", `topic-option-${active}`);
      list.children[active].scrollIntoView({ block: "nearest" });
    }
  }
  function choose(index) {
    if (!items[index]) return;
    input.value = items[index].topic;
    close();
    status.textContent = `Selected ${input.value}.`;
    if (document.activeElement !== input) input.focus();
  }
  async function search() {
    const q = input.value.trim();
    if (!q || document.activeElement !== input) return;
    const mine = ++request;
    const query = new URLSearchParams({ q, subject: $("subject").value, level: $("level").value });
    try {
      const data = await api("/curriculum?" + query);
      if (mine !== request || document.activeElement !== input) return;
      items = Array.isArray(data.topics) ? data.topics.slice(0, 8) : [];
      list.replaceChildren(...items.map((item, index) => {
        const option = document.createElement("li");
        option.id = `topic-option-${index}`;
        option.setAttribute("role", "option");
        option.setAttribute("aria-selected", "false");
        const title = document.createElement("strong"), detail = document.createElement("span");
        title.textContent = item.topic;
        detail.textContent = item.focus || "";
        option.append(title, detail);
        option.addEventListener("mousedown", (event) => event.preventDefault());
        option.addEventListener("click", () => choose(index));
        return option;
      }));
      list.hidden = !items.length;
      input.setAttribute("aria-expanded", String(!!items.length));
      highlight(-1);
      status.textContent = items.length ? `${items.length} matching topics. Use arrow keys to select.` : "No matching topics. You can use your own topic.";
    } catch {
      if (mine === request) { close(); status.textContent = "Topic suggestions unavailable. You can still enter your own topic."; }
    }
  }
  function schedule() {
    close();
    status.textContent = "";
    if (!composing && input.value.trim()) timer = setTimeout(search, 160);
  }
  input.addEventListener("input", schedule);
  input.addEventListener("blur", (event) => {
    // Keep the submit button in place until its click has been delivered.
    if (!event.relatedTarget?.matches?.('button[type="submit"]')) close();
  });
  const form = $("topic-form");
  form.addEventListener("submit", close);
  form.addEventListener("focusout", (event) => { if (!form.contains(event.relatedTarget)) close(); });
  input.addEventListener("compositionstart", () => { composing = true; close(); });
  input.addEventListener("compositionend", () => { composing = false; schedule(); });
  input.addEventListener("keydown", (event) => {
    if (event.isComposing) return;
    if (event.key === "Escape") {
      if (!list.hidden) event.stopPropagation();
      close(); return;
    }
    if (list.hidden || !items.length) return;
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      highlight(event.key === "ArrowDown" ? (active + 1) % items.length : (active <= 0 ? items.length - 1 : active - 1));
    } else if (event.key === "Enter" && active >= 0) {
      event.preventDefault(); choose(active);
    } else if (event.key === "Tab") close();
  });
  for (const id of ["subject", "level"]) $(id).addEventListener("change", close);
}
