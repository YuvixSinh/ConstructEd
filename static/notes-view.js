import { createTopicPractice } from "./topic-practice.js";
import { createAnnotationPanel } from "./note-annotations.js";
import { createNotesExport } from "./notes-export.js";
import { createPersonalResources } from "./personal-resources.js";
import { createAuthoredPractice } from "./authored-practice.js";
import { createReferenceNotes } from "./reference-notes.js";
import { createStudyGuide } from "./study-guide.js";
import { createOutcomeCheck } from "./outcome-checks.js";
import { createBeliefEvidence, createLinearWorkingAction } from "./belief-evidence.js";
import { createPhysicsChallenge } from "./physics-challenge.js";
import { createFractionDiagnostic } from "./fraction-diagnostics.js";

const element = (tag, text = "", className = "") => {
  const el = document.createElement(tag);
  el.textContent = text;
  if (className) el.className = className;
  return el;
};

const navigationObservers = new WeakMap();

function notesNavigation(body, destinations) {
  navigationObservers.get(body)?.disconnect();
  const nav = element("nav", "", "notes-jumps");
  nav.setAttribute("aria-label", "On this notes page");
  nav.append(element("span", "Jump to", "notes-jumps-label"));
  const observer = new MutationObserver(() => {
    for (const { target, button } of buttons) button.hidden = target.hidden;
  });
  const buttons = [];
  for (const [label, target] of destinations) {
    if (!target) continue;
    const button = element("button", label, "secondary");
    button.type = "button";
    button.hidden = target.hidden;
    button.addEventListener("click", () => {
      if (target.hidden) return;
      if (target.tagName === "DETAILS") target.open = true;
      const heading = target.querySelector("h2, summary") || target;
      if (heading.tagName !== "SUMMARY") heading.tabIndex = -1;
      target.scrollIntoView({ block: "start", behavior: "auto" });
      heading.focus({ preventScroll: true });
    });
    buttons.push({ target, button });
    observer.observe(target, { attributes: true, attributeFilter: ["hidden"] });
    nav.append(button);
  }
  navigationObservers.set(body, observer);
  return nav;
}

function resourceSection(selection) {
  const section = element("section", "", "revision-section topic-resources");
  section.append(element("h2", "External revision resources"), element("p", "Loading resources…", "small"));
  import("./topic-resources.js").then(({ createTopicResources }) => {
    const rendered = createTopicResources(selection);
    section.replaceChildren(...rendered.childNodes);
  }).catch(() => {
    section.replaceChildren(element("h2", "External revision resources"),
      element("p", "Resources could not be loaded. Reopen this page to try again.", "small"));
  });
  return section;
}

function diagramView(diagram) {
  if (!diagram?.nodes?.length) return null;
  const section = element("section", "", "revision-section revision-diagram");
  section.append(element("h2", "Idea connections"), element("p", "Connections between ideas from this topic.", "small"));
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 320 250");
  svg.setAttribute("aria-hidden", "true");
  const defs = document.createElementNS(ns, "defs"), marker = document.createElementNS(ns, "marker");
  for (const [key, value] of Object.entries({ id: "revision-arrow", viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 6, markerHeight: 6, orient: "auto" })) marker.setAttribute(key, value);
  const arrow = document.createElementNS(ns, "path");
  arrow.setAttribute("d", "M 0 0 L 10 5 L 0 10 z");
  marker.append(arrow); defs.append(marker); svg.append(defs);
  const positions = new Map();
  diagram.nodes.forEach((node, i) => {
    const angle = (2 * Math.PI * i / diagram.nodes.length) - Math.PI / 2;
    positions.set(node.id, { x: 160 + 105 * Math.cos(angle), y: 125 + 94 * Math.sin(angle), number: i + 1 });
  });
  for (const edge of diagram.edges || []) {
    const a = positions.get(edge.source), b = positions.get(edge.target);
    if (!a || !b) continue;
    const distance = Math.hypot(b.x - a.x, b.y - a.y);
    if (!distance) continue;
    const dx = (b.x - a.x) / distance * 17, dy = (b.y - a.y) / distance * 17;
    const line = document.createElementNS(ns, "line");
    for (const [key, value] of Object.entries({ x1: a.x + dx, y1: a.y + dy, x2: b.x - dx, y2: b.y - dy, "marker-end": "url(#revision-arrow)" })) line.setAttribute(key, value);
    svg.append(line);
  }
  for (const point of positions.values()) {
    const circle = document.createElementNS(ns, "circle"), label = document.createElementNS(ns, "text");
    circle.setAttribute("cx", point.x); circle.setAttribute("cy", point.y); circle.setAttribute("r", "15");
    label.setAttribute("x", point.x); label.setAttribute("y", point.y); label.textContent = point.number;
    svg.append(circle, label);
  }
  const key = element("ol", "", "diagram-key");
  diagram.nodes.forEach((node) => key.append(element("li", node.label)));
  const layout = element("div", "", "diagram-layout");
  layout.append(svg, key);
  section.append(layout);
  const links = element("ul", "", "diagram-links");
  const labels = new Map(diagram.nodes.map((node) => [node.id, node.label]));
  for (const edge of diagram.edges || []) {
    if (labels.has(edge.source) && labels.has(edge.target)) {
      links.append(element("li", `${labels.get(edge.source)} → ${edge.label || "connected to"} → ${labels.get(edge.target)}`));
    }
  }
  if (links.childElementCount) section.append(links);
  return section;
}

export function renderNotesView({ selection, api, profileId, subjectName, levelName }) {
  const title = document.getElementById("notes-view-title");
  const context = document.getElementById("notes-view-context");
  const body = document.getElementById("notes-view-body");
  title.textContent = selection.topic;
  context.textContent = `${subjectName(selection.subject)} · ${levelName(selection.level)} · Your bot's topic notes`;
  const loading = element("p", "Loading topic notes…", "small");
  loading.setAttribute("role", "status");
  const annotations = createAnnotationPanel({ api, profileId, selection });
  const download = createNotesExport({ api, profileId, selection });
  const resources = resourceSection(selection);
  const reference = createReferenceNotes(selection);
  const guide = reference ? null : createStudyGuide({ api, selection });
  const referencePanels = reference ? [reference] : guide ? [guide] : [];
  const practice = createTopicPractice({ api, profileId, selection });
  const authoredPractice = createAuthoredPractice({ api, profileId, selection });
  const outcome = createOutcomeCheck({ api, profileId, selection });
  const working = createLinearWorkingAction(selection);
  const challenge = createPhysicsChallenge({ selection, profileId });
  const diagnostic = createFractionDiagnostic({ api, profileId, selection });
  const practicePanels = [outcome, authoredPractice, practice, working, challenge, diagnostic].filter(Boolean);
  const personalResources = createPersonalResources({ api, profileId, selection });
  const replace = (nodes, taught = null) => {
    const navigation = notesNavigation(body, [["Reference", reference || guide], ["Taught notes", taught],
      ["Learning check", outcome], ["Worked practice", authoredPractice], ["Taught practice", practice],
      ["Force challenge", challenge], ["Fraction diagnostic", diagnostic], ["Resources", resources], ["Annotations", annotations]]);
    body.replaceChildren(navigation, ...nodes);
  };
  replace([download, ...referencePanels, loading, ...practicePanels, resources, personalResources, annotations]);
  const request = async () => {
    const path = `/profiles/${encodeURIComponent(profileId)}/bot/notes`;
    try {
      const notes = await api(`${path}?${new URLSearchParams(selection)}`, undefined, "GET");
      if (!body.contains(loading)) return;
      if (!notes.notes?.length) {
        replace([download, ...referencePanels, element("p", "No taught notes for this topic yet. You can still add personal annotations.", "note-empty"), ...practicePanels, resources, personalResources, annotations]);
        return;
      }
      const sources = element("details", "", "revision-section source-notes");
      sources.append(element("summary", `Original taught ideas (${notes.notes.length})`));
      notes.notes.forEach((note) => sources.append(createBeliefEvidence({ note, api, profileId, selection })));
      const revision = await api(`${path}/revision?${new URLSearchParams(selection)}`, undefined, "GET");
      if (!body.contains(loading)) return;
      if (revision.status === "empty" || !revision.revision) {
        replace([download, ...referencePanels, element("p", "No current notes for this topic yet. Teach your bot to build its notes.", "note-empty"), sources, ...practicePanels, resources, personalResources, annotations], sources);
        return;
      }
      const content = [];
      for (const group of revision.revision?.sections || []) {
        const section = element("section", "", "revision-section");
        section.append(element("h2", group.heading));
        const list = element("ul", "", "revision-points");
        for (const point of group.points || []) {
          const item = element("li", point.text);
          if (point.uncertain) item.append(element("span", "Needs review", "uncertain-tag"));
          list.append(item);
        }
        section.append(list);
        content.push(section);
      }
      const diagram = diagramView(revision.revision.diagram);
      if (diagram) content.push(diagram);
      replace([download, ...referencePanels, ...content, sources, ...practicePanels, resources, personalResources, annotations], content[0] || sources);
    } catch {
      if (!body.contains(loading)) return;
      const retry = element("button", "Try again", "secondary");
      retry.type = "button";
      retry.addEventListener("click", () => renderNotesView({ selection, api, profileId, subjectName, levelName }));
      replace([download, ...referencePanels, element("p", "Topic notes could not be prepared. Please try again.", "note-empty"), retry, ...practicePanels, resources, personalResources, annotations]);
    }
  };
  request();
}
