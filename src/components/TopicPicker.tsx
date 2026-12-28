"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, errorMessage, rememberSession } from "./client";
import type { Mode, Session } from "@/lib/contracts";
import { Icon, type IconName } from "./Icon";
import { useRemote } from "./useRemote";

const modes: { value: Mode; title: string; icon: IconName; description: string }[] = [
  { value: "text", title: "Text", icon: "text", description: "Type and read at your own pace." },
  {
    value: "voice",
    title: "Voice",
    icon: "mic",
    description: "Speak, review the transcript, then send.",
  },
  {
    value: "hybrid",
    title: "Hybrid",
    icon: "volume",
    description: "Mix typing, speech and read-aloud.",
  },
];

export function TopicPicker() {
  const router = useRouter();
  const [mode, setMode] = useState<Mode>("text");
  const config = useRemote<{ liveAvailable: boolean }>("/api/config");
  const [choice, setChoice] = useState<"demo" | "live" | null>(null);
  const environment = choice || (config.data?.liveAvailable ? "live" : "demo");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  async function start() {
    setPending(true);
    setError("");
    try {
      const { session } = await api<{ session: Session }>("/api/sessions", "POST", {
        topicId: "photosynthesis",
        mode,
        environment,
      });
      rememberSession(session.id);
      router.push(`/learn/${session.id}`);
    } catch (e) {
      setError(errorMessage(e));
      setPending(false);
    }
  }
  return (
    <div className="page-wrap narrow-page">
      <span className="eyebrow">Set up your session</span>
      <h1>Choose your learning session</h1>
      <p className="page-intro">Start with Photosynthesis and choose how you want to explain it.</p>
      <section className="topic-feature panel">
        <span className="topic-icon">
          <Icon name="leaf" />
        </span>
        <div>
          <span className="eyebrow">Biology · Available topic</span>
          <h2>Photosynthesis</h2>
          <p>Explore how plants use light, water and carbon dioxide to make sugars.</p>
          <span className="meta-chip">
            <Icon name="clock" /> 10–15 minutes
          </span>
        </div>
      </section>
      <section className="form-section">
        <h2>How would you like to teach?</h2>
        <div className="mode-cards">
          {modes.map((item) => (
            <button
              type="button"
              className={`mode-card ${mode === item.value ? "selected" : ""}`}
              key={item.value}
              aria-pressed={mode === item.value}
              onClick={() => setMode(item.value)}
            >
              <Icon name={item.icon} />
              <strong>{item.title}</strong>
              <span>{item.description}</span>
            </button>
          ))}
        </div>
        {mode !== "text" && (
          <p className="notice">
            Your browser will ask for microphone permission when you start recording. You can always
            type instead.
          </p>
        )}
      </section>
      <section className="form-section">
        <h2>Conversation mode</h2>
        <label className="field-label">
          Session environment
          <select
            value={environment}
            onChange={(e) => setChoice(e.target.value as "demo" | "live")}
          >
            <option value="demo">Guided demo</option>
            <option value="live" disabled={!config.data?.liveAvailable}>
              Live AI
            </option>
          </select>
        </label>
        <p className="muted small">
          {environment === "live"
            ? "Your explanation text is sent to OpenAI to support the conversation. You can switch to the guided demo before starting."
            : "The guided demo uses curated responses. Live AI sends your explanation text to OpenAI."}
        </p>
        {!config.data?.liveAvailable && (
          <p className="muted small">
            {config.error
              ? "Live availability could not be checked."
              : config.data
                ? "Live AI is not configured for this website."
                : "Checking live availability…"}
          </p>
        )}
      </section>
      {error && (
        <p role="alert" className="error-text">
          {error}
        </p>
      )}
      <button
        type="button"
        className="primary-button"
        disabled={pending || (!config.data && !config.error)}
        onClick={start}
      >
        {pending ? "Starting…" : "Start session"} <Icon name="arrow" />
      </button>
    </div>
  );
}
