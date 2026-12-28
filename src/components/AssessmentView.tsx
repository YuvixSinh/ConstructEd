"use client";
import Link from "next/link";
import type { Assessment } from "@/lib/contracts";
import { Icon } from "./Icon";
import { topicLabel } from "./TopicLabels";
import { useRemote } from "./useRemote";

export function AssessmentView({ assessmentId }: { assessmentId: string }) {
  const { data, error, retry } = useRemote<{ assessment: Assessment }>(
    `/api/assessments/${encodeURIComponent(assessmentId)}`,
  );
  if (error)
    return (
      <div className="page-wrap narrow-page">
        <h1>Check unavailable</h1>
        <p role="alert">{error}</p>
        <button className="secondary-button" onClick={retry}>
          Try again
        </button>
      </div>
    );
  if (!data)
    return (
      <div className="page-wrap narrow-page">
        <p role="status">Loading your check…</p>
      </div>
    );
  const check = data.assessment;
  return (
    <div className="page-wrap narrow-page">
      <span className="eyebrow">Private practice · Revision {check.revision}</span>
      <h1>Bot Knowledge Check</h1>
      <p className="page-intro">
        This check shows which ideas your partner could use from the frozen teaching record.
      </p>
      <section className="score-card panel">
        <div>
          <span className="eyebrow">Practice result</span>
          <h2>
            {check.score}
            <small> / 100</small>
          </h2>
          <p className="muted">A snapshot of this session’s evidence.</p>
        </div>
        <Icon name="network" />
      </section>
      <section className="panel report-section">
        <h2>Result breakdown</h2>
        <div className="score-list">
          {check.dimensions.map((d) => (
            <div key={d.name}>
              <div className="score-label">
                <strong>{d.name}</strong>
                <span>
                  {d.score} / {d.maximum}
                </span>
              </div>
              <div
                className="score-track"
                role="meter"
                aria-label={d.name}
                aria-valuemin={0}
                aria-valuemax={d.maximum}
                aria-valuenow={d.score}
              >
                <span style={{ width: `${(100 * d.score) / d.maximum}%` }} />
              </div>
            </div>
          ))}
        </div>
      </section>
      <section className="panel report-section">
        <h2>Knowledge paths</h2>
        <ul className="path-list">
          {check.items.map((item) => (
            <li key={item.elementId}>
              <span>{topicLabel(item.elementId)}</span>
              <span className={`status-pill ${item.supported ? "demonstrated" : "unexplored"}`}>
                {item.supported ? "Supported" : "Not yet taught"}
              </span>
            </li>
          ))}
        </ul>
      </section>
      <div className="action-row">
        <Link className="primary-button" href={`/session/${check.sessionId}/summary`}>
          View reflection <Icon name="arrow" />
        </Link>
        <Link className="secondary-button" href={`/learn/${check.sessionId}`}>
          Back to workspace
        </Link>
      </div>
    </div>
  );
}
