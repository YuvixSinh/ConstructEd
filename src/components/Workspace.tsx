"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { Mode, Session, Turn } from "@/lib/contracts";
import {
  api,
  ClientError,
  errorMessage,
  getSession,
  readDraft,
  rememberSession,
  saveDraft,
} from "./client";
import { Composer } from "./Composer";
import { RecordPanel } from "./RecordPanel";
import { Icon } from "./Icon";
import { readPreferences } from "./Preferences";

export function Workspace({ sessionId }: { sessionId: string }) {
  const [session, setSession] = useState<Session | null>(null);
  const [error, setError] = useState("");
  async function load() {
    try {
      const next = await getSession(sessionId);
      setError("");
      setSession(next);
      rememberSession(sessionId);
    } catch (e) {
      setError(errorMessage(e));
    }
  }
  useEffect(() => {
    let active = true;
    getSession(sessionId)
      .then((next) => {
        if (active) {
          setError("");
          setSession(next);
          rememberSession(sessionId);
        }
      })
      .catch((e) => {
        if (active) setError(errorMessage(e));
      });
    return () => {
      active = false;
    };
  }, [sessionId]);
  if (!session)
    return (
      <div className="page-wrap narrow-page">
        {error ? (
          <div className="empty-state panel">
            <h1>Session unavailable</h1>
            <p role="alert">{error}</p>
            <button className="secondary-button" onClick={load}>
              Try again
            </button>{" "}
            <Link href="/sessions">My sessions</Link>
          </div>
        ) : (
          <p role="status">Loading your workspace…</p>
        )}
      </div>
    );
  return (
    <WorkspaceContent key={session.id} session={session} setSession={setSession} reload={load} />
  );
}

function WorkspaceContent({
  session,
  setSession,
  reload,
}: {
  session: Session;
  setSession: (session: Session) => void;
  reload: () => Promise<void>;
}) {
  const [draft, setDraft] = useState(() => readDraft(session.id));
  const [mode, setMode] = useState<Mode>(session.mode);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [stale, setStale] = useState(false);
  const [goal, setGoal] = useState<string | undefined>(() => {
    const selected =
      typeof window !== "undefined"
        ? new URLSearchParams(window.location.search).get("goal")
        : null;
    return selected && /^[CE]\d{2}$/.test(selected) ? selected : undefined;
  });
  const [mobileTab, setMobileTab] = useState<"conversation" | "record" | "progress">(
    "conversation",
  );
  const request = useRef<{ signature: string; id: string } | null>(null);
  const tail = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (window.location.hash.startsWith("#turn-")) {
      requestAnimationFrame(() =>
        document.getElementById(window.location.hash.slice(1))?.scrollIntoView(),
      );
    }
  }, []);

  function editDraft(text: string) {
    setDraft(text);
    saveDraft(session.id, text);
  }
  async function send(action?: "hint" | "skip") {
    if (pending || (!action && !draft.trim())) return;
    const text = action ? "" : draft.trim();
    const signature = JSON.stringify([text, action, goal]);
    if (request.current?.signature !== signature)
      request.current = { signature, id: crypto.randomUUID() };
    setPending(true);
    setError("");
    setStale(false);
    try {
      const result = await api<{ session: Session }>(`/api/sessions/${session.id}/turns`, "POST", {
        clientTurnId: request.current.id,
        expectedRevision: session.revision,
        text,
        goalId: goal,
        action,
      });
      setSession(result.session);
      if (!action) {
        editDraft("");
        setGoal(undefined);
      }
      request.current = null;
      if (readPreferences().readAloud && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(new SpeechSynthesisUtterance(result.session.question.text));
      }
      requestAnimationFrame(() =>
        tail.current?.scrollIntoView?.({ block: "nearest", behavior: "auto" }),
      );
    } catch (e) {
      setError(errorMessage(e));
      setStale(e instanceof ClientError && e.code === "STALE_REVISION");
    } finally {
      setPending(false);
    }
  }
  function teachNext(id: string) {
    setGoal(id);
    setMobileTab("conversation");
    requestAnimationFrame(() => document.getElementById("explanation")?.focus());
  }
  return (
    <div className="page-wrap workspace-page">
      <div className="workspace-heading">
        <div>
          <span className="eyebrow">
            Teaching workspace · {session.environment === "demo" ? "Guided demo" : "Live AI"}
          </span>
          <h1>Photosynthesis</h1>
        </div>
        <div className="workspace-actions">
          <Link className="secondary-button" href="/sessions">
            <Icon name="pause" /> Pause
          </Link>
          <Link className="primary-button" href={`/session/${session.id}/summary`}>
            End session <Icon name="arrow" />
          </Link>
        </div>
      </div>
      <div className="mobile-tabs" role="group" aria-label="Workspace sections">
        {(["conversation", "record", "progress"] as const).map((tab) => (
          <button
            key={tab}
            type="button"
            aria-pressed={mobileTab === tab}
            onClick={() => setMobileTab(tab)}
          >
            {tab === "record"
              ? "Learning record"
              : tab === "progress"
                ? "Progress"
                : "Conversation"}
          </button>
        ))}
      </div>
      <div className="workspace-grid">
        <section
          className={`conversation-panel panel ${mobileTab === "conversation" ? "" : "mobile-hidden"}`}
        >
          <div className="panel-heading">
            <div>
              <span className="eyebrow">Your partner</span>
              <h2>Conversation</h2>
            </div>
            <span className="status-pill demonstrated">Saved</span>
          </div>
          <div
            className="conversation-list"
            role="log"
            aria-label="Conversation history"
            aria-relevant="additions"
          >
            {session.turns.map((turn) => (
              <Message key={turn.id} turn={turn} />
            ))}
            <div ref={tail} />
          </div>
          {goal && (
            <p className="notice">
              Teaching next: {goal}{" "}
              <button className="quiet-button" onClick={() => setGoal(undefined)}>
                Clear
              </button>
            </p>
          )}
          {session.phase === "complete" && !goal ? (
            <div className="notice">
              <strong>Teaching complete</strong>
              <p>Review your report or select an idea to reteach.</p>
              <Link className="primary-button" href={`/session/${session.id}/summary`}>
                View report
              </Link>
            </div>
          ) : (
            <Composer
              draft={draft}
              onDraftChange={editDraft}
              onSend={() => void send()}
              pending={pending}
              mode={mode}
              onModeChange={setMode}
              onHint={() => void send("hint")}
              onSkip={() => void send("skip")}
            />
          )}
          {error && (
            <div role="alert" className="notice error-text">
              <p>{error}</p>
              {stale ? (
                <button
                  className="secondary-button"
                  onClick={() => {
                    setError("");
                    setStale(false);
                    void reload();
                  }}
                >
                  Refresh session
                </button>
              ) : (
                <button className="secondary-button" onClick={() => void send()}>
                  Retry explanation
                </button>
              )}
            </div>
          )}
        </section>
        <div className={mobileTab === "record" ? "" : "mobile-record-hidden"}>
          <RecordPanel
            evidence={session.evidence}
            events={session.events}
            sessionId={session.id}
            onTeachNext={teachNext}
          />
        </div>
        {mobileTab === "progress" && (
          <section className="mobile-progress panel">
            <span className="eyebrow">Session progress</span>
            <h2>{session.phase}</h2>
            <p>
              {session.evidence.filter((e) => e.state === "demonstrated").length} demonstrated ideas
              and links.
            </p>
            <Link className="secondary-button" href={`/session/${session.id}/summary`}>
              View report
            </Link>
          </section>
        )}
      </div>
    </div>
  );
}

function Message({ turn }: { turn: Turn }) {
  function speak() {
    if (!("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(new SpeechSynthesisUtterance(turn.text));
  }
  return (
    <article id={`turn-${turn.id}`} className={`message ${turn.speaker}`}>
      <span className="message-label">{turn.speaker === "partner" ? "AI beginner" : "You"}</span>
      <p>{turn.text}</p>
      {turn.speaker === "partner" && (
        <button type="button" className="quiet-button small" onClick={speak}>
          <Icon name="volume" /> Read aloud
        </button>
      )}
    </article>
  );
}
