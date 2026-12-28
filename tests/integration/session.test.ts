import { describe, expect, it } from "vitest";
import { createRepository } from "@/lib/db/sqlite";
import { createSession, submitTurn, getSession } from "@/features/session/service";
import { buildAssessment } from "@/features/assessment/service";

describe("session lifecycle", () => {
  it("deletes a session and its saved checks", () => {
    const repo = createRepository(":memory:");
    try {
      const session = createSession(repo, {
        topicId: "photosynthesis",
        mode: "text",
        environment: "demo",
      });
      const check = buildAssessment(repo, session.id, session.revision);
      expect(repo.delete(session.id)).toBe(true);
      expect(repo.getAssessment(check.id)).toBeUndefined();
      expect(repo.list()).toHaveLength(0);
      expect(() => getSession(repo, session.id)).toThrow("Session not found");
      expect(repo.delete(session.id)).toBe(false);
    } finally {
      repo.close();
    }
  });

  it("keeps the confirmed revision when saving a turn fails", () => {
    const repo = createRepository(":memory:");
    try {
      const session = createSession(repo, {
        topicId: "photosynthesis",
        mode: "text",
        environment: "demo",
      });
      const failedRepo = {
        ...repo,
        update: () => {
          throw new Error("Save failed");
        },
      };
      const input = {
        clientTurnId: "failed-turn",
        expectedRevision: 0,
        text: "Light provides energy for photosynthesis.",
      };
      expect(() => submitTurn(failedRepo, session.id, input)).toThrow("Save failed");
      expect(getSession(repo, session.id)).toEqual(session);
      const retried = submitTurn(repo, session.id, input);
      expect(retried.revision).toBe(1);
      expect(retried.turns.filter((t) => t.id === input.clientTurnId)).toHaveLength(1);
    } finally {
      repo.close();
    }
  });
  it("retries a hint without appending another partner turn", () => {
    const repo = createRepository(":memory:");
    const session = createSession(repo, {
      topicId: "photosynthesis",
      mode: "text",
      environment: "demo",
    });
    const input = {
      clientTurnId: "hint-1",
      expectedRevision: 0,
      text: "",
      action: "hint" as const,
    };
    const hinted = submitTurn(repo, session.id, input);
    expect(submitTurn(repo, session.id, input).revision).toBe(hinted.revision);
    expect(getSession(repo, session.id).turns).toEqual(hinted.turns);
    repo.close();
  });
  it("resumes a confirmed turn and returns the same revision on retry", () => {
    const repo = createRepository(":memory:");
    const session = createSession(repo, {
      topicId: "photosynthesis",
      mode: "text",
      environment: "demo",
    });
    const input = {
      clientTurnId: "client-1",
      expectedRevision: 0,
      text: "Light provides energy for photosynthesis.",
    };
    const next = submitTurn(repo, session.id, input);
    expect(next.revision).toBe(1);
    expect(next.evidence.some((e) => e.elementId === "E01" && e.state === "demonstrated")).toBe(
      true,
    );
    expect(submitTurn(repo, session.id, input).revision).toBe(1);
    expect(getSession(repo, session.id).turns).toEqual(next.turns);
    expect(() => submitTurn(repo, session.id, { ...input, clientTurnId: "client-2" })).toThrow();
    repo.close();
  });
});
