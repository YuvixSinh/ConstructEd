// Notify open notes pages after a teaching turn has been saved. No lesson text is sent.
let channel;
const eventName = "getit-notes-updated";

function updatesChannel() {
  if (channel === undefined) {
    try { channel = typeof BroadcastChannel === "function" ? new BroadcastChannel(eventName) : null; }
    catch { channel = null; }
  }
  return channel;
}

export function announceNotesUpdated(profileId) {
  if (!profileId) return;
  window.dispatchEvent(new CustomEvent(eventName, { detail: profileId }));
  try { updatesChannel()?.postMessage({ profileId }); } catch { /* Teaching still succeeds if a tab cannot be notified. */ }
}

export function watchNotesUpdates(profileId, update) {
  if (typeof window === "undefined") return () => {};
  const local = (event) => { if (event.detail === profileId) update(); };
  const remote = (event) => { if (event.data?.profileId === profileId) update(); };
  const bus = updatesChannel();
  window.addEventListener(eventName, local);
  bus?.addEventListener("message", remote);
  return () => {
    window.removeEventListener(eventName, local);
    bus?.removeEventListener("message", remote);
  };
}
