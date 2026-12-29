// Personal notes are stored separately from the original teaching evidence.
export function createAnnotationPanel({ api, profileId, selection }) {
  const node = (tag, text = "", cls = "") => {
    const el = document.createElement(tag);
    el.textContent = text;
    if (cls) el.className = cls;
    return el;
  };
  const button = (text, action, cls = "secondary") => {
    const el = node("button", text, cls);
    el.type = "button";
    el.addEventListener("click", action);
    return el;
  };
  const path = `/profiles/${encodeURIComponent(profileId)}/bot/note-annotations`;
  const query = new URLSearchParams({ topic: selection.topic, subject: selection.subject, level: selection.level });
  const section = node("section", "", "revision-section personal-annotations");
  const list = node("div", "", "annotation-list");
  const status = node("p", "", "small annotation-status");
  status.setAttribute("role", "status");
  const form = node("form", "", "annotation-form");
  const kindLabel = node("label", "Annotation type");
  const kind = node("select");
  kind.id = "annotation-kind"; kindLabel.htmlFor = kind.id;
  for (const [value, label] of [["explanation", "Personal explanation"], ["correction", "Correction"]]) {
    const option = node("option", label); option.value = value; kind.append(option);
  }
  const textLabel = node("label", "Your annotation");
  const text = node("textarea");
  text.id = "annotation-text"; textLabel.htmlFor = text.id;
  text.maxLength = 2000; text.required = true; text.rows = 3;
  text.placeholder = "Add your own explanation or correction…";
  const save = node("button", "Add annotation", "primary"); save.type = "submit";
  let editing = null, busy = false, items = [];
  const cancel = button("Cancel edit", () => reset()); cancel.hidden = true;
  const reload = button("Reload annotations", () => load()); reload.hidden = true;
  const actions = node("div", "", "annotation-actions"); actions.append(save, cancel);
  form.append(kindLabel, kind, textLabel, text, actions);
  section.append(node("h2", "Personal annotations"),
    node("p", "Add corrections or explanations for your own revision. Original taught ideas and their evidence stay unchanged.", "small"),
    list, form, status, reload);

  function reset() {
    editing = null; text.value = ""; kind.value = "explanation";
    save.textContent = "Add annotation"; cancel.hidden = true;
  }
  function setBusy(value) {
    busy = value; save.disabled = value; cancel.disabled = value; kind.disabled = value; text.disabled = value;
  }
  function errorMessage(error) {
    status.textContent = error.message || "Could not update your annotations.";
    reload.hidden = false;
  }
  function render() {
    list.replaceChildren();
    if (!items.length) list.append(node("p", "No personal annotations yet.", "small"));
    for (const item of items) {
      const card = node("article", "", "annotation-card");
      card.append(node("strong", item.kind === "correction" ? "Correction" : "Personal explanation"),
        node("p", item.text, "annotation-text"));
      const controls = node("div", "", "annotation-actions");
      const edit = button("Edit", () => {
        if (busy) return;
        editing = item; kind.value = item.kind; text.value = item.text;
        save.textContent = "Save changes"; cancel.hidden = false; status.textContent = "Editing annotation."; text.focus();
      });
      const confirm = node("div", "", "annotation-actions"); confirm.hidden = true;
      const remove = button("Delete", () => { confirm.hidden = false; remove.hidden = true; confirm.querySelector("button")?.focus(); });
      confirm.append(node("span", "Delete this annotation?"), button("Confirm delete", async () => {
        if (busy) return;
        setBusy(true);
        try {
          await api(`${path}/${encodeURIComponent(item.id)}?${new URLSearchParams({ version: item.version })}`, undefined, "DELETE");
          items = items.filter((entry) => entry.id !== item.id);
          if (editing?.id === item.id) reset();
          render(); status.textContent = "Annotation deleted."; text.focus();
        } catch (error) { errorMessage(error); }
        finally { setBusy(false); }
      }), button("Keep", () => { confirm.hidden = true; remove.hidden = false; remove.focus(); }));
      controls.append(edit, remove); card.append(controls, confirm); list.append(card);
    }
  }
  async function load() {
    setBusy(true); status.textContent = "Loading annotations…"; reload.hidden = true;
    try {
      const data = await api(`${path}?${query}`, undefined, "GET");
      items = data.annotations || []; reset(); render(); status.textContent = "";
    } catch (error) { errorMessage(error); }
    finally { setBusy(false); }
  }
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const value = text.value.trim();
    if (busy || !value) return;
    setBusy(true); reload.hidden = true; status.textContent = "Saving annotation…";
    try {
      const data = editing
        ? await api(`${path}/${encodeURIComponent(editing.id)}`, { kind: kind.value, text: value, version: editing.version }, "PUT")
        : await api(`${path}?${query}`, { kind: kind.value, text: value });
      if (editing) items = items.map((item) => item.id === editing.id ? data.annotation : item);
      else items.push(data.annotation);
      reset(); render(); status.textContent = "Annotation saved."; text.focus();
    } catch (error) { errorMessage(error); }
    finally { setBusy(false); }
  });
  load();
  return section;
}
