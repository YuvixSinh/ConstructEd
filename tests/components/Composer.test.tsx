// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Composer } from "@/components/Composer";

afterEach(cleanup);

describe("Composer", () => {
  it("labels the mode controls and enforces the turn length limit", () => {
    render(
      <Composer
        draft=""
        onDraftChange={vi.fn()}
        onSend={vi.fn()}
        mode="text"
        onModeChange={vi.fn()}
        onHint={vi.fn()}
      />,
    );
    expect(screen.getByRole("group", { name: "Input mode" })).toBeTruthy();
    expect((screen.getByLabelText("Your explanation") as HTMLTextAreaElement).maxLength).toBe(2000);
  });

  it("keeps typing available when browser speech is unsupported", () => {
    render(
      <Composer
        draft=""
        onDraftChange={vi.fn()}
        onSend={vi.fn()}
        mode="voice"
        onModeChange={vi.fn()}
        onHint={vi.fn()}
      />,
    );
    expect(screen.getByText(/speech capture is unavailable in this browser/i)).toBeTruthy();
    expect((screen.getByLabelText("Your explanation") as HTMLTextAreaElement).disabled).toBe(false);
    expect(screen.queryByRole("button", { name: "Start recording" })).toBeNull();
  });

  it("keeps the draft visible while a send is pending", () => {
    const onSend = vi.fn();
    render(
      <Composer
        draft="Light provides energy"
        onDraftChange={vi.fn()}
        onSend={onSend}
        pending
        mode="text"
        onModeChange={vi.fn()}
        onHint={vi.fn()}
      />,
    );
    expect((screen.getByLabelText("Your explanation") as HTMLTextAreaElement).value).toBe(
      "Light provides energy",
    );
    expect((screen.getByRole("button", { name: "Sending…" }) as HTMLButtonElement).disabled).toBe(
      true,
    );
    expect(onSend).not.toHaveBeenCalled();
  });

  it("submits with the keyboard shortcut and allows hints", () => {
    const onSend = vi.fn();
    const onHint = vi.fn();
    render(
      <Composer
        draft="Light"
        onDraftChange={vi.fn()}
        onSend={onSend}
        mode="text"
        onModeChange={vi.fn()}
        onHint={onHint}
      />,
    );
    fireEvent.keyDown(screen.getByLabelText("Your explanation"), { key: "Enter", ctrlKey: true });
    fireEvent.click(screen.getByRole("button", { name: "Hint" }));
    expect(onSend).toHaveBeenCalledOnce();
    expect(onHint).toHaveBeenCalledOnce();
  });
});
