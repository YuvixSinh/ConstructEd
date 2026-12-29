import test from "node:test";
import assert from "node:assert/strict";
import { localDay, setupStudyPlan } from "../static/study-plan.js";

class Element {
  constructor() { this.handlers = {}; this.children = []; this.options = [{ value: "15" }]; this.value = ""; }
  addEventListener(type, handler) { (this.handlers[type] ||= []).push(handler); }
  async fire(type) { await Promise.all((this.handlers[type] || []).map((handler) => handler({ preventDefault() {} }))); }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  setAttribute() {}
  add(option) { this.options.push(option); }
}

test("planner restores and submits the selected exam subject", async () => {
  const elements = new Map();
  const get = (id) => { if (!elements.has(id)) elements.set(id, new Element()); return elements.get(id); };
  const previous = globalThis.document;
  globalThis.document = { getElementById: get, createElement: () => new Element() };
  const calls = [];
  try {
    setupStudyPlan({ profileId: "test", show() {}, goHome() {}, openTopic() {}, openReview() {},
      subjectName: (s) => s, levelName: (s) => s,
      api: async (path, body, method) => {
        calls.push({ path, body, method });
        return { settings: body || { exam_date: "2030-01-10", daily_minutes: 15, subject: "history" }, days: [] };
      } });
    await get("plan-open").fire("click");
    assert.equal(get("plan-subject").value, "history");
    get("plan-subject").value = "maths";
    await get("plan-form").fire("submit");
    assert.deepEqual(calls[1].body, { exam_date: "2030-01-10", daily_minutes: 15, subject: "maths" });
    assert.equal(calls[1].method, "PUT");
    get("plan-subject").value = "";
    await get("plan-form").fire("submit");
    assert.equal(calls[2].body.subject, undefined);
    assert.match(localDay(new Date(2030, 0, 1), 1), /^2030-01-02$/);
  } finally { globalThis.document = previous; }
});
