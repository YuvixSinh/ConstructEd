// A local, optional GCSE challenge. The proposed model is deliberately wrong.
const MASSES = [1, 4, 6, 8];
const STORAGE_VERSION = "forces-v1";
const normalize = (value) => String(value || "").toLowerCase().match(/[a-z0-9]+/g)?.join(" ") || "";
const TOPICS = new Set(["forces and motion", "newton s laws", "newtons laws", "newton laws",
  "forces and acceleration", "f ma"]);

export function supportsPhysicsChallenge(selection = {}) {
  return selection.subject === "physics" && selection.level === "standard" && TOPICS.has(normalize(selection.topic));
}

export function forcePredictions(mass) {
  if (!MASSES.includes(mass)) throw new RangeError("Choose a supported mass.");
  // Fixed resultant force 12 N. The proposed rule a = 3m agrees at the 2 kg baseline.
  return { correct: 12 / mass, proposed: 3 * mass };
}

export function checkPredictions(mass, correct, proposed) {
  const expected = forcePredictions(mass);
  if ([correct, proposed].some((value) => typeof value !== "number" || !Number.isFinite(value) || value < 0 || value > 1000)) {
    throw new RangeError("Enter two non-negative numbers.");
  }
  return { correct, proposed, correctMatch: Math.abs(correct - expected.correct) <= .01,
    proposedMatch: Math.abs(proposed - expected.proposed) <= .01 };
}

// Retain the first response when a learner retries after seeing the explanation.
export function recordPrediction(records, mass, answer) {
  if (!MASSES.includes(mass)) throw new RangeError("Choose a supported mass.");
  const prior = records[mass];
  return { ...records, [mass]: prior ? { first: prior.first, assisted: answer } : { first: answer } };
}

export function createPhysicsChallenge({ selection, profileId = "", storage } = {}) {
  if (!supportsPhysicsChallenge(selection)) return null;
  const make = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  const section = make("section", undefined, "revision-section physics-challenge");
  section.append(make("h2", "Force model challenge"),
    make("p", "Compare two rules using one change to a simple scenario. This optional exercise runs in your browser.", "small"));
  const details = make("details");
  details.append(make("summary", "Open the challenge"));
  section.append(details);
  const intro = make("p", "A trolley has a constant resultant force of 12 N. At 2 kg, its acceleration is 6 m/s². Rule A uses a = 12 ÷ mass. Rule B proposes a = 3 × mass. Change only the mass and predict both results before revealing the comparison.");
  const form = make("form");
  const massLabel = make("label", "New mass (kg)");
  const mass = make("select");
  mass.required = true;
  const placeholder = make("option", "Choose a mass");
  placeholder.value = ""; placeholder.disabled = true; placeholder.selected = true; mass.append(placeholder);
  for (const value of MASSES) {
    const option = make("option", String(value)); option.value = String(value); mass.append(option);
  }
  massLabel.append(mass);
  const inputs = [], fields = [];
  for (const label of ["Rule A prediction (m/s²)", "Rule B prediction (m/s²)"]) {
    const field = make("label", label);
    const input = make("input");
    input.type = "number"; input.min = "0"; input.max = "1000"; input.step = "any"; input.required = true;
    field.append(input); inputs.push(input); fields.push(field);
  }
  const submit = make("button", "Reveal comparison", "primary"); submit.type = "submit";
  form.append(massLabel);
  form.append(...fields);
  form.append(submit);
  const result = make("div", undefined, "physics-challenge-result");
  result.setAttribute("role", "status");
  details.append(intro, form, result);
  const key = `get-it:${STORAGE_VERSION}:${profileId}`;
  let store = storage;
  if (store === undefined) {
    try { store = window.sessionStorage; } catch { store = null; }
  }
  let records = {};
  try {
    const saved = JSON.parse(store?.getItem(key) || "{}");
    if (saved && typeof saved === "object" && !Array.isArray(saved)) records = saved;
  } catch { /* The activity also works without browser storage. */ }

  function show() {
    const value = Number(mass.value), record = records[value];
    result.replaceChildren();
    inputs.forEach((input) => { input.value = ""; });
    submit.textContent = record?.first ? "Submit assisted retry" : "Reveal comparison";
    if (!mass.value) return;
    if (!record?.first) return;
    const predictions = forcePredictions(value);
    const latest = record.assisted || record.first;
    result.append(make("p", `First prediction · A: ${record.first.correct}, B: ${record.first.proposed} m/s².`),
      make("p", `First prediction matches · A: ${record.first.correctMatch ? "yes" : "no"}, B: ${record.first.proposedMatch ? "yes" : "no"}.`),
      make("p", `Rule A gives ${predictions.correct} m/s². Rule B gives ${predictions.proposed} m/s².`),
      make("p", "The resultant force stays at 12 N. From F = ma, increasing mass reduces acceleration. Rule B increases acceleration with mass, so it fails this counterexample."));
    if (record.assisted) result.append(make("p", `Assisted retry · A: ${latest.correct}, B: ${latest.proposed} m/s². The first prediction is unchanged.`));
  }
  mass.addEventListener("change", show);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (inputs.some((input) => !input.value.trim())) return;
    const value = Number(mass.value);
    let answer;
    try { answer = checkPredictions(value, ...inputs.map((input) => Number(input.value))); }
    catch { result.replaceChildren(make("p", "Enter two non-negative numbers.")); return; }
    records = recordPrediction(records, value, answer);
    try { store?.setItem(key, JSON.stringify(records)); } catch { /* Browser storage is optional. */ }
    show();
  });
  show();
  return section;
}
