import { buildNotesHash } from "./notes-route.js";

const params = new URLSearchParams(location.search);
const profile = params.get("profile_id"), brain = params.get("brain_id"), message = params.get("message_id");
const selection = { subject: params.get("subject"), level: params.get("level"), topic: params.get("topic") };
const status = document.getElementById("status");
if (selection.subject && selection.level && selection.topic) {
  const back = document.getElementById("back");
  back.href = `/${buildNotesHash(selection)}`;
  back.textContent = "Back to topic notes";
}

async function load() {
  if (!profile || !brain || !message) { status.textContent = "This saved turn link is incomplete."; return; }
  try {
    const response = await fetch(`/api/profiles/${encodeURIComponent(profile)}/bot/belief-turns/${encodeURIComponent(brain)}/${encodeURIComponent(message)}`);
    if (!response.ok) throw new Error("Saved turn unavailable");
    const turn = await response.json();
    document.getElementById("context").textContent = turn.topic || "";
    document.getElementById("text").textContent = turn.text || "";
    const drawing = document.getElementById("drawing");
    if (turn.drawing_png?.startsWith("data:image/png;base64,")) { drawing.src = turn.drawing_png; drawing.hidden = false; }
    document.getElementById("description").textContent = turn.drawing_description || "";
    document.getElementById("turn").hidden = false;
    status.textContent = "";
  } catch { status.textContent = "This original saved turn is unavailable."; }
}
load();
