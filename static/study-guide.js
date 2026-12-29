// Curriculum guides are shared and generated only when someone explicitly requests one.
export function studyGuidePath(selection) {
  const { topic, subject, level } = selection || {};
  if (!topic || !subject || !level) return null;
  return `/study-guides?${new URLSearchParams({ topic, subject, level })}`;
}

export function createStudyGuide({ api, selection }) {
  const path = studyGuidePath(selection);
  if (!path || typeof api !== "function") return null;
  const element = (tag, text, cls = "") => {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  const section = element("section", "", "revision-section study-guide");
  section.hidden = true;
  const content = element("div");
  const status = element("p", "", "small");
  status.setAttribute("role", "status");
  section.append(element("h2", "Curriculum study guide"), content, status);
  let started = 0, busy = false, timer;
  const button = (label, action) => {
    const node = element("button", label, "secondary");
    node.type = "button"; node.addEventListener("click", action);
    return node;
  };
  function render(data) {
    clearTimeout(timer);
    content.replaceChildren();
    if (data.status === "unsupported") { section.hidden = true; return; }
    section.hidden = false;
    if (data.status === "ready" && data.guide) {
      const guide = data.guide;
      content.append(element("h3", guide.title),
        element("p", "Generated from the curriculum scope. Check the guide against your course materials.", "small"));
      for (const group of guide.sections || []) {
        const list = element("ul", "", "revision-points");
        for (const point of group.points || []) list.append(element("li", point));
        content.append(element("h3", group.heading), list);
      }
      if (guide.worked_example) {
        const example = element("details", "", "reference-example");
        example.append(element("summary", "Worked example"), element("p", guide.worked_example.question));
        const steps = element("ol");
        for (const step of guide.worked_example.steps || []) steps.append(element("li", step));
        example.append(steps, element("p", guide.worked_example.answer));
        content.append(example);
      }
      if (guide.common_mistake) content.append(element("p",
        `Common mistake · ${guide.common_mistake.mistake} ${guide.common_mistake.correction}`, "small"));
      try {
        const url = new URL(data.source);
        if (url.protocol === "https:") {
          const source = element("a", "Curriculum scope reference");
          source.href = url.href; source.target = "_blank"; source.rel = "noopener noreferrer";
          content.append(source);
        }
      } catch { /* A scope reference is optional. */ }
      status.textContent = "Study guide ready.";
    } else if (data.status === "generating") {
      if (!started) started = Date.now();
      status.textContent = "Preparing the study guide…";
      if (Date.now() - started < 150000) {
        timer = setTimeout(() => { if (section.isConnected) load(false); }, 2500);
      } else {
        content.append(button("Check again", () => { started = 0; load(false); }));
      }
    } else {
      status.textContent = "";
      content.append(element("p", "Generate a shared study guide from the topic and curriculum scope. This uses the AI service once when no guide is saved.", "small"),
        button("Generate study guide", () => load(true)));
    }
  }
  async function load(generate) {
    if (busy) return;
    busy = true;
    if (generate) { started = Date.now(); content.replaceChildren(); status.textContent = "Preparing the study guide…"; }
    try {
      const data = await api(path, generate ? {} : undefined, generate ? "POST" : "GET");
      render(data);
    } catch (error) {
      section.hidden = false;
      status.textContent = error.message || "The study guide could not be loaded.";
      content.replaceChildren(button("Try again", () => load(generate)));
    } finally { busy = false; }
  }
  load(false);
  return section;
}
