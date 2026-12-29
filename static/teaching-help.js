// Optional learner-facing help. The bot's notebook is never changed by this menu.
export function helpPayload(kind, includeDraft, draft = "") {
  if (!["question", "analogy", "explanation"].includes(kind)) throw new Error("Unknown help type");
  return { kind, draft: includeDraft ? String(draft).trim().slice(0, 600) : "" };
}

export function setupTeachingHelp({ api, getSession, document: doc = document }) {
  const form = doc.getElementById("chat-form");
  if (!form) return;
  const make = (tag, text, className) => {
    const node = doc.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  };
  const menu = make("details", undefined, "teaching-help");
  menu.append(make("summary", "Get help with your explanation"));
  menu.append(make("p", "Choose an AI help option. Your lesson topic is sent to the AI service. Help stays outside the bot's notebook.", "small"));
  const label = make("label", undefined, "teaching-help-consent");
  const consent = make("input");
  consent.type = "checkbox";
  label.append(consent, make("span", " Also include my current chat draft"));
  menu.append(label);
  const actions = make("div", undefined, "teaching-help-actions");
  const status = make("p", "", "small");
  status.setAttribute("role", "status");
  status.setAttribute("aria-live", "polite");
  const response = make("p", "", "teaching-help-response");
  response.hidden = true;
  let busy = false;
  const buttons = [];
  const labels = [["question", "Ask me a question"], ["analogy", "Give an analogy"], ["explanation", "Explain directly"]];
  for (const [kind, title] of labels) {
    const button = make("button", title, "secondary");
    button.type = "button";
    buttons.push(button);
    button.addEventListener("click", async () => {
      const session = getSession();
      if (busy || !session?.id || session.state !== "teaching") return;
      const sid = session.id;
      busy = true;
      buttons.forEach((b) => { b.disabled = true; });
      status.textContent = "Preparing your help…";
      response.hidden = true;
      response.textContent = "";
      try {
        const result = await api(`/sessions/${encodeURIComponent(sid)}/teaching-help`,
          helpPayload(kind, consent.checked, doc.getElementById("text")?.value || ""));
        if (getSession()?.id !== sid) return;
        response.textContent = result.text;
        response.hidden = false;
        status.textContent = `${title} help is ready.`;
      } catch (error) {
        if (getSession()?.id === sid) status.textContent = error.message || "Help is unavailable. Please try again.";
      } finally {
        busy = false;
        buttons.forEach((b) => { b.disabled = false; });
      }
    });
    actions.append(button);
  }
  menu.append(actions, status, response);
  form.before(menu);
  return menu;
}
