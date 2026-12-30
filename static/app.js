import { setFace } from "./face.js";
import { subjectName } from "./subjects.js";
import { Pad } from "./canvas.js";
import { setupProfileControls } from "./profile-controls.js";
import { setupProfileData } from "./profile-data.js";
import { setupTopicSearch } from "./topic-search.js";
import { buildNotesHash, parseNotesHash, buildToolsHash, parseToolsHash } from "./notes-route.js";
import { renderNotesView, stopNotesLive } from "./notes-view.js";
import { renderTopicTools } from "./topic-tools-view.js";
import { setHomePath, setupLearningPaths } from "./learning-paths.js";
import { announceNotesUpdated, watchNotesUpdates } from "./notes-updates.js";
import { createTurnDraft, randomTurnId } from "./turn-draft.js";
import { setupWelcome } from "./welcome.js";
import { setupReview } from "./review.js";
import { setupMaterials } from "./materials.js";
import { setupStudyPlan } from "./study-plan.js";
import { focusOutcomeCheck } from "./outcome-checks.js";
import { setupLearnerCheck } from "./learner-check.js";
import { setupPilotFeedback } from "./pilot-feedback.js";
import { setupPilotCheckout } from "./pilot-checkout.js";
import { setupPilotTrial } from "./pilot-trial.js";
import { setupLearningProgress } from "./learning-progress.js";
import { setupTeachingHelp } from "./teaching-help.js";
import { setupDrawingConfirmation } from "./drawing-confirmation.js";
import { createLinearWorking } from "./linear-working.js";
import { prepareGraph, graphSummary } from "./graph-data.js";
import { renderTopicBests, renderLeaderboard, renderProgress, questionMark, renderRubric } from "./score-display.js";
import { setupHeroDisclosure } from "./hero-disclosure.js";
import { DESTINATIONS, shellHash, parseShellHash, screenDestination } from "./shell-routes.js";
import { setupNotesLibrary } from "./notes-library.js";

setupHeroDisclosure();

const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text; // always text, never HTML
  return n;
};
const pad = new Pad($("canvas"));
let brain = null, brainUnavailable = false;
import("./brain.js").then((m) => { brain = m.createBrain(); brainUnavailable = !brain.is3d; if (historySnapshot) showHistoryBrain(); else session ? placeBrain() : showHeroBrain(); }).catch(() => {
  brain = null; brainUnavailable = true; document.body.classList.add("no-brain");
  if (profileGraph) updateProfileView();
  else $("brain-hero-caption").textContent = "Illustrative preview · 3D unavailable";
});
const drawings = {}; // message id -> picture, kept in this browser tab only
const turnDraft = createTurnDraft(randomTurnId);
let session = null, busy = false, run = 0;
let clockOffset = 0, clockInterval = null, warned = false, expiredAnnounced = false;
let savedBrainsRun = 0;
let historySnapshot = null;
let profileReady = false, profileName = null, profileGraph = null, profileTopics = [];
const topicGraphs = new Map(), graphRequests = new Map();
let reviewUI = null, progressUI = null, materialsUI = null, learnerCheck = null, trialUI = null, leaderboardRun = 0;
let profileFetchRun = 0, profileLoad = null, lastProfileRefresh = "";
let currentScreen = "welcome", notesActive = false, notesPrevious = "start";
let libraryUI = null, lastRoute = null;
function browserProfileId() {
  let id;
  try { id = localStorage.getItem("gotit-profile"); } catch { /* Storage is optional. */ }
  if (!id) {
    if (crypto.randomUUID) id = crypto.randomUUID();
    else {
      const bytes = crypto.getRandomValues(new Uint8Array(16));
      bytes[6] = (bytes[6] & 15) | 64;
      bytes[8] = (bytes[8] & 63) | 128;
      const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
      id = `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
    }
    try { localStorage.setItem("gotit-profile", id); } catch { /* Keep this tab's profile in memory. */ }
  }
  return id;
}
const profileId = browserProfileId();
const profileQuery = () => "?" + new URLSearchParams({ profile_id: profileId });
const botProfilePath = () => `/profiles/${encodeURIComponent(profileId)}/bot`;
function lockBotName(name) {
  if (!name) return;
  profileName = name;
  $("settings-bot-name").textContent = name;
  $("app-nav").hidden = false;
  if (session) { session.bot_name = name; updateNames(); }
  $("setup-description").textContent = `Choose the next topic to teach ${name}.`;
}
function applyBotProfile(data) {
  lockBotName(data.bot_name);
  if (!data.graph) return;
  profileGraph = data.graph;
  profileTopics = Array.isArray(data.topics) ? data.topics : [];
  renderTopicBests(data.progression, subjectName, levelName, data.progression_totals);
  reviewUI?.refresh();
  const ideas = profileGraph.total_nodes ?? profileGraph.nodes?.length ?? 0, topics = data.topic_count ?? profileTopics.length;
  $("profile-summary").textContent = `${profileName} has ${ideas} ${ideas === 1 ? "idea" : "ideas"} across ${topics} ${topics === 1 ? "topic" : "topics"}.`;
  updateProfileView();
}
async function loadBotProfile() {
  const mine = ++profileFetchRun;
  try {
    const data = await api(botProfilePath());
    if (mine === profileFetchRun) { profileReady = true; applyBotProfile(data); }
    return data;
  } catch (e) {
    if (e.status === 404) { if (mine === profileFetchRun) profileReady = true; return null; }
    throw e;
  }
}
async function ensureBot(name) {
  if (!profileReady && profileLoad) await profileLoad;
  if (!profileReady) await loadBotProfile();
  if (!profileName) {
    const data = await api(botProfilePath(), { bot_name: name });
    profileReady = true;
    applyBotProfile(data);
    if (!profileName) throw new Error("The bot could not be created. Please try again.");
    await loadBotProfile();
  }
  return profileName;
}
function graphForTopic(topic, subject, level) {
  const cached = topicGraphs.get(JSON.stringify([topic, subject, level]));
  if (cached) return cached;
  if (!profileGraph) return null;
  const nodes = (profileGraph.nodes || []).filter((node) => node.topic === topic &&
    (!node.subject || node.subject === subject) && (!node.level || node.level === level));
  const ids = new Set(nodes.map((node) => String(node.id)));
  return { nodes, edges: (profileGraph.edges || []).filter((edge) => ids.has(String(edge.source)) && ids.has(String(edge.target))) };
}
async function loadTopicGraph(topic, subject, level) {
  const key = JSON.stringify([topic, subject, level]);
  const request = (graphRequests.get(key) || 0) + 1;
  graphRequests.set(key, request);
  try {
    const graph = await api(`${botProfilePath()}/graph?${new URLSearchParams({ topic, subject, level })}`);
    if (graphRequests.get(key) !== request) return;
    if (!topicGraphs.has(key) && topicGraphs.size >= 24) {
      const oldest = topicGraphs.keys().next().value;
      topicGraphs.delete(oldest); graphRequests.delete(oldest);
    }
    topicGraphs.set(key, graph);
    if (historySnapshot) showHistoryBrain();
    else if (session && (!$("screen-teach").hidden || !$("screen-results").hidden)) placeBrain();
  } catch { /* The profile preview remains available. */ }
}
function brainCaption(graph) {
  if (!brainUnavailable) return graphSummary(prepareGraph(graph));
  return `${graph.nodes?.length || 0} stored ideas · ${graph.edges?.length || 0} links · 3D unavailable`;
}
function updateProfileView() {
  const graph = profileGraph;
  if (!graph) return;
  $("brain-hero-label").textContent = `${profileName || "Your bot"}'s brain`;
  $("brain-hero-caption").textContent = brainCaption(graph);
  $("brain-legend-wrap").hidden = !(graph.total_nodes ?? graph.nodes?.length);
  $("brain-legend").textContent = brainUnavailable
    ? "The illustration is a fallback. Browse notes for your stored ideas and their evidence."
    : "Positions are illustrative. Larger dots show higher activation, and darker links show stronger associations. Purple dots are active, orange dots are doubted, and amber dots are replaced. Large views prioritise higher activation and stronger links. Browse notes for the ideas.";
  if (!session && !historySnapshot) showHeroBrain();
  else if (historySnapshot) showHistoryBrain();
  else if (session && (!$("screen-teach").hidden || !$("screen-results").hidden)) placeBrain();
}
async function loadSavedBrains() {
  const mine = ++savedBrainsRun, region = $("saved-brains"), list = $("saved-brain-list");
  region.hidden = false;
  list.replaceChildren(el("p", "small", "Loading learning history…"));
  try {
    const data = await api(`/profiles/${encodeURIComponent(profileId)}/history`);
    if (mine !== savedBrainsRun) return;
    const entries = Array.isArray(data.brains) ? data.brains : [];
    renderSavedBrains(list, entries, data.next, mine);
  } catch { if (mine === savedBrainsRun) list.replaceChildren(el("p", "small", "Learning history could not be loaded. Refresh to try again.")); }
}
function renderSavedBrains(list, entries, next, mine) {
    if (!entries.length) { list.replaceChildren(el("p", "small", "No lessons yet. Start a lesson to teach your bot.")); return; }
    const groups = new Map();
    for (const entry of entries) {
      const key = `${entry.topic}\n${entry.subject}\n${entry.level}`;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(entry);
    }
    list.replaceChildren(...[...groups.values()].map((lessons) => {
      const group = el("section", "topic-history-group"), topic = lessons[0];
      group.append(el("h3", "", topic.topic), el("p", "small", `${subjectName(topic.subject)} · ${levelName(topic.level)} · ${lessons.length} ${lessons.length === 1 ? "lesson" : "lessons"}`), ...lessons.map(savedBrainRow));
      return group;
    }));
    if (next) {
      const more = el("button", "secondary", "Load older lessons"); more.type = "button";
      more.onclick = async () => {
        more.disabled = true;
        try {
          const data = await api(`/profiles/${encodeURIComponent(profileId)}/history?${new URLSearchParams({ cursor: next })}`);
          if (mine === savedBrainsRun) renderSavedBrains(list, [...entries, ...data.brains], data.next, mine);
        } catch { more.textContent = "Try loading older lessons again"; more.disabled = false; }
      };
      list.append(more);
    }
}
function savedBrainRow(data) {
  const row = el("div", "saved-brain-row"), info = el("div"), actions = el("div", "saved-brain-actions");
  info.append(el("strong", "", data.focus && data.focus !== data.topic ? `Focus: ${data.focus}` : "Lesson"));
  const score = data.score != null && data.total ? ` · ${data.score}/${data.total}` : "";
  info.append(el("p", "small", `${data.bot_name} · ${subjectName(data.subject)} · ${levelName(data.level)}${score}`));
  const view = el("button", "secondary", "View lesson");
  view.type = "button";
  view.onclick = () => viewHistory(data);
  actions.append(view);
  row.append(info, actions);
  return row;
}
async function viewHistory(entry) {
  showError();
  try {
    const data = await api(`/brains/${encodeURIComponent(entry.brain_id)}${profileQuery()}`);
    historySnapshot = data;
    $("history-title").textContent = data.focus || data.topic;
    const score = entry.score != null && entry.total ? ` · ${entry.score}/${entry.total}` : "";
    $("history-context").textContent = `${data.bot_name} · ${subjectName(data.subject)} · ${levelName(data.level)}${score}`;
    $("history-caption").textContent = `Read-only brain visualisation for ${data.bot_name}. Connections show what was taught.`;
    const messages = $("history-messages");
    messages.replaceChildren(...(data.messages?.length ? data.messages.map((m) => {
      const item = el("p", "bubble " + m.role, `${m.role === "teacher" ? "You" : data.bot_name}: ${m.text || (m.has_drawing ? "Drawing" : "")}`);
      if (data.drawings?.[m.id]) {
        const image = el("img");
        image.src = data.drawings[m.id];
        image.alt = "Drawing from this teaching message";
        item.append(image);
      }
      return item;
    }) : [el("p", "small", "No teaching messages were saved.")]));
    renderHistoryNotebook(data.notebook || []);
    renderHistoryResults(data.results);
    show("history");
    showHistoryBrain();
    loadTopicGraph(data.curriculum?.topic || data.topic, data.subject, data.level);
  } catch (e) { showError(e.message); }
}
function renderHistoryNotebook(notebook) {
  const host = $("history-notebook");
  host.replaceChildren(...(notebook.length ? notebook.map((belief) => {
    const item = el("div", "lesson");
    item.append(el("p", "", belief.text), el("p", "small", `${belief.origin} · ${belief.status}`));
    for (const change of belief.history || []) {
      const description = change.before && change.after ? `${change.before} → ${change.after}` : change.after || change.before || change.quote || "";
      item.append(el("p", "small", `${change.op}: ${description}`));
    }
    return item;
  }) : [el("p", "small", "No notebook entries were saved.")]));
}
function renderHistoryResults(results) {
  const section = $("history-results"), host = $("history-result-body");
  section.hidden = !results;
  host.replaceChildren();
  if (!results) return;
  if (results.practice_mode === "quick") { renderQuickReview(host, results); return; }
  host.append(el("p", "", `Before: ${results.before}/${results.total} · After: ${results.after}/${results.total}`));
  if (results.progression) host.append(el("p", "small", `${results.progression.points_gained} points earned in this check · Topic best: ${results.progression.best_score}/${results.progression.total}`));
  for (const question of results.questions || []) {
    const item = el("details", "question");
    const mark = questionMark(question);
    item.append(el("summary", "", `${question.text} · ${mark.label}`));
    if (question.after) item.append(el("p", "", `Answer: ${question.after.answer}`), el("p", "small", question.after.feedback || ""));
    const rubric = renderRubric(question);
    if (rubric) item.append(el("p", "small", "Mark scheme"), rubric);
    host.append(item);
  }
}
function showHistoryBrain() {
  if (!historySnapshot) return;
  const graph = graphForTopic(historySnapshot.curriculum?.topic || historySnapshot.topic, historySnapshot.subject, historySnapshot.level);
  if (graph) {
    renderBrain("showGraph", $("brain-history"), graph);
    $("history-caption").textContent = `Current topic brain for ${historySnapshot.bot_name}: ${brainCaption(graph)}. The teaching record below is read-only.`;
  } else $("history-caption").textContent = "Stored graph unavailable. The teaching record below is read-only.";
}
async function loadLeaderboard() {
  const mine = ++leaderboardRun;
  const list = $("leaderboard-list"), status = $("leaderboard-status");
  list.replaceChildren();
  list.setAttribute("aria-busy", "true");
  status.textContent = "Loading scores…";
  try {
    const level = $("leaderboard-level").value;
    const data = await api("/leaderboard" + (level ? `?${new URLSearchParams({ level })}` : ""));
    if (mine !== leaderboardRun) return;
    const entries = Array.isArray(data.entries) ? data.entries : [];
    renderLeaderboard(entries, subjectName, levelName);
    status.textContent = entries.length ? "" : level ? "No completed checks at this level yet." : "No completed knowledge checks yet.";
  } catch { if (mine === leaderboardRun) status.textContent = "Leaderboard unavailable right now."; }
  finally { if (mine === leaderboardRun) list.setAttribute("aria-busy", "false"); }
}
function acceptSession(next) {
  session = next;
  if (Number.isFinite(next.server_time)) clockOffset = next.server_time * 1000 - Date.now();
  if (next.bot_name) lockBotName(next.bot_name);
  const stamp = `${next.bot_id}|${next.state}|${next.messages?.length}|${next.round_start_turns}`;
  if (next.bot_id && stamp !== lastProfileRefresh) {
    lastProfileRefresh = stamp;
    loadBotProfile().catch(() => { lastProfileRefresh = ""; });
    loadTopicGraph(next.curriculum?.topic || next.topic, next.subject, next.level);
  }
}
function secondsLeft() {
  if (session?.teaching_deadline == null) return null;
  return Math.max(0, Math.ceil((session.teaching_deadline * 1000 - Date.now() - clockOffset) / 1000));
}
function timeExpired() { return secondsLeft() === 0; }
function stopClock() { clearInterval(clockInterval); clockInterval = null; }
function updateClock() {
  const left = secondsLeft();
  if (left === null) return;
  const minutes = Math.floor(left / 60), seconds = left % 60;
  $("teaching-countdown").textContent = `${minutes}:${String(seconds).padStart(2, "0")}`;
  $("teaching-clock").dataset.state = left === 0 ? "expired" : left <= 60 ? "ending" : "active";
  if (left === 0 && !expiredAnnounced) {
    expiredAnnounced = true;
    $("teaching-time-status").textContent = "Teaching time has ended. Start the knowledge check to see what your bot learned.";
    setBusy(busy);
  } else if (left > 0 && left <= 60 && !warned) {
    warned = true;
    $("teaching-time-status").textContent = "One minute or less of teaching time remains.";
  }
}
function startClock() {
  stopClock();
  warned = expiredAnnounced = false;
  $("teaching-time-status").textContent = "";
  updateClock();
  if (!timeExpired()) clockInterval = setInterval(updateClock, 1000);
}
const botName = () => profileName || "Pip";
const levelName = (level) => ({ foundation: "KS3", standard: "GCSE", challenge: "A-level" }[level] || "GCSE");
const lessonFocus = () => session?.focus || session?.topic || "";
function updateNames() {
  document.querySelectorAll("[data-bot-name]").forEach((node) => { node.textContent = botName(); });
  document.querySelectorAll("[data-session-context]").forEach((node) => {
    node.textContent = subjectName(session?.subject) + " · " + levelName(session?.level);
  });
  document.querySelectorAll("[data-session-duration]").forEach((node) => {
    node.textContent = `Teaching time: ${session?.teaching_minutes || 10} minutes, starting when you begin.`;
  });
  const changed = lessonFocus().trim().toLowerCase() !== (session?.topic || "").trim().toLowerCase();
  document.querySelectorAll("[data-requested-topic]").forEach((node) => {
    node.hidden = !changed;
    node.textContent = changed ? "Your requested topic: " + session.topic : "";
  });
  document.querySelectorAll("[data-focus-summary]").forEach((node) => {
    node.hidden = !changed;
    node.textContent = changed ? "Lesson focus: " + lessonFocus() : "";
  });
  $("chat-panel").setAttribute("aria-label", "Chat with " + botName());
}
function renderBrain(method, host, value) {
  if (!brain) return false;
  try { brain[method](host, value); return true; }
  catch (error) {
    console.warn("3D brain rendering is unavailable.", error);
    brain = null; brainUnavailable = true;
    document.body.classList.add("no-brain");
    host.querySelectorAll("canvas").forEach((canvas) => canvas.remove());
    host.classList.remove("has-brain");
    return false;
  }
}
function showHeroBrain() {
  if (!document.querySelector(".shell-disclosure")?.open) return;
  if (!brain) return;
  const host = $("brain-hero");
  const graph = profileGraph;
  const shown = graph ? renderBrain("showGraph", host, graph)
    : renderBrain("show", host, [1, 2, 3, 4, 5].map((n) => ({ id: "b" + n, kind: "idea" })));
  if (shown) host.classList.add("has-brain");
}
function lessonOptions() {
  return { profile_id: profileId, subject: $("subject").value, level: $("level").value,
    teaching_minutes: Number($("teaching-minutes").value), practice_mode: $("practice-mode").value };
}

// ---------- talking to the server ----------
async function api(path, body, method = "POST") {
  let r;
  try {
    r = await fetch("/api" + path, body === undefined ? (method === "POST" ? {} : { method }) : {
      method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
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
  if (notesActive && name !== "notes") { notesPrevious = name; return; }
  if (name !== "notes") stopNotesLive();
  currentScreen = name;
  if (session) updateNames();
  for (const s of document.querySelectorAll(".screen")) s.hidden = s.id !== "screen-" + name;
  if (name === "start") setHomePath("choose");
  window.scrollTo(0, 0);
  $("log").scrollTop = $("log").scrollHeight;
  const h = [...$("screen-" + name).querySelectorAll("h1")].find((x) => x.offsetParent);
  h?.focus({ preventScroll: true });
  if (name === "start") {
    trialUI?.refresh();
    $("active-lesson").hidden = !session;
    if (session) $("active-lesson-topic").textContent = session.focus || session.topic;
  }
  if (name === "learning-progress") { progressUI?.refresh(); loadSavedBrains(); loadLeaderboard(); }
  if (name === "library") libraryUI?.refresh();
  updateNavigation();
}

function updateNavigation() {
  const destination = screenDestination(currentScreen, $("screen-start").dataset.path,
    currentScreen === "notes" ? parseToolsHash(location.hash)?.mode : null);
  for (const button of $("app-nav").querySelectorAll("[data-destination]")) {
    if (button.dataset.destination === destination) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  }
}

function syncNotesRoute(force = false) {
  if (!profileName) return;
  const routeKey = JSON.stringify([location.hash, history.state?.beliefId || null, history.state?.workspaceScreen || null]);
  if (!force && routeKey === lastRoute) return;
  lastRoute = routeKey;
  const destination = parseShellHash(location.hash);
  if (destination) {
    notesActive = false;
    // A topic link can be opened from a live lesson or its results. Returning
    // through browser history should restore that view, including its drafts.
    const previous = history.state?.workspaceScreen;
    if (previous && ((previous === "history" && historySnapshot) ||
        (session && ["meet", "teach", "reflect", "quick-results", "results"].includes(previous)))) {
      show(previous);
      if (previous === "teach") startClock();
      if (previous === "results") placeBrain();
      return;
    }
    if (currentScreen === "teach") stopClock();
    const screen = { home: "start", teach: "start", learn: "learn", notes: "library",
      progress: "learning-progress", settings: "settings" }[destination];
    show(screen);
    if (destination === "teach") { setHomePath("teach"); updateNavigation(); $("teach-setup-title").focus({ preventScroll: true }); }
    if (destination === "home") { showHeroBrain(); refreshHomeTopics(); }
    return;
  }
  const tools = parseToolsHash(location.hash);
  const selection = tools?.selection || parseNotesHash(location.hash);
  if (selection) {
    if (!notesActive) notesPrevious = currentScreen === "linear-working" && location.hash === linearNotesHash
      ? linearNotesPrevious : currentScreen;
    notesActive = true;
    show("notes");
    const options = { selection, api, profileId, subjectName, levelName };
    if (tools) renderTopicTools({ ...options, mode: tools.mode, beliefId: history.state?.beliefId, openTools: openTopicTools });
    else renderNotesView(options);
  } else if (notesActive) {
    notesActive = false;
    show(notesPrevious);
  }
}
function rememberWorkspaceScreen() {
  if (!parseShellHash(location.hash) ||
      !["meet", "teach", "reflect", "quick-results", "results", "history"].includes(currentScreen)) return;
  history.replaceState({ ...history.state, workspaceScreen: currentScreen }, "", location.href);
}
function navigateShell(destination) {
  if (!DESTINATIONS.includes(destination) || busy || !profileName) return;
  const hash = shellHash(destination);
  if (location.hash !== hash) { rememberWorkspaceScreen(); history.pushState(null, "", hash); }
  else if (history.state?.workspaceScreen) history.replaceState(null, "", hash);
  syncNotesRoute(true);
}
function openTopic(topic) {
  rememberWorkspaceScreen();
  history.pushState({ notesNavigation: true }, "", buildNotesHash(topic));
  syncNotesRoute();
}
function openTopicTools(topic, mode) {
  rememberWorkspaceScreen();
  history.pushState({ notesNavigation: true, beliefId: topic.belief_id || null }, "", buildToolsHash(topic, mode));
  syncNotesRoute();
}
function openBelief(topic) {
  openTopicTools(topic, "belief");
}
function goHome() {
  if (busy) return;
  historySnapshot = null;
  if (!profileName) { show("welcome"); return; }
  navigateShell("home");
}
const remember = (id) => { try { id ? sessionStorage.setItem("gotit", id) : sessionStorage.removeItem("gotit"); } catch { /* storage is optional */ } };

// ---------- start ----------
async function begin(body) {
  if (busy) return;
  const options = lessonOptions();
  if (!options) return;
  if (session) {
    if (!window.confirm("Starting a new lesson will close your current lesson. Continue?")) return;
    await closeLesson();
    if (session) return;
  }
  busy = true;
  showError();
  try {
    await ensureBot(botName());
    acceptSession(await api("/sessions", { ...options, ...body }));
    updateNames();
    remember(session.id);
    await waitForLesson();
  } catch (e) {
    show("start");
    setHomePath("teach"); updateNavigation();
    if (e.preparation) showError(e.message, "Edit topic", () => { showError(); $("topic").focus(); });
    else showError(e.message);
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
    acceptSession(next);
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
  if (session.state === "error") {
    const m = session.error;
    leave();
    throw Object.assign(new Error(m), { preparation: true });
  }
  $("meet-wait").hidden = true;
  $("meet-ready").hidden = false;
  const quick = session.practice_mode === "quick";
  $("meet-score-card").hidden = quick;
  $("meet-scope-title").textContent = quick ? "Suggested learning objectives" : "What the exam covers";
  $("meet-topic").textContent = lessonFocus();
  const remembered = quick ? session.remembered_count : session.beliefs.length;
  $("meet-notebook-hint").textContent = remembered
    ? `${botName()} remembers ${remembered} ${remembered === 1 ? "idea" : "ideas"} for this topic. Browse notes to explore them.`
    : quick ? `${botName()} has no saved ideas for this topic yet. Teach an explanation and an example.`
      : `${botName()} has no saved ideas for this topic yet. Teach the ideas and examples it will use in the knowledge check.`;
  const outline = () => session.covers.map((c) => el("li", "", c));
  $("meet-covers").replaceChildren(...outline());
  const curriculum = session.curriculum;
  $("curriculum-details").hidden = !curriculum;
  $("curriculum-objectives").replaceChildren(...(curriculum?.objectives || []).map((item) => el("li", "", item)));
  if (curriculum?.source) {
    $("curriculum-source").href = curriculum.source;
    $("curriculum-source").hidden = false;
  } else $("curriculum-source").hidden = true;
  $("meet-format").textContent = quick ? "After teaching, recall the topic yourself and compare with your saved ideas."
    : session.before.total === 50
    ? "10 questions worth 5 marks each. Questions can award partial credit. Some apply the idea in a new situation."
    : `This knowledge check is worth ${session.before.total} marks.`;
  if (!quick) $("meet-score").textContent = `${session.before.score} out of ${session.before.total} marks`;
  show("meet");
}

// ---------- Pip's brain ----------
function placeBrain() {
  if (!session?.brain) return;
  const results = session.state === "results";
  const host = $(results ? "brain-results" : "brain-teach");
  const graph = graphForTopic(session.curriculum?.topic || session.topic, session.subject, session.level);
  const words = graph ? brainCaption(graph) : "Stored graph loading or unavailable";
  $("brain-text").textContent = words;
  $("brain-caption").textContent = `${botName()}'s topic brain: ${words.toLowerCase()}. Connections show links between taught ideas.`;
  if (graph) renderBrain("showGraph", host, graph);
}

// ---------- teach ----------
const MOODS = { curious: "is curious", confused: "is confused", gotit: "says “Got it!”" };
async function startTeaching() {
  if (busy || !session) return;
  busy = true;
  $("begin").disabled = true;
  const mine = run;
  try {
    const next = await api(`/sessions/${session.id}/begin`, {});
    trialUI?.refresh();
    if (mine === run) { acceptSession(next); busy = false; openLesson(); }
  } catch (e) {
    if (mine === run) showError(e.message);
  } finally {
    busy = false;
    $("begin").disabled = false;
  }
}
function openLesson(keepDraft = false) {
  if (!keepDraft) {
    pad.reset();
    $("text").value = $("caption").value = "";
  }
  drawLesson();
  show("teach");
  startClock();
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
  drawingConfirmation.render();
  $("teach-outline-label").textContent = session.practice_mode === "quick" ? "Learning objectives" : "What's on the exam?";
  $("teach-covers").replaceChildren(...session.covers.map((c) => el("li", "", c)));
  placeBrain();
  $("teach-title").textContent = lessonFocus();
  $("log").replaceChildren(
    bubble("pip", "I'm ready to learn! Where should we start?"),
    ...session.messages.map((m) => bubble(m.role, m.has_drawing && !drawings[m.id] ? `(your drawing) ${m.text}`.trim() : m.text, drawings[m.id])));
  $("log").scrollTop = $("log").scrollHeight;
  const last = session.messages.at(-1);
  const mood = last?.face || "curious";
  setFace($("chat-face"), mood, botName());
  $("mood").textContent = MOODS[mood];
  $("turns").textContent = `${session.turns_left} ${session.turns_left === 1 ? "message" : "messages"} left`;
  $("text-label").textContent = "Explain it to " + botName();
  setBusy(false);
}
function setBusy(on) {
  const expired = timeExpired();
  const done = expired || session?.turns_left <= 0 || !!session?.pending_drawing;
  $("send").disabled = on || done;
  $("send-drawing").disabled = on || done;
  $("ready").disabled = on || (!!session?.pending_drawing && !expired);
  $("ready").textContent = session?.practice_mode === "quick" ? "Start quick recall" : `Have ${botName()} take the test`;
  for (const id of ["pen", "eraser", "undo", "clear"]) $(id).disabled = on || expired;
  $("work").setAttribute("aria-busy", on);
  $("count").textContent = `${$("text").value.length} / 600`;
}
async function send(text, picture, after) {
  if (busy || timeExpired()) { updateClock(); return; }
  busy = true;
  showError();
  setBusy(true);
  const mine = run, waitingFor = session.id;
  $("log").append(bubble("teacher", text, picture), Object.assign(el("div", "bubble pip typing"), { innerHTML: "<i></i><i></i><i></i>" }));
  $("log").scrollTop = $("log").scrollHeight;
  $("mood").textContent = "is thinking";
  tab("chat");
  const turnId = turnDraft.idFor(waitingFor, text, picture || null);
  try {
    const next = await api(`/sessions/${waitingFor}/messages`, { text, drawing_png: picture || null, turn_id: turnId });
    turnDraft.complete(turnId);
    if (!next.pending_drawing) announceNotesUpdated(profileId);
    if (mine !== run) return;
    acceptSession(next);
    if (picture && !next.pending_drawing) drawings[session.messages.at(-2).id] = picture;
    if (!next.pending_drawing) after();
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
  if (session.practice_mode === "quick") { await startReflection(); return; }
  if (session.mode === "live" && !session.messages.length &&
      !confirm(`You haven't taught ${botName()} anything yet. Send it into the exam anyway?`)) return;
  busy = true;
  stopClock();
  showError();
  const stop = waiting(botName() + " is sitting the exam", ["Writing a new paper on the same topic.", "It can only use what's in its notebook.", "The answers are being marked."]);
  try {
    acceptSession(await api(`/sessions/${session.id}/exam`, {}));
    await finishExam();
  } catch (e) {
    show("teach");
    startClock();
    failed(e);
  } finally {
    stop();
    busy = false;
    if (!$("screen-teach").hidden) setBusy(false);
  }
}
function showReflection() {
  stopClock();
  $("reflect-prompt").textContent = `What can you remember about ${lessonFocus()}?`;
  $("reflection-text").value = "";
  show("reflect");
}
async function startReflection() {
  if (!session.messages.some((message) => message.role === "teacher")) return showError("Teach an idea before starting recall.");
  busy = true; showError(); setBusy(true);
  try {
    acceptSession(await api(`/sessions/${session.id}/quick-check`, {}));
    showReflection();
  } catch (e) { failed(e); }
  finally { busy = false; setBusy(false); }
}
function renderQuickReview(host, result) {
  host.replaceChildren();
  const yours = section("Your recall", result.reflection || "You skipped the written recall.");
  const notes = section("Ideas taught to your bot", "Compare your recall with these recorded ideas. Check uncertain or inaccurate ideas against your course materials.");
  const list = el("ul", "gaps");
  for (const idea of result.ideas || []) {
    const item = el("li"); item.append(el("span", "", idea.text));
    if (idea.status === "doubted") item.append(el("span", "uncertain-tag", "Needs review"));
    list.append(item);
  }
  if (list.childElementCount) notes.append(list);
  else notes.append(el("p", "small", "No ideas were recorded for this topic."));
  const next = section("Check your understanding", "Did you explain why it happens and give an example? Revisit any missing ideas, then try again without looking.");
  host.append(yours, notes, next);
}
function showQuickResults(result) {
  renderQuickReview($("quick-result-body"), result);
  appendLessonCheck($("quick-result-body"));
  show("quick-results");
  if (session) materialsUI?.excerpts($("quick-excerpts"), {
    topic: session.curriculum?.topic || session.topic, subject: session.subject, level: session.level
  }, result.reflection || "");
}
async function saveReflection(skip = false) {
  if (busy) return;
  const text = $("reflection-text").value.trim();
  if (!skip && !text) return showError("Write what you remember or choose Skip reflection.");
  busy = true; showError();
  $("save-reflection").disabled = $("skip-reflection").disabled = true;
  try {
    acceptSession(await api(`/sessions/${session.id}/quick-reflection`, { text: skip ? "" : text }));
    showQuickResults(await api(`/sessions/${session.id}/results`));
  } catch (e) { failed(e); }
  finally { busy = false; $("save-reflection").disabled = $("skip-reflection").disabled = false; }
}
async function finishExam() {
  if (!(await pollWhile("examining"))) return;
  if (session.state === "error") {
    show("teach");
    startClock();
    $("ready").disabled = false;
    return showError(session.error, "Try the exam again", sitExam);
  }
  showResults(await api(`/sessions/${session.id}/results`));
}
function source(s) {
  if (s.previous) return "From an earlier lesson";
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
function appendLessonCheck(host) {
  if (!session?.curriculum?.topic) return;
  const selection = { topic: session.curriculum.topic, subject: session.subject, level: session.level };
  const card = section("Check your own understanding",
    "Try an independent question set on this topic. Your answers are marked separately from the bot.");
  const open = el("button", "secondary", "Open independent check");
  open.type = "button";
  open.addEventListener("click", () => { openTopicTools(selection, "outcome"); focusOutcomeCheck(); });
  card.append(open);
  host.append(card);
}
function showResults(r) {
  stopClock();
  renderProgress(r.progression);
  const gained = r.after - r.before, full = r.after === r.total;
  setFace($("result-face"), full ? "gotit" : gained > 0 ? "curious" : "confused", botName());
  $("result-title").textContent = full ? `${botName()} got it!` : gained > 0 ? `${botName()} got some of it` : `${botName()} didn't get it yet`;
  const box = (label, n) => { const d = el("div"); d.append(el("span", "small", label), el("strong", "", `${n}/${r.total}`)); return d; };
  $("versus").replaceChildren(box("Before", r.before), el("span", "arrow", "→"), box("After", r.after));
  $("versus").setAttribute("aria-label", `Score before: ${r.before} out of ${r.total}. After: ${r.after} out of ${r.total}.`);
  $("versus").setAttribute("role", "img");
  $("result-lead").textContent = full ? "Your explanation covered everything the exam asked, including new situations."
    : `Review the marks below to see which explanations ${botName()} could use more fully.`;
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
  const missed = r.questions.filter((q) => !questionMark(q).full);
  if (missed.length) {
    const s = section("What your teaching missed"), ul = el("ul", "gaps");
    for (const q of missed) { const li = el("li"); li.append(el("strong", "", q.text), el("span", "", q.after.feedback)); ul.append(li); }
    s.append(ul);
    body.append(s);
  }

  if (r.misconception) {
    const m = r.misconception, hid = section("A misconception in the lesson");
    hid.append(el("p", "quote", `“${m.text}”`));
    hid.append(el("p", "", m.status === "replaced" ? `Message ${m.changed_by} changed its mind. Now it thinks: “${m.now}”`
      : m.status === "doubted" ? `Message ${m.changed_by} made ${botName()} doubt this, but it never learned what to think instead.`
      : `${botName()} still believes this. Nothing in your lesson gave it a reason to stop.`));
    body.append(hid);
  }

  const qs = section("The exam, answer by answer");
  if (r.distinct_exams) qs.append(el("p", "small", "The two sittings used separately generated questions on the same topic."));
  r.questions.forEach((q, i) => {
    const d = el("details", "question"), sum = el("summary");
    const mark = questionMark(q);
    d.open = !mark.full;
    sum.append(el("span", "mark " + mark.kind, mark.label), el("span", "qtext", `${i + 1}. ${q.text}`));
    if (q.is_transfer) sum.append(el("span", "tag", "New situation"));
    const dl = el("dl");
    const add = (k, ...v) => { const dd = el("dd"); dd.append(...v); dl.append(el("dt", "", k), dd); };
    if (q.before.text) add("Earlier test question", q.before.text);
    add(q.before.text ? "Earlier answer" : "Before", `${q.before.answer}`);
    add("After", el("strong", "", q.after.answer));
    if (!mark.full) add("Correct answer", q.correct_answer);
    add("Belief behind it", ...(q.after.beliefs.length ? q.after.beliefs.map(belief) : [`Nothing ${botName()} was taught answers this.`]));
    if (q.after.note && q.after.beliefs.length) add("Note", q.after.note);
    const rubric = renderRubric(q);
    if (rubric) add("Mark scheme", rubric);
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
      const picture = drawings[l.id];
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
  appendLessonCheck(body);
  show("results");
  placeBrain();
}

// ---------- leaving and coming back ----------
function leave() {
  run++;
  stopClock();
  session = null;
  historySnapshot = null;
  busy = false;
  remember(null);
  for (const k of Object.keys(drawings)) delete drawings[k];
  showError();
  goHome();
}
async function closeLesson() {
  if (busy) return;
  if (!session?.brain_id) { leave(); return; }
  busy = true;
  showError();
  try {
    await api(`/brains/${encodeURIComponent(session.brain_id)}/close${profileQuery()}`, {});
    leave();
  } catch (e) { showError(e.message); }
  finally { busy = false; }
}
async function restoreSessionView() {
    const id = session.id;
    if (session.state === "results") {
      const result = await api(`/sessions/${id}/results`);
      if (session.practice_mode === "quick") showQuickResults(result); else showResults(result);
    }
    else if (session.state === "reflecting") showReflection();
    else if (session.state === "examining") {
      const stop = waiting(botName() + " is sitting the exam", ["The answers are being marked."]);
      try { await finishExam(); } finally { stop(); }
    } else if (session.teaching_started_at != null || session.messages.length) {
      openLesson(true);
      if (session.state === "error") showError(session.error, "Try the exam again", sitExam);
    } else await waitForLesson();
}
async function resume(restoreView = true) {
  let id = null;
  try { id = sessionStorage.getItem("gotit"); } catch { /* storage is optional */ }
  if (!id) return;
  try {
    acceptSession(await api("/sessions/" + id));
    if (session.state === "closed" || session.state === "archived") {
      if (restoreView) leave(); else { session = null; remember(null); }
      return;
    }
    if (restoreView) await restoreSessionView();
    else {
      $("active-lesson").hidden = false;
      $("active-lesson-topic").textContent = session.focus || session.topic;
    }
  } catch {
    if (restoreView) leave(); else { session = null; remember(null); }
  }
}

setupProfileData({ api, profileId });
setupProfileControls({
  api, botProfilePath, applyBotProfile,
  invalidateProfile: () => { profileFetchRun++; },
  getName: botName,
  canEdit: () => !busy,
  afterReset: () => { homeTopicsLoaded = false; ++homeTopicsRequest; topicGraphs.clear(); graphRequests.clear(); if (session) leave(); loadSavedBrains(); loadLeaderboard(); },
  afterRename: loadLeaderboard,
});
libraryUI = setupNotesLibrary({ api, profileId, openTopic, subjectName, levelName });
// Keep the home preview small and reuse it until the notebook changes.
let homeTopicsLoaded = false, homeTopicsRequest = 0;
async function refreshHomeTopics() {
  if (homeTopicsLoaded) return;
  const request = ++homeTopicsRequest;
  try {
    const data = await api(`/profiles/${encodeURIComponent(profileId)}/bot/library?limit=4`, undefined, "GET");
    if (request !== homeTopicsRequest) return;
    const list = $("home-topic-list");
    const rows = (data.topics || []).map((topic) => {
      const row = el("button", "home-topic-row"); row.type = "button";
      row.append(el("strong", "", topic.topic), el("span", "small", `${subjectName(topic.subject)} · ${levelName(topic.level)}`));
      row.addEventListener("click", () => openTopic(topic));
      return row;
    });
    list.replaceChildren(...(rows.length ? rows : [$("home-empty-topics").content.cloneNode(true)]));
    homeTopicsLoaded = true;
  } catch {
    if (request !== homeTopicsRequest) return;
    const retry = el("button", "link", "Try again"); retry.type = "button";
    retry.addEventListener("click", refreshHomeTopics);
    $("home-topic-list").replaceChildren(el("p", "small", "Saved topics could not be loaded."), retry);
  }
}
watchNotesUpdates(profileId, () => {
  homeTopicsLoaded = false; ++homeTopicsRequest;
  if (currentScreen === "start" && $("screen-start").dataset.path === "choose") refreshHomeTopics();
});
$("home-all-notes").addEventListener("click", () => navigateShell("notes"));
$("app-nav").querySelectorAll("[data-destination]").forEach((button) => {
  button.addEventListener("click", () => navigateShell(button.dataset.destination));
});
document.querySelector(".shell-disclosure").addEventListener("toggle", (event) => {
  if (event.currentTarget.open) showHeroBrain();
});

$("topic-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const topic = $("topic").value.trim();
  if (topic.length < 3) return showError("Type a topic to teach, or pick one below.");
  begin({ topic });
});
setupTopicSearch(api);
setupLearningPaths({ api, show, goHome, openTopic, openTools: openTopicTools, navigate: navigateShell });
const drawingConfirmation = setupDrawingConfirmation({ api, getSession: () => session, onError: failed,
  onSaved: () => announceNotesUpdated(profileId),
  onComplete: (next, pending, action) => {
    acceptSession(next);
    if (action === "confirm") {
      const teacher = session.messages.at(-2);
      if (teacher) drawings[teacher.id] = pending.image;
      $("caption").value = ""; pad.reset();
    } else {
      $("caption").value = pending.text || "";
      const image = new Image();
      image.onload = () => pad.show(image);
      image.src = pending.image;
      tab("draw");
    }
    drawLesson();
  } });
setupTeachingHelp({ api, getSession: () => session });
let linearCleanup = null, linearReturn = "learning-progress", linearNotesHash = "", linearNotesPrevious = "start";
function renderLinearWorking() {
  linearCleanup?.();
  linearCleanup = createLinearWorking($("linear-working-host"), $("linear-working-example").value);
}
function openLinearWorking() {
  linearReturn = currentScreen === "linear-working" ? linearReturn : currentScreen;
  linearNotesHash = notesActive ? location.hash : "";
  if (notesActive) linearNotesPrevious = notesPrevious;
  if (notesActive) {
    history.pushState(null, "", location.pathname + location.search);
    notesActive = false;
    lastRoute = null;
  }
  renderLinearWorking(); show("linear-working");
}
$("linear-working-example").addEventListener("change", renderLinearWorking);
$("linear-working-back").addEventListener("click", () => {
  if (linearNotesHash) {
    history.pushState(null, "", linearNotesHash);
    notesPrevious = linearNotesPrevious; syncNotesRoute(true);
  } else show(linearReturn);
});
window.addEventListener("linear-working", openLinearWorking);
window.addEventListener("teach-correction", (event) => {
  const selection = event.detail;
  if (busy || !selection?.topic) return;
  goHome();
  navigateShell("teach");
  for (const key of ["subject", "level"]) {
    if ([...$(key).options].some((option) => option.value === selection[key])) $(key).value = selection[key];
  }
  $("topic").value = String(selection.topic).slice(0, 80);
  $("topic").focus();
});
materialsUI = setupMaterials({ api, profileId, show, goHome, showError,
  openCheck: (item) => learnerCheck.open(item, () => show("materials")), getLesson: () => session && ({
  topic: session.curriculum?.topic || session.topic, subject: session.subject, level: session.level
}) });
learnerCheck = setupLearnerCheck({ api, profileId, show });
reviewUI = setupReview({ api, profileId, show, goHome, openTopic, subjectName, levelName,
  showExcerpts: (item, text) => materialsUI.excerpts($("review-excerpts"), item, text) });
progressUI = setupLearningProgress({ api, profileId, container: "learning-progress", subjectName, levelName,
  openTopic, openBelief, openOutcome: (topic) => openTopicTools(topic, "outcome"),
  openReview: (key) => reviewUI.openTopic(key, () => show("learning-progress"), "progress"),
  openPractice: (topic) => openTopicTools(topic, "practice") });
setupStudyPlan({ api, profileId, show, goHome, openTopic, subjectName, levelName,
  openBelief,
  openOutcome: (item) => { openTopicTools(item, "outcome"); focusOutcomeCheck(); },
  openReview: (key, onReturn) => reviewUI.openTopic(key, onReturn) });
setupPilotFeedback({ api, profileId, show, goHome });
setupPilotCheckout({ api, profileId });
trialUI = setupPilotTrial({ api, profileId });
$("leaderboard-level").addEventListener("change", loadLeaderboard);
$("begin").addEventListener("click", startTeaching);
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
$("reflection-form").addEventListener("submit", (e) => { e.preventDefault(); saveReflection(); });
$("skip-reflection").addEventListener("click", () => saveReflection(true));
$("quick-again").addEventListener("click", leave);
$("again").addEventListener("click", leave);
$("close-lesson").addEventListener("click", closeLesson);
$("history-back").addEventListener("click", leave);
$("home").addEventListener("click", goHome);
document.querySelector(".skip").addEventListener("click", (event) => {
  event.preventDefault();
  $("main").focus();
});
$("notes-back").addEventListener("click", () => {
  if (history.state?.notesNavigation) history.back();
  else { history.replaceState(null, "", shellHash("notes")); syncNotesRoute(); }
});
$("resume-lesson").addEventListener("click", async () => {
  if (busy || !session) return;
  navigateShell("teach");
  busy = true;
  try { await restoreSessionView(); }
  catch (e) { showError(e.message); }
  finally { busy = false; }
});
window.addEventListener("hashchange", () => syncNotesRoute());
window.addEventListener("popstate", () => syncNotesRoute());
api("/health").then((h) => {
  if (h.live) return;
  $("live-off").hidden = false;
  for (const n of $("topic-form").querySelectorAll('button[type="submit"]')) n.disabled = true;
}).catch(() => {});
const welcome = setupWelcome({
  create: async (name) => {
    const data = await api(botProfilePath(), { bot_name: name });
    profileReady = true;
    applyBotProfile(data);
    show("start");
    syncNotesRoute();
  },
  retry: () => initialise(),
});

async function initialise() {
  try {
    profileLoad = loadBotProfile();
    await profileLoad;
    if (!profileName) { welcome.ready(); show("welcome"); return; }
    show("start");
    syncNotesRoute();
    await resume(!location.hash);
  } catch (error) {
    console.error("Could not initialise the learner profile.", error);
    profileLoad = null;
    welcome.failed();
    show("welcome");
  }
}
initialise();
