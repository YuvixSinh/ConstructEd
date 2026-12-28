import { setFace } from "./face.js";
import { Pad } from "./canvas.js";

const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text; // always text, never HTML
  return n;
};
const pad = new Pad($("canvas"));
let brain = null; // the 3D brain is extra: without WebGL the captions still tell the story
import("./brain.js").then((m) => { brain = m.createBrain(); session ? placeBrain() : showHeroBrain(); }).catch(() => document.body.classList.add("no-brain"));
const drawings = {}; // message id -> picture, kept in this browser tab only
let session = null, busy = false, run = 0;
let pendingName = "Pip";
const botName = () => session?.bot_name || pendingName;
const levelName = (level) => ({ foundation: "KS3", standard: "GCSE", challenge: "A-level" }[level] || "GCSE");
const subjectName = (subject) => ({ maths: "Maths", science: "Science", other: "Other" }[subject] || "Other");
function updateNames() {
  document.querySelectorAll("[data-bot-name]").forEach((node) => { node.textContent = botName(); });
  document.querySelectorAll("[data-session-context]").forEach((node) => {
    node.textContent = subjectName(session?.subject) + " · " + levelName(session?.level);
  });
  $("chat-panel").setAttribute("aria-label", "Chat with " + botName());
}
function showHeroBrain() {
  if (!brain) return;
  const host = $("brain-hero");
  brain.show(host, [1, 2, 3, 4, 5].map((n) => ({ id: "b" + n, kind: "idea" })));
  host.classList.add("has-brain");
}
function lessonOptions() {
  pendingName = $("bot-name").value.trim() || "Pip";
  if (!/^[\p{L}\p{N}_ '\-]+$/u.test(pendingName)) {
    $("bot-name").setCustomValidity("Use letters, numbers, spaces, apostrophes, hyphens or underscores.");
    $("bot-name").reportValidity();
    return null;
  }
  return { bot_name: pendingName, subject: $("subject").value, level: $("level").value };
}

// ---------- talking to the server ----------
async function api(path, body) {
  let r;
  try {
    r = await fetch("/api" + path, body === undefined ? {} : {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
  } catch {
    throw new Error("I can't reach the server. Check your connection and try again.");
  }
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(new Error(data.detail || "Something went wrong. Please try again."), { status: r.status });
  return data;
}
const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));

function showError(message, label, action) {
  $("error").hidden = !message;
  $("error-text").textContent = message || "";
  $("error-action").hidden = !label;
  $("error-action").textContent = label || "";
  $("error-action").onclick = action || null;
  if (message) $("error").scrollIntoView({ block: "nearest" });
}
function show(name) {
  if (session) updateNames();
  for (const s of document.querySelectorAll(".screen")) s.hidden = s.id !== "screen-" + name;
  $("demo-pill").hidden = session?.mode !== "demo";
  window.scrollTo(0, 0);
  $("log").scrollTop = $("log").scrollHeight;
  const h = [...$("screen-" + name).querySelectorAll("h1")].find((x) => x.offsetParent);
  h?.focus({ preventScroll: true });
}
const remember = (id) => { try { id ? sessionStorage.setItem("gotit", id) : sessionStorage.removeItem("gotit"); } catch { /* storage is optional */ } };

// ---------- start ----------
async function begin(body) {
  if (busy) return;
  const options = lessonOptions();
  if (!options) return;
  busy = true;
  showError();
  try {
    session = await api("/sessions", { ...options, ...body });
    updateNames();
    remember(session.id);
    await waitForLesson();
  } catch (e) {
    show("start");
    showError(e.message, body.mode === "demo" ? null : "Open the demo", () => begin({ mode: "demo" }));
  } finally {
    busy = false;
  }
}
async function pollWhile(state) {
  const mine = ++run;
  while (session?.state === state) {
    await sleep(1200);
    if (mine !== run) return false;
    const next = await api("/sessions/" + session.id);
    if (mine !== run) return false;
    session = next;
  }
  return true;
}
function waiting(title, lines) {
  $("meet-wait").hidden = false;
  $("meet-ready").hidden = true;
  $("meet-wait").querySelector("h1").textContent = title;
  let i = 0;
  $("wait-text").textContent = lines[0];
  show("meet");
  const timer = setInterval(() => ($("wait-text").textContent = lines[(i = Math.min(i + 1, lines.length - 1))]), 7000);
  return () => clearInterval(timer);
}
async function waitForLesson() {
  if (session.state === "preparing") {
    const stop = waiting(botName() + " is getting ready", ["Setting up the exam.", "Checking that the exam is fair.", botName() + " is trying the exam before your lesson.", "Nearly there."]);
    try { if (!(await pollWhile("preparing"))) return; } finally { stop(); }
  }
  if (session.state === "error") { const m = session.error; leave(); throw new Error(m); }
  $("meet-wait").hidden = true;
  $("meet-ready").hidden = false;
  $("meet-topic").textContent = session.topic;
  $("meet-beliefs").replaceChildren(...session.beliefs.map((b) => el("li", "", `“${b}”`)));
  const outline = () => session.covers.map((c) => el("li", "", c));
  $("meet-covers").replaceChildren(...outline());
  $("meet-format").textContent = `${session.before.total} short questions. Some use the idea in a new situation, so explain why it works, not just what to do.`;
  $("meet-score").textContent = `${session.before.score} out of ${session.before.total}`;
  show("meet");
}

// ---------- Pip's brain ----------
function brainWords() {
  const n = (k) => session.brain.filter((b) => b.kind === k).length, parts = [];
  const count = (x, one, many) => x && parts.push(`${x} ${x === 1 ? one : many}`);
  count(n("idea"), "connected idea", "connected ideas");
  count(n("fact"), "lone fact", "lone facts");
  count(n("doubted"), "doubt", "doubts");
  return parts.join(", ") || "Nothing new learned yet";
}
function placeBrain() {
  if (!session?.brain) return;
  const results = session.state === "results";
  $("brain-text").textContent = brainWords();
  $("brain-caption").textContent = `${botName()}'s brain after your lesson: ${brainWords().toLowerCase()}. Connections show how much the bot took in, not whether it's right.`;
  brain?.show($(results ? "brain-results" : "brain-teach"), session.brain);
}

// ---------- teach ----------
const MOODS = { curious: "is curious", confused: "is confused", gotit: "says “Got it!”" };
function openLesson() {
  pad.reset();
  $("text").value = $("caption").value = "";
  drawLesson();
  show("teach");
  if (session.mode === "live" && matchMedia("(min-width: 821px)").matches) $("text").focus();
}
function bubble(role, text, picture) {
  const b = el("div", "bubble " + role);
  b.append(el("span", "sr", role === "pip" ? botName() + ": " : "You: "));
  if (picture) { const i = el("img"); i.src = picture; i.alt = "Your drawing"; b.append(i); }
  if (text) b.append(el("span", "", text));
  return b;
}
function drawLesson() {
  const demo = session.mode === "demo", next = session.demo_next;
  $("teach-covers").replaceChildren(...session.covers.map((c) => el("li", "", c)));
  placeBrain();
  $("teach-title").textContent = session.topic;
  $("log").replaceChildren(
    bubble("pip", "I'm ready to learn! Where should we start?"),
    ...session.messages.map((m) => bubble(m.role, m.has_drawing && !drawings[m.id] ? `(your drawing) ${m.text}`.trim() : m.text, drawings[m.id])));
  $("log").scrollTop = $("log").scrollHeight;
  const last = session.messages.at(-1);
  const mood = last?.face || "curious";
  setFace($("chat-face"), mood, botName());
  $("mood").textContent = MOODS[mood];
  $("turns").textContent = demo
    ? (next ? `Saved lesson, step ${next.number} of ${next.total}. Press Send to play it.` : `That's the whole lesson. ${botName()} is ready for the exam.`)
    : `${session.turns_left} ${session.turns_left === 1 ? "message" : "messages"} left`;
  $("text-label").textContent = demo ? "Saved message (you can't edit this in the demo)" : "Explain it to " + botName();
  $("text").readOnly = $("caption").readOnly = pad.locked = demo;
  if (demo) {
    $("text").value = next?.text || "";
    pad.reset();
    if (next?.drawing) {
      const i = new Image();
      i.onload = () => { if (session?.demo_next?.drawing) pad.show(i); };
      i.src = next.drawing;
    }
    tab(next?.drawing ? "draw" : "chat");
  }
  setBusy(false);
}
function setBusy(on) {
  const demo = session?.mode === "demo", next = session?.demo_next;
  const done = demo ? !next : session?.turns_left <= 0;
  $("send").disabled = on || done || (demo && !!next?.drawing);
  $("send-drawing").disabled = on || done || (demo && !next?.drawing);
  $("ready").disabled = on || (demo && !!next);
  for (const id of ["pen", "eraser", "undo", "clear"]) $(id).disabled = demo;
  $("work").setAttribute("aria-busy", on);
  $("count").textContent = demo ? "" : `${$("text").value.length} / 600`;
}
async function send(text, picture, after) {
  if (busy) return;
  busy = true;
  showError();
  setBusy(true);
  const mine = run, waitingFor = session.id;
  $("log").append(bubble("teacher", text, picture), Object.assign(el("div", "bubble pip typing"), { innerHTML: "<i></i><i></i><i></i>" }));
  $("log").scrollTop = $("log").scrollHeight;
  $("mood").textContent = "is thinking";
  tab("chat");
  try {
    if (session.mode === "demo") await sleep(700);
    const next = await api(`/sessions/${waitingFor}/messages`, session.mode === "demo" ? {} : { text, drawing_png: picture || null });
    if (mine !== run) return;
    session = next;
    if (picture) drawings[session.messages.at(-2).id] = picture;
    after();
    drawLesson();
  } catch (e) {
    if (mine !== run) return;
    drawLesson(); // the draft stays in the box, so nothing typed is lost
    failed(e);
  } finally {
    busy = false;
    if (session?.id === waitingFor && mine === run) setBusy(false);
  }
}
function failed(e) {
  if (e.status === 404) { leave(); showError(e.message); }
  else if (e.status === 503) showError(e.message, "Open the demo", () => { leave(); begin({ mode: "demo" }); });
  else showError(e.message);
}
function tab(name) {
  $("work").dataset.tab = name;
  $("tab-chat").setAttribute("aria-pressed", name === "chat");
  $("tab-draw").setAttribute("aria-pressed", name === "draw");
}
function sendText() {
  const text = $("text").value.trim();
  if (!text) return showError("Type something for " + botName() + " first.");
  send(text, null, () => ($("text").value = ""));
}
function sendDrawing() {
  const caption = $("caption").value.trim(), picture = pad.empty ? null : pad.png();
  if (!picture && !caption) return showError("Draw a picture or describe one first.");
  if (picture && picture.length > 530000) return showError("That drawing is too detailed to send. Try a simpler one.");
  send(caption, picture, () => { $("caption").value = ""; pad.reset(); });
}
function pick(tool) {
  pad.tool = tool;
  $("pen").setAttribute("aria-pressed", tool === "pen");
  $("eraser").setAttribute("aria-pressed", tool === "eraser");
}

// ---------- exam and results ----------
async function sitExam() {
  if (busy) return;
  if (session.mode === "live" && !session.messages.length &&
      !confirm(`You haven't taught ${botName()} anything yet. Send it into the exam anyway?`)) return;
  busy = true;
  showError();
  const stop = waiting(botName() + " is sitting the exam", ["It can only use what's in its notebook.", "The answers are being marked.", "Nearly there."]);
  try {
    session = await api(`/sessions/${session.id}/exam`, {});
    await finishExam();
  } catch (e) {
    show("teach");
    failed(e);
  } finally {
    stop();
    busy = false;
  }
}
async function finishExam() {
  if (!(await pollWhile("examining"))) return;
  if (session.state === "error") {
    show("teach");
    $("ready").disabled = false;
    return showError(session.error, "Try the exam again", sitExam);
  }
  showResults(await api(`/sessions/${session.id}/results`));
}
function source(s) {
  if (s.kind === "starting") return botName() + " thought this before your lesson";
  return s.kind === "drawing" ? `From your drawing (message ${s.number})` : `From your message ${s.number}`;
}
function belief(b) {
  const box = el("div", "belief");
  box.append(el("p", "", `“${b.text}”`), el("p", "small", source(b.source)));
  return box;
}
function section(title, intro) {
  const s = el("section", "card");
  s.append(el("h2", "", title));
  if (intro) s.append(el("p", "small", intro));
  return s;
}
function showResults(r) {
  const gained = r.after - r.before, full = r.after === r.total;
  setFace($("result-face"), full ? "gotit" : gained > 0 ? "curious" : "confused", botName());
  $("result-title").textContent = full ? `${botName()} got it!` : gained > 0 ? `${botName()} got some of it` : `${botName()} didn't get it yet`;
  const box = (label, n) => { const d = el("div"); d.append(el("span", "small", label), el("strong", "", `${n}/${r.total}`)); return d; };
  $("versus").replaceChildren(box("Before", r.before), el("span", "arrow", "→"), box("After", r.after));
  $("versus").setAttribute("aria-label", `Score before: ${r.before} out of ${r.total}. After: ${r.after} out of ${r.total}.`);
  $("versus").setAttribute("role", "img");
  $("result-lead").textContent = full ? "Your explanation covered everything the exam asked, including new situations."
    : `Each question ${botName()} missed points to something your explanation left out, or something it got wrong.`;
  const body = $("result-body");
  body.replaceChildren();

  if (r.corrections.length) {
    const s = section("Check this before you move on", `${botName()} believed these because you taught them, but they aren't right.`);
    for (const c of r.corrections) {
      const d = el("div", "fix");
      d.append(el("p", "was", `“${c.belief}”`), el("p", "small", source(c.source)), el("p", "now", c.correct_version), el("p", "", c.why));
      s.append(d);
    }
    body.append(s);
  }
  const missed = r.questions.filter((q) => !q.after.score);
  if (missed.length) {
    const s = section("What your teaching missed"), ul = el("ul", "gaps");
    for (const q of missed) { const li = el("li"); li.append(el("strong", "", q.text), el("span", "", q.after.feedback)); ul.append(li); }
    s.append(ul);
    body.append(s);
  }

  const m = r.misconception, hid = section(`${botName()}'s hidden misconception`);
  hid.append(el("p", "quote", `“${m.text}”`));
  hid.append(el("p", "", m.status === "replaced" ? `Message ${m.changed_by} changed its mind. Now it thinks: “${m.now}”`
    : m.status === "doubted" ? `Message ${m.changed_by} made ${botName()} doubt this, but it never learned what to think instead.`
    : `${botName()} still believes this. Nothing in your lesson gave it a reason to stop.`));
  body.append(hid);

  const qs = section("The exam, answer by answer");
  r.questions.forEach((q, i) => {
    const d = el("details", "question"), sum = el("summary");
    d.open = !q.after.score;
    sum.append(el("span", "mark " + (q.after.score ? "yes" : "no"), q.after.score ? "✓ Right" : "✗ Missed"), el("span", "qtext", `${i + 1}. ${q.text}`));
    if (q.is_transfer) sum.append(el("span", "tag", "New situation"));
    const dl = el("dl");
    const add = (k, ...v) => { const dd = el("dd"); dd.append(...v); dl.append(el("dt", "", k), dd); };
    add("Before", `${q.before.answer}`);
    add("After", el("strong", "", q.after.answer));
    if (!q.after.score) add("Correct answer", q.correct_answer);
    add("Belief behind it", ...(q.after.beliefs.length ? q.after.beliefs.map(belief) : [`Nothing ${botName()} was taught answers this.`]));
    if (q.after.note && q.after.beliefs.length) add("Note", q.after.note);
    d.append(sum, dl);
    qs.append(d);
  });
  body.append(qs);

  if (r.lessons.length) {
    const s = section("What each message changed");
    const VERB = { add: "Learned", strengthen: "Became surer of", doubt: "Started to doubt", replace: "Changed its mind" };
    for (const l of r.lessons) {
      const d = el("div", "lesson");
      d.append(el("h3", "", `Message ${l.number}${l.has_drawing ? " (drawing)" : ""}`));
      const picture = drawings[l.id] || (r.mode === "demo" && l.has_drawing ? "/static/demo-drawing.png" : null);
      if (picture) { const i = el("img"); i.src = picture; i.alt = l.drawing_description || "Your drawing"; d.append(i); }
      if (l.text) d.append(el("p", "quote", `“${l.text}”`));
      const ul = el("ul", "changes");
      for (const c of l.changes) {
        const li = el("li", c.op);
        li.append(el("strong", "", VERB[c.op] + ": "), c.op === "replace" ? `from “${c.before}” to “${c.after}”` : `“${c.after || c.before}”`);
        ul.append(li);
      }
      if (!l.changes.length) ul.append(el("li", "none", `Nothing changed in ${botName()}'s notebook.`));
      d.append(ul);
      s.append(d);
    }
    body.append(s);
  }
  show("results");
  placeBrain();
}

// ---------- leaving and coming back ----------
function leave() {
  run++;
  session = null;
  busy = false;
  remember(null);
  for (const k of Object.keys(drawings)) delete drawings[k];
  showError();
  show("start");
  showHeroBrain();
}
async function resume() {
  let id = null;
  try { id = sessionStorage.getItem("gotit"); } catch { /* storage is optional */ }
  if (!id) return;
  try {
    session = await api("/sessions/" + id);
    if (session.state === "results") showResults(await api(`/sessions/${id}/results`));
    else if (session.state === "examining") {
      const stop = waiting(botName() + " is sitting the exam", ["The answers are being marked."]);
      try { await finishExam(); } finally { stop(); }
    } else if (session.messages.length) {
      openLesson();
      if (session.state === "error") showError(session.error, "Try the exam again", sitExam);
    } else await waitForLesson();
  } catch { leave(); }
}

$("topic-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const topic = $("topic").value.trim();
  if (topic.length < 3) return showError("Type a topic to teach, or pick one below.");
  begin({ topic });
});
$("bot-name").addEventListener("input", () => $("bot-name").setCustomValidity(""));
for (const b of document.querySelectorAll("[data-featured]")) b.addEventListener("click", () => {
  $("subject").value = b.dataset.featured === "fractions" ? "maths" : "science";
  begin({ featured: b.dataset.featured });
});
$("start-demo").addEventListener("click", () => begin({ mode: "demo" }));
$("begin").addEventListener("click", openLesson);
$("chat-form").addEventListener("submit", (e) => { e.preventDefault(); sendText(); });
$("text").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing && matchMedia("(hover: hover)").matches) { e.preventDefault(); if (!$("send").disabled) sendText(); }
});
$("text").addEventListener("input", () => ($("count").textContent = `${$("text").value.length} / 600`));
$("draw-form").addEventListener("submit", (e) => { e.preventDefault(); sendDrawing(); });
$("pen").addEventListener("click", () => pick("pen"));
$("eraser").addEventListener("click", () => pick("eraser"));
$("undo").addEventListener("click", () => pad.undo());
$("clear").addEventListener("click", () => pad.clear());
$("tab-chat").addEventListener("click", () => tab("chat"));
$("tab-draw").addEventListener("click", () => tab("draw"));
$("ready").addEventListener("click", sitExam);
$("again").addEventListener("click", leave);
$("home").addEventListener("click", () => {
  if (session && !$("screen-teach").hidden && session.messages.length && !confirm(`Leave this lesson? ${botName()} will forget it.`)) return;
  leave();
});
api("/health").then((h) => {
  if (h.live) return;
  $("live-off").hidden = false;
  for (const n of $("topic-form").querySelectorAll('button[type="submit"], [data-featured]')) n.disabled = true;
  $("start-demo").className = "primary wide";
}).catch(() => {});
resume();
