import { randomTurnId } from "./turn-draft.js";

// A drawing stays outside the notebook until its unclear meaning is confirmed.
export function setupDrawingConfirmation({ api, getSession, onComplete, onError, onSaved }) {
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
    image.alt = "Drawing awaiting your confirmation";
    const preview = make("div");
    const focus = pending.focus;
    if (Array.isArray(focus) && focus.length === 4 && focus.every(Number.isFinite) &&
        0 <= focus[0] && focus[0] < focus[2] && focus[2] <= 1 &&
        0 <= focus[1] && focus[1] < focus[3] && focus[3] <= 1) {
      const crop = make("img");
      crop.alt = "Area of the drawing to review";
      crop.hidden = true;
      const full = make("details");
      full.append(make("summary", "View the full drawing"), image);
      preview.append(make("p", "Area to review", "small"), crop, full);
      image.addEventListener("load", () => {
        try {
          const [left, top, right, bottom] = focus;
          const w = image.naturalWidth, h = image.naturalHeight;
          const x = Math.max(0, Math.floor((left - (right - left) * .1) * w));
          const y = Math.max(0, Math.floor((top - (bottom - top) * .1) * h));
          const endX = Math.min(w, Math.ceil((right + (right - left) * .1) * w));
          const endY = Math.min(h, Math.ceil((bottom + (bottom - top) * .1) * h));
          const canvas = document.createElement("canvas");
          canvas.width = endX - x; canvas.height = endY - y;
          canvas.getContext("2d").drawImage(image, x, y, canvas.width, canvas.height, 0, 0, canvas.width, canvas.height);
          crop.src = canvas.toDataURL("image/png"); crop.hidden = false;
        } catch { full.open = true; }
      });
    } else preview.append(image);
    image.src = pending.image;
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
        if (action === "confirm") onSaved?.();
        if (getSession()?.id === session.id) onComplete(next, pending, action);
      } catch (error) {
        status.textContent = error.message || "Please try again.";
        onError?.(error);
      } finally { busy = confirm.disabled = cancel.disabled = false; }
    }
    confirm.addEventListener("click", () => submit("confirm"));
    cancel.addEventListener("click", () => submit("cancel"));
    host.replaceChildren(title, make("p", "A label or relationship was unclear. Check the interpretation before it enters your bot’s notebook."), preview, label, input, actions, status);
    host.scrollIntoView({ block: "nearest" });
    input.focus({ preventScroll: true });
  }
  return { render };
}
