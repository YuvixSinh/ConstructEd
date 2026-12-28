import { randomUUID } from "node:crypto";
import { AppError, type Assessment, type Report } from "@/lib/contracts";
import type { Repository } from "@/lib/db/sqlite";
import { photosynthesis } from "@/data/photosynthesis";
import { getSession } from "@/features/session/service";
import { nextQuestion } from "@/features/pedagogy/policy";

export function buildReport(repo: Repository, id: string, revision?: number): Report {
  const session = getSession(repo, id);
  if (revision !== undefined && revision !== session.revision)
    throw new AppError("STALE_REVISION", "Refresh the session to create a report.", 409);
  return {
    sessionId: id,
    revision: session.revision,
    strengths: session.evidence.filter((e) => e.state === "demonstrated"),
    revisits: session.evidence.filter((e) => e.state === "revisit"),
    nextGoal: nextQuestion(session.evidence).goalId,
    transferComplete: !!session.transferEvidence,
    complete: session.phase === "complete",
  };
}
export function buildAssessment(repo: Repository, id: string, revision: number): Assessment {
  const session = getSession(repo, id);
  if (session.revision !== revision)
    throw new AppError("STALE_REVISION", "Refresh the session before checking.", 409);
  const ids: string[] = [
    ...photosynthesis.concepts.map((e) => e.id),
    ...photosynthesis.edges.map((e) => e.id),
    "transfer",
  ];
  const items = ids.map((elementId) => {
    const evidence = session.evidence.find(
      (e) => e.elementId === elementId && e.state === "demonstrated",
    );
    const transfer = elementId === "transfer" ? session.transferEvidence : undefined;
    return {
      elementId,
      supported: !!evidence || !!transfer,
      evidenceId: evidence?.id ?? transfer?.turnId,
    };
  });
  const groups = [
    { name: "Concept coverage", maximum: 25, ids: photosynthesis.concepts.map((e) => e.id) },
    { name: "Causal links", maximum: 35, ids: photosynthesis.edges.map((e) => e.id) },
    { name: "Misconception handling", maximum: 20, ids: ["E04", "E12"] },
    { name: "Transfer", maximum: 20, ids: ["transfer"] },
  ];
  const dimensions = groups.map((g) => ({
    name: g.name,
    maximum: g.maximum,
    score:
      Math.round(
        ((g.maximum *
          g.ids.filter((id) => items.some((i) => i.elementId === id && i.supported)).length) /
          g.ids.length) *
          10,
      ) / 10,
  }));
  const result: Assessment = {
    id: randomUUID(),
    sessionId: id,
    revision,
    mode: "practice",
    items,
    dimensions,
    score: Math.round(dimensions.reduce((n, d) => n + d.score, 0) * 10) / 10,
  };
  repo.saveAssessment(result);
  return result;
}
