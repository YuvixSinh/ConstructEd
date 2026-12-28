// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { Preferences, PreferencesInitializer } from "@/components/Preferences";

let stored: Map<string, string>;
beforeEach(() => {
  stored = new Map();
  const storage: Storage = {
    get length() {
      return stored.size;
    },
    clear: () => stored.clear(),
    getItem: (key) => stored.get(key) ?? null,
    key: (index) => [...stored.keys()][index] ?? null,
    removeItem: (key) => {
      stored.delete(key);
    },
    setItem: (key, value) => {
      stored.set(key, value);
    },
  };
  Object.defineProperty(window, "localStorage", { configurable: true, value: storage });
});
afterEach(() => {
  cleanup();
  window.localStorage.clear();
  delete document.documentElement.dataset.theme;
  delete document.documentElement.dataset.motion;
  delete document.documentElement.dataset.largeText;
  delete document.documentElement.dataset.contrast;
});

describe("accessibility preferences", () => {
  it("persists choices and restores them when the settings page remounts", () => {
    const page = render(<Preferences />);
    fireEvent.change(screen.getByLabelText("Color theme"), { target: { value: "dark" } });
    fireEvent.click(screen.getByLabelText("Larger text"));
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(document.documentElement.dataset.largeText).toBe("true");
    page.unmount();
    render(
      <>
        <PreferencesInitializer />
        <Preferences />
      </>,
    );
    expect((screen.getByLabelText("Color theme") as HTMLSelectElement).value).toBe("dark");
    expect((screen.getByLabelText("Larger text") as HTMLInputElement).checked).toBe(true);
  });

  it("resets stored choices and document preferences", () => {
    render(<Preferences />);
    fireEvent.change(screen.getByLabelText("Motion"), { target: { value: "reduced" } });
    fireEvent.click(screen.getByLabelText("Higher contrast"));
    fireEvent.click(screen.getByRole("button", { name: "Reset preferences" }));
    expect((screen.getByLabelText("Motion") as HTMLSelectElement).value).toBe("system");
    expect((screen.getByLabelText("Higher contrast") as HTMLInputElement).checked).toBe(false);
    expect(document.documentElement.dataset.motion).toBe("system");
    expect(JSON.parse(window.localStorage.getItem("teachback.preferences") || "{}").contrast).toBe(
      false,
    );
  });
});
