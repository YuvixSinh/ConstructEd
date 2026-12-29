import test from "node:test";
import assert from "node:assert/strict";

test("notes updates notify only matching listeners and stop after disposal", async () => {
  const previous = { window: globalThis.window, BroadcastChannel: globalThis.BroadcastChannel,
    CustomEvent: globalThis.CustomEvent };
  let bus, sent;
  globalThis.window = new EventTarget();
  globalThis.CustomEvent = class extends Event {
    constructor(type, options) { super(type); this.detail = options.detail; }
  };
  globalThis.BroadcastChannel = class extends EventTarget {
    constructor() { super(); bus = this; }
    postMessage(value) { sent = value; }
  };
  try {
    const { announceNotesUpdated, watchNotesUpdates } = await import("../static/notes-updates.js");
    let calls = 0;
    const stop = watchNotesUpdates("learner-a", () => calls++);
    announceNotesUpdated("learner-b");
    assert.equal(calls, 0);
    announceNotesUpdated("learner-a");
    assert.equal(calls, 1);
    assert.deepEqual(sent, { profileId: "learner-a" });
    const remote = new Event("message"); remote.data = { profileId: "learner-a" }; bus.dispatchEvent(remote);
    assert.equal(calls, 2);
    stop(); bus.dispatchEvent(remote); announceNotesUpdated("learner-a");
    assert.equal(calls, 2);
  } finally {
    for (const [key, value] of Object.entries(previous)) {
      if (value === undefined) delete globalThis[key]; else globalThis[key] = value;
    }
  }
});
