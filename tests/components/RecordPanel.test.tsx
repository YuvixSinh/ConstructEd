// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { RecordPanel } from "@/components/RecordPanel";
import { photosynthesis } from "@/data/photosynthesis";

afterEach(cleanup);

describe("RecordPanel", () => {
  it("keeps keyboard focus in evidence details and restores it on Escape", async () => {
    const concept = photosynthesis.concepts[0];
    render(
      <RecordPanel
        evidence={[
          {
            id: "e1",
            elementId: concept.id,
            state: "demonstrated",
            turnId: "t1",
            excerpt: "Plants make sugars.",
          },
        ]}
        sessionId="s1"
      />,
    );
    const opener = screen.getByRole("button", {
      name: new RegExp(concept.label + ".*Demonstrated", "i"),
    });
    fireEvent.click(opener);
    const dialog = screen.getByRole("dialog", { name: "Evidence details" });
    const close = screen.getByRole("button", { name: "Close evidence" });
    const last = screen.getByRole("link", { name: "View source turn" });
    expect(document.activeElement).toBe(close);
    fireEvent.keyDown(close, { key: "Tab", shiftKey: true });
    expect(document.activeElement).toBe(last);
    fireEvent.keyDown(last, { key: "Tab" });
    expect(document.activeElement).toBe(close);
    fireEvent.keyDown(dialog, { key: "Escape" });
    expect(screen.queryByRole("dialog")).toBeNull();
    await waitFor(() => expect(document.activeElement).toBe(opener));
  });

  it("opens exact source evidence and shows unexplored goals without inventing evidence", () => {
    const [first, second] = photosynthesis.concepts;
    render(
      <RecordPanel
        evidence={[
          {
            id: "e1",
            elementId: first.id,
            state: "demonstrated",
            turnId: "t1",
            excerpt: "Plants make sugars.",
          },
        ]}
        sessionId="s1"
      />,
    );
    fireEvent.click(
      screen.getByRole("button", { name: new RegExp(first.label + ".*Demonstrated", "i") }),
    );
    expect(screen.getByText("Plants make sugars.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Close evidence/i }));
    fireEvent.click(
      screen.getByRole("button", { name: new RegExp(second.label + ".*Unexplored", "i") }),
    );
    expect(screen.getByText(/No evidence yet/i)).toBeTruthy();
  });

  it("switches views", () => {
    render(<RecordPanel evidence={[]} sessionId="s1" />);
    fireEvent.click(screen.getByRole("button", { name: "Tree" }));
    expect(screen.getByText("Learning Tree")).toBeTruthy();
  });
});
