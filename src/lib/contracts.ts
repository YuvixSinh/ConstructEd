import { z } from "zod";

export const modeSchema = z.enum(["text", "voice", "hybrid"]);
export const environmentSchema = z.enum(["demo", "live"]);
export const stateSchema = z.enum(["developing", "demonstrated", "revisit"]);
export const createSessionSchema = z.object({
  topicId: z.literal("photosynthesis"),
  mode: modeSchema,
  environment: environmentSchema,
});
export const turnSchema = z.object({
  clientTurnId: z.string().min(1).max(100),
  expectedRevision: z.number().int().nonnegative(),
  text: z.string().max(2000),
  goalId: z.string().optional(),
  action: z.enum(["hint", "skip"]).optional(),
});
export const assessmentSchema = z.object({
  sessionId: z.string().min(1),
  revision: z.number().int().nonnegative(),
  mode: z.literal("practice"),
});
export type CreateSessionInput = z.infer<typeof createSessionSchema>;
export type TurnInput = z.infer<typeof turnSchema>;
export type Mode = z.infer<typeof modeSchema>;
export type EvidenceState = z.infer<typeof stateSchema>;
export type Turn = { id: string; speaker: "learner" | "partner"; text: string };
export type Evidence = {
  id: string;
  elementId: string;
  state: EvidenceState;
  turnId: string;
  excerpt: string;
};
export type VisualEvent = { id: string; revision: number; elementId: string; state: EvidenceState };
export type Question = { text: string; type: string; goalId: string };
export type Session = {
  id: string;
  topicId: "photosynthesis";
  mode: Mode;
  environment: "demo" | "live";
  revision: number;
  phase: "teaching" | "transfer" | "synthesis" | "complete";
  createdAt: string;
  updatedAt: string;
  turns: Turn[];
  evidence: Evidence[];
  events: VisualEvent[];
  question: Question;
  transferEvidence?: { turnId: string; excerpt: string };
  focusGoal?: string;
  actions?: { id: string; action: "hint" | "skip"; goalId?: string }[];
};
export type Report = {
  sessionId: string;
  revision: number;
  strengths: Evidence[];
  revisits: Evidence[];
  nextGoal: string;
  transferComplete: boolean;
  complete: boolean;
};
export type Assessment = {
  id: string;
  sessionId: string;
  revision: number;
  mode: "practice";
  score: number;
  dimensions: { name: string; score: number; maximum: number }[];
  items: { elementId: string; supported: boolean; evidenceId?: string }[];
};
export class AppError extends Error {
  constructor(
    public code: string,
    message: string,
    public status: number,
  ) {
    super(message);
  }
}
