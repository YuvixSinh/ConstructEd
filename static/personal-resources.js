// Learners can keep their own links beside the curated topic resources.
export function createPersonalResources({ api, profileId, selection }) {
  const element = (tag, text = "", className = "") => {
    const item = document.createElement(tag);
    item.textContent = text;
    if (className) item.className = className;
    return item;
  };
  const button = (text, action) => {
    const item = element("button", text, "secondary");
    item.type = "button"; item.addEventListener("click", action);
    return item;
  };
  const path = `/profiles/${encodeURIComponent(profileId)}/bot/topic-links`;
  const query = new URLSearchParams(selection);
  const section = element("section", "", "revision-section personal-resources");
  const list = element("div", "", "personal-resource-list");
  const status = element("p", "", "small"); status.setAttribute("role", "status");
  const details = element("details", "", "personal-resource-form");
  details.append(element("summary", "Add your own resource link"));
  const form = element("form", "", "annotation-form");
  const field = (label, input, id) => {
    const name = element("label", label);
    name.htmlFor = id; input.id = id; form.append(name, input);
  };
  const title = element("input"); title.required = true; title.maxLength = 120;
  const url = element("input"); url.type = "url"; url.required = true; url.placeholder = "https://…";
  const kind = element("select");
  for (const [value, label] of [["revision_notes", "Revision notes"], ["practice_questions", "Practice questions"]]) {
    const option = element("option", label); option.value = value; kind.append(option);
  }
  field("Resource title", title, "resource-title");
  field("Link to the resource", url, "resource-url");
  field("Resource type", kind, "resource-kind");
  const save = element("button", "Save resource", "primary"); save.type = "submit";
  const cancel = button("Cancel edit", () => reset()); cancel.hidden = true;
  const actions = element("div", "", "annotation-actions"); actions.append(save, cancel); form.append(actions);
  details.append(form);
  section.append(element("h2", "Your resource links"),
    element("p", "Save a direct link to notes or practice questions for this topic.", "small"), list, details, status);
  let links = [], editing = null, busy = false;
  function reset() {
    editing = null; title.value = ""; url.value = ""; kind.value = "revision_notes";
    save.textContent = "Save resource"; cancel.hidden = true;
  }
  function render() {
    list.replaceChildren();
    if (!links.length) list.append(element("p", "No personal resource links saved yet.", "small"));
    for (const link of links) {
      const row = element("article", "", "annotation-card");
      const anchor = element("a", link.title);
      anchor.href = link.url; anchor.target = "_blank"; anchor.rel = "noopener noreferrer";
      row.append(anchor, element("p", link.kind === "revision_notes" ? "Revision notes" : "Practice questions", "small"));
      const controls = element("div", "", "annotation-actions");
      const edit = button("Edit", () => {
        if (busy) return;
        editing = link; title.value = link.title; url.value = link.url; kind.value = link.kind;
        save.textContent = "Save changes"; cancel.hidden = false; details.open = true; title.focus();
      });
      const confirm = element("div", "", "annotation-actions"); confirm.hidden = true;
      const remove = button("Delete", () => { confirm.hidden = false; remove.hidden = true; });
      confirm.append(element("span", "Delete this link?"), button("Confirm delete", async () => {
        if (busy) return;
        busy = true;
        try {
          await api(`${path}/${encodeURIComponent(link.id)}?version=${link.version}`, undefined, "DELETE");
          links = links.filter((item) => item.id !== link.id);
          if (editing?.id === link.id) reset();
          render(); status.textContent = "Resource deleted.";
        } catch (error) { status.textContent = error.message || "Could not delete the resource."; reload.hidden = false; }
        finally { busy = false; }
      }), button("Keep", () => { confirm.hidden = true; remove.hidden = false; remove.focus(); }));
      controls.append(edit, remove); row.append(controls, confirm); list.append(row);
    }
  }
  async function load() {
    if (busy) return;
    busy = true; status.textContent = "Loading resource links…";
    try { links = (await api(`${path}?${query}`, undefined, "GET")).links || []; reset(); render(); status.textContent = ""; reload.hidden = true; }
    catch (error) { status.textContent = error.message || "Could not load resource links."; reload.hidden = false; }
    finally { busy = false; }
  }
  const reload = button("Reload links", load); reload.hidden = true; section.append(reload);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (busy) return;
    busy = true; save.disabled = true; status.textContent = "Saving resource…";
    const body = { title: title.value.trim(), url: url.value.trim(), kind: kind.value };
    try {
      const result = editing
        ? await api(`${path}/${encodeURIComponent(editing.id)}`, { ...body, version: editing.version }, "PUT")
        : await api(`${path}?${query}`, body);
      if (editing) links = links.map((item) => item.id === editing.id ? result.link : item);
      else links.push(result.link);
      reset(); render(); status.textContent = "Resource saved.";
    } catch (error) { status.textContent = error.message || "Could not save the resource."; reload.hidden = false; }
    finally { busy = false; save.disabled = false; }
  });
  load();
  return section;
}
