const byId = (id) => document.getElementById(id);

export function setHomePath(path) {
  byId("screen-start").dataset.path = path;
  byId("hero-lesson-setup").setAttribute("aria-expanded", String(path === "teach"));
}

export function setupLearningPaths({ api, show, goHome, openTopic, openTools, navigate }) {
  byId("hero-lesson-setup").addEventListener("click", () => {
    if (navigate) navigate("teach");
    else setHomePath("teach");
    byId("topic").focus();
  });
  byId("teaching-setup-back").addEventListener("click", () => {
    if (navigate) navigate("home");
    else setHomePath("choose");
    byId("hero-lesson-setup").focus();
  });
  const subject = byId("learn-subject"), level = byId("learn-level"), topic = byId("learn-topic");
  subject.replaceChildren(...[...byId("subject").children].map((option) => option.cloneNode(true)));
  level.replaceChildren(...[...byId("level").children].map((option) => option.cloneNode(true)));
  let timer, request = 0;
  function schedule() {
    clearTimeout(timer);
    const mine = ++request, query = topic.value.trim();
    byId("learn-topics").replaceChildren();
    if (query.length < 2) return;
    timer = setTimeout(async () => {
      try {
        const params = new URLSearchParams({ subject: subject.value, level: level.value, q: query });
        const data = await api("/curriculum?" + params, undefined, "GET");
        if (mine !== request) return;
        byId("learn-topics").replaceChildren(...(data.topics || []).map((item) => {
          const option = document.createElement("option"); option.value = item.topic; return option;
        }));
      } catch { /* A topic can still be entered manually. */ }
    }, 180);
  }
  topic.addEventListener("input", schedule);
  subject.addEventListener("change", schedule);
  level.addEventListener("change", schedule);
  byId("learn-open").addEventListener("click", () => navigate ? navigate("learn") : show("learn"));
  byId("learn-back").addEventListener("click", goHome);
  byId("learn-form").addEventListener("submit", (event) => {
    event.preventDefault();
    const selection = { subject: subject.value, level: level.value, topic: topic.value.trim() };
    if (selection.topic.length < 3) return;
    if (event.submitter?.value === "practice") openTools(selection, "practice");
    else openTopic(selection);
  });
}
