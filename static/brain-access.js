import { graphSummary, indexGraph, searchGraph } from "./graph-data.js";

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function button(label, action) {
  const node = element("button", label, "secondary");
  node.type = "button";
  node.addEventListener("click", action);
  return node;
}

function statusLabel(status) {
  return ({ active: "Active", doubted: "Needs review", replaced: "Replaced" })[status] || "Stored idea";
}

// A keyboard-operable alternative to the spatial view, including when WebGL is unavailable.
export function createBrainAccess({ rotate, reset, toggle, has3d }) {
  if (!document.getElementById("brain-access-styles")) {
    const css = element("link"); css.id = "brain-access-styles"; css.rel = "stylesheet";
    css.href = new URL("./brain-access.css", import.meta.url).href; document.head.append(css);
  }
  const root = element("div", undefined, "brain-access");
  const controls = element("div", undefined, "brain-controls");
  controls.setAttribute("role", "group"); controls.setAttribute("aria-label", "Brain view controls");
  const left = button("Rotate left", () => rotate(-.35));
  const right = button("Rotate right", () => rotate(.35));
  const pause = button("Pause animation", toggle);
  const resetButton = button("Reset view", reset);
  const motion = element("p", "", "small brain-motion-note");
  controls.append(left, right, pause, resetButton, motion); controls.hidden = !has3d;
  const browser = element("details", undefined, "brain-browser");
  const summary = element("summary", "Browse ideas and links as text");
  const description = element("p", "Positions in the 3D view are illustrative. Links represent stored associations.", "small");
  const label = element("label", "Search ideas or topics");
  const input = element("input"); input.type = "search"; input.placeholder = "Search this view"; label.append(input);
  const count = element("p", "", "small"); count.setAttribute("role", "status"); count.setAttribute("aria-live", "polite");
  const list = element("ul", undefined, "brain-idea-list");
  let index = null, currentView = null, offset = 0;
  const previous = button("Previous ideas", () => { offset = Math.max(0, offset - 30); render(); });
  const next = button("Next ideas", () => { offset += 30; render(); });
  const pages = element("div", undefined, "brain-pages"); pages.append(previous, next);
  browser.append(summary, description, label, count, list, pages); browser.hidden = true;
  root.append(controls, browser); root.hidden = !has3d;

  function render() {
    if (!index || !browser.open) return;
    const result = searchGraph(index, input.value, offset, 30);
    count.textContent = result.total ? `Showing ${offset + 1}–${offset + result.nodes.length} of ${result.total} matching ideas. ${graphSummary(currentView)}.` : index.nodes.length ? "No matching ideas." : "No taught ideas yet.";
    list.replaceChildren();
    for (const idea of result.nodes) {
      const item = element("li");
      item.append(element("p", idea.text || "Idea text unavailable"), element("p", [idea.topic, statusLabel(idea.status)].filter(Boolean).join(" · "), "small"));
      const links = index.neighbours.get(String(idea.id)) || [];
      if (links.length) {
        const detail = element("details");
        detail.append(element("summary", `${links.length} related ${links.length === 1 ? "idea" : "ideas"}`));
        let filled = false;
        detail.addEventListener("toggle", () => {
          if (!detail.open || filled) return;
          filled = true;
          const related = element("ul");
          for (const link of links) related.append(element("li", `${link.node.text || "Idea text unavailable"} · link weight ${link.weight.toFixed(2)}`));
          detail.append(related);
        });
        item.append(detail);
      }
      list.append(item);
    }
    previous.disabled = offset === 0; next.disabled = result.next === null;
    pages.hidden = result.total <= 30;
  }
  input.addEventListener("input", () => { offset = 0; render(); });
  browser.addEventListener("toggle", render);
  return {
    attach(host) {
      const anchor = host.closest(".pip-bar") || host.closest(".brain-figure") ||
        (host.classList.contains("brain-stage") ? host.parentElement.querySelector("figcaption") || host : host);
      if (anchor.nextElementSibling !== root) anchor.after(root);
    },
    update(view) {
      if (view === currentView) return;
      currentView = view; index = view ? indexGraph(view) : null;
      root.hidden = !has3d && !view;
      browser.hidden = !view; offset = 0; input.value = ""; list.replaceChildren();
      if (!view) browser.open = false;
      render();
    },
    motion(paused, reduced) {
      pause.textContent = reduced ? "Animation off" : paused ? "Resume animation" : "Pause animation";
      pause.dataset.paused = String(paused || reduced);
      pause.disabled = reduced;
      motion.textContent = reduced ? "Reduced motion is on. Rotate manually to explore." : "";
      motion.hidden = !reduced;
    },
  };
}
