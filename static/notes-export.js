// Export a topic locally without generating new model content.
import { referenceNotes } from "./reference-notes.js";
import { studyGuidePath } from "./study-guide.js";
const line = (value) => String(value ?? "").replace(/[\\`*_{}\[\]<>#|]/g, "\\$&").replace(/\r?\n/g, " ");

export function notesFilename(topic) {
  const slug = String(topic || "topic").normalize("NFKD").replace(/[\u0300-\u036f]/g, "")
    .toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 70).replace(/-+$/g, "");
  return `${slug || "topic"}-notes.md`;
}

export function formatNotesMarkdown({ selection, notes = {}, revision = {}, annotations = {}, resources = {}, curatedResources = [], guide = null }) {
  const output = [`# ${line(selection.topic)}`, "", `${line(selection.subject)} · ${line(selection.level)}`, ""];
  const reference = referenceNotes(selection);
  if (reference) {
    output.push("## Get It? reference notes", "");
    for (const section of reference.sections) {
      output.push(`### ${line(section.title)}`, "");
      for (const point of section.points) output.push(`- ${line(point)}`);
      output.push("");
    }
    output.push("### Worked example", "", line(reference.example.question), "");
    for (const [index, step] of reference.example.steps.entries()) output.push(`${index + 1}. ${line(step)}`);
    output.push("", `Common mistake · ${line(reference.mistake)}`, "",
      `[Curriculum scope reference](<${reference.source}>)`, "");
  }
  if (guide) {
    output.push("## Curriculum study guide", "", line(guide.title), "");
    for (const section of guide.sections || []) {
      output.push(`### ${line(section.heading)}`, "");
      for (const point of section.points || []) output.push(`- ${line(point)}`);
      output.push("");
    }
    if (guide.worked_example) {
      output.push("### Worked example", "", line(guide.worked_example.question), "");
      for (const [index, step] of (guide.worked_example.steps || []).entries()) output.push(`${index + 1}. ${line(step)}`);
      output.push("", `Answer · ${line(guide.worked_example.answer)}`, "");
    }
    if (guide.common_mistake) output.push(`Common mistake · ${line(guide.common_mistake.mistake)} ${line(guide.common_mistake.correction)}`, "");
    output.push("Generated from the curriculum scope. Check against your course materials.", "");
  }
  const sections = revision.revision?.sections || [];
  if (sections.length) {
    for (const section of sections) {
      output.push(`## ${line(section.heading)}`, "");
      for (const point of section.points || []) output.push(`- ${line(point.text)}${point.uncertain ? " (needs review)" : ""}`);
      output.push("");
    }
  } else if (notes.notes?.length) {
    output.push("## Taught ideas", "");
    for (const note of notes.notes.filter((item) => item.status !== "replaced")) {
      output.push(`- ${line(note.text)}${note.status === "doubted" ? " (needs review)" : ""}`);
    }
    output.push("");
  }
  if (sections.length && notes.notes?.length) {
    output.push("## Original taught ideas", "");
    for (const note of notes.notes) {
      output.push(`- ${line(note.text)} (${line(note.status || "recorded")})`);
      for (const change of note.history || []) {
        if (change.quote) output.push(`  - Teaching evidence · ${line(change.op || "recorded")} · “${line(change.quote)}”`);
      }
    }
    output.push("");
  }
  const diagram = revision.revision?.diagram;
  if (diagram?.nodes?.length && diagram.edges?.length) {
    const labels = new Map(diagram.nodes.map((node) => [node.id, node.label]));
    const links = diagram.edges.filter((edge) => labels.has(edge.source) && labels.has(edge.target));
    if (links.length) {
      output.push("## Idea connections", "");
      for (const edge of links) output.push(`- ${line(labels.get(edge.source))} → ${line(edge.label || "connected to")} → ${line(labels.get(edge.target))}`);
      output.push("");
    }
  }
  if (annotations.annotations?.length) {
    output.push("## Personal annotations", "");
    for (const item of annotations.annotations) output.push(`- ${item.kind === "correction" ? "Correction" : "Personal explanation"} — ${line(item.text)}`);
    output.push("");
  }
  const curated = curatedResources.filter((item) => {
    try { return new URL(item.url).protocol === "https:"; } catch { return false; }
  });
  if (curated.length) {
    output.push("## External revision resources", "");
    for (const item of curated) {
      output.push(`- [${line(item.title || item.type)}](<${new URL(item.url).href}>) · ${[item.provider, item.type, item.board, item.levelHint, item.scopeHint].filter(Boolean).map(line).join(" · ")}`);
    }
    output.push("");
  }
  if (resources.links?.length) {
    const links = resources.links.filter((item) => {
      try { return new URL(item.url).protocol === "https:"; } catch { return false; }
    });
    if (links.length) {
      output.push("## Personal resource links", "");
      for (const link of links) {
        output.push(`- ${link.kind === "practice_questions" ? "Practice questions" : "Revision notes"} · [${line(link.title)}](<${new URL(link.url).href}>)`);
      }
      output.push("");
    }
  }
  return `${output.join("\n").trimEnd()}\n`;
}

export function createNotesExport({ api, profileId, selection }) {
  const container = document.createElement("div");
  container.className = "notes-export";
  const button = document.createElement("button");
  button.type = "button"; button.className = "secondary"; button.textContent = "Download Markdown";
  const status = document.createElement("span");
  status.className = "small"; status.setAttribute("role", "status");
  container.append(button, status);
  button.addEventListener("click", async () => {
    button.disabled = true; status.textContent = "Preparing download…";
    try {
      const base = `/profiles/${encodeURIComponent(profileId)}/bot`;
      const query = new URLSearchParams(selection);
      const guidePath = referenceNotes(selection) ? null : studyGuidePath(selection);
      const [notes, revision, annotations, resources, catalogue, studyGuide] = await Promise.all([
        api(`${base}/notes?${query}`, undefined, "GET"),
        api(`${base}/notes/revision?${query}`, undefined, "GET"),
        api(`${base}/note-annotations?${query}`, undefined, "GET"),
        api(`${base}/topic-links?${query}`, undefined, "GET"),
        import("./topic-resources.js"),
        guidePath ? api(guidePath, undefined, "GET").catch(() => null) : null,
      ]);
      const curatedResources = catalogue.topicResources(selection);
      const url = URL.createObjectURL(new Blob([formatNotesMarkdown({ selection, notes, revision, annotations, resources, curatedResources, guide: studyGuide?.guide })], { type: "text/markdown;charset=utf-8" }));
      const link = document.createElement("a");
      link.href = url; link.download = notesFilename(selection.topic);
      document.body.append(link); link.click(); link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      status.textContent = "Download started.";
    } catch (error) {
      status.textContent = error.message || "Could not prepare the download. Please try again.";
    } finally { button.disabled = false; }
  });
  return container;
}
