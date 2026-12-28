"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import type { Session } from "@/lib/contracts";
import {
  api,
  errorMessage,
  forgetSession,
  getSession,
  readDraft,
  saveDraft,
  sessionReferences,
} from "./client";
import { ConfirmDialog } from "./ConfirmDialog";
import { Icon } from "./Icon";

type Entry = { id: string; session?: Session; unavailable?: boolean };
export function SessionsList() {
  const [entries, setEntries] = useState<Entry[]>([]);
  const [loading, setLoading] = useState(true);
  const [deleting, setDeleting] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    Promise.all(
      sessionReferences().map(async (id) => {
        try {
          return { id, session: await getSession(id) };
        } catch {
          return { id, unavailable: true };
        }
      }),
    ).then((result) => {
      if (active) {
        setEntries(result);
        setLoading(false);
      }
    });
    return () => {
      active = false;
    };
  }, []);
  async function remove() {
    if (!deleting) return;
    setPending(true);
    setError("");
    try {
      await api(`/api/sessions/${encodeURIComponent(deleting)}`, "DELETE");
      forgetSession(deleting);
      saveDraft(deleting, "");
      setEntries((previous) => previous.filter((e) => e.id !== deleting));
      setDeleting(null);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setPending(false);
    }
  }
  return (
    <div className="page-wrap narrow-page">
      <span className="eyebrow">Your workspace</span>
      <h1>My sessions</h1>
      <p className="page-intro">Resume a private session saved in this browser.</p>
      <Link className="primary-button" href="/topics">
        Start teaching <Icon name="arrow" />
      </Link>
      {loading ? (
        <p role="status">Loading sessions…</p>
      ) : !entries.length ? (
        <div className="empty-state panel">
          <Icon name="book" />
          <h2>No sessions yet</h2>
          <p>Start a Photosynthesis session to build your learning record.</p>
        </div>
      ) : (
        <div className="session-list">
          {entries.map((entry) => (
            <article className="session-card panel" key={entry.id}>
              <div>
                <span className="eyebrow">{entry.session?.phase || "Unavailable"}</span>
                <h2>{entry.session ? "Photosynthesis" : "Session unavailable"}</h2>
                {entry.session ? (
                  <p className="muted small">
                    Saved {new Date(entry.session.updatedAt).toLocaleString()}
                    {readDraft(entry.id) ? " · Draft saved" : ""}
                  </p>
                ) : (
                  <p className="muted small">
                    This session could not be loaded. You can remove its browser reference.
                  </p>
                )}
              </div>
              <div className="session-actions">
                {entry.session ? (
                  <>
                    <Link className="secondary-button" href={`/learn/${entry.id}`}>
                      Resume session
                    </Link>
                    <button
                      className="quiet-button"
                      type="button"
                      onClick={() => {
                        setError("");
                        setDeleting(entry.id);
                      }}
                    >
                      <Icon name="trash" /> Delete
                    </button>
                  </>
                ) : (
                  <button
                    className="secondary-button"
                    type="button"
                    onClick={() => {
                      forgetSession(entry.id);
                      saveDraft(entry.id, "");
                      setEntries((old) => old.filter((e) => e.id !== entry.id));
                    }}
                  >
                    Remove reference
                  </button>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
      {deleting && (
        <ConfirmDialog
          title="Delete session?"
          action="Delete session"
          pending={pending}
          onConfirm={remove}
          onCancel={() => setDeleting(null)}
        >
          <p>This removes the private session and its associated results.</p>
          {error && (
            <p className="error-text" role="alert">
              {error}
            </p>
          )}
        </ConfirmDialog>
      )}
    </div>
  );
}
