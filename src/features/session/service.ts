import { randomUUID } from "node:crypto";
import {
  AppError,
  createSessionSchema,
  turnSchema,
  type Session,
  type TurnInput,
  type CreateSessionInput,
} from "@/lib/contracts";
import type { Repository } from "@/lib/db/sqlite";
import { evaluateTurn } from "@/features/evidence/evaluate";
import { coreComplete, nextQuestion } from "@/features/pedagogy/policy";
import { createLiveDialogue, liveAvailable } from "@/lib/ai/live";

export function createSession(repo: Repository, input: CreateSessionInput): Session {
  const data = createSessionSchema.parse(input);
  if (data.environment === "live" && !liveAvailable())
    throw new AppError(
      "LIVE_UNAVAILABLE",
      "Live dialogue is not configured. Choose the demo session.",
      503,
    );
  const now = new Date().toISOString();
  const question = {
    text: "How would you explain photosynthesis to me?",
    type: "opening",
    goalId: "E01",
  };
  const session: Session = {
    ...data,
    id: randomUUID(),
    revision: 0,
    phase: "teaching",
    createdAt: now,
    updatedAt: now,
    turns: [{ id: randomUUID(), speaker: "partner", text: question.text }],
    evidence: [],
    events: [],
    question,
  };
  repo.insert(session);
  return session;
}

export async function submitSessionTurn(
  repo: Repository,
  id: string,
  input: TurnInput,
): Promise<Session> {
  const current = getSession(repo, id);
  if (current.environment === "demo" || input.action) return submitTurn(repo, id, input);
  let prepared: Session | undefined;
  const preview = {
    ...repo,
    update: (next: Session) => {
      prepared = next;
      return true;
    },
  };
  const next = submitTurn(preview, id, input);
  if (!prepared) return next;
  if (next.question.type !== "complete") {
    next.question = await createLiveDialogue()(next.question, input.text);
    next.turns[next.turns.length - 1].text = next.question.text;
  }
  if (!repo.update(next, current.revision))
    throw new AppError("STALE_REVISION", "Session changed. Refresh and retry your draft.", 409);
  return next;
}
export function getSession(repo: Repository, id: string): Session {
  const session = repo.get(id);
  if (!session) throw new AppError("NOT_FOUND", "Session not found.", 404);
  return session;
}
export function submitTurn(repo: Repository, id: string, input: TurnInput): Session {
  const data = turnSchema.parse(input);
  const session = getSession(repo, id);
  const priorAction = session.actions?.find((a) => a.id === data.clientTurnId);
  if (priorAction) {
    if (priorAction.action !== data.action || priorAction.goalId !== data.goalId)
      throw new AppError("TURN_CONFLICT", "This turn ID was already used for another action.", 409);
    return session;
  }
  const prior = session.turns.find((t) => t.id === data.clientTurnId && t.speaker === "learner");
  if (prior) {
    if (data.action || prior.text !== data.text.trim())
      throw new AppError("TURN_CONFLICT", "This turn ID was already used for different text.", 409);
    return session;
  }
  if (session.revision !== data.expectedRevision)
    throw new AppError("STALE_REVISION", "Session changed. Refresh and retry your draft.", 409);
  if (session.phase === "complete" && !data.action && !data.goalId)
    throw new AppError("SESSION_COMPLETE", "Choose an idea to reteach or view the report.", 409);
  if (!data.action && !data.text.trim())
    throw new AppError("EMPTY_TURN", "Write an explanation before sending.", 400);
  const next: Session = structuredClone(session);
  next.revision++;
  next.updatedAt = new Date().toISOString();
  const text = data.text.trim();
  if (data.action)
    (next.actions ??= []).push({ id: data.clientTurnId, action: data.action, goalId: data.goalId });
  if (!data.action) {
    next.turns.push({ id: data.clientTurnId, speaker: "learner", text });
    const evidence = evaluateTurn(text, data.clientTurnId);
    for (const item of evidence) {
      const old = next.evidence.findIndex((e) => e.elementId === item.elementId);
      if (
        old >= 0 &&
        (next.evidence[old].state === item.state ||
          (next.evidence[old].state === "demonstrated" && item.state === "developing"))
      )
        continue;
      if (old >= 0) next.evidence.splice(old, 1);
      next.evidence.push(item);
      next.events.push({
        id: randomUUID(),
        revision: next.revision,
        elementId: item.elementId,
        state: item.state,
      });
    }
    if (data.goalId && /^[CE]\d{2}$/.test(data.goalId)) next.focusGoal = data.goalId;
    const focused = !!next.focusGoal;
    const focusMet =
      focused &&
      next.evidence.some((e) => e.elementId === next.focusGoal && e.state === "demonstrated");
    if (focused && !focusMet) next.phase = "teaching";
    else if (focusMet) {
      delete next.focusGoal;
      next.phase = coreComplete(next.evidence)
        ? next.transferEvidence
          ? "complete"
          : "transfer"
        : "teaching";
    } else if (session.phase === "teaching" && coreComplete(next.evidence)) next.phase = "transfer";
    else if (
      session.phase === "transfer" &&
      /light|dark/i.test(text) &&
      /stop|cannot|can't|no |without|less|reduc|slow|not /i.test(text) &&
      !/not sure|don.t know|maybe/i.test(text)
    ) {
      next.transferEvidence = { turnId: data.clientTurnId, excerpt: text };
      next.phase = "synthesis";
    } else if (session.phase === "synthesis" && coreComplete(next.evidence) && text.length >= 20)
      next.phase = "complete";
    next.question = nextQuestion(next.evidence, next.focusGoal, next.phase);
    if (next.phase === "complete")
      next.question = {
        text: "Your teaching record is ready to review.",
        type: "complete",
        goalId: "complete",
      };
  } else if (data.action === "hint") {
    const question = nextQuestion(next.evidence, data.goalId ?? next.question.goalId, next.phase);
    next.question = {
      ...question,
      text: hintFor(question.goalId) + " " + question.text,
      type: "hint",
    };
  } else {
    const goals = ["E01", "E04", "E06", "E07", "E08", "E09", "E12"];
    const index = goals.indexOf(next.question.goalId);
    const goal = goals
      .slice(index + 1)
      .concat(goals.slice(0, index + 1))
      .find((g) => !next.evidence.some((e) => e.elementId === g && e.state === "demonstrated"));
    next.question = nextQuestion(next.evidence, goal, next.phase);
  }
  next.turns.push({ id: randomUUID(), speaker: "partner", text: next.question.text });
  if (!repo.update(next, session.revision))
    throw new AppError("STALE_REVISION", "Session changed. Refresh and retry your draft.", 409);
  return next;
}

function hintFor(goal: string): string {
  const hints: Record<string, string> = {
    E01: "Think about what sunlight supplies.",
    E04: "Think about the carbon in the air.",
    E06: "Think about the materials entering the plant.",
    E07: "Think about what the plant makes.",
    E08: "Think about the gas released.",
    E09: "Think about energy stored in sugar.",
    E12: "Think about the difference between energy and material.",
  };
  return hints[goal] ?? "Think about how the two ideas connect.";
}
