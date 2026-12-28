"use client";
import { useEffect, useSyncExternalStore } from "react";

type Preferences = {
  theme: "system" | "light" | "dark";
  motion: "system" | "reduced";
  largeText: boolean;
  contrast: boolean;
  readAloud: boolean;
};
const defaults: Preferences = {
  theme: "system",
  motion: "system",
  largeText: false,
  contrast: false,
  readAloud: false,
};
const key = "teachback.preferences";
function snapshot() {
  try {
    return window.localStorage.getItem(key) || "";
  } catch {
    return "";
  }
}
function subscribe(callback: () => void) {
  window.addEventListener("storage", callback);
  window.addEventListener("teachback-preferences", callback);
  return () => {
    window.removeEventListener("storage", callback);
    window.removeEventListener("teachback-preferences", callback);
  };
}
export function readPreferences(): Preferences {
  try {
    return { ...defaults, ...JSON.parse(window.localStorage.getItem(key) || "{}") };
  } catch {
    return defaults;
  }
}
function applyPreferences(p: Preferences) {
  const root = document.documentElement;
  root.dataset.theme = p.theme;
  root.dataset.motion = p.motion;
  root.dataset.largeText = String(p.largeText);
  root.dataset.contrast = String(p.contrast);
}
export function PreferencesInitializer() {
  useEffect(() => {
    applyPreferences(readPreferences());
  }, []);
  return null;
}
export function Preferences() {
  const stored = useSyncExternalStore(subscribe, snapshot, () => "");
  let prefs = defaults;
  try {
    if (stored) prefs = { ...defaults, ...JSON.parse(stored) };
  } catch {
    /* use defaults */
  }
  function update(next: Preferences) {
    applyPreferences(next);
    try {
      window.localStorage.setItem(key, JSON.stringify(next));
    } catch {
      /* current page still uses the choice */
    }
    window.dispatchEvent(new Event("teachback-preferences"));
  }
  return (
    <div className="settings-form panel">
      <h2>Display and speech</h2>
      <label>
        Color theme
        <select
          value={prefs.theme}
          onChange={(e) => update({ ...prefs, theme: e.target.value as Preferences["theme"] })}
        >
          <option value="system">Follow browser</option>
          <option value="light">Light</option>
          <option value="dark">Dark</option>
        </select>
      </label>
      <label>
        Motion
        <select
          value={prefs.motion}
          onChange={(e) => update({ ...prefs, motion: e.target.value as Preferences["motion"] })}
        >
          <option value="system">Follow browser</option>
          <option value="reduced">Reduced motion</option>
        </select>
      </label>
      {(
        [
          ["largeText", "Larger text"],
          ["contrast", "Higher contrast"],
          ["readAloud", "Enable read-aloud controls"],
        ] as const
      ).map(([field, label]) => (
        <label className="check-label" key={field}>
          <input
            type="checkbox"
            checked={prefs[field]}
            onChange={(e) => update({ ...prefs, [field]: e.target.checked })}
          />
          {label}
        </label>
      ))}
      <button className="secondary-button" type="button" onClick={() => update(defaults)}>
        Reset preferences
      </button>
    </div>
  );
}
