"use client";
import { useSpeech } from "./useSpeech";
import { Icon } from "./Icon";

export type InputMode = "text" | "voice" | "hybrid";
type Props = {
  draft: string;
  onDraftChange: (text: string) => void;
  onSend: () => void;
  pending?: boolean;
  mode: InputMode;
  onModeChange: (mode: InputMode) => void;
  onHint: () => void;
  onSkip?: () => void;
};

export function Composer({
  draft,
  onDraftChange,
  onSend,
  pending = false,
  mode,
  onModeChange,
  onHint,
  onSkip,
}: Props) {
  const speech = useSpeech((text) => onDraftChange(`${draft} ${text}`.trim()));
  function switchMode(next: InputMode) {
    if (speech.recording) speech.stop();
    onModeChange(next);
  }
  return (
    <section className="composer" aria-label="Explanation composer">
      <div className="composer-top">
        <div className="mode-switch" role="group" aria-label="Input mode">
          {(["text", "voice", "hybrid"] as const).map((item) => (
            <button
              type="button"
              key={item}
              aria-pressed={mode === item}
              onClick={() => switchMode(item)}
              disabled={pending}
            >
              {item === "text" ? "Text" : item === "voice" ? "Voice" : "Hybrid"}
            </button>
          ))}
        </div>
        <button type="button" className="quiet-button" onClick={onHint} disabled={pending}>
          <Icon name="bulb" /> Hint
        </button>
      </div>
      {mode !== "text" && (
        <div className="speech-box">
          <p>
            {speech.supported
              ? "Use your microphone to add a transcript. Review it before sending."
              : "Speech capture is unavailable in this browser. You can type instead."}
          </p>
          {speech.supported && (
            <button
              type="button"
              className="secondary-button"
              disabled={pending}
              onClick={speech.recording ? speech.stop : speech.start}
            >
              <Icon name="mic" />
              {speech.recording ? "Stop recording" : "Start recording"}
            </button>
          )}
          {speech.interim && <p aria-live="polite">{speech.interim}</p>}
          {speech.error && (
            <p role="alert" className="error-text">
              {speech.error}
            </p>
          )}
        </div>
      )}
      <label htmlFor="explanation">Your explanation</label>
      <textarea
        id="explanation"
        rows={4}
        value={draft}
        maxLength={2000}
        readOnly={pending}
        aria-describedby="explanation-help"
        placeholder="Explain it in your own words…"
        onChange={(event) => onDraftChange(event.target.value)}
        onKeyDown={(event) => {
          if (
            event.key === "Enter" &&
            (event.ctrlKey || event.metaKey) &&
            !pending &&
            draft.trim()
          ) {
            event.preventDefault();
            onSend();
          }
        }}
      />
      <div className="composer-actions">
        <div>
          {onSkip && (
            <button className="quiet-button" type="button" disabled={pending} onClick={onSkip}>
              Skip question
            </button>
          )}
        </div>
        <button
          className="primary-button"
          type="button"
          disabled={pending || !draft.trim()}
          onClick={onSend}
        >
          {pending ? "Sending…" : "Send explanation"} <Icon name="arrow" />
        </button>
      </div>
      <small id="explanation-help" className="muted">
        Up to 2,000 characters. Ctrl / ⌘ + Enter to send.
      </small>
    </section>
  );
}
