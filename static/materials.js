import { appendReference, extractMaterial } from "./material-import.js";

// References remain local to the topic and never enter a model prompt.
export function setupMaterials({ api, profileId, show, getLesson, goHome, showError, openCheck }) {
  const $ = (id) => document.getElementById(id);
  const base = `/profiles/${encodeURIComponent(profileId)}/bot/materials`;
  let scope = null, previous = "start", editing = null, dirty = false, cursor = null, generation = 0, importRun = 0;
  function node(tag, text, cls = "") {
    const n = document.createElement(tag); n.textContent = text; if (cls) n.className = cls; return n;
  }
  function params(value) { return new URLSearchParams(value).toString(); }
  function clearForm() {
    ++importRun;
    editing = null; dirty = false;
    $("materials-title").value = $("materials-text").value = "";
    $("materials-file").value = ""; $("materials-import").disabled = false;
    $("materials-form-title").textContent = "Add a reference";
    $("materials-save").textContent = "Save reference";
    $("materials-cancel").hidden = true;
  }
  function discard() { return !dirty || window.confirm("Discard your unsaved reference edits?"); }
  function status(text) { $("materials-status").textContent = text; }
  function addRow(item) {
    const group = node("div", "", "material-item");
    const row = node("div", "", "material-row"), title = node("strong", item.title);
    const actions = node("div", "", "material-actions");
    const read = node("button", "Read", "secondary");
    const edit = node("button", "Edit", "secondary"), remove = node("button", "Delete", "link");
    const practice = node("button", "Practice", "secondary");
    read.type = edit.type = remove.type = practice.type = "button";
    practice.addEventListener("click", () => openCheck?.(item));
    const content = node("div", "", "material-content"); content.hidden = true;
    read.setAttribute("aria-expanded", "false");
    read.addEventListener("click", async () => {
      if (!content.hidden) {
        content.hidden = true; read.textContent = "Read"; read.setAttribute("aria-expanded", "false"); return;
      }
      try {
        const data = await api(`${base}/${encodeURIComponent(item.id)}`);
        content.textContent = data.text; content.hidden = false;
        read.textContent = "Hide"; read.setAttribute("aria-expanded", "true");
      } catch (e) { status(e.message); }
    });
    edit.addEventListener("click", async () => {
      if (!discard()) return;
      try {
        const data = await api(`${base}/${encodeURIComponent(item.id)}`);
        ++importRun; $("materials-file").value = ""; $("materials-import").disabled = false;
        editing = { id: data.id, version: data.version }; dirty = false;
        $("materials-title").value = data.title; $("materials-text").value = data.text;
        $("materials-form-title").textContent = "Edit reference"; $("materials-save").textContent = "Save changes";
        $("materials-cancel").hidden = false; $("materials-title").focus(); status("");
      } catch (e) { status(e.message); }
    });
    remove.addEventListener("click", async () => {
      if (!window.confirm(`Delete “${item.title}”? This cannot be undone.`)) return;
      if (editing?.id === item.id && !discard()) return;
      try {
        await api(`${base}/${encodeURIComponent(item.id)}`, undefined, "DELETE");
        if (editing?.id === item.id) clearForm();
        await load(); status("Reference deleted.");
      } catch (e) { status(e.message); }
    });
    actions.append(read, practice, edit, remove); row.append(title, actions);
    group.append(row, content); $("materials-list").append(group);
  }
  async function load(more = false) {
    const mine = ++generation;
    if (!more) { cursor = null; $("materials-list").replaceChildren(); }
    $("materials-more").disabled = true;
    try {
      const data = await api(`${base}?${params({ ...scope, ...(more && cursor ? { cursor } : {}) })}`);
      if (mine !== generation) return;
      for (const item of data.materials) addRow(item);
      if (!data.materials.length && !more) $("materials-list").append(node("p", "No references saved for this topic yet.", "small"));
      cursor = data.next; $("materials-more").hidden = !cursor;
    } catch (e) { if (mine === generation) status(e.message); }
    finally { if (mine === generation) $("materials-more").disabled = false; }
  }
  function open(value, from) {
    scope = { topic: value.topic, subject: value.subject, level: value.level }; previous = from;
    $("materials-context").textContent = `References for ${scope.topic}`;
    clearForm(); status(""); show("materials"); load();
  }
  $("setup-materials").addEventListener("click", () => {
    const topic = $("topic").value.trim();
    if (topic.length < 3) { showError("Enter a topic before adding course material."); $("topic").focus(); return; }
    open({ topic, subject: $("subject").value, level: $("level").value }, "start");
  });
  $("lesson-materials").addEventListener("click", () => {
    const lesson = getLesson(); if (lesson) open(lesson, "teach");
  });
  $("materials-back").addEventListener("click", () => {
    if (!discard()) return;
    ++generation; ++importRun; if (previous === "start") goHome(); else show(previous);
  });
  $("materials-file").addEventListener("change", () => {
    ++importRun; $("materials-import").disabled = false; status("");
  });
  $("materials-import").addEventListener("click", async () => {
    const file = $("materials-file").files?.[0];
    if (!file) { status("Choose a document first."); return; }
    const mine = ++importRun, button = $("materials-import");
    const original = $("materials-text").value;
    button.disabled = true; status("Extracting text on this device…");
    try {
      const result = await extractMaterial(file);
      if (mine !== importRun) return;
      if ($("materials-text").value !== original) { status("The reference changed while importing. Try again to append the document."); return; }
      $("materials-text").value = appendReference(original, result.text);
      if (!$("materials-title").value.trim()) $("materials-title").value = file.name.replace(/\.[^.]+$/, "").slice(0, 100);
      $("materials-file").value = ""; dirty = true;
      status(result.truncated ? "The first 40,000 characters were imported. Review and save them, then use a smaller document for the rest." : "Text imported. Review and edit it before saving.");
      $("materials-text").focus();
    } catch (error) {
      if (mine === importRun) status(error?.message || "This document could not be read. Try pasting its text.");
    } finally { if (mine === importRun) button.disabled = false; }
  });
  $("materials-more").addEventListener("click", () => load(true));
  $("materials-cancel").addEventListener("click", () => { if (discard()) { clearForm(); status(""); } });
  $("materials-form").addEventListener("input", () => { dirty = true; });
  $("materials-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const title = $("materials-title").value.trim(), text = $("materials-text").value.trim();
    if (!title || !text) { status("Add a title and reference text."); return; }
    const button = $("materials-save"); button.disabled = true;
    try {
      const body = { ...scope, title, text, ...(editing ? { version: editing.version } : {}) };
      if (editing) await api(`${base}/${encodeURIComponent(editing.id)}`, body, "PUT");
      else await api(base, body);
      clearForm(); await load(); status("Reference saved.");
    } catch (e) { status(e.message); }
    finally { button.disabled = false; }
  });
  async function excerpts(host, value, query = "") {
    host.replaceChildren();
    try {
      const data = await api(`${base}/excerpts?${params({ topic: value.topic, subject: value.subject, level: value.level, query: query.slice(0, 2000) })}`);
      if (!data.excerpts.length || !host.isConnected) return;
      const details = node("details", "", "reference-excerpts");
      details.append(node("summary", "Compare with your course material"));
      details.append(node("p", "Relevant text from your saved references. Check the surrounding material for context.", "small"));
      for (const excerpt of data.excerpts) {
        const entry = node("div", "", "reference-excerpt");
        entry.append(node("strong", `${excerpt.title} · excerpt ${excerpt.ordinal + 1}`), node("p", excerpt.body));
        details.append(entry);
      }
      host.append(details);
    } catch { /* References are optional for recall. */ }
  }
  return { excerpts };
}
