import { randomTurnId } from "./turn-draft.js";

// A drawing stays outside the notebook until its unclear meaning is confirmed.
export function setupDrawingConfirmation({ api, getSession, onComplete, onError }) {
  const host = document.getElementById("drawing-confirmation");
  let busy = false, draft = null, rendered = null;
  const make = (tag, text) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  };
  function render() {
    const session = getSession(), pending = session?.pending_drawing;
    host.hidden = !pending;
    if (!pending) { host.replaceChildren(); rendered = draft = null; return; }
    const key = session.id + "|" + pending.description;
    if (rendered === key) return;
    rendered = key;
    const title = make("h2", "Confirm your drawing");
    title.id = "drawing-confirmation-title";
    const image = make("img");
    image.src = pending.image;
    image.alt = "Drawing awaiting your confirmation";
    const label = make("label", "What does the unclear part mean?");
    label.htmlFor = "drawing-confirmation-description";
    const input = make("textarea");
    input.id = label.htmlFor;
    input.maxLength = 600;
    input.rows = 3;
    input.value = pending.description;
    const confirm = make("button", "Confirm and send");
    confirm.type = "button";
    confirm.className = "primary";
    const cancel = make("button", "Cancel drawing");
    cancel.type = "button";
    cancel.className = "secondary";
    const actions = make("div");
    actions.className = "drawing-confirmation-actions";
    actions.append(confirm, cancel);
    const status = make("p");
    status.setAttribute("role", "status");
    async function submit(action) {
      if (busy) return;
      const description = action === "confirm" ? input.value.trim() : "";
      if (action === "confirm" && !description) { status.textContent = "Describe the unclear part first."; input.focus(); return; }
      const payload = { drawing_action: action, drawing_description: description };
      const fingerprint = JSON.stringify([session.id, payload]);
      if (draft?.fingerprint !== fingerprint) draft = { fingerprint, id: randomTurnId() };
      busy = confirm.disabled = cancel.disabled = true;
      status.textContent = action === "confirm" ? "Sending your description…" : "Cancelling…";
      try {
        const next = await api(`/sessions/${encodeURIComponent(session.id)}/messages`, { ...payload, turn_id: draft.id });
        draft = null;
        if (getSession()?.id === session.id) onComplete(next, pending, action);
      } catch (error) {
        status.textContent = error.message || "Please try again.";
        onError?.(error);
      } finally { busy = confirm.disabled = cancel.disabled = false; }
    }
    confirm.addEventListener("click", () => submit("confirm"));
    cancel.addEventListener("click", () => submit("cancel"));
    host.replaceChildren(title, make("p", "A label or relationship was unclear. Check the interpretation before it enters your bot’s notebook."), image, label, input, actions, status);
    host.scrollIntoView({ block: "nearest" });
    input.focus({ preventScroll: true });
  }
  return { render };
}
