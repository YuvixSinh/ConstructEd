// Main workspace locations. Topic and study-tool links keep their existing URLs.
export const DESTINATIONS = Object.freeze(["home", "teach", "learn", "notes", "progress", "settings"]);

export function shellHash(destination) {
  if (!DESTINATIONS.includes(destination)) throw new Error("Unknown workspace destination");
  return `#/${destination}`;
}

export function parseShellHash(hash) {
  if (!hash) return "home";
  const destination = hash.startsWith("#/") ? hash.slice(2) : "";
  return DESTINATIONS.includes(destination) ? destination : null;
}

export function screenDestination(screen, homePath = "choose", tool = null) {
  if (screen === "start") return homePath === "teach" ? "teach" : "home";
  if (["meet", "teach", "reflect", "quick-results", "results"].includes(screen)) return "teach";
  if (screen === "learn") return "learn";
  if (screen === "library") return "notes";
  if (screen === "notes") return tool ? (tool === "belief" ? "progress" : "learn") : "notes";
  if (screen === "linear-working") return "learn";
  if (["learning-progress", "study-plan", "review"].includes(screen)) return "progress";
  if (["settings", "pilot-feedback"].includes(screen)) return "settings";
  return null;
}
