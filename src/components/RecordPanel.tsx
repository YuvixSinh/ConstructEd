"use client";
import { useRef, useState, useSyncExternalStore, type KeyboardEvent } from "react";
import { photosynthesis } from "@/data/photosynthesis";
import type { Evidence, VisualEvent } from "@/lib/contracts";
import { Icon } from "./Icon";
import { BrainDiagram, TreeDiagram } from "./RecordDiagrams";

type View = "Brain" | "Tree" | "Map" | "Timeline";
type Props = {
  evidence: Evidence[];
  sessionId: string;
  events?: VisualEvent[];
  onTeachNext?: (id: string) => void;
};
const views: View[] = ["Brain", "Tree", "Map", "Timeline"];
const labels: Record<string, string> = Object.fromEntries([
  ...photosynthesis.concepts.map((c) => [c.id, c.label]),
  ...photosynthesis.edges.map((e) => [
    e.id,
    `${photosynthesis.concepts.find((c) => c.id === e.from)?.label} · ${e.label} · ${photosynthesis.concepts.find((c) => c.id === e.to)?.label}`,
  ]),
]);
const status = (entry?: Evidence) =>
  entry ? entry.state[0].toUpperCase() + entry.state.slice(1) : "Unexplored";
function viewSnapshot(): View {
  const value = new URLSearchParams(window.location.search).get("view");
  return views.find((v) => v.toLowerCase() === value) || "Brain";
}
function subscribeView(callback: () => void) {
  window.addEventListener("popstate", callback);
  window.addEventListener("teachback-view", callback);
  return () => {
    window.removeEventListener("popstate", callback);
    window.removeEventListener("teachback-view", callback);
  };
}

export function RecordPanel({ evidence, sessionId, events = [], onTeachNext }: Props) {
  const view = useSyncExternalStore(subscribeView, viewSnapshot, (): View => "Brain");
  const [selected, setSelected] = useState<string | null>(null);
  const opener = useRef<HTMLButtonElement | null>(null);
  const current = Object.fromEntries(evidence.map((e) => [e.elementId, e])) as Record<
    string,
    Evidence
  >;
  const entry = selected ? current[selected] : undefined;
  function changeView(next: View) {
    setSelected(null);
    const url = new URL(window.location.href);
    url.searchParams.set("view", next.toLowerCase());
    window.history.replaceState(null, "", url);
    window.dispatchEvent(new Event("teachback-view"));
  }
  function select(id: string, button: HTMLButtonElement) {
    opener.current = button;
    setSelected(id);
  }
  function close() {
    setSelected(null);
    requestAnimationFrame(() => opener.current?.focus());
  }
  function handleDialogKeys(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      close();
      return;
    }
    if (event.key !== "Tab") return;
    const controls = event.currentTarget.querySelectorAll<HTMLElement>(
      'button:not([disabled]), a[href], input:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])',
    );
    const first = controls[0];
    const last = controls[controls.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last?.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first?.focus();
    }
  }
  function item(id: string) {
    return (
      <button
        key={id}
        type="button"
        className={`record-item ${current[id]?.state || "unexplored"}`}
        onClick={(event) => select(id, event.currentTarget)}
      >
        <span className="state-dot" />
        <span>{labels[id]}</span>
        <small>{status(current[id])}</small>
      </button>
    );
  }
  return (
    <section className="record-panel panel" aria-label="Learning record">
      <div className="panel-heading">
        <div>
          <span className="eyebrow">Evidence workspace</span>
          <h2>Learning record</h2>
        </div>
        <Icon name="network" />
      </div>
      <div className="record-tabs" role="group" aria-label="Record views">
        {views.map((v) => (
          <button type="button" key={v} aria-pressed={view === v} onClick={() => changeView(v)}>
            {v}
          </button>
        ))}
      </div>
      <div className="record-content">
        <h3>
          {view === "Brain"
            ? "Learning Brain"
            : view === "Tree"
              ? "Learning Tree"
              : view === "Map"
                ? "Concept Map"
                : "Session Timeline"}
        </h3>
        {view === "Brain" && (
          <>
            <BrainDiagram current={current} />
            <p className="muted small">Select an idea to inspect the words behind it.</p>
            <div className="record-items">{photosynthesis.concepts.map((c) => item(c.id))}</div>
          </>
        )}
        {view === "Tree" && (
          <>
            <TreeDiagram />
            <p className="muted small">Branches group the ideas in this session.</p>
            {["core", "location", "energy", "inputs", "outputs", "connections"].map((group) => (
              <div className="tree-group" key={group}>
                <h4>{group}</h4>
                <div className="record-items">
                  {photosynthesis.concepts.filter((c) => c.group === group).map((c) => item(c.id))}
                </div>
              </div>
            ))}
          </>
        )}
        {view === "Map" && (
          <>
            <p className="muted small">Inspect each relationship between ideas.</p>
            <div className="record-items">{photosynthesis.edges.map((e) => item(e.id))}</div>
          </>
        )}
        {view === "Timeline" &&
          (events.length ? (
            <ol className="timeline-list">
              {events.map((e) => (
                <li key={e.id}>
                  <button
                    type="button"
                    className="quiet-button"
                    onClick={(event) => select(e.elementId, event.currentTarget)}
                  >
                    Revision {e.revision} · {labels[e.elementId] || e.elementId} · {e.state}
                  </button>
                </li>
              ))}
            </ol>
          ) : (
            <p className="empty-note">Your first evidence update will appear here.</p>
          ))}
      </div>
      {selected && (
        <div
          className="evidence-overlay"
          role="dialog"
          aria-modal="true"
          aria-label="Evidence details"
          onKeyDown={handleDialogKeys}
        >
          <div className="evidence-dialog">
            <button
              type="button"
              className="icon-button dialog-close"
              aria-label="Close evidence"
              autoFocus
              onClick={close}
            >
              <Icon name="close" />
            </button>
            <span className="eyebrow">Evidence details</span>
            <h3>{labels[selected] || selected}</h3>
            <span className={`status-pill ${entry?.state || "unexplored"}`}>{status(entry)}</span>
            {entry ? (
              <>
                <blockquote>{entry.excerpt}</blockquote>
                <a className="text-link" href={`/learn/${sessionId}#turn-${entry.turnId}`}>
                  View source turn
                </a>
              </>
            ) : (
              <p>No evidence yet. Teach this idea in your own words to add it to the record.</p>
            )}
            {onTeachNext && (
              <button
                className="primary-button"
                type="button"
                onClick={() => {
                  setSelected(null);
                  onTeachNext(selected);
                }}
              >
                Teach next
              </button>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
