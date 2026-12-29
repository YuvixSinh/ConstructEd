// Exact local checks for typed GCSE linear equations in one real variable.
const zero = [0n, 1n];
const one = [1n, 1n];
function gcd(a, b) {
  a = a < 0n ? -a : a;
  b = b < 0n ? -b : b;
  while (b) [a, b] = [b, a % b];
  return a || 1n;
}
function rational(n, d = 1n) {
  if (!d) throw new Error("Zero denominator");
  if (d < 0n) { n = -n; d = -d; }
  const g = gcd(n, d);
  return [n / g, d / g];
}
const add = (a, b) => rational(a[0] * b[1] + b[0] * a[1], a[1] * b[1]);
const neg = a => [-a[0], a[1]];
const mul = (a, b) => rational(a[0] * b[0], a[1] * b[1]);
const div = (a, b) => rational(a[0] * b[1], a[1] * b[0]);
const isZero = a => a[0] === 0n;
const equal = (a, b) => a[0] === b[0] && a[1] === b[1];
const format = a => a[1] === 1n ? String(a[0]) : String(a[0]) + "/" + String(a[1]);

function number(value) {
  const parts = value.split(".");
  const digits = parts.join("");
  if (!digits || digits.length > 12) throw new Error("Unsupported number");
  return rational(BigInt(digits), 10n ** BigInt((parts[1] || "").length));
}
// A linear expression is [coefficient of x, constant].
const plus = (a, b) => [add(a[0], b[0]), add(a[1], b[1])];
const minus = a => [neg(a[0]), neg(a[1])];
function product(a, b) {
  if (!isZero(a[0]) && !isZero(b[0])) throw new Error("Nonlinear expression");
  return [add(mul(a[0], b[1]), mul(a[1], b[0])), mul(a[1], b[1])];
}
function quotient(a, b) {
  if (!isZero(b[0])) throw new Error("Variable denominator");
  return [div(a[0], b[1]), div(a[1], b[1])];
}

function parseExpression(tokens) {
  let pos = 0;
  const peek = () => tokens[pos];
  function atom() {
    const token = tokens[pos++];
    if (token === "x") return [one, zero];
    if (token === "(") {
      const value = sum();
      if (tokens[pos++] !== ")") throw new Error("Missing bracket");
      return value;
    }
    if (token && /^(?:\d+(?:\.\d*)?|\.\d+)$/.test(token)) return [zero, number(token)];
    throw new Error("Expected expression");
  }
  function unary() {
    if (peek() === "+") { pos++; return unary(); }
    if (peek() === "-") { pos++; return minus(unary()); }
    return atom();
  }
  function term() {
    let value = unary();
    while (true) {
      const next = peek();
      if (next === "*" || next === "/") {
        pos++;
        const right = unary();
        value = next === "*" ? product(value, right) : quotient(value, right);
        // A slash followed by implicit multiplication is ambiguous, e.g.
        // 1/2x can mean (1/2)x or 1/(2x). Require explicit grouping.
        if (next === "/" && (peek() === "x" || peek() === "(")) {
          throw new Error("Ambiguous division");
        }
      } else if (next === "x" || next === "(") {
        value = product(value, unary());
      } else break;
    }
    return value;
  }
  function sum() {
    let value = term();
    while (peek() === "+" || peek() === "-") {
      const sign = tokens[pos++];
      const right = term();
      value = plus(value, sign === "+" ? right : minus(right));
    }
    return value;
  }
  const value = sum();
  if (pos !== tokens.length) throw new Error("Unexpected expression");
  return value;
}

function solution(equation) {
  if (typeof equation !== "string" || equation.length > 180) throw new Error("Unsupported equation");
  const normalized = equation.replace(/[−–]/g, "-").replace(/[×·]/g, "*").replace(/÷/g, "/").toLowerCase();
  const sides = normalized.split("=");
  if (sides.length !== 2) throw new Error("Use one equals sign");
  function tokens(side) {
    const result = [];
    const re = /\s+|(?:\d+(?:\.\d*)?|\.\d+)|[x()+*/-]/gy;
    let match, end = 0;
    while ((match = re.exec(side)) !== null) {
      end = re.lastIndex;
      if (!/^\s+$/.test(match[0])) result.push(match[0]);
    }
    if (end !== side.length || !result.length) throw new Error("Unsupported notation");
    return result;
  }
  const [a, b] = plus(parseExpression(tokens(sides[0])), minus(parseExpression(tokens(sides[1]))));
  if (isZero(a)) return { kind: isZero(b) ? "all" : "none" };
  return { kind: "one", value: div(neg(b), a) };
}

// Return uncertain whenever the notation or transformation is outside the supported subset.
export function checkLinearStep(previous, current) {
  try {
    const a = solution(previous), b = solution(current);
    const same = a.kind === b.kind && (a.kind !== "one" || equal(a.value, b.value));
    return { status: same ? "valid" : "questionable" };
  } catch {
    return { status: "uncertain" };
  }
}

function explanation(previous, current, status) {
  try {
    const a = solution(previous), b = solution(current);
    function describe(s) {
      return s.kind === "one" ? "x = " + format(s.value)
        : s.kind === "all" ? "every real number" : "no solution";
    }
    return "The previous line gives " + describe(a) + ". This line gives " + describe(b) +
      ". Equivalent equations must have the same solution set.";
  } catch {
    return "This notation is outside the supported linear-equation checks. Rewrite the step using x, numbers, brackets and basic operations, or ask a teacher to review it.";
  }
}

export function checkLinearLines(initial, lines) {
  let previous = initial, first = -1;
  const results = lines.map((line, index) => {
    const result = checkLinearStep(previous, line);
    if (first < 0 && result.status !== "valid") first = index;
    previous = line;
    return result;
  });
  return { results, first };
}

export function createLinearWorking(container, initialEquation = "3x + 5 = 17") {
  const root = document.createElement("section");
  root.className = "linear-working";
  function node(tag, text, cls) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }
  function button(label, action) {
    const el = node("button", label, "secondary");
    el.type = "button";
    el.addEventListener("click", action);
    return el;
  }
  root.append(node("h3", "Check your working"),
    node("p", "Enter one equivalent equation per line. Use x, numbers, +, −, ×, ÷ and brackets.", "small"),
    node("p", "Starting equation: " + initialEquation, "linear-working-start"));
  const list = node("div", undefined, "linear-working-lines");
  const feedback = node("div", undefined, "linear-working-feedback");
  feedback.setAttribute("aria-live", "polite");
  const rows = [];
  function clearFeedback() {
    feedback.replaceChildren();
    for (const row of rows) {
      row.result.textContent = "";
      row.input.removeAttribute("aria-invalid");
    }
  }
  function renumber() {
    rows.forEach((row, i) => {
      row.label.textContent = "Line " + (i + 1);
      row.remove.setAttribute("aria-label", "Remove line " + (i + 1));
    });
  }
  function addLine(focus = true) {
    clearFeedback();
    const wrap = node("div", undefined, "linear-working-line");
    const label = node("label");
    const labelText = node("span");
    const input = node("input");
    input.type = "text";
    input.maxLength = 180;
    input.autocomplete = "off";
    input.placeholder = "e.g. 3x = 12";
    label.append(labelText, input);
    const result = node("span", undefined, "linear-working-result");
    const remove = button("Remove", () => {
      if (rows.length === 1) { input.value = ""; clearFeedback(); input.focus(); return; }
      const index = rows.indexOf(row);
      rows.splice(index, 1);
      wrap.remove(); renumber(); clearFeedback();
      rows[Math.min(index, rows.length - 1)].input.focus();
    });
    const row = { wrap, label: labelText, input, result, remove };
    input.addEventListener("input", clearFeedback);
    wrap.append(label, remove, result);
    rows.push(row); list.append(wrap); renumber();
    if (focus) input.focus();
  }
  function run() {
    clearFeedback();
    const lines = rows.map(row => row.input.value.trim());
    if (lines.some(line => !line)) {
      feedback.append(node("p", "Enter an equation in each line, or remove empty lines."));
      rows[lines.findIndex(line => !line)].input.focus();
      return;
    }
    const checked = checkLinearLines(initialEquation, lines);
    checked.results.forEach((result, i) => {
      const label = result.status === "valid" ? (checked.first >= 0 && i > checked.first
        ? "Equivalent to the previous line. Review the earlier step first." : "Equivalent to the previous line.")
        : result.status === "questionable" ? "Questionable step." : "Uncertain step.";
      rows[i].result.textContent = label;
      if (result.status === "questionable") rows[i].input.setAttribute("aria-invalid", "true");
    });
    if (checked.first < 0) {
      feedback.append(node("p", "All entered lines are equivalent. Check whether you have isolated x."));
      return;
    }
    const i = checked.first;
    const status = checked.results[i].status;
    const previous = i ? lines[i - 1] : initialEquation;
    feedback.append(node("p", "First " + (status === "uncertain" ? "uncertain" : "questionable") + " step: line " + (i + 1) + "."));
    const hint = button("Show a question hint", () => {
      hint.hidden = true;
      feedback.append(node("p", status === "uncertain"
        ? "Can you rewrite this line with a single equals sign and only linear terms in x?"
        : "What operation did you apply to both sides of the previous equation? Would it preserve the same solution?"));
      const detail = button("Explain this step", () => {
        detail.hidden = true;
        feedback.append(node("p", explanation(previous, lines[i], status)));
      });
      feedback.append(detail);
      detail.focus();
    });
    feedback.append(hint);
  }
  const actions = node("div", undefined, "linear-working-actions");
  actions.append(button("Add a line", () => addLine()), button("Check steps", run));
  root.append(list, actions, feedback);
  container.append(root);
  addLine(false);
  return () => root.remove();
}
