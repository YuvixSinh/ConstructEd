import { describe, expect, it } from "vitest";
import { buildAssessment } from "@/features/assessment/service";
import { createSession, submitTurn } from "@/features/session/service";
import { createRepository } from "@/lib/db/sqlite";

describe("private check", () => {
  it("freezes evidence at the requested revision and does not invent missing links", () => {
    const repo = createRepository(":memory:");
    const session = createSession(repo, {
      topicId: "photosynthesis",
      mode: "text",
      environment: "demo",
    });
    const next = submitTurn(repo, session.id, {
      clientTurnId: "t1",
      expectedRevision: 0,
      text: "Light provides energy for photosynthesis.",
    });
    const result = buildAssessment(repo, next.id, next.revision);
    expect(result.mode).toBe("practice");
    expect(result.items.find((i) => i.elementId === "E01")?.supported).toBe(true);
    expect(result.items.find((i) => i.elementId === "E04")?.supported).toBe(false);
    expect(repo.getAssessment(result.id)).toEqual(result);
    repo.close();
  });
});
