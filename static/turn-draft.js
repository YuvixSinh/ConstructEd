// Reuse an identifier when a teaching request is retried after a lost response.
export function createTurnDraft(makeId = () => crypto.randomUUID()) {
  let pending = null;
  return {
    idFor(sessionId, text, drawing = null) {
      if (!pending || pending.sessionId !== sessionId || pending.text !== text || pending.drawing !== drawing) {
        pending = { sessionId, text, drawing, id: makeId() };
      }
      return pending.id;
    },
    complete(id) {
      if (pending?.id === id) pending = null;
    },
  };
}

export function randomTurnId() {
  if (crypto.randomUUID) return crypto.randomUUID();
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  const hex = [...bytes].map((byte) => byte.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}
