"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { Assessment, Evidence, Report } from "@/lib/contracts";
import { api, errorMessage } from "./client";
import { Icon } from "./Icon";
import { topicLabel } from "./TopicLabels";
import { useRemote } from "./useRemote";

export function ReportView({ sessionId }: { sessionId: string }) {
  const { data, error, retry } = useRemote<{ report: Report }>(
    `/api/sessions/${encodeURIComponent(sessionId)}/summary`,
    "POST",
  );
  const [checking, setChecking] = useState(false);
  const [checkError, setCheckError] = useState("");
  const router = useRouter();
  async function check() {
    if (!data) return;
    setChecking(true);
    setCheckError("");
    try {
      const { assessment } = await api<{ assessment: Assessment }>("/api/assessments", "POST", {
        sessionId,
        revision: data.report.revision,
        mode: "practice",
      });
      router.push(`/assessment/${assessment.id}`);
    } catch (e) {
      setCheckError(errorMessage(e));
      setChecking(false);
    }
  }
  if (error)
    return (
      <div className="page-wrap narrow-page">
        <h1>Reflection unavailable</h1>
        <p role="alert">{error}</p>
        <button className="secondary-button" onClick={retry}>
          Try again
        </button>{" "}
        <Link href="/sessions">My sessions</Link>
      </div>
    );
  if (!data)
    return (
      <div className="page-wrap narrow-page">
        <p role="status">Preparing your reflection…</p>
      </div>
    );
  const report = data.report;
  return (
    <div className="page-wrap narrow-page">
      <span className="eyebrow">Private reflection · Revision {report.revision}</span>
      <h1>Your teaching report</h1>
      <p className="page-intro">
        {report.complete
          ? "Review the evidence from your completed teaching session."
          : "This snapshot shows what you have explained so far. You can keep teaching any time."}
      </p>
      <div className="report-highlight panel">
        <span className="step-icon">
          <Icon name="bulb" />
        </span>
        <div>
          <span className="eyebrow">Suggested next step</span>
          <h2>{topicLabel(report.nextGoal)}</h2>
          <Link
            className="text-link"
            href={`/learn/${sessionId}?goal=${encodeURIComponent(report.nextGoal)}`}
          >
            Reteach this idea <Icon name="arrow" />
          </Link>
        </div>
      </div>
      <div className="report-grid">
        <EvidenceList
          title="What you taught clearly"
          entries={report.strengths}
          sessionId={sessionId}
          empty="No demonstrated ideas yet. Continue teaching to add evidence."
        />
        <EvidenceList
          title="Ideas to revisit"
          entries={report.revisits}
          sessionId={sessionId}
          empty="No current revisit markers in this snapshot."
        />
      </div>
      <section className="panel report-section">
        <h2>Transfer practice</h2>
        <p>
          {report.transferComplete
            ? "A transfer explanation is recorded in this session."
            : "Transfer has not yet been demonstrated in this session."}
        </p>
      </section>
      <section className="panel report-section">
        <h2>Check your partner’s knowledge</h2>
        <p>The private practice check uses only the teaching record from this revision.</p>
        <div className="action-row">
          <button className="primary-button" onClick={check} disabled={checking}>
            {checking ? "Preparing check…" : "Run practice check"} <Icon name="arrow" />
          </button>
          <Link className="secondary-button" href={`/learn/${sessionId}`}>
            Back to workspace
          </Link>
        </div>
        {checkError && (
          <p className="error-text" role="alert">
            {checkError}{" "}
            <button className="quiet-button" onClick={retry}>
              Refresh report
            </button>
          </p>
        )}
      </section>
    </div>
  );
}

function EvidenceList({
  title,
  entries,
  sessionId,
  empty,
}: {
  title: string;
  entries: Evidence[];
  sessionId: string;
  empty: string;
}) {
  return (
    <section className="panel report-section">
      <h2>{title}</h2>
      {!entries.length ? (
        <p className="muted">{empty}</p>
      ) : (
        <ul className="evidence-list">
          {entries.map((entry) => (
            <li key={entry.id}>
              <strong>{topicLabel(entry.elementId)}</strong>
              <blockquote>{entry.excerpt}</blockquote>
              <Link className="text-link small" href={`/learn/${sessionId}#turn-${entry.turnId}`}>
                View source turn
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
